# fal.ai image generation CLI

Run this PowerShell setup from the project directory with Python installed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set your [fal.ai API key](https://fal.ai/dashboard/keys) for the current PowerShell session. The prompt masks the pasted value.

```powershell
$falKey = Read-Host "fal.ai API key" -AsSecureString
$env:FAL_KEY = [System.Net.NetworkCredential]::new('', $falKey).Password
Remove-Variable falKey
```

Generate an image.

```powershell
.\.venv\Scripts\python.exe generate.py "A lakeside cabin at dawn"
```

The command defaults to [FLUX.1 schnell](https://fal.ai/models/fal-ai/flux/schnell/api). Use `--model` to select [FLUX.1 dev](https://fal.ai/models/fal-ai/flux/dev/api), or run `generate.py --help` with the same Python executable to list supported endpoint IDs.

```powershell
.\.venv\Scripts\python.exe generate.py "A lakeside cabin at dawn" --model fal-ai/flux/dev
```

Both models are requested at a fixed 1024 × 1024. The command checks the PNG dimensions before saving and prints the absolute path in `outputs/`. Each invocation submits one generation to your fal.ai account.
