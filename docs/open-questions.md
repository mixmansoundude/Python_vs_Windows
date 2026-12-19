# Open Questions for the Maintainer

Unresolved questions that need a human decision, not something the agent can settle unilaterally.
This file holds ONLY currently-open items -- once a question is answered/decided, remove it from
here and fold the outcome into wherever it actually belongs (CLAUDE.md's Active/Closed Backlog,
`docs/agent-interconnect.md`, `docs/agent-lessons-learned.md`, the demo doc, etc.). Do not let
answered questions accumulate here as history; that's what the other docs' own Closed Backlog /
changelog-style sections are for.

## From the test-suite gap map (`docs/plan-test-suite-gaps.md`, filed 2026-10-11)

Each question names what it blocks and the default an implementing agent should use meanwhile. Asked in
chat one at a time; the later ones wait their turn.

1. **Behaviors the tests check but the README never states** (gap map "Spec gaps", item 5): the console
   message tiering, the `PVW_PYTHON_EXE` and `PVW_WORKSPACE` overrides, the PVW QuickStart workflow, the
   progress heartbeat during long conda and pip steps, and pyserial detection. Which become shalls?
   Default: leave them as unspecified rows in the coverage map until each requirement section is worked.
2. **"Non-interactive" is not one condition** (gap map "Spec gaps", item 3): the optional offers
   auto-decline on `HP_CI_LANE`, `NOINPUT` or `HP_NONINTERACTIVE`; the system-build, cascade and corrupt
   conda gates on `HP_CI_LANE` only; the connectivity retry loop on `NOINPUT` or `HP_NONINTERACTIVE`
   only; `pause` on `HP_CI_LANE` only. The README Terms now define a non-interactive run as any of the
   three set (the documented user controls `NOINPUT` and `HP_NONINTERACTIVE`, plus the CI marker
   `HP_CI_LANE`), and a shall that says "every gate resolves in a non-interactive run" will not hold for
   the gates that read fewer signals. Which gates should read all three? Default: no code change until the
   no-flag default-run scenario (T12) shows how much it matters; word each shall per gate until then.

## From the Aug-Sep 2026 field report (`docs/plan-field-report-2026-10.md`, filed 2026-10-08)

Each question names the backlog item it blocks and the default an implementing agent should use

Q1-Q11 are decided or retired. No field-report question is open.

## From the field feedback of 2026-12-03 (the last-chance offer, README REQ-018.23)

