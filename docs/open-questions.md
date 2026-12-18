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
   **Mostly settled (CLAUDE.md Item 135, PR #563):** the requestor asked for the no-prompt fix, so every
   `pause` now reads one flag, `HP_NOPAUSE`, set once from all three signals, and the system Python,
   system-build, cascade and corrupt conda gates read `NOINPUT` and `HP_NONINTERACTIVE` beside the CI
   marker (REQ-007.19, REQ-014.4, REQ-016.8, REQ-020.3). Still open: the connectivity retry loop reads the
   two user controls and not the CI marker (CI lanes reach it through `HP_OFFLINE_MODE` or a test answer).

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
