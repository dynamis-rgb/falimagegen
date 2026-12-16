import argparse
import os
import sys
from io import BytesIO
from pathlib import Path
from struct import unpack
from urllib.request import urlopen
from uuid import uuid4

import fal_client
import httpx
from fal_client.client import FalClientError, FalClientHTTPError
from PIL import Image


DEFAULT_MODEL = "fal-ai/flux/schnell"
IMAGE_SIZE = 1024
SQUARE_SIZE = {"width": IMAGE_SIZE, "height": IMAGE_SIZE}
SQUARE_PNG = {"image_size": SQUARE_SIZE, "num_images": 1, "output_format": "png"}
SEEDREAM_4 = "fal-ai/bytedance/seedream/v4/text-to-image"
SEEDREAM_45 = "fal-ai/bytedance/seedream/v4.5/text-to-image"
SEEDREAM_LITE = "bytedance/seedream/v5/lite/text-to-image"
LARGE_SQUARE = {"width": 2048, "height": 2048}
MODEL_ARGUMENTS = {
    DEFAULT_MODEL: SQUARE_PNG,
    "fal-ai/flux/dev": SQUARE_PNG,
    "fal-ai/flux-2": SQUARE_PNG,
    "google/nano-banana-3": {"aspect_ratio": "1:1", "resolution": "1K", "num_images": 1, "output_format": "png"},
    "microsoft/mai-image-2.7/text-to-image": {"image_size": SQUARE_SIZE, "output_format": "png"},
    "bytedance/seedream/v5.5/text-to-image": SQUARE_PNG,
    SEEDREAM_4: {"image_size": SQUARE_SIZE, "num_images": 1, "max_images": 1},
    SEEDREAM_LITE: {"image_size": LARGE_SQUARE, "num_images": 1, "output_format": "png"},
    SEEDREAM_45: {"image_size": LARGE_SQUARE, "num_images": 1, "max_images": 1},
}
NORMALIZED_MODELS = {SEEDREAM_4, SEEDREAM_45, SEEDREAM_LITE}
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def credential_error() -> str | None:
    key = os.environ.get("FAL_KEY", "")
    if not key.strip():
        return "set the FAL_KEY environment variable before running this command"
    if key != key.strip() or key.endswith("\\"):
        return "paste FAL_KEY again without surrounding whitespace or a trailing backslash"
    return None


def normalize_seedream_image(image: bytes, model: str) -> bytes:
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


def generate_image(prompt: str, model: str = DEFAULT_MODEL) -> Path:
    try:
        result = fal_client.subscribe(
            model,
            arguments={
                "prompt": prompt,
                **MODEL_ARGUMENTS[model],
            },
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
        image_url = result["images"][0]["url"]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError("fal.ai returned no image URL.") from error

    try:
        if not isinstance(image_url, str) or not image_url.startswith("https://"):
            raise ValueError("Expected an HTTPS image URL.")
        with urlopen(image_url, timeout=30) as response:
            image = response.read()
    except (OSError, ValueError) as error:
        raise RuntimeError(f"Image download failed ({type(error).__name__}).") from error

    if model in NORMALIZED_MODELS:
        image = normalize_seedream_image(image, model)
    if len(image) < 33 or not image.startswith(PNG_SIGNATURE + b"\x00\x00\x00\x0dIHDR"):
        raise RuntimeError("The server returned an invalid PNG header.")
    width, height = unpack(">II", image[16:24])
    if (width, height) != (IMAGE_SIZE, IMAGE_SIZE):
        raise RuntimeError(
            f"{model} returned {width}x{height}. Expected {IMAGE_SIZE}x{IMAGE_SIZE}."
        )

    output_path = OUTPUT_DIR / f"{uuid4()}.png"
    temporary_path = output_path.with_suffix(".tmp")
    try:
        OUTPUT_DIR.mkdir(exist_ok=True)
        temporary_path.write_bytes(image)
        temporary_path.replace(output_path)
    except OSError as error:
        temporary_path.unlink(missing_ok=True)
        raise RuntimeError(f"Could not save the image to {OUTPUT_DIR}.") from error
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate one 1024x1024 PNG using fal.ai.")
    parser.add_argument("prompt", nargs="?", help="Text describing the image to generate")
    parser.add_argument("--prompt", dest="named_prompt", help="Text describing the image to generate")
    parser.add_argument(
        "--model", choices=MODEL_ARGUMENTS, default=DEFAULT_MODEL,
        help=f"fal.ai model endpoint (default: {DEFAULT_MODEL})",
    )
    args = parser.parse_args()
    if args.prompt is not None and args.named_prompt is not None:
        parser.error("provide the prompt either positionally or with --prompt")
    prompt = (args.named_prompt or args.prompt or "").strip()
    if not prompt:
        parser.error("provide a non-empty prompt")
    if error := credential_error():
        parser.error(error)

    try:
        output_path = generate_image(prompt, args.model)
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
