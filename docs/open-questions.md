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

## Real-world programs in CI (CLAUDE.md Item 136, filed 2026-12-18)

1. **Real-world programs: what a red row should mean.** `tests/selfapps_realworld_programs.ps1` runs eight programs from
   outside the repository (`tests/fixtures/realworld/SOURCES.md`). Each row asserts that a beginner gets a working EXE, so a
   program the bootstrapper cannot handle yet turns the contract-uv lane red, and because every lane's rows reach the
   "Aggregate self-test verdicts" check, merging the scenario with a red row would leave main red. Two of the programs may
   be beyond any bootstrapper: `ascii_art_opencv` pins `opencv-python==4.3.0.36` and `numpy==1.19.1`, which have no wheels for
   a current Python, and `notepad_ansi` is saved in cp1252, which Python 3 refuses to read. Which do you want?
   (a) keep every row asserting full success and fix the bootstrapper for each red row before merging (red first, one fix per
   change); (b) carry each red row as a known issue: the row passes only while the run fails in the recorded way (a
   pattern of the log line or error that names the reason), names the backlog item that will fix it, and turns red when the
   run starts to succeed or fails another way (AGENTS.md "No false green"); (c) for the two programs no bootstrapper can
   make run, assert the message the bootstrapper should give instead (for example that the pins are too old for the Python
   it installs, or that the file is not saved as UTF-8). Default meanwhile: (a), the rows stay red and the PR waits; the
   first run's findings are listed in the PR description.

   First run (run 50218579852, contract-uv, 2026-12-18; about 2.5 minutes for all eight): four pass (`xml_to_json`,
   `cli_todo_click`, `random_digit_spaces`, `progress_bar_unicode`). The four red rows, each read from the row's details
   and the uploaded logs:
   - `pyjokes_repo`: the bootstrapper exits 0 with state `no_python_files`, because the package sits in a subfolder and
     REQ-002 only scans its own folder; it prints the hint to move the scripts up. No EXE. By design today; the question
     is whether a downloaded repository with a `pyproject.toml` and a package folder should be supported.
   - `ascii_art_opencv`: `uv pip install -r requirements.txt` fails on the old pins (Python 3.15 was installed) and the
     run carries on; the scan found only `numpy`, not `cv2`; the missing-module repair then tries to install `opencv`
     (the import name) instead of `opencv-python` and fails; the EXE is built without cv2 and its verification run stops
     with `ModuleNotFoundError: No module named 'cv2'`, yet the run ends with exit 0 and state `ok` (EXE unverified).
     Points at: no fallback to the unpinned names when pinned requirements fail, and the cv2 to opencv-python mapping.
   - `guessing_game_input`: answers piped into the bootstrapper's standard input did not reach the EXE's verification
     run; the program printed its first prompt and stopped with `EOFError`. The uv lane's
     `self.interactive.stdin.roundtrip` passed again tonight (run 50212870655) with the same plumbing, but that test sets
     `HP_SKIP_PIPREQS=1`, and this run does the full dependency discovery. Inferred, not proven: a helper started during
     discovery reads the shared standard input to its end before the EXE runs (the same kind of problem as the `fsutil`
     call that now gets `<nul`). A rerun with `HP_SKIP_PIPREQS=1` would confirm it.
   - `notepad_ansi`: the syntax pre-check (REQ-021) stops the run and says the program "has a syntax error", while
     Python's own message is that the file is not UTF-8 and has no coding line (PEP 263); the run ends with exit 0 and
     state `error`. Points at a clearer message for a file saved in the ANSI code page.
