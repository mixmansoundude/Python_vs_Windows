# CLAUDE.md -- AI Assistant Guide for Python_vs_Windows

This file is the orientation document for AI assistants (Claude, Codex, Copilot, etc.)
working in this repository. It summarizes structure, workflows, and conventions.

**Do not duplicate content from these authoritative sources -- reference them instead:**
- **[README.md](./README.md)** -- Product requirements, Prime Directive specification, CI contract
- **[AGENTS.md](./AGENTS.md)** -- Agent iteration rules, scope policy, style rules, sanity checks
- **[CONTRIBUTING.md](./CONTRIBUTING.md)** -- Fork/branch/PR workflow and iteration priorities

**Supplemental context loaded automatically by Claude Code:**
@docs/agent-interconnect.md
@docs/agent-lessons-learned.md

**Reference-only, NOT auto-loaded -- read on demand, not every session:**
- `docs/agent-ndjson.md` -- the NDJSON row registry by lane. Read it when adding/renaming/removing
  a row, or debugging why a row is missing from a CI artifact. Moved out of auto-load 2026-08-30
  (~17k tokens of pure registry content with no forward-looking guidance most sessions need).
- `docs/agent-cold-storage.md` -- shelved ideas gated on a specific, checkable trigger.
- `docs/agent-closed-backlog.md` -- the full historical record of completed work, plus any
  Active Backlog item below that was later fully closed (see that file's own header).

**AGENT DIRECTIVE -- keep the knowledge docs current.** When a change teaches or invalidates
a lesson, update the relevant doc in the SAME commit, editing existing entries (not only
appending):
- `docs/agent-interconnect.md` -- cross-component dependencies ("touch A, must understand B").
- `docs/agent-lessons-learned.md` -- standalone hazards, rules, budgets, procedures. Most are
  batch/CMD syntax quirks and Windows shell gotchas; record those here.
- `docs/agent-ndjson.md` -- the NDJSON row registry (add/rename/remove rows here too; NOT
  auto-loaded, read it on demand when touching this).
- When an Active Backlog item is fully resolved, move it out of this file entirely into
  `docs/agent-closed-backlog.md`'s "Closed Active Backlog Items" section (keep its original
  number). Do not let a closed item linger here -- this file's size is a per-session cost.

---

## What This Repo Does

`run_setup.bat` is a self-contained Windows batch file that bootstraps any Python application
on a clean Windows 10+ machine with internet access. Drop it alongside `.py` files and
double-click -- it handles Miniconda, conda environments, dependency installation, and
optionally produces a PyInstaller EXE. No admin rights required for the core flow.

The target audience is beginners who have been handed Python code and want it to run.
Getting the code running takes priority over preserving constraints.

---

## Repository Map

```
run_setup.bat                  Main bootstrapper (self-contained, ~157 KB) -- the deliverable
run_tests.bat                  Static test orchestrator (calls harness.ps1)

tests/
  harness.ps1                  Core NDJSON test validator (reads test-results.ndjson)
  selftest.ps1                 Bootstrap self-tests (empty repo + stub hello_stub.py)
  selftests.ps1                Console message validation (replays bootstrap log)
  selfapps_entry.ps1           Entry selection precedence tests; scenarios M and N (REQ-002.29/.30) start a package whose command is only in pyproject.toml (`self.entry.pyproject_script*`)
  selfapps_envsmoke.ps1        Full environment verification (conda/pip/imports); Item 115 added `self.env.smoke.minicondafolder` (REQ-003.2: with conda as the provider the interpreter sits under the Miniconda in %PUBLIC%)
  selfapps_single.ps1          Single Python file bootstrap test
  selfapps_reqspec.ps1         Requirements specifier parsing tests (~= compatible release)
  selfapps_pandas_excel.ps1    Pandas/openpyxl heuristic tests (the app and requirements.txt come from fixtures/examples/pandas_excel, Item 74)
  selfapps_pipgap.ps1          pip gap-fill safety net (runs run_setup.bat: conda misses opencv-python, pip fills it)
  selfapps_pipreqs_encoding.ps1 Item 63: pipreqs scan survives unreadable files (real lane, gating; PYTHONUTF8=0)
  selfapps_pipreqs_output.ps1  Item 63 follow-up: stale/locked requirements.auto.txt never accepted, scan temp folder not shared (real lane, gating)
  selfapps_entryarg.ps1        Item 67: first argument must be an existing .py in this folder; runs 7-12: a named file never runs an EXE built from another file (real lane, gating)
  selfapps_conda_transient.ps1 Item 93: a conda 502 Server Error is retried once at the bulk install and the create check (code cut out of run_setup.bat, stub conda.bat, no network; real and justme-test lanes, gating)
  selfapps_net_resilience.ps1  Item 112, REQ-013: the real get-pip.py, Miniconda and embedded-Python download code, the reachability check and the embed folder swap cut out of run_setup.bat and run under cmd.exe against a local HttpListener (plan per URL and per client) and a compiled stub ping/curl; 21 `self.netres.*` rows read the real request order and counts (14 of Item 112, three of Item 116, two of Item 127 for the uv unpack, README REQ-009.22 and .23, two of Item 128, `self.netres.uv.partial` and `.uv.survivor`, README REQ-009.24 and .25) (real lane, gating)
  selfapps_venv_probe.ps1      Item 113, REQ-023: the real `:try_venv_fallback` block cut out of run_setup.bat and run under cmd.exe with a compiled stub Python (`-m venv` builds `.venv\Scripts\python.exe` as a copy of the stub, whose `-c "import sys"` exits with the code the scenario sets); four `self.venvprobe.*` rows: the probe command, a venv with no interpreter, a refusal (exit 1, 2, 255) and a crash (a negative exit code: missing DLL, access violation) must each end in the decline and never in `venv fallback ready` (real lane, gating)
  selfapps_runtime_modnotfound.ps1 Item 65 slice 1: a ModuleNotFoundError printed to stderr by a run that exits 0 is reported by name (real lane, gating); Item 124, REQ-018.13: `self.runtime.scan.skipped` (one program prints tracebacks for three names, a package nobody installed, a standard library module and a module file next to the script, and only the package is reported on the console, in the closing reminder and in the rows; the program also raises the classic `No module named` sentence for the standard library name by hand, because Python 3.15 in a frozen EXE words that real failure `Standard library module ... was not found`, which the scan never reads) and `self.runtime.scan.fastpath` (a second bootstrap of the same folder with `HP_TEST_FORCE_INTERACTIVE_PROBE=1` takes the cached-EXE fast path, its traceback is on the console after the launch line and nothing is reported, because no interpreter exists yet)
  selfapps_runtime_install.ps1 Item 65 slice 2: the consented install of a package a run asked for (yes installs, adds to requirements.txt for every dependency source, rebuilds with --hidden-import, one check run; no changes nothing; pyproject.toml left alone; a second run of the same folder keeps the line, Item 91); Item 124, REQ-018.19: a fifth bootstrap, `self.runtime.install.submodules`, of a program that loads `pytz` and `pytz.reference` by names it joins at run time, answered yes: the rebuilt EXE's check run must print `loaded pytz`, `loaded pytz.reference` and `submodule app done` with no `No module named`, and a control EXE built by hand with `--hidden-import=pytz` alone must load `pytz`, lack `pytz.reference` and report it missing, so the row is red when `--collect-submodules` is dropped and also when a newer PyInstaller makes the control hold the submodule (the fixture then needs another package) (real lane, gating)
  selfapps_runtime_install_edges.ps1 Item 99, REQ-018.14/.16/.20/.21/.22: the edges of that consented install. Gate rows cut the real `:runtime_install_offer` block out of run_setup.bat and run it under cmd.exe with a driver of stubs (asked once per bootstrap, a 30 second console read that defaults to N, not offered for a system Python, no provider or a Nuitka-built EXE, the package list); run rows are three real bootstraps (a package still missing after the install, an install that fails, a rebuild that fails through the HP_TEST_FORCE_RTI_REBUILD_FAIL hook); six `self.runtime.install.*` rows (contract-uv lane, gating)
  selfapps_choice_cancel.ps1   Item 105, REQ-005.10, REQ-008.11, REQ-018.15 and REQ-018.2: a timed question that is interrupted (choice.exe leaves errorlevel 0 for Ctrl+C or Ctrl+Break and 255 for an error) is a no, never a yes. Four gate rows cut the real `:cascade_consent_gate`, `:visa_subfolder_gate`, `:runtime_install_offer` and `:hidden_import_consent` blocks out of run_setup.bat and run each under cmd.exe with a stub for the console read that answers 1, 2, 0 and 255 in turn; only 1 may accept (contract-uv lane, gating; the three gates that read 0 as a yes got the second guard line, Item 105)
  selfapps_dep_merge_edges.ps1 Item 106, REQ-005.1.6, .12, .13 and .14: four edges of the dependency-list merge (Item 89) no row showed, each a real bootstrap of its own folder with no user program started (`HP_SKIP_ENTRY_SMOKE`, `HP_SKIP_EXE_SMOKERUN`): an install that fails records nothing, so the next run reports the same removal again; a PEP 723 header the user wrote is never removed from; a merge helper that cannot be written (`HP_TEST_FORCE_EMIT_FAIL=HP_DEP_MERGE`) and one that cannot write its output (`~requirements.merge.tmp` held open) each fall back to the highest ranked list with a warning and the run still ends ok; four `self.depmerge.*` rows (contract-uv lane, gating, 12-minute limit per bootstrap)
  selfapps_repair_cap.ps1      Item 106, REQ-018.7: the re-verification run inside the `--hidden-import` repair loop is ended after about 30 seconds although the program keeps printing, and nothing of the program is left running. One bootstrap (answer `HP_TEST_REPAIR_ANSWER=Y`) of a program that loads colorama by a runtime string and prints a flushed line every second for 100 seconds; a start ledger at an absolute path, the setup log and the process list under `dist` are judged; row `self.repair.cap` (contract-uv lane, gating, 15-minute limit)
  selfapps_optbuild_cap.ps1    Item 110 slice (a), REQ-018.36: the verification run of the optimized build (`:offer_optimized_build`) is ended after about 30 seconds although the program keeps printing, and nothing of it is left running. The real verification block is cut out of run_setup.bat and run under cmd.exe against a stand-in EXE (a `.cmd` that starts a holder program, the process-tree shape of a Nuitka onefile EXE); scenarios `cap` (a holder that prints for 100 seconds) and `exit` (a program that ends by itself); a ledger at an absolute path, the driver's own clock and the process list under `dist` are judged; row `self.optbuild.cap` (contract-uv lane, gating, 75-second limit for the long scenario, 60 for the other)
  selfapps_launch_cap.ps1      Item 124, REQ-018.6: the verification run of a new build is force-stopped only if the program printed nothing 30 seconds after it started, and never while it has printed something. Two default bootstraps of one-file programs: one that prints nothing for 75 seconds (the EXE the runner started must live 28 to 45 seconds, the console says exit -1 and TIMED OUT) and one that prints a prompt and is answered 46 seconds after it started through a standard input the script keeps (the EXE must live at least 44 seconds, the console says exit 0 and SUCCESS); the life of the EXE is read from the runner's own `[INFO] Process ID <n>.` line, not from the length of the bootstrap; rows `self.launch.cap.silent` and `.output` (contract-uv lane, gating, 15-minute limit per run)
  selfapps_tilde_files.ps1     Item 111, REQ-003.3, REQ-015.7 and REQ-015.8: one program in a folder named `~tilde_work`, bootstrapped twice by default. Working files and EXE are in that folder and nothing beside it or in the scripts' folder or the repository root; every file the briefing says to keep, the two git files and the EXE it names exist under a name without `~` (`_tilde_work.exe`); every `~` entry is deleted and the second run ends ok, runs the program and leaves the user's files as they were; rows `self.tilde.workfolder`, `.keepfiles`, `.deletable` (contract-uv lane, gating, 15-minute limit per run)
  selfapps_caveat_briefing.ps1 Item 111, REQ-016.6 and REQ-016.7: one default bootstrap of a program that exits with 3, so the EXE check fails and the caveat briefing prints; the command it shows, written to a `.cmd` file as printed and run from the program folder, runs the program (its line, exit 3), and the caveat sentences and the setup log's WARN line are read; rows `self.caveat.runline` and `.sentences` (contract-uv lane, gating)
  selfapps_args_hint.ps1       REQ-016.10: after a failed check run whose saved error holds `usage:` or `EOFError`, the caveat says how to pass launch arguments and quotes at most two of the program's lines; three real bootstraps; row `self.postflight.argshint` (contract-uv lane, gating)
  selfapps_visa_signals.ps1    Item 111, REQ-008.14: the real `:visa_subfolder_gate` block cut out of run_setup.bat and run under cmd.exe with closed standard input and a console-read stub that answers yes: `NOINPUT` alone and `HP_NONINTERACTIVE` alone must decline without reading the console, and a run with no signal (the control) must read it once with `/T 30 /D N`; rows `self.nivisa.signals.noinput`, `.nonint`, `.control` (the control also carries REQ-008.12: the question waits 30 seconds and defaults to No) (contract-uv lane, gating)
  selfapps_visa_present.ps1    Item 122, REQ-008.2: the real NI-VISA block (`:visa_wanted` to `:visa_done`) cut out of run_setup.bat and run under cmd.exe with closed standard input; its two `reg query` lines, the two download lines, the installer call and `:visa_subfolder_gate` are replaced by recording stubs that answer from the scenario. A driver that is already installed must log `[VISA] present` and go on with no download, no installer and no question (`NEED_VISA=1`, and `NEED_VISA=2` for an import only in a subfolder); the control (absent at the first look, present after the installer stub) must download once, install once and log install_success, so the first two cannot pass because the block never installs; rows `self.nivisa.present.noinstall`, `.subfolder`, `.control` (contract-uv lane, gating; the real installer is not run)
  selfapps_conda_evict.ps1     Item 122, REQ-020.5 and REQ-020.9: after the answer Y to the damaged-conda question the installation is deleted, a fresh Miniconda is installed in its place and the run continues; with no conda after that, the run ends with exit code 4 and says the fresh install failed. `:evict_and_rebuild` and `:select_conda_bat` cut out of run_setup.bat and run under cmd.exe (scenarios evict, control with `HP_TEST_SKIP_EVICT`, nofresh) plus one real offline bootstrap that must end with exit code 4 after the four log lines of the contract; rows `self.corrupt.conda.evict.install`, `.installfail` (contract-uv lane, gating; the real Miniconda installer is not run, the conda-full lane runs it on every bootstrap)
  selfapps_sysbuild_accept.ps1 Item 123, REQ-007.17 and REQ-007.20: one real bootstrap that answers Y to both system-Python questions. A private virtual environment made from the runner's python is the system Python (its `Scripts` folder first on `PATH`, so PyInstaller is installed into it and not into the runner's own interpreter), the other tiers fail by decree, `HP_CI_LANE` makes the elective offers after the build decline without waiting, every `HP_`/`PVW_`/`NOINPUT` variable of the runner is cleared, `PUBLIC` is an empty folder of its own (a Miniconda that an earlier scenario left in the runner's shared Public folder would be taken for the system Python, run 44708489835) and standard input is closed. `self.sysbuild.accept` requires the `PUBLIC` the bootstrapper recorded to be that folder, then, each once and in order, the lines of the tried tier, the REQ-014 consent, the private interpreter, the provider, the REQ-007 consent, the start of the build, `PyInstaller produced dist\<exe>`, the check run through the packaged EXE, none of the declined-path lines, the EXE under `Your standalone application is ready:`, the program's line in `~run.out.txt`, state `degraded_env` with exit code 0 and the EXE started on its own exiting 0 with the line; `self.sysbuild.wording` hands the same console to `tools/exe_wording.py console` and requires that it ran, found no violation and read at least 30 log lines, 6 about the build, 4 that name the EXE and 1 exempt (contract-uv lane, gating; the interpreter is a venv of the runner's python, so the row does not verify what is specific to a python.org installation: its folder layout, its registry entries and the `py` launcher)
  selfapps_stop_pause.ps1      Item 130, REQ-016.8: the window stays open at the end of a run, succeeded or failed, unless the CI marker, `NOINPUT` or `HP_NONINTERACTIVE` is set (the last two since Item 135). Every CI lane carries `HP_CI_LANE`, so no row ever reached a pause and the shall was read from the code. The script starts `run_setup.bat` for real with the marker removed, every `HP_`/`PVW_`/`NOINPUT` variable scrubbed and standard input held open, waits for `Press any key to continue` (then five seconds, then a key) at six ends of a run (the success end, `:die`, the usage stop, the REQ-011 dragged-file stop, the system-folder guard and `Workspace path invalid` reached through the UNC admin share `\\localhost\<drive>$`, skipped with a reason when the share is unreachable) and sets the marker in a seventh run that must show no prompt and end by itself (Item 135 adds the same six with only `NOINPUT` and with only `HP_NONINTERACTIVE`, rows `.noinput` and `.nonint`); nine `self.stoppause.*` rows (contract-uv lane, gating; `.req011`, `.sysdir` and `.unc` were red first, run 46057207700, and the marker row records a skipped run on the row itself); evidence file `tests/~stop_pause_evidence.txt`
  selfapps_picker_wait.ps1     Item 133, REQ-002.15 and REQ-002.22: the entry picker waits the full 30 seconds with nothing typed and then takes the alphabetical default. Every other picker row sets `HP_TEST_FORCE_PICKER` (2 seconds); this one bootstraps two programs (`a_app.py`, `b_app.py`) with every `HP_`/`PVW_`/`NOINPUT` variable of the runner removed, standard input left open and silent (method `console`: a hidden console window; method `pipe`: an open pipe; a bare `choice /T 5 /D 1` calibrates which one holds a timed question open, both recorded in the row) and measures from the console line `If you do nothing, the alphabetically-first file is used: a_app.py` to the setup log's `Picker entry selected: a_app.py`; `self.entry.picker.wait.control` (the test setting, about 2 seconds) and `self.entry.picker.wait` (no setting, 29 to 38 seconds, `wait 30s` in the prompt, the default taken) (contract-uv lane, gating, 15-minute limit; neither calibration holding the wait makes both rows red, never skipped)
  selfapps_typed_keys.ps1      README REQ-018.42 and .44 to .48: a key pressed while the program ran cannot answer a question that follows the run. The real `:run_postexec_checkpoint`, `:last_chance_offer`, `:offer_optimized_build`, `:runtime_install_offer` and `:hidden_import_consent` blocks cut out of run_setup.bat and run under cmd.exe in a hidden console of their own, into which `WriteConsoleInputW` types a stray answer before the question and the real one after it has waited six seconds, plus one run per question with redirected input; `self.typedkeys.control` (two bare `set /p` lines) shows typed keys reach a question, `.checkpoint`, `.window`, `.lastchance`, `.optbuild`, `.runtimeinstall`, `.repair` (contract-uv lane, gating, 15-minute limit)
  selfapps_uv_recipe.ps1       Item 134: the short Windows PowerShell recipes of `docs/lessons-uv-pyinstaller-recipe.md` (at most five command lines, uv, a throwaway environment, `pyinstaller --onefile`, no bootstrapper) are read out of the doc (`<!-- recipe: NAME -->` before a powershell fence) and run as written under Windows PowerShell 5.1 in a folder with a made-up PEP 723 program that writes `RAN.sentinel` first; seven `self.uvrecipe.*` rows: `shape` (the doc text alone: line count, uv first, no PVW, no header edit, no hard-coded version), `header` (a header range), `pin` (the same text on `==3.12` and `==3.13`, one EXE each under its pin), `reqtxt`, `runtime` (runtime.txt wins over a header range, REQ-004.3), `badruntime` (a runtime.txt with no version stops the recipe with a message that names it) and `short` (`uv run`, no `.venv` left); the five build rows (`header`, `pin`, `reqtxt`, `runtime`, `short`) each judge that the recipe ended with exit code 0 within its time limit (the harness ends `~recipe.ps1` with `exit $LASTEXITCODE`), the EXE exists, runs and exits 0, the program was never run by the recipe, the user files are unchanged and the interpreter is the one the input asked for, while `shape` reads the doc text only and `badruntime` requires a nonzero exit, no `.venv` and no build left behind (an EXE, `build` or `dist`); a work folder that cannot be cleared turns every build row red (contract-uv lane, gating, 75-minute limit; the first Windows run showed `uv` is not on the PATH of the window that ran the installer)
  selfapps_unused_pkg.ps1      Item 131, REQ-007.12: an installed library that the program does not import stays out of the EXE. One default bootstrap (contract-uv lane, gating, 15-minute limit per run) of a program that uses the standard library only (`importlib.util.find_spec` for `json` and for a name it joins at run time, so no static scan sees an import), in a folder whose `requirements.txt` names plotly (a curated package, installed by the run): PyInstaller's own archive viewer (`-l -r -b`) lists at least 40 entries, a `json` entry and no line that names plotly, the setup log has no `Pre-build collect-submodules:` line with `--collect-submodules=plotly`, and the EXE the row starts prints `UNUSED_APP_RAN frozen=True items=[1, 2]` and `UNUSED_PROBE stdlib=True unused=False`; the control, the same program built by hand with `--collect-submodules=plotly` in the interpreter the console names, must list plotly at least 100 times and print `unused=True`, so a listing that cannot see the package is a red row and not a green one; row `self.collect.unused`
  selfapps_warnfix_pypi_name.ps1 REQ-005.9: under uv the warnfix repair installs cv2 as opencv-python, not the conda-forge name opencv (found by the real-world program ascii_art_opencv, Item 136). One default bootstrap with the old pin opencv-python==4.3.0.36; row `self.warnfix.pypi_name` (contract-uv lane, gating)
  selfapps_honest_wording.ps1  Item 68: dependency-source warning, stale-EXE rebuild notice, pipreqs diff placeholder (real lane, gating)
  selfapps_pep723_uverr.ps1    Item 73: a failed PEP 723 write-back logs uv's reason (real lane, gating; HP_TEST_PEP723_UV_ERR hook)
  selfapps_lastchance.ps1      Item 82: the last-chance offer after a failed uv run (W worked / R rerun with Python / C Miniconda / N not sure; real lane gating) and the conda-tier window question (silent-timeout, cascade and window scenarios on the uv lane, non-gating); the field feedback of 2026-12-03 added `self.lastchance.choices` (README REQ-018.23: the seven lines of the offer appear exactly once, in order, directly one after the other, and say what each choice does); the decision of 2026-12-17 added `self.lastchance.rerun` (README REQ-018.41) and made `self.lastchance.worked` check the plain ending (REQ-018.40)
  selfapps_postexec_checkpoint.ps1 Slice 2b-C and Item 94a: the post-execution checkpoint's accept and decline rows and the risk sentence (`self.checkpoint.accept`, `.decline`, `.risk`); the field feedback of 2026-12-03 added `self.checkpoint.reason` (README REQ-018.8: the heading, the reason line that opens with `As an extra diagnostic check,` and the risk sentence appear exactly once each, in order, directly one after the other); real and conda-full lanes, gating
  selfapps_provider_memory.ps1 Item 66: the provider memory file `~provider.state.json` and the `PVW_PROVIDER=conda` switch (no-switch, invalid value, Miniconda gone, unreadable file and cached-EXE rows on the real lane, gating; forced, remember and forced-stop rows on the uv lane, non-gating because of the Miniconda download)
  selfapps_runtests_contract.ps1 Item 84: runs a copy of run_tests.bat against stub scripts (a red harness still runs the self-tests, an unwritten or unremovable summary fails the run; six rows, every lane, gating)
  selfapps_realapp_pandas_excel.ps1 Item 75: a multi-file pandas + Excel app run three times in one folder (first run, unchanged re-run, requirements.txt edit); five `self.realapp.*` rows (real lane, gating); found Item 88
  selfapps_pyvisa_subfolder.ps1 Item 78 slice 2: NI-VISA install asks before running when the import is only in a subfolder (real and conda-full lanes, gating); Item 122 added a fifth row, `self.nivisa.pyvisa.installed` (REQ-008.15): the pip freeze of the declined run and of the accepted run must both list `pyvisa`, whichever way the question was answered; Item 124 added two rows for the scan itself (REQ-008.5 and REQ-008.6, each one more real bootstrap with `HP_SKIP_NIVISA=1` and the program not started): `self.nivisa.scan.skips` (an import three folders down is the only file named, and a `~` file, a `~` folder and a dot folder that each hold an import are skipped; the scanner prints a `~` as an underscore, the judge looks for that form) and `self.nivisa.scan.lookalike` (`pyvista`, `vision` and `pyviscoelastic` are no imports of `pyvisa` or `visa`: nothing named, `No pyvisa/visa imports detected.`)
  selfapps_toml_uvcorpus.ps1   Item 79: the dependencies real `uv add --script` writes (bound, extra, two markers) are read back by pep723_extract.py exactly as tomllib reads them (uv lane, non-gating: needs the network; helper tests/toml_oracle_check.py)
  selfapps_isolation.ps1       REQ-010/REQ-011 behavioral tests (unconditional, HP_CI_SKIP_ENV=1)
  selfapps_pvw_builder.ps1     Item 71: PVW_BUILDER override (invalid/pyinstaller/nuitka/both; deterministic scenarios gate, real-Nuitka ones are uv lane)
  selfapps_dep_merge_later.ps1 Item 89: what a LATER run does with the dependency lists (delete, add, pin edit, header edit, a package pyproject.toml still lists, an unchanged run); eight `self.depmerge.later.*` rows (real lane, gating; needs the uv header write-back)
  selfapps_nuitka_cachesafety.ps1 Item 72 follow-up (closed, flag NOT adopted): row self.nuitka.cachesafety measures what a static Nuitka unpack folder would break (warm and cold concurrent launches, overlap, kill mid-unpack, update while the old build runs) and records adoptable; uv lane, non-gating
  selfapps_example_apps.ps1    Item 74: three curated example apps from fixtures/examples (stdlib only, two files with a sibling import, a tkinter window that closes itself) run through the bootstrapper with no skip hook (real lane, gating)
  expected_rows/<lane>.txt     Item 98: the row ids each selftest lane must write before run_tests.bat (one file per matrix lane, sorted; the selftest-gate job checks them)
  expected_rows_post/<lane>.txt Item 104: the same for the file run_tests.bat leaves behind (harness `batch.*`, `self.stub.*`, the selftest and selftests rows; checked against the `post_harness_rows-selftest-*` artifact)
  selfapps_realworld_programs.ps1 Item 136: programs from outside the repo (pyjokes as a downloaded repository, Python-World mini projects with old pins and data files, geekcomputers beginner scripts, a forum-style progress bar, a Notepad cp1252 file) run through the bootstrapper with no skip hook; rows `self.realworld.*` (contract-uv lane, gating)
  fixtures/realworld/          Item 136: the vendored real-world programs; SOURCES.md names each source, commit and license, licenses/ holds the source licenses
  fixtures/examples/           Item 74: the curated example apps a person can drop next to run_setup.bat (README.txt inside); CI scenarios read these files, nothing generates them inline
  selfapps_unlaunchable_exe.ps1 Item 87: a dist\<env>.exe that Windows cannot start (text-file stub) ends the EXE verification run and the fail-fast probe instead of hanging them (real lane, gating, 15-minute watchdog per run; HP_TEST_CORRUPT_BUILT_EXE hook)
  selfapps_embed_version.ps1   REQ-009 Tier 5: the embed tier honors the Python version a program asks for (runtime.txt 3.12 is swapped in and is what the program runs under; 3.9 runs under the table floor with a WARN; 3.99 runs under the newest minor with a WARN; a pyproject.toml `>=3.11,<3.13` gets 3.12, the newest minor the range allows; a fifth run with a decoy Miniconda in the process `PUBLIC` proves every run gets its own `PUBLIC` and never reaches the runner's (Item 120); five full builds, real lane, gating, 30-minute watchdog per run)
  selfapps_launch_ledger.ps1, selfapps_dep_source_matrix.ps1, selfapps_skiphooks_single.ps1, selfapps_log_rotate.ps1,
  selfapps_unicode_path.ps1, selfapps_unc.ps1, selfapps_noflag_default.ps1, selfapps_longpath_near.ps1   The gap-map scripts
                               (T1, T2, T7, T8, T9, T12; plan and row list in docs/plan-test-suite-gaps.md; real lane, gating)
  selfapps_offers_noninteractive.ps1 Item 94b, REQ-018.9: with NOINPUT, HP_NONINTERACTIVE or HP_CI_LANE set (the others scrubbed) and standard input closed, the checkpoint, optimized-build, runtime-install and last-chance offers each reach their heading, show no prompt text and log the decline without waiting; a control run with no signal must show the prompts, so the signal rows cannot pass on prompts that never appear (real lane, gating, 600-second limit per run)
  selfapps_hint_norerun.ps1    Item 96, REQ-018 (goal tag only; the consent for the repair loop's starts is `selfapps_repair_consent.ps1`, Item 97) and REQ-007: a failed EXE verification run is explained from the text it already printed; every start of the program (a ledger at an absolute path) is accounted for by the setup log, `starts <= announced + rebuilds`; a plain failure and a --hidden-import repair followed by a second failure (real and conda-full lanes, gating, 15-minute limit per run); the field feedback of 2026-12-03 added `self.hint.runtime_mismatch` (README REQ-007.9: the closing note of a failed EXE run is exactly two `[HINT][RUNTIME_MISMATCH]` lines, in the console and in the setup log, and they say an EXE and the interpreter often behave differently)
  selfapps_repair_consent.ps1  Item 97, REQ-018.1, REQ-018.2 and REQ-005.13: the --hidden-import repair loop asks before it starts the program again (one question, default No after 30 seconds; a non-interactive run declines without reading the console; HP_PVW_KNOWN_IDEMPOTENT allows without a question; HP_TEST_REPAIR_ANSWER answers for CI scenarios that exercise the repair itself). Seven gate rows run the real `:hidden_import_consent` block cut out of run_setup.bat under cmd.exe, and two default bootstraps of one failing program count its starts (declined: exactly one; accepted: the repair follows the logged consent); Item 129 added `self.repair.args` (REQ-026.1, REQ-018.2): `run_setup.bat app.py --input "data file.csv"` must reach every start of the loop, the one after the rebuild included, and the repaired EXE must pass its check (real lane, gating, 15-minute limit per bootstrap)
  selfapps_workdir.ps1         Item 101, REQ-003.6: every start of the user's program (the verification run, the cached EXE, the interpreter run, the `--hidden-import` repair loop, the optimized build's verification run) has the folder that holds the entry file as its working folder; a ledger at an absolute path records the working folder, who started the program and whether a data file next to the .py opens by its relative name; five `self.workdir.*` rows (conda-full lane, gating, 15-minute limit per bootstrap; repair and optbuild were red until the two `pushd dist` lines were removed)
  selfapps_skiphooks_single.ps1 (continued) Item 99 added two rows: `self.launch.warning.throwaway` (REQ-018.5, a build and a rebuild after a source change are each verified by one run of the EXE after the throwaway-check warning, none on a cached-EXE repeat) and `self.skiphooks.exe_only.panel` (REQ-012.5, the post-flight panel of a skipped EXE run notes the skip and shows no unverified caveat)
  dynamic_tests.py             Python-side entry detection and version precedence tests
  judge_support.py             Item 122: the helpers the unit tests of the cut-out scripts share (text cutting, `mutate()` with an exactly-once anchor, builders of synthetic ledgers, the strict pwsh driver that runs a script's judging functions alone, `step_block()` for a workflow step); not a test file, `tests/test_judge_support.py` tests it, and the older tests of that family still carry their own copies
  exe_wording_exempt.txt       Item 123, REQ-007.20: the exact text of each console message of run_setup.bat that says build, package, bundle or verify about something other than the EXE (usage, environment, interpreter, provider, embed, exit_code, program, diagnostic, prompt), one entry under a category that says why; 33 entries, and `tests/test_exe_wording.py` fails when the list grows past that number, holds an entry no message reads or one a message no longer needs
  demo_doc_baseline.txt        Item 132: the console messages of run_setup.bat that docs/demo-bootstrapper-output.md does not quote yet, one normalized text per line under a `#` header; `tests/test_demo_doc_ratchet.py` fails on a message that is neither quoted there nor listed here, on a listed message the doc quotes now or that no line prints any more, and when the entry count differs from its cap (`BASELINE_ENTRIES`, the number of lines in the file), so the list only shrinks
  test_*.py                    Python unit tests (14 files, see Testing section)

