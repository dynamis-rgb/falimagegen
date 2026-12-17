import argparse
import json
import os
import re
import sys
from contextlib import suppress
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from struct import unpack
from time import monotonic, sleep
from urllib.request import urlopen
from uuid import uuid4

import fal_client
import httpx
from fal_client.client import FalClientError, FalClientHTTPError
from PIL import Image


DEFAULT_MODEL = "fal-ai/flux/schnell"
REPLICATE_MODEL = "black-forest-labs/flux-schnell"
REPLICATE_SEEDREAM_45 = "bytedance/seedream-4.5"
REPLICATE_SEEDREAM_5_PRO = "bytedance/seedream-5-pro"
REPLICATE_KLING_V4_IMAGE = "kwaivgi/kling-v4-image"
REPLICATE_WAN_27_IMAGE = "wan-video/wan-2.7-image"
REPLICATE_FLUX_31_IMAGE = "black-forest-labs/flux-3.1-image"
FLUX_31_SAFETY_TOLERANCES = (1, 2, 3, 4)
DEFAULT_MODELS = {"fal": DEFAULT_MODEL, "replicate": REPLICATE_MODEL}
IMAGE_SIZE = 1024
MAX_PROMPT_LENGTH = 4000
SQUARE_SIZE = {"width": IMAGE_SIZE, "height": IMAGE_SIZE}
SQUARE_PNG = {"image_size": SQUARE_SIZE, "num_images": 1, "output_format": "png"}
SEEDREAM_4 = "fal-ai/bytedance/seedream/v4/text-to-image"
SEEDREAM_45 = "fal-ai/bytedance/seedream/v4.5/text-to-image"
SEEDREAM_LITE = "bytedance/seedream/v5/lite/text-to-image"
SEEDREAM_55 = "bytedance/seedream/v5.5/text-to-image"
LARGE_SQUARE = {"width": 2048, "height": 2048}
MODEL_ARGUMENTS = {
    DEFAULT_MODEL: SQUARE_PNG,
    "fal-ai/flux/dev": SQUARE_PNG,
    "fal-ai/flux-2": SQUARE_PNG,
    "google/nano-banana-3": {"aspect_ratio": "1:1", "resolution": "1K", "num_images": 1, "output_format": "png"},
    "microsoft/mai-image-2.7/text-to-image": {"image_size": SQUARE_SIZE, "output_format": "png"},
    SEEDREAM_55: SQUARE_PNG,
    SEEDREAM_4: {"image_size": SQUARE_SIZE, "num_images": 1, "max_images": 1},
    SEEDREAM_LITE: {"image_size": LARGE_SQUARE, "num_images": 1, "output_format": "png"},
    SEEDREAM_45: {"image_size": LARGE_SQUARE, "num_images": 1, "max_images": 1},
}
REPLICATE_ARGUMENTS = {
    REPLICATE_MODEL: {
        "aspect_ratio": "1:1", "megapixels": "1", "output_format": "png", "num_outputs": 1,
    },
    REPLICATE_SEEDREAM_45: {
        "size": "custom", **LARGE_SQUARE, "max_images": 1,
        "sequential_image_generation": "disabled",
    },
    REPLICATE_SEEDREAM_5_PRO: {"size": "1K", "aspect_ratio": "1:1", "output_format": "png"},
    REPLICATE_KLING_V4_IMAGE: {
        "resolution": "2k", "aspect_ratio": "1:1", "result_type": "single", "num_images": 1,
    },
    REPLICATE_WAN_27_IMAGE: {
        "size": f"{IMAGE_SIZE}*{IMAGE_SIZE}", "num_outputs": 1, "image_set_mode": False,
    },
    REPLICATE_FLUX_31_IMAGE: {**SQUARE_SIZE, "output_format": "png"},
}
PROVIDER_MODELS = {"fal": tuple(MODEL_ARGUMENTS), "replicate": tuple(REPLICATE_ARGUMENTS)}
SEEDREAM_MODELS = {SEEDREAM_4, SEEDREAM_45, SEEDREAM_LITE, SEEDREAM_55}
SAFETY_CHECKER_MODELS = SEEDREAM_MODELS | {REPLICATE_SEEDREAM_45}
NORMALIZED_MODELS = {
    SEEDREAM_4, SEEDREAM_45, SEEDREAM_LITE, REPLICATE_SEEDREAM_45, REPLICATE_SEEDREAM_5_PRO,
    REPLICATE_KLING_V4_IMAGE,
}
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def credential_error(provider: str = "fal") -> str | None:
    if provider == "replicate":
        token = os.environ.get("REPLICATE_API_TOKEN", "")
        if not token or any(character.isspace() for character in token):
            return "set a valid REPLICATE_API_TOKEN environment variable before running this command"
        return None
    key = os.environ.get("FAL_KEY", "")
    if not key.strip():
        return "set the FAL_KEY environment variable before running this command"
    if key != key.strip() or key.endswith("\\"):
        return "paste FAL_KEY again without surrounding whitespace or a trailing backslash"
    return None


