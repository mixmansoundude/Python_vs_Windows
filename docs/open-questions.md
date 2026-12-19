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
