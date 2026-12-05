# Lessons learned: build an EXE from a PEP 723 script with uv and PyInstaller, without the bootstrapper

DRAFT (Item 134), first push. The only recipe here is the unverified sample the maintainer pasted from a third-party tool. It is in the
doc on purpose so that Windows CI shows what it really does before any recipe is written. The verified recipes replace it.

<!-- recipe: header -->
```powershell
irm https://astral.sh/uv/install.ps1 | iex
$script = "solve_my_probs.py"
$python = (uv workspace metadata --script $script --output-version preview | ConvertFrom-Json).requires_python
uv venv --python $python .venv
uv export --script $script --format requirements-txt --no-emit-project -o requirements.txt
uv pip install --python .venv\Scripts\python.exe -r requirements.txt pyinstaller
& .\.venv\Scripts\pyinstaller.exe --clean --noconfirm --onefile $script
```