1. **What should `[W]` (it actually worked) do in the last-chance offer?** After a failed run under uv the
   offer lists W, C and N. The maintainer read W as "worked, so it saves some settings for the next run". Today
   it saves nothing: W logs one line and sets a value that only the NDJSON row reads, so for a person W and N
   are the same outcome, and the offer now says so in its own lines (the demo doc's Scenario 45 shows them).
   Options: (A) keep both choices and say so, as built; (B) make W remember a confirmed failure for the program
   folder (a record file next to `~provider.state.json`, a new shall, and a decision for the next run: skip the
   offer, or say once that the failure was confirmed harmless), which is where the field idea leads; (C) drop W
   and offer only C and N, with README REQ-018.23 changed. Default: A, which is built and reversible. B needs
   a decision about what a later run does with the memory, because a run that never asks again also hides a
   real regression. Blocks nothing; the pinned lines of the offer are in `tests/test_prompt_clarity.py`, and a
   change of the answer is a change to them, to README REQ-018.23 and to the demo doc together.

2. **Should a verified pass under Miniconda be remembered when an earlier step already left the run in state `error`?**
   (README REQ-009.9; found by CodeRabbit on the pull request that reworded the offer.) `~provider.state.json` is
   written only while the state of the run is still `ok`. When both the PyInstaller build and the Nuitka fallback
   failed under uv, the state is `error`, the last-chance offer can still follow, and a pass under Miniconda after
   answer `C` then writes no record and the run still ends with status `error`. What the next run does depends on the
   folder: with the sources unchanged the cached Miniconda EXE is still fresh (the hash of the sources is written whenever
   a build passed, whatever the state) and is reused before any provider is chosen, so that run does not start with uv;
   once a source file changes the cached EXE is stale, there is no record, and the run starts with uv again and meets
   the same failure. README REQ-009.9 names the state condition (the state of the run is still `ok` when the run ends), so the shall and the batch agree and a run that ends in this corner records nothing.
   Options: (A) keep the guard and make the offer's `[C]` line say what the batch does (`If it works there and this run
   had no other error, ...`), as built, which is reversible and touches no behavior; (B) write the record after any
   verified pass under Miniconda that a cascade reached, whatever an earlier tier recorded, which changes
   `:provider_memory_write`, README REQ-009.9 (the state clause it names today), the `self.provider.*` rows and the `[C]` line,
   and raises a second question, whether a run that ends verified under Miniconda should still report `error`.
   Default: A. B is the better behavior for a program that only works under Miniconda, so it is the likely next step
   once the maintainer wants it. Blocks nothing; the line is held by `LC_C_LATER` in `tests/test_prompt_clarity.py`.

## From the review of the demo-doc ratchet (CodeRabbit, PR #559, 2026-12-18)

1. **Should `run_setup.bat <file>` run `<file>` while a fresh cached EXE of another program stands in the folder?**
   (README REQ-002.3 to REQ-002.5; found by CodeRabbit reading the demo doc's entry-argument scenario, Scenario 10.)
   The first argument is validated near the top of `run_setup.bat` (the `HP_ENTRY_FILE_ARG` block, after the REQ-011
   check), and then the cached-EXE fast path runs, still before any entry file is chosen (the first `call :try_fast_exe`,
   before provider selection). `:try_fast_exe` looks at `dist\<folder name>.exe` and at one hash of the `.py` files whose
   names do not start with `~` (the bootstrapper's own helpers are not counted), `requirements.txt`, `pyproject.toml`
   and `runtime.txt`; it never reads the argument. A folder with `main.py` and `entry.py` that was bootstrapped once (the
   EXE is built from the auto-detected `main.py`) and has not changed since, run again as `run_setup.bat entry`, therefore
   runs the cached `main.py` program, although REQ-002.3 says the named file is the entry. A non-interactive run (CI, a
   script) logs `[INFO] Fast path: reusing dist\<name>.exe`; a double-click run says `Launching your program now via the
   cached standalone EXE (PyInstaller build): dist\<name>.exe`. No `self.entryarg.*` row shows it: the one that reuses an
   EXE, `self.entryarg.stops_release_lock` (run 6 of `tests/selfapps_entryarg.ps1`), reuses the EXE that run 1 built from
   the same file, `entry.py`, so it cannot tell an EXE built from another file. It matters for a folder that holds several
   scripts, which is who passes an argument.
   Options: (A) keep the behavior and say so, as built in PR #559: the demo doc now says "In a folder with no up-to-date
   build" and describes the limit under the captured block ("One limit of the argument"); the way out is to delete
   `dist\<name>.exe` or to change one of the program's own files (a `.py` file whose name does not start with `~`,
   `requirements.txt`, `pyproject.toml` or `runtime.txt`). Nothing in `run_setup.bat` changes. (B) make the argument decide: with a
   first argument that names a `.py` file, skip the fast path unless the EXE is known to have been built from that file.
   The EXE is named after the folder, not the entry, so that needs a record of the entry the EXE was built from
   (a tilde file next to `~fast_check.hash.txt`), a change to `:try_fast_exe` and `:write_fast_hash`, a sentence in README
   REQ-002.3 that names the cached EXE, and rows with a second program in the folder (a run with the argument after a run
   without it, both orders).
   Default: A, which is built and reversible. B is the better behavior for a folder with several programs. Blocks nothing;
   the paragraph in Scenario 10 and README REQ-002.3 change with the answer, and the REQ-002.x rows belong to the README lane.
