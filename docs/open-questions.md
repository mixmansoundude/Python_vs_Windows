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
