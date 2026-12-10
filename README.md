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

The command uses [FLUX.1 schnell](https://fal.ai/models/fal-ai/flux/schnell/api) and prints the absolute path to the PNG in `outputs/`. Each invocation submits one generation to your fal.ai account.