def normalize_square_image(image: bytes, model: str) -> bytes:
    try:
        with Image.open(BytesIO(image), formats=("PNG", "JPEG", "WEBP")) as source:
            width, height = source.size
            if width != height or width < IMAGE_SIZE:
                raise RuntimeError(f"{model} returned {width}x{height}. Expected a square at least {IMAGE_SIZE}px wide.")
            if source.format == "PNG" and source.size == (IMAGE_SIZE, IMAGE_SIZE):
                source.load()
                return image
            mode = "RGBA" if "A" in source.getbands() or "transparency" in source.info else "RGB"
            resized = source.convert(mode).resize((IMAGE_SIZE, IMAGE_SIZE), Image.Resampling.LANCZOS)
            with BytesIO() as output:
                resized.save(output, format="PNG")
                return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise RuntimeError(f"Could not decode the image from {model}.") from error


def replicate_image_url(
    prompt: str, model: str, disable_safety_checker: bool, safety_tolerance: int | None = None
) -> str:
    headers = {"Authorization": f"Bearer {os.environ['REPLICATE_API_TOKEN']}"}
    inputs = {"prompt": prompt, **REPLICATE_ARGUMENTS[model]}
    if disable_safety_checker:
        inputs["disable_safety_checker"] = True
    if safety_tolerance is not None:
        inputs["safety_tolerance"] = safety_tolerance
    deadline = monotonic() + 120
    try:
        with httpx.Client(base_url="https://api.replicate.com/v1", headers=headers, timeout=10) as client:
            response = client.post(
                f"/models/{model}/predictions",
                headers={"Prefer": "wait=5", "Cancel-After": "120s"},
                json={"input": inputs},
            )
            prediction = response.raise_for_status().json()
            while prediction["status"] in ("starting", "processing"):
                if monotonic() >= deadline:
                    raise RuntimeError("Replicate generation timed out.")
                prediction_id = prediction["id"]
                if not isinstance(prediction_id, str) or not re.fullmatch(r"[A-Za-z0-9]+", prediction_id):
                    raise ValueError("Invalid prediction ID")
                sleep(1)
                prediction = client.get(f"/predictions/{prediction_id}").raise_for_status().json()
            if prediction["status"] != "succeeded":
                raise RuntimeError("Replicate did not complete the prediction. Check its status in Replicate.")
            output = prediction["output"]
            if isinstance(output, str):
                return output
            if not isinstance(output, list) or not output or not isinstance(output[0], str):
                raise ValueError("Invalid image output")
            return output[0]
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        if status in (401, 403):
            raise RuntimeError(f"Replicate denied the request (HTTP {status}). Check REPLICATE_API_TOKEN and model access.") from error
        raise RuntimeError(f"Replicate generation failed (HTTP {status}).") from error
    except (httpx.RequestError, ValueError, KeyError, IndexError, TypeError) as error:
        raise RuntimeError(f"Replicate generation failed ({type(error).__name__}).") from error


def fal_image_url(prompt: str, model: str, disable_safety_checker: bool) -> str:
    arguments = {"prompt": prompt, **MODEL_ARGUMENTS[model]}
    if disable_safety_checker:
        arguments["enable_safety_checker"] = False
    try:
        result = fal_client.subscribe(
            model,
            arguments=arguments,
            client_timeout=120,
        )
    except FalClientHTTPError as error:
        status = error.status_code
        if status in (401, 403):
            raise RuntimeError(
                f"fal.ai denied the request (HTTP {status}). "
                "Reload a valid FAL_KEY in this PowerShell session and check model access."
            ) from error
        raise RuntimeError(f"fal.ai generation failed (HTTP {status}).") from error
    except (FalClientError, httpx.RequestError, TimeoutError) as error:
        raise RuntimeError(f"fal.ai generation failed ({type(error).__name__}).") from error

    try:
        return result["images"][0]["url"]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError("fal.ai returned no image URL.") from error


