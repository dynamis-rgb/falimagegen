import json
import re
from datetime import datetime, timezone
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from generate import (
    DEFAULT_MODELS, FLUX_31_SAFETY_TOLERANCES, MAX_PROMPT_LENGTH, OUTPUT_DIR, PROVIDER_MODELS,
    REPLICATE_FLUX_31_IMAGE, REPLICATE_MODEL,
    REPLICATE_KLING_V4_IMAGE, REPLICATE_SEEDREAM_45, REPLICATE_SEEDREAM_5_PRO,
    REPLICATE_WAN_27_IMAGE, SAFETY_CHECKER_MODELS,
    credential_error, generate_image,
)


MODEL_NAMES = {
    REPLICATE_MODEL: "FLUX.1 schnell",
    REPLICATE_SEEDREAM_45: "Seedream 4.5",
    REPLICATE_SEEDREAM_5_PRO: "Seedream 5 Pro",
    REPLICATE_KLING_V4_IMAGE: "Kling Image 4.0",
    REPLICATE_WAN_27_IMAGE: "Wan 2.7 Image",
    REPLICATE_FLUX_31_IMAGE: "FLUX 3.1 Image",
    "fal-ai/flux/schnell": "FLUX.1 schnell",
    "fal-ai/flux/dev": "FLUX.1 dev",
    "fal-ai/flux-2": "FLUX.2 dev",
    "google/nano-banana-3": "Nano Banana 3",
    "microsoft/mai-image-2.7/text-to-image": "MAI-Image-2.7",
    "bytedance/seedream/v5.5/text-to-image": "Seedream 5.5",
    "fal-ai/bytedance/seedream/v4/text-to-image": "Seedream 4.0",
    "bytedance/seedream/v5/lite/text-to-image": "Seedream 5.0 Lite",
    "fal-ai/bytedance/seedream/v4.5/text-to-image": "Seedream 4.5",
}
HOST = "127.0.0.1"
PORT = 8000
IMAGE_FILENAME = r"[0-9a-f-]{36}\.png"


def history_entries():
    entries = []
    for path in OUTPUT_DIR.glob("*.png"):
        if not re.fullmatch(IMAGE_FILENAME, path.name):
            continue
        try:
            modified = path.stat().st_mtime
        except OSError:
            continue
        try:
            metadata = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            metadata = None
        if not isinstance(metadata, dict) or not isinstance(metadata.get("prompt"), str):
            metadata = {}
        model = metadata.get("model")
        entries.append({
            "preview": f"/images/{path.name}",
            "download": f"/download/{path.name}",
            "created_at": metadata.get("created_at") or datetime.fromtimestamp(modified, timezone.utc).isoformat(),
            "prompt": metadata.get("prompt"),
            "provider": metadata.get("provider"),
            "model": model,
            "model_name": MODEL_NAMES.get(model, model) if isinstance(model, str) else None,
            "disable_safety_checker": metadata.get("disable_safety_checker", False),
            "safety_tolerance": metadata.get("safety_tolerance"),
        })
    return sorted(entries, key=lambda entry: str(entry["created_at"]), reverse=True)


class ImageApp(BaseHTTPRequestHandler):
    def send_content(self, status, content_type, body, *, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_content(status, "application/json", json.dumps(data).encode())

    def do_GET(self):
        if self.headers.get("Host") != f"{HOST}:{self.server.server_port}":
            self.send_error(403)
            return
        if self.path == "/":
            options = []
            for provider, models in PROVIDER_MODELS.items():
                for model in models:
                    selected = " selected" if model == DEFAULT_MODELS["fal"] else ""
                    safety_option = " data-safety-option" if model in SAFETY_CHECKER_MODELS else ""
                    tolerance_option = " data-safety-tolerance" if model == REPLICATE_FLUX_31_IMAGE else ""
                    label = MODEL_NAMES.get(model, model)
                    options.append(
                        f'<option value="{escape(model)}" data-provider="{provider}"'
                        f'{selected}{safety_option}{tolerance_option}>{escape(label)}</option>'
                    )
            template = Path(__file__).with_name("image_app.html").read_text(encoding="utf-8")
            html = template.replace("<!-- MODEL_OPTIONS -->", "\n".join(options))
            html = html.replace("{{PROMPT_LIMIT}}", str(MAX_PROMPT_LENGTH))
            tolerance_options = [
                f'<option value="{value}"{" selected" if value == 4 else ""}>{value}</option>'
                for value in FLUX_31_SAFETY_TOLERANCES
            ]
            html = html.replace("<!-- TOLERANCE_OPTIONS -->", "\n".join(tolerance_options))
            self.send_content(200, "text/html; charset=utf-8", html.encode())
            return

        if self.path == "/history":
            self.send_json(200, {"entries": history_entries()})
            return

        match = re.fullmatch(rf"/(images|download)/({IMAGE_FILENAME})", self.path)
        if match:
            route, name = match.groups()
            try:
                image = (OUTPUT_DIR / name).read_bytes()
            except OSError:
                self.send_error(404)
            else:
                self.send_content(200, "image/png", image, filename=name if route == "download" else None)
            return
        self.send_error(404)

    def do_POST(self):
        if self.path != "/generate":
            self.send_error(404)
            return
        host = f"{HOST}:{self.server.server_port}"
        if self.headers.get("Host") != host or self.headers.get("Origin", f"http://{host}") != f"http://{host}":
            self.send_json(403, {"error": "Open the app at its local address."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Send a JSON request."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError("Invalid request length")
            data = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError):
            self.send_json(400, {"error": "Send a valid JSON request."})
            return
        if not isinstance(data, dict):
            self.send_json(400, {"error": "Send a JSON object."})
            return
        prompt = data.get("prompt")
        model = data.get("model")
        provider = data.get("provider", "fal")
        disable_safety_checker = data.get("disable_safety_checker", False)
        safety_tolerance = data.get("safety_tolerance")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_LENGTH:
            self.send_json(400, {"error": f"Enter a prompt within {MAX_PROMPT_LENGTH:,} characters."})
            return
        if not isinstance(provider, str) or provider not in PROVIDER_MODELS:
            self.send_json(400, {"error": "Select a supported provider."})
            return
        if not isinstance(model, str) or model not in PROVIDER_MODELS[provider]:
            self.send_json(400, {"error": "Select a model supported by the chosen provider."})
            return
        if not isinstance(disable_safety_checker, bool):
            self.send_json(400, {"error": "The safety checker option must be a boolean."})
            return
        if disable_safety_checker and model not in SAFETY_CHECKER_MODELS:
            self.send_json(400, {"error": "The selected model does not support this safety checker option."})
            return
        if error := credential_error(provider):
            self.send_json(503, {"error": f"Please {error}, then restart the app."})
            return
        try:
            name = generate_image(
                prompt.strip(), model, provider=provider, disable_safety_checker=disable_safety_checker,
                safety_tolerance=safety_tolerance,
            ).name
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        except RuntimeError as error:
            self.send_json(502, {"error": str(error)})
            return
        self.send_json(200, {"preview": f"/images/{name}", "download": f"/download/{name}"})


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), ImageApp) as server:
        print(f"Open http://{HOST}:{PORT} in your browser.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