tools/
  apply_patch.py               Unified/legacy diff parser and applier (used by inline_model_fix)
  find_entry.py                REQ-002 entry-point selector (canonical source for HP_FIND_ENTRY)
  pipreqs_precheck.py          Item 63 pre-check/UTF-8 staging for pipreqs (canonical source for HP_PIPREQS_PRECHECK)
  check_delimiters.py          Bracket/quote balance validator (.bat/.ps1/.py/.yml/.json)
  check_crlf.py                 CRLF byte-uniformity checker/fixer for .bat/.cmd files (--fix mode)
  req_trace_table.py           Which numbered README shalls a row tag names (report only; docs/plan-test-suite-gaps.md keeps a dated copy)
  check_expected_rows.py       Items 98 and 104: fails the aggregate gate when a row listed in tests/expected_rows/<lane>.txt (`--stage pre`) or tests/expected_rows_post/<lane>.txt (`--stage post`) was never written (`check`), writes those lists from green runs (`generate`)
  req_coverage.py              Pass/fail per requirement from the NDJSON `req` field (req_coverage.json on the diagnostics site; a comma list credits each id)
  exe_wording.py               Item 123, REQ-007.20: reads every console message of run_setup.bat (a `call :log` text, a tagged call, consecutive `echo` lines, an inline `if ... echo`, both branches of a one-line if/else, a `set /p` or `choice /M` prompt; not the commands of a one-line group that a redirect of standard output or a pipe follows, which write to it; `2>nul` or `< file` alone leaves a message on the console) and fails each one that says build, rebuild, the verb package (`package your app`, `package up`; the noun of the dependency messages stays quiet), packaging, bundle, smoke or verify without naming the EXE or a tool (EXE, executable, PyInstaller, Nuitka, standalone), unless its exact text is in tests/exe_wording_exempt.txt; `check` for the file, `list` for what it read, `console` for the timestamped lines of a real run (one JSON line, exit 0 or 1)
  audit_console_messages.py    Item 132: reads every console message of run_setup.bat (`extract_records` gives each one as a `Record`, a `(line, text)` pair with a `.kind` of `log`, `tagged`, `echo` or `prompt`: a line reader takes an `echo` that starts a line (one that holds a redirect or an unescaped command separator goes to `messages()` on its own, which knows that `echo text 2>nul` still prints, `echo text > f.txt` does not and `echo a & echo b` is two messages) and the first `call :log "..."` of a line (the text runs to the closing double quote, so an apostrophe is part of it), and `tools/exe_wording.py`'s `messages()` adds the inline `if ... echo`, either branch of a one-line if/else, a tagged call such as `call :die "[ERROR] ..."` (kind `tagged`), a `set /p` or `choice /M` prompt and a second log call on one line; a caret escape is decoded once and the same text of two kinds on one line is two records; then `normalize`, `is_covered`, `classify`: not found, test-only, log-only `[DEBUG]`/`[TRACE]`/`[INSTALL]` for a message of kind `log` only, never for a direct `echo`, a prompt or a tagged call) and says which ones docs/demo-bootstrapper-output.md does not quote; the command line is a by-hand report, and `tests/test_demo_doc_ratchet.py` imports the functions, so a change to them or to `tools/exe_wording.py`'s `messages()` is a change to CI
  check_workflows_yaml.py      YAML syntax validation via PyYAML
  inline_model_fix.py          AI quick-fix orchestrator (OpenAI Responses API -- CI use only)
  sanitize_iterate_payload.py  NDJSON redaction, deduplication, truncation
  iterate_gate.ps1             Iterate gate decision logic
  ps-compileall.ps1            PowerShell syntax checker
  run_prechecks.ps1            Pre-execution validation
  diag/
    publish_index.py           GitHub Pages diagnostics site publisher
    ndjson_fail_list.py        Failing test extractor (builds model context)
    ndjson_fail_list.ps1       Legacy fail list extractor

docs/
  agent-interconnect.md        Cross-component dependency map (loaded via @ import)
  agent-lessons-learned.md     Standalone hazards/rules/quirks/procedures (loaded via @ import)
  agent-ndjson.md              NDJSON row registry by lane (NOT auto-loaded)
  agent-closed-backlog.md      Full historical record of completed work (NOT auto-loaded)
  agent-cold-storage.md        Shelved ideas gated on a trigger (NOT auto-loaded)
  agent-scratchlog.md          Internal working notes, freely prunable (NOT auto-loaded)
  open-questions.md            Unresolved maintainer-decision items (NOT auto-loaded)
  lessons-uv-pyinstaller-recipe.md  Item 134: human-readable recipes (5 lines of PowerShell each) that build a one-file EXE from a PEP 723 script with uv, plus their limits against the bootstrapper; not in the README on purpose; proven by tests/selfapps_uv_recipe.ps1 (NOT auto-loaded)

.github/workflows/
  batch-check.yml              Main CI pipeline (3-lane Windows matrix, ~40 KB)
  codeql.yml                   CodeQL security analysis
  workflow-lint.yml            YAML/workflow lint (actionlint + PyYAML)
  pr-automerge.yml             Auto-merge handler for all non-draft same-repo PRs (blocks on 'no-automerge' label)

tools/ (continued)
  poll_public_diag.ps1         Diagnostics polling helper (moved from scripts/)
```

---

## Development Branch

Always develop on the branch specified in the session's system instructions or PR context.
Push with:
```
git push -u origin <branch-name>
```

---

## Mandatory Sanity Checks

Run `tools/run_sanity_sweep.sh [extra-file ...]` before every commit -- compileall, pyflakes,
`check_delimiters.py .` (whole repo), `check_crlf.py`, yamllint, actionlint, an ASCII sweep,
`git diff --stat`, a PowerShell AST parse of every `tests/`/`tools/` `.ps1` file, and
`pytest tests/test_*.py`, with a clear per-check pass/fail summary. Extra args extend the ASCII
sweep's default file list (illustrative, not exhaustive -- add whatever the current change
touches). README.md-only changes still run it as a baseline (catches an accidental non-doc
diff). It does not auto-install missing tools (`pwsh`/`actionlint`/`yamllint`/`pyflakes`) --
see AGENTS.md's "Style and robustness" section for install steps, and its "Recurring tooling"
section for what the sweep does and does not do. The script itself is the single source of
truth for exactly what runs; do not hand-copy its steps elsewhere.

---

## Key Conventions

Full rules in **AGENTS.md**. The most critical:

| Rule | Why it matters |
|------|---------------|
| ASCII only -- no emojis, curly quotes, em-dashes | Batch/cmd parsing breaks on non-ASCII |
| `.bat/.cmd` use CRLF (byte-uniform, `-text`); `.ps1` uses CRLF (normalized `eol=crlf`); everything else LF | Controlled by `.gitattributes` -- do NOT edit manually. `.bat/.cmd` are enforced by `tools/check_crlf.py` (sanity sweep + gating CI), not by git normalization -- see `docs/agent-lessons-learned.md`'s ".bat files: -text, not eol=crlf" entry |
| `--override-channels -c conda-forge` on all installs | Prevents defaults channel contamination |
| Tilde-prefix temp files (`~setup.log`, etc.) | Easy to gitignore; survive crashes |
| Avoid `EnableDelayedExpansion`; if needed, wrap tightly | Parent shells with `/V:ON` cause collisions |
| `call "%CONDA_BAT%" ...` for all conda invocations | Keeps parent batch running after conda |
| No PSGallery downloads in CI | Proxy blocks it; use syntax-only validation |
| Tag non-obvious constraints: `# derived requirement: <why>` | Prevents future regression on subtle fixes |
| Never use `$IsWindows` in a `.ps1` file -- use `[System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT` | `$IsWindows` is undefined (reads `$null`/falsy) under Windows PowerShell 5.1, silently skipping real Windows execution -- fixed one file at a time across 4+ PRs before `tools/check_delimiters.py` (run repo-wide by the sanity sweep's "DELIMITER CHECK" step) started catching it mechanically; see `docs/agent-lessons-learned.md` |

---

## run_setup.bat Rules

This is the deliverable. Treat changes carefully.

1. **Self-contained**: no committed helper files; all helpers are base64-encoded inside
   the batch file under `:define_helper_payloads`. To refresh a helper with a canonical
   `tools/` source, use `python tools/sync_payload.py HP_VARNAME tools/the_file.py` -- do not
   hand-roll the encode/splice/write sequence (see docs/agent-lessons-learned.md's "Embedded
   Helper Update Workflow" and the near-miss that motivated automating it).

   Current embedded payloads (in addition to legacy `HP_FAST_CHECK`):

   | Payload | Decodes to | Purpose | Canonical source |
   |---------|-----------|---------|-------------------|
   | `HP_DEP_CHECK` | `~dep_check.py` | Compares pipreqs output against `~environment.lock.txt`; exits 0 (skip) or 1 (install needed) | `tools/dep_check.py` |
   | `HP_ENV_STATE` | `~env_state.py` | Reads/writes `~env.state.json` to cache conda env validity across runs | `tools/env_state.py` |
   | `HP_PYPROJ_DEPS` | `~pyproj_deps.py` | Parses `pyproject.toml` `[project].dependencies`, one dep/line; exit 0/1/2 = ok/not-found/malformed TOML; feeds the layered dep resolution block | `tools/pyproj_deps.py` |
   | `HP_PREP_REQUIREMENTS` | `~prep_requirements.py` | Applies REQ-005.8 heuristic dep-augmentation rules; strips pip extras (`[excel]`) before name lookup | `tools/prep_requirements.py` |
   | `HP_COLLECT_SUBMODULES` | `~collect_submodules.py` | Pre-build `--collect-submodules=PKG` flags for curated dynamic-import packages (sklearn/matplotlib/scipy/plotly), double-gated on used-by-source AND installed-in-interpreter so a fat global env never bloats a lean app's EXE | `tools/collect_submodules.py` |
   | `HP_HIDDEN_IMPORT_SCAN` | `~hidden_import_scan.py` | Slice 2 `--hidden-import` auto-recovery target selection for `:hidden_import_recover`; strict `ModuleNotFoundError` + installed-in-build-interpreter gate (a typo or `ImportError: cannot import name` costs zero rebuilds); capped at 3 rebuilds | `tools/hidden_import_scan.py` |
   | `HP_DLL_PCT_SANITIZE` | `~dll_pct_sanitize.ps1` | Strips `%`/`^` from env var values for `:log`'s UNQUOTED-echo safety in the native-DLL bundling loop; emitted as a real `.ps1` (invoked via `-File`) so cmd.exe's own tokenizer never parses its body -- see `docs/agent-lessons-learned.md`'s ":log echoes UNQUOTED" entry for why the earlier inline `-Command` version needed three separate fixes | `tools/dll_pct_sanitize.ps1` |
   | `HP_MIGRATE_GITATTRIBUTES` | `~migrate_gitattributes.ps1` | Item 60: replaces a pre-existing `.gitattributes`' stale `*.bat eol=crlf`/`*.cmd eol=crlf` lines with `-text`, in place, EXACT-line-match only so unrelated/user-hand-edited content is never touched; called unconditionally from `:merge_git_config` regardless of whether the append block ran or was skipped | `tools/migrate_gitattributes.ps1` |
   | `HP_PIPREQS_PRECHECK` | `~pipreqs_precheck.py` | Item 63: reads every `.py` before pipreqs does (declared/detected encoding, then `ast.parse`); exit 0 = all clean UTF-8, scan in place; exit 10 = write a UTF-8 copy of the tree (re-encoded files, empty stubs for unreadable ones so their module names stay local) for pipreqs to scan; writes `~pipreqs_precheck.txt` (one INFO line per file capped at 100, a `[WARN]` per file left out capped at 25); every name it prints is stripped to a safe ASCII alphabet because the batch echoes it; run via `%HP_PY%` from `:pipreqs_precheck` | `tools/pipreqs_precheck.py` |
   | `HP_PREFLIGHT_CHECK` | `~preflight_check.py` | Item 83: the REQ-021 pre-flight syntax check; compiles the entry in memory with the interpreter's own parser, so it writes no `.pyc` and cannot fail on a read-only or file-shaped `__pycache__` (the old `py_compile` call did both); exit 0 valid, 1 syntax error with the interpreter's own message on stderr, anything else means it could not decide and the run continues with a `[WARN]`; run via `%HP_PY%` from `:preflight_compile` | `tools/preflight_check.py` |
   | `HP_PEP723_EXTRACT` | `~pep723_extract.py` | Item 62: extracts the `dependencies` of a PEP 723 `# /// script` block, one per line; accepts the shapes real tools write (CRLF, any `#` spacing, quote style, trailing commas, one-line or multi-line arrays), decodes TOML escapes in double-quoted items, and rejects an array with no closing bracket; a nonzero result leaves no output file (the batch subroutine deletes it); exit 0/1/3 = written/nothing usable/internal error, with a one-line reason on stdout for the setup log; run via `%HP_PY%` from `:extract_pep723_requirements` | `tools/pep723_extract.py` |
   | `HP_RUNTIME_MODULE_SCAN` | `~runtime_module_scan.py` | Item 65 slice 1: reads the stderr of a run that just finished and prints, one per line, each module it names as missing (`No module named 'X'`, top-level name) that the interpreter does not have; skips stdlib names, modules found next to the script, and anything that is not a plain identifier (the batch echoes the names unquoted); exit 0 always except 3 for an internal error; run via `%HP_PY%` from `:scan_runtime_missing_module`; slice 2 adds `--packages` (module to package, conda gets `opencv` for `cv2`) and `--append` (adds to `requirements.txt` unless already declared) for `:runtime_install_offer`, about 354 characters of room left | `tools/runtime_module_scan.py` |
   | `HP_LAST_ERROR_LINE` | `~last_error_line.py` | Item 82 slice 1: writes the last non-blank line of a failed run's stderr to a file, two spaces in front, printable ASCII kept literally (`<`, `>`, `&`, `|`, `%`, `^` included, everything else becomes `?`, cut at 200 characters), so the last-chance offer can show it with `type`; exit 0 written, 1 nothing to show, 3 internal error; run via `%HP_PY%` from `:lc_last_line` | `tools/last_error_line.py` |
   | `HP_DEP_MERGE` | `~dep_merge.py` | Item 89: merges the dependency lists of requirements.txt, pyproject.toml and a PEP 723 header (a cold run is a union, a later run keeps the user's changes since the `~dep_base.*.txt` records, the rank header > pyproject > requirements.txt settles a conflict about one package); writes the merged `requirements.txt`, `~dep_merge.report.txt`, `~dep_merge.removed.txt` and `~dep_merge.changed.txt`; exit 0 merged / 1 nothing to merge / 3 internal error (the batch then keeps the highest ranked list alone and warns); run via `%HP_PY%` from `:dep_merge_inputs`, about 560 characters of room left | `tools/dep_merge.py` |

   Each payload's canonical `tools/` source has a `PayloadSync` unit test asserting
   byte-equality between the embedded base64 and the source file (see the Testing section
   below for which test file covers which payload).

2. **Delimiter-check after every edit**:
   ```bash
   python tools/check_delimiters.py run_setup.bat
   ```

3. **Three code paths exist** (cache / real / conda-full lanes) -- test all three after
   significant changes by checking CI results across all lanes.

4. **Bootstrap status contract**: every run writes `~bootstrap.status.json`:
   ```json
   {"state":"ok|no_python_files|error","exitCode":0,"pyFiles":0}
   ```
   CI harnesses and `tests/selftest.ps1` read this. See README.md for full contract.

5. **A console message about the build names the EXE or the tool** (README REQ-007.20, Item 123): `call :log`, `echo` and prompt
   text that says build, rebuild, package, bundle, smoke or verify also says EXE, executable, PyInstaller, Nuitka or standalone, or its
   exact text is listed in `tests/exe_wording_exempt.txt` (a cap `tests/test_exe_wording.py` holds); `python tools/exe_wording.py check`
   names the line. Reword by inserting or appending, so a substring an existing test pins stays.

---

## CI Overview

Three test lanes run in parallel on Windows Server runners:

| Lane | Purpose | Gated? |
|------|---------|--------|
| `cache` | Reuses cached Miniconda | No (continue-on-error) |
| `real` | Fresh Miniconda download (authoritative) | Yes |
| `conda-full` | Forces conda-only, no venv/system fallbacks | Yes |

The `real` and `conda-full` lanes gate PR merges. `cache` is informational.

Key outputs: `tests/~test-results.ndjson` (machine-readable), `~bootstrap.status.json`,
`bootstrap.log`, `~setup.log`.

**Auto-patcher**: only `tools/inline_model_fix.py` via the "Model quick-fix (inline)" job
in `batch-check.yml`. No other agent or job may commit auto-fixes. See AGENTS.md.

**Diagnostics site**: https://mixmansoundude.github.io/Python_vs_Windows/

### CI Pipeline Architecture (key facts for debugging)

**CI job step ordering (within each lane job):**
1. Selfapps scripts run (each appends rows to both NDJSON files).
2. Artifacts are uploaded (NDJSON snapshot of selfapps rows).
3. "Verdict from NDJSON" CI step reads pre-harness selfapps rows (has_failures verdict).
4. Dynamic tests run.
5. `run_tests.bat` runs `tests/harness.ps1` (reads and deletes `tests/~test-results.ndjson`,
   writes harness static check rows back to the same file).
6. `tests/selftest.ps1` runs the bootstrapper self-tests (empty repo + stub).

**selftest.ps1 vs selftests.ps1:**
- `selftest.ps1` -- runs run_setup.bat on a real (empty) app directory, validates
  `~bootstrap.status.json` was written, exercises the stub fast-path and dep-check flows.
- `selftests.ps1` -- replays a captured bootstrap log and validates console message
  patterns (does NOT re-run run_setup.bat). Different scope; name similarity is a trap.

**HP_CI_SKIP_ENV=1 mode:**
- Causes run_setup.bat to skip conda env creation entirely and use system Python.
- The `:ci_skip_entry` subroutine (lines ~1090-1196) handles this path.
- Only `selfapps_isolation.ps1` exercises this path directly.
- Exit code from this path is 0 on success (`:after_env_skip` calls `:write_status ok 0`
  then `exit /b 0`). The known "exit 255" artifact in `selfapps_single.ps1` referred to
  PowerShell `$LASTEXITCODE` drift, not the batch exit code itself.

See `@docs/agent-ndjson.md` for the complete NDJSON row registry by lane.
See `@docs/agent-interconnect.md` for the uv-first provider interconnectedness map.

---

## Testing

### Python unit tests (cross-platform, run locally)
```bash
python -m pytest tests/test_*.py -v
```

Test files and what they cover:

| File | Covers |
|------|--------|
| `test_apply_patch.py` | Unified/legacy diff parsing and application |
| `test_entry_selection.py` | Entry file precedence (main > app > run > cli > __main__) |
| `test_find_entry.py` | find_entry.py selection matrix: substantive `__main__` detection, alphabetical fallback (REQ-002), test modules (`test_X.py`/`X_test.py` that import unittest or pytest) skipped by rules 3 and 4 unless every file is one (REQ-002.27/.28, Item 125: name AND import, `test_scope.py` without a framework stays a candidate; the four `self.entry.testmodule.*` rows are pinned by `FindEntryTestModuleRows`), HP_FIND_ENTRY base64 sync |
| `test_entry_single.py` | Single Python file bootstrap (Windows only, skipped on Linux) |
| `test_inline_model_fix_decision.py` | Model quick-fix decision logic |
| `test_ndjson_fail_list.py` | Fail list extraction from NDJSON artifacts |
| `test_poll_public_diag_logging.py` | Diagnostics polling and logging |
| `test_ps_colon_scan.py` | PowerShell scoped variable detection ($var:) |
| `test_check_delimiters_import.py` | Delimiter checker import guard |
| `test_check_crlf.py` | CRLF byte-uniformity checker/fixer (detection, safe-write --fix, CLI check/fix modes) |
| `test_fast_check_pattern.py` | HP_FAST_CHECK infra-dir exclusion regex ($infraPattern) |
| `test_heuristics.py` | Heuristic dep-augmentation rules (REQ-005: all 6 rules, extras syntax, capitalization, kill-switch, idempotency) |
| `test_parse_warn.py` | PyInstaller warn-file translation table (REQ-007: 5.x and 6.x formats, all TRANSLATIONS entries) |
| `test_publish_index_regex.py` | Regex patterns in diagnostics publisher |
| `test_sanitize_iterate_payload.py` | NDJSON redaction and deduplication |
| `test_collect_submodules.py` | `--collect-submodules` double-gate (used AND installed), adversarial import-scan cases, AST-failure regex fallback, HP_COLLECT_SUBMODULES payload sync |
| `test_hidden_import_scan.py` | `--hidden-import` auto-recovery strictness (ModuleNotFoundError + installed only), typo/ImportError/circular-import non-triggers, tried-list loop guard, HP_HIDDEN_IMPORT_SCAN payload sync |
| `test_check_ndjson_registry.py` | NDJSON registry cross-check: brace expansion, all four code emission patterns, log-file parsing, pass/fail end-to-end paths |
| `test_migrate_gitattributes.py` | Item 60: exact-match-only `.gitattributes` migration (fresh, idempotent, missing-file, asymmetric, already-fixed, near-miss-partial-text cases), HP_MIGRATE_GITATTRIBUTES payload sync |
| `test_pipreqs_precheck.py` | Item 63: pipreqs pre-check (U+201D file ok as UTF-8, declared-cp1252 re-encoded, no-cookie cp1252 and unparseable left out, BOM, ignore folders, staged tree contents, exit codes 0/10/3, report hygiene and caps, `--encoding utf-8` on every pipreqs invocation, HP_PIPREQS_PRECHECK payload sync) |
| `test_preflight_check.py` | Item 83: in-memory syntax check (valid file exits 0 and writes nothing, a FILE named `__pycache__` changes nothing, syntax/indentation/tab/null-byte errors and a wrong declared encoding exit 1 with the interpreter's wording, exit 3 when it cannot decide, user code never runs), REQ-021.7 `NotUtf8` (bytes that are not UTF-8 with no coding line, e.g. Notepad ANSI cp1252 or UTF-16, even only in a comment, exit 4 with a plain ASCII report that names the line and says to resave as UTF-8, never "syntax error"; from #566's notepad_ansi), `:preflight_compile` call-site wiring (no `py_compile`, only exit 1 reports a syntax error, exit 4 goes to the `:preflight_not_utf8` label that shows the helper's report and stops), Python 3.9 grammar guard, HP_PREFLIGHT_CHECK payload sync |
| `test_pep723_extract.py` | Item 62: PEP 723 dependency extraction (the layout `uv add --script` writes in LF and CRLF, hand-written layouts, one-line arrays, quote styles, comments, BOM, fence whitespace, tool-table and malformed negatives), Python 3.9 grammar guard, HP_PEP723_EXTRACT payload sync |
| `test_runtime_module_scan.py` | Item 65 slice 1: runtime missing-module scan (top-level name from a traceback, submodule, repeats, ImportError wording, cap; installed/on-path/stdlib/non-identifier names not reported; local module next to the helper; CLI exit codes; the three batch call sites and the reminder order; Python 3.9 grammar guard; HP_RUNTIME_MODULE_SCAN payload sync); slice 2: `--packages`/`--append` modes, name table equal to warnfix's, requirements editing, batch call sites of the offer |
| `test_last_error_line.py` | Item 82 slice 1: last-error-line helper (last non-blank line, CRLF and blank-tail handling, every shell operator kept, controls and non-ASCII become `?`, 200-character cut, tail-only read, exit codes 0/1/3, Python 3.9 grammar guard) and the batch wiring of `:last_chance_offer` (call site and order, each not-offered reason, gate order, prompt text before the gate, W/C/N resolution, error line shown with `type` and never through `:log`, input capture sites, per-attempt reset, reworded `RUNTIME_MISMATCH` hint, HP_LAST_ERROR_LINE payload sync) |
| `test_window_confirm.py` | Item 82 slice 2: the kill marker is cleared before the runner launches and read only from the file (never from the exit code), the window question's conditions and gate order, only an explicit yes records `user_confirmed`, the automated branch asks nothing; Item 124 (REQ-018.30): the three question lines are exactly the batch file's echo lines, and `Get-WindowQuestionProblems` (`tests/selfapps_lastchance.ps1`) requires each exactly once and in order on the console of `self.lastchance.window_yes`, one red case per comparison |
| `test_provider_memory.py` | Item 66: `PVW_PROVIDER` validation (compared with `findstr /x /l` on the `set` output, no line expands the variable, runs after the file count and before the cached-EXE fast path), uv skips tested before the `PVW_UV_EXE` branch, the memory read contract (conda only, Miniconda present, never cleared by input edits), write guards (verified pass, conda after uv, state ok, no switch), the `runtime.txt` record at all three write-back sites, the failed-forced-solve hint |
| `test_req_trace.py` | Requirement traceability ratchet (docs/plan-test-suite-gaps.md T5): every README/batch requirement number has a tagged NDJSON row or a listed exemption, undocumented requirement numbers and tag typos fail; a tag names one id or several separated by commas, each checked on its own, and a sub-id may have three levels (`REQ-005.1.17`); synthetic cases prove each rule can fail |
| `test_req_shall_trace.py` | Shall-level ratchet (T5, second half): every numbered README shall is named by a row's `req` tag or listed in `UNTRACED_SHALLS` with a reason (`gap:`, `unit:` with a checked test pointer, `inspection:` with a checked literal); an entry for a shall the README lacks, an unknown prefix, a dead pointer or an unordered list fails, a stale entry only warns; synthetic cases prove each rule can fail |
| `test_req_coverage.py` | `tools/req_coverage.py`: a row's outcome is credited to each requirement its `req` field lists (comma separated), one failing row fails the requirement, rows without a tag and unreadable lines are skipped |
| `test_req_trace_table.py` | `tools/req_trace_table.py`: shalls grouped by their own number (a REQ-009 shall inside the REQ-003 section counts under REQ-009), the row id taken from the tag's own row, the gap list and counts; synthetic cases prove each report line |
| `test_flag_inventory.py` | REQ-019 mechanical half (T6): every `HP_TEST_*` hook the batch reads is named by a test or workflow, README env-table flags exist in code, `PVW_*` overrides are documented; synthetic cases prove each rule can fail |
| `test_elevation_stdin.py` | Item 78 follow-up: the one `fsutil` call (in `:detect_elevation`) runs with `<nul`, so the elevation test cannot take the program's redirected stdin (behavior proven by `self.interactive.stdin.roundtrip`); synthetic case proves the guard can fail |
| `test_fc_stdin.py` | Item 136 follow-up, README REQ-018.43: every `fc` call in run_setup.bat runs with `<nul`, because fc.exe reads redirected stdin to its end and the dependency-scan diff took the program's answers (behavior proven by `self.interactive.stdin.depscan`); synthetic case proves the guard can fail |
| `test_run_tests_step.py` | Item 84: the "Run tests (run_tests.bat)" CI step must end in `exit $rc` with no empty-repo mapping, and `selfapps_runtests_contract.ps1` must end with its own `exit 1` (any red row) and `exit 0`; synthetic cases prove each rule can fail |
| `test_builder_override.py` | Item 71: the PVW_BUILDER override's parse lines, the fallback guard before the Nuitka install, the nuitka branch of the build block, the offer guards before the prompt, the fast-path note and the interconnect entry (static scans) |
| `test_unlaunchable_exe.py` | Item 87: the two bounded-launch helpers (`exe_smokerun.ps1`, `failfast_probe.ps1`; a third, `exe_hint_rerun.ps1`, was removed by Item 96) run through real `pwsh` with a text, zero-byte, cut-off or missing file as the program, under a hard timeout: each returns, writes `~launch_failed.txt` (one printable-ASCII line), prints that the program could not be started and leaves the result the caller expects (`-1`, `0\|-1`, empty output); a good program leaves no marker; static pins on the batch (marker cleared before and read after the launch, the unusable EXE removed, the interpreter run that follows, the shared reporter shows the reason with `type`, the test hook before the launch) |
| `test_realworld_fixtures.py` | Item 136: every folder under `tests/fixtures/realworld` holds the files its scenario copies, `SOURCES.md` has a row per folder (copied rows name a 40-character commit and a file in `licenses/` that exists; the other kind is `written in style`) and no row for a missing folder, a copied folder whose files carry a CC BY-SA notice says so in its license column, the Notepad file stays cp1252 (not valid UTF-8) and `.gitattributes` keeps its bytes; the scenario names every folder, counts only the EXE's own `EXE smokerun: exited 0 (ok)` line as a verified EXE and writes each row id literally, renames the cp1252 file, types the game's answers and sets its own exit; only the programs in `KNOWN_ISSUES` run as known issues, each naming its fix, state and a match pattern that finds the line the first runs logged, and a known-issue row passes only while the full verdict is false and the recorded failure is seen; a scratch folder that cannot be deleted fails the row, `HP_TEST_*` overrides are cleared, and the upload keeps `output.json`; the contract-uv gating step and its uploads; registry entries; synthetic trees prove each rule can fail |
| `test_example_fixtures.py` | Item 74: the example apps under `tests/fixtures/examples` stay plain examples (exactly the listed files, ASCII, compile in memory, every import is stdlib, a sibling file or a declared package, README.txt names every folder) and the places that read them (`selfapps_example_apps.ps1`, `selfapps_pandas_excel.ps1`, the real-lane workflow step and its artifact paths) cannot move back inline; synthetic trees prove each rule can fail |
| `test_toml_oracle.py` | Item 79: tomllib as the oracle for the two hand-written TOML array readers: `pyproj_deps.py` (with and without tomllib, LF and CRLF) and `pep723_extract.py` (against the PEP's own regex plus tomllib in `tests/toml_oracle_check.py`) over a PEP 508 corpus (markers in both quote styles, escapes, URLs, comments); an unclosed array must be refused (exit 2 / exit 1), not read as a shorter list |
| `test_dep_merge.py` | Item 89: dependency-list merge (cold run is a union, rank settles a conflict, bare name never beats a constrained entry, later runs keep the user's add / delete / pin edit, a package pyproject.toml still lists stays, the changed flag, a failing helper exits 3, the batch wiring and message wording, Python 3.9 grammar guard, HP_DEP_MERGE payload sync) |
| `test_autopep_merge.py` | REQ-005.12 / Item 88: autopep723 name extraction, dedup against `requirements.txt`, newline repair, `main()` dispatch, and the local-module filter (sibling `.py` files and folders in any spelling are skipped and logged, ignored and hidden folders are not walked, a real package is still added), HP_AUTOPEP_MERGE payload sync |
| `test_embed_tier.py` | REQ-009 Tier 5: version-table resolution (floor/ceiling fallback, the newest minor a range allows, the swap download with the network mocked), the batch step that reads the request when no earlier step did, batch `HP_EMBED_LATEST_*` constants equal the table's `LATEST_MINOR` entry, HP_EMBED_EXTRACT / HP_EMBED_PYVER_CHECK payload sync, and static pins for `tests/selfapps_embed_version.ps1` (literal ids, own exit codes, watchdog, real-lane gating step, 3.12 strictly inside the table, Item 120: every scenario's own `PUBLIC` set in `Invoke-Bootstrap` and recorded in the launch file, the decoy contents and the `isolated` scenario's conditions, `publicIsolated` required by all five rows); synthetic cases prove each rule can fail |
| `test_nuitka_launchcache.py` | Item 72 (b): the Nuitka launch-cache experiment `tests/selfapps_nuitka_launchcache.ps1` builds with the same flags as the two Nuitka command lines in `run_setup.bat` (exactly 2 such lines; its `Build-App` takes its flags from the checked `$prodFlags`, not literals), runs only on the uv lane and is non-gating, emits its registered row, ends with its own exit codes and checks the cache folder in its long form (a runner reports it as `PVWEXP~1`); synthetic cases prove each rule can fail |
| `test_nuitka_cachesafety.py` | Item 72 follow-up: `run_setup.bat` has exactly two Nuitka command lines, with the production flags and NO `--onefile-tempdir-spec`/`:nuitka_cache_arg` anywhere (a static unpack folder failed cold concurrent launches; the message names the cold-storage trigger); the safety script emits its row once, builds with the production flag text plus the spec, asserts warm/overlap/kill-recovery/post-cold-launch but only RECORDS the cold rounds and the update scenario (`adoptable` needs both), ends with its own exit codes, and its step is uv-only and non-gating; synthetic cases prove each rule can fail |
| `test_aggregate_gate.py` | Item 35: the aggregate self-test step stays a gate (no `continue-on-error`, exact `if`, `exit 1`, `id: aggregate` and its output write, lane list equal to the matrix, `always()` jobs, no TEMP PROBE step) and the NDJSON registry job gates too (no `continue-on-error`, `pipefail`, no `|| true`/`|| :`/`|| exit 0`, `test_repo_rows_and_registry_agree` still runs the checker and asserts its result); synthetic cases prove each rule can fail |
| `test_connectivity_online_retry.py` | `self.ux.connectivity.online` may run its scenario up to three times, only while the product printed its own `no internet detected` line (a runner network blip, run `41034407669`); a log with neither line is not retried, the row passes only on the last run's reachable line and records `attempts` and `noInternetSeen`; synthetic cases prove each rule can fail |
| `test_nuitka_unsupported_hint.py` | Item 80: the mark/command/check order around each of the two Nuitka command lines, the count's `findstr` pattern against Nuitka's real "is not supported" line (matches) and its "only experimentally supported" warning, the bootstrapper's own sentence and a different failure (do not match), the sentence safe for `:log`, the check fail-safe without a mark, and the three `selfapps_pvw_builder.ps1` stub lines agreeing with the pattern; synthetic cases prove each rule can fail |
| `test_reqspec_retry.py` | Item 92: `Invoke-CondaCommand` in `tests/selfapps_reqspec.ps1` retries a conda network call once, only when the output shows a 5xx or a failed connection (the 502 of run `41074512594`); the helper is cut out of the script and run through real `pwsh` with a `cmd` function in place of the native command (502 then success exits 0 after two attempts, a 502 that stays runs exactly twice, a solver answer, a 404 and a success run once, the first answer and a notice reach the log), the transient pattern against real conda text, static pins (one helper, at most two attempts, wait of 1-30 seconds, every network `cmd /c` goes through it, the four `reqspec.retry.*` rows keep literal ids and `req = 'N/A'`, the workflow step stays gating); synthetic cases prove each rule can fail |
| `test_conda_transient_terms.py` | Item 93: the two conda retry sites (`:conda_bulk_install`, `:conda_create_check_transient`) search the same `findstr /i /c:` phrases, the original four plus `Server Error`, checked with findstr's rules (case blind, literal, OR) against real conda text (the 502 crash line of run `41074512594`, 503, CondaHTTPError, ConnectionError, ReadTimeout match; a solver answer, UnsatisfiableError and `404 Client Error` do not); the labels `tests/selfapps_conda_transient.ps1` cuts the two blocks at exist once and the blocks reach only names its driver defines; the five `self.conda.retry5xx.*` rows keep literal ids and tags; the workflow step gates on `real` and `justme-test`; synthetic cases prove each rule can fail |
| `test_net_resilience.py` | Item 112: what `tests/selfapps_net_resilience.ps1` assumes of `run_setup.bat` -- the five cut blocks (labels exactly once, each block reaches only labels and variables its driver sets or the script leaves undefined on purpose), every download line is `curl --fail -L --retry 3 --retry-delay 5` followed by the PowerShell second method on the same URL and file (uv: curl only, order offline skip, curl, check, secondary URL), the Miniconda order (curl, PowerShell, check, offline test, secondary URL), the embed retry caps and the swap cap of three with the `ping -n 2` pause, the probe repeats of the check; every log text the script matches is a live `call :log` line; the script's 21 literal ids with their tags (Item 116 added three: an installed uv and an installed Miniconda used as they are in offline mode with a control run each, and the downloads with PATH cut to System32; Item 127 added two, `self.netres.uv.acquire` and `.unpackfail`, and `uv_unpack_problems` pins that the unpack line prints its reason, appends to the setup log and holds exactly four double quotes, and that a missing `uv.exe` is followed by the listing and the fallback reason; Item 128 added `self.netres.uv.partial` and pins that the unpack's exit code is tested on the two lines directly after the unpack line (`if errorlevel 1` and `if not errorlevel 0`, for a negative code), that the failure flag is cleared once before the unpack, that a failed unpack deletes `uv.exe`, `uvx.exe` and `uvw.exe` before the verdict and that the verdict is `if defined HP_UV_OK`, never a bare `if exist uv.exe (`, with a mutation case for each; the follow-up `self.netres.uv.survivor` adds the pins of the marker `~uv_bin\~unpack.incomplete`: written before the unpack, one removal guarded by the unpack's success, the done flag cleared once before the unpack, the veto line, and the test of the marker before the cached-binary test, each with a mutation case), its stub, server, scrub and own `exit 1` / `exit 0`; the real-lane-only gating step and its upload; README and the registry name the rows; synthetic cases prove each rule can fail |
| `test_venv_probe.py` | Item 113: what `tests/selfapps_venv_probe.ps1` assumes of `run_setup.bat` -- the `:try_venv_fallback` block is cut by two lines that occur exactly once (`:try_venv_fallback`, `:try_system_fallback`), its six labels, the labels it reaches (`:log`, `:resolve_system_python`, `:download_get_pip`) and the variables it reads (the driver sets them or the script leaves a test hook undefined on purpose); the create line, exactly one unindented probe line `"%HP_PY%" -c "import sys" >nul 2>&1` after `:venv_create_pip_ready` (never inside a parenthesized block), the canary hook before it, the interpreter-exists check before it, `:venv_canary_fail` clearing `HP_PY` before `exit /b 1`; each log text the rows match is a live `call :log` line; the script's four literal ids with their tags (two occurrences each), its csc stub, scrub, process-tree kill and own `exit 1` / `exit 0`; the real-lane-only gating step and its upload; README and the registry name the rows and the `REQ-023.1` gap entry is gone; the judging functions run through real `pwsh` on synthetic ledgers (a probe that passed for a negative exit code, a venv with no interpreter that was selected, a missing decline line); synthetic cases prove each rule can fail |
| `test_pyver_rows.py` | Item 114: the two rows of `tests/selfapps_contract_uv.ps1` for REQ-004.3 and .4 -- the script's judging functions (`Get-ConflictProblems`, `Get-NoPinProblems`, `Get-PyMinor`) run through real `pwsh` in strict mode on synthetic runs (the pyproject.toml winning over runtime.txt, a control that is not newer, a missing interpreter, a floor-style log line, a bootstrap that differs from a plain `uv venv`, a forwarded version) that must each be red for their own reason; the two `call :log` lines and the version-less `uv venv --seed` call of `run_setup.bat` exist once, in order; the helper writes `runtime.txt` and `pyproject.toml` on separate conditions so a scenario can hold both or neither; literal ids and tags, the registry, README and the removed `UNTRACED_SHALLS` entries, the contract-uv step; synthetic cases prove each rule can fail |
| `test_miniconda_folder.py` | Item 115, REQ-003.2: `Get-CondaFolderProblems` cut out of `tests/selfapps_envsmoke.ps1` and run through real `pwsh` in strict mode on synthetic runs that must each be red for their own reason (the runner image's `C:\Miniconda3`, the base of the Miniconda and not an environment, another environment, an environment name that only starts like the right one, no Interpreter line, no `conda.bat`, no `PUBLIC`, conda forced but not selected) and green for the good run (trailing backslash and letter case tolerated) and for a uv lane (skipped); the batch lines the row assumes (`MC`, `CONDA_MAIN`, `CONDA_ALT`, `MINICONDA_ROOT`, the `ENV_PATH` line, the provider log line and the `Interpreter:` line) each exist as live lines; the row's literal id and tag, the registry, README and the removed `UNTRACED_SHALLS` entry; the script stays CRLF and ASCII; synthetic cases prove each rule can fail |
| `test_expected_rows.py` | Items 98 and 104: `tools/check_expected_rows.py` in both stages (a complete lane passes; a missing id, a lane with no results, an empty artifact, a bad or missing baseline fail with the lane and id named; unlisted rows and the gate's own artifact are fine; the cache lane's own infrastructure-skip rows waive only the cache list; `generate` keeps the ids present in every run; the stage picks the artifact name, the console tag and the list header), the lists in `tests/expected_rows` and `tests/expected_rows_post` (one per matrix lane, sorted, ASCII/LF, every id registered in `docs/agent-ndjson.md`, so removing or renaming a row without the list fails locally; no `probe.` id; no `batch.*` id before `run_tests.bat`; an id in both folders only when `tests/selftests.ps1` writes it, which it does twice per lane; each post list holds a `batch.*` and a `self.stub.*` row), and the selftest-gate wiring read as text for both checks (download before check, no `merge-multiple`, this attempt's artifacts only, `$rowsRc` and `$postRc` start failing and `$LASTEXITCODE` is cleared before each, `$value` ANDs all three exit codes, the post upload runs after the meta row, report upload); synthetic cases prove each rule can fail |
| `test_payload_inventory.py` | README's embedded-payload inventory paragraph equals the file: the batch file's `HP_*` payload count, how many have a canonical `tools/` source (and how many of those are Python and PowerShell), recounted on every run; the two embedded-only payloads are `HP_CONDARC` and `HP_PRINT_PYVER`; synthetic cases prove each rule can fail |
| `test_helper_grammar.py` | Item 126: every embedded Python helper in `run_setup.bat` parses as Python 3.9 grammar (`ast.parse(feature_version=(3, 9))`), plus a compile of the parsed tree (a module-level `return`, `break` or `await` parses but is refused by the compiler) and the things that call leaves open on a 3.12 or newer host (the delimiter of an enclosing f-string, a backslash, a line continuation included, a comment or a raw line break inside a replacement field of a single-quoted f-string; format specs nested three deep; an unparenthesised `a[*b]`, while `d[(*a,)]` passes; `X \| Y` in an annotation evaluated when the def runs, while a function-local one and the values inside `Literal[...]` and `Annotated[...]` metadata pass); `CPYTHON_39` is a table of what a real 3.9 `compile()` says and `RUNS_ON_39` one of what it does when the source runs, both of which the guard must agree with on every host, re-checked against a `python3.9` on PATH when there is one; each payload's kind is read from its emit site (`.py`, `.ps1`, or `~condarc`), so an unknown kind or a payload nothing emits fails and a new payload is covered the day it is added; synthetic cases prove each rule and branch can fail |
| `test_dependabot_config.py` | Item 90 follow-up: Dependabot has to be able to read `.github/dependabot.yml` (read as text, the pytest step has no YAML library): `version: 2`, every top-level, update-entry and schedule option spelled as Dependabot's options reference spells it (a file with one unknown option is rejected, which is what the old `open-pull-request-limit` did for ten weeks), a package-ecosystem, a directory and a schedule interval per entry, a `github-actions` entry; synthetic cases prove each rule can fail |
| `test_rerun_prompts.py` | Item 94a: each of the four prompts that offers another run of the program (post-execution checkpoint, optimized build, runtime install, the last-chance [C] choice) says "running it twice could cause harm" inside its own block (the [C] one between [C] and [N]); no echo line says "your program" runs again without that sentence within six lines; the syntax-error report says the mistake is in the user's own program and rules out dependency installation and the EXE build; what the user sees is the rows `self.checkpoint.risk`, `self.runtime.install.risk`, `self.lastchance.risk` and `self.preflight.attribution`; synthetic cases prove each rule can fail |
| `test_prompt_clarity.py` | Field feedback of 2026-12-03, README REQ-018.8 (REQ-018.38), REQ-018.23 (REQ-018.39) and REQ-007.9 (REQ-007.21): the three console texts that did not say enough, pinned line for line. The post-execution checkpoint's second line opens with its reason (`As an extra diagnostic check, ...`) and the risk sentence follows it unchanged; the last-chance offer's seven lines say that W finishes without the warning, R runs the program once more with Python and asks again, N keeps the build and the warning, and that only C changes a later run (Miniconda is downloaded if needed, the program runs once more, and if it works there a later run that sets up the environment again starts with Miniconda); the closing note after a failed EXE run is two `[HINT][RUNTIME_MISMATCH]` lines that say an EXE and the interpreter often behave differently. `tests/selfapps_postexec_checkpoint.ps1` (`self.checkpoint.reason`), `tests/selfapps_lastchance.ps1` (`self.lastchance.choices`) and `tests/selfapps_hint_norerun.ps1` (`self.hint.runtime_mismatch`) keep literal ids and tags, a verdict that judges the console of their own run, the pass line, which each test holds to the exact conjunction of its two judged consoles (an `-or`, or a term added at the end, is reported), and their own exit codes; the judges (`Get-CheckpointReasonProblems`, `Get-LastChanceChoiceProblems`, `Get-RuntimeMismatchHintProblems`, `Get-RuntimeMismatchProblems`) run through real `pwsh` in strict mode on synthetic consoles (a missing, repeated, longer, reordered or other-case line, the old wording) and in mutated copies of the scripts; the batch side: each wording stands in `run_setup.bat` exactly as the judges expect it, in front of its question, and what the last-chance lines promise is what the batch does (W and N only log the answer, only C approves the cascade, only a pass under conda gives the provider memory a pass; the provider-memory dispatch it relies on is pinned too: the three uv-skip lines once each and in order, the one `call :provider_memory_read` before the memory test, the skip label that sets no `HP_UV_EXE` and jumps past the uv acquisition); `docs/demo-bootstrapper-output.md` shows every line of the three wordings and none of the old last-chance wording (its real captures keep the checkpoint line they were taken with); synthetic cases prove each rule can fail |
| `test_drive_message_note.py` | Field feedback of 2026-12-17: the note before the EXE build about the stray drive message says "one or more lines" and uses the words Windows prints ("cannot find the drive specified"), stands after the build announcement, stays out of `selfapps_envsmoke.ps1`'s system-error search (read from the script), and the demo doc shows it |
| `test_cache_health_step.py` | Item 95: the cache lane's "Validate restored conda binary" step, run through real `pwsh` the way the runner runs it (`$ErrorActionPreference = 'stop'`) against a stub that has the real script's parameter block, hands `-ExactHit` to `tools/ci_cache_selfheal.ps1` only on an exact cache hit and writes the three `HP_CACHE_*` flags for exit codes 1, 2 and 3; no call of a .ps1 file in the workflows, `tools/` or `tests/` splats an array (a switch name in an array is a positional string, so the call failed on every exact hit and `continue-on-error` hid it); the old array shape is shown to fail with PowerShell's own message; synthetic cases prove each rule can fail |
| `test_offers_noninteractive.py` | Item 94b, REQ-018.9: each of the four elective offers has its heading echo line, then three live `defined NOINPUT` / `defined HP_NONINTERACTIVE` / `defined HP_CI_LANE` lines, then the line that reads the answer (`set /p` or `choice`), and a decline `call :log` text that the script's regexes match; `tests/selfapps_offers_noninteractive.ps1` keeps literal row ids with `req = 'REQ-018.9'`, one signal per scenario and none for the control, closed standard input, a process-tree kill, the scrub of `HP_*`/`PVW_*`/`NOINPUT`, a program that exits 3 and one that raises a computed-name import error, and its own `exit 1` / `exit 0`; the real-lane-only gating step and its upload patterns; README Terms and the registry name the rows; synthetic cases prove each rule can fail |
| `test_hint_norerun.py` | Item 96: `tests/selfapps_hint_norerun.ps1` keeps literal row ids with their `req` tags, writes the ledger line first from an absolute path, counts starts against the announcement and rebuild log lines, closes standard input, kills a hung run with `taskkill /F /T` and ends with its own `exit 1` / `exit 0`; the log texts it counts are still written by live `call :log` lines of `run_setup.bat`; the real-lane and conda-full gating step and its uploads; the script's own counting functions run through real `pwsh` on synthetic runs (a start beyond announced + rebuilds, each missing precondition, a stale hidden-import hint after a repair); synthetic cases prove each rule can fail |
| `test_repair_consent.py` | Item 97: the `:hidden_import_consent` block is cut out of `run_setup.bat` (labels once, in order, reaches only `:log` and the variables the script's driver defines); its shape matches the other elective offers (heading echo, the risk sentence, `defined` tests of the test answer and the three non-interactive signals before the `choice /T 30 /D N` read, a known-idempotent and an earlier-answer test before the question, only an exact `choice` answer of 1 goes on, three places that allow, five log lines); the one call site sits after the Nuitka skip and before the first start, followed by `if not defined HP_HIC_ALLOWED exit /b 0`; the answer is cleared once at the top; `tests/selfapps_repair_consent.ps1` keeps literal row ids and tags, closed standard input, a process-tree kill, the ledger line first and its own `exit 1` / `exit 0`; the real-lane-only gating step and its uploads; the five scripts about the repair itself answer yes through `HP_TEST_REPAIR_ANSWER`; Item 129: the `args` scenario (call text, the program's argv ledger line first, exit 2 without exactly the two arguments, then the runtime-named import) and `Get-ArgsProblems`; the rows are registered; synthetic cases prove each rule can fail |
| `test_repair_preread.py` | Item 97 follow-up (a): the pre-read at the top of `:hidden_import_recover` (the 17 live steps in order: `HP_NEXT_HIDDEN` cleared, the `HP_HID_REREAD` skip, `~run.out.txt` and `~run.err.txt` joined into `dist\~exe_out.txt`, the scanner emitted and run, the evidence deleted, `if defined HP_NEXT_HIDDEN goto :hidden_import_ask`, the no-package `[INFO]` line and `exit /b 0` before the question) all before `:hidden_import_loop` and the first start; `:hidden_import_found` is the label the loop entry and the pre-read jump to (once each, between the loop's own "names nothing" stop and the iteration count); the announcement of the throwaway check is guarded by `HP_HID_WARNED`, recorded on the next line, between `:hidden_import_loop` and the first start, and cleared before the loop and at the end of the call; the question heading says up to three more starts and seven and no longer says the program is started to read its error; the second caller sets `HP_HID_REREAD` once around its one call and clears `HP_DLL_REPAIRED` on the line before the second-pass gate; `tests/selfapps_repair_consent.ps1`'s `$noReadPattern` matches the real log line; mutation cases of the real text prove each rule can fail |
| `test_publish_diag_prep.py` | Item 100: the publish_diag step "Prep site directories" run through real `pwsh` the way the runner does (folders, both `.nojekyll` files, the four outputs `SITE`/`DIAG`/`ARTIFACTS`/`SHORTSHA`; with a 300-character run id the per-run folder is refused and the step must still leave all four outputs, stopping at that folder); the old step kept as a harness check (loses every output on that input); static pins (outputs written before the first file-system line, every `steps.prep.outputs.NAME` the workflow reads is a written name, `id: prep`, `shell: pwsh`, `if: !cancelled()`); synthetic cases prove each rule can fail |
| `test_diag_snapshot_copy.py` | The "Build public diagnostics tree" step's copy of the repository into the diagnostics artifact: the block is cut out of `batch-check.yml` by its first line (`$diagExcludeExact = `) and the `# derived requirement: run 19211170783-1` comment (each exactly once) and run through real `pwsh` under `$ErrorActionPreference = 'stop'` over a scratch tree with every excluded name (`site`, `dist`, `build`, `.venv`, `.uv_env`, `~uv_bin`, `Miniconda3`, `.git`, `~embed_python*`, `*.zip`, `*.exe`) at the top and under `tests/~selftest_*` at several depths: exactly the twelve wanted files arrive (dot files, `build.txt`, `dist_notes/`, `[odd] dir`, `zipped.txt` all kept), the old top-level-only copy is the control that must leak, each name or pattern dropped from the list brings its folder or files back, and the walk is wrapped so a failed copy never stops the step; the step keeps `id: build_public`, `if: ${{ !cancelled() }}` and `shell: pwsh` |
| `test_picker_gate.py` | REQ-002.15, REQ-002.18, REQ-002.19 and REQ-002.22: `:pick_entry_interactive` is cut out of `run_setup.bat` and its static shape is held (the wait is `set "HP_PICK_T=30"`, only `HP_TEST_FORCE_PICKER` shortens it and only after that line, the `choice` line waits `HP_PICK_T` seconds and defaults to `HP_PICK_DEFAULT`, which is the list position of the alphabetical default; `NOINPUT`, `HP_NONINTERACTIVE` and the CI marker each end the subroutine before the list is built); the answer is kept in `HP_PICKED_ENTRY` (cleared once near the top of the file, read before the gates, set after the log line; Item 109, because `:determine_entry` runs twice per bootstrap); REQ-002.13: the menu line drops a `~` name and a `._` name (Item 108, `PickerMenuFilter`), because `find_entry.py` skips both; synthetic blocks prove each rule can fail; the rows `self.entry.picker`, `.picker.number` (counts the questions), `.picker.metafile` and `self.entry.fallback` show the behavior around it |
| `test_pages_deploy_budget.py` | Pages publish time budget (run `42384855330`): the `publish_diag` job's setup budget (300 s) + every `actions/deploy-pages` step's `timeout` + every `run: sleep N` between them must be at most `timeout-minutes`, and every deploy step sets its `timeout` itself so the 600000 ms default is never a silent term; the real workflow must fit and have three attempts; synthetic cases prove each rule can fail, and the old shape of that run (no timeouts, `sleep 1200`) is refused |
| `test_automerge_label_guard.py` | The `no-automerge` label wins even when it is added AFTER auto-merge was armed (PR #560 was armed by a check_suite run 20 seconds after it opened, labeled 26 minutes later, and merged itself): `pr-automerge.yml` runs on `labeled` and ends every run with one guard step (after the three enable steps, before the diagnostics, `if: always()`) that calls `disablePullRequestAutoMerge` for an open PR that carries the label (any letter case) and is armed, leaves an armed PR without the label alone, fails the step when the PR is still armed afterwards, and never enables or merges; it uses the job token and not a PAT secret, and handles each PR of a multi-PR event in its own `try`/`catch` so one failure is collected (one `setFailed` after the loop) and the rest still get their attempt; the guard's `script:` body runs through real `node` against a fake `github`/`context`/`core` (several PRs, a failing disable call, a failing verification read), the structure is read as text, and a mutation of the real file proves each rule can fail |
| `test_edge_rows.py` | Item 99: `tests/selfapps_runtime_install_edges.ps1` keeps six literal row ids with their tags, the cut-out `:runtime_install_offer` block still runs under the driver (labels once and in order, calls only stubs or yes-only steps, every variable it reads is set by it or the driver, once-per-bootstrap guard first, one gate order, exactly one `choice /C YN /T 30 /D N` line, providers uv, conda, venv and embed, the not-offered and declined paths), the `HP_TEST_FORCE_RTI_REBUILD_FAIL` hook in `:rti_rebuild`, the texts the rows look for are live `call :log` or echo lines, the two warning and panel texts `selfapps_skiphooks_single.ps1` reads, the contract-uv-only gating step and its uploads, the eight ids in `docs/agent-ndjson.md` (fenced lines only) and the seven `UNTRACED_SHALLS` entries gone; the scripts' own judging functions run through real `pwsh` on synthetic runs (including a gate whose call count or headings differ); each rule has a mutation case on a unique anchor, so it can fail |
| `test_choice_cancel.py` | Item 105: `tests/selfapps_choice_cancel.ps1` keeps four literal row ids with their tags, the four answers (1, 2, 0 and 255, only 1 accepts), a driver that closes standard input, replaces the one `choice` line by a recording stub and ends with its own `exit 1` / `exit 0`; the batch side (the four labels once and in order, each block reaches only names the driver or the gate's setup defines, exactly one live `choice /C YN /N ... /T 30 /D N` line per block, directly followed by `if errorlevel 2 goto <decline>` and `if not errorlevel 1 goto <same decline>` with nothing between so Ctrl+C is a no, the heading and each decision's log line matched by exactly one live line, the lines the driver's verdict reads); the judging functions run through real `pwsh` in strict mode on synthetic runs (a Ctrl+C that accepted, a gate that read the console twice, a step beyond the question, a missing log line); the contract-uv-only gating step and its uploads; the rows are registered; synthetic cases prove each rule can fail |
| `test_workdir_start.py` | Item 101, REQ-003.6: `tests/selfapps_workdir.ps1` keeps literal row ids with their req tag, programs that write the ledger line first from an absolute path (`os.path.samefile`, who started the program, data file by relative name), closed standard input, a process-tree kill, the consent answers each scenario needs (checkpoint, repair, `PVW_BUILDER=both`, forced builder failures), a minimum number of recorded starts per row and its own `exit 1` / `exit 0`; the log texts its preconditions look for are still written by live `call :log` lines; the conda-full-only gating step and its uploads; the rows are registered; the batch side (no live `pushd dist`, both inline launches hand PowerShell an absolute `%CD%\dist\...` path through an environment variable, the repair loop's capture stays in `dist\~exe_out.txt`, no directory change inside the two subroutines, the old deferral comments gone); the script's judging functions run through real `pwsh` on synthetic ledgers; synthetic cases prove each rule can fail |
| `test_dep_merge_edges.py` | Item 106: `tests/selfapps_dep_merge_edges.ps1` keeps four literal row ids with their tags, the seven bootstraps' variables (the skip hooks that keep the user's program from starting, and the ones it clears so the runner's settings cannot decide), closed standard input, a process-tree kill and 12-minute limit, and its own `exit 1` / `exit 0`; the batch side (the helper's labels once, a helper that cannot be written or run goes to `:dm_fallback`, its error line reaches the setup log, the fallback warns on the console and in the log and never stops the run, the one-list copy unchanged, `:dep_merge_snapshot` records only after a fully successful install and a header record needs our own write, every install failure site sets `HP_DM_INSTALL_FAILED`); the real `~dep_merge.py` run on the scenario inputs (the removal a failed run reports and a later run reports again, the user's header kept, a temporary file that cannot be written ends in exit 3 with the helper's own line); the judging functions run through real `pwsh` in strict mode on synthetic runs, one red case for each comparison; the contract-uv-only gating step and its uploads; the rows are registered and no `gap:` entry is left for the four shalls; synthetic cases prove each rule can fail |
| `test_repair_cap.py` | Item 106: the repair loop's one start line in `run_setup.bat` (both reads started before `WaitForExit(30000)`, then `taskkill /F /T /PID` on the started process with its 5 second wait and `$p.Kill()` as the fallback, both reads bounded by `Wait(5000)`, a run that did not finish gives -1 as the last line printed, no cmd character in the PowerShell text, the default -1 line before the test for 0, the repair line and the TIMED OUT status line live `call :log` lines, the consent question once and before the loop); the line's own text run through real `pwsh` on a POSIX host against stand-in programs with the waits shortened (a child that holds the pipes, a parent only, a program that exits by itself, a stand-in taskkill that records its arguments, and the first version of the line as the control that must show the defect); `tests/selfapps_repair_cap.ps1` keeps its literal row id and tag at the three row sites, the program (a ledger line first, colorama loaded by a runtime string, a flushed line every second for 100 seconds), the 15-minute limit, closed standard input, the process list read from `dist` before a leftover is stopped and its own `exit 1` / `exit 0`; the judging functions (`Get-CapLogFacts`, `Get-CapStarts`, `Get-RepairCapProblems`, `Get-CapExcerpt`) run through real `pwsh` in strict mode on synthetic runs (a run that ended by itself, one stopped too early or too late, an orphan, a check that did not run) with the log texts built from the real `call :log` lines of the batch file; the contract-uv-only gating step and its uploads; the row is registered and its shall is no longer a `gap:` entry; Item 129: the line sets `$si.Arguments=$env:HP_APP_ARGS` between the file name and the start of the process (README REQ-026.1), pinned as text and run through `pwsh` against a stand-in that prints its arguments (with the arguments, without, and the first version of the line as the control that drops them); synthetic cases prove each rule can fail |
| `test_optbuild_cap.py` | Item 110 slice (a): `tests/selfapps_optbuild_cap.ps1` keeps its literal row id and tag at the three row sites, the two scenarios (`cap`, `exit`), the holder, closed standard input, the process list read before a leftover is stopped and its own `exit 1` / `exit 0`; the optimized build's verification line in `run_setup.bat` (the block is cut by two lines that occur once, both reads started before `WaitForExit(30000)`, the same process-tree kill and fallback `Kill()` as the repair loop's line, both reads bounded by `Wait(5000)`, the exit code or -1 printed last, no cmd character in the PowerShell text); the line's own text run through real `pwsh` on a POSIX host against stand-in bootloaders (a child that holds the pipes, a parent only, a program that exits by itself, a stand-in taskkill, a program that ends by itself and leaves a pipe holder running, which is outside the contract and must give its exit code within the two waits and end nothing, and the first version of the line as the control that must show the defect); the judging functions run through real `pwsh` in strict mode on synthetic runs (a run that ended by itself, one stopped too early or too late, an orphan, a missing exit code); the contract-uv-only gating step and its uploads; the row is registered; synthetic cases prove each rule can fail |
| `test_launch_cap.py` | Item 124, REQ-018.6: `tests/selfapps_launch_cap.ps1` keeps two literal row ids with the tag, the two programs (a silent one that sleeps 75 seconds, one that prints a prompt with `input()` and waits; each run on a POSIX host with `time.sleep` replaced and a frozen-EXE flag, so the ledger lines and the prompt can be read), the 30 second cap, the 46 second answer and the 44 second floor, `HP_SMOKERUN_KILL_MS` removed for the runs and restored, the 15-minute limit, a process-tree kill and its own `exit 1` / `exit 0`; the consoles the judges read are built from the real `call :log` lines of `run_setup.bat` and the real `Write-Host` line of `tools/exe_smokerun.ps1` (the helper still prints `[INFO] Process ID <n>.` and the batch file still writes the exit line and the TIMED OUT and SUCCESS status lines, each exactly once); the judges (`Get-SilentCapProblems`, `Get-OutputCapProblems`, `Get-LaunchCapLogFacts`, `Get-LaunchCapLedgerFacts`, `Get-LaunchCapProcessId`, `Get-LaunchCapExcerpt`) run through real `pwsh` in strict mode on synthetic runs, one red case for each comparison (stopped too early, still running, answered too early, a run stopped at the cap that had printed a prompt, a wrong or missing exit line, a TIMED OUT line on the output run, a missing SUCCESS line), and in copies of the script with one comparison broken at a time (26 cases for the two judges and five for the fact and id readers, each anchor exactly once inside the function it is about, and each must change the verdict of the synthetic run built for it); the contract-uv-only gating step, its three upload patterns and the registry entries; the shall is no longer an `UNTRACED_SHALLS` entry; synthetic cases prove each rule can fail |
| `test_tilde_files.py` | Item 111: `tests/selfapps_tilde_files.ps1` keeps three literal row ids with their tags (REQ-003.3, REQ-015.7, REQ-015.8), the folder `~tilde_work` and the EXE `_tilde_work.exe` it expects (the name `run_setup.bat` derives with `-replace '[^A-Za-z0-9_-]', '_'`, exactly one such line), its own `exit 1` / `exit 0`; the real echo lines of `:print_postflight_briefing` replayed for the verified and the unverified variant and handed to the script's judging functions through real `pwsh` (keep list, EXE line directly under the ready line); the judges run on synthetic runs, one red case per comparison; the contract-uv-only gating step and its uploads; the rows are registered and the six shalls are no longer `gap:` entries; synthetic cases prove each rule can fail |
| `test_caveat_briefing.py` | Item 111: `tests/selfapps_caveat_briefing.ps1` keeps two literal row ids and tags (REQ-016.6, REQ-016.7); the panel of `:print_postflight_briefing` replayed for the caveat variant (heading, the three sentences, the interpreter command, the WARN and INFO log lines, the dispatch lines); the judges (`Get-CaveatPanel`, `Get-CaveatRunlineProblems`, `Get-CaveatSentenceProblems`) on synthetic runs, one red case per comparison, including a sentence that claims the dependencies were verified (a negator that does not stand in front of the verification word does not take the claim back) and a console that also carries the success wording; the contract-uv-only gating step and its uploads; registry and shall-list entries; synthetic cases prove each rule can fail |
| `test_args_hint.py` | REQ-016.10: the lines of `:pfb_args_hint` replayed on the error text of real argparse and `input()` programs, plus shell-operator, repeated-line, empty and missing-file cases; the two callers, the early return and that it starts and asks nothing; mutations show each rule can fail |
| `test_pyproject_launcher.py` | REQ-002.29/.30: the batch side of `:pyproject_launcher` (one command under `[project.scripts]` writes `run_<command>.py`; anything ambiguous writes nothing) |
| `test_visa_signals.py` | Item 111: `tests/selfapps_visa_signals.ps1` keeps three literal row ids with REQ-008.14 (the control row also names REQ-008.12 in its tag, Item 124; the test pins both tags and fails when the control stops naming the 30 second wait); the cut of `:visa_subfolder_gate` up to `:dll_bundle_recover` (labels once and in order, reaches only variables the driver sets or clears, the four signal lines each exactly once and live in the order test answer, `HP_CI_LANE`, `NOINPUT`, `HP_NONINTERACTIVE`, the timer line, exactly one live `choice` line); the driver replaces that line by a recording stub; `Get-SignalProblems` on synthetic runs (a signal run that read the console, a control that never reached the stub, a wrong wait); the contract-uv-only gating step and its uploads; registry and shall-list entries; synthetic cases prove each rule can fail |
| `test_conda_evict.py` | Item 122, REQ-020.5 and REQ-020.9: `tests/selfapps_conda_evict.ps1` keeps two literal row ids with their tags, its own `exit 1` / `exit 0` and the four log texts its real offline bootstrap is judged by (each in exactly one live `call :log` or `:die` line); the cut of `:evict_and_rebuild` (up to `:conda_bulk_install`) and `:select_conda_bat` (up to `:download_miniconda_exe`): labels once, the calls and the one jump the driver defines, only variables the driver sets or clears, the deletion and the install behind the `HP_TEST_SKIP_EVICT` guard in the order the ledger reads, the `:die` with exit code 4 and the fresh-install message; the judges (`Get-LineIndex`, `Get-EvictProblems`, `Get-OfflineEvictProblems`) run through real `pwsh` on synthetic runs, one red case per comparison; the contract-uv-only gating step and its uploads; registry and shall-list entries; synthetic cases prove each rule can fail |
| `test_visa_present.py` | Item 122, REQ-008.2 and REQ-008.15: `tests/selfapps_visa_present.ps1` keeps three literal row ids with REQ-008.2 and `tests/selfapps_pyvisa_subfolder.ps1` its fifth row (`self.nivisa.pyvisa.installed`, REQ-008.15); the NI-VISA block from `:visa_wanted` to `:visa_done` (four labels once, the block's labels, calls and jumps, only variables the driver sets or clears, exactly two live `reg query` lines, the look at the registry before the question, the download and the installer, each line the driver replaces exactly once, the main flow's two `goto visa_wanted` lines); the driver the script writes, built from the real block through real `pwsh`; the judges (`Get-StubCalls`, `Get-PresentProblems`, `Convert-VisaBlock`, `Get-PyvisaFreezeProblems`) on synthetic runs, one red case per comparison (a download or installer call for a present driver, a question that was asked, a control that never installed, a freeze without `pyvisa`); the contract-uv-only gating step, the real and conda-full pyvisa step and the uploads; registry and shall-list entries (REQ-008.2, .15, REQ-020.5 and .9 are no longer `gap:` entries); synthetic cases prove each rule can fail |
| `test_judge_support.py` | Item 122: `tests/judge_support.py`, the helpers the two tests above share: each helper has a case that returns and one that refuses (`mutate` and the ledger builders assert that the line they change occurs exactly once, `step_block` does not give a comment to the step above it, the registry reader shows what an unclosed fence does); the strict driver's promise (a judging function may use only its parameters and its locals) is shown twice, by probe judges run through real `pwsh` that must fail when they read a variable they do not own, and by the driver's own text with each rule mutated; the module is ASCII and not collectable |
| `test_exe_wording.py` | Item 123, REQ-007.20: `tools/exe_wording.py` and `tests/exe_wording_exempt.txt` on synthetic batch files (a clean one and a mutation for each rule: a new message about the build that names neither the EXE nor a tool, an exempt entry no message reads, one a message no longer needs, a duplicate, a category nobody uses, a hidden `[DEBUG]` line that is not a console message, consecutive `echo` lines read as one message, a `set /p` prompt, an inline `if ... echo`, both branches of a one-line if/else, every command of a one-line group that a redirect of standard output or a pipe follows is not a message and the same group without it, or with only `2>nul`, `2>&1`, `< file` or `>&2`, is, redirects apply from left to right (`2>nul >&2` hides, `>&2 2>nul` does not), a digit is a handle only at the start of a word, the else branch of a one-line if/else is read whatever the first branch is, a caret-escaped parenthesis is text and ends no group, the command after a log call or a prompt on the same line is read, an unquoted `set /p` prompt ends at the first separator no quote or caret protects, the verb package is about the build and the noun of the dependency messages is not) and on the real `run_setup.bat`: every console message that says build, rebuild, package your app, bundle, smoke or verify names the EXE or a tool, the exempt list holds at most 33 entries (`MAX_EXEMPT_ENTRIES`, raised only together with a reason), and `console` mode judges the timestamped lines of a real run (the two lines the first Windows run flagged, copied from its console log with CRLF line ends, and the same two after the rewording); the tool runs alone under `python -I` |
| `test_demo_doc_ratchet.py` | Item 132: every console message of `run_setup.bat` (read by `tools/audit_console_messages.py`) is quoted in `docs/demo-bootstrapper-output.md` or listed in `tests/demo_doc_baseline.txt`; a new or reworded message that is neither fails with its line numbers and its text, a listed message that the doc quotes now or that no line prints any more fails as stale, the entry count equals `BASELINE_ENTRIES` (it only goes down), the baseline file is ASCII, LF, headed by `#` lines, sorted and unique, the demo doc's house-rule paragraph names the file, the test and the tool, and a scan that reads fewer than 800 records, or fewer than 8 prompts, fails (a reader that stopped finding messages, or the half of it that finds the prompts and the inline echoes, would otherwise pass for want of violations); synthetic batch files and docs prove each rule can fail, and dropping a listed entry from the real baseline is red |
| `test_audit_console_messages.py` | `tools/audit_console_messages.py`: `normalize` (environment variables, positional parameters, loop variables, a literal percent sign, adjacent expansions), `extract_records` (control tokens, redirects, caret escapes and chained commands; an apostrophe inside a double-quoted `call :log`, an inline `if ... echo` or `|| echo`, an inline echo to a file, a tagged call, a prompt, a second log call on one line, a log call whose standard error alone is redirected, a line both readers see counted once, the same text of two kinds on one line counted as two records, a caret escape decoded once in an echo, a prompt, a log call and a tagged call, a line-start echo that redirects only the error stream or chains before a redirected one kept and one that writes to a file or a pipe dropped, chained line-start echoes (`&`, `&&`, `||`, `|`) read as one record per echo with the command after the separator no part of the text, an echo piped into a command with no `>` no message, a separator behind a caret or between double quotes splitting nothing, the kind of each record, the `Record` as a plain pair), `is_covered`, `classify` (the three buckets, a message that is test-only and log-only counts as test-only, only a leading log tag on a message of kind `log` hides one, the same tag in a direct `echo`, a prompt or a tagged call does not) and the count line of `main()` through the real command line under `python -I` |
| `test_sysbuild_accept.py` | Item 123, REQ-007.17 and REQ-007.20: `tests/selfapps_sysbuild_accept.ps1` keeps its two literal row ids with their tags, its launch settings (the runner's `HP_`/`PVW_`/`NOINPUT` variables cleared before anything else, the private venv first on `PATH`, the three other tiers failed by decree, both answers Y, `HP_CI_LANE`, a `PUBLIC` of its own that is set before it is recorded and made empty first, closed standard input, a process-tree kill and a 15-minute limit), the floors of the wording row (30 lines, 6 about the build, 4 naming the EXE, 1 exempt: a lowered floor fails) and its own `exit 1` / `exit 0`; each console line the accept row waits for is a live `call :log` or echo line of `run_setup.bat` (the system-build consent, the start of the build, `PyInstaller produced dist\<exe>`, the ready line with the EXE under it) and each declined-path line it forbids still exists; the judging functions (`Find-ConsoleLine`, `Measure-ConsoleLines`, `Get-IsolationProblems`, `Get-AcceptProblems`, `Get-WordingProblems`) run through real `pwsh` in strict mode on synthetic consoles, one red case per comparison, and the wording judge is bridged to the real `tools/exe_wording.py`; the contract-uv-only gating step and its uploads; registry entries and the two `gap:` entries gone from `tests/test_req_shall_trace.py`; synthetic cases prove each rule can fail |
| `test_scan_skip_rows.py` | Item 124, REQ-018.13: `tests/selfapps_runtime_modnotfound.ps1` keeps the rows `self.runtime.scan.skipped` and `.fastpath` with literal ids and the tag, the fixture (three names joined at run time, a sibling file, a standard library name, `HP_TEST_FORCE_INTERACTIVE_PROBE=1` on the second bootstrap of the same folder) and its own `exit 1` / `exit 0`; the helper `tools/runtime_module_scan.py` run the way the batch runs it from the app folder on the fixture's own text (only the package nobody installed is named; the controls without the standard library rule and without the `find_spec` search must show the defect); the batch side of the fast path (`:scan_runtime_missing_module` returns first when `HP_PY` is undefined, `HP_PY` is cleared before the first `:try_fast_exe` and not given a value between, the fast path never calls the scan, `:run_failfast_probe` calls it once); the judges `Get-NamedModules`, `Get-HeadsUpModules`, `Get-ScanSkipProblems` and `Get-FastPathScanProblems` run through real `pwsh` in strict mode on consoles built from the batch file's own echo lines (a scan that named `fcntl` or the sibling module, a scan that never ran, a launch line missing, a discarded EXE, a report or a row on the fast path), one red case per comparison; the real-lane-only gating step and its uploads; registry and shall-list entries; synthetic cases prove each rule can fail |
| `test_visa_scan.py` | Item 124, REQ-008.5 and REQ-008.6: `tests/selfapps_pyvisa_subfolder.ps1` keeps its two scan rows (`self.nivisa.scan.skips`, `self.nivisa.scan.lookalike`) with literal ids at both call sites and their tags, the scan environment (`HP_SKIP_NIVISA`, `HP_SKIP_ENTRY_SMOKE`, `HP_SKIP_EXE_SMOKERUN`, no answer and no lane), the two scenarios before the accepted one, the variables each scenario clears, its older rows and its own `exit 1` / `exit 0`; the five texts the judges read are live `call :log` lines of `run_setup.bat` exactly once and the scanner line is the one `tools/detect_visa.py` writes; the four judging functions run through real `pwsh` in strict mode on synthetic runs (one problem sentence for each comparison, and each comparison silenced in a copy of the script must remove its sentence); the two fixture folders are built from the script's own text and the real `tools/detect_visa.py` runs on them (the deep file alone, answer 2, nothing for the lookalikes, answer 0, a ~ printed as an underscore) and again as copies with one rule broken at a time (a `~` file, a `~` folder, a dot folder, no subfolders, one level only, a prefix for the package), which a judge must report with the file named; the upload patterns of the two scenario logs, the registry entries and the two shalls no longer in `UNTRACED_SHALLS`; synthetic cases prove each rule can fail |
| `test_submodule_row.py` | Item 124, REQ-018.19: `tests/selfapps_runtime_install.ps1` keeps the row `self.runtime.install.submodules` with a literal id and the tag at both sites (the non-Windows skip and the real row), the program (the two names joined at run time, so neither appears in one piece), the scenario call, the control line (the first flag `--hidden-import=<module>` and no `collect`, the same `--onefile --clean --log-level WARN`, the `.uv_env` interpreter), the arguments of the judge equal to its parameters, the check run's own output handed to the judge and its own `exit 1` / `exit 0`; the batch side the control depends on (`:rti_add_hidden` holds exactly the two flags, the rebuild line passes both accumulators); the two judging functions run through real `pwsh` in strict mode on synthetic runs (one problem sentence for each comparison, a control that holds the submodule says the fixture is out of date) and each comparison silenced in a copy of the script must make its wrong run pass, including the unanchored `loaded pytz` test that takes `loaded pytz.reference` for the package; the upload paths of the nine scenario files, the gating step, the registry entry and the shall no longer in `UNTRACED_SHALLS`; synthetic cases prove each rule can fail |
| `test_stop_pause.py` | Item 130, REQ-016.8: `tests/selfapps_stop_pause.ps1` keeps nine literal row ids (Item 135 added `.noinput` and `.nonint`) with their tag at both row sites, the six-line scenario table (name, kind, arguments, extra variable, the stop's own message, exit code), a scrub of the runner's `HP_`/`PVW_`/`NOINPUT` variables that runs before the marker is set, standard input held open, the key, the five-second wait, the process-tree kill and the 240-second limit, the launch file that records whether `STOP_LANE` was defined, the UNC route (token-checked admin-share probe, skip reason) and its own `exit 1` / `exit 0`; each stop message is a live line of `run_setup.bat`; the three ends that already pause (`:success`, `:die`, the usage stop) are the controls and keep it; the four stops of Item 130 (both `Workspace path invalid` exits, the system-folder guard, the REQ-011 pre-flight stop and the two unreachable `errorlevel 11` returns) each have `if not defined HP_NOPAUSE pause` (Item 135: the flag is set from the CI marker, `NOINPUT` or `HP_NONINTERACTIVE`) directly in front of their `exit /b`, with a mutation case per site that names the stop; `Get-StopPauseProblems` runs through real `pwsh` in strict mode on sixteen synthetic runs (one red case per comparison: lane seen, stop message, prompt, order, wait, end after the key, exit code, a prompt in a marker run); the contract-uv-only gating step and its upload; registry entries; the shall is no longer an `UNTRACED_SHALLS` entry; synthetic cases prove each rule can fail |
| `test_picker_wait.py` | Item 133, REQ-002.15 and REQ-002.22: `tests/selfapps_picker_wait.ps1` keeps its two literal row ids with their tags (`REQ-002.15` and `REQ-002.15, REQ-002.22`), the harness's launch settings (a hidden console and an open pipe held by a holder, never `< nul`, the runner's `HP_`/`PVW_`/`NOINPUT` removed from the process and cleared again in the shell, the listing before and after as the verdict, a process-tree stop, a 900-second limit) and its own `exit 1` / `exit 0`; the batch side (`:pick_entry_interactive` is cut by two labels that occur once, the echo line the clock starts at, the `HP_PICK_T=30` setting and the single `choice` line that holds the wait, only the test setting shortens it, the log line directly after the answer the clock stops at, nothing that waits or asks between the two lines, the three signal lines the real run leaves unset, the call site); the judging functions (`Get-CalibrationProblems`, `Get-PickerFacts`, `Get-WaitProblems`) run through real `pwsh` in strict mode on 36 synthetic runs, one red case per comparison and the edge values of each bound; the block that writes a failing row for every id the script did not write when it stopped early, run through real `pwsh` (both written, one, none), and the same block run with a setup that stops (the work folder and the flag scrub sit inside the guard); the contract-uv-only gating step and its uploads; registry entries, the README note and the removed `UNTRACED_SHALLS` entry; synthetic cases prove each rule can fail |
| `test_typed_keys.py` | README REQ-018.42 and .44 to .48: each of the four `set /p` questions that follow a run has the key-discarding line directly in front of its read (the two timed `choice` questions need none, choice.exe discards the pending keys itself); what `tests/selfapps_typed_keys.ps1` needs of `run_setup.bat` (block labels, calls and jumps, the variables that decide whether the console is read, the log lines it looks for); its judging function on synthetic runs; the contract-uv gating step, uploads and registry entries |
| `test_uv_recipe.py` | Item 134: `tests/selfapps_uv_recipe.ps1` keeps seven literal row ids with the tag at the call sites, its own `exit 1` / `exit 0`, the runner scrub, closed standard input (the redirect and the `Close()` each named, the redirect first) and ASCII/CRLF; the contract-uv-only gating step and its four upload patterns (`~recipe.*`, `requirements.txt`, `runtime.txt` and the scenario program `solve_my_probs.py`, forward-slash only); the registry section; the doc exists, is ASCII and holds every recipe the script reads; the judging functions (`Get-RecipeCode`, `Get-ShapeProblems`, `Get-BuildProblems`, `Get-BadRuntimeProblems`, `Get-PinProblems`) run through real `pwsh` in strict mode on synthetic runs, one red case per rule (more than five command lines, no uv first, PVW named, the header edited, the program run, a hard-coded version, a missing EXE, a changed user file, a wrong interpreter, a missing package), and each rule silenced in a copy of the script must make its wrong run pass; the doc's own parse line of the `runtime` recipe is run through `pwsh` on real `runtime.txt` files (`python-3.12.x` reads as 3.12, a file with no version stops the script with `runtime.txt names no Python version`); `Reset-Folder` is run on real folders; `New-RecipeFixture` is run through `pwsh` (a header-only scenario writes only the program, the files a scenario asks for are written, and the first version of the condition, `@($null).Count` is 1, is shown to write a stray `requirements.txt`); `DocSaysAFailedCommandDoesNotStop` holds the doc's Known limits to the fact that Windows PowerShell 5.1 goes on after a failed native command (the claim that the recipe stops is refused, and so is a build check that an EXE left by an earlier run satisfies: the sign is the exit code of the `pyinstaller.exe` line), `DocSaysWhatARunOverwrites` holds the section `What a run overwrites` (`uv venv --clear` deletes an existing `.venv`, PyInstaller replaces `solve_my_probs.spec`) with a pointer from each recipe and a repeat in the limits, and `BadRuntimeBuildExistsLine` runs the script's `$buildExists` line through `pwsh` on real folders (an empty `dist` counts as a build left behind; the folder reaches the driver through the child's environment, so a temporary folder with an apostrophe or a letter outside ASCII in its path works); synthetic cases prove each rule can fail |
| `test_unused_pkg_row.py` | Item 131, REQ-007.12: `tests/selfapps_unused_pkg.ps1` keeps its literal row id and tag at the three row sites, the program (standard library only, the package name joined at run time, the two probe lines), the launch table (the three skip hooks set, the consent answers and `PVW_*` switches cleared, closed standard input), the 14 evidence files with their upload lines and its own `exit 1` / `exit 0`; the judging functions (`Get-UnusedProblems`, `Get-ControlProblems`, `Get-ListingFacts`, `Test-PackageFrozen`, `Get-InterpreterPath`, `Get-Excerpt`) run through real `pwsh` in strict mode on synthetic runs shaped after real PyInstaller listings (124 entries without the flag, 1831 with it), one red case per comparison, and in copies with one comparison silenced at a time (each anchor exactly once, each must change the verdict of its case); the program run on the host with `-I`, with the package present and absent; the batch side (the `Interpreter:` line printed once, the `Pre-build collect-submodules:` log line live, the environment-name derivation, the three skip hooks, plotly on the curated list); the contract-uv-only gating step read from the step itself (its own `if:` line equal to the one expected line, `shell: pwsh`, no `continue-on-error`), its uploads read from the "Upload test logs" step's own `path:` list only (a line in another step's list does not count), the registry entry and that `UNTRACED_SHALLS` no longer lists the shall (it is empty); synthetic cases prove each rule can fail, thirteen of them on workflow copies with one rule broken at a time |
| `test_warnfix_pypi_row.py` | REQ-005.9: `tests/selfapps_warnfix_pypi_name.ps1` keeps its literal row id and tag at the three row sites, the program that imports cv2 and its old pin, the registry entry, a gating contract-uv step and the uploaded evidence; `run_setup.bat` calls `:warnfix_pypi_names` between `~parse_warn.py` and the repair dispatch for every provider but conda, and its body swaps opencv for opencv-python; its judge `Get-WarnfixPypiProblems` runs through a real pwsh on synthetic runs, one red case per rule (the pin installed, the conda name asked for, opencv-python not installed, the EXE failed, no program line, state not ok, a non-zero exit, a timeout) |
| `test_noprompt_signals.py` | Item 135, REQ-007.19, REQ-014.4, REQ-016.8 and REQ-020.3: in `run_setup.bat` every live `pause` reads `HP_NOPAUSE`, which is cleared once and set from `HP_CI_LANE`, `NOINPUT` and `HP_NONINTERACTIVE` (one line each) before the first pause and set nowhere else; the four consent gates (System Python, system-Python build, cascade, damaged conda) each test `NOINPUT` and `HP_NONINTERACTIVE` between their label and their keyboard read and take their existing no-answer path; the ten Windows rows that prove it (`self.stoppause.noinput|nonint`, `self.ux.system.gate.noinput|nonint`, `self.sysbuild.noinput|nonint`, `self.cascade.noinput|nonint`, `self.corrupt.conda.real_noinput|real_nonint`) are named by their scripts and listed in every baseline that lists their CI-marker sibling; synthetic cases prove each rule can fail |
| `test_item137_rows.py` | Item 137: the shalls REQ-001.3, REQ-005.14 and REQ-009.27 to .30 and their rows. The judging functions of `tests/selfapps_envsmoke.ps1` (`Get-ProgressProblems`, the long steps are announced in order) and `tests/selfapps_pvw_overrides.ps1` (`Get-PyExeValidProblems`, `Get-PyExeInvalidProblems`, the `PVW_PYTHON_EXE` override) run through real `pwsh` on synthetic runs, one red case per comparison; the console texts they look for are live lines of `run_setup.bat`; the rows keep literal ids and tags |

### Static harness (Windows-only, requires PowerShell)
```batch
run_tests.bat
```
Runs `tests/harness.ps1` which validates NDJSON output structure and counts pass/fail.

### Dynamic tests (run automatically by CI)
Triggered when `~bootstrap.status.json` reports `state=ok`. Runs `tests/dynamic_tests.bat`
or `tests/dynamic_tests.py` if present. See README.md section Dynamic test rules.

### Adding new tests
- Python unit tests: `tests/test_<topic>.py`
- PowerShell scenario tests: `tests/selfapps_<scenario>.ps1`
- Wire new PS scenarios into `tests/harness.ps1` (NDJSON rows) and `batch-check.yml` job steps.
- A new numbered README shall: tag the row that proves it (`req = 'REQ-nnn.m'`, a literal at the call site), or add
  an `UNTRACED_SHALLS` entry in `tests/test_req_shall_trace.py` that says what is missing.

---

## Tools Directory

The `tools/` folder holds standalone helpers for CI and development. Add new helpers here
rather than embedding non-trivial logic inline in `.yml`, `.bat`, or `.ps1` files.

```bash
# Validate delimiter balance
python tools/check_delimiters.py run_setup.bat
python tools/check_delimiters.py .            # all supported files

# Validate YAML workflows
python tools/check_workflows_yaml.py

# Apply a patch (dry-run first)
python tools/apply_patch.py patch.diff --dry-run
python tools/apply_patch.py patch.diff
```

`tools/inline_model_fix.py` is called by CI only. It stages context, calls the OpenAI
Responses API, extracts a fenced diff, and applies it via `tools/apply_patch.py`.

---

## Common Pitfalls

- **Batch special characters**: `&`, `%`, `^`, `!`, `~` in variable values require quoting
  or escaping. `%` in particular must be doubled (`%%`) inside `for` loops.
- **`pipreqs` misses runtime deps**: static analysis cannot see plugin-style imports like
  `pandas.read_excel` needing `openpyxl`. See README.md section Dependency strategy.
- **PowerShell `-or` / `-and`**: outside a conditional, these are parsed as parameter names
  and produce cryptic "parameter name 'or'" errors. `check_delimiters.py` flags these.
- **YAML multi-line `run:` blocks with PowerShell**: indentation and quote nesting interact.
  Test modified YAML with actionlint before committing.
- **Line endings**: if you edit `.bat` or `.ps1` files with a LF-only editor, git corrects
  them on commit per `.gitattributes`, but local execution may fail before the commit.
- **conda defaults channel**: any conda command without `--override-channels -c conda-forge`
  risks pulling from defaults, which violates the repo policy.
- **Tilde-prefixed files in gitignore**: `~setup.log`, `~bootstrap.status.json`, etc. are
  never committed. Do not remove the tilde prefix.
- **Extra packages after requirements.txt edits**: packages removed from requirements.txt
  are NOT uninstalled from the conda env (harmless, documented). Only affects the lock/state
  fast paths.

---

## Dependency Strategy (summary)

`pipreqs` is discovery only. `requirements.txt` is a hint, not authority. conda-forge is
truth. See README.md section Dependency strategy for the full explanation including the PIL/pillow
and cv2/opencv mapping limitation.

---

## Dependency Discovery: pipreqs pin rationale (as of 2026-06-18)

**pipreqs is pinned to 0.4.13, NOT 0.5.0 -- do not "upgrade" this pin.** 0.5.0 hard-caps
`Requires-Python <3.13` (via its Jupyter-scanning `ipython==8.12.3` dependency), which would
silently disable pipreqs entirely on this bootstrapper's always-latest-conda-forge-Python target
and fall every run back to warnfix; 0.4.13 has no upper Python cap and runs fine on 3.14. The
only feature lost by staying on 0.4.13 is `.ipynb` scanning, already non-functional on latest
Python since 0.5.0 can't run there anyway. Full version-comparison rationale in
`docs/agent-closed-backlog.md`'s "Dependency Strategy Rationale" reference section. The
`pipreqs.flags` CI gate validates invocation flags only, not the pinned version -- it does not
authorize changing 0.4.13; the setup log line `[INFO] pipreqs <ver> installed successfully`
confirms pipreqs is active on a given run.

## Dependency Discovery: pipreqs invocation (bootstrap determinism)

**pipreqs is invoked via `python -m pipreqs.pipreqs`, NOT the console script.** Deterministic
(no PATH/activation dependency) and safe only because pipreqs is permanently version-pinned
(0.4.13), making its internal module structure stable by contract -- the exact tradeoff this
repo's Bootstrap Architecture Principles (below) codify generally. See `run_setup.bat`'s own
invocation comment (search `python -m pipreqs.pipreqs`) for the in-code pointer, and
`docs/agent-closed-backlog.md`'s "Dependency Strategy Rationale" reference section for the full
constraints/comparison writeup.

## Dependency Discovery Fallback: warnfix (secondary safety net)

If pipreqs install ever fails (e.g., a future Python drops a stdlib API pipreqs needs, or docopt/yarg
cannot build), the bootstrapper still falls back to `warnfix`:
1. PyInstaller builds the EXE (static analysis finds many imports)
2. Read the `warn` file (list of modules PyInstaller couldn't find)
3. Parse warn file via `parse_warn.py`: extract top-level, delayed, and conditional imports
4. Filter modules warnfix must never install as an application dependency: a generic
   `if mod.startswith("_"): continue` rule drops leading-underscore internals by name pattern
   alone; the `SKIP` frozenset additionally covers packaging/import-machinery internals
   (`pkg_resources`, `distutils`, `setuptools`, `importlib`+submodules), `collections` (+`.abc`),
   Unix-only platform modules absent on Windows, and Python-2-only stdlib shims (`cStringIO`,
   `StringIO`) that still surface via real packages' own Python 2/3 compat code. Every `SKIP`
   entry is covered automatically by
   `tests/test_parse_warn.py::ParseWarnFileEdgeCasesTest::test_every_skip_entry_filtered_in_realistic_warn_line`
   -- no separate test needed per addition. Full per-group rationale and the real CI evidence
   (`self.layered_e2e.chain`) that motivated the Unix-platform and Python-2-shim groups in
   `docs/agent-closed-backlog.md`'s "Dependency Strategy Rationale" reference section.
5. Install detected missing packages via conda or pip
6. Rebuild EXE
7. Retry interpreter smoke test

**Warnfix coverage:** Warnfix detects and handles:
- [x] Top-level imports (e.g., `import colorama`)
- [x] Delayed imports (e.g., `def load(): import requests`)
- [x] Conditional imports (e.g., `if sys.platform == 'win32': import winreg`)
- [ ] Optional/try-except imports (intentionally skipped, guarded by try-except)
- [ ] Dynamic imports (e.g., `importlib.import_module(name)`)

**User recommendation:** For Python 3.13+ or to avoid fallback latency, provide explicit dependencies:
- **Option 1:** Add `requirements.txt` (comma-separated or newline-separated, any format pip understands)
- **Option 2:** Add `pyproject.toml` with `[project]` section and `dependencies` field (PEP 508 format)
- **Option 3:** Add PEP 723 inline metadata: `# /// script` block at the top of your `.py` file (Python 3.11+)

See README.md section Dependency strategy for full details.

---

## Bootstrap Architecture Principles

This system prioritizes **deterministic execution during bootstrap** over packaging purity --
these six principles govern tool invocation, dependency handling, and error handling in
`run_setup.bat` (the pipreqs invocation strategy above is the canonical worked example):

1. **Bootstrap reliability > API correctness.** A feature depending on "maybe PATH is set" or
   "activation might work" is invalid for bootstrap paths -- determinism is non-negotiable.
2. **Never depend on console scripts during bootstrap** (`pipreqs`, `pytest`, etc. all require
   `Scripts/` on PATH and activation state neither is guaranteed) -- use explicit interpreter
   paths or direct Python APIs instead.
3. **All execution must be interpreter-anchored**: every tool invocation roots in an explicit
   Python executable path (`%HP_PY%` or `%CONDA_PREFIX%\python.exe`), never PATH/activation.
4. **Pinned dependencies are assumed stable** -- for a version-frozen tool (pipreqs 0.4.13),
   relying on its internal module structure as stable by contract is an acceptable coupling.
5. **Bootstrap must fail fast and explicitly** -- no silent fallbacks unless explicitly logged.
6. **Non-obvious decisions must be self-documenting** (e.g. `python -m pipreqs.pipreqs` instead
   of `pipreqs`) so a future maintainer isn't tempted to "fix" it incorrectly.

---

## Iteration Loop Rules

See **AGENTS.md** section Iteration Contract for the full policy. Key points:

1. Freeze scope for the current loop -- new requirements go to backlog.
2. Fix CI first (pipeline/config), then test errors, then test assertions, then product code.
3. After going green, verify no false positives.
4. Implement exactly ONE missing feature slice per loop.
5. Add exactly ONE missing test per loop.

---

## Active Backlog

Items deferred to future loops. This list is for genuine future work -- a decision already made,
a fact confirmed with no action needed, or a recurring/periodic check belongs in
`docs/agent-closed-backlog.md`'s "Known Findings" section, `docs/agent-lessons-learned.md`, or
"Periodic Maintenance Checks" below instead; a promising idea deliberately shelved pending a
specific, named trigger belongs in "Cold Storage" below instead of here (see that section's own
scope note for the distinction from this one). Item numbers are informal labels for
cross-referencing within a session or PR, not a guaranteed-unique ID scheme -- pick anything that
looks free in the list below when filing a new item; do not cross-check it against
`docs/agent-closed-backlog.md`'s history first, and do not renumber an item if it later turns out
to coincidentally repeat an older, already-closed item's number. (Owner decision 2026-07-31, see
`docs/agent-closed-backlog.md`'s Known Findings section: the earlier renumber-on-collision
convention was more rigor than a plain-text backlog needs -- a real uniqueness guarantee belongs
in an actual issue tracker, e.g. GitHub Issues, not a hand-maintained numbering scheme here.)
Once an item is fully resolved it is removed from here entirely and archived (keeping its
original number) in `docs/agent-closed-backlog.md`, which is why the numbering below does not
start at 1 and has gaps. **If this list is currently empty, state that explicitly in large bold
text (see below) rather than leaving the section silently blank** -- an empty section with no
marker is easy to mistake for a rendering glitch or an accidental deletion; an explicit statement
is not.

**House rule: a blocked item needs a registered, traceable question, not just prose.** If an
item's remaining work is blocked on the maintainer's own decision, access, or input -- not on
further agent implementation -- it must have a corresponding entry in `docs/open-questions.md`
naming exactly what decision/access is needed, added in the SAME commit that identifies the item
as blocked. Describing the blocker only in this file's own prose is not enough: `docs/open-questions.md`
is the one place designed to be scanned for "what does the agent need from you"
without reading the whole backlog, and a blocker that exists only here is easy for both the
maintainer and a future agent to lose track of. Once the maintainer answers, remove the question
doc entry and fold the outcome into wherever it belongs (this file, the interconnect/lessons-
learned docs, etc.) -- see `docs/open-questions.md`'s own header for that half of the convention.
Conversely, an item with genuinely nothing left to implement -- a standing procedure now proven
working, a decision already made and acted on, a fact confirmed with no action needed -- does not
belong here at all regardless of whether it once looked open; close it out per the general rule
two paragraphs up, and if it documents a reusable procedure, give that procedure a permanent home
(`docs/agent-lessons-learned.md`, an existing process section) rather than leaving it implied only
by a now-closed backlog entry.

Items 35-46 below stem from a 2026-08-09 Opus 5 release-readiness deep dive of `run_setup.bat`'s
default (zero-flag, double-click) Prime Directive path, scoped to the most common real user runs
-- first run and every repeat run -- with findings cross-checked against real CI evidence and this
repo's own docs before filing (see chat history for the full report). Overall verdict from that
review: **yes, with caveats** -- the golden path is confirmed working end-to-end on current `main`,
none of the findings below are recent regressions (all pre-date the last several weeks of merges),
but several represent real gaps worth closing before calling the path fully release-ready.

- **Item 35: systematically promote non-gating CI lanes/checks and inert NDJSON rows to real
  gating status -- EXTREME CAUTION, one lane/row per slice, diagnostics-site publish must never
  be blocked.** Goal: for every lane/row that is genuinely real (not a placeholder) and
  demonstrably non-flaky, make it capable of turning CI red for real, so "CI is green" stops being
  a partial truth for any lane or row this repo ships.

  **Known inventory to work through (re-derive against current state at slice time)**: non-gating
  lanes at the PER-LANE level -- `cache`, `justme-test`, `uv`, `contract-uv`, `contract-uv-fail`,
  `uv-dl-fallback` (the last three are explicitly load-bearing as non-gating, since they simulate
  failure/contract scenarios that intentionally diverge from a normal run -- re-verify that
  reasoning still holds before excluding them, don't just carry the text forward) still have no
  required-status-check of their OWN -- but since the "Enforce aggregate self-test verdict" gate
  below aggregates all 8 lanes, a real failure in any of them blocks a merge via the aggregate
  check even though the individual lane still shows non-required in the PR checks UI (the step is
  real since 2026-10-24, see "Aggregate gate" below). "Non-gating" in this item means "has no
  required check of its own", not "cannot block a merge." `ndjson-registry-check` (the doc/code sync
  job; gates since the Item 35 registry slice, see "Registry check gate" below); inert/never-fired NDJSON rows with zero real-CI observation confirmed via
  `docs/agent-ndjson.md` -- `self.dll_bundle.recover` (see Item 37), `self.failfast.probe`,
  `self.exe.smokerun` (audit for others, these three are only the confirmed set); the real
  interactive `set /p` prompts and `pause`/`HP_INTERACTIVE_RUN`'s natural un-forced state, neither
  ever exercised in any CI configuration at all (lower priority -- already mitigated via forced-
  branch tests, just not the ambient real-user condition).

  **Row added 2026-10-09 (Item 62)**: `self.pep723.writeback.roundtrip` (`selfapps_pep723_writeback.ps1`,
  `uv` lane, real uv writes the header and the next run must read it back) was green on its first
  full run (`37938844739`). It gates through the aggregate check like every other row now.

  **Non-negotiable constraint: the diagnostics-site-publish job must never be blocked or skipped
  by this work.** `publish_diag`'s `if: ${{ always() }}` / `needs: [selftest, selftest-gate,
  model-quick-fix]` guard already covers this -- any change to the job graph as part of this item
  must re-verify that `needs:` list still covers the right jobs and `if: always()` still applies,
  empirically (not just by reading the YAML) the first time `selftest-gate` actually goes red in
  practice.

  **A DIFFERENT, more specific gap in this same guarantee was found and fixed 2026-08-30, prompted
  by a maintainer question about whether Pages publishing was truly guaranteed.** Job-level
  `if: always()` only makes the JOB start regardless of `needs:` outcomes -- it does NOT make every
  STEP inside the job run regardless of an earlier step's failure (GitHub Actions gives every step
  an implicit `if: success()` unless it declares its own condition, which a genuine, not just
  skipped, prior-step failure turns false). Two of `publish_diag`'s own early steps -- "Checkout
  repository" and "Prep site directories" (the step that actually creates the `_site`/`.nojekyll`
  skeleton) -- had no explicit `if:` at all. Had either genuinely failed, everything downstream
  would still have attempted to run (nearly every later step in this job already carries its own
  `if: always()`, and the deploy steps' own `event_name`/`outcome`-gated conditions already bypass
  the default `success()` chaining too), but `_site` itself would never have been created, so
  "Upload Pages artifact" would fail for real (path doesn't exist) rather than the deploy simply
  being skipped or attempted against a thinner site. Fixed by adding `if: always()` to those two
  steps plus three more found lacking it for consistency ("Record iterate artifact status",
  "Fetch batch-check artifacts", "Append job summary" -- lower-stakes, since everything after them
  already had `always()`, but leaving them inconsistent was pointless risk). **Clarifying the
  causal story, since it wasn't quite what was suspected**: the widespread `continue-on-error`/
  `exit 0` patterns scattered across the OTHER jobs in this file (the non-gating matrix lanes, a
  handful of optional sub-steps) are NOT what protects Pages publishing -- `publish_diag`'s own
  `if: always()` at the job level already guarantees it starts regardless of whether `selftest`/
  `selftest-gate`/`model-quick-fix` succeed OR fail, with no dependency on those jobs being lenient
  with themselves. Those other patterns exist for unrelated reasons already documented under this
  repo's own CI lane policy (see "CI Overview" and the "CI lane gating maturity" periodic check).
  One inherent, unfixable-via-YAML platform limit remains: `always()` does not run a job if the
  whole workflow run itself is cancelled or the runner dies outright -- accepted as an unavoidable
  GitHub Actions characteristic, not a gap in this repo's own control.

  **The wider version of this gap is closed (Item 100, 2026-11-06).** Other `publish_diag` steps (`Package iterate logs
  archive`, `Mirror iterate logs into site bundle`, `Normalize iterate artifact layout`, `Publish diagnostics index`, the
  Pages upload) read `steps.prep.outputs.ARTIFACTS`/`DIAG`/`SITE` directly; if "Prep site directories" failed in its mkdirs
  (a full disk, the 19236437263 case) it had written no outputs yet and they resolved to malformed paths (`"${EMPTY}/iterate"`
  became `/iterate`). The step now writes all four outputs BEFORE anything that can fail, so no per-consumer guard is needed;
  `tests/test_publish_diag_prep.py` runs the step through pwsh with a refused folder name and pins the order.

  **"Gating" is a GitHub branch-protection setting, not a YAML edit.** This repo's actual merge
  gate is GitHub's native required-status-checks list on the default branch's protection rule
  (`pr-automerge.yml` delegates entirely to it, no custom required-check logic lives in this repo's
  own workflow code). Removing a job's `continue-on-error: true` is a necessary prerequisite but
  NOT sufficient -- someone with repo-admin access must also add the check's exact name to that
  list. Each slice's real deliverable is prove-readiness-then-flag-for-the-branch-protection-
  change (or make it directly, if the acting agent has that access) -- a YAML edit alone is never
  "done."

  **Aggregate gate: real since 2026-10-24 (criterion C6).** `selftest-gate` ("Aggregate self-test verdicts", a
  required check) aggregates the eight lanes' `lane_verdict.json` files through `tools/aggregate_selftest_verdicts.ps1`,
  fail-closed (a missing, unexpected or duplicate lane is `has_failures` on its own), and its "Enforce aggregate
  self-test verdict" step now `exit 1`s on `has_failures == 'true'` with no `continue-on-error`. So ANY row with
  `pass:false` in ANY lane (`cache`, `uv`, `justme-test`, `contract-uv`, `contract-uv-fail`, `uv-dl-fallback` included)
  turns that check red and holds auto-merge; the Pages publish and the iterate gate still run (`publish_diag` and
  `model-quick-fix` keep `if: always()`). A row that records a finding and not a failure must write `pass:true` plus a
  `details` flag (`self.nuitka.cachesafety` uses `inconclusive`); the per-lane verdict ignores nothing else.
  `tests/test_aggregate_gate.py` pins the step (no `continue-on-error`, its `if`, the lane list equal to the matrix,
  the `always()` jobs). Proof, run `40123300274` (a throwaway red row in `contract-uv-fail`, since removed): the
  aggregate job failed at that step while `model-quick-fix` and the Pages publish still ran and succeeded. All eight
  lanes were red in that run (the guard test fails while the probe is in), so it shows the step fails the job and the
  publish survives it; that a single failing lane is enough is shown by the fixtures in
  `tests/test_aggregate_selftest_verdicts.ps1`.
  **Consequence to know**: upstream drift on a provider-dependent `uv`-lane row (a new Python, uv or Nuitka release;
  Item 80 was five such rows for two days) now holds every PR until the row is fixed or its pass condition is
  corrected; do not skip or relax a row to get green (AGENTS.md). First case seen: `self.ux.connectivity.online` (a live-network row) went red on `uv-dl-fallback` in run `41034407669` when the
  runner had no internet for a moment; the scenario now repeats up to three times, only on the product's own offline line. The history (the 2026-08-30 revert on PR #471, the
  cascade and warnfix reds fixed by PR #491, the `cache` smokerun artifact, the soak evidence) is in
  `docs/agent-closed-backlog.md`, "Item 35 aggregate gate history".

  **Registry check gate (2026-10-30).** `ndjson-registry-check` compares `docs/agent-ndjson.md` with the row ids the
  code emits; its exit code is that static comparison alone (the observed-row list in its report never affects it), so
  it cannot fail from a network or provider problem and needed no further soak. The job lost `continue-on-error`, and
  because its own check is not a required status check (a branch-protection setting, the maintainer's), the same
  comparison also runs as a unit test of the real repository inside `self.pytest.unit`, which the aggregate gate
  already holds a PR on in every lane. `tests/test_aggregate_gate.py` pins both halves. A new or removed row now needs
  its `docs/agent-ndjson.md` line in the same PR, or `self.pytest.unit` and the registry job go red.

  **Expected-row baseline (Item 98, 2026-10-31).** The gate used to see only rows that were written: a row that never
  appeared (a script that crashed before its first row, a step that stopped running; Items 84 and 95) could not be red.
  `tests/expected_rows/<lane>.txt` now lists the ids each lane must write before `run_tests.bat`, and the selftest-gate
  job runs `tools/check_expected_rows.py` over the lane NDJSON it downloads; a missing id, a lane with no results or a
  check that cannot run sets the same `has_failures` the enforce step reads. A PR that removes or renames a row edits its
  list in the same change (`tests/test_expected_rows.py` says which). Cache-lane infrastructure skips waive only that
  lane's list. Mechanics and rules: `docs/agent-interconnect.md`, "Expected-row baseline".
  **Post-harness half (Item 104, 2026-11-06).** `harness.ps1` deletes and rewrites `tests/~test-results.ndjson`, so the
  harness `batch.*` rows, `self.stub.*`, `entry.helper.ok` and the rows `selftest.ps1` and `selftests.ps1` write in
  `run_tests.bat` are in no pre-harness snapshot and the first lists could not see them (about 119 ids per lane). A second
  small artifact (`post_harness_rows-selftest-<lane>-<run>-<attempt>`, uploaded right after "Append matrix mode meta row")
  carries that file, `tests/expected_rows_post/<lane>.txt` lists the ids, and the same job runs `check --stage post`
  with its own fail-closed exit code (`$postRc`) ANDed into the same `has_failures`. Item 103 (same day) added the 10 ids
  Items 94a and 94b put in the `real` and `conda-full` pre lists, which nothing had regenerated.

  **Process discipline for every future slice in this item**: (1) one lane/row at a time --
  confirm the mechanism is genuinely real and non-flaky, let the full 8-lane matrix run to
  completion several consecutive times before treating it as proven, only then take the gating
  step; (2) no shortcuts on "let CI run to completion" -- a partial or cancelled run never counts;
  (3) this soak applies to PROMOTING an existing non-gating lane or row, not to a new test: a new test
  gates from its first run and a red one holds auto-merge (see AGENTS.md, "New tests gate immediately").
  `docs/agent-ndjson.md`'s own notes on each currently-inert row already diagnose why it's inert;
  `docs/agent-closed-backlog.md`'s Item 19 entry is relevant prior art for the `cache` lane's own
  non-gating history.

- **Item 37: `self.dll_bundle.recover`'s visibility fix is confirmed via real CI (PR #452); its
  promotion out of `continue-on-error` (or the whole `cache` lane's) remains open, tracked as an
  Item 35 slice, not implemented independently.** The DLL-bundling repair loop's own NDJSON row
  previously never fired in any real CI run at all -- `selfapps_layered_e2e.ps1`'s sub-bootstrap
  ran with `HP_NDJSON` unset. Fixed by setting `HP_NDJSON` there (pointed at the same shared
  `~test-results.ndjson` the test's own rows already use, restored in `finally`) and diffing the
  file before/after to record (since 2026-10-11 the sub-bootstrap writes a private
  `~layered_e2e_sub.ndjson` and the test forwards the rows, see Item 35), as an informational
  `details` field on `self.layered_e2e.chain`
  (deliberately NOT folded into that test's own pass/fail, so a wiring hiccup can't turn an
  already-proven test red). Confirmed via a real published diagnostics artifact: the row fired
  TWICE with `state:"repaired"` in one run. One confirmed run is not yet the "several consecutive
  runs" Item 35's process requires before considering promotion -- that decision is a live next
  step for a future loop.

- **Item 46: `:die`'s `exit /b` lets most call sites continue executing afterward, producing
  repeated `pause` prompts and further doomed work instead of a single clear stop -- batched,
  proven-shape-at-a-time remediation, NOT a small slice.** See `docs/agent-lessons-learned.md`'s
  `:die` entry for the core mechanism (execution continues past `call :die`; `HP_BOOTSTRAP_STATE`
  is set at the source so the status file stays honest regardless).

  **Maintainer decision (2026-08-21)**: continue the current approach -- goto-based stopgaps to the
  nearest safe sink, batched by proven shape across several PRs -- rather than a global `HP_FATAL`
  flag or converting `:die` itself to a genuinely process-halting `exit` (drop `/b`). The latter is
  a plausible SEPARATE future effort once the batch inventory shrinks further, not folded into this
  ongoing work -- see `docs/plan-die-fatal-remediation.md` for the full batch trace/risk
  classification and `docs/agent-lessons-learned.md`'s `:die` entry for the one existing test
  contract (`tests/selfapps_entrysmoke_no_interpreter.ps1:171`) that change would need to update
  deliberately.

  Two non-pausing treatments exist for different shapes of `:die` site: `:warn_build_incomplete`
  (a genuinely NOT-doomed case -- real verification work still follows) and a straight `goto` to
  the nearest safe re-entry point (a genuinely doomed chain, where nothing useful follows). Not
  every `:die` site qualifies for either -- classify doomed-vs-not-doomed before converting a new
  one.

  **Status**: Bucket B (3 PyInstaller-build-failure sites -> `:warn_build_incomplete`) and Bucket A
  Batches 1/2/3/5/6 plus one Batch-4 site are merged (PR #468, a same-session follow-on, and PR #528
  for Batch 6). Batch 6 needed no coordination flag: both callers of `:try_conda_install` go on (the
  main flow with the next provider, the cascade with the uv build), so `:tci_both_failed`'s two
  `call :die` became `call :log` with the same text and the end-of-run routine (state `error`, lock
  released, key press) no longer runs in the middle of a run; rows `self.conda.installfail.*`.
  **Batch 4's other six sites are done (PR #531, 2026-11-14)**: they were reclassified as benign in the first pass
  because the continuation is harmless, but the `:die` itself released the lock, forced state `error` and waited for a
  key press in the middle of the run. Each now logs one `[WARN]` (the dependency list copy an `[ERROR]` with state
  `error` kept) and goes on; rows `self.softfail.*` (`tests/selfapps_die_writefail.ps1`). **Still open**: candidate (c),
  converting `:die` to a genuine halt, deferred per the maintainer decision above. A
  known, unfixed, near-zero-exposure quirk surfaced along the way: `:after_env_skip` writes
  `state=ok` unconditionally regardless of an earlier `call :die` in the same run
  (`HP_CI_SKIP_ENV` is test-infrastructure-only). Full detail:
  `docs/plan-die-fatal-remediation.md`'s "Implementation Status" section.

- **Item 97 follow-ups: the repair loop's first pass shipped (PR #522) and follow-up (a) shipped (PR #542); the extras below are NOT built and none is blocked.**
  `:hidden_import_consent` (README REQ-018.2 and REQ-018.9) asks ONE question per bootstrap before the `--hidden-import`
  repair loop's first extra start of the program: default No after 30 seconds; no wait and no repair under `NOINPUT`,
  `HP_NONINTERACTIVE` or `HP_CI_LANE`; `HP_PVW_KNOWN_IDEMPOTENT` counts as consent; `HP_TEST_REPAIR_ANSWER` answers for the CI
  scenarios about the repair itself. What shipped, with the red and fix run ids: `docs/agent-closed-backlog.md`, "Item 97
  first pass" (Item 96, which removed the failure hint's own re-run, is next to it) and "Item 97 follow-up (a)" (the loop reads the
  check run's saved `~run.out.txt` and `~run.err.txt` first, asks only when the error names a package that can be added, and so
  needs no start to learn the error). Left, each its own slice: (b) a third answer, "do not ask again for the next N runs", on the consent gates; (c) `HP_PVW_KNOWN_IDEMPOTENT`
  skipping the other four elective offers too (today it skips only this question, and `PVW_BUILDER=both` skips the
  optimized-build question); (d) the maintainer's idea of 2026-10-31: ONE up-front, timed consent question (default No, the
  same timer as the others) instead of the questions that come later in the run, whose Yes acts like
  `HP_PVW_KNOWN_IDEMPOTENT`, and whose text says why a second run can happen at all (a failure that may be a false failure)
  and the idempotency risk in a sentence or two; the maintainer asked me to review it once this has settled and to build it if
  I think it is good. (d) needs (c) first, since its Yes has to be honored by every gate.

- **Item 110, slice (b) only: `tools/exe_smokerun.ps1` stops only the process it started, not the program below it (found by
  Item 106's `self.repair.cap`; slice (a), the optimized build's verification line, was fixed by `self.optbuild.cap`, see
  `docs/agent-closed-backlog.md`).** A PyInstaller onefile EXE is two processes and `Process.Kill()` ends the bootloader only. A silent
  program that the smoke runner force-stops after 30 seconds leaves the program below the bootloader running, and its loop then polls
  both pipes until they reach end of file and ends with an unlimited `WaitForExit()`, so unlike slice (a)'s line its reads are NOT
  bounded: while the program below keeps the pipes open the runner does not return, and the last-chance offer's window question may rely
  on the window staying open, so decide that first. Not built: no README
  shall names the whole tree ending for it (REQ-018.6 is about when the run ends), and a change needs a row first. Item 124's
  `self.launch.cap.silent` already runs the silent case through the real runner and records whether the program outlived the stop
  (`programSurvivedStop`, not judged); it measures the bootloader's own life from the runner's Process ID line. Next step: a scenario
  like `tests/selfapps_optbuild_cap.ps1` (a silent window program), then the same `taskkill /F /T`. Details:
  `docs/agent-interconnect.md`, "The cap on each of the loop's runs" and "The 30 second cap is read from that Process ID line".

- **Item 136: real-world programs in CI (`tests/selfapps_realworld_programs.ps1`, contract-uv lane, gating).** The
  maintainer asked for real code from outside the repository, "simple but powerful": small GitHub projects, quick forum
  scripts and messy beginner code. The programs are vendored under `tests/fixtures/realworld` (sources, commits and licenses
  in its `SOURCES.md`). Decided 2026-12-18: each program the bootstrapper cannot handle yet runs as a known issue
  (`-KnownIssue @{ fix; state; match }`), whose row passes only while the run fails the recorded way and turns red when it
  succeeds (`knownIssueFixed`) or fails another way; each gets its own fix PR (red test first), which flips its row by
  deleting the `-KnownIssue` argument and the name in `KNOWN_ISSUES` of `tests/test_realworld_fixtures.py`. First runs
  50218579852 and 50244282933: `xml_to_json`, `cli_todo_click`, `random_digit_spaces` and `progress_bar_unicode` pass;
  known issues: `pyjokes_repo` (package in a subfolder, REQ-002 scans one folder; state `no_python_files`),
  `ascii_art_opencv` (old pins fail, repair installs `opencv` not `opencv-python`, the EXE dies on `No module named 'cv2'`
  yet the run ends state ok), `guessing_game_input` (piped answers never reached the EXE run, EOFError; likely read by a
  discovery helper) and `notepad_ansi` (cp1252 file stops at REQ-021 as a syntax error, state error). All eight rows were
  green in run 50561578518 and are listed in `tests/expected_rows/contract-uv.txt` (Item 98), so a run that stops before
  writing them turns the gate red. **Since the fix PRs merged**: the first three are must-pass rows, and `notepad_ansi`
  stays a known issue on purpose (the run stops and says the file is not saved as UTF-8, REQ-021.7).

### Items 64-78: Aug-Sep 2026 real-user field report (filed 2026-10-08; Items 62, 63, 64, 65, 66, 67, 68, 70, 71, 72, 73, 74, 75, 76, 77, 78, 80 and 81 shipped, see `docs/agent-closed-backlog.md`)

Ranked by default-path impact. Evidence, root causes, fix shapes, the CI proof each needs, and
the "already fixed / do not add" list are in `docs/plan-field-report-2026-10.md`; read it before
starting any of these. No maintainer decisions are open. Q1-Q11 are decided or retired (see Items 65, 66, 67, 69, 71, 76 and 78).
The maintainer cannot hand-test, so every item ships with a Windows CI scenario that reproduces
the original symptom (see that doc's "CI-first testing policy").


## Cold Storage (promising ideas, deliberately shelved -- revisit only if a named trigger fires)

Moved to `docs/agent-cold-storage.md` (2026-07-31, to reduce this file's per-session context
footprint -- see that file's own header for why). Real, technically-sound ideas that are NOT
being pursued right now, each gated on a specific, checkable trigger -- not "eventually," not
"never," but "only if X happens." Check that file before proposing something that might already
be a deliberately-shelved idea, and before assuming a gap is unnoticed rather than intentionally
parked.

## Periodic Maintenance Checks (recurring, quarterly)

This section is for checks that need to be **repeated on a schedule** because they track
externally-moving state (GitHub's own ecosystem, CI lane maturity, upstream project health) --
not one-time backlog items. Each entry keeps only the *most recent* scan's date, findings, and
going-forward notes; overwrite in place rather than appending a history.

**Directive: re-run this checklist and update every entry below every 3 months** (calendar
quarters -- Jan/Apr/Jul/Oct). Quarterly comfortably covers GitHub's own deprecation cadence
(Actions runner/Node-version changes are typically announced 6-12 months ahead) without letting
findings go stale for a full year. This is the standard mechanism for scheduled recurring
maintenance in this repo -- prefer adding a new dated entry here over inventing a new backlog
item for something that will need re-checking indefinitely. A quarterly Claude Code Remote
trigger ("Python_vs_Windows quarterly maintenance scan", cron `0 9 1 1,4,7,10 *`, fires a fresh
session each time) pokes a session to run this checklist and open a docs-only PR with the
update; if that trigger is ever missing or misfiring, recreate it with the same name/cadence
rather than relying on manual memory.

### GitHub Actions / CI health (action pins, deprecations, lint)

- **Last scanned**: 2026-10-30 (Item 90 bumped the pins by hand: `codeql-action` in PR #508, the other five in PR #513).
- **Findings**: every pinned action is on its latest major. Latest releases read from each action's GitHub releases
  page on 2026-10-30 (the page shows day and month, no year, so read these as indicative): `checkout` 7.0.1,
  `cache` 6.1.0, `upload-artifact` 7.0.2, `download-artifact` 8.0.2, `github-script` 9.0.0, `codeql-action` 4 (the run
  of PR #508 logged `CODEQL_ACTION_VERSION: 4.39.1`). `configure-pages@v6`, `upload-pages-artifact@v5` and
  `deploy-pages@v5` were current on 2026-10-24 and were not re-read. The 2026-07 sweep that called every pin current
  was wrong (`upload-artifact` v7 had shipped in 2026-02). The artifact actions' majors change behavior CI relies on
  (artifact naming, `merge-multiple`, hash checks: `download-artifact` v8 fails a step on a digest mismatch), so
  those bumps were read in CI, not only merged. **Dependabot was inert for ten weeks because of one mistyped
  option**: `.github/dependabot.yml` (2026-08-17) said `open-pull-request-limit`, the option is
  `open-pull-requests-limit`, and Dependabot rejects a file that holds an option outside its schema (the options
  reference is silent on invalid options; the evidence is the check run below and ten weeks without one pull request
  or `dependabot/*` branch). The only sign is a failed check run named `.github/dependabot.yml` (app
  `dependabot`, "Your .github/dependabot.yml contained invalid details") on a pull request that touches the file;
  it is not a required check and no workflow reads it, so it went unseen until PR #513 edited the file's comment
  (`gh api repos/<owner>/<repo>/commits/<sha>/check-runs` lists it). Fixed in that pull request, and
  `tests/test_dependabot_config.py` now holds the file to Dependabot's option names inside `self.pytest.unit`, which the
  aggregate check gates; that answered the old Q5. The same check run on the fixed head read "Dependabot config file
  validation" / "All changes look good" (success, a second after the push), so the file parses; a healthy file reads
  that. Still unproven end to end: a first Dependabot pull request exists only once an action releases a major newer
  than its pin. The "Node.js 20 is deprecated ... forced to run on Node.js
  24" notice of 2026-10-24 (against `download-artifact@v6`) is gone: no job of PR #513's first run (`41074512594`)
  carried it.
- **Going forward**: re-read the latest majors every scan. Dependabot (weekly) should now propose each bump by itself,
  so the scan first checks that it did: a `dependabot/*` branch or pull request and, when an action's latest major has
  been out for more than two weeks without one, the `.github/dependabot.yml` check run of the latest pull request that
  touched the file, before anything else. Its pull requests carry `no-automerge` (set in the file): `pr-automerge.yml`
  has a `GITHUB_TOKEN` step that a Dependabot-triggered run, which gets no repository secrets, would reach. **Decided
  by the maintainer 2026-10-31 (former open question 6)**: keep the label for now and read the runs of each of the first
  few Dependabot pull requests in full like any bump before merging it (a Dependabot run also has a restricted token, so
  the Pages publish and the pull request comments may differ), and write here what happened; once they have behaved,
  delete `labels:` from `.github/dependabot.yml` so they merge themselves when "Aggregate self-test verdicts" is green.
  The reason for that end state is the maintainer's goal that the repository runs without an AI agent in the critical
  path: a bump that needs an agent to read it before every merge is a dependency on one, and the aggregate check plus
  the fixes this repository has made to its own gates is what is meant to carry that. If Dependabot stops producing
  anything, bump by hand, one action per commit. From a
  session `gh` and `curl` cannot reach other repositories, but `WebFetch` of
  `https://github.com/<owner>/<repo>/releases` works. Per bump, read the run and not only its colour: the annotations,
  the artifact downloads in `selftest-gate` and `publish_diag`, the `pull_request` run of `pr-automerge.yml` (only that
  event runs the PR's own copy) and every lane's rows.

### Persisted CI run-page warnings

- **Last scanned**: 2026-10-24.
- **Findings**: annotations of every job of the latest full `main` run (40055643200). (1) NEW on
  all seven Windows matrix jobs: `Environment variable 'INPUT_PATH' exceeds the maximum supported
  length` (53197 against 32766; 56337 on 2026-10-30): the `test-logs` upload step's `path:` list, about 55k characters
  today and two lines per file. Nothing is lost today: 160 of the 233 forward-slash patterns that
  sit past character 32766 matched files in the `real` lane's `test-logs` artifact (the rest are
  scenario-specific). If a late scenario's log ever goes missing from an artifact, suspect this
  first, and prefer one directory pattern per scenario over per-file lines before the list doubles.
  (2) Benign by design, shown as red "failure" annotations: the aggregate-verdict fixtures
  (`expected lane(s) never reported a verdict`, `bogus-lane`) and the cache self-heal fixtures
  (`Conda binary health check failed`) on the `real` job, and `Artifact not found for name:
  iterate-logs-...` in "Publish diagnostics to Pages" (a `continue-on-error` download when the
  model quick-fix did not run). (3) The `ubuntu-latest will migrate to Ubuntu 26` notice on the
  Linux jobs: informational, but a Linux job that breaks in the next weeks should be checked
  against it first.
- **Going forward**: look for anything recurring across several runs, not one-off transient
  network blips (e.g. the `conda.anaconda.org` 403 already tracked separately as the
  conda-create transient-retry gap above).

### CI lane gating maturity

- **Last scanned**: 2026-10-24.
- **Findings**: policy unchanged: only `real` and `conda-full` gate PR merges on their own;
  `cache`, `justme-test`, `uv`, `contract-uv`, `contract-uv-fail`, `uv-dl-fallback` are
  non-gating (see AGENTS.md and the Closed Backlog for why each was made so). Evidence for Item
  35's soak rule: on the 11 most recent `main` push runs (2026-10-17 to 2026-10-24, run
  38985194530 through 40055643200) the aggregate step succeeded and "Enforce aggregate self-test
  verdict" was `skipped` every time, i.e. eleven consecutive complete matrices with no failing row
  on any of the eight lanes by the aggregate's own verdict, and `ndjson-registry-check` succeeded
  on all eleven. That is the "several consecutive complete green matrices" Item 35 asks for before
  removing `continue-on-error: true` from the aggregate gate; the removal landed with PR #509 the
  same day (criterion C6). Next scan: confirm "Enforce aggregate self-test verdict" is still
  `skipped` on the `main` push runs since, and that no PR sat red on a row nobody owns.
- **Going forward**: `uv` is the slowest lane (see the wall-clock entry) and its rows depend on the
  network (uv, Miniconda, python.org downloads), so a required check of its own would add flake
  risk the aggregate gate already covers; do not promote it separately. Leave
  `contract-uv`/`contract-uv-fail`/`uv-dl-fallback` non-gating indefinitely (their non-gating
  status is explicitly load-bearing, not provisional). `ndjson-registry-check` was gated after the
  aggregate gate (2026-10-30, Item 35 registry slice): its job lost `continue-on-error`, and the same check is
  `tests/test_check_ndjson_registry.py::test_repo_rows_and_registry_agree` inside `self.pytest.unit`. Item 98
  (2026-10-31) added the expected-row lists: each scan, read the `unlisted` counts in the latest green run's
  `expected-rows.txt` (artifact `selftest-gate-report-*`); a lane that keeps writing many rows no list has is losing
  protection, so regenerate that lane's list from two green runs (the rule for adding an id is in
  `docs/agent-interconnect.md`). Item 103 found the first such drift on 2026-11-06: #517 added 10 rows to `real` and
  `conda-full` and no list named them (#522 added 13 and 4 the next day, #523 added 7 pre and 7 post ids to every lane the day after that, #526 one of each kind the same day, #525 13 pre ids in three lanes the day after, listed from its own two green runs); read `expected-post-rows.txt` (Item 104) the same way.

### CI wall-clock duration (slowest-lane growth)

This tracks a genuine periodic-reassessment concern, not a one-time backlog item -- moved here
2026-07-25 from Active Backlog (it was originally filed as a backlog item, but "worth periodic
reassessment, no action planned" is exactly what this section exists for, and letting it grow
stale as a single never-closed backlog entry was the wrong home for it).

**What this tracks and why it matters**: all 8 matrix lanes run in parallel, so the WHOLE
workflow's wall-clock is bounded by whichever lane is slowest, and that lane's growth directly sets
how long every contributor waits for a PR to go green (development velocity, not correctness --
nothing about the lanes is broken). Through 2026-07 that lane was `conda-full` (real conda solves
are slower than pip/uv); as of 2026-10-24 it is `uv`.

- **Last scanned**: 2026-10-24. The 18 most recent successful full runs on `main` (2026-10-11 to
  2026-10-24, `workflow_runs` list, `run_started_at` to `updated_at`): 70-139 minutes, average
  102 (2026-07-25: 85-110, average 92). Two regimes: 70-93 minutes through the middle of 2026-10-17,
  125-139 minutes since. Per-job durations (the breakdown the July scan lacked), run 40055643200
  (125 min): `uv` 122, `real` 97, `conda-full` 56, `justme-test` 37, `cache` 37, `contract-uv-fail`
  28, `uv-dl-fallback` 27, `contract-uv` 19, Pages publish 2. For comparison, run 39032331726 (91
  min): `uv` 91, `conda-full` 73, `real` 60.
- **Findings**: the premise above changed. `conda-full` got faster (73 to 56), `real` grew from 60
  to 97 minutes (the gating scenarios added to it since 2026-10-11), and `uv` (91 to 122) now sets
  the wall-clock. Cause is accumulated scenarios on the `uv` lane (many non-gating rows build
  EXEs, download Miniconda or run Nuitka), not one change. No single fixable root cause found.
- **Going forward**: re-check the same 18-run sample and the per-job table each scan (`gh api
  repos/.../actions/runs/<id>/jobs`). A new `real`-lane step only costs wall-clock once `real`
  passes `uv`'s duration, so add heavy scenarios to the lane with the most headroom; the
  embed-version scenario (three builds) was added to `real` for that reason in the 2026-10-24
  scan. Flag if the average climbs above ~110 minutes outside a queueing spike, or if `uv`
  passes 150 minutes.

### pipreqs ecosystem status

- **Last scanned**: 2026-10-24.
- **Findings**: pipreqs (bndr/pipreqs) still stagnant/maintenance-only; PyPI's newest release is
  still 0.5.0 (uploaded 2024-02-18, `Requires-Python >=3.8.1,<3.13`), none since; still correctly
  pinned to 0.4.13 here (see "pipreqs pin rationale" above); `self.stub.pipreqs_version_fail`
  (Closed Backlog) confirms the warnfix safety net covers total pipreqs unavailability regardless
  of the exact failure mode.
- **Going forward**: check whether pipreqs has a new maintainer/release that changes the
  `<3.13` Requires-Python situation, or whether it's been removed from PyPI (extremely unlikely)
  -- revisit the internalization decision above if either happens.
- **Next-pin probe** (add to each scan going forward, see "Next-pin probe concept" below for the
  general idea this instantiates): under the CURRENT latest target Python (not an old ambient
  one -- this matters, see the concept note), run an unpinned `python -m pip install --dry-run
  pipreqs` and check whether the resolved version is still 0.4.13. If a newer version resolves
  cleanly, pipreqs's own `Requires-Python` ceiling has moved -- open a dedicated loop to
  re-evaluate the pin (do not bump it inline during a routine scan; re-pinning needs its own
  verification pass, mirroring how the original 0.4.13 pin was chosen). **Use pip, not uv, for this
  probe**: on 2026-10-24 `uv pip install --dry-run pipreqs` resolved 0.5.0 under both Python
  3.13.16 and 3.15.0b4 although its metadata excludes both, so uv cannot answer the question; pip
  under 3.15.0b4 resolved 0.4.13 (probe result: pin holds). `pip index versions pipreqs` is a valid
  shortcut only on a Python 3.13 or newer, where it hides 0.5.0 for the same reason.

### Embed version table (REQ-009 Tier 5, `tools/embed_pyver_check.py`)

- **Last scanned**: 2026-10-24.
- **Findings**: `EMBED_PYTHON_TABLE` now spans 3.10 through 3.15 (`LATEST_MINOR="3.15"`,
  `FLOOR_MINOR="3.10"`), pinned to patches 3.10.11 / 3.11.9 / 3.12.10 / 3.13.17 / 3.14.9 / 3.15.1.
  The SHA256 of each new or changed zip was recomputed on 2026-10-24 from a fresh direct download
  of python.org's `python-<patch>-embed-amd64.zip` (3.15 is new, 3.13 and 3.14 moved to newer
  patches; 3.10 to 3.12 are unchanged). The `"3.15"` entry's patch/sha256 must stay in sync with
  `HP_EMBED_LATEST_PATCH`/`HP_EMBED_LATEST_SHA256` in `run_setup.bat`; `tests/test_embed_tier.py`'s
  `BatchPythonConsistency` test enforces this on every CI run. `FLOOR_MINOR` stays 3.10 for now:
  python.org's schedule ends 3.10 on 2026-10-31, so advance the floor to 3.11 (and drop the 3.10
  entry) in the January scan, not before. **The swap path was not reachable before this scan**: the
  new `self.embed.version.*` rows (`tests/selfapps_embed_version.ps1`, real lane, gating) went red on
  all three first scenarios with the program under the newest minor and no WARN, because a chain
  with neither uv nor Miniconda reaches the embed tier before `~detect_python.py` has run (the
  conda.bat-not-found branch), so `PYSPEC` was empty and `runtime.txt` / `pyproject.toml` were
  ignored in exactly the case README REQ-009 names for this tier. The tier now runs the helper under
  its own fresh interpreter, and `embed_pyver_check.py` picks the newest table minor a range
  allows (it used to take the range's first number, so `>=3.10` swapped down to 3.10). **Green read**: run
  `40084822967` (PR #507 head `b3e034d`) has all four `self.embed.version.*` rows (`swap`, `floor`, `ceiling`,
  `range`) true on the `real` lane, read from the pre-harness artifact, with no red row on that lane.
- **Going forward**: each scan, check python.org for (a) a new CPython minor release --
  add a table entry and bump `LATEST_MINOR`/`HP_EMBED_LATEST_PATCH`/`HP_EMBED_LATEST_SHA256`
  together (re-run `test_embed_tier.py` to confirm the sync); (b) any of the pinned patch
  versions reaching end-of-life within their minor line -- bump to the latest patch of that
  minor (embedded zips are patch-specific, not auto-updating); (c) whether `FLOOR_MINOR="3.10"`
  should advance -- python.org's own supported-versions page lists five actively-supported
  minors at any time, so the floor should track five minors behind latest, not stay fixed at
  3.10 indefinitely. Re-verify each new/changed table entry's SHA256 against a fresh direct
  download before committing, per this tier's original design principle (embedded checksums are
  computed once at pin-time and independently verified, never trusted from a third-party
  checksum file fetched over the same network path as the download itself).
- **Next-pin probe**: this table's own quarterly refresh (checking python.org for a new minor)
  already covers this on the "does a new version exist" axis. If REQ-AV's Tier B (shelved in Cold
  Storage, not dropped -- see `docs/agent-cold-storage.md`'s Tier B entry for why and what
  restarts it; PRD at `docs/prd-av-safe-build-path.md`) ever ships its own Python-3.12 pin for
  Nuitka/MinGW64 compatibility,
  add a matching probe here: periodically check whether Nuitka's MinGW64 backend has resumed
  Python 3.13+ support upstream, since that specific fact (not a general "try a newer version
  and see") is what the 3.12 pin depends on -- see that PRD's "Notes from Claude" section for why
  a pin justified by one specific, checkable fact should be revisited by re-checking that exact
  fact, not by a generic version-bump probe.

### Next-pin probe concept (general pattern, applies to any future pin)

Both entries above now include a "next-pin probe": a periodic, mechanical check of whether the
CURRENT constraint behind an existing pin still holds, run against the environment the pin would
actually need to work in (not a stale or convenient stand-in). This section names the pattern
explicitly so a future pin (anywhere in this repo) gets the same treatment by default rather than
each one inventing its own ad hoc check.

**The pattern**: for any pin `X` justified by "we can't use the newer version of `X` because of
constraint `C`", the probe is: periodically attempt to use the newer version of `X` under the
exact conditions `C` describes, and treat an unexpected *success* as the signal to open a
re-pinning loop (this mirrors this repo's own `xfail`/XPASS vocabulary already used for the
hidden-import-recovery tests -- an "expected failure that starts passing" is exactly the
maintenance signal this pattern is built around). Two worked examples above: pipreqs 0.4.13
(constraint: `Requires-Python <3.13` on 0.5.0+) probes by trying an unpinned `pip install
pipreqs` under the bootstrapper's actual current-latest target Python, not an arbitrarily older
one -- probing under an old Python would trivially "succeed" without proving anything about
whether the REAL constraint (0.5.0 vs. this bootstrapper's actual target) has resolved.

**Why this is maintenance-checklist work, not a CI lane**: a probe that is *expected* to fail
under normal conditions and treated as informational-only when it does doesn't fit this repo's
gating model (`real`/`conda-full` block merges; even the non-gating lanes exist to catch real
regressions, not to track upstream ecosystem state). It also doesn't need to run on every push --
upstream constraints like a `Requires-Python` ceiling or a compiler compatibility gap change on
the timescale of months, not commits. It belongs exactly where the two entries above already put
it: as a scripted or semi-scripted step inside the existing quarterly "Periodic Maintenance
Checks" cadence (the same Claude Code Remote trigger already described at the top of this
section), not a new lane in `batch-check.yml`.

**Not implemented as a standalone script yet.** Both entries above describe the probe in words;
neither has a dedicated `tools/check_next_pins.py`-style script yet. That's a reasonable, small,
self-contained next loop if someone wants to reduce the quarterly scan from "a human runs `pip
install pipreqs` by hand and reads the result" to "a script prints a one-line PASS/FLAG verdict
for each tracked pin" -- worth doing, not urgent, and deliberately not built speculatively ahead
of a second or third pin actually needing it.

## Known Findings (diagnosed, no action warranted)

Moved to `docs/agent-closed-backlog.md` (2026-08-09, Active Backlog Item 34 Loop 2). Real
investigations that concluded "no action needed" or "considered and rejected, with reasoning" --
this section's own scope is verbatim that file's stated purpose (read on demand, not every
session), so it doesn't belong in the always-loaded file. Check that file's "Known Findings"
section before re-investigating something that might already have a documented, closed answer.

## Closed Backlog

Moved to `docs/agent-closed-backlog.md` (2026-07-31, to reduce this file's per-session context
footprint -- that section alone was over 60% of this file's total length). It holds the full
historical record of completed feature/fix work (what shipped, why, and the design reasoning
behind it) plus any Active Backlog item that was later fully closed (each keeps its original
item number for stable cross-reference -- this is why Active Backlog above does not start at 1).
Read it on demand: when you need the resolution history behind a specific PR or item cited by
number, or when investigating something that "feels like it was already done."
