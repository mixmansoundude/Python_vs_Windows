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
2. **"Non-interactive" is not one condition** (gap map "Spec gaps", item 3): the README Terms define a
   non-interactive run as one with any of `NOINPUT`, `HP_NONINTERACTIVE` (the documented user controls) or
   the CI marker `HP_CI_LANE` set. Since CLAUDE.md Item 135 (PR #563) the optional offers, every `pause`
   (through `HP_NOPAUSE`) and the system Python, system-build, cascade and corrupt conda gates read all
   three. One reader still differs: the connectivity retry loop reads the two user controls and not the CI
   marker (CI lanes reach it through `HP_OFFLINE_MODE` or a test answer). Should it read the CI marker too?
   Default: no code change, since no CI lane reaches the loop without an answer.

## From the Aug-Sep 2026 field report (`docs/plan-field-report-2026-10.md`, filed 2026-10-08)

Each question names the backlog item it blocks and the default an implementing agent should use

Q1-Q11 are decided or retired. No field-report question is open.

## From the field feedback of 2026-12-03 (the last-chance offer, README REQ-018.23)

Both questions of this feedback are decided and built: what `[W]` does and the new `[R]` (README REQ-018.40 to REQ-018.42,
decided 2026-12-17), and the record after an earlier error (option B, README REQ-009.9 and REQ-009.26). No question from
this feedback is open.

## From the last-chance changes of 2026-12-17 (README REQ-018.40 to REQ-018.42)

Each question names what it blocks and the default the pull request uses meanwhile; all three are reversible.

1. **Should the other questions after a run also discard keys pressed while the program ran?** The post-execution
   checkpoint (`Run again via the interpreter now? [Y/N]`) and the window question (`Did it open and work? [y/N]`) are
   read right after the program ran too, so a stray Enter can answer them. Only the last-chance offer discards them
   today (REQ-018.42). Options: (A) only the last-chance offer, as built; (B) the same line before those two reads, with
   a shall each. Default: A. Blocks nothing; B is a one-line change per read plus its pins.
2. **Should `[R]` be offered when the failed run already went through Python?** When no EXE was built, the check run is
   the interpreter run, and after an accepted checkpoint the program has also just run with Python. R then repeats the
   same kind of run. Options: (A) always offer R, as built, because a second look can still help with a program that
   fails now and then; (B) leave the R line out at the interpreter site and after the checkpoint ran, which changes the
   seven pinned lines into two wordings. Default: A. Blocks nothing.
3. **Is the no-EXE panel right after `[W]`?** With no EXE, W clears the interpreter's verify-failed flag too, so the
   run ends with `YOUR CODE RAN -- BUT NO STANDALONE .EXE WAS PRODUCED`, whose text says the code ran successfully,
   followed by the note of the exit code and that you said it worked. Options: (A) keep it, as built, because the note
   says what happened; (B) keep the caveat panel at the no-EXE site and add the note there. Default: A. Blocks nothing.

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

## From change 6 (the deeper `__main__.py` hint and the package note, 2026-12-18)

1. **Should an entry file that belongs to a package stop the run instead of warning?** When the entry has an
   unguarded module-level dot import (markitdown's `from .__about__ import __version__`), the bootstrapper now
   prints a note with a two-line launcher and carries on, so Python then stops the program with "attempted
   relative import with no known parent package" and the run reports that failure. README REQ-021.4 says a file
   whose syntax is valid is never stopped at the pre-check, which is why it only warns. Options: (A) warn and
   continue, as built; (B) stop before the environment and EXE steps with the same note, which saves the time
   of a run that cannot work but needs a carve-out in REQ-021.4 and a new state for the status file; (C) write
   the launcher file itself next to the package folder and run that, which changes the user's folder and needs a
   new shall. Default: A. Blocks nothing; the text is pinned by `tests/test_preflight_check.py` and the
   `self.preflight.package` row.

2. **Should the `runpy` launcher carry its target into the EXE?** When the note offers `import runpy` plus
   `runpy.run_module("pkg.mod", run_name="__main__")` (no simple `main()`), the launcher works under Python, but
   PyInstaller cannot see a module named only in a string, so the EXE may not hold it, and runpy's error is a
   plain ImportError that the hidden-import repair does not read (CodeRabbit, PR #562). Options: (A) leave it, as
   built, since the run under Python works and the EXE failure is reported; (B) add a launcher line that names
   the module in a way PyInstaller's analysis sees without running it twice, which changes the two-line wording
   the maintainer approved; (C) say in the note that the EXE may need
   `--hidden-import pkg.mod`. Default: A. Blocks nothing.

3. **Should a package folder with a non-ASCII name keep its name in the launcher?** A folder whose name has an accented letter (`cafe` with an accent on the e) is a
   valid Python package name, but the note is written in ASCII so it shows the same way in every console code
   page, and today it tells the user to rename the folder to `caf_` (and shows the old name as `caf\xe9`)
   (CodeRabbit, PR #562). Options: (A) keep the rename advice, as built, since an ASCII name also avoids code-page
   trouble later in the run; (B) print the note in the console's own code page and keep the name, which needs a
   test on a non-UTF-8 console; (C) keep the rename but describe the folder by its position instead of its name.
   Default: A. Blocks nothing.
