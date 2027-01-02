# Python_vs_Windows

![Armchair Vibe Coded](promo/avc-shield-charcoal-left-purple-right.svg)
[![Batch syntax/run check](https://github.com/mixmansoundude/Python_vs_Windows/actions/workflows/batch-check.yml/badge.svg?branch=main)](https://github.com/mixmansoundude/Python_vs_Windows/actions/workflows/batch-check.yml)
[![CodeQL](https://github.com/mixmansoundude/Python_vs_Windows/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/mixmansoundude/Python_vs_Windows/actions/workflows/codeql.yml)

**Just want the file?** This repo's root has a lot in it -- the one file you actually need is
`run_setup.bat`. Right-click the link below and "Save link as..." (or open it and press Ctrl+S):

**-> [https://raw.githubusercontent.com/mixmansoundude/Python_vs_Windows/main/run_setup.bat](https://raw.githubusercontent.com/mixmansoundude/Python_vs_Windows/main/run_setup.bat) <-**

No git, no terminal, no zip file -- just that one `.bat` file. If that link ever behaves oddly
(some browsers try to "helpfully" convert or preview it), this mirror is republished from `main`
on every push and works the same way: https://mixmansoundude.github.io/Python_vs_Windows/run_setup.bat

**Live diagnostics bundle:** https://mixmansoundude.github.io/Python_vs_Windows/

Prime Directive: With only one or more Python files on a clean Windows 10+ machine with internet, get at least one to run, with all imports installed.

This tool is for beginners or unfamiliar users who have been given Python code and want to get it running, not for maintaining production repositories. It brute-forces a working environment: it discovers dependencies, installs them via the selected provider (uv, conda, or pip), and produces a standalone EXE. Getting the code to run takes priority over preserving outdated constraints.

---

### Why does this exist? (a true-to-life example)

> **You:** Head of Cybersecurity Jim sent me a Python file he AI-vibe-coded to solve all my problems, but I don't know what Python is.
>
> **Me:** Put the Python file in its own folder, open PowerShell in that folder (Shift+right-click -> "Open PowerShell window here"), paste `irm https://astral.sh/uv/install.ps1 | iex` to install uv, restart the terminal, then type `uvx autopep723 solve_my_probs.py`. First run might take a minute or two.
>
> **You:** Wow, that was fast! Worked great once I figured out how to open a terminal for the first time (never doing that again).
>
> *Two hours later...*
>
> **You:** Jim sent me multiple Python files and then won the lottery. It runs for a bit, then says something about `ModuleNotFoundError`. I'm not even sure which file to put in the `uv run` command, and Jim won't get off his yacht to help me. What do I do?
>
> **Me:** Try this [`run_setup.bat`](https://raw.githubusercontent.com/mixmansoundude/Python_vs_Windows/main/run_setup.bat). Brute force is the name of the game. Stand back and give it a minute -- it should figure out something to run for you, once, and only once, by default.

The first exchange is the honest, fast path for anyone who can find a terminal and doesn't mind a one-time restart -- and it's a real, good recommendation for a single self-contained script. The second is what this tool exists for: multiple files, ambiguous entry points, missing dependencies discovered mid-run, and a Jim who is unavailable. See "Why 'Build-First, Run-Once'?" near the end of this README for the deeper reasoning behind that "once, and only once" promise.

---

### Armchair Vibe Coding

> This project was **entirely armchair vibe coded** -- built from a mobile device using conversational AI prompts, without a traditional development setup.

**What is Armchair Vibe Coding?**  
Armchair Vibe Coding is a new workflow where developers build software by interacting with AI tools (like ChatGPT or GitHub Copilot) primarily from mobile devices. It combines the philosophy of **vibe coding** -- coding through natural-language prompts and AI -- with a relaxed, mobile-first posture.

You're not at a desk. You're not opening VS Code. You're on your couch, your bed, a train -- just vibing and coding through AI.

> It's not just code -- it's coding on your terms, powered by AI and creativity, not IDEs and desk chairs.

This repository serves as a proof of concept of this new approach.

---

## TL;DR (Quickstart)

- **Windows 10 (1809+)** or newer.
- **Getting `run_setup.bat`:** Right-click [this direct link](https://raw.githubusercontent.com/mixmansoundude/Python_vs_Windows/main/run_setup.bat) and choose "Save link as...", or use `git clone https://github.com/mixmansoundude/Python_vs_Windows` and copy the file from there -- both now give you the Windows (CRLF) line endings the script needs (this repo enforces that in CI on every change). If you ever land on a copy with the wrong line endings anyway (an old cached download, an editor that "helpfully" re-saved it), the script detects it on startup and tells you exactly how to fix it, rather than failing silently.
- **One Folder per Program:** Create a unique folder for your project (e.g., `universal_paperclip_optimizer` or `solve_world_hunger_v2`).
- **Avoid Conflicts:** To ensure environment integrity, do not mix independent programs in the same folder. Each program should have its own dedicated folder and its own copy of `run_setup.bat`.
- **First run on Windows:** Windows may show "Windows protected your PC" -- click **More info** -> **Run anyway**. If "Run anyway" is absent: right-click the batch -> **Properties** -> check **Unblock** -> **OK** -> run again.
- **Setup:** Put your `.py` files and `run_setup.bat` in that folder, then double-click the `.bat`.
- **Running your app:** The first double-click sets up the environment, builds the app, verifies it, and offers to run it. Double-clicking `run_setup.bat` again later runs the ready app directly and quickly -- no console interaction needed -- rebuilding only if your code changed.
- **Environment Locking:** On the first run, `run_setup.bat` creates or respects a `runtime.txt` to "pin" the Python version. It applies similar logic for dependencies found in `requirements.txt`, `pyproject.toml`, or PEP 723 headers.

---

# Software Requirements Directive

**Intent of this directive.** This document specifies **what must happen** -- the observable,
user-facing outcomes the bootstrapper must guarantee -- stated as high-level and unambiguously as
possible, **independent of the current implementation or CI mechanics**. Test wiring, NDJSON rows,
CI lane behavior, and exact log strings are **implementation detail, not requirements**: they may
illustrate a requirement but never define it. Going forward, when a section is updated it should
trend toward this altitude -- keep the requirement crisp and let mechanism detail live in
**[AGENTS.md](./AGENTS.md)**, the `docs/` notes, or the diagnostics site.

**How requirements are written here.** A section that has been converted opens with its goal, written
with "should", and keeps its `[REQ-nnn]` id. Beneath it, each verifiable requirement is one numbered
"shall" (`REQ-nnn.m`) with a criticality tag (`[critical]`, `[major]` or `[minor]`); the notes after the
shalls explain why and how, and are not requirements. Sections not yet converted keep their older prose
until a change that works on their tests rewrites them; where a numbered shall and older prose differ, the
shall governs. The writing rules are in AGENTS.md, "Writing README requirements".

### Terms

- **program**: the user's Python code in the folder, starting from the entry file.
- **entry file**: the `.py` file the bootstrapper selects to start the program (REQ-002).
- **folder**: the directory that holds `run_setup.bat` and the program.
- **working file**: a file the bootstrapper creates in the folder whose name begins with `~` (REQ-015).
- **selected interpreter**: the Python interpreter of the provider the bootstrapper chose for the run
  (REQ-009).
- **non-interactive run**: a run in which `HP_NONINTERACTIVE` or `HP_CI_LANE` is set in the
  environment. **Interactive run**: any other run, in which the bootstrapper may wait for the user to answer.
  `HP_NONINTERACTIVE` is the documented user control (see Advanced Environment Variables);
  `HP_CI_LANE` is the marker the CI lanes set. Test hooks named `HP_TEST_*` are never part of this
  definition. Some individual prompts read fewer of the two signals than this term lists; those
  differences are tracked in `docs/open-questions.md`.

## [REQ-001] Prime Directive Expanded

**Goal.** A person who has only one or more `.py` files on a clean Windows 10+ machine with internet access
should be able to double-click a **single batch file** and have the Python program run **with all of its
imports installed**.

- **REQ-001.1** [critical] The bootstrapper **shall**, when the user starts `run_setup.bat` in a folder that
  holds `.py` files on a Windows 10 or newer machine with internet access, set up everything the program needs
  and run the program with all of its imports installed, without anything having been installed or configured
  beforehand.
- **REQ-001.2** [major] The bootstrapper **shall**, when the path of the folder contains an accented Latin
  letter (for example e with an acute accent, U+00E9), set up and run the program the same way it does for a
  path of ASCII letters only.
- **REQ-001.3** [minor] The bootstrapper **shall**, before it installs the dependencies and before it builds the
  EXE, print a message that names the step and says it can take a minute or more, and, when Miniconda is the
  provider, do the same before it creates the environment.

> **Notes (non-normative).**
> - REQ-001.3 is one message at the start of each long step, not a repeated sign of life during it
>   (`self.env.smoke.progress`, every lane). The row orders the messages; `tests/test_item137_rows.py` holds that
>   each one stands ahead of its own step in `run_setup.bat`.
> - REQ-001.2 is exercised with the folder `Caf<U+00E9> Test\Jos<U+00E9>` (an accented letter in two
>   components, one with a space). The environment name, and so the EXE name, loses the accented letter
>   (`Jos_.exe`). Characters outside the system code page, and the Miniconda location (REQ-003.2), are not
>   covered by it.
> - Small example programs that exercise REQ-001.1 are in `tests/fixtures/examples`; copy one folder's files next
>   to `run_setup.bat` to try it. CI runs three of them (`self.examples.*`).

## [REQ-002] Entry Selection

**Goal.** A person who starts `run_setup.bat` in a folder with several `.py` files, and has not said which one to
run, should get the file the author most plausibly means as the program, and some file should always run: the
choice should never come out empty. A person who names a file should get that file.

- **REQ-002.1** [major] The bootstrapper **shall**, when the folder holds no `.py` file, print
  `Python file count: 0` and `No Python files detected; skipping environment bootstrap.`
- **REQ-002.2** [major] The bootstrapper **shall**, when the folder holds exactly one `.py` file that REQ-002.13
  does not exclude, run that file.
- **REQ-002.3** [major] The bootstrapper **shall**, when the first argument names a `.py` file in the folder
  (REQ-002.4 and REQ-002.5 say how the name may be spelled), use that file as the entry and apply none of the
  automatic rules REQ-002.10 to REQ-002.12. A fresh cached `dist\<name>.exe` stands for that file only when it was
  built from it (the name recorded in `~fast_check.entry.txt`); otherwise, or with no record, it is rebuilt from the
  named file and one line says why. A run without an argument reuses the fresh EXE whatever file it was built from.
- **REQ-002.4** [major] The bootstrapper **shall** accept the name of that file as typed, with its `.py` extension.
- **REQ-002.5** [major] The bootstrapper **shall**, when the first argument is the name of a `.py` file in the
  folder without its extension (`run_setup.bat main` for `main.py`), use that file.
- **REQ-002.6** [major] The bootstrapper **shall**, when the first argument is not the name of an existing `.py`
  file in the folder, as typed or with `.py` appended, stop before anything is built, installed or run. An existing
  file of another type, a name that is not a file, a folder, and a name with `*` or `?` all fail this test.
- **REQ-002.20** [major] The bootstrapper **shall**, on the stop of REQ-002.6, print
  `Usage: run_setup.bat your_script.py [arguments for your program]`.
- **REQ-002.7** [major] The bootstrapper **shall**, on the stop of REQ-002.6, write state `error` to
  `~bootstrap.status.json`.
- **REQ-002.21** [major] The bootstrapper **shall**, on the stop of REQ-002.6, exit with code 1.
- **REQ-002.8** [major] The bootstrapper **shall**, on the stop of REQ-002.6, leave an existing EXE as it was.
- **REQ-002.9** [major] The bootstrapper **shall**, on the stop of REQ-002.6, release the concurrent-instance lock,
  so that the next run in the folder starts normally.
- **REQ-002.10** [major] The bootstrapper **shall**, when no file is named and the folder holds more than one `.py`
  file, use the first of `main.py`, `app.py`, `run.py` and `cli.py`, in that order, that is present.
- **REQ-002.11** [major] The bootstrapper **shall**, when none of those names is present, use the one `.py` file that
  has a substantive `if __name__ == "__main__":` guard, when exactly one file has. A guard whose body is only
  `pass`, comments, a docstring or `...` is not substantive.
- **REQ-002.12** [major] The bootstrapper **shall**, when REQ-002.10 and REQ-002.11 give no single file, use the
  alphabetically first of the files that have a substantive guard, or of all `.py` files when none has, and log
  `[BOOT] REQ-002: No clear entry found; selecting '<file>' (alphabetical fallback).`
- **REQ-002.13** [major] The bootstrapper **shall not** take a file whose name starts with `~` or `._` as a
  candidate for the entry.
- **REQ-002.14** [minor] The bootstrapper **shall**, in an interactive run that reaches REQ-002.12 with at most nine
  candidates, print a numbered list of the candidates, the file that is used when nothing is typed, and the three
  ways to avoid the question next time (drop a file onto `run_setup.bat`, rename the main script to one of the
  names of REQ-002.10, give exactly one script a `__main__` guard).
- **REQ-002.15** [minor] The bootstrapper **shall**, after the list of REQ-002.14, wait 30 seconds for a number.
- **REQ-002.22** [minor] The bootstrapper **shall**, when no number is typed within that wait, use the alphabetical
  default of REQ-002.12.
- **REQ-002.16** [minor] The bootstrapper **shall**, when the user types the number of a listed file within that
  wait, use that file.
- **REQ-002.17** [minor] The bootstrapper **shall**, in an interactive run that reaches REQ-002.12 with more than
  nine candidates, use the alphabetical default.
- **REQ-002.23** [minor] The bootstrapper **shall**, in an interactive run that reaches REQ-002.12 with more than
  nine candidates, print no list.
- **REQ-002.24** [minor] The bootstrapper **shall**, in an interactive run that reaches REQ-002.12 with more than
  nine candidates, print the three ways of REQ-002.14.
- **REQ-002.18** [major] The bootstrapper **shall**, in a non-interactive run that reaches REQ-002.12, ask no entry
  question.
- **REQ-002.25** [major] The bootstrapper **shall**, in a non-interactive run that reaches REQ-002.12, use the
  alphabetical default of REQ-002.12.
- **REQ-002.19** [minor] The bootstrapper **shall** ask the question of REQ-002.14 at most once in a run.
- **REQ-002.26** [minor] The bootstrapper **shall** use the file that the question of REQ-002.14 selected, whether
  the user chose it or the default was taken, in every later step of that run.
- **REQ-002.27** [major] The bootstrapper **shall not** take a test module as a candidate of REQ-002.11 or
  REQ-002.12 when the folder holds a `.py` file that is not one. A test module is a file named `test_<name>.py` or
  `<name>_test.py` whose source imports `unittest` or `pytest`.
- **REQ-002.28** [minor] The bootstrapper **shall**, when every `.py` file of the folder is a test module, apply
  REQ-002.11 and REQ-002.12 to all of them, so that some file still runs.
- **REQ-002.29** [major] The bootstrapper **shall**, when the folder holds no `.py` file and the
  `[project.scripts]` section of its `pyproject.toml` names exactly one target whose package is a folder here with an
  `__init__.py`, write a launcher file that starts that target.
- **REQ-002.30** [major] The bootstrapper **shall** use the launcher file of REQ-002.29 as the one `.py` file of
  REQ-002.2.
- **REQ-002.41** [major] The bootstrapper **shall**, when the folder holds no `.py` file and REQ-002.29 or REQ-002.31 would write a
  launcher file in its folder `src` if the `pyproject.toml` file were there too, name the folder `src` and the files to copy into it.
- **REQ-002.42** [minor] The bootstrapper **shall not**, with the message of REQ-002.41, name another folder to run from.
- **REQ-002.31** [major] The bootstrapper **shall**, when the folder holds no `.py` file, REQ-002.29 wrote no
  launcher file, and exactly one folder here holds both an `__init__.py` and a `__main__.py`, with a name that is an
  ASCII Python identifier and not a Python keyword, write a launcher file that runs that package as
  `python -m <package>` does.
- **REQ-002.32** [major] The bootstrapper **shall** use the launcher file of REQ-002.31 as the one `.py` file of
  REQ-002.2.
- **REQ-002.40** [minor] The bootstrapper **shall**, when the folder holds a Jupyter notebook (`.ipynb`) and no
  `.py` file, and the message of REQ-002.41 is not given, say how to save the notebook as a `.py` file.
- **REQ-002.33** [major] The bootstrapper **shall**, for the alphabetical default of REQ-002.12, skip a candidate
  file that another candidate file of the folder imports, unless skipping would leave no candidate.
- **REQ-002.34** [minor] The bootstrapper **shall** log each file that REQ-002.33 skips.
- **REQ-002.35** [major] The bootstrapper **shall**, when it tells the user about a `__main__.py` file whose folder
  holds an `__init__.py`, give the folder above the top package as the folder to run setup from, and give no folder
  inside a package as one.
- **REQ-002.36** [major] The bootstrapper **shall**, when it tells the user about such a file and the `.py` files and
  package folders of the folder of REQ-002.35 do not let REQ-002.31 write a launcher file for this package, say that it
  cannot start the package by itself.
- **REQ-002.37** [major] The bootstrapper **shall**, when it says that it cannot start the package by itself, say that a
  `.py` file that starts the package can be run with setup in the folder of REQ-002.35.

> **Notes (non-normative).**
> - Order of precedence, highest first: a named file (REQ-002.3), `main.py`, `app.py`, `run.py` and `cli.py`, the
>   sole substantive guard, the picker (an interactive run only), the alphabetical default.
> - A dropped file is the first argument. The arguments after it belong to the program (REQ-026). The first
>   argument is checked before the cached-EXE fast path, so a missing entry file never makes the bootstrapper start
>   a good EXE with the wrong arguments and discard it (backlog Item 67).
> - REQ-002.7 to REQ-002.9 and REQ-002.21 also hold on the stop of REQ-011.1. A name without `.py` is logged as
>   `[INFO] REQ-002: first argument had no .py extension; using the .py file of that name.`
> - The guard is looked for at the top level of the file: a guard inside a function or a class does not count, and
>   neither does the text `__main__` in a string or a comment. A file that does not parse has no guard. A leading UTF-8
>   byte order mark (Windows PowerShell 5.1 and older Notepad write one) is ignored, for the guard and for REQ-002.27.
> - `find_entry` exits with code 3 when it uses the alphabetical default; the batch file reads that code to decide
>   whether to offer the list of REQ-002.14.
> - The 30 seconds of REQ-002.15 are the `HP_PICK_T` setting of `:pick_entry_interactive`; the test setting
>   `HP_TEST_FORCE_PICKER` shortens it to 2 seconds, which is what the rows of the picker use to stay fast. One row,
>   `self.entry.picker.wait` (backlog Item 133), runs a bootstrap with none of the three non-interactivity signals of
>   REQ-018.9 and no test setting, types nothing, and measures the time from the picker's first line to the logged
>   choice, which must be the full 30 seconds; its control, `self.entry.picker.wait.control`, runs the same folder with
>   the test setting and must see the 2 seconds.
>   The bootstrapper chooses the entry file twice in one run (before the dependency phase and again before the
>   build); `:pick_entry_interactive` keeps the answer in `HP_PICKED_ENTRY` so that the second choice does not ask
>   again (backlog Item 109).
> - REQ-002.20 to REQ-002.26 were split out of REQ-002.6, REQ-002.7, REQ-002.15, REQ-002.17, REQ-002.18 and
>   REQ-002.19 so that each id states one obligation; each sits next to the shall it came from, and the older ids
>   keep their first obligation.
> - REQ-002.27 and REQ-002.28 (backlog Item 125): a folder with `weather.py` and a `test_weather.py` that ends in
>   `unittest.main()` used to take the test runner as the program, because both files have a guard and the
>   alphabetical rule of REQ-002.12 puts `test_weather.py` first; with a library `calc.py` and a `calc_test.py`
>   the test file was the one file with a guard, so it won by REQ-002.11. Only a file that is named like a test
>   and also imports `unittest` or `pytest` is set aside: a script called `test_scope.py` that drives an
>   instrument and imports neither stays a candidate, and so do `test.py` and `tests.py`. A named file
>   (REQ-002.3), `main.py`, `app.py`, `run.py` and `cli.py` (REQ-002.10) and a folder with one `.py` file
>   (REQ-002.2) are not affected, and the list of REQ-002.14 still shows the test modules, so a person who wants
>   to run one can type its number. A test module that does not parse is not a test module.
> - REQ-002.29: a project downloaded from GitHub as a whole (the real-world program `pyjokes`, row
>   `self.realworld.pyjokes_repo`) keeps its code in a package folder with relative imports and declares its command
>   only in `pyproject.toml`, for example `pyjokes = "pyjokes.cli:main"`. Copying `run_setup.bat` into the package
>   folder breaks those imports, so the subfolder hint of REQ-002.1 was the wrong advice there. The launcher file of
>   REQ-002.29 is `run_<command>.py`, here `run_pyjokes.py`, with a comment line and three lines of code (`import sys`,
>   `from pyjokes.cli import main as _pvw_entry`, `sys.exit(_pvw_entry())`). It is written under a `~` name and renamed
>   only once every line is written, and it stays in the folder, so the next run treats it like any other `.py` file
>   and the person can change it. Two names for one target count as one command.
> - What REQ-002.29 reads: only the lines between the `[project.scripts]` header and the next header, and only a
>   command line of the form `name = "package.module:function"` (double quotes, spaces around `=`, a `#` comment after
>   it allowed). Every line of that section that holds a `=` has to be such a line, or nothing is written, because a
>   line in another spelling (single quotes, a tab, a quoted name) could name a second target. A `scripts` table
>   written inline under `[project]` is not a `[project.scripts]` section, and a `src` layout has no package folder
>   here; neither writes anything, and the run ends as REQ-002.1 says, with its hints. A name or target with a
>   character other than letters, digits, `_`, `.` and `-` is not taken, because the batch file prints both. A
>   `pyproject.toml` that holds a multi-line string (three quotes) or two double quotes side by side writes nothing
>   either, because a line scan cannot tell a header inside such a string from a real one.
> - REQ-002.31: a package that its author starts with `python -m <package>` (the real-world program `site_checker_pkg`,
>   Real Python's `rpchecker`, row `self.realworld.site_checker_pkg`) has its entry in `<package>\__main__.py`, which
>   imports the package's own modules by the package name. Copying `run_setup.bat` into the package folder (the
>   `__main__.py` hint's advice) breaks those imports. The launcher file is `run_<package>.py`: a comment line,
>   `import runpy`, a function `_pvw_bundle` that only imports `<package>.__main__` (as `_pvw_main`, so a package named `__debug__` still parses) and is never called (PyInstaller
>   finds what to bundle by import statements, and `runpy` names the package only as a string; the line carries the
>   comment `# never called; puts the package in the EXE`), and
>   `runpy.run_module("<package>", run_name="__main__", alter_sys=True)`. A folder with only `__main__.py` is not a
>   package and does not count. Two packages that each have one write nothing, and so does a package folder whose name
>   is not an ASCII identifier (`my-tool`, an accented name) or is a keyword (`class`, whose import line would not
>   parse), because the batch file cannot tell whether Python could run it; the run then ends as REQ-002.1 says.
>   Hidden folders count too. A package named `dist` or `__pycache__` also writes nothing, because the EXE reuse
>   check (`tools/fast_check.ps1`) leaves those folders out and would never rebuild the EXE after a change there. A
>   package one folder further down (a `src` layout) gets the message of REQ-002.41 and no launcher. The launcher relies on `runpy`, which a
>   PyInstaller EXE supports. It does not work in a Nuitka build (`PVW_BUILDER`, REQ-009.17, or the fallback when the
>   PyInstaller build fails): Nuitka compiles modules to machine code, and the EXE stops at start with
>   `'nuitka_module_loader' object has no attribute 'get_code'` (seen with Nuitka 4.4.4 on Linux; no Windows row shows
>   it).
> - REQ-002.41 and REQ-002.42 (the tutorial program `src_layout_greeter` of PR #617): the Python Packaging User Guide puts a program in
>   `src\<package>` next to `pyproject.toml`. The older hints named the package folder itself, or a `tests` folder that happens to hold a
>   `.py` file, and the program cannot start from either. The two launcher subroutines answer whether they could start it from `src`
>   (`HP_LOOK_IN`), so nothing is said when they could not. `pyproject.toml`, `requirements.txt` and `runtime.txt` are named when they are
>   there, because setup reads them only in its own folder. A `requirements.txt` with a `-r` or `-c` line gets one more line, because such a
>   path starts at the folder of `requirements.txt`. Rows `self.srchint.*` (`tests/selfapps_src_hint.ps1`, contract-uv lane).
> - REQ-002.33 (backlog Item 136, the `pandas_excel_tutorial` real-world program): a tutorial with `excel_files.py`
>   and the helper module `countries.py` it imports, neither with a guard, ran `countries.py`, which defines a
>   function and prints nothing, because it sorts first. A file counts as imported when another candidate (not a
>   test module, REQ-002.27) has `import <name>` or `from <name> import ...` anywhere in it, a function body included.
>   The rule changes only the default: the run still reaches REQ-002.12, so the list of REQ-002.14 is still offered
>   and still shows every file. The log line of REQ-002.34 is
>   `[BOOT] REQ-002: skipping '<file>' for the default: another file here imports it.` A folder whose EXE was built
>   under the old default keeps running that EXE through the cached-EXE fast path until its sources change; to build
>   the new default, delete the EXE in `dist` and run the bootstrapper again.
> - REQ-002.35 to REQ-002.37 (backlog Item 150): the hint that names a `__main__.py` further down used to say to copy
>   `run_setup.bat` into that file's folder. For a package that cannot work, because the package's own imports need
>   the folder above it. The hint climbs past every folder that holds `__init__.py` and names the first one that
>   does not. It says to copy `run_setup.bat` there only where REQ-002.31 would write a launcher in that folder: no
>   `.py` file of its own, and this package the one folder in it that holds `__init__.py` and `__main__.py`, directly
>   below it. Otherwise it says that setup cannot start the package by itself. The one-folder hint that offers to
>   move `run_setup.bat` next to the scripts leaves out a runnable package for the same reason. The hint reads that
>   folder's `.py` files and package folders, not its `pyproject.toml`: a command declared there (REQ-002.29) still
>   comes first when setup runs in that folder. Rows `self.empty_repo.deep_main_hint_pkg`, `_pkg_nested`,
>   `_pkg_scripts`, `_pkg_here`, `_pkg_two` and `_pkg_badname` show the outcomes, and
>   `self.empty_repo.deep_main_hint` keeps the plain hint for a `__main__.py` in a folder that is not a package.

---

## [REQ-003] Platform & Locations

**Goal.** The bootstrapper should run on Windows 10 (1809) or newer using the `curl` and PowerShell that
Windows ships, should keep everything it installs in writable, non-admin locations, and should start the user's
program from the folder that holds the program, so that a data file the program opens by a relative name is
found on every run.

- **REQ-003.1** [major] The bootstrapper **shall** run on Windows 10 (version 1809) or newer, using the
  `curl` and PowerShell that Windows ships.
- **REQ-003.2** [major] When conda is the selected provider, the bootstrapper **shall** use Miniconda, installed
  under `%PUBLIC%\Documents\Miniconda3`.
- **REQ-003.3** [major] The bootstrapper **shall** create its working files and its build output in the
  folder where it was started.
- **REQ-003.4** [minor] When the bootstrapper is started from a UNC path (`\\server\share\...`), it **shall**
  print a warning that names the UNC path, report `Workspace path invalid`, exit with code 1 and leave the
  folder without a `dist` folder or a setup log.
- **REQ-003.5** [minor] The bootstrapper **shall**, when the path of the folder where it was started is 200
  characters or longer (counting the closing backslash), print a warning that names the length, write the same
  warning to the setup log, and go on with the run.
- **REQ-003.6** [major] The bootstrapper **shall** start every run of the user's program with the folder that
  holds the program's entry file as the working folder.

> **Notes (non-normative).**
> - REQ-003.6 covers every run the bootstrapper itself starts, whichever launch method it uses: the verification
>   run of a fresh build, the run of the cached EXE on the fast path, the run through the Python interpreter, the
>   post-execution checkpoint and the further runs of the elective and repair steps. The entry file is always in
>   the folder where the bootstrapper was started (REQ-011 stops a file from another folder), so this folder is
>   the one of REQ-003.3. A program that opens `config.json` by that bare name therefore finds the file next to
>   its `.py` source on a fresh build and on every later run alike, even though the EXE it runs sits in `dist`.
> - REQ-003.1 is `self.netres.shipped.tools` (`tests/selfapps_net_resilience.ps1`, real lane; its row text is in the REQ-013 tests note). The bootstrapper has no version check of its own, so the row shows the two halves of the shall that can be shown: the runner's build is at or above 17763, and the download code works with only the programs Windows ships on PATH (the System32 `curl.exe` and Windows PowerShell 5.1), not with anything else the runner image happens to carry.
> - REQ-003.2 is `self.env.smoke.minicondafolder` (`tests/selfapps_envsmoke.ps1`, every lane that runs the script;
>   `tests/test_miniconda_folder.py` runs its judging function on synthetic runs). When conda was the selected
>   provider, the interpreter the setup printed has to sit in an environment folder of the Miniconda under `%PUBLIC%`,
>   and its `conda.bat` has to be there. A GitHub runner image holds a Miniconda of its own (`C:\Miniconda3`), which the
>   script's search for `conda.bat` falls back to, so the printed interpreter path, not the presence of a `conda.bat`,
>   is what shows which one was used. Where uv is the provider the row skips; in the conda-only `conda-full` lane a
>   missing provider line fails it.
> - Not covered: a double-click on `dist\<env>.exe` is the user's own launch, which Windows starts in the `dist`
>   folder, and a file located from the program's own path (`__file__`, `sys.argv[0]`) is not affected either way:
>   the EXE's `__file__` points into PyInstaller's temporary extraction folder and `sys.argv[0]` to the EXE.
> - Limitation: UNC/network paths (`\\server\share`) are not supported for reliable bootstrap behavior. The
>   warning of REQ-003.4 recommends mapping the share to a drive letter and running `run_setup.bat` again,
>   which is what the user should do. CMD cannot make a UNC path its current directory, which is why the
>   run stops. The test starts a copy through the runner's own administrative share
>   (`\\localhost\<drive>$\...`).
> - REQ-003.5 exists because `cmd.exe` fails in ways a beginner cannot read once a path nears its 260-character
>   limit, so the warning is the only help the user gets; the run goes on because a path of 200 to 259
>   characters often still works. The test (`self.longpath.near.*`) uses folders of 199, 200 and 215
>   characters, because a default runner cannot enter a path over 260 characters, which left the earlier
>   check (`self.warn.longpath`) skipped on every run.
> - Limitation: Unicode/high-bit characters in key paths are not guaranteed to work across all bootstrap
>   steps. REQ-001.2 covers accented letters in the folder path; other characters are not covered.

---

## [REQ-004] Python Version and Environment Name

**Goal.** A program should run under the Python version its author asked for, when the author asked, and under the
newest Python the selected provider offers when not. The environment of a program folder should have a name that is
made from the folder's name and is safe for every provider, so that the name can be read, typed and used in a file
name.

- **REQ-004.1** [major] The bootstrapper **shall**, when the folder holds a `runtime.txt` that names a Python
  version (`python-3.x.y` or `3.x[.y]`), set up the environment with the minor version that file names.
- **REQ-004.2** [major] The bootstrapper **shall**, when the folder has no usable `runtime.txt` and its
  `pyproject.toml` holds `requires-python`, set up the environment with the newest Python version the selected
  provider has that the range allows.
- **REQ-004.3** [major] The bootstrapper **shall**, when both files name a version, use the version of `runtime.txt`.
- **REQ-004.4** [major] The bootstrapper **shall**, when neither file names a version, let the selected provider
  choose its newest Python version.
- **REQ-004.5** [major] The bootstrapper **shall**, after uv or conda has set up the environment of a folder that
  has no `runtime.txt`, write a `runtime.txt` that names the Python version that was set up as
  `python-<major>.<minor>.<patch>`, and log `[INFO] runtime.txt written: <version>`.
- **REQ-004.6** [major] The bootstrapper **shall** leave an existing `runtime.txt` as it is.
- **REQ-004.7** [major] The bootstrapper **shall** name the environment after the folder, with every character
  outside `A-Z`, `a-z`, `0-9`, `_` and `-` (spaces and dots included) written as `_`.
- **REQ-004.8** [minor] The bootstrapper **shall** write each `&` of the folder name as the word `and` before
  REQ-004.7 is applied (`Sales & Marketing` becomes `Sales_and_Marketing`).
- **REQ-004.9** [major] The bootstrapper **shall** replace a run of hyphens at the start of the name with one `_`.
  Hyphens inside the name stay (`my-app`).
- **REQ-004.10** [major] The bootstrapper **shall** cut a name that is longer than 64 characters to 64 characters
  and remove any `_` and `-` the cut leaves at its end.
- **REQ-004.11** [major] The bootstrapper **shall**, when the name holds nothing but `_` and `-` after the rules above,
  use `env` and log a `[WARN]` that says the name could not be derived.
- **REQ-004.12** [minor] The bootstrapper **shall** log the name it derived as `[INFO] Environment name: <name>`.
- **REQ-004.13** [major] The bootstrapper **shall**, when `runtime.txt` names another minor Python version than the uv or
  conda environment of the folder has, set up that environment again with the version `runtime.txt` names, except for
  a uv environment in the folder that `PVW_WORKSPACE` names.

> **Notes (non-normative).**
> - The version request is read by the embedded `~detect_python.py` (`tools/detect_python.py`): a bare
>   `python-3.12.4` or `3.12.4` in `runtime.txt` is requested as the minor version `3.12`, because the providers pin by
>   minor version; the patch number is not forwarded. A `requires-python` range is translated to the syntax of the
>   provider (`>=3.10,<3.11` becomes `python>=3.10,<3.11` for conda).
> - With no request, conda takes the newest Python on conda-forge, the embedded provider the newest entry of its
>   version table (REQ-009), and uv its newest managed CPython.
> - The embedded, venv and system providers do not write `runtime.txt` (REQ-004.5 names uv and conda). A `runtime.txt`
>   that an earlier run wrote for another provider is removed again when conda goes first (REQ-009, backlog Item 66).
> - REQ-004.13 (`:uv_env_other_python`, `tools/env_state.py`): the hint of REQ-018.53 tells the user to change `runtime.txt`
>   and run again, and until then an environment that existed was reused whatever `runtime.txt` said. A range in
>   `pyproject.toml` is not compared, and a folder that `PVW_WORKSPACE` names is left alone. Rows `self.oldpy.followed`
>   (uv) and `self.oldpy.followed.conda`.
> - The name of REQ-004.7 to REQ-004.11 is the name passed to `conda create -n` and the name of
>   `dist\<name>.exe`. The cut of REQ-004.10 matters most for a folder name heavy in `&`, since the word `and` is
>   longer than the character it replaces.
> - Where each shall is shown: the version rows `self.contract.uv.pyver`, `.pyver.range` and `.pyver.exactpin` (uv) and
>   `self.embed.version.*` (embedded) read the Python that was set up; `pyproject.precedence.writeback` (conda)
>   reads the version written back; `self.envname.*` reads the logged name. REQ-004.3 is shown by
>   `self.contract.uv.pyver.conflict` (a `runtime.txt` of `python-3.12` next to a `pyproject.toml` that asks for
>   `>=3.13` gives a 3.12.x interpreter, while the same `pyproject.toml` alone gives a newer one) and REQ-004.4 by
>   `self.contract.uv.pyver.nopin` (a folder with neither file forwards no version to uv and gets the interpreter that
>   a plain `uv venv` of the same uv gives under the same managed-only preference, which is uv's newest managed CPython);
>   both run in the contract-uv lane, and the conda and embedded providers are not covered for these two shalls.

## [REQ-009] Environment Providers

- **Provider independence:** The bootstrapper cannot depend exclusively on a single provider. It must be able to function with only any one of the REQ-009 providers available (uv alone, conda alone, embedded Python alone, venv alone, or system Python alone). No bootstrap path may hard-require a specific provider to be present.
- UV is the preferred environment provider when available (cached or downloadable), as it is fast and avoids Miniconda download latency. When UV is unavailable or disabled, the bootstrapper falls back to Miniconda (conda provider); if conda also fails, it downloads a checksum-verified embeddable Python build directly from python.org (no admin rights, no pre-existing Python required); if that fails too, it falls back to a local venv built from whatever Python is already on the machine; and as a last resort runs the entry point under any available system Python. Every provider path preserves the Prime Directive -- at least one .py file runs with its imports satisfied.
- Why multiple providers instead of only one?
  - UV is fast and increasingly well-supported; prioritizing it reduces cold-start latency for new users.
  - Conda/Miniconda has deep ecosystem support and reproducible solver behavior; it remains the authoritative provider in CI (cache and conda-full lanes) and the fallback when UV is unavailable.
  - The embedded-Python download covers a gap neither UV, Conda, nor venv can cover alone: when a specific Python version is pinned (`runtime.txt` / `pyproject.toml`) but UV and Conda are both unreachable, fetching a fresh, checksum-verified interpreter is the only way to still honor that pin, rather than silently falling back to whatever (if anything) already happens to be on the machine.
  - venv is a pragmatic fallback for hosts that already have a working ambient Python but where UV, Conda, and the embedded-Python download are all unavailable (e.g., no network at all).
  - The fast path (reusing `dist/<envname>.exe` when non-helper sources are unchanged) sits on top of any provider, regardless of which one created the environment.

  Why do these tiers tend to fail, and what does it mean when a run falls through several in a row?

  | Tier | Depends on | Typical failure causes |
  |------|-----------|------------------------|
  | UV | network reachability, disk write | transient network blip, proxy/TLS interception, antivirus quarantining the fresh binary |
  | Conda (Miniconda) | network (larger download), disk space, installer permissions | interrupted download, an `AllUsers` install permission failure (a `JustMe` retry mitigates this), transient index/repo errors, low disk space |
  | Embedded Python | network (small download), checksum match | corrupted or interrupted download, a stalled connection |
  | Local venv | an ambient Python that already works | no ambient Python at all, a broken/stripped install missing `ensurepip`, execution-policy blocks |
  | System Python | same as venv, plus explicit consent | same as venv, or the user declining the consent prompt |

  Falling through three or more tiers in one run is almost always one shared root cause rather than independent bad luck at each tier: no usable internet (or a proxy/firewall blocking the relevant domains) explains UV, Conda, and Embedded Python failing together, since all three need network; a full disk explains the same three failing together for a different reason; no admin rights mainly affects Conda's `AllUsers` install path and doesn't block any other tier, since none of the rest require elevation; and a locked-down managed image (antivirus blocking new executables, a domain allow-list) produces the same symptom as "no internet" but is a policy failure, not a resource one -- no amount of retrying fixes it. A machine where even a bare `python.exe` can't run at all is rare and correctly out of scope for this bootstrapper.

- [REQ-009] Environment discovery hierarchy (priority order):
  1. **UV** -- if `uv.exe` is available (cached or downloadable), create a `.uv_env` virtual environment using UV for fast dependency installs.
  2. **Conda (Portable / Miniconda)** -- install or reuse Miniconda at `%PUBLIC%\Documents\Miniconda3` (non-admin) and create a named conda env.
  3. **Embedded Python** (fresh-acquisition fallback) -- if Conda is unavailable or fails, download the official python.org embeddable zip (checksum-verified against an embedded SHA256), extract it to a private `~embed_python\` directory, and bootstrap pip into it. Honors a pinned `runtime.txt` / `pyproject.toml` version if one is set: a `requires-python` range resolves to the newest minor in the tier's version table that the range allows, and a request the table cannot satisfy prints a `[WARN]` and uses the nearest end of the table (covered by `self.embed.version.*`); no admin rights and no pre-existing Python required.
  4. **Local venv** (environment-creation fallback) -- if Conda and the embedded-Python download are both unavailable or fail, create a `.venv` virtual environment using whatever `python` / `py` is found on PATH (`python -m venv`). Still isolated, but depends on a pre-existing Python installation to create the env.
  5. **System Python** (final degraded execution mode) -- if no isolated environment can be created, run the entry point directly under the first `python` / `py` on PATH with no env isolation. Dependencies may conflict with system packages. **This tier is reachable in the default (no-flag) run** and is gated **only** by the REQ-014 consent prompt -- never by an opt-in environment variable. The legacy `HP_ALLOW_SYSTEM_FALLBACK` flag is **deprecated as a gate** (accepted but ignored, mirroring `HP_ALLOW_VENV_FALLBACK`). The CI-only `HP_FORCE_CONDA_ONLY` lane still suppresses all non-conda tiers for conda diagnostics.

  **Provider selection criteria (priority order):**

  | Provider | Priority | Notes |
  |----------|----------|-------|
  | UV (`.uv_env`) | 1st | REQ-009 |
  | Conda / Miniconda | 2nd | REQ-009 |
  | Embedded Python | 3rd | REQ-009; fresh-acquisition fallback |
  | Local venv (`.venv`) | 4th | REQ-009; env creation fallback |
  | System Python | 5th | REQ-009; degraded execution mode, no isolation |

  **Provider fallback trigger:** environment-creation failure (e.g., uv venv create fails, Miniconda download fails, the embedded-Python download fails) cascades immediately to the next provider tier. A warnfix hard failure (dependencies still unresolved after the repair loop exhausts) also cascades to the next tier and re-attempts dependency installation there, gated by explicit user consent before the run continues under a different provider (see REQ-005.10, and REQ-014 for the system tier's own consent gate).

  **Provider memory.** The bootstrapper should start each run with the provider most likely to work for the
  program, so that a program that only works on Miniconda does not repeat the failed providers on every run.

  - **REQ-009.9** [major] The bootstrapper **shall**, after a fresh build is verified on the Miniconda provider
    reached through a provider cascade from uv, or after the user confirmed that the program opened and worked
    (REQ-018.29) or that it worked anyway (REQ-018.50), record that provider in `~provider.state.json` in the program folder when the Miniconda tier
    itself ended in state `ok`, whatever state an earlier uv step left; an error on the Miniconda tier records nothing.
  - **REQ-009.26** [major] The bootstrapper **shall**, when an earlier uv step left the run in state `error` and a
    cascade from uv then reaches a pass under REQ-009.9 on the Miniconda provider, end the run with state `ok` and
    say on the console that the run had an error under uv and the program works under Miniconda; when the
    Miniconda tier does not reach such a pass, the run ends with the state the uv step left.
  - **REQ-009.10** [major] The bootstrapper **shall**, when `~provider.state.json` names Miniconda and Miniconda
    is installed, start with Miniconda and not acquire uv, except in a run that reuses a still fresh cached EXE
    (REQ-007.3), which chooses no provider and so reads no record.
  - **REQ-009.11** [major] The bootstrapper **shall**, on every run that starts from the record, state that it
    does and how to go back to the normal provider order (delete `~provider.state.json`).
  - **REQ-009.12** [major] The bootstrapper **shall not** clear the record because `requirements.txt`,
    `pyproject.toml`, `runtime.txt` or a `.py` file changed, or because a run failed.
  - **REQ-009.13** [major] The bootstrapper **shall**, when the record names Miniconda and Miniconda is not
    installed, delete the record, say so and use the normal provider order.
  - **REQ-009.14** [major] The bootstrapper **shall**, when the record cannot be read, ignore it, say so and use
    the normal provider order.
  - **REQ-009.15** [major] The bootstrapper **shall**, when `PVW_PROVIDER` is `conda`, use only the Miniconda
    provider for that run, not cascade after a failure, and neither read nor write the record.
  - **REQ-009.16** [major] The bootstrapper **shall**, when `PVW_PROVIDER` has any other value, stop with one
    message that names the accepted value and does not repeat the given value.

  > **Notes (non-normative).**
  > - Rationale for REQ-009.12 (maintainer decision, 2026-10-17): if it took Miniconda to solve the program once,
  >   the other providers are unlikely to help after an edit, so only the user's deletion of the file, or a
  >   missing Miniconda, resets the record.
  > - A run that reuses a valid cached EXE does not reach provider selection, so the record and `PVW_PROVIDER`
  >   have no effect on it (the same holds for the first-argument checks of REQ-026); REQ-009.10 names that
  >   exception. `self.provider.fastpath` (`tests/selfapps_provider_memory.ps1`) and the order test in
  >   `tests/test_provider_memory.py` hold it.
  > - REQ-009.9 and REQ-009.26 (maintainer decision, 2026-12-17, option B of the former field-feedback open question 2): a program
  >   that only works under Miniconda should stop failing under uv every time it is edited. Before the decision a
  >   build verified on Miniconda after an earlier step set the state to `error` (both builds failed under uv, then
  >   the user chose the Miniconda attempt) recorded nothing, the run reported `error`, and the next run with a stale
  >   EXE started with uv again. The cascade now carries the uv state aside and starts the Miniconda tier from `ok`
  >   (`:cascade_from_uv`); `:pm_carried_resolve` keeps `ok` only for a verified pass on that tier and otherwise puts
  >   the carried state back. `self.provider.remember_after_error` (`tests/selfapps_provider_memory.ps1`, uv lane)
  >   and `PassAfterEarlierError` in `tests/test_provider_memory.py` hold it.

  **Acquiring uv.** When uv is not installed in `~uv_bin`, the bootstrapper downloads the uv archive (REQ-013.1)
  and unpacks it there. A run that downloaded the whole archive and then has no `uv.exe` loses the provider the
  whole flow prefers, so the unpack is a step that has to work and, when it does not, has to say why.

  - **REQ-009.22** [major] The bootstrapper **shall**, when the uv archive has downloaded in full, unpack it into
    `~uv_bin` and use the `uv.exe` it contains as the uv provider for that run.
  - **REQ-009.23** [major] The bootstrapper **shall**, when the downloaded uv archive cannot be unpacked or leaves
    no `uv.exe` in `~uv_bin`, write the reason for the failure and the file names found in `~uv_bin` to the setup
    log, log `UV_FALLBACK reason=acquire_failed` and go on with the next provider.
  - **REQ-009.24** [major] The bootstrapper **shall**, when the unpack of the downloaded uv archive reports a
    failure, delete the uv files that the unpack left in `~uv_bin`, so that neither this run nor a later run uses a
    partly unpacked uv, and then apply REQ-009.23.
  - **REQ-009.25** [major] The bootstrapper **shall**, when an earlier unpack of the uv archive did not end in
    success, not use the `uv.exe` that `~uv_bin` still holds and unpack the archive again instead, until an unpack of
    the archive succeeds.

  > - The archive is unpacked with .NET's zip classes (`ZipFile.OpenRead` and `ExtractToFile`, each entry under its bare
  >   file name), not with the `Expand-Archive` cmdlet. When Windows PowerShell 5.1 is started by `cmd.exe` and `cmd.exe`
  >   by PowerShell 7 (the way every CI step starts the bootstrapper), the 5.1 inherits PowerShell 7's module folders and
  >   loads PowerShell 7's `Microsoft.PowerShell.Archive` (1.2.7 on Windows runner image 20261116.315.1), which fails on
  >   .NET Framework with `Cannot find an overload for "ExtractToDirectory" and the argument count: "3"`. The archive
  >   downloaded in full and no `uv.exe` resulted, so every run fell back to Miniconda (Item 127).
  > - The reason of a failed unpack is the text the command itself prints, which goes to the setup log through the
  >   command's own output and never through `:log`, because it is arbitrary text.
  > - The failure is the exit code of the unpack command, not the absence of `uv.exe`: `uv.exe` is the first file the
  >   archive writes, so a `uvx.exe` or `uvw.exe` that is locked or held by a virus scanner stops the unpack with `uv.exe`
  >   already in place. Taken as a success, that `uv.exe` is used for the run and is accepted by every later run as the
  >   cached binary once `uv --version` answers, while `uvx.exe` is missing and the discovery of dependencies through
  >   it (REQ-005.12 and REQ-005.13, each started only when `uvx.exe` exists) stays off without a word (Item 128,
  >   found by review of Item 127).
  > - The files that are deleted are `uv.exe`, `uvx.exe` and `uvw.exe`. A file that another program still holds open
  >   cannot be deleted and stays, and `uv.exe` can be one of them (a virus scanner holds the file it has just seen
  >   written). Such a `uv.exe` would be taken by the next run as the cached binary, because `uv --version` answers, so
  >   REQ-009.25 does not leave that to the deletion: a marker file in `~uv_bin` is written before the unpack and
  >   removed only when the unpack succeeds, and while it exists no `uv.exe` in the folder is used as it is (Item 128,
  >   found by review). Because the marker is written first, it also stays when the run is ended in the middle of the
  >   unpack (Ctrl+C, a power loss), which no exit code can report.

  **Build tool choice.** A super-user should be able to choose which tool builds the EXE, while a run with no
  choice should keep the default order: PyInstaller first, with Nuitka as the fallback after a failed PyInstaller
  build and as the elective upgrade of REQ-018.2. The value of `PVW_BUILDER` is compared without regard to letter
  case.

  - **REQ-009.17** [minor] The bootstrapper **shall**, when `PVW_BUILDER` is `pyinstaller`, build the EXE with
    PyInstaller only, not start the Nuitka fallback after a failed PyInstaller build and not offer the optimized
    build.
  - **REQ-009.18** [minor] The bootstrapper **shall**, when `PVW_BUILDER` is `nuitka`, build the EXE with Nuitka
    only: PyInstaller **shall not** be installed or run, and no repair that rebuilds with PyInstaller **shall**
    start.
  - **REQ-009.19** [major] The bootstrapper **shall**, when a build under `PVW_BUILDER` `pyinstaller` or `nuitka`
    fails, not take an EXE left by an earlier run as the result of that build, so that the verification run goes
    through the interpreter and the log says so.
  - **REQ-009.20** [minor] The bootstrapper **shall**, when `PVW_BUILDER` is `both`, build the optimized Nuitka
    EXE after the PyInstaller EXE was built and its verification run exited 0, replace the PyInstaller EXE only
    after the Nuitka EXE has run successfully, keep the verified PyInstaller EXE when the Nuitka build or its run
    fails, and skip the Nuitka build, saying so, when that verification run did not exit 0.
  - **REQ-009.21** [minor] The bootstrapper **shall**, when `PVW_BUILDER` is set to a value other than `auto`,
    `pyinstaller`, `nuitka` or `both`, say so in one warning that does not repeat the given value, and build as if
    the value were `auto`.

  > **Notes (non-normative).**
  > - `PVW_BUILDER` is a super-user override in the sense of REQ-019: absent or `auto` is the default order, and
  >   nothing a double-click run needs depends on it. A run that reuses a valid cached EXE builds nothing, so the
  >   value has no effect on it beyond one log line saying that no build ran and that deleting `dist\<name>.exe`
  >   builds again.
  > - REQ-009.19: the interpreter verification is skipped whenever `dist\<name>.exe` exists, so an old EXE that
  >   survived a failed build would otherwise be started and reported as this build's verification.
  > - REQ-009.20: the setting is taken as the user's request for the optimized build, so the question that
  >   otherwise comes first is not asked, and the log says the program starts once more for up to 30 seconds
  >   (REQ-018.35 and REQ-018.36 state the consent and the log line).
  > - When the system-Python build consent of REQ-014 is asked under `nuitka`, its question names Nuitka, not
  >   PyInstaller, as the tool it would install.

  Two super-user overrides name an interpreter or a place for the environment:

  - **REQ-009.27** [minor] The bootstrapper **shall**, when `PVW_PYTHON_EXE` is set to a Python interpreter, use
    that interpreter in place of the provider's for pip installs, for the EXE build and for checking the
    program, and say so on the console, except in a run that reuses a still fresh cached EXE (REQ-007.3), which
    uses no interpreter.
  - **REQ-009.28** [minor] The bootstrapper **shall**, when `PVW_PYTHON_EXE` names a path that does not run as
    Python, report that no Python interpreter can be used, build no EXE and end the run in state `error`, except
    in a run that reuses a still fresh cached EXE (REQ-007.3), which uses no interpreter.
  - **REQ-009.29** [minor] The bootstrapper **shall**, when `PVW_WORKSPACE` is set and uv is the provider, create
    the uv environment in that folder instead of `.uv_env`.
  - **REQ-009.30** [minor] The bootstrapper **shall**, when no environment can be created at the path in
    `PVW_WORKSPACE` (for example a file is there), go on with the next provider.

  > **Notes (non-normative).**
  > - Both are super-user overrides in the sense of REQ-019: nothing a double-click run needs depends on them.
  > - Under Miniconda, packages that conda installs still go to the conda environment; the override changes the
  >   interpreter that pip, the build and the check use. The rows run under uv (`self.pvw.*`, `uv` lane).

## [REQ-006] Channels Policy

**Goal.** When conda is the selected provider, packages should come from the community channel conda-forge only, so
that a run does not depend on the Anaconda `defaults` channels and their terms of use. The rule does not apply to uv,
embedded Python or venv, which use PyPI and have no channels.

- **REQ-006.1** [critical] The bootstrapper **shall**, when conda is the selected provider, install every package
  from conda-forge and from no other channel.
- **REQ-006.2** [major] The bootstrapper **shall**, when conda is the selected provider, name
  `--override-channels -c conda-forge` on every conda command that creates an environment or installs packages.

> **Notes (non-normative).**
> - The bootstrapper also adds conda-forge to the base configuration (`conda config --name base --add channels
>   conda-forge`) and writes a `.condarc` into the environment folder that lists conda-forge as the only channel with
>   strict priority. REQ-006.2 is what holds when a `.condarc` of the user would add another channel.
> - The `conda update` of the base installation names the same two options.

## [REQ-010] Session Isolation

**Goal.** A program should run against the packages of its own environment only, whatever the shell that started
`run_setup.bat` has set or installed.

- **REQ-010.1** [major] The bootstrapper **shall** run the program without the `PYTHONPATH` of the shell that started
  `run_setup.bat`.
- **REQ-010.2** [major] The bootstrapper **shall** run the program without the `PYTHONHOME` of the shell that started
  `run_setup.bat`.
- **REQ-010.3** [major] The bootstrapper **shall** run the program with the interpreter of the selected provider,
  even when another `python` or `py` comes first on the `PATH`.

> **Notes (non-normative).**
> - Both variables are cleared once, at the start of the script, so every later start of Python sees them empty.
> - The bootstrapper does not rely on the `PATH` for its own interpreter: it starts the program by the full path of the
>   interpreter of the provider (`.uv_env`, the conda environment, `~embed_python` or `.venv`). It puts the Miniconda
>   folders at the front of the `PATH` while conda is the provider; the full path is what shadows a global Python.

## [REQ-011] Directory Integrity For Explicit File Arguments

**Goal.** A file dropped onto `run_setup.bat` from another folder should not be built into the environment of this
folder, so that projects stay apart.

- **REQ-011.1** [major] The bootstrapper **shall**, when the first argument names a file whose folder is not the
  folder of `run_setup.bat`, stop before anything is built, installed or run, print
  `[ERROR] REQ-011: Dragged files must reside in the bootstrapper root folder for environment cleanliness.` and exit
  with code 1.
- **REQ-011.2** [major] The bootstrapper **shall** treat two folder names that differ only in letter case as the
  same folder.
- **REQ-011.3** [major] The bootstrapper **shall**, on that stop, write state `error` to `~bootstrap.status.json`.
- **REQ-011.4** [major] The bootstrapper **shall**, on that stop, release the concurrent-instance lock, so that the
  next run in the folder starts normally.

> **Notes (non-normative).**
> - The check runs after the lock is taken and before the check of REQ-002.6, so a file from another folder gets this
>   message and not the usage line. Both stops come before the cached-EXE fast path.
> - The comparison is between the folder part of the argument and the folder of the batch file, both written in full with
>   a trailing backslash.

---

## REQ-005 -- Dependency Handling

Defines how dependencies are discovered, selected, installed, augmented, and repaired to ensure the application runs successfully.

---

### Core Dependency Flow

#### Source Resolution (authoritative order)

- REQ-005.1 -- Detect requirements sources (merged, with a fixed rank for conflicts): The three places a program can
  declare its dependencies are one set of inputs, not three alternatives. Ranked from highest, they are:
  1. PEP 723 inline script metadata (`# /// script`)
     - Used when present, valid and non-empty; parsed before any file-based source
     - If malformed or empty: `[WARN] PEP 723 block found but dependency list is empty or malformed; falling back` -> not used
  2. `pyproject.toml` `[project].dependencies` (used when present and non-empty)
  3. `requirements.txt` (used when present and non-empty)
  4. `requirements.auto.txt` (pipreqs output): used only when none of the three above is used; best-effort inference
  5. No dependencies: continue with an empty set when everything above is unavailable

  The bootstrapper **shall**, as the numbered rules below say, merge the inputs of items 1 to 3 into one dependency set,
  install that set, and leave the same set in `requirements.txt` and in the PEP 723 header. The rank only decides a
  conflict about one package. `DEP_SOURCE` in the setup log and `~dependency_source.txt` name the highest ranked input
  that names a package of the merged set; the entry used for a package can come from a lower ranked input (REQ-005.1.2).
  - **REQ-005.1.1** [critical] The bootstrapper **shall**, when a program folder has no record of an earlier run (no
    `~dep_base.*.txt` file), install the union of the packages of every used input, so a package that only one input
    names is installed too.
  - **REQ-005.1.2** [major] The bootstrapper **shall**, when two inputs name the same package with different version
    constraints, use the entry of the highest ranked of them. A bare name is not a conflict with a constrained entry: the
    constrained entry is used.
  - **REQ-005.1.3** [minor] The bootstrapper **shall**, when it resolves a conflict as REQ-005.1.2 describes, print one
    `[WARN] Conflict for <package>` line that names each input's entry, the entry used and the input it came from.
  - **REQ-005.1.4** [major] The bootstrapper **shall not** say on the console that an input is used, or that it overrides
    another, unless that input's packages are part of the set the run installs. An input that is left out says why (the
    malformed or empty case above).
  - **REQ-005.1.5** [major] The bootstrapper **shall**, after a run in which every dependency installed, leave
    `requirements.txt`, and with the uv provider the PEP 723 header of the entry file, holding the merged set.
  - **REQ-005.1.6** [major] The bootstrapper **shall**, after a run in which every dependency installed, record each input
    as it then stands (`~dep_base.requirements.txt`, `~dep_base.pyproject.txt`, `~dep_base.pep723.txt`) so the next run can
    tell the user's changes from its own. A failed or partial install **shall** record nothing, so the next run sees the
    same changes again.
  - **REQ-005.1.7** [major] The bootstrapper **shall**, when a record exists, treat a difference between an input and its
    record as the user's change and keep it.
  - **REQ-005.1.8** [major] The bootstrapper **shall**, when the user has removed a package from `requirements.txt`, from
    `pyproject.toml` or from a PEP 723 header that the bootstrapper wrote, and no input keeps it as REQ-005.1.11
    describes, remove the package from the merged set.
  - **REQ-005.1.9** [major] The bootstrapper **shall**, when the user has edited a pin, replace the older pins in the other
    inputs with it and not report that as a conflict.
  - **REQ-005.1.10** [major] The bootstrapper **shall**, when any input differs from its record, install the merged set and
    not skip the install as already satisfied.
  - **REQ-005.1.11** [minor] The bootstrapper **shall**, when a package was removed from one input while `pyproject.toml`,
    or an input that is new or edited since its record, still lists it, keep the package in the merged set.
  - **REQ-005.1.12** [major] The bootstrapper **shall** only ever add to a PEP 723 header that it did not write, never remove
    from it.
  - **REQ-005.1.13** [major] The bootstrapper **shall**, when the merge cannot run, use the highest ranked input alone,
    exactly as it did before the merge existed, and say so with a `[WARN]`.
  - **REQ-005.1.14** [major] The bootstrapper **shall not** stop the run because the merge could not run.
  - **REQ-005.1.15** [major] The bootstrapper **shall**, when a package was added to any input since its record, add the
    package to the outputs that REQ-005.1.5 names.
  - **REQ-005.1.16** [major] The bootstrapper **shall**, when it removes a package from the merged set as REQ-005.1.8
    describes, remove the package from the outputs that REQ-005.1.5 names.
  - **REQ-005.1.17** [major] The bootstrapper **shall**, when it removes a package from the merged set as REQ-005.1.8
    describes, say `Removed <package>` on the console with the input it was removed from.
  - **REQ-005.1.18** [minor] The bootstrapper **shall**, when it keeps a package as REQ-005.1.11 describes, say
    `<package> was removed from <input> but <input> still lists it, so it stays` on the console, where the second
    `<input>` is the input that keeps the package.
  - **REQ-005.1.19** [major] The bootstrapper **shall**, when one input holds more than one line for a package, keep the
    version constraint of every such line, on this run and on later runs, except where REQ-005.1.20 applies. A line with only
    the name adds no constraint.
  - **REQ-005.1.20** [major] The bootstrapper **shall**, when it merges the inputs and one input holds two or more lines for
    a package of which one pins an exact version, use the last such pin for that input.
  - **REQ-005.1.21** [major] The bootstrapper **shall**, when it rewrites `requirements.txt`, keep every comment line of the
    file.
  - **REQ-005.1.22** [major] The bootstrapper **shall**, when it rewrites `requirements.txt` and keeps the package of a
    line that ends with a comment, keep that comment on a line of the same package.
  - Notes (not requirements): a folder that was last run before the merge existed has no record, so its first run
    after the change is a cold run (the union). The run that deletes a package from one input while `pyproject.toml`, which
    the bootstrapper does not rewrite, or an input changed since its record still lists it brings the package back, with
    the message of REQ-005.1.18; that is the price of never removing something the user wrote elsewhere. Packages removed from every input stay installed in the
    environment, which is harmless. A `requirements.txt` that holds only directives such as `-r other.txt` names no
    package of its own, so a package removed from it also leaves the header; the merge does not read the files such a
    directive includes, so editing the directive line (or an `-e` or `--index-url` line) counts as a change to
    `requirements.txt` (REQ-005.1.10) while an edit inside the included file alone does not. `uv add --script` writes a lower bound into the header for a name given without one
    (`toolz` becomes `toolz>=1.2.0`), so the first later run that changes nothing writes that bound into
    `requirements.txt` too (a bare name never beats a constrained entry); runs after that touch nothing. The bootstrapper
    never rewrites `pyproject.toml`, so a package added to or removed from another input is not added to or removed
    from it (REQ-005.1.15, REQ-005.1.16). The header is changed only after a run in which every dependency installed
    (REQ-005.1.5), by `uv add --script` for additions and `uv remove --script`, one call per package, for removals; a
    failed install changes nothing there and keeps the records (REQ-005.1.6). Tests:
    `tests/test_dep_merge.py` (unit), `self.depsource.*` (cold runs), `self.depmerge.later.*` (later runs),
    `self.pep723.pyproject.merge`, `self.realapp.edit_rerun`.

---

- **REQ-005.17** [major] The bootstrapper **shall**, when `requirements.txt` starts with a UTF-16 byte order mark, save the
  file as UTF-8 with the same lines before it reads a dependency from it.
- **REQ-005.18** [minor] The bootstrapper **shall**, when it saves the file as REQ-005.17 describes, say so on the console with
  the PowerShell command that writes the file in an encoding it can read.
- **REQ-005.19** [major] The bootstrapper **shall** put a `#` in front of each line of `requirements.txt` that holds only the name
  of a module of the standard library, with or without a version and a comment.
- **REQ-005.20** [minor] The bootstrapper **shall**, when it changes a line as REQ-005.19 describes, name the module, its line
  number and the reason on the console.
- **REQ-005.21** [minor] The bootstrapper **shall**, when the text behind a UTF-16 byte order mark is not UTF-16, leave
  `requirements.txt` as it is and name the Notepad steps that save it as UTF-8 on the console.
- **REQ-005.22** [major] The bootstrapper **shall**, when it cannot make the check that REQ-005.17 and REQ-005.19 need, say so on
  the console and continue the run with `requirements.txt` as it is.
- **REQ-005.23** [major] The bootstrapper **shall**, when `requirements.txt` holds bytes that are not UTF-8 text and no zero
  byte, read it in the Windows ANSI code page and save it as UTF-8 with the same lines before it reads a dependency from it.
- **REQ-005.24** [minor] The bootstrapper **shall**, when it saves the file as REQ-005.23 describes, say so on the console.
- **REQ-005.25** [major] The bootstrapper **shall**, before it changes `requirements.txt` as REQ-005.17, REQ-005.19 or
  REQ-005.23 describe, save the file as it was as `requirements.original.txt` and say so on the console, and **shall not**
  overwrite a `requirements.original.txt` that exists.

  > **Note (non-normative).** `pip freeze > requirements.txt` in Windows PowerShell 5.1 writes UTF-16. uv and pip read that, but the
  > dependency scan (REQ-005.12) added its finds as plain bytes, after which uv refused the file and its pins were lost. A file
  > that an older version of the bootstrapper damaged this way is read again. PyPI has no `os` and no `tkinter`, and one name
  > without a package stops the install of the whole list. For a few names (`pathlib`, `typing`, `datetime`) it has an old or an
  > unrelated package, which the program would not import, because the standard library is searched first; those lines are skipped
  > too. The names are the ones the interpreter of the run reports, so `distutils` counts on Python 3.11 and not on 3.12. The
  > comparison ignores capitals, apart from `DateTime`, which is Zope's package. A line with a marker, a URL, an extra or an
  > option, or one continued with a backslash, is left as it is, and this check deletes no line. Only `requirements.txt` is checked, not `pyproject.toml` or a PEP 723
  > header. Mechanism: `:req_file_check`, `tools/req_file_check.py`, before the lists are joined and merged. Tests:
  > `self.reqfile.utf16`, `self.reqfile.names`, `self.reqfile.nohelper`, `self.reqfile.helperfails` (`tests/selfapps_req_file.ps1`),
  > `tests/test_req_file_check.py`.

---

### Installation Strategy (provider-dependent)

The install strategy varies by the active REQ-009 provider. The steps below apply when **conda is the selected provider**. When uv, embedded Python, or venv is the provider, pip is used directly (no conda install step, no channel policy). When system Python is the provider, automatic dependency installation is skipped entirely (a deliberately minimal-footprint design for a shared, uncontrolled environment).

- REQ-005.2 -- Conda bulk install (conda provider only): Attempt install from the selected dependency source:
  ```
  conda install --file <resolved_requirements> --override-channels -c conda-forge
  ```
  If this fails with a transient network signature (`CondaHTTPError`, `Failed to fetch`, `timed out`,
  `ConnectionError`, `Server Error`), wait 15 seconds and retry once before falling through to REQ-005.3. This is the
  same retry mechanism REQ-022 applies to conda environment creation.
  - Log contract: `[INSTALL] conda bulk: transient failure detected; retrying after 15s.`
  - CI test flag: `HP_TEST_FORCE_CONDA_NETWORK_FAIL=1`.
  - Test NDJSON row: `self.stub.conda_retry` (in `tests/selftest.ps1`).

---

- REQ-005.3 -- Conda per-package fallback (conda provider only): If bulk install fails:
  - Install packages individually via conda
  - Convert `~=` (PEP 440 compatible release) to `>=X.Y,<X.(Y+1)`

---

- REQ-005.4 -- Generate inferred requirements (non-authoritative): Always run:
  ```
  pipreqs . --force --mode compat --savepath requirements.auto.txt --encoding utf-8
  ```
  - `compat` ensures cross-runner determinism
  - `--force` overwrites stale output
  - `--savepath` preserves original requirements
  - `--encoding utf-8` because pipreqs otherwise reads every `.py` with the Windows locale encoding
    (cp1252 on Western systems before Python 3.15), which cannot decode ordinary UTF-8 text such as
    a curly double quote or an emoji
  - Behavior: Used for visibility and fallback only
  - Failure does not stop bootstrap: `[WARN] pipreqs failed, continuing with available sources`
  - Pre-check: pipreqs stops its whole scan at the first `.py` it cannot decode or parse, so before it
    runs every `.py` under the folder (subfolders included, minus the ignored folders) is checked using
    its declared or detected encoding and parsed, and one line per file giving its encoding (the first
    100 files) is written to `~setup.log`. If all are clean UTF-8, pipreqs scans the folder in place. Otherwise pipreqs scans
    a UTF-8 copy of the folder under the temp folder and the original files are never changed: a file
    in another declared encoding is re-encoded, and a file that cannot be read or does not parse is
    left out of the scan. The first 25 files left out are each named in a `[WARN]` line on the console and in
    `~setup.log` that says the detected requirements may be incomplete, followed by a count of any
    further files left out; the full report is `~pipreqs_precheck.txt`. A left-out file keeps its module name as a local module, so an
    `import` of it is never treated as a requirement.
  - Python environments in the folder are not part of the program, whatever they are called (the Python docs say
    `tutorial-env`, the conda docs `envs`): a folder that holds `pyvenv.cfg` or `conda-meta`, and every `site-packages`,
    is left out. `~setup.log` names each such folder, and pipreqs then scans a copy without it. Reading them wrote unrelated packages to `requirements.txt` and dropped the real one (PR 617).
  - A pipreqs crash is never reported as "no imports found": the console and `~setup.log` say pipreqs
    crashed and point at `~pipreqs_direct.log`, whose contents are copied into `~setup.log`.
  - The scan's own output file is never stale: before pipreqs runs, any old `requirements.auto.txt` in
    the folder is deleted (a read-only one too), so an old file cannot be taken for this run's result.
    If the new result cannot be written because another program has the old file open, the console
    names `requirements.auto.txt`, the scan is reported as failed (`~pipreqs.summary.txt` says
    `Phase: failed`), and setup carries on without auto-detected requirements.
  - The UTF-8 copy lives in a temp folder named for this run, so two projects set up at the same time
    never delete each other's copy, and the copy is removed when the scan ends.
  - Test NDJSON rows: `self.pipreqs.encoding.curly_quote`, `.mixed_files`, `.never_no_imports`
    (`tests/selfapps_pipreqs_encoding.ps1`, `real` lane, gating); `self.pipreqs.output.readonly_replaced`,
    `.temp_isolated`, `.locked_named`, `.locked_crash`, `.embed_folder`, `.named_env` (`tests/selfapps_pipreqs_output.ps1`, `real` lane, gating).

---

- REQ-005.5 -- Diff tracking: Log differences between:
  - The merged dependency set (REQ-005.1: PEP 723, `pyproject.toml` and `requirements.txt` together)
  - `requirements.auto.txt`

---

- REQ-005.6 -- Fallback requirements source: If no authoritative source exists:
  - Promote `requirements.auto.txt` to active dependency set

---

- REQ-005.7 -- pip gap fill: After the provider's primary install attempt (conda bulk/per-package when conda is active; uv or pip directly when uv/venv is active):
  ```
  pip install -r <resolved_requirements>
  ```
  Purpose:
  - Resolve packages unavailable or incomplete in the primary provider
  - Uses the same resolved dependency set (no divergence)
  - **REQ-005.7.1** [major] The bootstrapper **shall**, when the uv install of `requirements.txt` fails because uv
    cannot unpack a source archive, install `requirements.txt` once more with the environment's pip.
  - **REQ-005.7.2** [minor] The bootstrapper **shall** log that pip installed `requirements.txt` when the install of
    REQ-005.7.1 succeeds.
  - **REQ-005.7.3** [major] The bootstrapper **shall not** make the install of REQ-005.7.1 when uv is configured by an
    environment variable (`UV_INDEX_URL`, `UV_DEFAULT_INDEX`, `UV_INDEX`, `UV_EXTRA_INDEX_URL`, `UV_FIND_LINKS`,
    `UV_OFFLINE`, `UV_CONFIG_FILE`), by a `uv.toml` in the program folder, the user's `%APPDATA%\uv` or the system's
    `%PROGRAMDATA%\uv` folder, or by a `[tool.uv` table in the program's `pyproject.toml`.
  - **REQ-005.7.4** [major] The bootstrapper **shall** make the install of REQ-005.7.1 in pip's isolated mode, which
    reads no `PIP_` environment variable and no per-user pip configuration file.
  - **REQ-005.7.5** [minor] The bootstrapper **shall**, when the install of REQ-005.7.1 succeeds, tell the user in the
    window that pip installed the program's requirements in uv's place and how to repeat that install themselves.
  - **REQ-005.7.6** [minor] The bootstrapper **shall**, when REQ-005.7.3 keeps pip out, tell the user in the window which
    setting kept it out, the risk that pip would have run, and how to try the install themselves.

    > Note (non-normative): uv says `Invalid tar file` for the archive it cannot unpack; `:uv_pip_tar_retry` reads
    > that from `~uv_install.txt` and runs `pip install -r requirements.txt` with the uv venv's python. The log
    > lines are `[INSTALL] REQ-005.7.2: pip installed requirements.txt.` and, for REQ-005.7.3,
    > `[INSTALL] REQ-005.7.3: <setting> configures uv, so pip is not used in its place.` pip reads none of uv's
    > settings, so with a uv index it would resolve the whole file from its own default index and with `UV_OFFLINE` it
    > would go online; an index given inside `requirements.txt` (`--index-url`) is read by both and needs no guard. Any
    > `[tool.uv` table counts, not only an index, because telling them apart needs a TOML reader. Isolated mode
    > (REQ-005.7.4) keeps `PIP_TARGET`, `PIP_INDEX_URL` and the per-user `pip.ini` out, which uv never read either;
    > a machine-wide `pip.ini` (under `%ProgramData%\pip`) or one inside the environment can still apply (known limit), and only pip's
    > exit code 0 counts as a success: a crash leaves a negative code. The window lines of REQ-005.7.5 and REQ-005.7.6
    > are `echo` lines, because `[INSTALL]` lines reach only the log; demo doc Scenario 44 quotes them. The risk named
    > is that pip could go online when uv works offline, or install a public package in place of a private one. No
    > yes/no question guards the pip install: with the uv settings of REQ-005.7.3 left out, pip reads the same public
    > index that uv reads, so the question would only add a step for the beginner.
    > uv 0.14 refuses a source archive packed in the pre-POSIX tar format, which some old
    > releases on PyPI still are (PyPDF2 1.26.0, the `merge_pdfs_pypdf2` real-world program of backlog Item 136); pip
    > unpacks it. Before this, the install failed, the warnfix repair then installed the newest PyPDF2, which no
    > longer has `PdfFileMerger`, and the EXE crashed. Any other uv failure keeps today's path: a pin with no wheel for
    > the current Python (`pandas==1.1.0`) would make pip build it from source for minutes and still fail.

---

### Heuristic Dependency Augmentation (Bootstrap-Time)

- REQ-005.8 -- Heuristic extras: Augment dependencies based on known ecosystem gaps that are not already included.
  - REQ-005.8.1 -- pandas -> openpyxl (+ xlsxwriter): Ensures Excel backends are available. TESTED: `tests/selfapps_pandas_excel.ps1`, `tests/test_heuristics.py`, `tests/dynamic_tests.py`
  - REQ-005.8.2 -- requests -> certifi: Ensures SSL certificate bundle is present. TESTED: `tests/test_heuristics.py`, `tests/dynamic_tests.py`
  - REQ-005.8.3 -- sqlalchemy -> pymysql: Provides common MySQL driver. TESTED: `tests/test_heuristics.py`, `tests/dynamic_tests.py`
  - REQ-005.8.4 -- matplotlib -> tk: Enables common GUI backend support. TESTED: `tests/test_heuristics.py`, `tests/dynamic_tests.py`
  - REQ-005.8.5 -- cryptography / pycryptodome -> cffi: Supports compiled crypto backends. TESTED: `tests/test_heuristics.py`, `tests/dynamic_tests.py`
  - Logging Contract: Heuristics must emit `[HEURISTIC] <source->target>` -- required for test validation.

---

### Reactive Repair (Warnfix)

- REQ-005.9 -- Missing import detection and repair: If missing modules are detected during dependency install or EXE build, the bootstrapper must attempt to identify and install them automatically. Names known in advance to be un-installable are filtered out before any install is attempted, so repair never wastes a cycle on something guaranteed to fail: the standard library of the interpreter that built the program (a stdlib name can match an unrelated, broken old package on PyPI), platform-only and removed standard-library modules, obsolete Python 2 compatibility shims a dependency's own code still references, other interpreters' and operating systems' modules (`java`, `AppKit`), PyInstaller's own runtime modules (`pyimod02_importers`), and any `X.attr` whose package `X` is already installed (installing `X` cannot add an attribute). A missing module is also installed only when the program's own code imports it: an entry whose importers are all the standard library or installed packages (`pandas.io.sql` asking for `sqlalchemy`, `plotly.basewidget` asking for `traitlets`) is that library's optional backend, left to the library's own dependency metadata, and an importer that cannot be placed counts as the program's own so a real dependency is never dropped.

---

- **REQ-005.14** [minor] The bootstrapper **shall**, when its missing-module repair meets an import named
  `serial`, `bs4` or `sklearn`, ask for the package `pyserial`, `beautifulsoup4` or `scikit-learn` respectively.

  > **Note (non-normative).** `self.parse_warn.table` checks the name the repair hands to the installer. The
  > detection before the build is pipreqs' own name mapping and is not checked for these names.

- **REQ-005.15** [major] The bootstrapper **shall**, when its dependency scan lists an import named `docx`, `pptx`,
  `fitz`, `skimage` or `attr` under that same name, list the package `python-docx`, `python-pptx`, `pymupdf`,
  `scikit-image` or `attrs` respectively in its place.
- **REQ-005.16** [minor] The bootstrapper **shall**, when it lists a package as REQ-005.15 describes and
  `requirements.txt` does not name that package yet, name the import, the package and the `pip install` command for it
  on the console.

  > **Note (non-normative).** pipreqs and autopep723 write a name that they do not know as it is imported. PyPI's
  > `docx`, `fitz`, `skimage` and `attr` are other packages, and it has no `pptx`, so the program stopped on its first
  > import or the whole install failed. The names come from the table that REQ-018.14 uses for a package a run asked for
  > (`tools/runtime_module_scan.py`), so the other names of that table are corrected too. Only the two scan results are
  > changed, never a line the user wrote in `requirements.txt`, `pyproject.toml` or a PEP 723 header, and never a
  > module that the program's own folder or the standard library has. pipreqs' version is dropped with the wrong name.
  > Tests: `self.scan.names` (`tests/selfapps_scan_names.ps1`), `tests/test_scan_package_names.py`.

---

- REQ-005.10 -- Retry loop: After repair attempts, rebuild/re-run until:
  - Success (application runs), or
  - Hard failure (unresolvable within the current provider)
  - On hard failure: cascade to the next REQ-009 provider (uv exhausted -> conda, conda exhausted -> embedded Python, embedded Python exhausted -> venv, venv exhausted -> system Python) and re-attempt from the dependency installation phase, after explicit user consent (REQ-014 for the system tier).
  - The question is left out in the case of REQ-018.83, because conda would use the same Python version.
  - A run that fails under uv can also reach the uv -> conda cascade after the run, through the last-chance offer of REQ-018.23, with the same consent rule.

---

### PEP 723 Header Write-Back (uv lane)

- REQ-005.11 -- After a fresh, fully-successful dependency install (uv mode only, v1) or a
  fully-successful warnfix repair round, promote the resolved dependency set into the entry
  file's own PEP 723 header via `uv add --script`, so the pin becomes part of the user's own
  source rather than only a transient `requirements.txt`/lock file this bootstrapper manages.
  Complements REQ-004's PEP 723 as a Tier-1 dependency *source*: REQ-005.11 is the write-back
  direction, promoting a *resolved* set back into that same header.
  - Scope gate: only runs when `HP_ENV_MODE=uv`. A partially-failed install or repair round
    never triggers a write-back (all-or-nothing per round).
  - Delegates malformed-header detection entirely to `uv`'s own exit code (a strip-and-retry-
    once sequence on exit 2) rather than a second, bespoke TOML validator.
  - Best-effort and never gates the Prime Directive: any failure is logged as a `[WARN]` and
    the run continues exactly as if the feature were absent.
  - Opt-out: `HP_SKIP_PEP723_WRITEBACK=1` (suppression-only flag, see `[REQ-019]`).
  - TESTED: `tests/test_pep723_writeback.py`, `tests/selfapps_pep723_writeback.ps1`.

---

### autopep723 Discovery Augmentation (uv lane)

- REQ-005.12 -- Alongside pipreqs's own scan, run `uvx autopep723 check <entry>` against the
  resolved entry file and merge any additionally-discovered dependency names into
  `requirements.txt` (union, deduplicated, additive-only -- never removes or reorders anything
  already there). Non-gating and never a cause of lane failure on its own: a missing, empty, or
  failed `autopep723 check` result is a silent no-op and pipreqs's own results stand unchanged.
  - `uvx` runs `autopep723` in an isolated tool venv rather than a direct interpreter
    invocation, avoiding a real environment-leak hazard where a direct invocation silently
    under-reports already-installed packages as "not third-party" (see
    `docs/agent-lessons-learned.md`'s autopep723 section for the full empirical trail).
  - The merge **shall** not add a name that is the program's own: a `.py` file or a folder at or below
    the folder that holds `requirements.txt`, compared the way pip compares package names (case, `-`, `_` and `.` are the same
    letter), skipping the folders pipreqs ignores (`.git`, `.github`, `.venv`, `venv`, `env`, `.uv_env`,
    `build`, `dist`, `__pycache__`, `tests`, `site-packages`), hidden folders and tilde-prefixed files. The scanner lists a
    sibling module as a dependency, and one name PyPI does not know fails the whole dependency install, so
    pandas and everything else in the list would be left out (Item 88). Each skipped name is logged once in
    the merge's output line.
  - Scope gate: only runs when `HP_ENV_MODE=uv` (v1, matching REQ-005.11's own scope decision).
  - Opt-out: `HP_SKIP_AUTOPEP_DISCOVERY=1` (suppression-only flag, see `[REQ-019]`).
  - TESTED: `tests/test_autopep_merge.py`, `tests/selfapps_autopep_discovery.ps1`,
    `tests/selfapps_realapp_pandas_excel.ps1` (`self.realapp.local_modules`).

---

### Execute-Mode Dependency Discovery (opt-in, uv lane)

- REQ-005.13 -- `HP_PVW_KNOWN_IDEMPOTENT=1` (opt-in only, never a default): actually run the
  entry script via `uvx autopep723 <entry>` as a dependency-discovery mechanism, for users who
  have explicitly declared their own script safe to run more than once. Relocates the "Just run
  it (and remember what it needed)" logic from README's PVW QuickStart section into
  `run_setup.bat` itself -- same exit-code branching (0 = ran clean, best-effort persist; 2 =
  malformed header, strip-and-retry-once; other nonzero = fill in what's missing without
  stripping, retry once), not a new mechanism.
  - The script's own output prints live to the console -- stdout is never captured or
    suppressed, exactly like running it directly with `python entry.py`.
  - Additive, not a replacement: pipreqs and the REQ-005.12 discovery merge still run normally
    afterward, catching anything a single execution path didn't happen to exercise.
  - Runs before pyproject.toml/PEP 723 header/pipreqs discovery, not after -- see
    `docs/agent-interconnect.md`'s "HP_PVW_KNOWN_IDEMPOTENT execute-mode discovery" section for
    the full hook-point rationale.
  - Scope gate: only runs when `HP_ENV_MODE=uv` (v1, matching REQ-005.11/REQ-005.12's own scope
    decision).
  - Never gates the Prime Directive: the flag's very absence leaves this whole step a no-op, and
    any failure here falls back gracefully to the Default Path.
  - TESTED: `tests/test_pvw_known_idempotent.py`, `tests/selfapps_pvw_idempotent.ps1`.

---

### Design Principles

- Declared inputs are merged and the rank settles conflicts deterministically: PEP 723 > pyproject.toml > requirements.txt; pipreqs only when nothing is declared; else none
- pipreqs is discovery only: Never trusted for completeness or versions
- No silent fallbacks: All degradations emit explicit warnings
- Single resolved dependency set: Conda + pip operate on the same inputs
- Execution success > dependency purity: System prioritizes working application over strict resolution correctness
- Provider cascade on hard failure (REQ-009/REQ-005.10): exhausting dep-install/warnfix repair within a provider triggers a consent-gated REQ-009 fallback to the next tier rather than a hard exit. The venv -> system tier is gated by the REQ-014 consent prompt and reachable in the default run.
- When missing imports are detected (for example from build-time warn files or installation output), the bootstrapper
  attempts to identify and install the missing packages using whatever signal is available. It cannot map all module
  names to conda package names (for example, `PIL` maps to `pillow`, `cv2` maps to `opencv`). This is a known
  limitation, not a bug.

### Dependency strategy

Summary of the design above, for readers linking directly to this anchor: **pipreqs is discovery
only** (static import scanning, never trusted for completeness or exact versions), **`requirements.txt`
is a hint, not authority** (getting the code to run takes priority over preserving the original
author's exact pin set), and **conda-forge is truth** (the resolved conda environment is the
source of record once installed, per REQ-006's channel policy). The known module-name-to-package-name
mapping limitation (`PIL` -> `pillow`, `cv2` -> `opencv`) above is the main practical consequence:
static analysis and the warnfix repair loop cannot always guess the correct package name from an
`import` statement, so an unusual mapping can occasionally require a `requirements.txt` hint from
the user to resolve cleanly on the first try.

---

### REQ-005 -- End-to-End Dependency Resolution Trace

This section describes the full runtime flow of dependency resolution, installation, augmentation, and repair as executed during a bootstrap run.

#### Execution Flow Summary

1. Dependency Source Selection
   - Read PEP 723 metadata, `pyproject.toml` `[project].dependencies` and `requirements.txt` and merge them (REQ-005.1)
   - Else, when none of them is declared, use `requirements.auto.txt` (pipreqs inference)
   - Else empty dependency set

2. Dependency Installation Phase
   - Attempt conda bulk install
   - If failure -> per-package conda fallback
   - If still incomplete -> pip gap fill

3. Heuristic Augmentation Phase
   - Apply known ecosystem dependency mappings via `~prep_requirements.py`
   - Log all applied heuristics explicitly

4. Runtime Validation Phase
   - Detect missing imports or runtime failures
   - Trigger reactive repair system

5. Repair + Retry Loop
   - Install missing dependencies
   - Re-run execution
   - Repeat until success or hard failure

#### Logging Contract

All stages emit structured logs:

- `[WARN]` -- dependency source fallback
- `[HEURISTIC]` -- applied mapping (emitted by `~prep_requirements.py` to stderr -> `~setup.log`)
- `[INSTALL]` -- conda/pip actions
- `[REPAIR]` -- missing module resolution
- `[TRACE]` -- dependency resolution step transitions

#### Failure Behavior

- No silent fallback allowed
- Every transition must be logged
- System prioritizes recovery over strict dependency correctness

#### End State Guarantees

At completion:
- Environment is either functional OR explicitly failed
- Dependency source lineage is traceable
- Repair attempts are fully recorded in logs

---

## [REQ-008] NI-VISA (optional external)

**Goal.** The bootstrapper should install the NI-VISA Windows driver for a program that talks to instruments through the Python `pyvisa` package, and should not start that long install for a program that does not need it.

- **REQ-008.1** [major] The bootstrapper **shall**, when a `.py` file in the program folder imports `pyvisa` or `visa` and the NI-VISA driver is not installed, attempt to install the driver (a system install, not only the Python package), except where REQ-008.4 or REQ-008.11 says it does not.
- **REQ-008.2** [major] The bootstrapper **shall not** download or install the NI-VISA driver when it is already installed.
- **REQ-008.3** [major] The bootstrapper **shall not** attempt to install the NI-VISA driver when no scanned `.py` file imports `pyvisa` or `visa`.
- **REQ-008.4** [major] The bootstrapper **shall**, when `HP_SKIP_NIVISA=1` is set, skip the install of the NI-VISA driver even when an import of `pyvisa` or `visa` is found, and **shall** state in the setup log that the install was skipped by request.
- **REQ-008.5** [minor] The bootstrapper **shall** scan every `.py` file in the program folder and in its subfolders for the import, except files whose names start with `~`, folders whose names start with `~` or `.`, and every folder named `site-packages`, which holds the packages of a Python environment.
- **REQ-008.6** [minor] The bootstrapper **shall not** take an import of a module whose name only begins with the letters of `pyvisa` or `visa` (for example `pyvista` or `vision`) for an import of `pyvisa` or `visa`.
- **REQ-008.7** [major] The bootstrapper **shall**, when every match is in a subfolder and none is in the folder that holds `run_setup.bat`, ask the user whether to install the NI-VISA driver before it installs the driver.
- **REQ-008.8** [minor] The bootstrapper **shall** name the file that triggered the question of REQ-008.7 in the question.
- **REQ-008.9** [minor] The bootstrapper **shall** name the file that triggered the question of REQ-008.7 in `~setup.log`.
- **REQ-008.10** [major] The bootstrapper **shall**, when the user answers the question of REQ-008.7 with yes, go on to install the NI-VISA driver.
- **REQ-008.11** [major] The bootstrapper **shall**, when the user answers the question of REQ-008.7 with anything other than yes, or gives no answer, not install the NI-VISA driver, and **shall** state in the setup log that the install was skipped because every match was in a subfolder.
- **REQ-008.12** [minor] The bootstrapper **shall** wait at most 30 seconds for the answer to the question of REQ-008.7.
- **REQ-008.13** [major] The bootstrapper **shall**, in a run that carries the CI marker `HP_CI_LANE`, treat the question of REQ-008.7 as answered with no, without waiting.
- **REQ-008.14** [major] The bootstrapper **shall**, in a run with `HP_NONINTERACTIVE` set, treat the question of REQ-008.7 as answered with no, without waiting.
- **REQ-008.15** [minor] The bootstrapper **shall** install the Python `pyvisa` package whether the answer to the question of REQ-008.7 is yes or no.
- **REQ-008.16** [major] The bootstrapper **shall not** ask the question of REQ-008.7 when a match is in the folder that holds `run_setup.bat`.
- **REQ-008.17** [minor] The bootstrapper **shall** write one setup-log line at the start of every run that states whether the process is elevated, so that a report of a failed driver install shows whether it ran with administrator rights.
- **REQ-008.18** [major] The bootstrapper **shall**, when the NI-VISA driver cannot be downloaded or its install fails, print a console `[WARN]` that says the driver was not installed.
- **REQ-008.19** [minor] The bootstrapper **shall** say in the notice of REQ-008.18 that the Python `pyvisa` package is installed anyway and that setup continues.
- **REQ-008.20** [major] The bootstrapper **shall** continue the setup after a failed NI-VISA driver install and finish the run as it would without the driver.
- **REQ-008.21** [minor] The bootstrapper **shall** write a setup-log line when it finds an import of `pyvisa` or `visa`.
- **REQ-008.22** [minor] The bootstrapper **shall** write a setup-log line that states the outcome of the NI-VISA step: the driver was already installed, the install was skipped, the install succeeded or the install failed.
- **REQ-008.23** [minor] The bootstrapper **shall**, when it attempts the install, record in the setup log the exit code of the installer, or that the download failed, so that a failed install can be classified.
- **REQ-008.24** [major] The bootstrapper **shall**, when the program's dependency list names `pyvisa` and a text in the program's code asks PyVISA for its simulator (the text ends in `@sim`), install the package `pyvisa-sim` with the other packages, before it starts the program.
- **REQ-008.25** [major] The bootstrapper **shall**, when a text in the program's code asks PyVISA for its simulator and `pyvisa-sim` is installed, put `pyvisa-sim` and its data files in the EXE of the first build.
- **REQ-008.26** [minor] The bootstrapper **shall**, when it adds `pyvisa-sim` to the program's packages, print on the console that it does, why, and the command that installs the package by hand.
- **REQ-008.27** [major] The bootstrapper **shall not** add `pyvisa-sim` to the packages of a program whose code does not ask for the simulator.

> **Notes (non-normative).**
> - Rationale: the driver is a system install that can take 30 to 45 minutes and may need administrator rights. A file in an archived or unrelated subfolder counts as a match, because the scan does not trace the entry file's import chain, so a match found only in a subfolder asks first (field report 2026-10-09: an archived subfolder held an `import visa`, the install started, ran and failed with installer exit code -125202).
> - Mechanism: `~detect_visa.py` (`HP_DETECT_VISA`, from `tools/detect_visa.py`) prints `0` (no match), `1` (a match next to `run_setup.bat`) or `2` (every match below a subfolder), logs up to three matching paths and writes the first to `~visa.where`. It matches a line that, after any indentation, starts with `import` or `from` followed by `pyvisa` or `visa` (`from visa import ResourceManager` counts, Item 102), or a plain `import` line with `pyvisa` or `visa` later in its comma list (`import sys, os, pyvisa, csv`, field run 2026-12-16; a name after `#` or after a dot, `import os, my.pyvisa`, is not matched). Presence is read from the registry value `HKLM\SOFTWARE\National Instruments\NI-VISA` `CurrentVersion`. The installer is NI's current online bootstrapper, NI-VISA 26.5 (`ni-visa_26.5_online.exe`, the file the winget package `NI.NI-VISA` installs with the same quiet switches). The 21.5 online bootstrapper used from May 2026 ended with -125202 or -125083 within seconds in every unattended install, and the full offline 23.5 installer of the July 2025 copy (`NIVISA2350full.exe`) and the 24.0 runtime installer are no longer on NI's site (CI run 50222651046). It is downloaded with `curl` and, if that fails, with PowerShell (the same file), each allowed 1800 seconds. It runs silently with a ceiling of 90 minutes. NI's exit code -125071 (finished, Windows has to restart) prints a console `[WARN]` to restart Windows, and when the registry value is still absent the outcome is `install_pending_restart`, not a failure; -126300 (only NI Package Manager was installed) logs `install_failed (restart_then_rerun)` with a `[WARN]` to restart Windows and run `run_setup.bat` again; the registry is polled for about 15 seconds afterwards (`HP_NIVISA_WAIT_SECS` lengthens the wait for a diagnostic lane). The answer to the question is remembered for the rest of the invocation, so a provider cascade does not ask again. When the scan finds no import but the check run stops with pyvisa's own error `Could not locate a VISA implementation` (in `~run.out.txt` or `~run.err.txt`), the repair loop runs the same NI-VISA step once (`:visa_repair_from_error`, logged as `[VISA] repair: ...`); it does not run it again when the step already ran or the subfolder question had its answer (`tests/test_visa_repair.py`). The question is printed first and unconditionally, so it is on the screen and in the console log even when the answer is not read from the keyboard.
> - Log contract: `[INFO] Detected pyvisa/visa import; NI-VISA install may be required.`, `[INFO] Detected pyvisa/visa import only in a subfolder; the NI-VISA install needs your OK.`, `[INFO] No pyvisa/visa imports detected.`, `[VISA] pyvisa/visa import found in: <path> (top folder|subfolder)`, `[VISA] skipped (not_required)`, `[VISA] skipped (disabled)`, `[VISA] skipped (subfolder_only)`, `[VISA] present`, `[VISA] download method: <curl|powershell>`, `[VISA] installer file size: <n> bytes`, `[VISA] installer PE check: <PE_OK|NOT_PE>`, `[VISA] installer exit code: <n>`, `[VISA] install_success`, `[VISA] install_failed (download)`, `[VISA] install_failed (post_check_timeout) installer_rc=<n>`, `[VISA] install_pending_restart installer_rc=-125071`, `[VISA] install_failed (restart_then_rerun) installer_rc=-126300`, `[INFO] NI-VISA install for a subfolder-only import: accepted.` and `[INFO] Elevated: yes|no`.
> - Tests: `pyvisa.nivisa.outcome` (`tests/selfapps_pyvisa.ps1`, real and conda-full lanes) bootstraps a folder with a top-level `import pyvisa` and requires one of `present`, `install_success`, `install_failed` or `install_pending_restart` (REQ-008.1, REQ-008.22); `tests/test_visa_installer.py` pins the installer URL and download limits and, on the Windows runner's `self.pytest.unit`, runs the real block through cmd once per installer exit code (0, -125071, -126300, -125202); `pyvisa.detect` (REQ-008.21), `pyvisa.nivisa.reason` (REQ-008.23), `pyvisa.nivisa.disabled` (REQ-008.4) and `pyvisa.nivisa.warn` (REQ-008.18 to REQ-008.20) are in the same script. The hosted runners cannot install the driver (the installer exits with -125202), so `pyvisa.nivisa.warn` is live there and records a skip on a machine where the install does not fail. `self.nivisa.not_required` (`tests/selftest.ps1`, every lane) reads the setup log of the stub program, which imports nothing, for the not-required line and for the absence of any install line (REQ-008.3); `self.elevation.logged` (REQ-008.17) counts the elevation line in the same log. `tests/selfapps_pyvisa_subfolder.ps1` runs four folders: `self.nivisa.subfolder.declined` (REQ-008.7 to REQ-008.9, REQ-008.11, REQ-008.13: CI marker, question printed with the file named, no install step), `self.nivisa.subfolder.timeout` (REQ-008.11: the timed prompt, forced, with nobody answering), `self.nivisa.subfolder.accepted` (REQ-008.10) and `self.nivisa.topfolder.noprompt` (REQ-008.16). The scan rules (REQ-008.5, REQ-008.6) are checked by `tests/test_detect_visa.py` and, on the real bootstrapper with the install switched off, by two more rows of the same script (real and conda-full lanes): `self.nivisa.scan.skips` (REQ-008.5: `~` files, `~` folders and dot folders are skipped, a deep `import visa` is found and a match only in a subfolder is announced once) and `self.nivisa.scan.lookalike` (REQ-008.6: `pyvista`, `vision` and `pyviscoelastic` are not `visa`). The length of the wait (REQ-008.12) is read by `self.nivisa.signals.control` (`tests/selfapps_visa_signals.ps1`), which runs the real block with no signal and requires one console read with a 30 second wait that defaults to no. `pyvisa.nivisa.branch` stays at the requirement number: it accepts any `[VISA]` line.
> - REQ-008.24 to REQ-008.27: PyVISA imports its backend by a name it makes from the end of the library text (`pyvisa_sim` for `@sim`), so neither the import scan nor PyInstaller sees the package. `tools/detect_visa.py --sim-add requirements.txt` and `--sim-flags` (run as `~visa_sim.py`) look for a string in the code that ends in `@sim` (`"@sim"`, `"bench.yaml@sim"`, the `"@sim"` of a joined text). A comment does not count, and neither does a sentence that ends in the word, because the character before `@` must not be a space. The folders pipreqs leaves out are left out here too. `--collect-data` is needed because a bare `@sim` reads `default.yaml` out of the package. The NI-VISA driver step does not change: a program can hold both ways, so the simulator is no proof that the driver is not needed. Not covered: `@py` (pyvisa-py), a text put together so that no piece ends in `@sim`, a program that gets pyvisa only through another package, and the Nuitka build. Rows `self.visasim.undeclared`, `.declared`, `.not_asked` and `.switched` (`tests/selfapps_visa_sim.ps1`, uv lane) and `tests/test_detect_visa.py`.

---

## [REQ-007] Executable

**Goal.** The bootstrapper should leave the user with a one-file Windows executable (EXE) of the program, built the same way whichever provider made the environment, reused while nothing has changed, repaired (once the user has agreed to another run of the program) when the build missed a dependency the program uses, and never allowed to stop the setup that it follows.

- **REQ-007.1** [major] The bootstrapper **shall**, after the environment is set up, attempt to build a one-file executable of the entry program, except where REQ-007.3 or REQ-007.16 to REQ-007.19 say it builds nothing.
- **REQ-007.2** [major] The bootstrapper **shall** name the executable `<environment name>.exe`, where the environment name is the one REQ-003 defines, and put it in the `dist` folder of the program folder.
- **REQ-007.3** [major] The bootstrapper **shall**, when `dist\<environment name>.exe` exists and the sources it was built from have not changed (REQ-007.5), build nothing and start that EXE as REQ-018.3 says.
- **REQ-007.4** [major] The bootstrapper **shall** take as the sources of the EXE every `.py` file below the program folder, except the bootstrapper's own helper files (names that start with `~`) and the files in the folders `.git`, `.github`, `dist`, `.venv`, `.uv_env`, `__pycache__`, `.conda` and `site-packages`, together with `requirements.txt`, `pyproject.toml`, `runtime.txt` and, for a Flask app, the files of REQ-007.28.
- **REQ-007.5** [major] The bootstrapper **shall** compare a hash of the contents of those sources with the hash recorded when the EXE was last built, and **shall** take the EXE as current when the two are equal and as stale when they differ or when no hash was recorded, whatever the timestamps of the files say.
- **REQ-007.6** [major] The bootstrapper **shall**, when an EXE exists and is not reused because it is stale, print one line before it rebuilds that says that the EXE is not reused and why.
- **REQ-007.7** [critical] The bootstrapper **shall not** stop the setup because an EXE exits with a non-zero code: the environment and the dependencies are already installed, so the setup **shall** finish and the user **shall** be guided to run the program directly.
- **REQ-007.8** [major] The bootstrapper **shall**, when the verification run of a newly built EXE exits with a non-zero code, log that exit code and continue with the setup.
- **REQ-007.9** [minor] The bootstrapper **shall**, in the case of REQ-007.8, print a hint about the likely cause when the error output of the EXE shows one (a data file the program could not find, a module the EXE does not contain) and a general hint otherwise.
- **REQ-007.10** [major] The bootstrapper **shall**, when a reused EXE exits with a non-zero code and was not still running when the fail-fast probe window of REQ-018 ended, discard that EXE and build again instead of stopping.
- **REQ-007.11** [major] The bootstrapper **shall** build an EXE that contains the dependencies the program uses, including those that a static packager cannot see (plug-in and backend systems, submodules that are resolved at run time, imports by a computed name).
- **REQ-007.12** [minor] The bootstrapper **shall not** put into the EXE libraries that the program does not use, so that a small program does not inherit the bulk of whatever else is installed in the environment.
- **REQ-007.13** [major] The bootstrapper **shall**, when a newly built EXE fails at run time only because a dependency that is installed in the environment was left out of the bundle, and the user has consented under REQ-018.2 to the further runs of the program that the repair makes, repair the bundle and rebuild, in a bounded number of attempts so that the repair always ends.
- **REQ-007.14** [major] The bootstrapper **shall not** attempt the repair of REQ-007.13 for a failure it cannot fix mechanically (a dependency the user never installed, a fault in the user's own code), and **shall** let such a failure end the way REQ-007.7 says, with no extra rebuild.
- **REQ-007.15** [major] The bootstrapper **shall** attempt the EXE build whichever REQ-009 provider made the environment (uv, conda, the embedded Python or venv), by the same build step; the system Python is the exception that REQ-007.16 to REQ-007.19 state.
- **REQ-007.16** [critical] The bootstrapper **shall**, when the selected provider is the system Python, not install a build tool into it until the user has agreed to the build, in a question of its own that names the tool it would install.
- **REQ-007.17** [major] The bootstrapper **shall**, when the user agrees under REQ-007.16, build the EXE as it does for every other provider.
- **REQ-007.18** [major] The bootstrapper **shall**, when the user answers the question of REQ-007.16 with anything other than yes, or gives no answer, skip the build, state the reason in the setup log and build no EXE, and the setup **shall** go on.
- **REQ-007.19** [major] The bootstrapper **shall**, in a non-interactive run (Terms: `HP_NONINTERACTIVE` or the CI marker `HP_CI_LANE`), treat the question of REQ-007.16 as answered with no, without waiting.
- **REQ-007.20** [minor] The bootstrapper **shall** name the artifact and the tool in plain words ("EXE", "PyInstaller", "standalone .exe") in every message about the build, the verification or the failure of the executable, so that the user can tell that the message is about the optional one-file executable and not about the environment or the dependencies, which are already installed and usable.
- **REQ-007.21** [minor] The bootstrapper **shall**, in the general hint of REQ-007.9, say in plain words that an EXE and the interpreter often behave differently, so that the failure alone does not point to a fault of the bootstrapper or of the program.
- **REQ-007.22** [major] The bootstrapper **shall**, when a `.py` file next to the program has the name of a module that comes with Python, start its dependency scan, its installs with pip, its EXE build and the helpers that decide the Python version and the dependencies so that they load Python's module and do not run that file. With a system Python older than 3.11 this holds only for the helpers that decide the Python version.
- **REQ-007.23** [major] The bootstrapper **shall not** change how it builds the EXE under REQ-007.22 when the program uses that file as its own, so that the EXE holds the file the program means.
- **REQ-007.24** [minor] The bootstrapper **shall**, in the case of REQ-007.22, name the file on the console and in the setup log and say what it does about it.
- **REQ-007.25** [major] The bootstrapper **shall** put into the EXE of a Flask app the folders below the program folder in which the app looks for its templates and static files (the `template_folder` and `static_folder` of each `Flask` and `Blueprint` object in the entry file and the modules of the program it imports, or `templates` and `static` next to the file that makes the `Flask` object).
- **REQ-007.26** [major] The bootstrapper **shall not** put any other folder of the program into the EXE under REQ-007.25.
- **REQ-007.27** [minor] The bootstrapper **shall**, when it puts folders into the EXE under REQ-007.25, name them on the console.
- **REQ-007.28** [major] The bootstrapper **shall** take the EXE as stale when a file in a folder of REQ-007.25 was changed, added or deleted since the EXE was built, a change made while the program was running included.
- **REQ-007.29** [minor] The bootstrapper **shall**, when it puts folders into the EXE under REQ-007.25, say on the console that a change in them needs another run of `run_setup.bat`.
- **REQ-007.32** [minor] The bootstrapper **shall**, when it puts folders into the EXE under REQ-007.25, show on the console the PyInstaller options that do the same by hand.

> **Notes (non-normative).**
> - Rationale: the EXE is the optional, convenient end product of the setup, not a condition of it. The environment and the dependencies are installed and usable before the EXE is built, so a failure of the EXE (its build, its run or its reuse) must never be what stops a beginner from getting the program running (REQ-001). The freshness test uses a content hash and not file times because a ZIP, `xcopy` or `robocopy` delivery keeps the authored time of a file, so a changed file can be older than the EXE, and a time-only test then reused a stale EXE without a word. The three dependency files are in the hash because a change there changes what the EXE has to contain.
> - Mechanism: by default the build is `python -m PyInstaller -y --onefile --clean --name <environment name> <entry>`; `PVW_BUILDER` can choose Nuitka or both builders (REQ-009.17 to REQ-009.21). `tools/fast_check.ps1` (`HP_FAST_CHECK`) writes the hash to `~fast_check.hash.txt` after a build that succeeded, and compares it at the start of the next run, before a provider is chosen, so a current EXE is started without touching the environment. Recording the hash only after a successful build keeps a failed rebuild from vouching for a stale EXE. When PyInstaller fails, the Nuitka fallback and the choice by `PVW_BUILDER` apply (REQ-009.17 to REQ-009.21), and when no EXE can be built the program is run through the interpreter (REQ-018, REQ-027.1). The verification run of a new build is REQ-018.5 to REQ-018.7. The repair of REQ-007.13 is `:hidden_import_recover`: it adds `--hidden-import` and `--collect-submodules` for the module named in a `ModuleNotFoundError` that the build interpreter can find, at most three rebuilds. It starts the program again to read its error and after each rebuild, so it asks one question first (`:hidden_import_consent`, REQ-018.2, default no after 30 seconds); a no, no answer or a quiet run starts and rebuilds nothing, and the failure ends as REQ-007.7 says with the hint to add the package by hand. A known-idempotent setting (REQ-005.13) counts as the consent. The question and the declined path are the `self.repair.*` rows of REQ-018. A module that PyInstaller's warn file lists as missing is installed and the EXE rebuilt under REQ-005.9. The packager flags for the curated packages that load submodules by name (`sklearn`, `matplotlib`, `scipy`, `plotly`) are set before the build, and only when the program uses the package and the environment has it. The hints read the output of the EXE (`~run.out.txt`, `~run.err.txt`); their family is `[HINT][DATA_FILE]`, `[HINT][HIDDEN_IMPORT]` and `[HINT][RUNTIME_MISMATCH]`.
> - REQ-007.10: a cached EXE that exits non-zero within the window is taken as stale or as lacking something the freshness test cannot see, such as a DLL or a data file; one that was still running when the window ended is the user's program doing its work, so a later non-zero exit is its own outcome and the EXE is kept (REQ-027.2). A run without a console user has no probe window, so every non-zero exit of the reused EXE counts.
> - REQ-007.22 to REQ-007.24 (from the practice folder of the fifth batch of real-world programs, PR #612): `python -m` puts the current folder first on Python's search path, so an old exercise called `random.py` was imported by pipreqs, PyInstaller and Nuitka in place of Python's `random`. That ran the user's file, stopped the tool, and no EXE was built. `tools/std_names.py` (`:std_names_check`, run once the entry file is known) finds the `.py` files of the folder that have such a name, and reads the program to see which one it means: Python's when it uses names of the module and none that the file defines, the user's in every other case. A plain variable of the file counts as defined there, unless the program calls the name and Python has a function of that name. The tools are then started with `-P`, or `-I` before Python 3.11, which leave the folder out of the search path (a system Python before 3.11 gets neither: `-I` would also leave out packages installed for one user, so there the tools still load the file, as before, and only the helpers started with `-I` do not); PyInstaller and Nuitka only when no file is the user's own, because the EXE would otherwise hold Python's `calendar` where the program calls a function of its own `calendar.py`. The program itself is never started with these options, since it would not find its own other files. Setup's own helpers (`~*.py`) lie in the program's folder and run with `-I` for the same reason: a practice file called `re.py` was run by the helper that reads the Python version, and what it printed was taken for that version. Four helpers have to see the program's own files; they load what they need from Python before the folder is added to the search path. PyInstaller starts a second Python for its hooks and hands it the folder in `PYTHONPATH`, so in such a folder it is started through a line of code that empties that variable (`HP_STD_PYI`). Nuitka looks for the program's modules in the folder first, with or without the option, so the briefing of an EXE that Nuitka built asks for a new EXE after the rename. A folder with an `__init__.py` that has the name of a module of Python is not looked for. Test: `self.stdnames.*` (`tests/selfapps_std_names.ps1`, contract-uv lane) and `tests/test_std_names.py`.
> - REQ-007.16 and REQ-007.19: the system Python is shared with the user's other programs (REQ-014), so installing PyInstaller into it (Nuitka when `PVW_BUILDER` is `nuitka`, and then the question names Nuitka) is a second decision after the one of REQ-014.1. The gate reads all three signals of a non-interactive run (CLAUDE.md Item 135, which settled open question 2 in `docs/open-questions.md` for this gate).
> - Log contract: `[INFO] Fast path: reusing <exe>`; `[INFO] Fast path: not reusing <exe> because your .py or requirements files changed since it was built, or no build record was found; it will be rebuilt.`; `[WARN] Fast path standalone EXE (PyInstaller build) exited <n>; discarding cached EXE and rebuilding.`; `[WARN] EXE smokerun: exited <n> (non-zero)`; `[INFO] EXE smokerun: exited 0 (ok)`; `[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=<module> ...`; `[INFO] Pre-build collect-submodules:--collect-submodules=<package>`; `[INFO] REQ-007: system-Python EXE build consent: accepted.` or `declined.`; `[INFO] REQ-007: system-Python EXE build not consented; skipping PyInstaller packaging. ...`.
> - Tests: `self.exe.build` and `self.exe.run` (`tests/selfapps_envsmoke.ps1`, every lane) check that `dist\<environment name>.exe` exists and runs (REQ-007.1, REQ-007.2, and REQ-007.15 for the provider of the lane: uv in `real`, `cache` and `uv`, conda in `conda-full` and `justme-test`), and `self.fastpath` that the second run reuses it (REQ-007.3), as does `self.realapp.fastpath_rerun` for a multi-file program. `self.wording.rebuild_notice` (a `.py` edit) and `self.realapp.edit_rerun` (a `requirements.txt` edit) check that a stale EXE is rebuilt, really changes and is announced by one line (the whole notice with its reason, once in the setup log and before the line that starts the build), and that a first build prints no such line (REQ-007.4, REQ-007.6); `self.fastpath.hash.backdated_mtime` (`uv` lane) changes a file and sets its time before the EXE's (REQ-007.5). `tests/test_fast_check.py` runs `tools/fast_check.ps1` through real PowerShell over the file set of REQ-007.4 and the decision of REQ-007.5, including a newer timestamp alone and a change in an ignored folder. `self.exe.smokerun.xfail` (REQ-007.7, REQ-007.8) builds a program whose EXE fails and requires the logged non-zero exit, a setup that ends with exit code 0 and the post-flight panel that advises running the program directly through the interpreter; `self.exe.fastpath.graceful` (REQ-007.7, REQ-007.10) reuses an EXE that fails and requires the discard line, no hard stop and exit code 0 on both runs; `self.exe.smokerun.exedata.xfail` and `self.hint.hidden_import.wording` check the hints (REQ-007.9); `self.hint.runtime_mismatch` (`real` and `conda-full` lanes) requires that the closing note of a failed EXE run is exactly the two `[HINT][RUNTIME_MISMATCH]` lines, in the console and in the setup log, and that they say an EXE and the interpreter often behave differently (REQ-007.21). `self.exe.hidden_import` (REQ-007.11, REQ-007.13) answers yes to that question and repairs a module imported by a computed name, `self.exe.hidden_import.exhaust` (REQ-007.13) shows that the repair stops after three rebuilds with the setup finished, and `self.exe.smokerun.exedyn.xfail` (REQ-007.14) shows that a module that is not installed gets no repair. `self.collect.submodules` and the three `self.exe.warnfix` rows of the real warn-file repair (`real_warnfix`, `real_warnfix_delayed`, `pass`) check that a built EXE contains what the program needs (REQ-007.11). `self.collect.unused` (REQ-007.12, `contract-uv` lane) builds a program that uses the standard library only in a folder whose `requirements.txt` names plotly and requires that the listing of the contents of its EXE names no plotly module, the setup log shows no pre-build `--collect-submodules=plotly`, and the EXE reports that it cannot load plotly; a control EXE of the same program built by hand with `--collect-submodules=plotly` must name plotly more than a hundred times and load it. `self.exe.warnfix.venv_repair` (`uv` lane) builds under venv (REQ-007.15). `self.sysbuild.decline` (REQ-007.16, REQ-007.18) declines the system-Python build question and requires the question, the logged reason, no `dist` folder and a setup that goes on (exit code 0, the program run through the interpreter, status success); `self.sysbuild.nuitka_prompt` (REQ-007.16) requires that the question names Nuitka and not PyInstaller under `PVW_BUILDER=nuitka`; `self.sysbuild.ci_marker` (REQ-007.19) runs the gate with the CI marker and no answer and requires that the question is not read; `self.sysbuild.nonint` does the same with only `HP_NONINTERACTIVE` and no CI marker. Both `self.sysbuild` scenarios skip in the `conda-full` lane, where the other providers are switched off. `self.sysbuild.accept` (REQ-007.17, `contract-uv` lane) answers yes to both system-Python questions and requires, each once and in order, the consents, the private interpreter, the start of the build, the check run through the packaged EXE and the EXE under the ready line, none of the declined-path lines, state `degraded_env` with exit code 0 and the EXE started on its own exiting 0; `self.sysbuild.wording` (REQ-007.20) hands the console of that same run to `tools/exe_wording.py` and requires that no message about the build lacks the name of the EXE or a tool, and `tests/test_exe_wording.py` holds every console message of `run_setup.bat` to the same rule.
> - REQ-007.25 to REQ-007.29 and REQ-007.32 (from the Flask tutorial program of PR #617): a one-file EXE holds only code, so the server of a Flask app started and every page was an error 500. `tools/web_folders.py` (`:web_folder_flags`) reads the entry file and the program modules it imports, and starts nothing. The folders become `--add-data` options for PyInstaller and `--include-data-dir` options for Nuitka. These folders are part of the program, as its code is; a folder of data that a program reads or writes stays outside the EXE (Known Limitations). A folder whose path holds a space or a character other than ASCII letters, digits, `_`, `.` and `-` is left out with a warning, because the path goes into a command line. Not covered: `template_folder='.'` (it would sweep in the whole program folder), a folder whose name the code works out (the usual name is taken when that folder is there), `root_path`, files opened with `open_resource`, and the page folders of other web frameworks. An EXE built by an older `run_setup.bat` is reused until something changes; deleting it gets a new one. Tests: `self.flask.pages`, `.edit` and `.reuse` (`tests/selfapps_flask_pages.ps1`, contract-uv lane) fetch the pages from the running EXE; `tests/test_web_folders.py` runs the finder and the reuse check on more shapes of app. No row reads the pages of an EXE built by Nuitka.
> - Not checked: no row builds an EXE under the embedded Python; the accepted system-Python build (REQ-007.17) runs under a virtual environment that stands in for the system Python, so installing PyInstaller does not touch the runner's own interpreter, and what is specific to a python.org installation (its folder layout, its registry entries and the `py` launcher) is not verified; REQ-007.12 is checked for one package (plotly) by looking into a built EXE (`self.collect.unused`), and for the other curated packages by the unit test of the double gate (`tests/test_collect_submodules.py`); the wording rule of REQ-007.20 is held for every message of `run_setup.bat` by a static test and for one real accepted run by `self.sysbuild.wording`, and the messages of a failing build are read only by the static test and the rows that reach them.

---

## [REQ-018] Controlled execution of user code

**Goal.** The bootstrapper should get the user's program running and verified, and should treat every run of it
as potentially destructive. Running the program is the point (a beginner who cannot launch it is exactly who this
tool serves), but a program is not guaranteed to be idempotent: one run can overwrite files, send network
requests or email, change a database or drive connected hardware, for example a VISA or serial instrument. The
bootstrapper should therefore run the program once per invocation and should ask before any further run.

- **REQ-018.1** [critical] The bootstrapper **shall** start the user's program at most once per invocation,
  through one launch method, except for a further run the user has consented to under REQ-018.2.
- **REQ-018.2** [critical] The bootstrapper **shall** obtain the user's explicit consent, in a prompt that names
  the risk that the program may not be safe to run twice, before any run beyond the single automatic run,
  whether a re-run or a run through the other launch method, except a run that the user has requested with a
  setting under REQ-018.35.
- **REQ-018.3** [major] The bootstrapper **shall**, when a current, already-verified EXE exists (the sources are
  unchanged since it was built), start that EXE directly, with no prompt, no console interaction of its own and
  no time limit; this start is the invocation's single run.
- **REQ-018.4** [major] The bootstrapper **shall not** force-stop a program it started under REQ-018.3; a
  program that keeps running is the user's application and is left to run.
- **REQ-018.5** [major] The bootstrapper **shall**, when it builds or rebuilds the EXE, verify the build by
  running the EXE once, after a clear warning that this run is a throwaway check so that the user does not
  start real work in it.
- **REQ-018.6** [major] The bootstrapper **shall** force-stop the verification run of REQ-018.5 only if the run
  has produced no output 30 seconds after it started; any output, including a prompt that waits for input,
  **shall** keep the run going for as long as it needs.
- **REQ-018.7** [minor] The bootstrapper **shall** end the re-verification run inside the `--hidden-import`
  auto-recovery loop after 30 seconds, whatever output the run produces.
- **REQ-018.8** [major] The bootstrapper **shall**, after a successful build and verification, offer to launch
  the application untimed for real; the offer **shall** be consent-gated and name the side-effect and
  idempotency risk, and declining **shall** leave the verified EXE and the post-flight guidance in place.
- **REQ-018.9** [critical] The bootstrapper **shall**, in a non-interactive run, decline each elective offer
  (the post-execution checkpoint, the optimized build, the missing-package install and the last-chance offer)
  without waiting for input, except a run that the user has requested with a setting under REQ-018.35.
- **REQ-018.10** [major] The bootstrapper **shall** read the error output of each run it makes (the EXE
  verification run, the interpreter run and the optional second run) whatever the exit code, and **shall**, when
  that output shows `ModuleNotFoundError: No module named X` for an X that is not installed in the environment,
  name X on the console right after the run and again at the end.
- **REQ-018.11** [major] The bootstrapper **shall**, in the message under REQ-018.10, tell the user to add X, or
  the package that provides it, to the file the dependencies come from and to run again: `requirements.txt`, the
  `[project]` dependencies in `pyproject.toml` or the PEP 723 header of the script, whichever the run reported
  as its dependency source. When the import-to-package table of `tools/runtime_module_scan.py` names a package with another
  name, the message and the reminder at the end name that package (for example `legacy-cgi` for `cgi`, which Python 3.13
  removed and which no PyPI package is named after).
- **REQ-018.12** [major] The reading step of REQ-018.10 **shall** install nothing, edit no file and not start
  the program again.
- **REQ-018.13** [minor] The bootstrapper **shall not** report a standard library module (such as `tkinter`) or
  a module that sits next to the script as missing, and **shall** skip the check of REQ-018.10 on the
  cached-EXE fast path.
- **REQ-018.53** [major] The bootstrapper **shall**, when the error output of a run shows that the program stopped on one
  of a list of common names that Python no longer has, say which name that is and, unless REQ-018.56 applies, the newest
  Python version that has it and what to put in `runtime.txt`.
- **REQ-018.54** [minor] The bootstrapper **shall** repeat the message of REQ-018.53, REQ-018.55 or REQ-018.58 at the end of
  the run.
- **REQ-018.55** [major] The bootstrapper **shall**, when the error output of a run shows that the program stopped on one
  of a list of common names that came with a later Python version, say which name that is, the version it came with and
  what to put in `runtime.txt`.
- **REQ-018.56** [major] The bootstrapper **shall**, when the program's own syntax needs a later Python version than the
  newest one that has the name of REQ-018.53, name the change to the program and no Python version.
- **REQ-018.57** [major] The bootstrapper **shall**, when it installs or names a package for a standard library module that
  Python 3.12 or 3.13 removed, use the package that has that module.
- **REQ-018.58** [minor] The bootstrapper **shall**, when the error output of a run shows that the program stopped on one
  of a list of common names of Python 2, say that the program looks like it was written for Python 2.
- **REQ-018.59** [major] The bootstrapper **shall**, before it asks the question of REQ-018.60, show the current content and
  the new content of `runtime.txt`.
- **REQ-018.60** [major] The bootstrapper **shall**, at the end of an interactive run whose message under REQ-018.53,
  REQ-018.55, REQ-018.80 or REQ-021.15 names a Python version for `runtime.txt`, ask the user to choose "do both steps for me", "change
  the file only" or "do nothing", with "do nothing" as the default.
- **REQ-018.61** [major] The bootstrapper **shall**, when the user chooses "do both steps for me", write the named Python
  version to `runtime.txt` and run the setup again in the same window with the same entry file and program arguments.
- **REQ-018.62** [major] The bootstrapper **shall**, when the user chooses "change the file only", write the named Python
  version to `runtime.txt` and end the run.
- **REQ-018.63** [critical] The bootstrapper **shall** leave `runtime.txt` as it is when the user chooses "do nothing" and in
  a non-interactive run.
- **REQ-018.64** [major] The bootstrapper **shall not** ask the question of REQ-018.60 about a Python version that the setup
  already used since the user started it.
- **REQ-018.65** [minor] The bootstrapper **shall not** ask the question of REQ-018.60 when `PVW_TARGET_PY`,
  `PVW_PYTHON_EXE` or `PVW_WORKSPACE` is set, or when `runtime.txt` already names the version.
- **REQ-018.80** [major] The bootstrapper **shall**, when uv could not install the packages of `requirements.txt` because one of them has
  no ready-made build for the Python in use, and the program then stops because a module is missing, name that package and the
  newest older Python version for `runtime.txt` that has a build of it.
- **REQ-018.81** [minor] The bootstrapper **shall not**, next to the message of REQ-018.80, advise the user to add the missing
  module to `requirements.txt` or ask the question of REQ-018.14.
- **REQ-018.82** [major] The bootstrapper **shall not** give the message of REQ-018.80 for a Python version that is too old for the
  syntax or the standard library modules the program uses.
- **REQ-018.83** [major] The bootstrapper **shall not** ask whether to try the next provider (REQ-005.10) when what uv could not install
  is a package with no ready-made build for the Python in use but one for an older Python, and **shall** log that reason.
- **REQ-018.14** [major] The bootstrapper **shall**, when REQ-018.10 finds a missing module, ask the user once
  per invocation whether to install the packages it lists, before it installs anything, edits a dependency
  file or rebuilds, and **shall** wait at most 30 seconds for the answer.
- **REQ-018.15** [major] The bootstrapper **shall**, when the answer under REQ-018.14 is not an explicit yes (N,
  a bare Enter or no answer), install nothing, edit nothing, rebuild nothing and only name the module as
  REQ-018.10 does.
- **REQ-018.16** [major] The bootstrapper **shall not** make the offer of REQ-018.14 when the selected
  interpreter is a system Python, when no interpreter was selected, or when the EXE was built by the fallback
  build system, and **shall** log that the offer was not made.
- **REQ-018.17** [major] The bootstrapper **shall**, on a yes under REQ-018.14, install each listed package into
  the program's own environment.
- **REQ-018.18** [major] The bootstrapper **shall**, on a yes under REQ-018.14, add each installed package to
  `requirements.txt` unless it is already listed, whatever the dependency source of the run is.
- **REQ-018.19** [major] The bootstrapper **shall**, on a yes under REQ-018.14 and when the run has an EXE,
  rebuild the EXE with `--hidden-import` and `--collect-submodules` for each installed module.
- **REQ-018.20** [major] The bootstrapper **shall**, on a yes under REQ-018.14, run the program once more to
  check (the yes covers that run), and **shall** state in the log `verified` when the output no longer names
  the module and that it still does otherwise.
- **REQ-018.21** [major] The bootstrapper **shall**, when an install or rebuild under REQ-018.14 fails, stop
  that step there and not start a provider cascade.
- **REQ-018.22** [minor] The bootstrapper **shall** list, in the prompt of REQ-018.14, every package it would
  install, naming the package that provides a module from a small table (`cv2` is `opencv-python`, `PIL` is
  `pillow`) and using any other module name as the package name.
- **REQ-018.23** [major] The bootstrapper **shall**, when the verification run of a fresh build under the uv
  provider ends with an exit code that is neither 0 nor -1, ask the user, with no time limit and before the
  build is finished, to choose "it worked", "run it again with Python", "try again with Miniconda" or "it didn't
  work, or I'm not sure", with "it didn't work, or I'm not sure" as the default.
- **REQ-018.24** [major] The bootstrapper **shall** show, before the question of REQ-018.23, the last non-blank
  line of the program's error output, with every character outside printable ASCII replaced by `?` and cut at
  200 characters.
- **REQ-018.25** [major] The bootstrapper **shall** state, in the Miniconda choice of REQ-018.23, that the
  program runs once more.
- **REQ-018.26** [major] The bootstrapper **shall not** make the offer of REQ-018.23 when the program exited 0,
  when the bootstrapper force-stopped a silent verification run, when the cached EXE was reused, when the
  provider is not uv, when an earlier prompt already approved a provider cascade, when the offer of
  REQ-018.14 already asked about the run, when the accepted post-execution checkpoint ran the program through
  the interpreter and it exited 0, or when the question of REQ-018.60 follows at the end of the run.
- **REQ-018.27** [major] The bootstrapper **shall**, when the user chooses "try again with Miniconda", continue
  with the Miniconda provider through the provider cascade of REQ-009.
- **REQ-018.28** [major] The bootstrapper **shall**, when the verification run of a fresh build under the
  Miniconda provider, reached through a provider cascade, was force-stopped after the program produced no
  output, ask the user once whether the program opened and worked, with "no" as the default.
- **REQ-018.29** [major] The bootstrapper **shall**, after the question of REQ-018.28, record the build as
  confirmed by the user only when the user answers yes explicitly.
- **REQ-018.30** [major] The bootstrapper **shall** state in the question of REQ-018.28 that the check stops the
  program 30 seconds after it started.
- **REQ-018.31** [major] The bootstrapper **shall not** ask the question of REQ-018.28 when the program ended by
  itself, including with exit code -1, or when the provider is not the Miniconda provider reached through a
  provider cascade.
- **REQ-018.32** [minor] The bootstrapper **shall**, when the error output of a verification run contains
  `DLL load failed` and `msvcp140.dll` or `vcruntime140_1.dll` is missing from the Windows System32 folder, print
  one warning that names the missing file, says the Microsoft Visual C++ runtime may be missing and gives its
  download address (`https://aka.ms/vc14/vc_redist.x64.exe`), and **shall not** install the runtime. It
  **shall not** print that warning when both files are present or when the error is not a `DLL load failed`
  error.
- **REQ-018.33** [major] The bootstrapper **shall**, when the EXE it has just built cannot be started by Windows
  at all (for example a text-file stub, an empty file or a cut-off copy), end the verification run of REQ-018.5
  at once, say that the program could not be started and show the reason Windows gave, not count that run as a
  verification, remove that file, and check the program through the interpreter instead; that interpreter run
  **shall** be the invocation's single run (REQ-018.1).
- **REQ-018.34** [major] The bootstrapper **shall**, when the cached EXE of REQ-018.3 cannot be started by Windows
  at all, discard it and rebuild it as for a stale EXE, without waiting for the file that could not be started.
- **REQ-018.35** [major] The bootstrapper **shall**, when a super-user setting whose documented purpose is a
  further run of the program is set (`PVW_BUILDER=both`, REQ-009.20), take the setting as the user's explicit
  consent under REQ-018.2 to that run, in a non-interactive run as in an interactive one.
- **REQ-018.36** [minor] The bootstrapper **shall**, before a run that REQ-018.35 covers starts, say in the log
  that the program starts once more and for how long at most.
- **REQ-018.37** [major] The bootstrapper **shall**, on a yes under REQ-018.14, say in the prompt of REQ-018.14
  and in the log that `requirements.txt` receives each installed package.
- **REQ-018.38** [major] The bootstrapper **shall**, in the offer of REQ-018.8, state in its first words, before
  the warning about side effects, that the second run is an optional extra diagnostic check.
- **REQ-018.39** [major] The bootstrapper **shall**, in the question of REQ-018.23, state what each choice
  changes: before the choices, that "it worked" and "it didn't work, or I'm not sure" change only the closing
  summary and save nothing for a later run; beside "run it again with Python", that it runs the program once more
  and asks again; and beside "try again with Miniconda", that later runs that set up the environment again start
  with Miniconda when the program works there (REQ-009.9).
- **REQ-018.40** [major] The bootstrapper **shall**, when the user chooses "it worked" in the question of
  REQ-018.23, end the run with the summary of a verified build instead of the warning that the build could not be
  verified, with a note that the verification run exited with its exit code and that the user said it worked, and
  **shall not** remember the answer for a later run.
- **REQ-018.41** [major] The bootstrapper **shall**, when the user chooses "run it again with Python" in the
  question of REQ-018.23, run the program once more through the environment's Python interpreter without a time
  limit, say the exit code of that run and ask the question again, keeping the first run's exit code as the
  outcome of the verification.
- **REQ-018.42** [minor] The bootstrapper **shall**, before it reads the answer to the question of REQ-018.23 from
  the console, discard the keys pressed before the question was asked, and **shall not** discard anything when its
  input is redirected.
- **REQ-018.43** [major] The bootstrapper **shall** pass to the verification run of REQ-018.5 every line of its
  standard input that none of its own questions has read.
- **REQ-018.44** [minor] The bootstrapper **shall**, before it reads the answer to the post-execution checkpoint of
  REQ-018.8 from the console, discard the keys pressed before the question was asked, and **shall not** discard
  anything when its input is redirected.
- **REQ-018.45** [minor] The bootstrapper **shall**, before it reads the answer to the window question of REQ-018.28
  from the console, discard the keys pressed before the question was asked, and **shall not** discard anything when
  its input is redirected.
- **REQ-018.46** [minor] The bootstrapper **shall**, before it reads the answer to the optimized-build question of
  REQ-018.2 from the console, discard the keys pressed before the question was asked, and **shall not** discard
  anything when its input is redirected.
- **REQ-018.47** [minor] The bootstrapper **shall**, before it reads the answer to the install question of
  REQ-018.14 from the console, discard the keys pressed before the question was asked, and **shall not** discard
  anything when its input is redirected.
- **REQ-018.48** [minor] The bootstrapper **shall**, before it reads the answer to the question that asks to start
  the program again for a repair of the EXE (REQ-018.2) from the console, discard the keys pressed before the question
  was asked, and **shall not** discard anything when its input is redirected.
- **REQ-018.49** [major] The bootstrapper **shall**, when the verification run of a fresh build under the
  Miniconda provider, reached through a provider cascade from uv, ends with an exit code that is neither 0 nor -1
  and no step of the Miniconda tier has failed and the question of REQ-018.60 does not follow at the end of the
  run, ask the user once, with no time limit, whether the program worked anyway, with "no" as the default, and say
  in that question that a yes makes later setups start with Miniconda.
- **REQ-018.50** [major] The bootstrapper **shall**, after the question of REQ-018.49, record the build as confirmed
  by the user, and the Miniconda provider under REQ-009.9, only when the user answers yes to that question explicitly.
- **REQ-018.51** [major] The bootstrapper **shall**, on a yes to the question of REQ-018.49, end the run with the
  summary of a verified build instead of the warning that the build could not be verified, with a note that the
  verification run exited with its exit code and that the user said it worked.
- **REQ-018.52** [minor] The bootstrapper **shall**, before it reads the answer to the question of REQ-018.49 from
  the console, discard the keys pressed before the question was asked, and **shall not** discard anything when its
  input is redirected.
- **REQ-018.70** [major] The bootstrapper **shall**, when a run of the program ends with an error about a full path that the
  program's code holds and whose folder is not on this computer, name the file and the line that hold the path.
- **REQ-018.71** [major] The bootstrapper **shall**, with the message of REQ-018.70, say how to change that line so that the
  program finds its file on this computer.
- **REQ-018.72** [major] The bootstrapper **shall**, when a run of the program ends because a text file is not UTF-8 and one
  call in the program's code reads that file, show that call as it is and as it has to be.
- **REQ-018.73** [minor] The bootstrapper **shall**, with a message of REQ-018.70, REQ-018.72, REQ-018.75, REQ-018.90 to REQ-018.92,
  REQ-018.95 or REQ-018.97, leave out the general hint of REQ-007.9.
- **REQ-018.74** [minor] The bootstrapper **shall** repeat a message that REQ-018.73 lists after the briefing of REQ-016.
- **REQ-018.75** [major] The bootstrapper **shall**, when the entry file is a Streamlit app, show the command that starts it with
  the prepared interpreter.
- **REQ-018.76** [major] The bootstrapper **shall not**, in the briefing of a program that gets a message of REQ-018.75, REQ-018.90 to
  REQ-018.92 or REQ-018.97, name the EXE or a plain start of the entry file as the way to run it.
- **REQ-018.90** [major] The bootstrapper **shall**, when the entry file makes a FastAPI or Flask app, starts no web server and ends
  without an error, show the command that starts the app's web server and the address of its page.
- **REQ-018.91** [major] The bootstrapper **shall**, when the entry file is a file of pytest tests that a plain start does not run,
  show the command that runs the tests.
- **REQ-018.92** [major] The bootstrapper **shall**, when the entry file is the `manage.py` of a Django site and was started without a
  command or stopped in the EXE because the web server could not restart itself, show the command that starts the web server.
- **REQ-018.93** [critical] The bootstrapper **shall not**, when a run ends without an error and a message of REQ-018.90 to REQ-018.92
  applies, say that the program is ready or that it ran.
- **REQ-018.94** [minor] The bootstrapper **shall**, after a start of the reused EXE (REQ-007), show again the start command that the
  run that built the EXE showed.
- **REQ-018.95** [major] The bootstrapper **shall**, when a run of the program ends with an error about an environment variable that is
  not set, name the variable and show the command that sets it, or, when Windows already keeps a value under that name for the user,
  say that a window opened from now on knows it.
- **REQ-018.96** [critical] The bootstrapper **shall not**, with the message of REQ-018.95, ask for the value of the variable.
- **REQ-018.97** [major] The bootstrapper **shall**, when a run of the program ends because Playwright did not find its browser, show
  the command that starts the program with the prepared interpreter and, unless that browser is on the computer, the command that
  installs it.

> **Notes (non-normative).**
> - Rationale: the bootstrapper cannot know whether the program is safe to run twice, so the run that verifies
>   a build is also the user's run wherever that is possible, and every other run is the user's decision.
> - REQ-018.3: a start that ends with a non-zero exit is still treated as a stale or broken EXE and triggers a
>   rebuild ([REQ-007]); once the fail-fast window has passed, a later non-zero exit is the program's own
>   outcome and the EXE is kept.
> - REQ-018.6 is the only primary verification run that can be force-stopped at all. The separate re-verification
>   of REQ-018.7 exists only to confirm that one specific repair worked.
> - REQ-018.38 and REQ-018.39: a reader of a prompt reads the line directly above the question first, so the reason
>   comes first and the risk sentence follows unchanged (`self.checkpoint.reason`, `tests/selfapps_postexec_checkpoint.ps1`,
>   `real` and `conda-full` lanes), and the offer's eight lines are judged line for line in a real run
>   (`self.lastchance.choices`, `tests/selfapps_lastchance.ps1`, `real` lane); `tests/test_prompt_clarity.py` pins the
>   wording and holds each claim against the batch. "Later runs that set up the environment again"
>   means a run that reaches provider selection: a run that reuses a still fresh cached EXE does not (REQ-009.10).
> - REQ-018.39 (decided 2026-12-25): the old wording named "the warning" beside the choices before the user had seen
>   one, so the sentence about the closing summary now stands once, above the choices.
> - REQ-018.49 to REQ-018.52 (decided 2026-12-25): a program that ends with a non-zero exit code may still have done
>   its job, and on the Miniconda tier there is no later provider to try, so the run ended without asking and the next
>   full setup started with uv again. The question is asked once, by the same rules as the window question of
>   REQ-018.28 (no time limit, a bare Enter is no, an automated run is not asked). Whether a yes should also end
>   with the plain summary is open question 1 of the 2026-12-25 section of `docs/open-questions.md`. Rows:
>   `self.lastchance.conda_yes`, `.conda_enter` and `.cascade_again` (`tests/selfapps_lastchance.ps1`, `uv` lane) and
>   `self.typedkeys.conda` (`tests/selfapps_typed_keys.ps1`, `contract-uv` lane).
> - REQ-018.40 to REQ-018.42 (decided 2026-12-17, the answer to open question 1 of the field feedback of 2026-12-03):
>   "it worked" is the user's word that the program did what it should, so the run ends like a verified one; nothing
>   is remembered between runs, so the next fresh build asks again. "Run it again with Python" lets a user who
>   declined the post-execution checkpoint, or who wants to see the program once more, decide after a run that did not
>   come from the EXE. Rows: `self.lastchance.worked` and `.errline` (the ending), `self.lastchance.rerun`
>   (`tests/selfapps_lastchance.ps1`, `real` lane).
> - REQ-018.42 and REQ-018.44 to REQ-018.48: a key pressed while the program ran, for example Enter or a `y` typed at
>   a program that no longer listened, stays in the console and would answer the next question before the user had
>   read it. Each of the six questions that follow a run discards those keys first. A redirected input is not a
>   person at a keyboard, so a script that pipes its answers keeps all of them. Rows: `self.typedkeys.*`
>   (`tests/selfapps_typed_keys.ps1`, `contract-uv` lane), which type into a real console before and after each
>   question.
> - REQ-018.8 and REQ-018.2: the second-run prompts (the post-execution checkpoint and the optimized build, whose
>   prompt says that building starts the program once more for up to 30 seconds to check it works, so the user
>   should say no if running it twice could cause harm) are the consent prompts of REQ-018.2.
> - REQ-018.9 names the elective offers, which read both signals of the Terms section's non-interactive
>   run. So do the consent gates of the provider cascade, the system Python, the system-Python build and a corrupt
>   conda install since CLAUDE.md Item 135; the connectivity retry reads `HP_NONINTERACTIVE` only (open
>   question 2 in `docs/open-questions.md`) and is worded in its own requirement.
> - REQ-018.10: a program can print `ModuleNotFoundError` and still exit 0, because a window toolkit catches an
>   error raised in a button handler, prints it and keeps running. The fast path skips the check because it
>   runs before any interpreter is chosen. `pyproject.toml` and a PEP 723 header outrank
>   `requirements.txt` for a conflict about one package (REQ-005.1), so the advice names the file the run reported as its source.
> - REQ-018.53 to REQ-018.58 are a hint and nothing more: the environment is not changed and the program is not started again
>   until the user edits `runtime.txt` or the program, or answers the question of REQ-018.60. The names are a short table of typical ones
>   (`tools/old_python.py`: `collections.Mapping` up to 3.9, `inspect.getargspec` 3.10, `assertEquals` 3.11, `ast.Str` 3.13,
>   `tomllib` from 3.11, `raw_input` and others), each run on CPython 3.8 to 3.15. The newest version that has them all is
>   named, never one below 3.8, the oldest that uv has for Windows. A name the program itself defines, or one that it
>   expects to be missing (`except ImportError`, also when it prints that error), does not count; the files of a package next to
>   the program do. `[HINT][RUNTIME_MISMATCH]` and the advice to add a module
>   are not shown next to it, since the cause is known. Not covered: a program that uses modern syntax only in the types of
>   its functions (`list[int]`) and old names too can need a second round.
> - REQ-018.59 to REQ-018.65 (asked for by the maintainer on 2026-12-27; `:python_switch_gate`, `tools/python_switch.py`): Python 2
>   code and a program that no single Python can run get no question, because their messages name no version for `runtime.txt`.
>   The question has no time limit. The old content of `runtime.txt` stays in `~setup.log`. A new start is a new run
>   of the whole file, not a loop inside it, so it begins with nothing from the first one but `~python_switch.txt`, the list of
>   versions already used, which it reads and deletes. A program that needs another change after the first can therefore be asked
>   about once per version, and each time only after a yes. REQ-018.65: in each of these cases a new `runtime.txt` would not
>   change the Python of the next run. Rows `self.oldpy.switch`, `.file`, `.declined`, `.once` and `.conda`.
>   REQ-018.80 to REQ-018.83 (`:no_build_hint`, `:no_build_cascade`, `tools/no_build.py`; found by the tutorial program `pygame_ball`, PR #617): pygame 2.6.1
>   has ready-made builds up to Python 3.13, so on a newer one uv tries to build it from source and stops. The package is read
>   from uv's own message, and uv is then asked (`uv pip compile --only-binary <package>`, which installs nothing) for this Python
>   and for each older one, so the pins of `requirements.txt` count and no list of packages has to be kept. For another package that comes only as
>   source uv can run that package's build to read what it needs, as the install before it did. Nothing is said when the
>   repair after the build installed another version. REQ-018.83: conda-forge had no pygame, kivy or open3d for Python 3.15 either
>   (2026-12-27), and Miniconda would first be downloaded to find that out. Not covered: conda, venv and the embedded Python. Row `self.oldpy.no_build`.
> - REQ-018.57: `imp` is in `zombie-imp`, `audioop` in `audioop-lts`, `cgi` in `legacy-cgi`, `distutils` in `setuptools`,
>   and `aifc`, `asynchat`, `asyncore`, `chunk`, `imghdr`, `mailcap`, `nntplib`, `pipes`, `smtpd`, `sndhdr`, `sunau`, `telnetlib`, `uu` and
>   `xdrlib` in `standard-<name>`; each was installed and imported on Python 3.14. The table stands in
>   `tools/runtime_module_scan.py`, `tools/parse_warn.py` and `tools/autopep_merge.py`, and
>   `tests/test_old_python.py` holds them equal. `binhex`, `lib2to3` and `dummy_threading` have no package, so REQ-018.53
>   names the last Python that has them.
> - REQ-018.14 to REQ-018.22 and REQ-018.37: the answer prompt waits 30 seconds, and a quiet run, a CI run and a bare Enter all
>   mean no. A native DLL that a newly installed conda package needs is not bundled by the rebuild.
> - REQ-018.18 and REQ-018.37: the added line lasts because the merge of the dependency lists (REQ-005.1) keeps a change to
>   `requirements.txt` since the last good run. The offer edits no other file: `pyproject.toml` is never
>   rewritten, and a PEP 723 header is brought up to date only by the usual write-back of a later run. Before that
>   merge existed, a `pyproject.toml` or PEP 723 list was copied over `requirements.txt` on every run, so the
>   offer edited nothing for those two sources and told the user which file to edit.
> - REQ-018.23 to REQ-018.27: untimed on purpose, because it is a decision and not a timeout guard. A late
>   approval reuses the provider cascade and does not change it. The question is not asked on the cached-EXE
>   fast path because the offer sits at the end of a fresh build.
> - REQ-018.28 to REQ-018.31: a window application never exits by itself, so the check stops it; only an
>   explicit yes lets the next run start with the remembered provider (REQ-009). The bootstrapper recognises a
>   stopped silent run by a marker the smoke runner writes, not by exit code -1 alone, because a failed launch
>   or a program that exits with -1 on its own also leaves -1.
> - REQ-018.70 to REQ-018.76 (three of the beginner mistakes in PR #612) are advice only: no file of the user is changed and nothing is
>   started. `tools/run_advice.py` reads the last error of a run (`~run.err.txt`) and the code of the entry file and of the files next
>   to it that it imports, `tools/start_advice.py` the entry file. A path the user typed, one built from `__file__` and a plain file name
>   are not in the code as a full path, so they keep the older hint. A folder that is there but lacks the file gets a word about the
>   name and a hidden ending. For a file that is not UTF-8 the change is `encoding="cp1252"` (the code page of this Windows, or `utf-16`):
>   Excel saves a plain CSV in that code page, and `open()` with no encoding reads UTF-8 since Python 3.15 (PEP 686). It is shown
>   only when one call can be the one, and never for a workbook or another binary file. An older Python would read the file too,
>   but not the CSV of a pandas program, so the program is what changes. A program that names `streamlit.web` or runs the
>   command `streamlit` itself starts the app on its own and gets no message. An EXE of a Streamlit app is still built and does not
>   work. The cached-EXE fast path has no interpreter, so nothing is said there. Tests: `self.advice.*`
>   (`tests/selfapps_run_advice.ps1`, contract-uv lane), which follow the advice and bootstrap again, and `tests/test_run_advice.py`.
> - REQ-018.90 to REQ-018.97 (the getting-started tutorials of PR #617) are advice only too. A FastAPI app, a Flask app without
>   `app.run()` and a file of tests load and end with exit code 0, which used to read as a success. Now the briefing opens with
>   `SETUP COMPLETE -- BUT YOUR PROGRAM IS NOT STARTED YET`, and the second start (REQ-018.8) and the optimized build are not offered.
>   The state and the exit code of the bootstrapper stay `ok` and 0, because the environment and the EXE are fine. A program that names a
>   web server (`uvicorn`, `waitress` and others) or calls `run` on its app starts itself and gets no message, and neither does a run
>   that ended with another error. When `uvicorn` or `pytest` is not installed, the message says which line to add to `requirements.txt`.
>   Django's `runserver` starts itself a second time, which an EXE cannot do; with `--noreload` the EXE serves the site, but a database
>   next to `manage.py` is in the EXE's temporary folder and is gone afterwards, so Python is what the message puts first.
> - REQ-018.95: the name comes from the error (a word that ends in `_KEY`, `_TOKEN`, `_SECRET` or `_PASSWORD`), from the program's own
>   `os.environ["NAME"]`, or, for the packages `anthropic` and `google-genai`, whose errors name none, from a small table in
>   `tools/need_advice.py`. The command is `setx`, because a value set with it is there for every window opened later. The value itself
>   is never looked at or printed. REQ-018.97: an EXE looks for Playwright's browser inside itself, so it cannot find an installed one.
>   Tests: `self.start.*` and `self.need.*` (`tests/selfapps_start_advice.ps1`, contract-uv lane), which run the commands as printed, and
>   `tests/test_start_advice.py`.
> - Rows that run the real bootstrapper and read the console: `self.launch.cap.silent` and `.output`
>   (`tests/selfapps_launch_cap.ps1`, contract-uv lane) for REQ-018.6, where the EXE the runner started for a silent
>   program is force-stopped about 30 seconds after it started, and a program that prints a prompt and waits is answered
>   after 46 seconds and ends by itself with exit code 0 and no TIMED OUT line; `self.runtime.scan.skipped` and `.fastpath`
>   (`tests/selfapps_runtime_modnotfound.ps1`, real lane) for REQ-018.13, where only the package nobody installed is
>   reported, a standard library module and a module next to the script are not, and the cached-EXE fast path reports
>   nothing; `self.runtime.install.submodules` (`tests/selfapps_runtime_install.ps1`, real lane) for REQ-018.19, where the
>   rebuilt EXE loads a submodule that only `--collect-submodules` brings in and a control build with `--hidden-import`
>   alone does not; and for REQ-018.30 the three exact lines of the window question, judged in
>   `self.lastchance.window_yes` (`tests/selfapps_lastchance.ps1`, uv lane). The first pair measures the process the runner
>   started, which is the bootloader: a onefile EXE is two processes, so those rows do not show when the program below
>   the bootloader stops, and whether it outlives the stop is recorded and not judged (backlog Item 110).
>
> - REQ-018.32: a package such as PyMuPDF fails to import on a machine without the Visual C++ runtime, and the
>   error alone does not say why. The warning is printed next to the offers that follow a failed run (the EXE
>   verification, the interpreter run, and the interpreter run a user watching sees), and it needs no
>   administrator rights because nothing is installed.
>
> - REQ-018.33 and REQ-018.34: an interrupted build or an antivirus quarantine can leave a file with the EXE's name
>   that Windows refuses to start; before this was handled the check waited for a process that never ran, and the
>   step ran until the job was cancelled. The reason line is the one Windows reports (for example "The specified
>   executable is not a valid application for this OS platform."), cut to one printable line.
> - REQ-018.35 and REQ-018.36: decided by the maintainer on 2026-10-24 (option A of what was open question 4). Setting
>   `PVW_BUILDER=both` is the request for the optimized build, the same kind of consent as the name of
>   `HP_PVW_KNOWN_IDEMPOTENT` (REQ-005.13), so the optimized-build question of REQ-018.2 is not asked and the offer of
>   REQ-018.9 is not declined. The build still starts the program once more for up to 30 seconds to check the new
>   EXE, and only a verified EXE replaces the old one (REQ-009.20). `PVW_BUILDER=both` is the only such setting
>   today. Verified by `self.builder.override`, scenario `both_forcefail` (no question, the log line of
>   REQ-018.36), which runs with the CI lane marker set, one of the three signals of a non-interactive run.

---

## [REQ-021] Static pre-flight validation

**Goal.** The bootstrapper should report a syntax error in the user's own program early and in plain
language, so that a typo does not surface as a confusing downstream error, and should never stop a
program that is valid.

- **REQ-021.1** [major] Before it builds or runs the entry file, the bootstrapper **shall** determine
  whether the entry file's syntax is valid.
- **REQ-021.2** [major] When the entry file contains a syntax error, the bootstrapper **shall** report the
  error, in plain language, before it builds or runs anything.
- **REQ-021.3** [major] The report under REQ-021.2 **shall** state that the error is in the user's program
  and not in dependency installation or in the EXE build.
- **REQ-021.4** [critical] When the entry file's syntax is valid, the bootstrapper **shall** continue the
  run, whatever the state of the folder, except for an entry file of REQ-021.8.
- **REQ-021.5** [minor] When the entry file's syntax is valid, the bootstrapper **shall** leave the folder
  unchanged, except for working files.
- **REQ-021.6** [major] The bootstrapper **shall** treat as a syntax error every error that the Python
  compiler of the selected interpreter reports when it compiles the entry file.
- **REQ-021.7** [major] The report under REQ-021.2 **shall**, when the entry file holds bytes that are not UTF-8
  and declares no source encoding, state that the file is not saved as UTF-8.
- **REQ-021.8** [major] The bootstrapper **shall**, when the entry file has a relative import among its top-level
  statements and does not set `__package__`, show why Python cannot start the file from its own folder and the steps
  that start it from the folder above its package, before it installs any of the program's packages.
- **REQ-021.9** [major] The bootstrapper **shall**, after the steps of REQ-021.8, when it can do them, ask whether to do
  all of them, to write the starter file only, or to do nothing.
- **REQ-021.10** [major] When the user chooses all steps of REQ-021.9, the bootstrapper **shall** write a starter file
  and a copy of itself in the folder above the package, and start that copy with the starter file as the entry file and
  the same program arguments.
- **REQ-021.11** [major] When the user chooses the starter file only at REQ-021.9, the bootstrapper **shall** write the
  starter file, with the lines it has shown, in the folder above the package.
- **REQ-021.12** [critical] The bootstrapper **shall not**, for REQ-021.10 and REQ-021.11, replace a file that is
  already in the folder above the package.
- **REQ-021.13** [major] The bootstrapper **shall** treat the question of REQ-021.9 as answered with nothing when the
  answer is empty or not one of the choices and, without waiting, in a non-interactive run.
- **REQ-021.14** [major] The bootstrapper **shall**, after REQ-021.8, end the run in the entry file's folder without
  installing the program's packages, building an EXE or starting the entry file there.
- **REQ-021.15** [major] The bootstrapper **shall**, when Python stops at syntax that came with a later Python version than
  the selected interpreter, report the version the program needs, and what to put in `runtime.txt`, in place of the
  report under REQ-021.2.
- **REQ-021.16** [minor] The report under REQ-021.2 **shall**, when Python stops at a `print`, `except`, `raise` or `exec`
  statement in the form of Python 2, state that the program looks like Python 2 code.
- **REQ-021.17** [major] The bootstrapper **shall** give the report under REQ-021.15 before it installs a package that the
  program uses.
- **REQ-021.18** [minor] The report under REQ-021.2 **shall**, when Python stops at a `pip install` command
  in the entry file, name the line, the reason and the changed line.
- **REQ-021.19** [minor] The report under REQ-021.2 **shall**, when Python stops at a `\` in quotes that it cannot
  read as a special character, name the line, the reason and the letter `r` that goes in front of the opening quote.

> **Notes (non-normative).**
> - Rationale: a syntax error makes the program unrunnable under the interpreter and under PyInstaller, so
>   reporting it first, in plain words, keeps a typo from surfacing as a confusing downstream error.
> - Mechanism: `:preflight_compile` runs the emitted `~preflight_check.py` on the entry file with the
>   selected interpreter. The helper compiles the source in memory, so it executes none of the user's code
>   and writes nothing. A helper that cannot decide (it could not be written, or it exited with any code but
>   0, 1 or 4) logs a `[WARN]` and the run continues, so a broken check never stops a valid program. Exit 4 is
>   the report of REQ-021.7.
> - REQ-021.4 covers a read-only `__pycache__` and a plain file named `__pycache__`. The check used to run
>   `py_compile`, which writes a `.pyc` into `__pycache__`, failed a valid program when it could not, and
>   left the `.pyc` behind when it could (CLAUDE.md Item 83); that is why REQ-021.4 and REQ-021.5 exist.
>   The same `py_compile` call also verified the bootstrapper's own `~find_entry.py` helper, so an
>   unwritable `__pycache__` stopped the run with "Could not determine entry point" before the entry
>   check was reached; that verification now uses the same in-memory helper and follows the same rule: only
>   exit 1 is a syntax error, and a check that could not run is logged and skipped.
> - REQ-021.6: the parser alone accepts some programs the compiler rejects, for example a `return`
>   statement outside a function, so a check that only parsed would let a real syntax error through to the
>   build.
> - REQ-021.15 and REQ-021.16 (`tools/syntax_age.py`, run only after exit 1): the line Python stopped at is compared with a
>   short table (match 3.10, `except*` 3.11, the type statement, type parameters and the same quotes inside an f-string
>   3.12, t-strings 3.14; before 3.8 also `:=` and positional-only parameters). A comment or the text
>   in quotes does not count. An interpreter is too old when `runtime.txt` holds an old pin or when the system Python is used.
>   REQ-021.17: the check already runs right after the entry file is chosen, and the run ends there with state `error` and exit
>   code 1, because packages set up for this Python would be set up again for the next one (row `self.oldpy.switch.file`).
>   Only the first such line counts, so a program that uses more than one can need a second round. Rows `self.oldpy.too_old`
>   and `self.oldpy.python2`.
> - REQ-021.7: Python reads a `.py` file as UTF-8 unless its first line, or its second after a blank or comment
>   first line, declares another encoding (PEP 263). Notepad's "ANSI" (cp1252 on a Western European machine) and "Unicode" (UTF-16) are neither, so
>   such a file never runs, and Python names a byte (`'utf-8' codec can't decode byte 0xe9`), not the cause. The
>   report names the line, says to resave the file as UTF-8 (in Notepad, Save As with Encoding UTF-8) and does not
>   call it a syntax error; the run still stops, as REQ-021.6 asks. It also covers a file whose only non-UTF-8
>   bytes sit in a comment, which `compile()` accepts but `python file.py` rejects. A file that declares an
>   encoding is left to the compiler. Found by the real-world program `notepad_ansi` (PR #566).
> - REQ-021.8 to REQ-021.14: a file with `from .x import y` at its top level belongs to a package, and Python always
>   stops it with `attempted relative import with no known parent package` when it is started as a script, as the
>   bootstrapper starts it. markitdown's `__main__.py` is one. The syntax is valid, so REQ-021.4 used to let the run
>   install every package first and then fail. A dot import inside `try:`, an `if` block or a function does not count,
>   and neither does a file that sets its own `__package__` (PEP 366), because such a file may start. A name of that kind
>   inside a class or a function is not the file's own, and neither is a parameter or an attribute of another
>   object. Reading the name, as `globals().get("__package__")` does, sets nothing, so such a file is still reported.
> - REQ-016.20: a file such as `run_report.py` can stand next to a folder `report` that only holds data, which is why
>   the note also asks for the import. The interpreter reads the imports of the entry file and runs none of it.
> - REQ-021.12: the files above are compared again after the answer, because the question can stay open for a long time,
>   and they are only ever created, never opened for writing when they exist.
> - Mechanism: `:package_gate` runs right after the entry file is chosen, when the interpreter exists and no package is
>   installed yet. `~preflight_check.py --package` decides and writes the facts, `~package_gate.py`
>   (`tools/package_gate.py`) prints the screen and does the writing. A check that cannot decide logs a `[WARN]` or
>   says nothing, and the run continues. Once it has said that the file belongs to a package the run always stops, also
>   when the screen cannot be printed: two lines then say to start the program from the folder above.
> - The starter file is `run_<package>.py`. It holds `from <package>.<module> import main` and `main()` when that does
>   the same as starting the file, and otherwise starts the file with `runpy`, with a never-called import that lets
>   PyInstaller find the package, and a comment on that line says so. It works from the folder ABOVE the package, so it
>   goes there, and so does the copy. A file already there that differs from the shown lines only in comments, line ends
>   or blank lines counts as the same file.
> - A folder or file name that holds a character other than an English letter, a digit or `_` has to change first. A name
>   with accented letters is one Python could import, so the screen gives its own reason: accented letters can break
>   later steps like the EXE build. The same sentence is shown for other letters that are not English.
> - All steps are not offered when a different `run_setup.bat` is above. No choice is offered, only the steps, when a
>   different `run_<package>.py` is above, a folder or file name has to change first, or the folder above is the top
>   folder of a drive.
> - The run that ends by REQ-021.14 writes `state` `error` and `exitCode` 1 in the entry file's folder, because nothing
>   was set up there. After the choice of all steps the exit code is the one of the new run, whose log and status file are
>   in the folder above.
> - `HP_TEST_PACKAGE_ANSWER` (A, S or N) answers the question in a test run.
> - REQ-021.18 and REQ-021.19 (`tools/syntax_hint.py`, run only after exit 1): two lines that beginners paste. A
>   `!pip install` line comes from a notebook or a chatbot answer; `"C:\Users\..."` holds `\U`, which opens a character
>   code. Python's own words stay on top, the hint follows them, and the program is never edited. The changed path
>   line is shown only when it is plain ASCII and a compile in memory shows that it removes the error; a text over
>   several lines gets the advice alone. A path that ends in `\` before the closing quote is another error
>   (`unterminated string literal`) that an `r` does not solve, so it gets no hint. A command that a `\` carries over
>   several lines is shown as one line, a block that the paste left empty gets `pass`, and another drive path on the
>   same line gets the `r` too, because Python reads `C:\temp\new` with a tab and a new line in it and says nothing.
>   Found by the real-world programs `colab_pip_line` and `windows_path_escape` (PR #612).

---

## [REQ-013] Network Resilience

**Goal.** The bootstrapper should detect connectivity problems and survive transient network failures while it acquires the environment and the dependencies, retrying a failed step before it gives up and moving on to the next provider of REQ-009 instead of failing on a single blip or a short outage.

- **REQ-013.1** [major] The bootstrapper **shall**, when the download of Miniconda or uv from its primary URL fails, check whether the internet is reachable before it tries the secondary URL.
- **REQ-013.2** [major] The bootstrapper **shall** treat the internet as reachable when an ICMP echo request, or, if that gets no answer, an HTTPS request to the conda host, gets an answer.
- **REQ-013.3** [major] The bootstrapper **shall** repeat each probe of REQ-013.2 that gets no answer once before it concludes that there is no internet.
- **REQ-013.4** [major] The bootstrapper **shall**, when it concludes that there is no internet, warn the user and ask whether to retry after fixing the connection or to proceed offline.
- **REQ-013.5** [major] The bootstrapper **shall**, when the user answers that it should retry, repeat the check of REQ-013.2, and **shall** ask the question of REQ-013.4 again while the internet is still unreachable.
- **REQ-013.6** [major] The bootstrapper **shall** proceed in offline mode when the user answers that it should proceed offline.
- **REQ-013.7** [major] The bootstrapper **shall** proceed in offline mode when the user gives an empty answer.
- **REQ-013.8** [major] The bootstrapper **shall**, in a run with `HP_NONINTERACTIVE` set, proceed in offline mode without waiting for an answer.
- **REQ-013.9** [major] The bootstrapper **shall**, in offline mode, not download uv, and **shall** write a line to the setup log that says so.
- **REQ-013.10** [major] The bootstrapper **shall**, in offline mode, not download Miniconda, and **shall** write a line to the setup log that says so.
- **REQ-013.11** [major] The bootstrapper **shall**, in offline mode, not download `get-pip.py`, and **shall** write a line to the setup log that says so.
- **REQ-013.12** [major] The bootstrapper **shall**, in offline mode, use a Miniconda or uv that is already installed as it is.
- **REQ-013.13** [major] The bootstrapper **shall**, when the primary URL of a download of Miniconda, uv or `get-pip.py` fails and offline mode was not chosen, try the secondary URL of that download before it gives up on the download.
- **REQ-013.14** [minor] The bootstrapper **shall** retry a download that fails with a transient error, up to three more times with a pause between the tries, before it treats the URL as failed.
- **REQ-013.15** [minor] The bootstrapper **shall**, when `curl` fails to download Miniconda, `get-pip.py` or the embedded Python from a URL, try the same URL with Windows PowerShell before it treats the URL as failed.
- **REQ-013.16** [major] The bootstrapper **shall**, when the download of the embedded Python (REQ-009) fails, download it again once before the embedded tier fails.
- **REQ-013.17** [major] The bootstrapper **shall**, when the checksum check or the extraction of the embedded Python fails, download it again once before the embedded tier fails.
- **REQ-013.18** [minor] The bootstrapper **shall**, when replacing the embedded Python folder with the requested version fails, try the replacement again, up to three attempts in all, with a short pause between them.
- **REQ-013.19** [major] The bootstrapper **shall**, when creating a plain venv in the venv fallback (REQ-009) fails outright, create it once more without pip and install pip into it from a downloaded `get-pip.py`.

> **Notes (non-normative).**
> - Rationale: a dropped packet or a slow answer on a shared network is enough to fail one request, and a beginner should not have to know that running the file again would have worked. The bootstrapper retries where a retry is cheap and says so when the network itself is the problem. The retry of a failed conda environment creation is REQ-022.1 and the retry of conda's bulk dependency install is REQ-005.2; they are not repeated here.
> - Mechanism of the check (`:check_net_after_dl_fail`, called after a failed primary download of uv or Miniconda): `ping -n 1 8.8.8.8`, then `curl` to `https://conda.anaconda.org` with a 5 second connect limit and an 8 second total limit; each probe is tried twice. The ping and the HTTPS request are separate because a corporate network often blocks ICMP. `get-pip.py` has no check of its own: it is downloaded deep inside a fallback tier, where the only question that should stop a user is the system Python consent of REQ-014, so a failed `get-pip.py` download declines the tier quietly.
> - The question is printed unconditionally, so it is on the screen and in the console log even when the answer is not read from the keyboard. A `y` answer repeats the check. `HP_CI_LANE` alone does not skip the read of the answer (open question 2): the rows that pipe answers to this question run with it set. A closed standard input gives an empty answer, which is a decline.
> - Download methods: `curl` is called with `--retry 3 --retry-delay 5 --max-time 120` (curl itself decides which errors are transient: a timeout, a refused or dropped connection, a 5xx answer). Windows PowerShell (`Invoke-WebRequest`) is the second method for Miniconda, `get-pip.py` and the embedded Python; the uv download uses `curl` only. The embedded Python has no secondary URL (REQ-009). The directory swap of REQ-013.18 retries because another program (an antivirus scan) can hold a file in the old folder for a moment, not because of the network.
> - Log contract: `[INFO] REQ-013: Connectivity check: internet reachable. Cascading to fallback.` (also `... reachable via HTTPS (ICMP blocked). ...`), `[WARN] REQ-013: Connectivity check: no internet detected (ICMP and HTTPS check failed).`, `[INFO] REQ-013: Connectivity prompt: user chose offline (N).`, `[INFO] REQ-013: Connectivity prompt: empty input; defaulting offline.`, `[INFO] REQ-013: Connectivity restored after retry.`, `[INFO] REQ-013: Still offline after Y; re-prompting.`, `[INFO] REQ-013: Offline mode: skipping uv download.` (and `... Miniconda download.`, `... get-pip.py download.`), `[WARN] embed fallback: download failed; retrying once.`, `[WARN] venv fallback: python -m venv failed; retrying once with --without-pip.`
> - Tests (`tests/selfapps_ux_hardening.ps1` unless stated; each runs a bootstrap in a scratch folder with the check forced and no program, so it ends at once): `self.ux.connectivity.online` (REQ-013.2) uses the runner's own network and is repeated up to three times, only while the product itself reports no internet; `.prompt.shown` (REQ-013.4) requires the exact warning and question; `.offline.n` (REQ-013.4, REQ-013.6) and `.override` (REQ-013.6) answer no, the second through the explicit answer and requiring that the empty-answer line is absent; `.empty` (REQ-013.7) closes standard input and requires the empty-answer line; `.nonint` (REQ-013.8) sets `HP_NONINTERACTIVE` and requires the decline without the empty-answer line; `.retry` (REQ-013.5) answers yes and then no; `.offline.uv.skip` (REQ-013.9) requires the skip line, or the line of the lane that bypasses uv by design; `self.dl.conda.fallback` and `self.dl.uv.fallback` (`tests/selfapps_dl_fallback.ps1`, REQ-013.13) make the primary URL fail and require the secondary URL to be tried and to deliver; `self.embed.dl.retry` (REQ-013.16) fails the first download and requires the second to finish the tier; `self.venv.nopip_retry` (REQ-013.19) fails the plain venv creation and requires the retry, the pip bootstrap, the venv as provider and the program running. `.offline.conda.skip` keeps the requirement number: it also passes when no Miniconda download was attempted, which is every lane that has Miniconda installed.
> - Tests of the real download behavior (`tests/selfapps_net_resilience.ps1`, real lane): the download, check and folder-swap code is cut out of `run_setup.bat` and run against a local HTTP server and a stub `ping` and `curl`, so each row reads real requests in order. `self.netres.getpip.retry`, `self.netres.miniconda.retry` and `self.netres.embed.retry` (REQ-013.14) answer 503 three times and require curl's fourth request to deliver, with no other method tried; `self.netres.getpip.powershell`, `self.netres.miniconda.powershell` and `self.netres.embed.powershell` (REQ-013.15) answer curl with 404 (not retried) and require Windows PowerShell to fetch the same URL and deliver; `self.netres.getpip.fallback` (REQ-013.13, REQ-013.14) requires four curl requests and one PowerShell request on the primary URL and then the secondary URL; `self.netres.miniconda.checkorder` (REQ-013.1, REQ-013.13) requires the request order primary by curl, primary by PowerShell, the connectivity check, secondary URL (the uv half of REQ-013.1 is pinned as text in `tests/test_net_resilience.py`, because uv's URL cannot be redirected); `self.netres.getpip.offline` (REQ-013.11) and `self.netres.miniconda.offline` (REQ-013.10) require no request and the skip line; `self.netres.embed.checksum` and `self.netres.embed.extractfail` (REQ-013.17) require the second download after a wrong checksum and after a body that is no zip, and no third; `self.netres.check.repeat` (REQ-013.3) requires one repeat of an unanswered ICMP echo request and of an unanswered HTTPS request, and no more; `self.netres.swap.retry` (REQ-013.18) holds a file of the old folder open and requires success on the second attempt once it is released, and three attempts with two pauses when it never is; `self.netres.offline.uv` and `self.netres.offline.conda` (REQ-013.12) cut the uv acquisition and the Miniconda folder decision out of the batch file, run them under offline mode with a stub `uv.exe` or a stub `conda.bat` installed, and require that the installed one is the one used, that no request reaches the server and that the stub is untouched, with a control run (nothing installed) that must show the offline skip line, so that "no request" cannot pass for a gate that is missing; `self.netres.shipped.tools` (REQ-003.1) runs the get-pip.py download with PATH cut to the System32 folders, curl failing once and Windows PowerShell delivering, and requires that the requests came from the System32 `curl.exe` (its version is the one in the User-Agent) and from Windows PowerShell 5.1 on a build at or above 17763 (1809).
> - Tests of the uv unpack (Item 127, `tests/selfapps_net_resilience.ps1`, real lane): the uv acquisition block is cut out of the batch file and run against the local server, which serves a zip the script builds. `self.netres.uv.acquire` (REQ-009.22) requires one curl request, `~uv_bin\uv.exe` and its two companions afterwards and the run's uv path set to it; `self.netres.uv.unpackfail` (REQ-009.23) serves a file of the right size that is no archive and requires the reason line `uv: unpack failed:` in the setup log, the listing of `~uv_bin`, the reason `acquire_failed` and no `uv.exe`. `self.netres.uv.partial` (REQ-009.24, Item 128) locks `~uv_bin\uvx.exe` before the real block runs on the good archive, so the unpack writes `uv.exe` and then fails: it requires the reason line, `uv.exe` gone afterwards, no `acquired` line, the run's uv path empty and the reason `acquire_failed`, and then the same folder with the lock released and the same archive must unpack in full, which shows the first failure came from the lock. `self.netres.uv.survivor` (REQ-009.25, Item 128) fails an unpack the same way, then puts a `uv.exe` (a copy of the stub) into `~uv_bin` to stand for the one a failed deletion leaves: the next run must show the warning that an earlier unpack did not finish, make no health check call of that file (the stub records every call in `uv.calls`), download once and unpack all three files in full; a run after that must take the cached `uv.exe` again with no request and no warning, which shows the veto does not stay for good.

---

## [REQ-014] System Python Consent Gate

**Goal.** The bootstrapper should not run the user's program under the system Python, which the user's other programs share, unless the user has agreed to it.

- **REQ-014.1** [critical] The bootstrapper **shall**, before it selects the system Python as the Python provider (REQ-009), warn the user that the system Python is shared and ask whether to proceed.
- **REQ-014.2** [critical] The bootstrapper **shall** select the system Python as the Python provider only when the user answers the question of REQ-014.1 with yes.
- **REQ-014.3** [critical] The bootstrapper **shall**, when the user answers the question of REQ-014.1 with anything other than yes, or gives no answer, not use the system Python for the run.
- **REQ-014.4** [major] The bootstrapper **shall**, in a non-interactive run (Terms: `HP_NONINTERACTIVE` or the CI marker `HP_CI_LANE`), decline the system Python without waiting for an answer.
- **REQ-014.5** [major] The bootstrapper **shall**, in a run with no environment variable set, ask the question of REQ-014.1 whenever every other provider of the REQ-009 chain has failed.

> **Notes (non-normative).**
> - Rationale: the system Python belongs to the machine, not to the program. Installing into it or building with it can break other programs, so it is the last provider and it needs the user's word. It is not behind an opt-in environment variable (REQ-019): a double-click user would never set one, and the last-resort tier would then be unreachable. The legacy `HP_ALLOW_SYSTEM_FALLBACK` is accepted and ignored.
> - Mechanism (`:system_python_consent_gate`, called from `:try_system_fallback`): the warning and the question are printed first and unconditionally, so they are on the screen and in the console log even when the answer is not read from the keyboard. An answer whose first letter is `y` or `Y` is yes; any other answer and an empty one (a closed standard input gives an empty one) is a decline. The CI marker and `HP_NONINTERACTIVE` each skip the read and decline (CLAUDE.md Item 135; before it the user control still reached the read, which found an empty answer and declined). A decline clears the interpreter path that was prepared for an accept, so a later step cannot take the declined tier for a selected provider.
> - Log contract: `[INFO] REQ-014: System Python consent: user accepted.`, `[INFO] REQ-014: System Python consent: user declined.`, `[INFO] REQ-014: System Python consent: empty input; declining.` and `[INFO] REQ-014: System Python fallback aborted: consent not granted.`; an accept ends in `[BOOT] REQ-009: Selected Python provider: System Python (degraded).`
> - Tests (`tests/selfapps_ux_hardening.ps1`, skipped in the conda-only lane, where the other providers are switched off by design): `self.ux.system.gate.accept` (REQ-014.1, REQ-014.2, REQ-014.5) fails every earlier provider, answers yes and requires that the question is printed before the system Python is selected; `self.ux.system.gate.real` (REQ-014.3, REQ-014.5) answers no and requires that no system provider line is logged and the final state is not `degraded_env`; `self.ux.system.gate.empty` (REQ-014.3) gives no answer at all (standard input closed, no CI marker) and requires the empty-input decline; `self.ux.system.gate.ci` (REQ-014.4) sets only the CI marker and requires the decline line of the automatic branch, which the keyboard branch never logs; `self.ux.system.gate.nonint` (REQ-014.4) sets only `HP_NONINTERACTIVE` and requires the same line and no read prompt. `self.ux.system.gate.prompt` and `.n` call the gate directly and stay at the requirement number.

---

## [REQ-015] Idempotent Git Config Merge

**Goal.** The bootstrapper should keep the files it creates out of the user's git history and keep git from changing the line endings of the user's batch files, without changing what the user already wrote in `.gitignore` and `.gitattributes`.

- **REQ-015.1** [minor] The bootstrapper **shall** ensure that the `.gitignore` in the program folder lists the standard ignore entries: `.*_env/`, `.venv/`, `.uv/`, `.cache/`, `.conda/`, `dist/`, `build/`, `*~` and `~*`.
- **REQ-015.2** [minor] The bootstrapper **shall** ensure that the `.gitattributes` in the program folder lists the standard attribute entries: `*.bat -text`, `*.cmd -text` and `*.exe binary`.
- **REQ-015.3** [minor] The bootstrapper **shall** leave the lines that were already in `.gitignore` and `.gitattributes` unchanged when it adds its entries.
- **REQ-015.4** [minor] The bootstrapper **shall** add its entries to a file only once, however many times it runs in the program folder.
- **REQ-015.5** [minor] The bootstrapper **shall** replace the lines `*.bat eol=crlf` and `*.cmd eol=crlf` in an existing `.gitattributes` with `*.bat -text` and `*.cmd -text`, and change no other line.
- **REQ-015.6** [minor] The bootstrapper **shall** give every file it writes for its own bookkeeping a name that starts with `~`.
- **REQ-015.7** [minor] The bootstrapper **shall not** give a name that starts with `~` to a file the user is meant to keep or share.
- **REQ-015.8** [minor] The bootstrapper **shall** work in a way that deleting a file whose name starts with `~` does not lose the user's work.
- **REQ-015.9** [minor] The bootstrapper **shall** write one line to the setup log for each of the two files it adds entries to, and no such line when it adds nothing.

> **Notes (non-normative).**
> - Rationale: the files the bootstrapper makes (`~*` bookkeeping files, environment folders, `dist/`, `build/`) are noise in a user's repository. `*.bat -text`, not `eol=crlf`, because `eol=crlf` changes only what `git checkout` writes and never what a raw download of the file returns, so the batch files of the user's own project would still arrive with the wrong line endings (the same defect this repository's `run_setup.bat` had; `docs/agent-lessons-learned.md`).
> - Mechanism (`:merge_git_config`): a signature comment line (`# Automated Python Bootstrapper Standard Ignores`, `# Automated Python Bootstrapper Attributes`) marks a block already added; the block is appended only when the signature is missing, and a missing file is created by the append. The replacement of REQ-015.5 runs on every run, whether or not the block was just added, and matches only the two exact stale lines (`~migrate_gitattributes.ps1`), because an older copy of the bootstrapper wrote the signature together with the stale lines and the signature check alone would never fix them.
> - Log contract: `[INFO] REQ-015: Appending standard ignores to .gitignore.` and `[INFO] REQ-015: Appending standard attributes to .gitattributes.`
> - Tests (`tests/selfapps_ux_hardening.ps1`, `tests/selftest.ps1`): `self.ux.gitignore.merge` and `.create` (REQ-015.1) add the entries to an existing file and make a missing one; `self.ux.gitattributes.merge` and `.append` (REQ-015.2) do the same for `.gitattributes`; `self.ux.gitignore.preserve` and `self.ux.gitattributes.append` (REQ-015.3) each require the user's lines in one of the two files; `self.ux.gitignore.idem` and `self.ux.gitattributes.idem` (REQ-015.4) run twice; `self.ux.gitattributes.migrate` (REQ-015.5) seeds an older copy's content; `self.litter.appfolder` (REQ-015.6) lists the program folder after a default run and fails on any file whose name does not start with `~` and is not on the list of files the user keeps. The merge and idempotency rows also carry REQ-015.9 for the log lines. No row names REQ-015.7 or REQ-015.8: the list of files the user keeps is written by hand in the row, and no row deletes the `~` files and runs again.

---

## [REQ-016] Post-flight Briefing

**Goal.** The bootstrapper should leave the user, at the end of a run, knowing which program to run, which files to keep, which files are safe to delete and what to do when the program seems not to run.

- **REQ-016.1** [minor] The bootstrapper **shall**, after a run that built the standalone EXE, print a briefing that names the EXE, the files to keep and the files that are safe to delete.
- **REQ-016.2** [minor] The bootstrapper **shall** tell the user in the briefing that a console window that closes at once is kept open by running the EXE from an already-open Command Prompt.
- **REQ-016.3** [minor] The bootstrapper **shall** tell the user in the briefing that progress output which updates in place can appear all at once in the EXE, because of a difference in output buffering.
- **REQ-016.4** [minor] The bootstrapper **shall** tell the user in the briefing that a one-file EXE unpacks itself at every start and can take noticeably longer to start than the script.
- **REQ-016.5** [major] The bootstrapper **shall** show in the briefing the exact command that runs the program with the prepared interpreter, next to the double-click instructions.
- **REQ-016.6** [major] The bootstrapper **shall** show the command of REQ-016.5 whether or not the EXE could be verified.
- **REQ-016.7** [major] The bootstrapper **shall**, when the EXE could not be verified, print the briefing with a caveat that says the environment was set up and packaging finished without a fatal error, and **shall not** claim that the installation of the dependencies was verified.
- **REQ-016.8** [minor] The bootstrapper **shall** keep its terminal window open at the end of a run, whether the run succeeded or failed, until the user presses a key, except in a non-interactive run (Terms: `HP_NONINTERACTIVE` or the CI marker `HP_CI_LANE`).
- **REQ-016.9** [major] The bootstrapper **shall not**, when a provider fails and the run continues with a further provider, wait for a key press before the end of the run; the wait of REQ-016.8 belongs to the end of the run.
- **REQ-016.10** [minor] The bootstrapper **shall**, in the caveat briefing of REQ-016.7, when a line of the program's saved error output starts with `usage:` (in any case) or with `EOFError`, show how to pass launch arguments through the bootstrapper before it quotes at most two of the program's own lines.
- **REQ-016.11** [minor] The bootstrapper **shall** show the hint of REQ-016.10 in the no-EXE briefing of a run whose program exited with an error (REQ-027).
- **REQ-016.12** [minor] The bootstrapper **shall not** start the program again or ask a question to show the hint of REQ-016.10.
- **REQ-016.13** [minor] The bootstrapper **shall not** print the hint of REQ-016.10 when the saved output matches none of the patterns of REQ-016.10, REQ-016.14, REQ-016.15 and REQ-016.21.
- **REQ-016.14** [minor] The bootstrapper **shall**, in the briefings of REQ-016.10 and REQ-016.11, when no pattern of REQ-016.10 matches, a line of the program's saved error output starts with `IndexError` and a line contains `sys.argv[`, show how to pass launch arguments through the bootstrapper before it quotes the first of each line.
- **REQ-016.15** [minor] The bootstrapper **shall**, in the briefings of REQ-016.10 and REQ-016.11, when no pattern of REQ-016.10 or REQ-016.14 matches and the program's saved error output holds `XLRDError: Excel xlsx file`, say that xlrd 2.0 and later read only `.xls` files.
- **REQ-016.16** [minor] The bootstrapper **shall**, with the note of REQ-016.15, name pinning xlrd to 1.2.0 among the program's requirements, openpyxl and pandas as ways to read an `.xlsx` file.
- **REQ-016.17** [minor] The bootstrapper **shall**, with the note of REQ-016.15, quote the program's `XLRDError` line.
- **REQ-016.18** [minor] The bootstrapper **shall not** show the reminder of how to pass launch arguments with the note of REQ-016.15.
- **REQ-016.19** [minor] The bootstrapper **shall**, with the note of REQ-016.15, say that `xlrd==1.2.0` fails on Python 3.9 and later when the defusedxml package is installed.
- **REQ-016.20** [minor] The bootstrapper **shall**, in the briefings of REQ-016.1, REQ-016.7 and REQ-027, when the entry file is named `run_<name>.py`, a folder `<name>` is next to it and the file imports `<name>` or a module of it, say that a package often needs options and show the command that lists them and the command that passes them.
- **REQ-016.21** [minor] The bootstrapper **shall**, in the briefings of REQ-016.10 and REQ-016.11, when no pattern of REQ-016.10, REQ-016.14 or REQ-016.15 matches, the program's saved error output holds no line that starts with `Traceback (most recent call last):` and a line of its saved standard output starts with `usage:` (in any case), show how to pass launch arguments through the bootstrapper before it quotes at most two of the program's own lines.
- **REQ-016.22** [minor] The bootstrapper **shall**, when the standalone EXE exists, with the note of a usage line (REQ-016.10, REQ-016.21) and the note of REQ-016.14, say that a program that needs only a file can be started by dropping the file onto the EXE.
- **REQ-016.25** [major] The bootstrapper **shall**, when a run built an EXE of a program whose code saves a file in a folder it takes from `__file__`, name in the briefing the line that saves the file and say that the EXE does not keep that file.
- **REQ-016.26** [major] The bootstrapper **shall**, with the note of REQ-016.25, show the command that runs the program with the prepared interpreter.
- **REQ-016.27** [major] The bootstrapper **shall**, with the note of REQ-016.25, name the change to the program that makes the EXE keep the file.
- **REQ-016.28** [major] The bootstrapper **shall not** print the note of REQ-016.25 for a program that only reads files from such a folder or that names `sys.frozen` or `sys._MEIPASS`.
- **REQ-016.29** [minor] The bootstrapper **shall** show the note of REQ-016.25 again before it starts a cached EXE of that program.
- **REQ-016.30** [major] The bootstrapper **shall**, when the program needs a module of Python that a file next to it hides, name that file in the briefing, say that the program stops when it is run with Python, and ask for the rename with an example.
- **REQ-016.31** [major] The bootstrapper **shall not** ask for a rename under REQ-016.30 when the program uses the file as its own.
- **REQ-016.32** [minor] The bootstrapper **shall**, in the no-EXE briefing (REQ-027), name a file with the name of a module of Python as a possible reason when the build could not leave that file out.

> **Notes (non-normative).**
> - Rationale: the audience is a beginner who was handed Python code. A frozen EXE brings two common confusions (a window that flashes shut, output that appears late) and a slow first appearance that looks like a hang. A partial or failed dependency install can still reach the briefing, so the caveat does not vouch for the installation.
> - Mechanism (`:print_postflight_briefing`, called when `dist\<env>.exe` exists and the cached EXE was not reused; the no-EXE briefing and the cached-EXE note are REQ-027). Section names the tests match: `Your standalone application is ready:`, `SETUP COMPLETE -- WITH A CAVEAT`, `RUNNING YOUR APP`, `STARTUP MAY BE SLOW`, `KEEP these files`, `SAFE TO DELETE`.
> - Log contract: `[INFO] REQ-016: Post-flight briefing printed.` and, with a caveat, `[WARN] REQ-016: Post-flight briefing printed; EXE unverified, advised direct run.`
> - Tests: `self.ux.postflight` (`tests/selfapps_ux_hardening.ps1`, reads the real-environment smoke run) checks the EXE, keep, delete, Command Prompt, buffering and slow-start text (REQ-016.1 to REQ-016.4); `self.postflight.runline.verbatim` (`tests/selfapps_postflight_runline.ps1`) runs the printed command as printed (REQ-016.5). The caveat rows (`tests/selfapps_gui_timeout_hint.ps1`, `tests/selfapps_hidden_import*.ps1`) keep the requirement number: none of them checks the REQ-016.7 sentences or the command of REQ-016.6. REQ-016.8 is `self.stoppause.*` (`tests/selfapps_stop_pause.ps1`, contract-uv lane): six ends of a run started without the CI marker and with standard input open must wait for a key, the same six with the marker or with only `HP_NONINTERACTIVE` (`.nonint`) must not. Every pause reads one flag, `HP_NOPAUSE`, set once near the top of `run_setup.bat` from the two signals (CLAUDE.md Item 135). REQ-016.9 is `self.conda.installfail.nopause` (`tests/selfapps_conda_install_fail.ps1`, real lane): a run whose Miniconda install is forced to fail, started without the CI marker and with standard input closed, must show no `Press any key` text between the failure message and the start of the next provider; a control run without the failure shows the same window is observable.
> - The argument hint (REQ-016.10 to REQ-016.13, `:pfb_args_hint`) reads the check run's saved `~run.err.txt` (the pattern of CLAUDE.md Item 97 follow-up (a)) and prints the line `Usage: run_setup.bat "<entry file>" [arguments for your program]` before the program's own `usage:` and `error:` lines, or its `EOFError` line. It repeats lines the console may already have shown, at the place where the run is summed up. Test: `self.postflight.argshint` (`tests/selfapps_args_hint.ps1`, contract-uv lane) bootstraps seven programs: argparse with a required argument, `input()` with closed standard input, a program with neither pattern, the argparse program with both builds forced to fail, which reaches the no-EXE briefing, a program that reads `sys.argv[1]` with nothing passed, a program that opens an `.xlsx` with xlrd and a program that prints its usage line to standard output; each program writes a line to a ledger first and every case needs exactly one start.
> - REQ-016.14 to REQ-016.19 (backlog Item 136, the `image_to_pdf_argv` and `excel_read_xlrd` real-world programs of PR #579): a converter that takes its file as `sys.argv[1]` crashes with `IndexError` when it is double-clicked, and a beginner script that opens an `.xlsx` with today's xlrd stops on `XLRDError: Excel xlsx file; not supported`. Both runs end with the caveat briefing and nothing in it said why. The patterns are tried in order, `usage:`, `EOFError`, the `sys.argv` pair, then the xlrd line, and the first that matches decides the note, so a run that prints a usage line and the `sys.argv` pair gets the usage note. The `sys.argv` hint quotes the program's own source line, which a traceback shows when the `.py` file sits next to the EXE (the check run starts in the program folder). xlrd 1.2.0, the last release that reads `.xlsx`, still reads the sample workbook on Python 3.13 and 3.15 (checked by hand, 2026-12-22), so the hint offers it first, as the line `xlrd==1.2.0` in `requirements.txt` (REQ-016.16). With the defusedxml package installed, which a program's other dependencies can pull in, xlrd 1.2.0 calls `getiterator()`, which Python 3.9 removed, and fails with `AttributeError` (checked by hand on Python 3.13, 2026-12-22), so REQ-016.19 says so and the openpyxl and pandas remedies stay on screen; installing it without asking was left out because it would change a dependency the user did not name.
> - REQ-016.21 and REQ-016.22 (the `json_to_csv_drop` real-world program of PR #604): a downloaded converter checks `sys.argv` itself, prints `Usage: convert <input_file.json>` with `print()`, so to standard output, and exits with 1. The check run then fails although the EXE is fine, and the caveat did not say why. `:pfb_args_hint` now looks for a usage line in `~run.out.txt` last, and only when the program did not crash: a program that greets with a usage line and then stops on a traceback has another problem. Dropping a file onto an EXE in Explorer starts it with the file's full path as its only argument, which is what such a program wants. The case `printed` of `self.postflight.argshint` starts the finished EXE that way and needs its output file.
> - REQ-016.25 to REQ-016.29 (from the expense tracker of the fourth batch of real-world programs, PR #604): a one-file EXE unpacks itself into a temporary folder, `__file__` points there, and the folder is deleted when the program ends. A program that saves its data next to its own `.py` that way passes every check and loses the data without an error. `tools/exe_saved_data.py` (`:pfb_saved_data`) reads the code of the entry file and of the modules it imports from the program's folder, and starts nothing. It follows a path from `__file__` through `pathlib`, `os.path`, `os.chdir`, names, attributes, default values and functions of the program to a call that writes (`open` with a write mode, `write_text`, `to_csv`, `save`, `sqlite3.connect` and the like). A path that leaves the temporary folder again (`parent.parent` of the entry file) does not count. A program that names `sys.frozen` or `sys._MEIPASS` was written with the EXE in mind and gets no note. Not found: a path that passes through a list, a dictionary or a library, and a write done by a library that is not on the short list. The change it names, `os.path.abspath(sys.argv[0])` in place of `__file__`, works with Python and in the EXE, whichever tool built it. The note is kept in `~exe_saved_data.txt` for REQ-016.29, because the cached EXE is started before an interpreter is chosen. Only a run that built an EXE clears it. A cached EXE that a `run_setup.bat` without this check built has no note until the next build. Tests: `self.saveddata.*` (`tests/selfapps_exe_saved_data.ps1`, contract-uv lane) and `tests/test_exe_saved_data.py`.
> - REQ-016.30 to REQ-016.32 (`:pfb_std_names`): the EXE that PyInstaller builds works in such a folder, but the interpreter command of the briefing does not (an EXE that Nuitka built can hold the file too, so there the note asks for a new run after the rename; about an EXE of an earlier run the note says nothing), and Python's own message (since 3.13) names the file only after the program has stopped. The no-EXE briefing also names a file the build could not leave out, because the program uses it as its own or because the system Python is older than 3.11. Tests: as for REQ-007.22.

---

## [REQ-012] Super-user Execution-skip Hooks

**Goal.** A developer or a CI job should be able to have the environment and the EXE built without the
program being run, and should be able to tell a verification skipped on request from one that failed.

- **REQ-012.1** [major] When `HP_SKIP_ENTRY_SMOKE` is set, the bootstrapper **shall** not verify a fresh build by
  running the program through the interpreter, and **shall** state in the setup log that this step was skipped
  by request.
- **REQ-012.2** [major] The bootstrapper **shall**, when `HP_SKIP_ENTRY_SMOKE` is set and
  `HP_SKIP_EXE_SMOKERUN` is not, still verify a fresh build by running the built EXE once.
- **REQ-012.3** [major] When `HP_SKIP_EXE_SMOKERUN` is set, the bootstrapper **shall** not run the built or
  cached EXE to verify it, and **shall** state in the setup log that the verification was skipped by request.
- **REQ-012.4** [major] The bootstrapper **shall**, when `HP_SKIP_EXE_SMOKERUN` is set and
  `HP_SKIP_ENTRY_SMOKE` is not, verify a fresh build by running the program once through the interpreter
  instead.
- **REQ-012.5** [major] When `HP_SKIP_EXE_SMOKERUN` is set, the post-flight panel **shall** show a neutral note
  that the EXE verification was skipped by request, and **shall** not show the unverified caveat.
- **REQ-012.6** [critical] The bootstrapper **shall**, when both `HP_SKIP_ENTRY_SMOKE` and
  `HP_SKIP_EXE_SMOKERUN` are set, create the environment, install the dependencies and build the EXE, and
  **shall** not run the program.

> **Notes (non-normative).**
> - Rationale: for advanced and CI use. "Skipped by request" is a different state from "failed
>   verification", which is why REQ-012.5 exists and why a skipped verification is never reported as a pass or
>   a fail. REQ-012.4 exists so that skipping the EXE run does not silently skip all verification.
> - Log lines: `[INFO] REQ-012: HP_SKIP_ENTRY_SMOKE set; skipping entry-script smoke test (no user code executed).`
>   and `[INFO] REQ-012: HP_SKIP_EXE_SMOKERUN set; skipping EXE verification (skipped by request).`
>   A current cached EXE found at the start of a run is reused without being run:
>   `[INFO] REQ-012: HP_SKIP_EXE_SMOKERUN set; reusing cached EXE without running it (skipped by request).`
> - `HP_SKIP_ENTRY_SMOKE` alone leaves the cached-EXE fast path of [REQ-018] untouched: it skips only the
>   interpreter check and the check for a reusable EXE made inside a build. A repeat run of an unchanged
>   program therefore still starts the cached EXE once, which is the user's run under REQ-018, unless
>   `HP_SKIP_EXE_SMOKERUN` is set too. An earlier version of this section said that the hook also skipped the
>   fast-path reuse; REQ-012.6 is the guarantee that holds, and the single-hook launch counts are checked by
>   rows `self.skiphooks.entry_only` and `self.skiphooks.exe_only`.
> - Tests: `self.skiphooks.combined` (`tests/selfapps_skiphooks.ps1`, REQ-012.6) and `self.skiphooks.entry_only`
>   and `self.skiphooks.exe_only` (`tests/selfapps_skiphooks_single.ps1`).

---

## [REQ-017] Bootstrapper Size Limit

**Goal.** The bootstrapper should be small enough to be sent by email as a single file.

- **REQ-017.1** [minor] The size of `run_setup.bat` **shall** be less than 20 MB (20 x 1024 x 1024 bytes).

> **Notes (non-normative).**
> - Rationale: `run_setup.bat` is fully self-contained (all helper payloads are base64-embedded), so the single file
>   is the entire deliverable. CI enforces the limit as a tripwire against unbounded future growth; the current size
>   is a tiny fraction of it.
> - Test: `self.size.tripwire` (`tests/selfapps_size.ps1`, every lane) reads the size of the checked-out file.

---

## [REQ-019] Environment-Variable Flags Are Scaffolding, Never a Gate

**Goal.** A user should be able to get every Prime Directive outcome by double-clicking or dragging a file onto
`run_setup.bat`, with no environment variable set. The `HP_*` and `PVW_*` variables should stay
test, CI and super-user scaffolding: a flag may add diagnostic or CI behavior, give a super-user an
override, or suppress an optional step (so that absence is full behavior), but it should never be the gate for
a behavior the Prime Directive needs.

- **REQ-019.1** [critical] The bootstrapper **shall**, when the user starts `run_setup.bat` with none of the
  `HP_*` and `PVW_*` environment variables set and nobody answers a prompt, finish the run by
  itself, with the bootstrap state `ok` for a program that runs.
- **REQ-019.2** [critical] The absence of an `HP_*` or `PVW_*` environment variable **shall not** prevent the
  bootstrapper from using a fallback provider that gets the program running.
- **REQ-019.3** [major] The bootstrapper **shall**, when none of the `HP_*` and `PVW_*`
  environment variables is set and the folder holds a current, verified EXE, start that EXE once, without
  rebuilding it.

> **Notes (non-normative).**
> - Intended run paths are double-click and drag-and-drop with no environment variables set, so requirements
>   and tests exercise the no-flag path. This is a standing design constraint: it was previously stated only
>   in this section's prose without a requirement number, although `docs/agent-lessons-learned.md` and other
>   internal docs already cited it as a load-bearing rule (the "Env-var flags are scaffolding" principle). It
>   is distinct from `[REQ-001]`, the Prime Directive itself, which this rule protects but does not replace.
> - REQ-019.1 and REQ-019.3 are exercised by starting the bootstrapper with every such variable removed from
>   its environment and standard input closed, so the prompts that wait for an answer reach end of input; the
>   launched shell's own list of such variables is what proves none was set. A repeat run takes the
>   interactive probe of the cached EXE ("Launching your program now via the cached standalone EXE") rather
>   than the plain fast path. Every other test scenario sets `HP_CI_LANE`, which resolves these prompts and
>   the end-of-run pause differently.
> - REQ-019.2 is checked by inspection: `tests/test_flag_inventory.py` lists every test hook the batch reads,
>   and the AGENTS.md and `docs/agent-lessons-learned.md` rule is to re-read any new flag for this property.
>   The one historical breach was system Python hidden behind `HP_ALLOW_SYSTEM_FALLBACK`; it is gated by the
>   consent prompt of REQ-014 alone now.

## Advanced Environment Variables (reference)

Operational knobs, not needed for normal double-click use:

| Variable | Effect | REQ |
|----------|--------|-----|
| `HP_PVW_KNOWN_IDEMPOTENT=1` | Opt-in: run the entry live via `uvx autopep723` for execute-mode dependency discovery (uv lane only) | REQ-005.13 |
| `HP_SKIP_AUTOPEP_DISCOVERY=1` | Skip the `autopep723 check` discovery-merge augmentation of pipreqs (uv lane only) | REQ-005.12 |
| `HP_SKIP_ENTRY_SMOKE=1` | Skip the entry-script interpreter smoke test; the EXE verification run still happens unless `HP_SKIP_EXE_SMOKERUN` is set too | REQ-012 |
| `HP_SKIP_EXE_SMOKERUN=1` | Skip running the built/cached EXE for verification (the interpreter verifies a fresh build instead unless `HP_SKIP_ENTRY_SMOKE` is set too) | REQ-012 |
| `HP_SKIP_NIVISA=1` | Skip NI-VISA install even when pyvisa/visa is detected | REQ-008 |
| `HP_SKIP_PEP723_WRITEBACK=1` | Skip the PEP 723 header write-back (`uv add --script`) after a fresh install or warnfix repair | REQ-005.11 |
| `HP_VERBOSE_CONSOLE=1` | Opt-in: also echo `[DEBUG]`/`[TRACE]`/`[INSTALL]`-tagged lines to the live console (suppressed by default; always written to `~setup.log` either way) | -- |
| `HP_NONINTERACTIVE=1` | Skip the interactive entry picker; take the alphabetical default when no other rule picks a file. Also skip the end-of-run pause and answer the consent questions with no without waiting (non-interactive run, see Terms) | REQ-002, REQ-016.8 |
| `PVW_PYTHON_EXE=<python.exe>` | Super-user: use this interpreter in place of the provider's | REQ-009.27 |
| `PVW_WORKSPACE=<folder>` | Super-user: create the uv environment in this folder instead of `.uv_env` (uv provider only) | REQ-009.29 |
| `PVW_PROVIDER=conda` | Super-user: use only the Miniconda provider for this run, no cascade after a failure, no read or write of `~provider.state.json`; any other value stops the run | REQ-009.15 |
| `PVW_BUILDER=auto\|pyinstaller\|nuitka\|both` | Super-user: choose the build tool for the EXE (default `auto`: PyInstaller first, Nuitka as fallback and as the elective upgrade); an unrecognized value is ignored with one warning | REQ-009.17 |

**This table is not exhaustive -- for awareness only.** More `HP_*` / `PVW_*` / `HP_TEST_*`
variables exist (CI-only test-injection flags such as `HP_TEST_*`, `HP_CI_*`, and
`HP_FORCE_CONDA_ONLY` are documented inline in their respective REQ sections). The authoritative
set lives in `run_setup.bat`.

---

## [REQ-020] Cache Corruption Hardening

**Goal.** The bootstrapper should not use a conda or uv program left by an earlier run that no longer works, and
should either repair it or tell the user plainly what to do.

- **REQ-020.1** [major] The bootstrapper **shall**, when a conda installation that it did not install in this run
  fails its health check, show a message that the conda installation is damaged and name its location.
- **REQ-020.2** [major] The bootstrapper **shall**, when it shows the message of REQ-020.1 in a run in which
  `HP_CI_LANE` is set, stop with exit code 2 without asking a question.
- **REQ-020.3** [major] The bootstrapper **shall**, when it shows the message of REQ-020.1 in a run in which
  neither `HP_CI_LANE` is set nor the user has named a conda in `PVW_CONDA_EXE`, ask the user whether to delete
  the damaged installation and install a fresh one; in such a run in which `HP_NONINTERACTIVE` is set,
  it shall take the answer no without asking.
- **REQ-020.4** [major] The bootstrapper **shall**, when the answer to the question of REQ-020.3 does not begin
  with Y, stop with exit code 2 and leave the damaged installation in place.
- **REQ-020.5** [major] The bootstrapper **shall**, when the answer to the question of REQ-020.3 begins with Y,
  delete the damaged installation, install a fresh Miniconda in its place and continue the run.
- **REQ-020.6** [major] The bootstrapper **shall**, when the deletion of REQ-020.5 leaves part of the
  installation folder in place, stop with exit code 3 and tell the user that files may be locked.
- **REQ-020.7** [major] The bootstrapper **shall**, when the damaged conda is the one the user named in
  `PVW_CONDA_EXE`, delete nothing, name that path, say that automatic repair is not available for it and stop
  with exit code 2.
- **REQ-020.8** [major] The bootstrapper **shall**, when the cached `uv.exe` in `~uv_bin` fails a version probe
  before it is used, write a warning to the setup log, remove the file and download a fresh copy in the same run.
- **REQ-020.9** [major] The bootstrapper **shall**, when no conda installation is found after the fresh install
  of REQ-020.5, stop with exit code 4 and report that the fresh install failed.

> **Notes (non-normative).**
> - Rationale: a Windows update or a migration can leave a Miniconda or uv from an earlier run unable to start (the
>   example the screen gives is DLL load error 0xc000007b). Using it would fail later with a message that does not
>   point at the cause. A conda that the user named in `PVW_CONDA_EXE` belongs to the user, so it is never deleted.
> - Mechanism: the health check is `conda.bat info` (`:conda_binary_corrupt` and its labels in `run_setup.bat`), run
>   only for an installation that existed before the run; a fresh install is warmed up instead. `HP_CI_LANE` stops
>   the run before the question (REQ-020.2); `HP_NONINTERACTIVE` alone takes the answer no without
>   asking (CLAUDE.md Item 135), so the run ends as REQ-020.4. The uv probe is `uv.exe --version`;
>   when the download that follows fails, the run goes on with the next provider of REQ-009.
> - Log contract: `[ERROR] Corrupt conda binary detected at: <path>`, `[ERROR] Corrupt conda binary in CI; cache must
>   be cleared.`, `[ERROR] Corrupt conda env; user declined rebuild.`, `[INFO] Self-healing: corrupt conda evicted
>   from <path>.`, `[ERROR] Could not delete corrupt conda dir; files may be locked.`, `[ERROR] Fresh Miniconda
>   install failed after self-healing eviction.`, `[ERROR] Corrupt user-managed conda (PVW_CONDA_EXE); fix manually.`
>   and `[WARN] Cached uv.exe failed health check; clearing and re-downloading.`
> - Tests (`tests/selftest.ps1`): the rows `self.corrupt.conda.real_detect`, `.real_ci`, `.real_ask`, `.real_decline`
>   and `.real_locked` start the bootstrapper with a private `PUBLIC` folder whose `conda.bat` exits 1, so the real
>   health check fails with no Miniconda and no network (REQ-020.1 to .4 and .6; `.real_ask` answers `n` on the
>   standard input of a run without `HP_CI_LANE`, `.real_locked` holds a file of the installation open; `.real_nonint`
>   pipes the same `n` with only `HP_NONINTERACTIVE` set and requires no question). Their
>   siblings `self.corrupt.conda.detect`, `.heal.decline`, `.heal.accept` and `.override_exit` reach the same
>   branches through test hooks that skip the health check and run only where Miniconda is on disk; `.heal.accept`
>   skips the deletion and the download, so the fresh install of REQ-020.5 and the exit code of REQ-020.9 are shown
>   by inspection of `run_setup.bat`. `self.corrupt.uv.real_probe` puts a file that cannot start in place of
>   `uv.exe` and requires the warning, the removal and the step that follows (REQ-020.8); `self.corrupt.uv.detect`
>   is its hook-based sibling and downloads for real.

---

## [REQ-022] Conda Environment Creation Retry

**Goal.** The bootstrapper should create the conda environment even when a brief network or repository problem
makes the first attempt fail, and should not repeat a failure that waiting will not fix.

- **REQ-022.1** [major] The bootstrapper **shall**, when `conda create` for the program's environment fails and
  its output contains `CondaHTTPError`, `Failed to fetch`, `timed out`, `ConnectionError` or `Server Error`, wait
  15 seconds and run the same `conda create` command a second time.
- **REQ-022.2** [major] The bootstrapper **shall**, when the second `conda create` of REQ-022.1 fails, treat the
  environment creation as failed.
- **REQ-022.3** [major] The bootstrapper **shall**, when the first `conda create` fails and its output contains
  none of the five phrases of REQ-022.1, treat the environment creation as failed without a second attempt.

> **Notes (non-normative).**
> - Rationale: a request to conda-forge is dropped now and then, and one wait followed by one retry turns most of
>   those drops into a success, so the run reaches a worse provider only when the problem lasts. A failure with
>   another cause, for example a package conda-forge does not have, would give the same result after the wait, so
>   it is not retried.
> - Mechanism: `:try_conda_create` writes the output of `conda create` to `~conda_create.tmp`, copies it into
>   `~setup.log` and searches it with `findstr /i`, so the phrases match in any letter case. The second attempt is
>   not searched for the phrases: any failure of it is REQ-022.2. The pattern (detect, wait 15 seconds, retry
>   once) is the one the conda bulk install uses in REQ-005.2.
> - `Server Error` is the wording `requests` prints for a 5xx answer, for example `502 Server Error: Bad Gateway`,
>   which conda's sharded repodata path can print without any of the other four phrases. A 4xx answer says
>   `Client Error` instead, so a missing package or channel is not retried.
> - "Treat the environment creation as failed" means the path every other conda-create error takes
>   (`:conda_create_failed`): the run continues with the next provider after Miniconda, as REQ-009 orders them, or
>   on a provider cascade keeps the build it already has.
> - Log contract: `[INFO] conda create: transient failure detected; retrying after 15s.`, and when the second
>   attempt fails `[WARN] conda create: retry after transient failure also failed.`
> - Tests (`tests/selftest.ps1`, each fails the env-create step through a test hook): `self.stub.conda_create_retry`
>   (REQ-022.1) simulates the transient first failure and requires the retry line and a completed run;
>   `self.stub.conda_create_exhausted` (REQ-022.2) fails the retry as well and requires exactly one retry, the
>   "also failed" line, the failure report and state `error`; `self.stub.conda_create_nonretry` (REQ-022.3) fails
>   the first attempt with a message that holds none of the five phrases and requires that no retry line, "also
>   failed" line or retry message appears. `self.cascade.conda_create_fail` (REQ-009,
>   `tests/selfapps_cascade_conda_create_fail.ps1`) exercises the exhausted path inside a provider cascade.

---

## [REQ-023] Venv Fallback Canary Probe

**Goal.** The bootstrapper should not select a virtual environment that cannot run Python code.

- **REQ-023.1** [major] The bootstrapper **shall**, after the venv fallback (REQ-009) has created the `.venv`
  folder and the interpreter file in it exists, run that interpreter once with a command that imports the module
  `sys`, before the venv is selected as the Python provider.
- **REQ-023.2** [major] The bootstrapper **shall** select the venv as the Python provider only when the command of
  REQ-023.1 exits with code 0.
- **REQ-023.3** [major] The bootstrapper **shall**, when the command of REQ-023.1 does not exit with code 0, write a
  warning to the setup log that the interpreter was created but failed the probe.
- **REQ-023.4** [major] The bootstrapper **shall**, when the command of REQ-023.1 does not exit with code 0,
  continue with the next provider of the REQ-009 chain, as it does when the venv cannot be created.

> **Notes (non-normative).**
> - Rationale: a venv can be created (the folder and `python.exe` are there) and still not run, because of missing
>   DLLs, broken links or an execution-policy block. Without this check a broken venv would reach PyInstaller and
>   fail later with a more confusing error, or be reported as setup success for an environment that cannot run code.
> - Mechanism: `:try_venv_fallback` runs `"%HP_PY%" -c "import sys"`, copies the exit code to `HP_CANARY_RC` and
>   compares the copy as text with `0` (a signed `if errorlevel 1` test would read a negative code, which is how Windows
>   reports a missing DLL or an access violation, as a pass), and clears `HP_PY` on a failure, so a later
>   check does not take the failed tier for a selected provider. The embedded Python tier's own probe is read the same way. Log contract: `[WARN] venv fallback: interpreter
>   created but failed canary probe (import sys).`; the next provider then logs its own `[WARN] Attempting system
>   Python fallback (degraded)...` line.
> - The retry of a plain venv creation that fails outright (the `--without-pip` retry and the `get-pip.py` download)
>   is part of REQ-013 Network Resilience, not this requirement: this section covers only the check after creation.
> - Tests (`tests/selfapps_ux_hardening.ps1`): `self.venv.canary_fail` (REQ-023.2 to .4) lets the venv be created for
>   real and forces only the probe to fail, then requires the warning, that the venv is not selected and that the
>   system Python tier is attempted next. `self.venv.fallback` (REQ-009) shows the other half: a healthy venv passes
>   the probe and is selected. Those two rows run a whole bootstrap and reach the probe command only through a hook that
>   jumps past it. `tests/selfapps_venv_probe.ps1` (`self.venvprobe.command`, `self.venvprobe.nofile`,
>   `self.venvprobe.declines`, `self.venvprobe.crash`) cuts
>   `:try_venv_fallback` out of `run_setup.bat` and runs the real probe line against a stub interpreter: REQ-023.1 (the
>   interpreter inside the venv is run once with `-c "import sys"`, after the creation and before the venv is selected,
>   and not at all when the creation leaves no interpreter file), REQ-023.2 and REQ-023.3 (an exit code of 1, 2 or 255,
>   and the negative codes a crash gives, -1, -1073741515 for a DLL that cannot be loaded and -1073741819 for an access
>   violation, each leave the venv unselected and the warning in the log).

---

## [REQ-024] Concurrent-Instance Lock

**Goal.** The bootstrapper should not let two instances run the setup in the same program folder at the same
time, and should not let an instance that ended abnormally keep later runs out of that folder for long.

- **REQ-024.1** [major] The bootstrapper **shall**, at the start of a run and before any download, installation or
  environment creation, create the lock folder `~bootstrap.lock` in the program folder when no such folder exists.
- **REQ-024.2** [major] The bootstrapper **shall**, when the lock folder exists and was last changed less than 2
  hours ago, show a message that another instance of the setup appears to be running in the program folder and
  that names the lock folder to delete if that is not the case.
- **REQ-024.3** [major] The bootstrapper **shall**, when the lock folder exists and was last changed less than 2
  hours ago, stop with exit code 1.
- **REQ-024.4** [major] The bootstrapper **shall**, when it stops under REQ-024.3, leave the existing lock folder
  in place.
- **REQ-024.5** [major] The bootstrapper **shall**, when it stops under REQ-024.3, not write
  `~bootstrap.status.json`.
- **REQ-024.6** [major] The bootstrapper **shall**, when the lock folder exists and was last changed 2 hours ago
  or longer, remove it, create its own lock folder in its place and continue the run.
- **REQ-024.7** [major] The bootstrapper **shall**, when it cannot determine when an existing lock folder was
  last changed, continue the run and leave that lock folder in place.
- **REQ-024.8** [major] The bootstrapper **shall**, when a run that created the lock folder reaches its end with
  a success or an error report, remove the lock folder.
- **REQ-024.9** [major] The bootstrapper **shall**, when it cannot create its own lock folder after removing one
  under REQ-024.6, continue the run without a lock and write a warning to the log.
- **REQ-024.10** [major] The bootstrapper **shall**, when a provider fails and the run continues with another
  provider, keep the lock folder in place until the run ends.

> **Notes (non-normative).**
> - Rationale: two instances in one folder would write the same environment, logs and status file at the same
>   time, which is what a double click on the same file twice starts. A lock held by a run that crashed, was
>   closed or lost power cannot be released by that run, so its age is the test: only a lock older than any
>   plausible setup is taken over.
> - Mechanism: `:acquire_lock` makes the folder with `mkdir`, which is atomic on NTFS, then writes `owner.txt`
>   (process id and start time) into it; the message of REQ-024.2 prints that file. The age is the folder's last
>   write time (`:lock_is_stale`); the process id is not used to test whether the owner is alive, because ids are
>   reused. The lock is released by `:success`, by `:die` and by the early stops that run after it was taken, and
>   only by those: the failure of one provider (for example a Miniconda install that cannot finish, `:tci_both_failed`)
>   is logged and the run goes on, so it neither releases the lock nor waits for a key press (REQ-024.10, REQ-016.9;
>   a call of `:die` from a subroutine whose caller continues is that defect). A run
>   that is killed (Ctrl+C, a closed window, power loss) never releases it, which is what REQ-024.6 is for.
> - Limits: the lock is not refreshed while a run goes on, so a run that has lasted more than 2 hours can have its
>   lock replaced by a new double click. When the replacement folder of REQ-024.6 cannot be created (REQ-024.9),
>   the run continues without a lock, so a second instance is not kept out; a run that stopped there would turn a
>   stale lock that cannot be removed into a folder where nothing ever runs again. That run holds no lock, so it
>   releases none and leaves whatever it could not remove in place. A declined instance waits for a key press
>   unless the run is non-interactive (Terms), so a double-click window stays open long enough to read the message.
> - Log contract: `[WARN] REQ-024: setup already running (lock held, not stale); this instance is exiting.`,
>   `[INFO] REQ-024: stale lock evicted (older than the staleness threshold); proceeding.`,
>   `[WARN] REQ-024: could not determine whether the existing lock is stale (indeterminate result); continuing without it.`
>   and `[WARN] REQ-024: could not acquire lock after evicting stale lock; continuing without it.`
> - Tests (`tests/selftest.ps1`): `self.stub.lock_start` (REQ-024.1) starts a run in the background, waits for the
>   lock folder to appear, requires that nothing a download or an environment creates exists yet and then stops
>   the run; `self.stub.lock_held_message` (REQ-024.2), `self.stub.lock_held_decline` (REQ-024.3),
>   `self.stub.lock_held_kept` (REQ-024.4) and `self.stub.lock_held_nostatus` (REQ-024.5) read one declined run;
>   `self.stub.lock_stale_evict` (REQ-024.6, with the age forced by a test hook rather than waited out),
>   `self.stub.lock_indeterminate` (REQ-024.7), `self.stub.lock_no_leak` (REQ-024.8, after a full successful run)
>   and `self.stub.lock_evict_blocked` (REQ-024.9, a stale lock folder holding a file that the test keeps open, so
>   it cannot be removed). REQ-024.10 is `self.conda.installfail.lock`
>   (`tests/selfapps_conda_install_fail.ps1`, real lane, no CI marker, standard input closed): with the Miniconda
>   install forced to fail, the lock folder is still there when the venv provider starts, and the log shows the run
>   reached the failure first; `self.conda.installfail.control` shows the same observation sees the lock folder in a run
>   without the failure.

---

## [REQ-025] Low Disk-Space Warning

**Goal.** The bootstrapper should tell the user early, and in plain words, when the drive that holds the program
folder is short of free space, and should still run, because the user may have enough space for this program or
may free some after reading the warning.

- **REQ-025.1** [major] The bootstrapper **shall**, when the drive that holds the program folder has less than 2 GB
  (2,147,483,648 bytes) of free space, show a warning that gives the free space in whole gigabytes and names
  freeing disk space as the likely fix if the setup fails.
- **REQ-025.2** [major] The bootstrapper **shall**, after it has shown that warning, continue with the rest of the
  setup.
- **REQ-025.3** [minor] The bootstrapper **shall**, when the drive has 2 GB or more of free space, show no
  low-disk-space warning.
- **REQ-025.4** [minor] The bootstrapper **shall**, when the free space of the drive cannot be read, show no
  low-disk-space warning.

> **Notes (non-normative).**
> - Rationale: the Miniconda download and install plus the environment can together need from several hundred
>   megabytes to a few gigabytes, and a full drive otherwise surfaces as whatever low-level error `curl`, `conda`
>   or `pip` prints deep in the setup. The limit is generous on purpose and the check only warns, because the
>   Prime Directive (REQ-001) does not allow a low reading to block a run.
> - Mechanism: a PowerShell call reads the free bytes of the drive named in the program folder's path and divides
>   by 2^30, rounding down, which is the figure the warning prints (`~N GB`). The check runs once, right after the
>   Windows system-folder check and before the lock of REQ-024. A program folder on a network share has no drive
>   letter, and a drive that cannot be found or that reports no free-space figure gives an empty reading; an empty
>   reading means no warning (REQ-025.4). The call must send a missing drive to its `catch` explicitly
>   (`-ErrorAction Stop`): `Get-PSDrive` reports it as a non-terminating error, and left alone the empty figure read as
>   0 GB, which warned about "~0 GB free" on a drive nobody could measure.
> - Log contract: `[WARN] REQ-025: low disk space detected (~N GB free); continuing (warn-only).` An empty reading
>   writes `[DEBUG] REQ-025: free disk space could not be read; no low-disk warning shown.` to `~setup.log` only.
> - Tests (`tests/selftest.ps1`): `self.stub.low_disk_warn` (REQ-025.1) forces the low reading with a test hook,
>   because a CI drive is never short of space, and requires the warning, its whole-gigabyte figure and its wording
>   about freeing disk space; `self.stub.low_disk_continues` (REQ-025.2) requires that the same run ends with state
>   `ok` and exit code 0; `self.stub.low_disk_absent` (REQ-025.3) reads the logs of three runs without the hook and
>   requires no warning when the drive has 2 GB or more free (the row records that it proved nothing on a drive that
>   is short or cannot be read); `self.stub.low_disk_unreadable` (REQ-025.4) makes the reading ask for a drive that
>   does not exist, because a CI runner's own drive can always be read, and requires no warning, the DEBUG line
>   above in `~setup.log` (without that line, a run in which the check never ran would pass too) and a run that still
>   ends with state `ok` and exit code 0.

---

## [REQ-026] Argv Passthrough Escape Hatch

**Goal.** A user whose program needs launch arguments should be able to give them on `run_setup.bat`'s own
command line, so that the program runs as the user intends during the bootstrap without a separate launcher.
Program arguments are optional: `run_setup.bat` with no arguments, and `run_setup.bat myapp.py` with no
further arguments, work as before.

- **REQ-026.1** [major] When the user gives arguments after the entry file, the bootstrapper **shall** pass
  them to the user's program, in order and with an argument that contains spaces kept as one argument, when
  it runs the program through the EXE it just built.
- **REQ-026.2** [major] When the user gives arguments after the entry file, the bootstrapper **shall** pass
  them to the user's program, in the same way, when it reuses a cached EXE.
- **REQ-026.3** [major] When the user gives arguments after the entry file, the bootstrapper **shall** pass
  them to the user's program, in the same way, when it runs the program through the interpreter because no
  EXE was built.
- **REQ-026.4** [major] When the user has given arguments after the entry file, the bootstrapper **shall**
  pass the same arguments to the post-execution checkpoint's second run, if the user accepts that run.
- **REQ-026.5** [minor] The bootstrapper **shall** pass at most eight arguments after the entry file, drop an
  argument that is empty, and ignore every argument after the ninth position on its command line.
- **REQ-026.6** [minor] When the user gives no arguments after the entry file, the bootstrapper **shall**
  start the program without arguments.

> **Notes (non-normative).**
> - Usage: `run_setup.bat myapp.py --input file.csv`. It works whether the entry file was typed, dragged
>   onto a shortcut with arguments added to its Target field, or given in any other manual invocation. A
>   plain drag-and-drop of one file passes only that file (Windows Explorer's behavior, not something this
>   bootstrapper controls).
> - Positions 2 through 9 are forwarded. CMD batch files address `%2` to `%9` directly, and going further
>   would need `shift`, which is deliberately not used because it would also shift `%~1`, the entry-file
>   argument that other parts of the file read directly. A program that needs more than eight launch
>   arguments is not covered by this escape hatch yet.
> - No detection or heuristics are involved; this is a documented, opt-in escape hatch, not automatic
>   argument discovery (see `docs/plan-cli-interactive-verification.md` Findings 4 and 5).
> - The forwarding does not persist: it applies only during the bootstrap run that received the arguments
>   and does not change how a later double-click of `dist\<env>.exe` launches the program (double-clicking
>   never passes arguments). To launch the built EXE with the same arguments afterward, make a Windows
>   shortcut and add them to its Target field, or launch it from a Command Prompt.
> - A token that contains a literal `"` is not supported: each argument is individually re-quoted so that
>   spaces survive as one argument, but an embedded double quote is a documented limitation.
> - The elective optimized-build's own verification launch also receives the arguments, because it starts a
>   binary that has never run and a program that needs arguments would otherwise fail the check. So does
>   every start of the `--hidden-import` repair loop, the one after the last rebuild included: the loop runs
>   after a failed check run, and its start after a rebuild decides whether the repair worked, so a program
>   that needs `--input "data file.csv"` gets it there too (REQ-026.1, `self.repair.args`; see
>   `docs/agent-interconnect.md`).
> - The first argument is checked before the cached-EXE fast path runs. It must be an existing `.py` file in
>   the bootstrapper folder, as typed or with `.py` appended; otherwise the run stops with a usage message and
>   the existing EXE is left alone (REQ-002, REQ-011, CLAUDE.md Item 67). Before this check,
>   `run_setup.bat arg1 arg2` with the entry file forgotten launched the existing EXE with `arg2`, and when
>   the program rejected it, the fast path deleted a working EXE. A typed entry file now behaves the same
>   whether or not an EXE exists yet: `run_setup.bat myapp.py arg1 arg2`.

---

## [REQ-027] Honest Ambiguous-Exit Messaging

**Goal.** The bootstrapper should not claim a success it cannot confirm, and when a run ends in a way it cannot
explain it should say so plainly instead of staying silent or pointing at a cause it does not know.

- **REQ-027.1** [major] The bootstrapper **shall**, when no standalone EXE could be built (PyInstaller and the
  Nuitka fallback both failed) and the interpreter run that follows exits with a non-zero code, end the run with a
  panel that states it cannot confirm the program ran cleanly, in place of the panel that says the program ran
  successfully.
- **REQ-027.2** [major] The bootstrapper **shall**, when it reused a cached EXE that was still running when the
  fail-fast probe window of REQ-018 ended and that EXE later exits with a non-zero code, end the run with one note
  that states it cannot confirm the last run worked and names the EXE file to delete to get a fresh build.
- **REQ-027.3** [major] The bootstrapper **shall**, when it shows the note of REQ-027.2, record state `ok` in
  `~bootstrap.status.json` and exit with code 0, because the non-zero exit is the result of the user's program and
  not a failure of the setup.

> **Notes (non-normative).**
> - Both messages are printed text only. Neither asks a question, which keeps the cached-EXE path free of prompts,
>   and neither changes what the bootstrapper records. In the REQ-027.1 case the state is `error` because packaging
>   failed, which the existing test of that failure (`self.exe.build.xfail`) already checks.
> - Neither message says why the run ended badly (a bug in the user's own code or something the bootstrapper
>   missed); both say it cannot tell and point at running the program directly to see its full output. The
>   cached-EXE note also says that deleting the EXE and running the bootstrapper again re-checks the
>   dependencies from scratch.
> - Mechanism: `:print_no_exe_briefing` chooses its heading from `HP_NOEXE_VERIFY_FAILED`, which the interpreter
>   run sets when it exits non-zero; `:print_fastpath_ambiguous_note` is called from the cached-EXE path when the
>   probe classified the EXE as running and the later exit was non-zero.
> - Tests: `self.honest.noexe.caveat` (REQ-027.1, `tests/selfapps_pyinstaller_fail.ps1`, scenario
>   `execfail_runtimefail`), `self.honest.fastpath.note` (REQ-027.2) and `self.honest.fastpath.outcome`
>   (REQ-027.3) in `tests/selfapps_failfast_probe.ps1`.

---

## [REQ-028] Setup log

**Goal.** The bootstrapper should keep one rolling log, `~setup.log`, that holds the history a user needs to
report a problem and should not let that log grow without bound.

- **REQ-028.1** [major] The bootstrapper **shall**, when `~setup.log` is larger than 10 MiB (10,485,760 bytes) at
  the start of a run, move it to `~setup.prev.log`, replacing any older `~setup.prev.log`, and start a new
  `~setup.log`.
- **REQ-028.2** [major] The bootstrapper **shall**, when `~setup.log` is no larger than 10 MiB at the start of a
  run, append to it and not create or replace `~setup.prev.log`.

> **Notes (non-normative).**
> - Rationale: one log file in a known place is easy to attach to a problem report, and keeping exactly one
>   previous log means a problem seen in the run before a rotation can still be read.
> - Mechanism: `:rotate_log` runs once, early in the run, before the environment is chosen. The check happens at
>   the start only, so a single run that writes more than the limit is not trimmed while it runs, and the two
>   files together can hold up to about twice the limit. An earlier version of this README said the log was
>   capped near 10 MB in total; that never matched the move to `~setup.prev.log`.
> - Tests: `self.log.rotate.over` (REQ-028.1) and `self.log.rotate.under` (REQ-028.2) in
>   `tests/selfapps_log_rotate.ps1` seed real logs of both sizes and start the bootstrapper.

---

## Maintenance, Logging, and Lessons Learned

- Update conda base periodically (~30 days), but **skip on first Miniconda install**. Ensure base is configured to conda-forge before updating to avoid prompts.
- Single rolling log `~setup.log`, moved to `~setup.prev.log` at start once it passes **10 MB** (see [REQ-028]); don't spin out extra log files. Use debug-level detail when `VERBOSE=1`.
- Tilde-prefix any files not meant to persist (or may remain after a crash) so they are easy to ignore in VCS.
- Avoid `EnableDelayedExpansion`. If unavoidable, enable only around the exact lines, then disable. Force disable at script start.
- Be robust against parent shells started with `CMD /V:ON` and 3rd-party wrappers.
- Treat special characters (`&`, `~`, etc.) carefully in batch.
- ASCII only: no emojis, curly quotes, em-dashes, or ellipses.
- Always call the batch (call "%CONDA_BAT%" ...) so the parent script continues.
- Quote batch variables carefully to survive if there are spaces in their contents.
- After the silent install, recompute the %CONDA_BAT% path (condabin first; Scripts as fallback).

---

## Agent Guardrails (Codex / Copilot / other agents)

- Enforce and obey this README; see **[AGENTS.md](./AGENTS.md)** for the full agent policy.
  
---

## Repository Map

- `run_setup.bat` -- bootstrap installer (Miniconda + env + deps + optional EXE)
- `run_tests.bat` -- CI/static checks and harness
- `tests/` -- PowerShell/batch harness, log helpers, and ndjson summaries
- `.github/workflows/` -- CI workflows (batch check + CodeQL)
- Helper scripts are emitted on demand by `run_setup.bat`; no committed helper directory is required.

### Bootstrap status contract

`run_setup.bat` writes `~bootstrap.status.json` alongside its logs with ASCII JSON describing the bootstrap result:

```json
{"state":"ok|no_python_files|error","exitCode":0,"pyFiles":0}
```

- `state` is `ok` when at least one Python file bootstrapped successfully, `no_python_files` when none were discovered, and `error` if the bootstrapper halted.
- `exitCode` mirrors the batch exit code so harnesses can fail fast on real bootstrap errors.
- `pyFiles` records how many `.py` files were counted before the environment build began.

The CI harness and `tests/selftest.ps1` read this file to validate both the empty-folder (`no_python_files`) flow and the stub bootstrap path with a simple `hello_stub.py` runner.

### Rebuilding embedded helper payloads

`run_setup.bat` stores its helper scripts and `.condarc` template as base64 strings so the bootstrapper stays self-contained. To refresh one of the payloads, run a short Python snippet and paste the output back into the batch file (see also https://docs.python.org/3/library/base64.html).

```batch
python - <<'PY'
import base64, pathlib
payload = pathlib.Path('path/to/helper.py').read_bytes()
print(base64.b64encode(payload).decode('ascii'))
PY
```

Update the corresponding `set "HP_*"=...` line under `:define_helper_payloads` with the new base64 text. The batch file comments point back to this section when further guidance is needed.

**Payload inventory and PayloadSync coverage** (counted from `run_setup.bat` on 2027-01-02;
`tests/test_payload_inventory.py` recounts it on every run and fails when this paragraph and the file disagree,
because the count had drifted twice by hand). Of the 45 embedded `HP_*` payloads, 43 have a canonical `tools/`
source file (36 Python, 7 PowerShell) *and* a unit test in the matching `tests/test_*.py` file that asserts the
embedded base64 is byte-for-byte in sync with that source. `HP_PREP_REQUIREMENTS` is a deliberate partial case: its canonical source is a byte-for-byte decode of the
currently embedded payload with NO header comment added, since this payload's CMD 8191-char line budget is the
tightest in the whole file -- even a minimal "canonical source" pointer would cost more margin than is safely
available; see the `PayloadSync` test in `tests/test_heuristics.py` for the full reasoning. The remaining 2
(`HP_CONDARC`, `HP_PRINT_PYVER`) are embedded-only, with no separate canonical source to sync against --
`HP_CONDARC` is static config text, not code, and `HP_PRINT_PYVER` is a trivial one-liner
(`print(f"python-{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}")`) with no branching logic to
test. Any *new* embedded payload should default to the canonical-source-plus-`PayloadSync` pattern from the start
rather than adding a third embedded-only exception.

## How CI decides pass/fail

### Bootstrap status JSON
- CI enforces the `run_setup.bat` status contract described above: every run writes `~bootstrap.status.json` (ASCII) with `state`, `exitCode`, and `pyFiles` fields.
- `state` is one of `ok`, `no_python_files`, or `error`; `exitCode` mirrors the batch exit code; `pyFiles` records how many `.py` files were detected before bootstrapping.
- When tightening CI parsing or changing the bootstrap log text, update both sides together so the JSON and logs stay in sync.

### Dynamic test rules
- The dynamic test step reads `~bootstrap.status.json` before running optional tests.
- `state == "no_python_files"` skips the dynamic tests and logs `SKIPPED: no_python_files` while exiting 0.
- `state == "ok"` searches for `tests/dynamic_tests.bat` or `tests/dynamic_tests.py` and runs whichever exists; missing runners count as skips, not failures.
- `state == "error"` or a missing/invalid status file surfaces the bootstrap logs and fails immediately.

### Summary layout
The GitHub Actions job summary always lists information in this order:
1. Bootstrap status one-liner.
2. `Bootstrap (tail)` code block (last ~120 lines of `bootstrap.log`).
3. Dynamic test note (skip or run) followed by `Dynamic tests (tail)`.
4. Static test PASS/FAIL counts and a short code block from `tests/~test-summary.txt`.
5. First three non-comment lines from `tests/extracted/~prep_requirements.py` and `tests/extracted/~detect_python.py`.
6. Machine-readable first failure JSON and a matching snippet when any static check fails.

### Artifacts
The workflow uploads a single artifact bundle named `test-logs` containing:
- `bootstrap.log` -- full bootstrap transcript.
- `~setup.log` -- rolling setup log from the batch.
- `tests/~dynamic-run.log` -- canonical dynamic test status line.
- `tests/~test-summary.txt` -- condensed static harness output.
- `tests/~test-results.ndjson` -- machine-readable check results.
- `tests/extracted/**` -- helper scripts decoded from the bootstrapper for inspection.

### Green on empty repositories
A branch with zero Python files still counts as healthy when:
- `~bootstrap.status.json` reports `state=no_python_files`, `exitCode=0`, and `pyFiles=0`.
- Dynamic tests log `SKIPPED: no_python_files` and exit 0.
- Static checks succeed (PASS count equals total checks, FAIL 0).
- `tests/selftests.ps1` confirms the bootstrap log still prints `Python file count: 0` and `No Python files detected; skipping environment bootstrap.` so CI never relies on exit-code remapping to spot regressions.

### Diagnostics and Iterate gate snapshots
- The diagnostics run-summary page shows a **pre-flight Iterate gate** entry that snapshots the NDJSON inputs before iterate runs. That snapshot is expected to report `has_failures: true` while `tests~test-results.ndjson` and `ci_test_results.ndjson` are still empty so blank inputs cannot pass silently.
- The later Iterate gate summary (after iterate has produced NDJSON rows) is the real gate verdict; use it to judge pass/fail once results exist.
- Diagnostics keeps a parser-facing machine line `* Iterate logs: found|missing` in the markdown source, but the human-facing status now reports either `available`, `not needed (all checks passing)`, or `not produced yet (check batch-check run)` to avoid false alarms from the raw word `missing` alone.

The only CI auto-patching agent is the **Model quick-fix (inline)** job in `.github/workflows/batch-check.yml`, which invokes `tools/inline_model_fix.py` against the `gpt-codex-5` model. It only runs when the NDJSON harness reports failures and must respect the git hygiene rules that forbid committing artifacts (tilde-prefixed logs, NDJSON outputs, etc.). See **AGENTS.md** for the full agent policy.

---

## Why "Build-First, Run-Once"? (Design Rationale)

REQ-018 above states the rule -- the bootstrapper runs the user's code purposefully and at most once per invocation. This section explains why, since the alternative (a faster, iterative "just run it and fix errors as they come up" loop) is a real, commonly-used pattern elsewhere and deserves an honest comparison rather than an assumed answer.

There are two broad ways a tool like this could resolve missing dependencies:

- **Build-first, run-once (this tool's approach):** discover dependencies statically (pipreqs, PEP 723, `requirements.txt`), install them, build and verify once, then offer to run for real. Slower to the first successful run, but the user's code never executes more than once per invocation.
- **Fail-fast, run-early (the alternative):** run the script immediately; when it crashes on a missing import, install that package and rerun from the top; repeat until it succeeds. Near-instant feedback, but every rerun re-executes everything the script already did before the point of failure.

The second approach is genuinely how most professional developers iterate locally, and for a stateless, read-only script it's strictly better -- faster, and just as correct. The problem is this tool's actual target audience: a beginner who was handed a `.py` file has no way to know, and no way to verify, whether their script is stateless. A script that renames files, appends a row to a shared spreadsheet, sends an email, hits a paid API, or talks to lab hardware is not a hypothetical for this audience -- it's a common case. If that script writes a row on line 10 and crashes on a missing import on line 50, "run it early and often" means line 10 executes once for every missing package discovered, silently, with no undo. This is the same hazard idempotency-key designs in production APIs exist to prevent (see, for example, [Stripe's idempotent-request documentation](https://docs.stripe.com/api/idempotent_requests) for a well-known treatment of why retrying a non-idempotent operation is dangerous by default) -- it's a general software-engineering hazard, not one specific to this tool.

|  | Build-first, run-once | Fail-fast, run-early |
|---|---|---|
| First-run latency | Slower (static discovery + build) | Fast (immediate feedback) |
| Side-effect safety | Safe -- broken code never runs | Dangerous -- reruns side effects up to the crash point every retry |
| Handling dynamic/runtime-only imports | Needs a repair loop (warnfix) since static analysis can miss them | Catches them naturally, since the code actually ran |
| Right choice for | Unknown, possibly-non-idempotent code (this tool's actual audience) | Known-stateless scripts, or a developer who already knows their own code |

Given that this tool cannot know in advance whether a given script is safe to rerun, and its whole purpose is serving people who can't answer that question themselves, defaulting to the safe option is the correct call, not merely a cautious one -- a beginner who loses data or double-sends an email because a dependency-discovery loop re-ran their script is a much worse outcome than a slower first run. This is also why the warnfix repair loop (REQ-005.9/REQ-005.10) targets *build-time* signals (the PyInstaller warn file, which is produced by static analysis, not by executing the script) rather than a live run-and-catch loop -- it gets most of the benefit of "catch what static discovery missed" without ever executing unverified code more than the one, deliberately time-boxed and announced time REQ-018 allows.

None of this rules out a faster path for a user who genuinely knows their own script is side-effect-free -- see `docs/prd-av-safe-build-path.md`'s "Notes from Claude" section and the corresponding `CLAUDE.md` Active Backlog entry for a specific, opt-in (never default) design being considered for exactly that case, gated behind an explicit flag rather than silently changing this tool's default behavior for everyone.

---

## Python_vs_Windows and the "Deno for Python" Question

People occasionally ask whether anything plays the role for Python that [Deno](https://deno.com/) -- a zero-config, single-binary JavaScript/TypeScript runtime built by one of Node's original creators -- plays for JavaScript: no install rituals, no dependency-hell, just run the file. That question isn't hypothetical -- it's been asked directly, by name, on [Hacker News](https://news.ycombinator.com/item?id=35379227): *"Are there any efforts akin to deno for python?"* Python_vs_Windows doesn't reimplement the Python runtime the way Deno reimplemented JavaScript's, but on Windows, for the specific problem of "I was handed a `.py` file and nothing else," it answers the same question in spirit.

The repository's Prime Directive: on a clean Windows 10+ machine with only a `.py` file, double-click a batch file, and it bootstraps an isolated runtime environment, installs every required dependency, and runs the script -- no manual configuration.

Here's how that maps to Deno's actual design, point by point:

**1. Zero-config, single-command execution**
Deno: `deno run script.ts` downloads missing modules and executes, no setup step.
This repo: double-click `run_setup.bat`. It scans the script, builds an isolated environment, installs what's missing, and runs it.

**2. Rust-powered speed, with real fallbacks underneath**
Deno is built in Rust end to end. This repo uses [uv](https://github.com/astral-sh/uv) -- Astral's Rust-based Python toolchain -- as its preferred, fastest environment provider. Underneath that, it doesn't depend on any single mechanism working: if uv isn't available, it cascades through several independent fallback tiers -- Conda/Miniconda, a checksum-verified embedded Python download straight from python.org, a local `venv`, and, as a last resort with explicit user consent, an unmanaged system Python. No single one of these being blocked or missing takes the whole tool down with it.

**3. Automatic dependency discovery**
Deno parses import URLs directly from the source file. This repo merges the dependencies declared in PEP 723 inline script metadata, `pyproject.toml` and `requirements.txt` (the first of those wins a conflict about one package), and only if none of those exist, a best-effort static-analysis scan (`pipreqs`) to infer what the script imports.

**4. Compiling to a standalone executable**
`deno compile` packages a script into a single distributable binary. This repo does the same in spirit: after setup succeeds, it bundles the app and its environment into a single-file Windows EXE via PyInstaller, so it can be handed to someone else without asking them to set anything up.

**5. Controlled execution, not sandboxing**
Deno enforces permissions by default (`--allow-net`, `--allow-read`, etc.). Python has no native equivalent, so this repo takes a different, deliberate precaution instead: it treats every run of the user's code as potentially non-idempotent -- a script can overwrite files, send an email, mutate a database, or actuate connected hardware -- so it runs that code purposefully and at most once per invocation automatically. A fresh build gets a single, time-boxed verification run; a real run is then offered, not forced; and anything beyond that single automatic run requires explicit consent that names the risk. Session isolation backs this up structurally too -- `PYTHONPATH` and `PYTHONHOME` are cleared on every run so the host system can't leak unrelated packages into the bootstrapped environment.

The gap between the two projects is real -- Deno is a from-scratch runtime; this is a batch file orchestrating existing Python tooling. But for the narrow, common case this repo targets -- a non-technical user on Windows with someone else's script and nothing else -- it's the same promise: point it at the file, get a working run, no ceremony.

---

## PVW QuickStart (Super-User Fast Path)

The rest of this README is about `run_setup.bat`: build-first, run-once, an EXE at the end, safe
by default for code you don't know is idempotent. If that's not you -- your script is
self-contained, you already trust it, and you just want it running in a terminal right now with
no EXE and no conda -- this is the "known-stateless scripts, or a developer who already knows
their own code" column from the comparison above, and there's a faster path for it: `uv` plus
[`autopep723`](https://github.com/mgaitan/autopep723), a tool that statically scans a script's
imports and either runs it in a throwaway environment or writes what it found into the file's own
PEP 723 header.

Every command below was tested directly against real `uv`/`autopep723` runs (not just read in
docs) before being written here, including every failure-handling path (a genuinely broken
header, a header that's merely incomplete, and a non-ASCII byte in the file) -- see
`docs/plan-pvw-quickstart.md` for the full verification trail if you want it. The one part that
could not be tested in that pass is real Windows PowerShell 5.1 specifically (verified via `pwsh`
7 instead, which shares the same `.NET` APIs these commands rely on) -- if you hit something odd
on an older PowerShell, that's the first place to look.

### Just run it (and remember what it needed)

Open PowerShell in the folder with your script (Shift+right-click -> "Open PowerShell window
here"), then paste:

```powershell
irm https://astral.sh/uv/install.ps1 | iex; $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"; $enc = [System.Text.Encoding]::GetEncoding("ISO-8859-1"); $f = "solve_my_probs.py"; $original = [System.IO.File]::ReadAllText((Get-Item $f).FullName, $enc); function Persist($f) { $chk = (uvx autopep723 check $f) -join "`n"; if ($LASTEXITCODE -ne 0) { return $false }; $names = [regex]::Matches($chk, '^#\s*"([^"]+)",?\s*$', 'Multiline') | ForEach-Object { $_.Groups[1].Value }; if ($names.Count -eq 0) { return $true }; uv add --script $f $names; return ($LASTEXITCODE -eq 0) }; uvx autopep723 $f; $rc = $LASTEXITCODE; if ($rc -eq 0) { if (Persist $f) { Write-Host "Ran successfully and remembered what it needed." } else { Write-Host "Ran successfully, but could not update the dependency header - nothing was changed there." } } elseif ($rc -eq 2) { Write-Host "Header is malformed - retrying with a clean version..."; [System.IO.File]::WriteAllText("$((Get-Item $f).FullName).bak", $original, $enc); $c = $original -replace "(?ms)^# /// script\r?\n.*?^# ///[ \t]*\r?\n?", ""; [System.IO.File]::WriteAllText((Get-Item $f).FullName, $c, $enc); uvx autopep723 $f; if ($LASTEXITCODE -eq 0) { if (Persist $f) { Write-Host "Ran successfully after repair and remembered a fresh header." } else { Write-Host "Ran successfully after repair, but could not update the header." } } else { Write-Host "Retry also failed - restoring your original file untouched."; [System.IO.File]::WriteAllText((Get-Item $f).FullName, $original, $enc) }; Remove-Item -ErrorAction SilentlyContinue "$f.bak" } else { Write-Host "Run failed with an existing header in place - trying to fill in any missing dependencies..."; Persist $f | Out-Null; uvx autopep723 $f; if ($LASTEXITCODE -eq 0) { Write-Host "Ran successfully after filling in missing dependencies." } else { Write-Host "Run still failed - this looks like a script-level issue, not a dependency gap, so nothing further was attempted." } }
```

Change `solve_my_probs.py` to your file's name and run again if you're pasting this more than
once. What it does: installs `uv`, runs your script via a throwaway environment, and -- once the
run actually succeeds -- remembers what it needed by writing (or updating) the file's own PEP 723
header, the same **additive-merge, never-delete** approach `run_setup.bat` itself uses for
`runtime.txt`/`requirements.txt`: an existing exact pin (`flask>=2.0`) or hand-added TOML key is
never touched, only genuinely new dependencies get added.

It only ever resets the header from scratch in one specific situation, and it's not "the run
failed" in general: it's when the header itself is unparseable TOML (a real syntax error, not
just an incomplete list) -- that's the one case where "keep what's there" genuinely isn't
possible, so it backs up, replaces, and retries clean. Any *other* kind of failure -- most
commonly a valid header that's just missing a recently-added import -- is treated as "add what's
missing," never "start over." Concretely, it branches on *why* the first attempt failed, not just
whether it failed:

- **Ran clean:** best-effort remembers what it needed, now that the run has actually confirmed it
  works.
- **Header is genuinely malformed:** the one case where starting over is correct -- backs up,
  strips the broken header, retries clean, and remembers a fresh header if the retry succeeds.
- **Ran but failed for some other reason** (most often a valid header just missing an import):
  fills in what's missing *without* touching anything else already in the header, then retries
  once.

If you ever see a `<yourfile>.bak` file sitting next to your script afterward, that's the
safety-net copy made right before the one destructive step above (a genuinely malformed header) --
it means something interrupted the run before cleanup could finish (a closed terminal, a lost
connection); rename it back over the current file to get back to exactly where you started. It's
never created for the other two outcomes, since neither one ever removes anything from the file to
begin with.

**One thing to know if you rename the file later:** `uv` has an open caching issue
([astral-sh/uv#15156](https://github.com/astral-sh/uv/issues/15156)) where running the same
filename with a different dependency set can occasionally serve a stale cached resolution --
relevant here because this command's whole point is to leave behind a header a later, independent
`uv run` will pick up. If a promoted file behaves oddly after you've changed its imports, renaming
the file or clearing `~/.cache/uv` resolves it; it's a known upstream quirk, not something wrong
with your file.

It reads and writes the file byte-for-byte (not through a UTF-8-only text conversion), so a file
saved in an older encoding is never silently corrupted along the way -- an unreadable file safely
falls into the "some other reason" branch above and is left untouched, exactly like any other
non-dependency failure.

**Fine print:** in the "ran but failed for some other reason" branch, if the retry (after filling
in what looked missing) *also* fails -- for instance the script has a real bug unrelated to any
dependency -- that fill-in is not rolled back. This is deliberate, not an oversight: `uv add
--script`'s writes are already confirmed atomic (never partial), so the header at worst ends up
*more* correct (whatever was genuinely missing really was needed) even though the script itself
still needs a real fix -- never silently wrong data, just not undone.

The same thing, spaced out if you'd rather read it before pasting:

```powershell
irm https://astral.sh/uv/install.ps1 | iex
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
$enc = [System.Text.Encoding]::GetEncoding("ISO-8859-1")
$f = "solve_my_probs.py"
$original = [System.IO.File]::ReadAllText((Get-Item $f).FullName, $enc)

function Persist($f) {
    $chk = (uvx autopep723 check $f) -join "`n"
    if ($LASTEXITCODE -ne 0) { return $false }
    $names = [regex]::Matches($chk, '^#\s*"([^"]+)",?\s*$', 'Multiline') | ForEach-Object { $_.Groups[1].Value }
    if ($names.Count -eq 0) { return $true }
    uv add --script $f $names
    return ($LASTEXITCODE -eq 0)
}

uvx autopep723 $f
$rc = $LASTEXITCODE

if ($rc -eq 0) {
    if (Persist $f) {
        Write-Host "Ran successfully and remembered what it needed."
    } else {
        Write-Host "Ran successfully, but could not update the dependency header - nothing was changed there."
    }
} elseif ($rc -eq 2) {
    Write-Host "Header is malformed - retrying with a clean version..."
    [System.IO.File]::WriteAllText("$((Get-Item $f).FullName).bak", $original, $enc)
    $c = $original -replace "(?ms)^# /// script\r?\n.*?^# ///[ \t]*\r?\n?", ""
    [System.IO.File]::WriteAllText((Get-Item $f).FullName, $c, $enc)
    uvx autopep723 $f
    if ($LASTEXITCODE -eq 0) {
        if (Persist $f) {
            Write-Host "Ran successfully after repair and remembered a fresh header."
        } else {
            Write-Host "Ran successfully after repair, but could not update the header."
        }
    } else {
        Write-Host "Retry also failed - restoring your original file untouched."
        [System.IO.File]::WriteAllText((Get-Item $f).FullName, $original, $enc)
    }
    Remove-Item -ErrorAction SilentlyContinue "$f.bak"
} else {
    Write-Host "Run failed with an existing header in place - trying to fill in any missing dependencies..."
    Persist $f | Out-Null
    uvx autopep723 $f
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Ran successfully after filling in missing dependencies."
    } else {
        Write-Host "Run still failed - this looks like a script-level issue, not a dependency gap, so nothing further was attempted."
    }
}
```

### Check what it would install, without running or changing anything

Purely read-only -- prints a freshly-scanned dependency block to the screen for you to eyeball,
changes nothing:

```powershell
uvx autopep723 check solve_my_probs.py
```

### Make it remember, without actually running it

The command above already remembers what it needed once it confirms the run works. Use this one
instead if you want to update the header *without* executing the script at all -- for example,
to check dependencies into the file for someone else before you're ready to run it yourself, or
to prep a file for `run_setup.bat` ahead of time. Same additive-merge guarantee: it keeps any
exact version pin (`flask>=2.0`) or hand-added TOML key you already have, adding only genuinely
new dependencies -- paste this instead:

```powershell
$f = "solve_my_probs.py"; $chk = (uvx autopep723 check $f) -join "`n"; if ($LASTEXITCODE -eq 0) { $names = [regex]::Matches($chk, '^#\s*"([^"]+)",?\s*$', 'Multiline') | ForEach-Object { $_.Groups[1].Value }; if ($names.Count -gt 0) { uv add --script $f $names } else { Write-Host "No dependencies detected (or the file could not be fully analyzed)." } } else { Write-Host "Could not analyze script - nothing changed." }
```

The same thing, spaced out:

```powershell
$f = "solve_my_probs.py"
$chk = (uvx autopep723 check $f) -join "`n"
if ($LASTEXITCODE -eq 0) {
    $names = [regex]::Matches($chk, '^#\s*"([^"]+)",?\s*$', 'Multiline') | ForEach-Object { $_.Groups[1].Value }
    if ($names.Count -gt 0) {
        uv add --script $f $names
    } else {
        Write-Host "No dependencies detected (or the file could not be fully analyzed)."
    }
} else {
    Write-Host "Could not analyze script - nothing changed."
}
```

This uses `autopep723 check`'s read-only scan for discovery, then hands the result to `uv add
--script` for the actual write -- `uv` already refuses to downgrade an existing pin when you
re-add a package by its bare name (verified directly: re-adding `flask` when `flask>=2.0` was
already pinned left the file byte-for-byte unchanged), so no separate merge logic is needed here.
A genuinely new dependency gets added too, though exactly how depends on your `uv` version --
current `uv` tends to write an auto-resolved lower bound (`requests>=2.34.2`) rather than a bare
name; treat whatever `uv` writes as correct by construction rather than expecting one specific
form. Safe to run more than once -- confirmed idempotent on repeat runs, across `uv` versions. If
it fails because your file's *existing* header is malformed rather than missing, run the command
above first (it repairs a broken header), then try this one again.

**Worth knowing if you use this regularly:** if a `<yourfile>.py.lock` file already exists next to
your script (from separate `uv` usage), `uv add --script` will silently rewrite it as a side
effect of adding a dependency -- expected `uv` behavior, not a bug in this command, but worth
knowing if you maintain that lockfile by hand. The same caching quirk noted above (renaming a file
after changing its imports can serve a stale cached resolution -- astral-sh/uv#15156) applies here
too, for the same reason: this command exists specifically to leave behind a header a later `uv
run` will pick up.

**Fine print:** this whole section is for a script you already trust, or one you're consciously
iterating on and accept re-running. If you were handed a `.py` file and don't know whether it's
safe to run more than once, use `run_setup.bat` instead -- see "Why 'Build-First, Run-Once'?"
above for why that distinction matters here specifically, not just as a generic caveat.

---

## Known Limitations

- **Implicit/plugin dependencies**: Dependencies that are not detected via static import analysis (for example, `pandas` needing `openpyxl` for `read_excel`) will surface as `ImportError` at runtime. See [Dependency strategy](#dependency-strategy) for detail.
- **`requirements.txt` is input only**: The resolved conda environment may differ from the original author's intent. This is intentional -- getting the code to run takes priority over preserving outdated constraints.
- **Windows only**: There is no macOS or Linux support.
- **Self-modifying programs can get a stale cached EXE**: the cached `dist\<env>.exe` is reused only while your `.py` files (and `requirements.txt`/`pyproject.toml`/`runtime.txt`) match the hash recorded after the last build. That hash is recorded at the end of the build run, after the verification run of your program. A program that rewrites one of its own `.py` files when it runs (for example, bumping a version string in a sibling module) therefore gets the rewritten source recorded, so the next run can reuse an EXE built from the source as it was before the rewrite. Later runs may alternate between reusing and rebuilding. This is accepted; deleting `dist\<env>.exe` forces a fresh build.
- **A data folder found through `__file__` is not in the one-file EXE**: a program that finds its data next to its own source, such as `Path(__file__).parent / "data" / "roster.csv"`, runs fine with Python, but in the standalone EXE `__file__` points into the temporary folder the EXE unpacks itself to (`...\Temp\_MEI...` for PyInstaller, `...\Temp\onefile_...` for Nuitka), and the bootstrapper does not copy data files into the EXE (the templates and static folders of a Flask app are the exception, REQ-007.25). The EXE then stops with a missing-file error and the `[HINT][DATA_FILE]` line names the path it looked for when it can read it from the error (REQ-007.9). Run the program with Python from its folder, or change it to find its data through `Path(sys.argv[0]).resolve().parent`, worked out once at the top of the program before anything changes the working folder, which is the script's folder when it is started with Python and the EXE's folder in a one-file EXE from PyInstaller or Nuitka, so keep the data folder beside the script for Python runs and beside `dist\<env>.exe` for the EXE (Nuitka sets no `sys.frozen`, so a check on `sys.frozen` alone misses it). Copying the folder into the EXE was not chosen: the program would then read a hidden copy, and a change to the files next to it would be ignored.
- **NI-VISA may require admin rights**: The NI-VISA optional install may require an elevated shell on machines where non-admin installs are blocked by policy.

---

## Contributing

See `CONTRIBUTING.md`. PRs are welcome. Keep CI green.

## Security

See `SECURITY.md`. Do not include secrets in issues or PRs.

## License

MIT -- see `LICENSE`.
