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
   message tiering and the PVW QuickStart workflow. Which become shalls?
   Default: leave them as unspecified rows in the coverage map until each requirement section is worked.
2. **"Non-interactive" is not one condition** (gap map "Spec gaps", item 3): the README Terms define a
   non-interactive run as one with `HP_NONINTERACTIVE` (the documented user control) or
   the CI marker `HP_CI_LANE` set. Since CLAUDE.md Item 135 (PR #563) the optional offers, every `pause`
   (through `HP_NOPAUSE`) and the system Python, system-build, cascade and corrupt conda gates read both.
   One reader still differs: the connectivity retry loop reads the user control and not the CI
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

Both questions are decided (2026-12-24 and 2026-12-25), with no code change: `[R]` stays offered everywhere, and the
run with no EXE keeps its current panel after `[W]`. No question from these changes is open.

## From the last-chance changes of 2026-12-25 (README REQ-018.49 to REQ-018.52)

Each question names what it blocks and the default the pull request uses meanwhile; both answers are reversible.

1. **Should a yes to "Did it work anyway?" end the run like a verified one?** Your program stops with exit code 4
   under Miniconda, the run asks "Did it work anyway?" and you answer `y`. The run now remembers Miniconda, shows the
   plain summary (`SETUP COMPLETE`) instead of the warning that the build could not be verified, and adds "Note: the
   verification run exited with code 4, and you said it worked." That is the same ending `[W]` gives at the earlier
   question. Options: (A) plain summary plus the exit code note, as built, so both ways of saying it worked end alike;
   (B) remember Miniconda but keep the warning, because the program did stop with an error. Default: A. Blocks nothing.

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

## From Item 149 and PR 615 (`requirements.txt` put right before it is read, 2027-01-02)

1. **Should setup edit your `requirements.txt`, or work from a copy?** Setup rewrites the file in place when it was
   saved as UTF-16 or ANSI, or names a part of Python such as `os`. Options: (A) edit in place and keep the untouched
   file once as `requirements.original.txt`, and say so, as built; (B) leave your file alone and have setup work from a
   copy. B is a restructure: about 20 places in `run_setup.bat` name the file, a package added later would have to be
   appended to your original anyway, and your own `pip install -r requirements.txt` would stay broken for a file that
   names `os`. Default: A. Blocks nothing.

## From the review of the beginner-mistake messages (2027-01-01, PR #626)

1. **Should an Excel CSV file that is not UTF-8 get an offer to run on Python 3.14?** When a program stops because a
   text file is not UTF-8 (a plain CSV saved by Excel), setup shows the line to change, with the file's encoding such
   as cp1252 (README REQ-018.72). Python 3.14 and older read such a file on Windows by themselves, so setup could
   also offer the A/S/N switch that changes `runtime.txt`. Options: (A) name the line to change, as built: the change
   works on any Python, and an older Python does not help a pandas program; (B) also offer the switch, which keeps the
   whole folder on an older Python. Default: A. Blocks nothing.
