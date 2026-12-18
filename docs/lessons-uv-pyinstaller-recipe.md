# Lessons learned: building a one-file EXE from a PEP 723 script in five lines of PowerShell

**Status: a human-readable reference page, not a specification.** It is not part of the README and nothing in
`run_setup.bat` depends on it. It exists because the bootstrapper does a great deal more than most people need
when all they want is "take this one script and give me an EXE", and a short recipe is easier to copy, read and
trust than the 150 KB batch file. Every recipe below is run as written, on a Windows runner, by
`tests/selfapps_uv_recipe.ps1` (the rows `self.uvrecipe.*`), which reads the code blocks straight out of this
file, so this page cannot quietly drift from what was proven.

## What the recipes do, and what they refuse to do

They take a script such as `solve_my_probs.py`, get uv, make a throwaway environment, install the script's
dependencies plus PyInstaller, and call `pyinstaller --onefile`. They deliberately:

- **never run your script.** PyInstaller reads the imports without running the program. (The test proves it: the
  fixture program writes a marker file as its first statement, and the marker must not exist after the build.)
- **never edit your files.** The PEP 723 header, `requirements.txt` and `runtime.txt` are yours.
- **never hard-code the Python version.** It is read from the header (or from `runtime.txt`), so a pin is observed
  and a range is resolved by uv.
- **keep PyInstaller out of your header.** It is a dependency of this pipeline, not of your code, so it is
  installed next to your dependencies and never written anywhere.
- **never call the bootstrapper.** `run_setup.bat` is the right tool when you want the full experience; these are
  for when you want one small, readable step.

The example header used by the test and by the examples below is made up, in the shape the bootstrapper's own
write-back produces (no VISA packages):

```
# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = [
#     "openpyxl~=3.1.2",
#     "pandas~=2.2.3",
#     "pyserial~=3.4",
# ]
# ///
```

## What a run overwrites

A recipe is meant for a folder that holds your script (and your `requirements.txt` and `runtime.txt`, if you have them) and
nothing else you made by hand. Run in a folder with more in it, it changes two things:

- **`.venv`** (recipes 1 to 3): `uv venv --clear` deletes an existing `.venv` in the script folder and makes a new one, so anything
  installed into it by hand is lost. To keep one, run the recipe in a new folder (copy the script, `requirements.txt` and
  `runtime.txt` there). The shortest form makes no `.venv` and leaves an existing one alone.
- **`solve_my_probs.spec`**: PyInstaller replaces a spec file that already exists, because the recipes build from the script and
  write the spec every time; they never read one. Keep a customized spec under another name (for example
  `solve_my_probs.custom.spec`).

A build also replaces `dist\solve_my_probs.exe`, and `--clean` empties PyInstaller's cache and the `build` folder.

## Recipe 1: the PEP 723 header is the only input

<!-- recipe: header -->
```powershell
irm https://astral.sh/uv/install.ps1 | iex; $env:Path = "$HOME\.local\bin;$env:Path"   # get uv, and use it in this window
$py = uv python find --managed-python --script solve_my_probs.py                       # the Python the header asks for (fetched if needed)
uv venv --clear --python $py .venv                                                     # a throwaway environment next to the script
uv pip install --python .venv -r solve_my_probs.py pyinstaller                         # the header's dependencies, plus the pipeline-only PyInstaller
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile solve_my_probs.py        # build; the script itself is never run
```

The result is `dist\solve_my_probs.exe`. Delete `.venv` and `build` whenever you like, and the `.spec` file too unless you customized
it. A recipe deletes an existing `.venv` and replaces an existing `.spec` file: see What a run overwrites.

## Recipe 2: a requirements.txt already exists

Use it instead of the header. Nothing is generated. The same warning applies: see What a run overwrites.

<!-- recipe: reqtxt -->
```powershell
irm https://astral.sh/uv/install.ps1 | iex; $env:Path = "$HOME\.local\bin;$env:Path"   # get uv, and use it in this window
uv venv --clear --managed-python .venv                                                 # newest managed Python; add a runtime.txt (recipe 3) to choose
uv pip install --python .venv -r requirements.txt pyinstaller                          # your requirements, plus the pipeline-only PyInstaller
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile solve_my_probs.py        # build; the script itself is never run
```

## Recipe 3: requirements.txt and a runtime.txt

`runtime.txt` (`python-3.12.4` or `3.12`) names the version, and the bootstrapper's rule is that it wins over a
range in a header (README REQ-004.3), so this recipe lets it win too. Only the minor version is used, as the
bootstrapper does. The first two numbers of the file are the version (`python-3.12.x` is read as `3.12`); a file with
no version in it (`latest`, an empty file, `python-3`) stops the recipe at that line with `runtime.txt names no Python
version`, before anything is made, when the recipe is run as a script. If you paste the lines one at a time, stop at
the first red message: PowerShell goes on to the next pasted line after an error. See What a run overwrites for the files this
recipe deletes or replaces.

