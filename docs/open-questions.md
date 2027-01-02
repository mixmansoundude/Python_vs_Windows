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

## From change 6 (the deeper `__main__.py` hint and the package screen, 2026-12-18)

1. **How long should the starter file be when the package has no plain `main()`?** This is the file of README
   REQ-021.8 to REQ-021.11 (setup writes it in the folder above the package). Carrying the target into the EXE is the
   question CodeRabbit raised on PR #562. With a `main()` that takes no arguments the file is `from mypkg.cli import
   main` plus `main()`, and nothing is open. Otherwise, for a module `mypkg.cli`, the three choices are:
   - **A, three lines, as built.**
     ```
     import runpy
     def _pvw_bundle(): import mypkg.cli as _pvw_main
     runpy.run_module("mypkg.cli", run_name="__main__", alter_sys=True)
     ```
     Loses only tidiness: line 2 is a function that nothing calls, so a reader may delete it. It is there because
     PyInstaller finds modules by `import` statements, not by a name in text.
   - **B, two lines.**
     ```
     import runpy
     runpy.run_module("mypkg.cli", run_name="__main__", alter_sys=True)
     ```
     Loses the working EXE on the first build: it does not hold the package, so its check run fails with
     `No module named 'mypkg'`. The repair that setup already has can rebuild it, but only after a yes to running the
     program again, so an automated run ends with a broken EXE. The closing note about options (REQ-016.20) also
     goes away, because it looks for an `import` of the package.
   - **C, two lines and a tip** on the screen that the EXE may need PyInstaller's `--hidden-import` option.
     Loses what B loses, and setup has no setting that passes a PyInstaller option through, so a beginner could only
     act on the tip by running PyInstaller by hand.

   Default: A, as built. Blocks nothing. B's failure and its repair were seen on Linux with PyInstaller 6.22.3
   (2027-01-01), not on Windows.

2. **Should a package folder with a non-ASCII name keep its name in the launcher?** A folder whose name has an accented letter (`cafe` with an accent on the e) is a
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