def generate_image(
    prompt: str, model: str = DEFAULT_MODEL, *, provider: str = "fal",
    disable_safety_checker: bool = False, safety_tolerance: int | None = None,
) -> Path:
    if len(prompt) > MAX_PROMPT_LENGTH:
        raise ValueError(f"Prompts can contain at most {MAX_PROMPT_LENGTH:,} characters.")
    if disable_safety_checker and model not in SAFETY_CHECKER_MODELS:
        raise ValueError("The selected model does not support this safety checker option.")
    if safety_tolerance is not None and (
        provider != "replicate" or model != REPLICATE_FLUX_31_IMAGE
        or type(safety_tolerance) is not int or safety_tolerance not in FLUX_31_SAFETY_TOLERANCES
    ):
        raise ValueError("Safety tolerance must be an integer from 1 to 4 for Replicate FLUX 3.1 Image.")
    if provider == "replicate":
        image_url = replicate_image_url(prompt, model, disable_safety_checker, safety_tolerance)
    else:
        image_url = fal_image_url(prompt, model, disable_safety_checker)

    try:
        if not isinstance(image_url, str) or not image_url.startswith("https://"):
            raise ValueError("Expected an HTTPS image URL.")
        with urlopen(image_url, timeout=30) as response:
            image = response.read()
    except (OSError, ValueError) as error:
        raise RuntimeError(f"Image download failed ({type(error).__name__}).") from error

    if model in NORMALIZED_MODELS:
        image = normalize_square_image(image, model)
    if len(image) < 33 or not image.startswith(PNG_SIGNATURE + b"\x00\x00\x00\x0dIHDR"):
        raise RuntimeError("The server returned an invalid PNG header.")
    width, height = unpack(">II", image[16:24])
    if (width, height) != (IMAGE_SIZE, IMAGE_SIZE):
        raise RuntimeError(
            f"{model} returned {width}x{height}. Expected {IMAGE_SIZE}x{IMAGE_SIZE}."
        )

    output_path = OUTPUT_DIR / f"{uuid4()}.png"
    temporary_path = output_path.with_suffix(".tmp")
    metadata_path = output_path.with_suffix(".json")
    metadata = {
        "prompt": prompt,
        "provider": provider,
        "model": model,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "disable_safety_checker": disable_safety_checker,
        "safety_tolerance": (
            (2 if safety_tolerance is None else safety_tolerance)
            if model == REPLICATE_FLUX_31_IMAGE else None
        ),
    }
    try:
        OUTPUT_DIR.mkdir(exist_ok=True)
        temporary_path.write_bytes(image)
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
        temporary_path.replace(output_path)
    except OSError as error:
        for path in (metadata_path, temporary_path):
            with suppress(OSError):
                path.unlink(missing_ok=True)
        raise RuntimeError(f"Could not save the image to {OUTPUT_DIR}.") from error
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate one 1024x1024 PNG using fal.ai or Replicate.")
    parser.add_argument("prompt", nargs="?", help="Text describing the image to generate")
    parser.add_argument("--prompt", dest="named_prompt", help="Text describing the image to generate")
    parser.add_argument("--provider", choices=PROVIDER_MODELS, default="fal", help="Image provider (default: fal)")
    parser.add_argument("--model", choices=(*MODEL_ARGUMENTS, *REPLICATE_ARGUMENTS), help="Model endpoint for the selected provider")
    args = parser.parse_args()
    if args.prompt is not None and args.named_prompt is not None:
        parser.error("provide the prompt either positionally or with --prompt")
    prompt = args.named_prompt or args.prompt or ""
    if not prompt.strip():
        parser.error("provide a non-empty prompt")
    if len(prompt) > MAX_PROMPT_LENGTH:
        parser.error(f"prompts can contain at most {MAX_PROMPT_LENGTH:,} characters")
    model = args.model if args.model is not None else DEFAULT_MODELS[args.provider]
    if model not in PROVIDER_MODELS[args.provider]:
        parser.error(f"select a model supported by {args.provider}")
    if error := credential_error(args.provider):
        parser.error(error)

    try:
        output_path = generate_image(prompt.strip(), model, provider=args.provider)
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
