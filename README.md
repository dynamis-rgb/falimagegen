# Image generation CLI and browser app

Run this PowerShell setup from the project directory with Python installed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## PowerShell API credentials

Set both variables to switch between providers in the same session. If you only use one provider, run its block. PowerShell masks the pasted values. Set the variables in the same window where you run the CLI or start the browser server. Repeat the setup when you open a new PowerShell session.

### fal.ai

Create or copy a key from the [fal.ai keys dashboard](https://fal.ai/dashboard/keys).

```powershell
$falKey = Read-Host "fal.ai API key" -AsSecureString
$env:FAL_KEY = [System.Net.NetworkCredential]::new('', $falKey).Password
Remove-Variable falKey
```

### Replicate

Create or copy a token from the [Replicate API tokens page](https://replicate.com/account/api-tokens).

```powershell
$replicateToken = Read-Host "Replicate API token" -AsSecureString
$env:REPLICATE_API_TOKEN = [System.Net.NetworkCredential]::new('', $replicateToken).Password
Remove-Variable replicateToken
```

## CLI

Generate an image.

```powershell
.\.venv\Scripts\python.exe generate.py --prompt "A lakeside cabin at dawn"
```

You can also supply the prompt as a positional argument. The CLI and browser app accept up to 4,000 characters per prompt for every model.

The command defaults to [FLUX.1 schnell](https://fal.ai/models/fal-ai/flux/schnell/api). Use `--model` to select another supported endpoint. Run `generate.py --help` with the same Python executable to see the choices.

```powershell
.\.venv\Scripts\python.exe generate.py --model google/nano-banana-3 --prompt "A lakeside cabin at dawn"
```

The command saves a 1024 × 1024 PNG and prints its absolute path in `outputs/`. Each invocation submits one generation to the selected provider.

## Browser interface

After setting the credentials for the providers you want to use, start the local server in the same PowerShell window.

```powershell
.\.venv\Scripts\python.exe web_app.py
```

Open [Image Studio](http://127.0.0.1:8000), enter a prompt, select a model, and click **Generate image**. The page previews one result at a time and offers a PNG download. Each successful generation is also saved in `outputs/`. Stop the server with Ctrl+C.

**Generation history** shows saved images from newest to oldest. New browser and CLI generations store the prompt, provider, model, and safety settings in a JSON file beside the PNG in `outputs/`. From the browser, open an image, copy its prompt, or reuse its settings. Earlier PNGs appear with their saved date and an unavailable prompt.

**Disable safety checker** is available for Seedream models on fal.ai and Seedream 4.5 on Replicate. It starts unchecked and uses the provider default. When checked, fal.ai receives `enable_safety_checker: false` and Replicate receives `disable_safety_checker: true`. fal requires account authorization to honor that setting. [fal Seedream API](https://fal.ai/models/bytedance/seedream/v5.5/text-to-image/api) · [Replicate Seedream 4.5 schema](https://replicate.com/bytedance/seedream-4.5/api/schema)

## Replicate

In Image Studio, select **Replicate** in the **Provider** dropdown, then choose **FLUX.1 schnell** (default), **Seedream 4.5**, **Seedream 5 Pro**, **Kling Image 4.0**, **Wan 2.7 Image**, or **FLUX 3.1 Image**.

```powershell
.\.venv\Scripts\python.exe generate.py --provider replicate --model bytedance/seedream-4.5 --prompt "A lakeside cabin at dawn"
.\.venv\Scripts\python.exe generate.py --provider replicate --model bytedance/seedream-5-pro --prompt "A lakeside cabin at dawn"
.\.venv\Scripts\python.exe generate.py --provider replicate --model kwaivgi/kling-v4-image --prompt "A lakeside cabin at dawn"
.\.venv\Scripts\python.exe generate.py --provider replicate --model wan-video/wan-2.7-image --prompt "A lakeside cabin at dawn"
.\.venv\Scripts\python.exe generate.py --provider replicate --model black-forest-labs/flux-3.1-image --prompt "A lakeside cabin at dawn"
```

The CLI defaults to fal.ai. Both providers save 1024 × 1024 PNGs to `outputs/`. For Seedream 4.5, the app requests 2048 × 2048 and downsizes the result locally. [Replicate Seedream 4.5 schema](https://replicate.com/bytedance/seedream-4.5/api/schema)

Seedream 5 Pro uses standard text-to-image mode with a square `1K` request. Larger square results are resized locally. The app uses Replicate's default moderation for this model. [Replicate Seedream 5 Pro schema](https://replicate.com/bytedance/seedream-5-pro/api/schema)

Kling Image 4.0 generates one square `2k` image per request. The app resizes the result to a 1024 × 1024 PNG. [Replicate Kling Image 4.0 docs](https://replicate.com/kwaivgi/kling-v4-image/readme)

Wan 2.7 Image uses a custom `1024*1024` size and generates one PNG per request. [Replicate Wan 2.7 Image docs](https://replicate.com/wan-video/wan-2.7-image/readme)

FLUX 3.1 Image requests an exact 1024 × 1024 PNG. In the browser, its **Safety tolerance** dropdown offers 1 through 4 and defaults to 4. The CLI uses Replicate's default of 2. [Replicate FLUX 3.1 Image schema](https://replicate.com/black-forest-labs/flux-3.1-image/api/schema)

## fal.ai model reference

Select fal.ai to use these models. Pass the full endpoint ID after `--model` in the CLI. The catalog below also includes endpoint IDs for future integrations.

| Model | CLI option |
| --- | --- |
| FLUX.1 schnell (default) | `--model fal-ai/flux/schnell` |
| FLUX.1 dev | `--model fal-ai/flux/dev` |
| FLUX.2 dev | `--model fal-ai/flux-2` |
| Nano Banana 3 | `--model google/nano-banana-3` |
| MAI-Image-2.7 | `--model microsoft/mai-image-2.7/text-to-image` |
| Seedream 5.5 | `--model bytedance/seedream/v5.5/text-to-image` |
| Seedream 4.0 | `--model fal-ai/bytedance/seedream/v4/text-to-image` |
| Seedream 5.0 Lite | `--model bytedance/seedream/v5/lite/text-to-image` |
| Seedream 4.5 | `--model fal-ai/bytedance/seedream/v4.5/text-to-image` |

Seedream 5.0 Lite and 4.5 generate at 2048 × 2048. The app resizes those results to 1024 × 1024 PNGs before saving.

### Potentially free in the fal dashboard

These entries came from the dashboard's allowance list. Available runs can change, and API calls from this CLI may still be billed. See [fal API pricing](https://fal.ai/pricing).

| Model | Endpoint ID | Task |
| --- | --- | --- |
| Nano Banana 3 | `google/nano-banana-3` | Text to image |
| Nano Banana 3 Edit | `google/nano-banana-3/edit` | Image editing |
| FLUX 3 Klein Base Edit LoRA | `blackforestlabs/flux-3/klein/base/edit-image/lora` | Image editing with LoRA |
| FLUX 3 Klein Text to Image LoRA | `blackforestlabs/flux-3/klein/text-to-image/lora` | Text to image with LoRA |
| Bria RMBG 2.0 | `fal-ai/bria/background/remove` | Background removal |
| SeedVR2 | `fal-ai/seedvr/upscale/image` | Image upscaling |
| Krea 3 Edit | `krea/v3/edit` | Image editing |
| Krea 3 Text to Image | `krea/v3/text-to-image` | Text to image |
| FLUX.3 Klein Image Editing | `blackforestlabs/flux-3/klein/edit-image` | Image editing |
| FLUX.3 Klein | `blackforestlabs/flux-3/klein/text-to-image` | Text to image |
| Birefnet Background Removal V2 | `fal-ai/birefnet/v2` | Background removal |
| Image Outpaint | `fal-ai/image-apps-v2/outpaint` | Outpainting |
| Recraft Crisp Upscale | `fal-ai/recraft/upscale/crisp` | Image upscaling |
| FLUX.2 [klein] 9B | `fal-ai/flux-2/klein/9b` | Text to image |
| Z Image Turbo | `fal-ai/z-image/turbo` | Text to image |

### Other active text-to-image endpoints

This catalog snapshot from December 10, 2026 covers all 182 active endpoints in fal's text-to-image category. Text-to-image entries in the dashboard table above are listed there once. For current availability and request schemas, see the [fal text-to-image catalog](https://fal.ai/explore/text-to-image-apis).

| Model | Endpoint ID |
| --- | --- |
| Boogu Image | `fal-ai/boogu-image` |
| Bria Text-to-Image Base | `fal-ai/bria/text-to-image/base` |
| Bria Text-to-Image Fast | `fal-ai/bria/text-to-image/fast` |
| Bria Text-to-Image HD | `fal-ai/bria/text-to-image/hd` |
| Bytedance Seedream V4 Text To Image | `fal-ai/bytedance/seedream/v4/text-to-image` |
| Bytedance Seedream V4.5 Text To Image | `fal-ai/bytedance/seedream/v4.5/text-to-image` |
| Ernie Image | `fal-ai/ernie-image` |
| Ernie Image Lora | `fal-ai/ernie-image/lora` |
| Ernie Image Lora Turbo | `fal-ai/ernie-image/lora/turbo` |
| Ernie Image Turbo | `fal-ai/ernie-image/turbo` |
| Fibo | `bria/fibo/generate` |
| Fibo 2.0 Generate | `bria/fibo-2/generate` |
| Fibo Bbq Preview | `bria/fibo-bbq-preview/generate` |
| Fibo Gen 1.5 Text to Image | `bria/fibo-gen-1.5/text-to-image` |
| Fibo Lite | `bria/fibo-lite/generate` |
| FLUX 2 | `fal-ai/flux-2` |
| FLUX 2 Flash | `fal-ai/flux-2/flash` |
| Flux 2 Flex | `fal-ai/flux-2-flex` |
| FLUX 2 Lora | `fal-ai/flux-2/lora` |
| Flux 2 Lora Gallery | `fal-ai/flux-2-lora-gallery/ballpoint-pen-sketch` |
| Flux 2 Lora Gallery | `fal-ai/flux-2-lora-gallery/digital-comic-art` |
| Flux 2 Lora Gallery | `fal-ai/flux-2-lora-gallery/satellite-view-style` |
| Flux 2 Lora Gallery | `fal-ai/flux-2-lora-gallery/sepia-vintage` |
| FLUX 2 Lora Gallery Hdr Style | `fal-ai/flux-2-lora-gallery/hdr-style` |
| FLUX 2 Lora Gallery Realism | `fal-ai/flux-2-lora-gallery/realism` |
| Flux 2 Max | `fal-ai/flux-2-max` |
| Flux 2 Pro | `fal-ai/flux-2-pro` |
| FLUX 2 Turbo | `fal-ai/flux-2/turbo` |
| Flux 3 Image | `blackforestlabs/flux-3/text-to-image` |
| FLUX 3 Klein Base Text to Image LoRA | `blackforestlabs/flux-3/klein/base/text-to-image/lora` |
| Flux 3.1 Image | `blackforestlabs/flux-3.1/text-to-image` |
| Flux 3.1 Image Fast | `blackforestlabs/flux-3.1/fast/text-to-image` |
| Flux Kontext Lora | `fal-ai/flux-kontext-lora/text-to-image` |
| Flux Krea Lora | `fal-ai/flux-krea-lora/stream` |
| Flux Lora | `fal-ai/flux-lora/stream` |
| FLUX.1 [dev] | `fal-ai/flux-1/dev` |
| FLUX.1 [dev] | `fal-ai/flux/dev` |
| FLUX.1 [dev] Inpainting with LoRAs | `fal-ai/flux-lora/inpainting` |
| FLUX.1 [dev] with Controlnets and Loras | `fal-ai/flux-general` |
| FLUX.1 [dev] with LoRAs | `fal-ai/flux-lora` |
| FLUX.1 [schnell] | `fal-ai/flux-1/schnell` |
| FLUX.1 [schnell] | `fal-ai/flux/schnell` |
| FLUX.1 Kontext [max] | `fal-ai/flux-pro/kontext/max/text-to-image` |
| FLUX.1 Kontext [pro] | `fal-ai/flux-pro/kontext/text-to-image` |
| FLUX.1 Krea [dev] | `fal-ai/flux-1/krea` |
| FLUX.1 Krea [dev] | `fal-ai/flux/krea` |
| FLUX.1 Krea [dev] with LoRAs | `fal-ai/flux-krea-lora` |
| FLUX.1 SRPO [dev] | `fal-ai/flux-1/srpo` |
| FLUX.1 SRPO [dev] | `fal-ai/flux/srpo` |
| FLUX.2 [klein] 4B | `fal-ai/flux-2/klein/4b` |
| FLUX.2 [klein] 4B Base | `fal-ai/flux-2/klein/4b/base` |
| FLUX.2 [klein] 4B Base LoRA | `fal-ai/flux-2/klein/4b/base/lora` |
| FLUX.2 [klein] 4B LoRA | `fal-ai/flux-2/klein/4b/lora` |
| FLUX.2 [klein] 9B Base | `fal-ai/flux-2/klein/9b/base` |
| FLUX.2 [klein] 9B Base LoRA | `fal-ai/flux-2/klein/9b/base/lora` |
| FLUX.2 [klein] 9B LoRA | `fal-ai/flux-2/klein/9b/lora` |
| FLUX1.1 [pro] | `fal-ai/flux-pro/v1.1` |
| FLUX1.1 [pro] ultra | `fal-ai/flux-pro/v1.1-ultra` |
| FLUX1.1 [pro] ultra Fine-tuned | `fal-ai/flux-pro/v1.1-ultra-finetuned` |
| Gemini 2.5 Flash Image | `fal-ai/gemini-25-flash-image` |
| Gemini 3 Pro Image Preview | `fal-ai/gemini-3-pro-image-preview` |
| Gemini 3.1 Flash Image Preview | `fal-ai/gemini-3.1-flash-image-preview` |
| GPT Image 2 API | `openai/gpt-image-2` |
| GPT Image 2.5 Flare Text to Image | `openai/gpt-image-2.5/flare/text-to-image` |
| GPT Image 2.5 Sunburst Text to Image | `openai/gpt-image-2.5/sunburst/text-to-image` |
| GPT Image 2.6 Flare Text to Image | `openai/gpt-image-2.6/flare/text-to-image` |
| GPT Image 2.6 Sunburst Text to Image | `openai/gpt-image-2.6/sunburst/text-to-image` |
| Grok Imagine Image | `xai/grok-imagine-image` |
| Grok Imagine Image | `xai/grok-imagine-image/quality/text-to-image` |
| Grok Imagine Image 2.0 | `xai/grok-imagine-image/v2.0/text-to-image` |
| Hidream I1 Fast | `fal-ai/hidream-i1-fast` |
| Hidream I1 Full | `fal-ai/hidream-i1-full` |
| Hidream O1 Image | `fal-ai/hidream-o1-image` |
| Hidream O1 Image | `fal-ai/hidream-o1-image/dev` |
| Hunyuan Image | `fal-ai/hunyuan-image/v2.1/text-to-image` |
| Hunyuan Image | `fal-ai/hunyuan-image/v3/text-to-image` |
| Hunyuan Image 3.0 Instruct | `fal-ai/hunyuan-image/v3/instruct/text-to-image` |
| Ideogram 4.6 Text to Image | `ideogram/v4.6` |
| Ideogram Text to Image | `fal-ai/ideogram/v3` |
| Ideogram Transparent | `fal-ai/ideogram/v3/generate-transparent` |
| Ideogram V2 | `fal-ai/ideogram/v2` |
| Ideogram V2 Turbo | `fal-ai/ideogram/v2/turbo` |
| Ideogram V2A | `fal-ai/ideogram/v2a` |
| Ideogram V2A Turbo | `fal-ai/ideogram/v2a/turbo` |
| Ideogram V4.0 Text to Image | `ideogram/v4` |
| Ideogram V4.0q Text to Image (LoRA) | `ideogram/v4/lora` |
| Ideogram V4.5 Text to Image | `ideogram/v4.5` |
| Ideogram Vector | `ideogram/vector/text-to-vector` |
| Illusion Diffusion | `fal-ai/illusion-diffusion` |
| Iris-Z Small Text to Image | `speridlabs/iris-z/small/text-to-image` |
| Iris-Z Small Text to RGB-D | `speridlabs/iris-z/small/text-to-rgbd` |
| Iris-Z Text to Image | `speridlabs/iris-z/text-to-image` |
| Iris-Z Text to RGB-D | `speridlabs/iris-z/text-to-rgbd` |
| Juggernaut Flux Base | `rundiffusion-fal/juggernaut-flux/base` |
| Juggernaut Flux Lightning | `rundiffusion-fal/juggernaut-flux/lightning` |
| Juggernaut Flux Pro | `rundiffusion-fal/juggernaut-flux/pro` |
| Kling Image | `fal-ai/kling-image/o3/text-to-image` |
| Kling Image | `fal-ai/kling-image/v3/text-to-image` |
| Kling Image V4 Long Image | `kling/v4/long-image` |
| Kling Image V4 Text to Image | `kling/v4/text-to-image` |
| Krea 2 Large | `krea/v2/large/text-to-image` |
| Krea 2 Medium | `krea/v2/medium/text-to-image` |
| Krea 2 Medium Text to Image Turbo | `krea/v2/medium/turbo/text-to-image` |
| Krea 2 Text to Image Turbo LoRA | `fal-ai/krea-2/turbo/lora` |
| Krea 2 Text to Image Turbo Style | `fal-ai/krea-2/turbo/style` |
| Krea 2 Turbo | `fal-ai/krea-2/turbo` |
| Krea 3 Text to Image LoRA | `krea/v3/text-to-image/lora` |
| Luma Uni-1 Text to Image | `luma/agent/uni-1/v1/text-to-image` |
| Luma Uni-1 Text to Image Max | `luma/agent/uni-1/v1/max` |
| MAI Image 2.5 Pro (Text to Image) | `microsoft/mai-image-2.5-pro` |
| Mai Image 2.5 Text to Image | `microsoft/mai-image-2.5` |
| MAI-Image-2.7 | `microsoft/mai-image-2.7/text-to-image` |
| MAI-Image-2.7 Flash | `microsoft/mai-image-2.7/flash/text-to-image` |
| Meta Muse Image Text to Image | `meta/muse-image/text-to-image` |
| MiniMax (Hailuo AI) Text to Image | `fal-ai/minimax/image-01` |
| MiniMax H3 Image Highspeed Text to Image | `minimax/h3-image/highspeed/text-to-image` |
| MiniMax H3 Image Text to Image | `minimax/h3-image/text-to-image` |
| MOSS Image | `fal-ai/moss-image` |
| Nano Banana | `fal-ai/nano-banana` |
| Nano Banana 2 | `fal-ai/nano-banana-2` |
| Nano Banana 2.1 | `google/nano-banana-2.1` |
| Nano Banana Lite | `google/nano-banana-lite` |
| Nano Banana Pro | `fal-ai/nano-banana-pro` |
| Nucleus Image | `fal-ai/nucleus-image` |
| PATINA | `fal-ai/patina/material` |
| Phota Text to Image | `fal-ai/phota` |
| Qwen Image | `fal-ai/qwen-image` |
| Qwen Image 2512 | `fal-ai/qwen-image-2512` |
| Qwen Image 2512 | `fal-ai/qwen-image-2512/lora` |
| Qwen Image 3 Text to Image | `alibaba/qwen-image-3/text-to-image` |
| Recraft 20b | `fal-ai/recraft-20b` |
| Recraft V3 | `fal-ai/recraft/v3/text-to-image` |
| Recraft V4 | `fal-ai/recraft/v4/text-to-image` |
| Recraft V4 (Vector) | `fal-ai/recraft/v4/text-to-vector` |
| Recraft V4 Pro | `fal-ai/recraft/v4/pro/text-to-image` |
| Recraft V4 Pro (Vector) | `fal-ai/recraft/v4/pro/text-to-vector` |
| Recraft V4 Styles Pro Text to Image | `recraft/v4/style/pro/text-to-image` |
| Recraft V4 Styles Pro Text to Vector | `recraft/v4/style/pro/text-to-vector` |
| Recraft V4 Styles Text to Image | `recraft/v4/style/text-to-image` |
| Recraft V4 Styles Text to Vector | `recraft/v4/style/text-to-vector` |
| Recraft V4.1 Flash Text to Image | `recraft/v4.1/flash/text-to-image` |
| Recraft V4.1 Text to Image | `fal-ai/recraft/v4.1/text-to-image` |
| Recraft V4.1 Text to Image Pro | `fal-ai/recraft/v4.1/pro/text-to-image` |
| Recraft V4.1 Text to Image Utility | `fal-ai/recraft/v4.1/utility/text-to-image` |
| Recraft V4.1 Text to Vector | `fal-ai/recraft/v4.1/text-to-vector` |
| Recraft V4.1 Text to Vector Pro | `fal-ai/recraft/v4.1/pro/text-to-vector` |
| Recraft V4.1 Utility Text to Image | `fal-ai/recraft/v4.1/utility/pro/text-to-image` |
| Rundiffusion Photo Flux | `rundiffusion-fal/rundiffusion-photo-flux` |
| Sana | `fal-ai/sana` |
| Sana Sprint | `fal-ai/sana/sprint` |
| Sana v1.5 1.6B | `fal-ai/sana/v1.5/1.6b` |
| Sana v1.5 4.8B | `fal-ai/sana/v1.5/4.8b` |
| Seedream | `bytedance/seedream/v5/flash/text-to-image` |
| Seedream | `bytedance/seedream/v5/lite/text-to-image` |
| Seedream 5.0 Pro Text to Image | `bytedance/seedream/v5/pro/text-to-image` |
| Seedream 5.0 Pro US Text to Image | `bytedance/seedream/v5/pro/us/text-to-image` |
| Seedream 5.5 Text to Image | `bytedance/seedream/v5.5/text-to-image` |
| Stable Diffusion 3.5 Large | `fal-ai/stable-diffusion-v35-large` |
| Stable Diffusion with LoRAs | `fal-ai/lora` |
| Stable Diffusion XL | `fal-ai/fast-sdxl` |
| Stable Diffusion XL Lightning | `fal-ai/fast-lightning-sdxl` |
| V4.0q [fast] | `ideogram/v4/fast` |
| V4.0q [instant] | `ideogram/v4/instant` |
| Vidu | `fal-ai/vidu/q2/text-to-image` |
| Wan | `fal-ai/wan/v2.2-5b/text-to-image` |
| Wan | `fal-ai/wan/v2.2-a14b/text-to-image` |
| Wan | `fal-ai/wan/v2.7/pro/text-to-image` |
| Wan | `fal-ai/wan/v2.7/text-to-image` |
| Wan 2.5 Text to Image | `fal-ai/wan-25-preview/text-to-image` |
| Wan v2.2 A14B Text-to-Image A14B with LoRAs | `fal-ai/wan/v2.2-a14b/text-to-image/lora` |
| Wan v2.6 Text to Image | `wan/v2.6/text-to-image` |
| Z Image Base | `fal-ai/z-image/base` |
| Z Image Base Lora | `fal-ai/z-image/base/lora` |
| Z Image Turbo Lora | `fal-ai/z-image/turbo/lora` |
| Z-Image Turbo Seamless Tiling | `fal-ai/z-image/turbo/tiling` |
| Z-Image Turbo Seamless Tiling Lora | `fal-ai/z-image/turbo/tiling/lora` |