<!-- recipe: runtime -->
```powershell
irm https://astral.sh/uv/install.ps1 | iex; $env:Path = "$HOME\.local\bin;$env:Path"   # get uv, and use it in this window
$py = [regex]::Match("$(Get-Content runtime.txt -Raw)", '\d+\.\d+').Value; if (-not $py) { throw 'runtime.txt names no Python version' }   # python-3.12.4 -> 3.12
uv venv --clear --managed-python --python $py .venv                                    # a throwaway environment on that Python
uv pip install --python .venv -r requirements.txt pyinstaller                          # your requirements, plus the pipeline-only PyInstaller
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile solve_my_probs.py        # build; the script itself is never run
```

## The shortest form: no environment folder at all

uv can build the environment, run one command in it and throw it away. Same inputs as recipe 1, three lines, and
no `.venv` is left behind (and an existing one is not touched). It still writes `solve_my_probs.spec` over an existing one: see What a
run overwrites.

<!-- recipe: short -->
```powershell
irm https://astral.sh/uv/install.ps1 | iex; $env:Path = "$HOME\.local\bin;$env:Path"   # get uv, and use it in this window
$py = uv python find --managed-python --script solve_my_probs.py                       # the Python the header asks for (fetched if needed)
uv run --no-project --managed-python --python $py --with-requirements solve_my_probs.py --with pyinstaller pyinstaller --noconfirm --clean --onefile solve_my_probs.py
```

## The two-line example in the README: what it does and does not give you

The README's "true-to-life example" is `irm https://astral.sh/uv/install.ps1 | iex` followed by
`uvx autopep723 solve_my_probs.py`. That runs the script with its imports installed, which is what that example is
for. It is **not** a way to get an environment PyInstaller can use, even when running the script is fine:

- the environment is a temporary one in uv's cache, not a folder next to your script, and it is gone afterwards;
- PyInstaller is not in it, and it is not a dependency of your code, so it would not go into the header either.

So running the script first does not shorten the build: you need one more command whether or not you are willing to
run the code, and the recipes above are that command (in one line, in the short form). Running the script is only
a reason to prefer them when you do not want it to run (it may talk to an instrument, write files, or take hours).

## Known limits compared with the bootstrapper

These recipes are the middle of the bootstrapper's job, not all of it. Not covered, on purpose:

- no Miniconda, embedded Python or system Python fallback: if uv cannot be installed or cannot fetch a Python, there is no other way to get one;
- a failed command does not stop the recipe: Windows PowerShell 5.1 goes on to the next line after a `uv` or `pyinstaller.exe` command exits with an
  error, so a failed `uv venv` or `uv pip install` is followed by the remaining lines, which fail with their own later messages. Read the first red
  message, and treat the build as done only when the `pyinstaller.exe` line itself finished without an error (`$LASTEXITCODE` is 0 straight after
  it). The file is not the sign: an EXE that an earlier run left in `dist\solve_my_probs.exe` passes a check for the file even when a `uv` line failed
  before PyInstaller started, so delete it before a repeat run. Guarding each line with `if ($LASTEXITCODE) { throw ... }` would double the five
  lines these recipes are meant to stay within; `tests/selfapps_uv_recipe.ps1` ends the recipe with `exit $LASTEXITCODE` and judges the exit code
  and the EXE, in a folder with no earlier build, for the same reason;
- a recipe deletes an existing `.venv` and replaces an existing `solve_my_probs.spec` and `dist\solve_my_probs.exe`: nothing is kept or asked,
  see What a run overwrites;
- no retries or offline checks for the downloads, no 502 handling, no proxy hints;
- no heuristics for packages the scan cannot see (an Excel engine behind `pandas.read_excel`, a package loaded by a computed name),
  no `--hidden-import` or `--collect-submodules` repair, no native-DLL bundling, no warn-file reading: if PyInstaller misses a
  module, the EXE fails when it is run and you add the flag by hand;
- no check that the EXE starts: the bootstrapper runs it once, with a time limit, and says what happened;
- no Nuitka fallback, no optimized build, no antivirus-safer build path;
- no merge of several dependency lists: pick one input per recipe; a header and a requirements.txt that disagree are not reconciled;
- `runtime.txt` is read for its first `N.N` only: no checking that the version exists, no `==` or range syntax, and a line with no version stops the recipe (see recipe 3);
- an open-ended `requires-python` such as `>=3.12` takes the newest Python uv knows, which may have no wheel yet for an old pin;
- a `requires-python` pin like `==3.13` prints a warning from uv and works; it is not an error.

## Things that went wrong on the way to these five lines

- the uv installer does not change the PATH of the window it was started from: a second `uv` command fails with
  "uv is not recognized" until the `$env:Path` part is added (that is why the first line has two statements; the
  first Windows run of the third-party sample, which had no such part, failed exactly there);
- `uv venv` refuses to reuse an existing `.venv` unless told to, hence `--clear`;
- the third-party sample this page started from used `uv workspace metadata --script ... --output-version preview` and
  `uv export --script ... --no-emit-project`; the first is experimental and absent from older uv, the second does not
  accept those flags together on current uv. `uv python find --script` and `uv pip install -r <script>` do the same job
  with plain, supported commands, and `uv pip install -r` accepts a PEP 723 script directly, so nothing needs generating;
- a Windows PowerShell 5.1 child started from PowerShell 7 can inherit PowerShell 7's module folders and then fail in
  `Expand-Archive`; the test resets them. A person at a normal prompt is unaffected.
