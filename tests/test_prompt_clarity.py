"""Tests for the three prompt wordings of the field feedback of 2026-12-03 (README REQ-018.8, REQ-018.23 and REQ-007.9).

A user who runs the bootstrapper reads three texts that did not say enough:
  * the post-execution checkpoint offered a second run through the interpreter with its reason ("as an extra diagnostic check") at the
    end of the sentence, so a user who read only the line above the question did not know why a second run is offered at all;
  * the last-chance offer said "[W] It actually worked. Nothing needs to change." and "[N] Neither. Keep this build.", which read as two
    different things although the batch file treats both the same (apart from one note in the setup log), and it did not say that only
    the Miniconda choice can change what later runs do;
  * the general hint after a failed EXE run said that the EXE "differs from the Python runtime" and named a possible packaging issue,
    which a user took for a fault of the bootstrapper or of their program, although an EXE and the interpreter often behave differently.
Each text is now judged on the console and in the setup log of a real run: self.checkpoint.reason (tests/selfapps_postexec_checkpoint.ps1),
self.lastchance.choices (tests/selfapps_lastchance.ps1) and self.hint.runtime_mismatch (tests/selfapps_hint_norerun.ps1). The judge of each
row is a function that takes plain text and returns the list of what is wrong, exact on purpose: the wording and the shall are looked at
together, like the window question of tests/test_window_confirm.py.

This file holds what keeps those rows honest, so that a judge that quietly stopped judging does not pass every run:
  * JudgesExpectThePinnedLines: the lines each judge compares the text with are the lines this file pins;
  * the judges, run alone and in strict mode through a real pwsh on synthetic consoles: a good console passes (in both line endings, with
    trailing blanks and with other text around the lines) and each wrong one is named (a missing line, a repeated line, a changed letter
    case, a longer line, another order, the old wording);
  * the same cases run against mutated copies of the scripts: a judge that ignores case, matches only a part of a line, accepts a repeated
    line, forgets the order or forgets a line must make the matching case pass, and a test says so;
  * each row is pinned as text: the literal id and req tag, the verdict that judges the console of its own run, the pass line and the exit
    codes, with a mutation case for each pin;
  * the batch side (BatchSideWording): each wording stands in run_setup.bat exactly as the judges expect it, in front of the question it
    belongs to, and what the last-chance lines promise is what the batch file does (W and N only log the answer, only C approves the
    cascade, only a pass under conda writes the memory file), so the wording cannot become untrue without a red test;
  * the demo doc (DemoDocShowsTheWording): every line of the three wordings is shown in docs/demo-bootstrapper-output.md.
ASCII only.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import PWSH, case, label_section, live_bat, mutate, norm, run_cases  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
CHECKPOINT = REPO / "tests" / "selfapps_postexec_checkpoint.ps1"
LASTCHANCE = REPO / "tests" / "selfapps_lastchance.ps1"
HINT = REPO / "tests" / "selfapps_hint_norerun.ps1"

# --- the post-execution checkpoint (README REQ-018.8) -----------------------------------------------------------------------------
CKPT_HEADING = "*** Verification finished -- see the Run Status above. ***"
CKPT_REASON = "*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***"
CKPT_RISK = ("*** A second run repeats whatever your program does, such as changing files or sending messages, "
             "so say no if running it twice could cause harm. ***")
CKPT_LINES = [CKPT_HEADING, CKPT_REASON, CKPT_RISK]
CKPT_OLD_REASON = "*** You can run your program again now via the interpreter as an extra diagnostic check. (Optional) ***"
CKPT_JUDGES = ["Get-CheckpointReasonProblems"]
CKPT_TAG = "REQ-018.8, REQ-018.38"

# --- the last-chance offer (README REQ-018.23) --------------------------------------------------------------------------------------
LC_LEAD = "*** It may still have worked, or it may need a different Python provider. ***"
LC_NOTE = "*** W and N only change the closing summary. Nothing is saved for later runs. ***"
LC_W = "***   [W] It worked. ***"
LC_R = ("***   [R] Run your program once more with Python, then choose again. "
        "Skip it if running it twice could cause harm. ***")
LC_C = "***   [C] Try again with Miniconda. This downloads it if needed and runs your program once more. ***"
LC_C_LATER = "***       If it works there, later runs that set up the environment again start with Miniconda. ***"
LC_C_RISK = "***       Do not choose it if running it twice could cause harm. ***"
LC_N = "***   [N] It didn't work, or I'm not sure. This is the default. ***"
LC_LINES = [LC_LEAD, LC_NOTE, LC_W, LC_R, LC_C, LC_C_LATER, LC_C_RISK, LC_N]
LC_OLD_W = "***   [W] It actually worked. Nothing needs to change. ***"
LC_OLD_N = "***   [N] Neither. Keep this build. This is the default. ***"
# the wording of the field feedback of 2026-12-03, replaced when the maintainer decided on 2026-12-17 that W ends without the warning
LC_PREV_W = "***   [W] It actually worked. Nothing is changed. The setup log only notes your answer. ***"
LC_PREV_N = "***   [N] Neither. Nothing is changed, same as W. This is the default. ***"
# the wording of 2026-12-17, which named a warning the person had not seen yet (Item 143)
LC_PREV2_W = "***   [W] It worked. Finish normally, without the warning. ***"
LC_PREV2_N = "***   [N] It didn't work, or I'm not sure. Keep the build and show the warning. This is the default. ***"
LC_OLD = (LC_OLD_W, LC_OLD_N, LC_PREV_W, LC_PREV_N, LC_PREV2_W, LC_PREV2_N)
LC_JUDGES = ["Get-LastChanceChoiceProblems"]
LC_TAG = "REQ-018.23, REQ-018.39"

# --- the general hint after a failed EXE run (README REQ-007.9) -----------------------------------------------------------------------
HINT_TAG = "[HINT][RUNTIME_MISMATCH]"
HINT_LINES = [
    "A standalone EXE and the Python interpreter often behave differently, so this failure does not by itself mean a problem with the bootstrapper or with your program.",
    "Common causes are a data file or module that the EXE does not contain, or a dependency problem in the environment.",
]
HINT_OLD = ("Standalone EXE behavior differs from the Python runtime (possible PyInstaller packaging issue in the EXE, "
            "or a dependency problem in the environment)")
HINT_JUDGES = ["Get-RuntimeMismatchHintProblems", "Get-RuntimeMismatchProblems"]
HINT_REQ = "REQ-007.9, REQ-007.21"


# --- helpers ---------------------------------------------------------------------------------------------------------------------------

def want_lines(script_text, fn):
    """The strings of the $want array of the judge function `fn` in a script, in order ([] when the function or the array is missing)."""
    m = re.search(r"function %s \{.*?\$want = @\((.*?)\n    \)\n" % re.escape(fn), norm(script_text), re.S)
    # a PowerShell single-quoted string writes an apostrophe as two ('' in "didn''t"), so a doubled quote stays inside the string
    return [s.replace("''", "'") for s in re.findall(r"'((?:[^']|'')*)'", m.group(1))] if m else []


def ps_quote(line):
    """A line as a PowerShell single-quoted string holds it: an apostrophe doubled."""
    return line.replace("'", "''")


def console(lines, eol="\r\n", before="[STATUS] Run Status: SUCCESS (Exit Code: 0)", after="  Your answer, Y or N [N]: "):
    """A console as the redirected log of a run shows it: some text, a blank line, the lines of the offer, the question, a last line end."""
    return eol.join([before, ""] + list(lines) + [after]) + eol


def block_cases(fn, lines):
    """The cases of a judge that wants `lines` once each, in order, directly one after the other (the checkpoint and the last-chance offer)."""
    c = [
        case("good", fn, ConsoleText=console(lines)),
        case("good_lf_only", fn, ConsoleText=console(lines, eol="\n", before="x")),
        case("good_trailing_blanks", fn, ConsoleText=console([ln + " " * (i + 1) for i, ln in enumerate(lines)])),
        case("good_other_text_around", fn,
             ConsoleText=console(lines, before="[INFO] one\r\n*** another echo line ***", after="*** one more ***")),
        case("empty", fn, ConsoleText=""),
        case("swapped_first_two", fn, ConsoleText=console([lines[1], lines[0]] + lines[2:])),
        case("line_inserted_between", fn, ConsoleText=console(lines[:2] + ["*** an extra line ***"] + lines[2:])),
    ]
    for i, ln in enumerate(lines):
        c.append(case("missing_%d" % i, fn, ConsoleText=console(lines[:i] + lines[i + 1:])))
        c.append(case("twice_after_%d" % i, fn, ConsoleText=console(lines + [ln])))
        c.append(case("upper_%d" % i, fn, ConsoleText=console(lines[:i] + [ln.upper()] + lines[i + 1:])))
        c.append(case("longer_%d" % i, fn, ConsoleText=console(lines[:i] + ["[INFO] " + ln] + lines[i + 1:])))
    return c


def checkpoint_cases():
    c = block_cases("Get-CheckpointReasonProblems", CKPT_LINES)
    c.append(case("old_wording", "Get-CheckpointReasonProblems", ConsoleText=console([CKPT_HEADING, CKPT_OLD_REASON, CKPT_RISK])))
    return c


def lastchance_cases():
    c = block_cases("Get-LastChanceChoiceProblems", LC_LINES)
    c.append(case("old_wording", "Get-LastChanceChoiceProblems",
                  ConsoleText=console([LC_LEAD, LC_OLD_W, LC_C, LC_C_RISK, LC_OLD_N])))
    c.append(case("previous_wording", "Get-LastChanceChoiceProblems",
                  ConsoleText=console([LC_LEAD, LC_PREV_W, LC_C, LC_C_LATER, LC_C_RISK, LC_PREV_N])))
    c.append(case("wording_with_warning", "Get-LastChanceChoiceProblems",
                  ConsoleText=console([LC_LEAD, LC_PREV2_W, LC_R, LC_C, LC_C_LATER, LC_C_RISK, LC_PREV2_N])))
    return c


def tagged(line, stamp="Thu 12/03/2026 10:11:12.13 "):
    """A hint line as :log prints it: a date and time, the tag, a space, the text."""
    return stamp + HINT_TAG + " " + line


def hint_text(lines, eol="\r\n"):
    """A console or setup log with the hint lines between other lines (another hint does not count)."""
    return eol.join(["[INFO] Entry smoke exit=1"] + list(lines) + ["[HINT][HIDDEN_IMPORT] something else"]) + eol


def hint_cases():
    f = "Get-RuntimeMismatchHintProblems"
    w = "Get-RuntimeMismatchProblems"
    src = "plain console"
    good = [tagged(HINT_LINES[0]), tagged(HINT_LINES[1])]
    run_good = {"Finished": True, "Setup": hint_text(good), "Console": hint_text(good)}
    run_old = {"Finished": True, "Setup": hint_text([tagged(HINT_OLD)]), "Console": hint_text([tagged(HINT_OLD)])}
    failed = {"failedRun": True}
    return [
        case("hint_good", f, Text=hint_text(good), Source=src),
        case("hint_good_lf_only", f, Text=hint_text(good, eol="\n"), Source=src),
        case("hint_good_trailing_blanks", f, Text=hint_text([g + "   " for g in good]), Source=src),
        case("hint_good_tag_at_line_start", f, Text=hint_text([HINT_TAG + " " + ln for ln in HINT_LINES]), Source=src),
        case("hint_empty", f, Text="", Source=src),
        case("hint_old_wording", f, Text=hint_text([tagged(HINT_OLD)]), Source=src),
        case("hint_three_lines", f, Text=hint_text(good + [tagged(HINT_LINES[1])]), Source=src),
        case("hint_first_changed", f, Text=hint_text([tagged(HINT_LINES[0].replace("often", "sometimes")), good[1]]), Source=src),
        case("hint_second_changed", f, Text=hint_text([good[0], tagged(HINT_LINES[1].replace("data file", "data folder"))]), Source=src),
        case("hint_swapped", f, Text=hint_text([good[1], good[0]]), Source=src),
        case("hint_lowercase", f, Text=hint_text([tagged(HINT_LINES[0].lower()), good[1]]), Source=src),
        case("hint_tag_lowercase", f, Text=hint_text([g.replace(HINT_TAG, HINT_TAG.lower()) for g in good]), Source=src),
        case("hint_missing_first", f, Text=hint_text([good[1]]), Source=src),
        case("hint_extra_text_after_tag_line", f, Text=hint_text([good[0] + " more", good[1]]), Source=src),
        case("wrap_good", w, Scenario="plain", Run=run_good, Counts=failed),
        case("wrap_not_finished", w, Scenario="plain", Run=dict(run_good, Finished=False), Counts=failed),
        case("wrap_no_failed_run", w, Scenario="plain", Run=run_good, Counts={"failedRun": False}),
        case("wrap_setup_old", w, Scenario="plain", Run=dict(run_good, Setup=run_old["Setup"]), Counts=failed),
        case("wrap_console_old", w, Scenario="plain", Run=dict(run_good, Console=run_old["Console"]), Counts=failed),
        case("wrap_both_old", w, Scenario="plain", Run=run_old, Counts=failed),
    ]


def run_mutated(script, judges, cases, old, new, names):
    """Run the named cases against a copy of the script in which `old` (which must occur exactly once) is replaced by `new`."""
    text = mutate(norm(Path(script).read_text(encoding="utf-8")), old, new)
    with tempfile.TemporaryDirectory() as d:
        mutated = Path(d) / "mutated.ps1"
        mutated.write_text(text, encoding="utf-8")
        wanted = [c for c in cases if c["name"] in names]
        return run_cases(mutated, judges, wanted, d)


# --- the rows, read as text ----------------------------------------------------------------------------------------------------------

def pass_conjunction_problem(pass_line, name, operands):
    """The verdict line of a row must be exactly `name = (a) -and (b)`.

    Looking only for each operand in the line is not enough: `(a) -or (b)` holds both operands and passes a run in which one of the
    two consoles is wrong (CodeRabbit, PR #552). Returns the sentence, or None when the line is the conjunction."""
    wanted = "%s = %s" % (name, " -and ".join(operands))
    if pass_line.strip() != wanted:
        return "%s must be exactly %r, found %r" % (name, wanted, pass_line.strip())
    return None


def checkpoint_row_problems(text):
    """The row self.checkpoint.reason names its shall, judges the console of each run it reads and fails the script when it is red."""
    t = norm(text)
    found = []
    m = re.search(r"id\s*=\s*'self\.checkpoint\.reason'\s*\n\s*req\s*=\s*'([^']*)'", t)
    if not m:
        found.append("the row self.checkpoint.reason with a literal req tag is missing")
    elif m.group(1) != CKPT_TAG:
        found.append("self.checkpoint.reason must carry the literal req tag %r, found %r" % (CKPT_TAG, m.group(1)))
    accepted = "$accReason = @(Get-CheckpointReasonProblems -ConsoleText $accText)"
    declined = "$decReason = @(Get-CheckpointReasonProblems -ConsoleText $decText)"
    if t.count(accepted) != 1:
        found.append("the verdict must judge the console of the accepted run: " + accepted)
    if t.count(declined) != 1:
        found.append("the verdict must judge the console of the declined run: " + declined)
    pass_line = next((ln for ln in t.split("\n") if ln.strip().startswith("$reasonPass = ")), "")
    operands = ("($accReason.Count -eq 0)", "($decReason.Count -eq 0)")
    for need in operands:
        if need not in pass_line:
            found.append("$reasonPass must require " + need)
    problem = pass_conjunction_problem(pass_line, "$reasonPass", operands)
    if problem:
        found.append(problem)
    if "pass    = $reasonPass" not in t:
        found.append("the row must take its pass value from $reasonPass")
    exit_line = next((ln for ln in t.split("\n") if ln.startswith("if (-not ($acceptPass")), "")
    if exit_line != "if (-not ($acceptPass -and $declinePass -and $riskPass -and $reasonPass)) { exit 1 }":
        found.append("the script must exit 1 when any of its four verdicts is false, found %r" % exit_line)
    if not t.rstrip().endswith("{ exit 1 }\nexit 0"):
        found.append("the script must end with its own exit 1 and exit 0")
    ids_line = next((ln for ln in t.split("\n") if ln.startswith("$ndjsonIds = ")), "")
    if "'self.checkpoint.reason'" not in ids_line:
        found.append("$ndjsonIds must list self.checkpoint.reason (the rows of a skipped run are written from it)")
    return found


def lastchance_row_problems(text):
    """The row self.lastchance.choices names its shall, judges the console of the worked and errline runs and fails the script when red."""
    t = norm(text)
    found = []
    m = re.search(r"id\s*=\s*'self\.lastchance\.choices'\s*\n\s*req\s*=\s*'([^']*)'", t)
    if not m:
        found.append("the row self.lastchance.choices with a literal req tag is missing")
    elif m.group(1) != LC_TAG:
        found.append("self.lastchance.choices must carry the literal req tag %r, found %r" % (LC_TAG, m.group(1)))
    worked = "$wChoices = @(Get-LastChanceChoiceProblems -ConsoleText $w.Console)"
    errline = "$eChoices = @(Get-LastChanceChoiceProblems -ConsoleText $e.Console)"
    if t.count(worked) != 1:
        found.append("the verdict must judge the console of the worked run: " + worked)
    if t.count(errline) != 1:
        found.append("the verdict must judge the console of the errline run: " + errline)
    pass_line = next((ln for ln in t.split("\n") if ln.strip().startswith("$chPass = ")), "")
    operands = ("($wChoices.Count -eq 0)", "($eChoices.Count -eq 0)")
    for need in operands:
        if need not in pass_line:
            found.append("$chPass must require " + need)
    problem = pass_conjunction_problem(pass_line, "$chPass", operands)
    if problem:
        found.append(problem)
    if t.count("if (-not $chPass) { $allPass = $false }") != 1:
        found.append("a red choices row must set $allPass to false, which is the exit code of the script")
    if "pass    = $chPass" not in t:
        found.append("the row must take its pass value from $chPass")
    if not t.rstrip().endswith("if (-not $allPass) { exit 1 }\nexit 0"):
        found.append("the script must end with its own exit 1 and exit 0")
    return found


def hint_row_problems(text):
    """The row self.hint.runtime_mismatch names its shall, judges the plain run and fails the script when it is red."""
    t = norm(text)
    found = []
    m = re.search(r"id = 'self\.hint\.runtime_mismatch'; req = '([^']*)'", t)
    if not m:
        found.append("the row self.hint.runtime_mismatch with a literal req tag is missing")
    elif m.group(1) != HINT_REQ:
        found.append("self.hint.runtime_mismatch must carry the literal req tag %r, found %r" % (HINT_REQ, m.group(1)))
    call = "$mismatchProblems = @(Get-RuntimeMismatchProblems -Scenario 'plain' -Run $plain -Counts $plainCounts)"
    if t.count(call) != 1:
        found.append("the verdict must judge the plain run: " + call)
    if t.count("if ($mismatchProblems.Count -gt 0) { $allPass = $false }") != 1:
        found.append("a red row must set $allPass to false, which is the exit code of the script")
    if "pass = [bool]($mismatchProblems.Count -eq 0)" not in t:
        found.append("the row must be green exactly when the judge found nothing")
    ids_line = next((ln for ln in t.split("\n") if ln.startswith("$allIds = ")), "")
    if "'self.hint.runtime_mismatch'" not in ids_line:
        found.append("$allIds must list self.hint.runtime_mismatch (the rows of a skipped run are written from it)")
    if "'self.hint.runtime_mismatch' = '%s'" % HINT_REQ not in t:
        found.append("$reqOf must give the skipped row the tag %s" % HINT_REQ)
    if not t.rstrip().endswith("if (-not $allPass) { exit 1 }\nexit 0"):
        found.append("the script must end with its own exit 1 and exit 0")
    return found


# --- the tests -----------------------------------------------------------------------------------------------------------------------

class JudgesExpectThePinnedLines(unittest.TestCase):
    """The lines a judge compares the text with are the lines this file pins (the batch file's lines are pinned by the same constants)."""

    def test_the_checkpoint_judge(self):
        self.assertEqual(want_lines(CHECKPOINT.read_text(encoding="utf-8"), "Get-CheckpointReasonProblems"), CKPT_LINES)

    def test_the_last_chance_judge(self):
        self.assertEqual(want_lines(LASTCHANCE.read_text(encoding="utf-8"), "Get-LastChanceChoiceProblems"), LC_LINES)

    def test_the_hint_judge(self):
        self.assertEqual(want_lines(HINT.read_text(encoding="utf-8"), "Get-RuntimeMismatchHintProblems"), HINT_LINES)

    def test_the_helper_that_reads_the_lines_says_nothing_for_a_missing_function(self):
        self.assertEqual(want_lines("function Other {\n    $want = @(\n        'x'\n    )\n}\n", "Get-CheckpointReasonProblems"), [])

    def test_the_reason_leads_its_own_line_and_the_old_wording_is_not_a_pinned_line(self):
        self.assertTrue(CKPT_REASON.startswith("*** As an extra diagnostic check"))
        self.assertNotIn(CKPT_OLD_REASON, CKPT_LINES)
        for old in LC_OLD:
            self.assertNotIn(old, LC_LINES)
        self.assertNotIn(HINT_OLD, HINT_LINES)

    def test_the_wordings_say_what_the_field_feedback_asked_for(self):
        # W and N (decided 2026-12-17): W ends normally without the warning, N keeps the build and shows the warning. Item 143:
        # the person has seen no warning when the offer is shown, so no line names one; a note says W and N only change the
        # closing summary and nothing is saved for later runs. R runs the
        # program once more with Python and asks again, and names the risk; the line of C says what a pass under Miniconda changes
        # in later runs, and the condition the batch file has (a run that sets up the environment again). Since open question 2
        # was answered B (README REQ-009.9 and REQ-009.26) an earlier error under uv no longer stops the record, so the line no
        # longer names it.
        for line in (LC_W, LC_N, LC_NOTE):
            self.assertNotIn("warning", line)
        self.assertIn("only change the closing summary", LC_NOTE)
        self.assertIn("Nothing is saved for later runs", LC_NOTE)
        self.assertIn("This is the default", LC_N)
        self.assertIn("once more with Python", LC_R)
        self.assertIn("choose again", LC_R)
        self.assertIn("running it twice could cause harm", LC_R)
        self.assertIn("later runs", LC_C_LATER)
        self.assertIn("Miniconda", LC_C_LATER)
        self.assertNotIn("no other error", LC_C_LATER)
        self.assertIn("set up the environment again", LC_C_LATER)
        # the hint: an EXE and the interpreter often differ, so the failure alone blames neither the bootstrapper nor the program
        self.assertIn("often behave differently", HINT_LINES[0])
        self.assertIn("bootstrapper", HINT_LINES[0])
        self.assertIn("your program", HINT_LINES[0])

    def test_no_pinned_line_holds_a_character_that_cmd_exe_or_log_would_treat_as_syntax(self):
        # the lines are echoed unquoted by echo and :log, so none may hold one of these (the batch file's own rule)
        for line in CKPT_LINES + LC_LINES + HINT_LINES:
            line.encode("ascii")
            for ch in '%^&<>|!"':
                self.assertNotIn(ch, line, line)


@unittest.skipUnless(PWSH, "pwsh not available")
class CheckpointJudgeOnSyntheticConsoles(unittest.TestCase):
    """The judge of self.checkpoint.reason, alone and in strict mode: a good console passes and each wrong one is named."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.r = run_cases(CHECKPOINT, CKPT_JUDGES, checkpoint_cases(), d)

    lines = CKPT_LINES

    def only(self, name, *needles):
        found = self.r[name]
        self.assertEqual(len(found), 1, (name, found))
        for needle in needles:
            self.assertIn(needle, found[0], (name, found))

    def test_a_console_with_the_lines_in_order_is_clean_in_both_line_endings_with_trailing_blanks_and_other_text(self):
        for name in ("good", "good_lf_only", "good_trailing_blanks", "good_other_text_around"):
            self.assertEqual(self.r[name], [], name)

    def test_an_empty_console_names_every_line(self):
        self.assertEqual(len(self.r["empty"]), len(self.lines), self.r["empty"])
        for line in self.lines:
            self.assertTrue(any(line in f and "0 time(s)" in f for f in self.r["empty"]), (line, self.r["empty"]))

    def test_a_missing_line_is_one_problem_that_names_its_text(self):
        for i, line in enumerate(self.lines):
            self.only("missing_%d" % i, line, "0 time(s)")

    def test_a_line_printed_twice_is_one_problem_that_names_its_text(self):
        for i, line in enumerate(self.lines):
            self.only("twice_after_%d" % i, line, "2 time(s)")

    def test_a_changed_letter_case_and_a_longer_line_are_each_a_missing_line(self):
        for i, line in enumerate(self.lines):
            self.only("upper_%d" % i, line, "0 time(s)")
            self.only("longer_%d" % i, line, "0 time(s)")

    def test_two_lines_in_the_wrong_order_are_named_by_their_places(self):
        self.assertEqual(len(self.r["swapped_first_two"]), 2, self.r["swapped_first_two"])
        for found in self.r["swapped_first_two"]:
            self.assertIn("not directly one after the other", found)

    def test_a_line_between_the_lines_is_named_by_the_places_of_its_neighbours(self):
        # console lines: 1 status, 2 blank, 3 heading, 4 reason, 5 the extra line, 6 risk
        self.only("line_inserted_between", "not directly one after the other", "line 6 does not follow line 4")

    def test_the_old_wording_of_the_reason_is_one_problem_that_names_the_new_line(self):
        self.only("old_wording", CKPT_REASON, "0 time(s)")


@unittest.skipUnless(PWSH, "pwsh not available")
class LastChanceJudgeOnSyntheticConsoles(CheckpointJudgeOnSyntheticConsoles):
    """The judge of self.lastchance.choices (the same shape: eight lines, once each, in order, directly one after the other)."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.r = run_cases(LASTCHANCE, LC_JUDGES, lastchance_cases(), d)

    lines = LC_LINES

    def test_a_line_between_the_lines_is_named_by_the_places_of_its_neighbours(self):
        # console lines: 1 status, 2 blank, 3 lead, 4 note, 5 the extra line, 6 [W] ...
        self.only("line_inserted_between", "not directly one after the other", "line 6 does not follow line 4")

    def test_the_old_wording_of_the_reason_is_one_problem_that_names_the_new_line(self):
        pass  # the checkpoint's old reason does not exist here; the old wording of this offer is the next test

    def test_the_old_wording_of_w_and_n_and_the_missing_later_runs_line_are_each_named(self):
        found = self.r["old_wording"]
        self.assertEqual(len(found), 5, found)
        for line in (LC_NOTE, LC_W, LC_R, LC_C_LATER, LC_N):
            self.assertTrue(any(line in f and "0 time(s)" in f for f in found), (line, found))

    def test_the_previous_wording_without_r_is_named(self):
        found = self.r["previous_wording"]
        self.assertEqual(len(found), 4, found)
        for line in (LC_NOTE, LC_W, LC_R, LC_N):
            self.assertTrue(any(line in f and "0 time(s)" in f for f in found), (line, found))

    def test_the_wording_that_named_a_warning_is_named(self):
        found = self.r["wording_with_warning"]
        self.assertEqual(len(found), 3, found)
        for line in (LC_NOTE, LC_W, LC_N):
            self.assertTrue(any(line in f and "0 time(s)" in f for f in found), (line, found))


@unittest.skipUnless(PWSH, "pwsh not available")
class HintJudgeOnSyntheticText(unittest.TestCase):
    """The judges of self.hint.runtime_mismatch: the two tagged lines of one text, and the run (setup log and console) around them."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.r = run_cases(HINT, HINT_JUDGES, hint_cases(), d)

    def only(self, name, *needles):
        found = self.r[name]
        self.assertEqual(len(found), 1, (name, found))
        for needle in needles:
            self.assertIn(needle, found[0], (name, found))

    def test_two_tagged_lines_are_clean_in_both_line_endings_with_trailing_blanks_and_with_or_without_a_time_stamp(self):
        for name in ("hint_good", "hint_good_lf_only", "hint_good_trailing_blanks", "hint_good_tag_at_line_start"):
            self.assertEqual(self.r[name], [], name)

    def test_no_tagged_line_is_a_count_problem_that_names_the_source(self):
        self.only("hint_empty", "plain console", "0 line(s) tagged [HINT][RUNTIME_MISMATCH]", "expected 2")

    def test_the_old_single_line_is_a_count_problem(self):
        self.only("hint_old_wording", "1 line(s)", "expected 2")
        self.only("hint_missing_first", "1 line(s)", "expected 2")

    def test_a_third_tagged_line_is_a_count_problem(self):
        self.only("hint_three_lines", "3 line(s)", "expected 2")

    def test_a_tag_in_another_letter_case_is_no_tag(self):
        self.only("hint_tag_lowercase", "0 line(s)", "expected 2")

    def test_a_changed_line_is_named_by_its_number_with_both_texts(self):
        self.only("hint_first_changed", "hint line 1", "sometimes", "often")
        self.only("hint_second_changed", "hint line 2", "data folder", "data file")

    def test_a_changed_letter_case_and_text_after_the_line_are_a_changed_line(self):
        self.only("hint_lowercase", "hint line 1")
        self.only("hint_extra_text_after_tag_line", "hint line 1", "more")

    def test_the_two_lines_in_the_wrong_order_are_two_changed_lines(self):
        found = self.r["hint_swapped"]
        self.assertEqual(len(found), 2, found)
        self.assertIn("hint line 1", found[0])
        self.assertIn("hint line 2", found[1])

    def test_a_run_with_the_hint_in_its_setup_log_and_its_console_is_clean(self):
        self.assertEqual(self.r["wrap_good"], [])

    def test_a_run_that_did_not_finish_says_so_and_nothing_else(self):
        self.only("wrap_not_finished", "plain: the bootstrap did not finish within the time limit")

    def test_a_run_whose_exe_check_did_not_fail_says_so_and_nothing_else(self):
        self.only("wrap_no_failed_run", "plain: the EXE verification run did not fail, so no hint is expected")

    def test_the_old_wording_in_one_of_the_two_texts_names_that_text(self):
        self.only("wrap_setup_old", "plain setup log:", "1 line(s)")
        self.only("wrap_console_old", "plain console:", "1 line(s)")

    def test_the_old_wording_in_both_texts_is_one_problem_for_each(self):
        found = self.r["wrap_both_old"]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(found[0].startswith("plain setup log:"), found)
        self.assertTrue(found[1].startswith("plain console:"), found)


class RowsArePinned(unittest.TestCase):
    def test_the_real_scripts_are_in_order(self):
        self.assertEqual(checkpoint_row_problems(CHECKPOINT.read_text(encoding="utf-8")), [])
        self.assertEqual(lastchance_row_problems(LASTCHANCE.read_text(encoding="utf-8")), [])
        self.assertEqual(hint_row_problems(HINT.read_text(encoding="utf-8")), [])

    # --- self.checkpoint.reason ---
    def cp(self):
        return norm(CHECKPOINT.read_text(encoding="utf-8"))

    def test_a_checkpoint_row_that_stops_naming_the_shall_is_reported(self):
        bad = mutate(self.cp(), "id      = 'self.checkpoint.reason'\n    req     = 'REQ-018.8, REQ-018.38'", "id      = 'self.checkpoint.reason'\n    req     = 'REQ-018'")
        self.assertTrue(any("must carry the literal req tag" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_row_that_is_missing_is_reported(self):
        bad = mutate(self.cp(), "id      = 'self.checkpoint.reason'", "id      = $reasonId")
        self.assertTrue(any("is missing" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_verdict_that_judges_another_runs_console_is_reported(self):
        bad = mutate(self.cp(), "$accReason = @(Get-CheckpointReasonProblems -ConsoleText $accText)",
                     "$accReason = @(Get-CheckpointReasonProblems -ConsoleText $decText)")
        self.assertTrue(any("console of the accepted run" in f for f in checkpoint_row_problems(bad)))
        bad = mutate(self.cp(), "$decReason = @(Get-CheckpointReasonProblems -ConsoleText $decText)",
                     "$decReason = @(Get-CheckpointReasonProblems -ConsoleText $accText)")
        self.assertTrue(any("console of the declined run" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_pass_line_that_ignores_a_run_is_reported(self):
        bad = mutate(self.cp(), " -and ($decReason.Count -eq 0)\n", "\n")
        self.assertTrue(any("must require ($decReason.Count -eq 0)" in f for f in checkpoint_row_problems(bad)))
        bad = mutate(self.cp(), "$reasonPass = ($accReason.Count -eq 0) -and", "$reasonPass = $true -and")
        self.assertTrue(any("must require ($accReason.Count -eq 0)" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_pass_line_that_needs_only_one_run_is_reported(self):
        # both operands are still in the line, so the check above has nothing to say; only the exact-line check catches an -or
        good = "$reasonPass = ($accReason.Count -eq 0) -and ($decReason.Count -eq 0)"
        bad = mutate(self.cp(), good, "$reasonPass = ($accReason.Count -eq 0) -or ($decReason.Count -eq 0)")
        found = checkpoint_row_problems(bad)
        self.assertTrue(any("$reasonPass must be exactly" in f for f in found), found)
        self.assertFalse(any("must require" in f for f in found), found)
        bad = mutate(self.cp(), good, good + " -or $true")
        found = checkpoint_row_problems(bad)
        self.assertTrue(any("$reasonPass must be exactly" in f for f in found), found)
        self.assertFalse(any("must require" in f for f in found), found)

    def test_a_checkpoint_row_that_ignores_its_verdict_is_reported(self):
        bad = mutate(self.cp(), "    pass    = $reasonPass\n", "    pass    = $true\n")
        self.assertTrue(any("pass value from $reasonPass" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_script_that_does_not_fail_on_a_red_reason_is_reported(self):
        bad = mutate(self.cp(), " -and $riskPass -and $reasonPass)) { exit 1 }", " -and $riskPass)) { exit 1 }")
        self.assertTrue(any("must exit 1" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_script_without_its_own_exit_codes_is_reported(self):
        bad = mutate(self.cp(), "{ exit 1 }\nexit 0\n", "{ exit 1 }\n")
        self.assertTrue(any("own exit 1 and exit 0" in f for f in checkpoint_row_problems(bad)))

    def test_a_checkpoint_skip_list_that_forgets_the_row_is_reported(self):
        bad = mutate(self.cp(), ", 'self.checkpoint.reason')\n", ")\n")
        self.assertTrue(any("$ndjsonIds must list" in f for f in checkpoint_row_problems(bad)))

    # --- self.lastchance.choices ---
    def lc(self):
        return norm(LASTCHANCE.read_text(encoding="utf-8"))

    def test_a_last_chance_row_that_stops_naming_the_shall_is_reported(self):
        bad = mutate(self.lc(), "id      = 'self.lastchance.choices'\n        req     = 'REQ-018.23, REQ-018.39'",
                     "id      = 'self.lastchance.choices'\n        req     = 'REQ-018'")
        self.assertTrue(any("must carry the literal req tag" in f for f in lastchance_row_problems(bad)))

    def test_a_last_chance_row_that_is_missing_is_reported(self):
        bad = mutate(self.lc(), "id      = 'self.lastchance.choices'", "id      = $choicesId")
        self.assertTrue(any("is missing" in f for f in lastchance_row_problems(bad)))

    def test_a_last_chance_verdict_that_judges_another_runs_console_is_reported(self):
        bad = mutate(self.lc(), "$wChoices = @(Get-LastChanceChoiceProblems -ConsoleText $w.Console)",
                     "$wChoices = @(Get-LastChanceChoiceProblems -ConsoleText $e.Console)")
        self.assertTrue(any("console of the worked run" in f for f in lastchance_row_problems(bad)))
        bad = mutate(self.lc(), "$eChoices = @(Get-LastChanceChoiceProblems -ConsoleText $e.Console)",
                     "$eChoices = @(Get-LastChanceChoiceProblems -ConsoleText $w.Console)")
        self.assertTrue(any("console of the errline run" in f for f in lastchance_row_problems(bad)))

    def test_a_last_chance_pass_line_that_ignores_a_run_is_reported(self):
        bad = mutate(self.lc(), " -and ($eChoices.Count -eq 0)\n", "\n")
        self.assertTrue(any("must require ($eChoices.Count -eq 0)" in f for f in lastchance_row_problems(bad)))
        bad = mutate(self.lc(), "$chPass = ($wChoices.Count -eq 0) -and", "$chPass = $true -and")
        self.assertTrue(any("must require ($wChoices.Count -eq 0)" in f for f in lastchance_row_problems(bad)))

    def test_a_last_chance_pass_line_that_needs_only_one_run_is_reported(self):
        # both operands are still in the line, so the check above has nothing to say; only the exact-line check catches an -or
        good = "$chPass = ($wChoices.Count -eq 0) -and ($eChoices.Count -eq 0)"
        bad = mutate(self.lc(), good, "$chPass = ($wChoices.Count -eq 0) -or ($eChoices.Count -eq 0)")
        found = lastchance_row_problems(bad)
        self.assertTrue(any("$chPass must be exactly" in f for f in found), found)
        self.assertFalse(any("must require" in f for f in found), found)
        bad = mutate(self.lc(), good, good + " -or $true")
        found = lastchance_row_problems(bad)
        self.assertTrue(any("$chPass must be exactly" in f for f in found), found)
        self.assertFalse(any("must require" in f for f in found), found)

    def test_a_last_chance_row_that_ignores_its_verdict_is_reported(self):
        bad = mutate(self.lc(), "        pass    = $chPass\n", "        pass    = $true\n")
        self.assertTrue(any("pass value from $chPass" in f for f in lastchance_row_problems(bad)))

    def test_a_last_chance_script_that_does_not_fail_on_a_red_choices_row_is_reported(self):
        bad = mutate(self.lc(), "    if (-not $chPass) { $allPass = $false }\n", "")
        self.assertTrue(any("must set $allPass to false" in f for f in lastchance_row_problems(bad)))

    def test_a_last_chance_script_without_its_own_exit_codes_is_reported(self):
        bad = mutate(self.lc(), "if (-not $allPass) { exit 1 }\nexit 0\n", "if (-not $allPass) { exit 1 }\n")
        self.assertTrue(any("own exit 1 and exit 0" in f for f in lastchance_row_problems(bad)))

    # --- self.hint.runtime_mismatch ---
    def hn(self):
        return norm(HINT.read_text(encoding="utf-8"))

    def test_a_hint_row_that_stops_naming_the_shall_is_reported(self):
        bad = mutate(self.hn(), "id = 'self.hint.runtime_mismatch'; req = 'REQ-007.9, REQ-007.21'", "id = 'self.hint.runtime_mismatch'; req = 'REQ-007'")
        self.assertTrue(any("must carry the literal req tag" in f for f in hint_row_problems(bad)))

    def test_a_hint_row_that_is_missing_is_reported(self):
        bad = mutate(self.hn(), "id = 'self.hint.runtime_mismatch'; req = 'REQ-007.9, REQ-007.21'", "id = $mismatchId; req = 'REQ-007.9, REQ-007.21'")
        self.assertTrue(any("is missing" in f for f in hint_row_problems(bad)))

    def test_a_hint_verdict_that_judges_another_run_is_reported(self):
        bad = mutate(self.hn(), "-Scenario 'plain' -Run $plain -Counts $plainCounts)", "-Scenario 'plain' -Run $rep -Counts $repCounts)")
        self.assertTrue(any("must judge the plain run" in f for f in hint_row_problems(bad)))

    def test_a_hint_row_that_ignores_its_verdict_is_reported(self):
        bad = mutate(self.hn(), "pass = [bool]($mismatchProblems.Count -eq 0)", "pass = $true")
        self.assertTrue(any("green exactly when the judge found nothing" in f for f in hint_row_problems(bad)))

    def test_a_hint_script_that_does_not_fail_on_a_red_row_is_reported(self):
        bad = mutate(self.hn(), "if ($mismatchProblems.Count -gt 0) { $allPass = $false }\n", "")
        self.assertTrue(any("must set $allPass to false" in f for f in hint_row_problems(bad)))

    def test_a_hint_skip_list_that_forgets_the_row_or_its_tag_is_reported(self):
        bad = mutate(self.hn(), "'self.hint.datafile.capture', 'self.hint.runtime_mismatch', 'self.launch.count.repaired_run'",
                     "'self.hint.datafile.capture', 'self.launch.count.repaired_run'")
        self.assertTrue(any("$allIds must list" in f for f in hint_row_problems(bad)))
        bad = mutate(self.hn(), "; 'self.hint.runtime_mismatch' = 'REQ-007.9, REQ-007.21'\n", "\n")
        self.assertTrue(any("$reqOf must give" in f for f in hint_row_problems(bad)))

    def test_a_hint_script_without_its_own_exit_codes_is_reported(self):
        bad = mutate(self.hn(), "if (-not $allPass) { exit 1 }\nexit 0\n", "if (-not $allPass) { exit 1 }\n")
        self.assertTrue(any("own exit 1 and exit 0" in f for f in hint_row_problems(bad)))


@unittest.skipUnless(PWSH, "pwsh not available")
class BlockJudgeCanFail(unittest.TestCase):
    """A judge that quietly stops judging would pass every run, so the cases run against mutated copies of the script.

    The two block judges (the checkpoint's and the last-chance offer's) have the same body; each class below runs the same mutations
    against its own script."""

    script = CHECKPOINT
    judges = CKPT_JUDGES
    lines = CKPT_LINES

    def cases(self):
        return checkpoint_cases()

    def go(self, old, new, names):
        return run_mutated(self.script, self.judges, self.cases(), old, new, names)

    def test_a_judge_that_ignores_case_is_caught(self):
        got = self.go("$consoleLines[$i] -ceq $line", "$consoleLines[$i] -eq $line", ["upper_0"])
        self.assertEqual(got["upper_0"], [])

    def test_a_judge_that_matches_a_part_of_a_line_is_caught(self):
        got = self.go("$consoleLines[$i] -ceq $line", "$consoleLines[$i].Contains($line)", ["longer_0"])
        self.assertEqual(got["longer_0"], [])

    def test_a_judge_that_accepts_a_repeated_line_is_caught(self):
        got = self.go("if ($hits.Count -ne 1) {", "if ($hits.Count -lt 1) {", ["twice_after_0"])
        self.assertEqual(got["twice_after_0"], [])

    def test_a_judge_that_forgets_the_order_is_caught(self):
        got = self.go("if ($positions[$k] -ne ($positions[$k - 1] + 1)) {", "if ($false) {",
                      ["swapped_first_two", "line_inserted_between"])
        self.assertEqual(got["swapped_first_two"], [])
        self.assertEqual(got["line_inserted_between"], [])

    def test_a_judge_that_forgets_a_line_no_longer_names_it(self):
        got = self.go("        '%s',\n" % ps_quote(self.lines[1]), "", ["missing_1"])
        # the judge may still say something about the lines it has left, but it must not name the line it forgot
        self.assertFalse(any(self.lines[1] in f for f in got["missing_1"]), got)
        self.assertEqual(got["missing_1"], [])

    def test_a_judge_that_forgets_the_last_line_no_longer_names_it(self):
        last = self.lines[-1]
        # the comma that ends the line before it goes too, or the array would end in a comma and not parse
        got = self.go(",\n        '%s'\n    )\n" % ps_quote(last), "\n    )\n", ["missing_%d" % (len(self.lines) - 1)])
        self.assertEqual(got["missing_%d" % (len(self.lines) - 1)], [])


@unittest.skipUnless(PWSH, "pwsh not available")
class LastChanceBlockJudgeCanFail(BlockJudgeCanFail):
    script = LASTCHANCE
    judges = LC_JUDGES
    lines = LC_LINES

    def cases(self):
        return lastchance_cases()


@unittest.skipUnless(PWSH, "pwsh not available")
class HintJudgeCanFail(unittest.TestCase):
    def go(self, old, new, names):
        return run_mutated(HINT, HINT_JUDGES, hint_cases(), old, new, names)

    def test_a_judge_that_ignores_case_is_caught(self):
        got = self.go("$got[$i] -cne $want[$i]", "$got[$i] -ne $want[$i]", ["hint_lowercase"])
        self.assertEqual(got["hint_lowercase"], [])

    def test_a_judge_that_accepts_a_third_line_is_caught(self):
        got = self.go("if ($got.Count -ne $want.Count) {", "if ($got.Count -lt $want.Count) {", ["hint_three_lines"])
        self.assertEqual(got["hint_three_lines"], [])

    def test_a_judge_that_stops_trimming_the_text_after_the_tag_fails_a_good_text(self):
        # the line :log prints is the tag, a space and the text: without Trim() every good line would read with a leading space
        got = self.go("$line.Substring($at + $tag.Length).Trim()", "$line.Substring($at + $tag.Length)", ["hint_good"])
        self.assertEqual(len(got["hint_good"]), 2, got)

    def test_a_judge_that_ignores_the_case_of_the_tag_is_caught(self):
        got = self.go("[System.StringComparison]::Ordinal)", "[System.StringComparison]::OrdinalIgnoreCase)", ["hint_tag_lowercase"])
        self.assertEqual(got["hint_tag_lowercase"], [])

    def test_a_judge_that_forgets_its_first_line_no_longer_names_it(self):
        got = self.go("        '%s',\n" % HINT_LINES[0], "", ["hint_missing_first"])
        self.assertEqual(got["hint_missing_first"], [])

    def test_a_run_judge_that_ignores_an_unfinished_run_is_caught(self):
        old = ("function Get-RuntimeMismatchProblems {\n    param([string]$Scenario, $Run, $Counts)\n"
               "    $out = New-Object System.Collections.ArrayList\n    if (-not $Run.Finished) {")
        new = old.replace("if (-not $Run.Finished) {", "if ($false) {")
        got = self.go(old, new, ["wrap_not_finished"])
        # without the check the unfinished run is judged by its text, which is good, so nothing is reported
        self.assertEqual(got["wrap_not_finished"], [])

    def test_a_run_judge_that_ignores_a_run_that_did_not_fail_is_caught(self):
        old = ('    if (-not $Counts.failedRun) { [void]$out.Add("${Scenario}: the EXE verification run did not fail, '
               'so no hint is expected"); return $out.ToArray() }\n')
        got = self.go(old, "", ["wrap_no_failed_run"])
        self.assertEqual(got["wrap_no_failed_run"], [])

    def test_a_run_judge_that_reads_only_the_console_is_caught(self):
        old = ('    foreach ($p in @(Get-RuntimeMismatchHintProblems -Text $Run.Setup -Source "${Scenario} setup log")) '
               '{ [void]$out.Add($p) }\n')
        got = self.go(old, "", ["wrap_setup_old"])
        self.assertEqual(got["wrap_setup_old"], [])

    def test_a_run_judge_that_reads_only_the_setup_log_is_caught(self):
        old = ('    foreach ($p in @(Get-RuntimeMismatchHintProblems -Text $Run.Console -Source "${Scenario} console")) '
               '{ [void]$out.Add($p) }\n')
        got = self.go(old, "", ["wrap_console_old"])
        self.assertEqual(got["wrap_console_old"], [])


# --- the batch file: where each wording stands, and what the last-chance choices really do -------------------------------------------------
BATCH = REPO / "run_setup.bat"
DEMO = REPO / "docs" / "demo-bootstrapper-output.md"
CKPT_QUESTION = 'set /p "HP_CHECKPOINT_RAW=  Run again via the interpreter now? [Y/N] "'
LC_QUESTION = 'set /p "HP_LC_RAW=  Your choice, W or R or C or N [N]: "'
HINT_OLD_BATCH = "Standalone EXE behavior differs from the Python runtime"
# the only live lines the W branch and the neither branch of the last-chance offer may hold: they log the answer and end the offer
LC_QUIET_PREFIXES = ('set "HP_LC_STATE=', 'set "HP_LC_PASS=', 'call :log "[INFO] Last chance:', "call :lc_row", "goto :lc_cleanup")
LC_DISPATCH = ('if /I "%HP_LC_CHOICE%"=="W" goto :lc_worked', 'if /I "%HP_LC_CHOICE%"=="R" goto :lc_rerun',
               'if /I "%HP_LC_CHOICE%"=="C" goto :lc_cascade')
# decided 2026-12-17: W ends the run normally, without the warning. These three lines, and only in the W branch, clear both warning
# flags and keep the exit code for the note that the plain panel prints instead (HP_LC_EXIT itself is cleared at :lc_cleanup)
LC_W_ENDING = ('set "HP_EXE_VERIFY_FAILED="', 'set "HP_NOEXE_VERIFY_FAILED="', 'set "HP_LC_WORKED_EXIT=%HP_LC_EXIT%"')
LC_W_NOTE = "Note: the verification run exited with code %HP_LC_WORKED_EXIT%, and you said it worked."
# clears keys pressed while the program ran, so a stray key cannot pick a choice; it reads nothing when the input is redirected,
# runs only on an interactive run, and runs before the question shows, so that an answer typed at once is kept (Item 147)
LC_FLUSH = ('if not defined HP_CI_LANE if not defined HP_NONINTERACTIVE '
            'powershell -NoProfile -ExecutionPolicy Bypass -Command "try{if(-not [Console]::IsInputRedirected)'
            '{while([Console]::KeyAvailable){[void][Console]::ReadKey($true)}}}catch{}" >nul 2>&1')
# the discard in front of the offer and the one in front of the question asked again, with the line each stands before
LC_FIRST_SHOWN = [LC_FLUSH, "echo.", "echo *** Your program stopped with an error, exit code %HP_LC_EXIT%. ***"]
LC_ASKED_AGAIN = [LC_FLUSH, 'call :log "[INFO] Last chance: the run with Python exited with code %HP_LC_RERUN_RC%."']
PM_GIVES = re.compile(r'set "HP_PM_PASS=[^"]')


def bat_body(text):
    """The stripped live lines of a batch file: no blank lines and no rem or :: comment lines."""
    return [ln.strip() for ln in live_bat(norm(text).split("\n"))]


def section(body, label):
    """The live lines of one label up to the next label ([] when the label is missing)."""
    return label_section(body, label) if label in body else []


def span(body, start, end):
    """The live lines between the line `start` and the line `end`, labels in between included ([] unless each occurs once, in order)."""
    if body.count(start) != 1 or body.count(end) != 1 or body.index(start) > body.index(end):
        return []
    return body[body.index(start) + 1:body.index(end)]


def runs_of(lines, wanted):
    """The places (indexes) where the lines `wanted` stand directly one after the other in `lines`."""
    n = len(wanted)
    return [i for i in range(len(lines) - n + 1) if lines[i:i + n] == wanted]


def checkpoint_batch_problems(text):
    """The three echo lines of the checkpoint stand once, in order, before the gates, and the question that follows is unchanged."""
    raw = norm(text)
    sec = section(bat_body(raw), ":run_postexec_checkpoint")
    if not sec:
        return [":run_postexec_checkpoint is missing"]
    found = []
    echoes = ["echo " + ln for ln in CKPT_LINES]
    at = runs_of(sec, echoes)
    if len(at) != 1:
        found.append("the three echo lines of the checkpoint must stand once, directly one after the other, in order; "
                     "found %d place(s)" % len(at))
    else:
        gate = "if defined HP_TEST_CHECKPOINT_ANSWER ("
        if gate not in sec or sec.index(gate) < at[0] + len(echoes):
            found.append("the three echo lines must come before the gates (the prompt text is echoed unconditionally)")
    if sec.count(CKPT_QUESTION) != 1:
        found.append("the question line must stand exactly once: " + CKPT_QUESTION)
    elif at and sec.index(CKPT_QUESTION) < at[0] + len(echoes):
        found.append("the question must come after the three echo lines")
    if CKPT_OLD_REASON in raw:
        found.append("the old wording of the reason is still in the batch file")
    return found


def lastchance_batch_problems(text):
    """The eight echo lines of the last-chance choices stand once, in order, directly before the gates, and the question is unchanged."""
    raw = norm(text)
    offer = span(bat_body(raw), ":last_chance_offer", ":lc_window")
    if not offer:
        return [":last_chance_offer and :lc_window must each stand once, in that order"]
    found = []
    echoes = ["echo " + ln for ln in LC_LINES]
    at = runs_of(offer, echoes)
    if len(at) != 1:
        found.append("the eight echo lines of the last-chance choices must stand once, directly one after the other, in order; "
                     "found %d place(s)" % len(at))
    elif offer[at[0] + len(echoes):at[0] + len(echoes) + 1] != ['set "HP_LC_CHOICE="']:
        found.append('the line right after the eight echo lines must be set "HP_LC_CHOICE=" (nothing may sit between the choices '
                     "and the gates)")
    if offer.count(LC_QUESTION) != 1:
        found.append("the question line must stand exactly once: " + LC_QUESTION)
    elif at and offer.index(LC_QUESTION) < at[0] + len(echoes):
        found.append("the question must come after the eight echo lines")
    for old in LC_OLD:
        if old in raw:
            found.append("an old wording is still in the batch file: " + old)
    return found


# the three lines of the uv acquisition that decide whether uv is used at all, in the order they must stand (CLAUDE.md Item 66)
PM_DISPATCH = ("if defined HP_PVW_PROVIDER_CONDA goto :uv_skip_pvw_provider",
               "if defined HP_PM_START_CONDA goto :uv_skip_provider_memory",
               "if not defined PVW_UV_EXE goto :pvw_uv_exe_skip")


def provider_memory_dispatch_problems(body):
    """What the memory file decides: the run that reads a record naming conda must not acquire uv.

    `HP_PM_START_CONDA` is set by the read at the start; the line that tests it stands once, after the test of a forced conda and
    before the test of a PVW_UV_EXE override (which would bring uv back), and the label it goes to leaves HP_UV_EXE empty and
    skips the acquisition. A read whose answer nothing tests keeps the file looking right while a later run still downloads uv
    (CodeRabbit, PR #552). A cached EXE that is reused never reaches this code and is not part of the check."""
    found = []
    for ln in PM_DISPATCH:
        if body.count(ln) != 1:
            found.append("the uv acquisition must hold exactly one line: " + ln)
    if body.count("call :provider_memory_read") != 1:
        found.append("the memory file must be read exactly once (call :provider_memory_read)")
    if found:
        return found
    at = [body.index(ln) for ln in PM_DISPATCH]
    if at != sorted(at):
        found.append("the tests that skip uv must stand in this order: a forced conda, a remembered conda, then the PVW_UV_EXE override")
    if body.index("call :provider_memory_read") > at[1]:
        found.append("the memory file must be read before the line that tests HP_PM_START_CONDA")
    skip = section(body, ":uv_skip_provider_memory")
    if 'set "HP_UV_EXE="' not in skip or "goto :uv_acquire_done" not in skip:
        found.append(":uv_skip_provider_memory must leave HP_UV_EXE empty and go to :uv_acquire_done")
    return found


def lastchance_claim_problems(text):
    """What the eight lines promise is what the batch file does.

    W and N: the answer is logged and the offer ends, nothing that a later run reads is set. C: sets the approval the main line acts
    on, and the cascade downloads Miniconda only when it is not there. Later runs start with Miniconda only through the memory file,
    which is written only under a pass (a verification run that exited 0, a confirmed window, or a yes to the Miniconda question of
    Item 144) on conda after uv was tried, in a run whose state is still ok, and which only a run that sets up the environment
    again reads (the cached-EXE path returns first)."""
    body = bat_body(text)
    worked = section(body, ":lc_worked")
    resolve = span(body, ":lc_gate_resolve", ":lc_worked")
    if not worked or not resolve:
        return ["the labels :lc_gate_resolve and :lc_worked must each stand once, in that order"]
    found = []
    for name, lines, allowed in (("W (:lc_worked)", worked, LC_W_ENDING), ("N (the lines after :lc_gate_resolve)", resolve, ())):
        for ln in lines:
            if not (ln.startswith(LC_QUIET_PREFIXES) or ln in LC_DISPATCH or ln in allowed):
                found.append("the %s branch may only log the answer%s, found: %s"
                             % (name, " and end without the warning" if allowed else "", ln))
    for ln in LC_W_ENDING:
        if worked.count(ln) != 1:
            found.append("the W branch (:lc_worked) must hold the line once, so W ends without the warning: " + ln)
    found.extend(lastchance_ending_problems(body))
    found.extend(lastchance_rerun_problems(body))
    if 'set "HP_CASCADE_APPROVED=1"' not in section(body, ":lc_cascade"):
        found.append("the C branch (:lc_cascade) must set HP_CASCADE_APPROVED, which the main line reads")
    if body.count("if defined HP_CASCADE_APPROVED goto :provider_cascade") != 1:
        found.append("the main line must go to :provider_cascade when HP_CASCADE_APPROVED is set (exactly one such line)")
    acquire = section(body, ":cascade_acquire_conda")
    guard, download = "if defined CONDA_BAT goto :eof", "call :download_miniconda_exe"
    if guard not in acquire or download not in acquire or acquire.index(guard) > acquire.index(download):
        found.append(":cascade_acquire_conda must leave at once when Miniconda is already there, before it downloads "
                     "(C downloads it if needed)")
    gives = [ln for ln in body if PM_GIVES.search(ln)]
    in_note = [ln for ln in section(body, ":provider_memory_note_pass") if PM_GIVES.search(ln)]
    in_yes = [ln for ln in section(body, ":lc_window_yes") if PM_GIVES.search(ln)]
    in_conda = [ln for ln in section(body, ":lc_conda_yes") if PM_GIVES.search(ln)]
    if len(gives) != 4 or len(in_note) != 2 or len(in_yes) != 1 or len(in_conda) != 1:
        found.append("HP_PM_PASS may get a value in exactly four places, two in :provider_memory_note_pass (a verification run "
                     "that exited 0), one in :lc_window_yes (a confirmed window) and one in :lc_conda_yes (a yes under Miniconda); "
                     "found %d in all, %d, %d and %d there" % (len(gives), len(in_note), len(in_yes), len(in_conda)))
    if body.count("if defined HP_PM_PASS call :provider_memory_write") != 1:
        found.append("the memory file may be written only when HP_PM_PASS is set (exactly one such call)")
    write = section(body, ":provider_memory_write")
    for need in ("if not defined HP_PM_PASS exit /b 0", 'if /i not "%HP_ENV_MODE%"=="conda" exit /b 0',
                 "if not defined HP_CASCADE_TRIED_UV exit /b 0"):
        if need not in write:
            found.append(":provider_memory_write must keep the line: " + need)
    written = '"~provider.state.json" || goto :pm_write_failed'
    if not any(ln.startswith('echo {"version":1,"provider":"conda"') and ln.endswith(written) for ln in write):
        found.append(":provider_memory_write must write the record for conda into ~provider.state.json and leave on a failure")
    if body.count("call :provider_memory_read") != 1 or 'set "HP_PM_START_CONDA=1"' not in section(body, ":provider_memory_read"):
        found.append("the memory file must be read once at the start and make the run start with conda (HP_PM_START_CONDA)")
    found.extend(provider_memory_dispatch_problems(body))
    return found


def lastchance_ending_problems(body):
    """W ends without the warning (decided 2026-12-17): the plain panels say what the user said, nothing else clears the flags.

    The post-flight panel and the no-EXE panel each print the note in their plain branch, after the warning dispatch, so the note
    shows only once a flag was cleared; HP_LC_WORKED_EXIT is cleared at the start of a run and given a value only by a yes of the
    user: the W answer, and the yes to the Miniconda question of Item 144."""
    found = []
    note = "if defined HP_LC_WORKED_EXIT echo    " + LC_W_NOTE
    for label, dispatch, end in ((":print_postflight_briefing", "if defined HP_EXE_VERIFY_FAILED goto :pfb_caveat", ":pfb_caveat"),
                                 (":print_no_exe_briefing", "if defined HP_NOEXE_VERIFY_FAILED goto :noexe_caveat", ":noexe_caveat")):
        plain = span(body, dispatch, end) if dispatch in body else []
        if plain.count(note) != 1:
            found.append("the plain branch of %s (after %s) must print the note once: %s" % (label, dispatch, note))
    if body.count(note) != 2:
        found.append("the note of a W answer must stand in exactly the two plain panels, found %d" % body.count(note))
    gives = [ln for ln in body if ln.startswith('set "HP_LC_WORKED_EXIT=') and ln != 'set "HP_LC_WORKED_EXIT="']
    for ln in LC_W_ENDING:
        if section(body, ":lc_conda_yes").count(ln) != 1:
            found.append("the Miniconda yes branch (:lc_conda_yes) must hold the line once: " + ln)
    if gives != [LC_W_ENDING[2]] * 2:
        found.append("HP_LC_WORKED_EXIT may get a value only in the W branch and the Miniconda yes branch, found: %s" % gives)
    if 'set "HP_LC_WORKED_EXIT="' not in body:
        found.append("HP_LC_WORKED_EXIT must be cleared at the start of a run")
    return found


def lastchance_rerun_problems(body):
    """R runs the program once more with Python through the same never-kill launcher as the checkpoint, keeps the first run's
    result, logs and records the answer, says how the run ended and asks the same question again; the answer can no longer come
    from a key pressed while the program ran, because the interactive read clears pending keys first."""
    found = []
    rerun = section(body, ":lc_rerun")
    if not rerun:
        return [":lc_rerun (the R answer) is missing"]
    for need in ('set "HP_LC_STATE=rerun"', "call :lc_row", 'set "HP_PROBE_EXE=%HP_PY%"',
                 'for /f "eol=| delims=" %%E in ("%HP_ENTRY%") do set "HP_PROBE_ARGS="%%E"%HP_APP_ARGS%"', "call :run_failfast_probe lastchance",
                 'set "HP_SMOKE_RC=%HP_LC_SAVED_SMOKE_RC%"', 'set "HP_PROBE_EXCEEDED=%HP_LC_SAVED_PROBE_EXCEEDED%"',
                 "goto :lc_ask"):
        if need not in rerun:
            found.append(":lc_rerun must hold the line: " + need)
    for never in ("HP_CASCADE_APPROVED", "HP_PM_PASS", "HP_EXE_VERIFY_FAILED", "HP_LC_PASS"):
        if any(never in ln for ln in rerun):
            found.append(":lc_rerun must not touch %s: running once more decides nothing" % never)
    if any("your program" in ln.lower() and re.search(r"\b(again|once more)\b", ln) for ln in rerun if ln.startswith("echo ")):
        found.append(":lc_rerun must not say the program runs again after it ran (the R line before the question already says so)")
    ask = span(body, ":lc_ask", ":lc_gate_override")
    if not ask:
        found.append("the labels :lc_ask and :lc_gate_override must each stand once, in that order")
    elif "if defined HP_TEST_LASTCHANCE_ANSWER goto :lc_gate_override" not in ask:
        found.append(":lc_ask must lead to the same gates as the first question")
    offer = span(body, ":last_chance_offer", ":lc_ask")
    if len(runs_of(offer, LC_FIRST_SHOWN)) != 1:
        found.append("the offer must clear pending keys directly before its first line shows: " + " / ".join(LC_FIRST_SHOWN))
    if len(runs_of(rerun, LC_ASKED_AGAIN)) != 1:
        found.append(":lc_rerun must clear pending keys directly before the question shows again: " + " / ".join(LC_ASKED_AGAIN))
    interactive = span(body, ":lc_gate_interactive", ":lc_gate_resolve")
    if not runs_of(interactive, ['set "HP_LC_RAW="', LC_QUESTION]):
        found.append("the interactive read must start from an empty answer and ask: " + LC_QUESTION)
    if LC_FLUSH in interactive:
        found.append("the interactive read must not clear pending keys: the question is already on screen")
    if offer.count(LC_FLUSH) != 1 or rerun.count(LC_FLUSH) != 1:
        found.append("the key-clearing line must stand once in front of the offer and once in :lc_rerun")
    return found


def hint_batch_problems(text):
    """The two lines of the general hint stand once, in order, in front of the JSON line, and no other line carries its tag."""
    raw = norm(text)
    body = bat_body(raw)
    sec = section(body, ":hint_packaging")
    if not sec:
        return [":hint_packaging is missing"]
    found = []
    calls = ['call :log "%s %s"' % (HINT_TAG, ln) for ln in HINT_LINES]
    at = runs_of(sec, calls)
    if len(at) != 1:
        found.append("the two [HINT][RUNTIME_MISMATCH] log lines must stand once, directly one after the other, in order; "
                     "found %d place(s)" % len(at))
    else:
        nxt = sec[at[0] + len(calls):at[0] + len(calls) + 1]
        if not (nxt and nxt[0].startswith("if defined HINT_JSON ") and "hint_type='RUNTIME_MISMATCH'" in nxt[0]):
            found.append("the JSON hint line (hint_type RUNTIME_MISMATCH) must follow the two log lines directly")
    every = [ln for ln in body if ln.startswith('call :log "%s' % HINT_TAG)]
    if len(every) != len(HINT_LINES):
        found.append("the batch file must log exactly %d lines tagged %s, found %d" % (len(HINT_LINES), HINT_TAG, len(every)))
    if HINT_OLD_BATCH in raw:
        found.append("the old wording of the hint is still in the batch file")
    return found


class BatchSideWording(unittest.TestCase):
    """Each wording stands in run_setup.bat as the judges expect it, and what the last-chance lines promise is what the batch does."""

    @classmethod
    def setUpClass(cls):
        cls.text = norm(BATCH.read_text(encoding="utf-8"))

    def test_the_real_batch_file_is_in_order(self):
        self.assertEqual(checkpoint_batch_problems(self.text), [])
        self.assertEqual(lastchance_batch_problems(self.text), [])
        self.assertEqual(lastchance_claim_problems(self.text), [])
        self.assertEqual(hint_batch_problems(self.text), [])

    def test_the_helpers_report_a_missing_label_and_do_not_raise(self):
        self.assertEqual(section(["a"], ":x"), [])
        self.assertEqual(span(["a", "b"], "b", "a"), [])
        self.assertEqual(span(["a", "a", "b"], "a", "b"), [])
        self.assertEqual(runs_of(["a", "b", "a", "b"], ["a", "b"]), [0, 2])
        self.assertEqual(checkpoint_batch_problems("@echo off\n"), [":run_postexec_checkpoint is missing"])
        self.assertEqual(len(lastchance_batch_problems("@echo off\n")), 1)
        self.assertEqual(len(lastchance_claim_problems("@echo off\n")), 1)
        self.assertEqual(hint_batch_problems("@echo off\n"), [":hint_packaging is missing"])

    # --- the post-execution checkpoint ---
    def test_a_checkpoint_line_that_is_missing_is_reported(self):
        for line in CKPT_LINES:
            bad = mutate(self.text, "echo " + line + "\n", "")
            self.assertTrue(any("found 0 place(s)" in f for f in checkpoint_batch_problems(bad)), line)

    def test_checkpoint_lines_in_another_order_are_reported(self):
        a, b = "echo " + CKPT_HEADING + "\n", "echo " + CKPT_REASON + "\n"
        bad = mutate(self.text, a + b, b + a)
        self.assertTrue(any("found 0 place(s)" in f for f in checkpoint_batch_problems(bad)))

    def test_a_line_between_the_checkpoint_lines_is_reported(self):
        line = "echo " + CKPT_REASON + "\n"
        bad = mutate(self.text, line, line + "echo *** an extra line ***\n")
        self.assertTrue(any("found 0 place(s)" in f for f in checkpoint_batch_problems(bad)))

    def test_the_old_checkpoint_reason_is_reported_twice(self):
        bad = mutate(self.text, "echo " + CKPT_REASON + "\n", "echo " + CKPT_OLD_REASON + "\n")
        found = checkpoint_batch_problems(bad)
        self.assertTrue(any("found 0 place(s)" in f for f in found), found)
        self.assertTrue(any("old wording of the reason" in f for f in found), found)

    def test_checkpoint_lines_that_move_behind_the_gates_are_reported(self):
        lines = "".join("echo " + ln + "\n" for ln in CKPT_LINES)
        anchor = 'set "HP_CHECKPOINT_CHOICE=%HP_CHECKPOINT_RAW:~0,1%"\n'
        bad = mutate(mutate(self.text, lines, ""), anchor, lines + anchor)
        found = checkpoint_batch_problems(bad)
        self.assertTrue(any("must come before the gates" in f for f in found), found)
        self.assertTrue(any("question must come after" in f for f in found), found)

    def test_a_changed_checkpoint_question_is_reported(self):
        bad = mutate(self.text, CKPT_QUESTION, 'set /p "HP_CHECKPOINT_RAW=  Run again now? [Y/N] "')
        self.assertTrue(any("question line must stand exactly once" in f for f in checkpoint_batch_problems(bad)))

    # --- the last-chance choices ---
    def test_a_last_chance_line_that_is_missing_is_reported(self):
        for line in LC_LINES:
            bad = mutate(self.text, "echo " + line + "\n", "")
            self.assertTrue(any("found 0 place(s)" in f for f in lastchance_batch_problems(bad)), line)

    def test_last_chance_lines_in_another_order_are_reported(self):
        a, b = "echo " + LC_W + "\n", "echo " + LC_R + "\n"
        bad = mutate(self.text, a + b, b + a)
        self.assertTrue(any("found 0 place(s)" in f for f in lastchance_batch_problems(bad)))

    def test_a_line_between_the_last_chance_lines_is_reported(self):
        line = "echo " + LC_W + "\n"
        bad = mutate(self.text, line, line + "echo *** an extra line ***\n")
        self.assertTrue(any("found 0 place(s)" in f for f in lastchance_batch_problems(bad)))

    def test_the_old_last_chance_wording_is_reported(self):
        bad = mutate(mutate(self.text, "echo " + LC_W + "\n", "echo " + LC_OLD_W + "\n"), "echo " + LC_N + "\n", "echo " + LC_OLD_N + "\n")
        found = lastchance_batch_problems(bad)
        self.assertTrue(any("an old wording is still in the batch file: " + LC_OLD_W in f for f in found), found)
        self.assertTrue(any("an old wording is still in the batch file: " + LC_OLD_N in f for f in found), found)

    def test_a_line_between_the_choices_and_the_gates_is_reported(self):
        old = "echo " + LC_N + '\nset "HP_LC_CHOICE="\n'
        bad = mutate(self.text, old, "echo " + LC_N + '\necho *** pick one ***\nset "HP_LC_CHOICE="\n')
        self.assertTrue(any("right after the eight echo lines" in f for f in lastchance_batch_problems(bad)))

    def test_a_changed_last_chance_question_is_reported(self):
        bad = mutate(self.text, LC_QUESTION, 'set /p "HP_LC_RAW=  Pick: "')
        self.assertTrue(any("question line must stand exactly once" in f for f in lastchance_batch_problems(bad)))

    # --- what the choices really do, so that the lines stay true ---
    def test_a_w_branch_that_remembers_something_is_reported(self):
        old = 'set "HP_LC_WORKED_EXIT=%HP_LC_EXIT%"\ncall :log "[INFO] Last chance: you said it worked;'
        bad = mutate(self.text, old, old.replace("\ncall", '\nset "HP_PM_PASS=user_confirmed"\ncall'))
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("W (:lc_worked)" in f and "HP_PM_PASS" in f for f in found), found)
        self.assertTrue(any("exactly four places" in f for f in found), found)

    def test_a_neither_branch_that_approves_the_cascade_is_reported(self):
        bad = mutate(self.text, 'set "HP_LC_STATE=neither"\n', 'set "HP_LC_STATE=neither"\nset "HP_CASCADE_APPROVED=1"\n')
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("N (the lines after :lc_gate_resolve)" in f and "HP_CASCADE_APPROVED" in f for f in found), found)

    def test_a_c_branch_that_no_longer_approves_the_cascade_is_reported(self):
        bad = mutate(self.text, 'set "HP_LC_STATE=cascade"\nset "HP_CASCADE_APPROVED=1"\n', 'set "HP_LC_STATE=cascade"\n')
        self.assertTrue(any("must set HP_CASCADE_APPROVED" in f for f in lastchance_claim_problems(bad)))

    def test_a_main_line_that_ignores_the_approval_is_reported(self):
        bad = mutate(self.text, "if defined HP_CASCADE_APPROVED goto :provider_cascade\n", "")
        self.assertTrue(any("must go to :provider_cascade" in f for f in lastchance_claim_problems(bad)))

    def test_a_cascade_that_downloads_without_looking_is_reported(self):
        bad = mutate(self.text, "call :select_conda_bat\nif defined CONDA_BAT goto :eof\n", "call :select_conda_bat\n")
        self.assertTrue(any("must leave at once when Miniconda is already there" in f for f in lastchance_claim_problems(bad)))

    def test_a_fifth_place_that_gives_the_memory_a_pass_is_reported(self):
        bad = mutate(self.text, 'set "HP_PM_PASS=exe_ok"\n', 'set "HP_PM_PASS=exe_ok"\nset "HP_PM_PASS=other"\n')
        self.assertTrue(any("exactly four places" in f for f in lastchance_claim_problems(bad)))

    def test_a_memory_write_that_ignores_the_pass_is_reported(self):
        bad = mutate(self.text, "if defined HP_PM_PASS call :provider_memory_write\n", "call :provider_memory_write\n")
        self.assertTrue(any("only when HP_PM_PASS is set" in f for f in lastchance_claim_problems(bad)))

    def test_a_memory_write_that_stops_asking_for_conda_after_uv_is_reported(self):
        bad = mutate(self.text, "if not defined HP_CASCADE_TRIED_UV exit /b 0\n", "")
        self.assertTrue(any("must keep the line: if not defined HP_CASCADE_TRIED_UV" in f for f in lastchance_claim_problems(bad)))
        bad = mutate(self.text, 'if /i not "%HP_ENV_MODE%"=="conda" exit /b 0\nif not defined HP_CASCADE_TRIED_UV', "if not defined HP_CASCADE_TRIED_UV")
        self.assertTrue(any("must keep the line: if /i not" in f for f in lastchance_claim_problems(bad)))

    def test_a_memory_write_that_writes_nothing_is_reported(self):
        bad = mutate(self.text, '"provider":"conda","passType"', '"provider":"other","passType"')
        self.assertTrue(any("must write the record for conda" in f for f in lastchance_claim_problems(bad)))

    def test_a_memory_write_that_ignores_a_failure_is_reported(self):
        bad = mutate(self.text, '"~provider.state.json" || goto :pm_write_failed', '"~provider.state.json"')
        self.assertTrue(any("leave on a failure" in f for f in lastchance_claim_problems(bad)))

    def test_a_memory_that_is_never_read_is_reported(self):
        bad = mutate(self.text, "call :provider_memory_read\n", "")
        self.assertTrue(any("must be read once at the start" in f for f in lastchance_claim_problems(bad)))

    # --- W ends without the warning, R runs once more and asks again, pending keys are cleared (decided 2026-12-17) ---
    def test_a_w_branch_that_keeps_the_warning_is_reported(self):
        block = 'set "HP_LC_PASS=user_confirmed"\n' + "".join(ln + "\n" for ln in LC_W_ENDING)
        for ln in LC_W_ENDING:
            found = lastchance_claim_problems(mutate(self.text, block, block.replace(ln + "\n", "")))
            self.assertTrue(any("must hold the line once" in f and ln in f for f in found), (ln, found))

    def test_a_neither_branch_that_drops_the_warning_is_reported(self):
        bad = mutate(self.text, 'set "HP_LC_STATE=neither"\n', 'set "HP_LC_STATE=neither"\nset "HP_EXE_VERIFY_FAILED="\n')
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("N (the lines after :lc_gate_resolve)" in f and "HP_EXE_VERIFY_FAILED" in f for f in found), found)

    def test_a_panel_without_the_note_is_reported(self):
        note = "if defined HP_LC_WORKED_EXIT echo    " + LC_W_NOTE + "\n"
        bad = self.text.replace(note, "", 1)
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("must print the note once" in f for f in found), found)
        self.assertTrue(any("exactly the two plain panels" in f for f in found), found)

    def test_a_second_place_that_gives_the_worked_exit_is_reported(self):
        bad = mutate(self.text, 'set "HP_LC_STATE=neither"\n', 'set "HP_LC_STATE=neither"\nset "HP_LC_WORKED_EXIT=%HP_LC_EXIT%"\n')
        self.assertTrue(any("only in the W branch and the Miniconda yes branch" in f for f in lastchance_claim_problems(bad)))

    def test_a_rerun_that_forgets_the_first_result_or_the_question_is_reported(self):
        for line in ('set "HP_SMOKE_RC=%HP_LC_SAVED_SMOKE_RC%"\n', "call :run_failfast_probe lastchance\n"):
            found = lastchance_claim_problems(mutate(self.text, line, ""))
            self.assertTrue(any(":lc_rerun must hold the line: " + line.strip() in f for f in found), (line, found))

    def test_a_rerun_that_approves_the_cascade_is_reported(self):
        bad = mutate(self.text, 'set "HP_LC_STATE=rerun"\n', 'set "HP_LC_STATE=rerun"\nset "HP_CASCADE_APPROVED=1"\n')
        self.assertTrue(any("must not touch HP_CASCADE_APPROVED" in f for f in lastchance_claim_problems(bad)))

    def test_a_question_that_no_longer_clears_pending_keys_is_reported(self):
        for lines in (LC_FIRST_SHOWN, LC_ASKED_AGAIN):
            block = "\n".join(lines) + "\n"
            found = lastchance_claim_problems(mutate(self.text, block, block.replace(LC_FLUSH + "\n", "")))
            self.assertTrue(any("clear pending keys directly before" in f for f in found), (lines, found))
            self.assertTrue(any("must stand once" in f for f in found), found)

    def test_a_flush_that_moved_to_the_read_is_reported(self):
        read = 'set "HP_LC_RAW="\n' + LC_QUESTION + "\n"
        bad = mutate(self.text, read, LC_FLUSH + "\n" + read)
        self.assertTrue(any("already on screen" in f for f in lastchance_claim_problems(bad)))

    def test_a_flush_that_also_reads_redirected_input_is_reported(self):
        block = "\n".join(LC_FIRST_SHOWN) + "\n"
        bad = mutate(self.text, block, block.replace("if(-not [Console]::IsInputRedirected)", "if($true)"))
        self.assertTrue(any("clear pending keys" in f for f in lastchance_claim_problems(bad)))

    # --- what a remembered conda decides: the run must not acquire uv ---
    MEMORY_TEST = "if defined HP_PM_START_CONDA goto :uv_skip_provider_memory\n"
    FORCED_TEST = "if defined HP_PVW_PROVIDER_CONDA goto :uv_skip_pvw_provider\n"
    OVERRIDE_TEST = "if not defined PVW_UV_EXE goto :pvw_uv_exe_skip\n"

    def test_a_skip_line_of_the_uv_acquisition_that_is_missing_is_reported(self):
        # the read still runs and the label is still there, but nothing tests what the read found (or the other two tests are gone)
        for line in PM_DISPATCH:
            found = lastchance_claim_problems(mutate(self.text, line + "\n", ""))
            self.assertTrue(any("must hold exactly one line: " + line in f for f in found), (line, found))

    def test_a_skip_line_that_stands_twice_is_reported(self):
        found = lastchance_claim_problems(mutate(self.text, self.MEMORY_TEST, self.MEMORY_TEST + self.MEMORY_TEST))
        self.assertTrue(any("must hold exactly one line: " + PM_DISPATCH[1] in f for f in found), found)

    def test_a_remembered_conda_tested_after_the_override_is_reported(self):
        # a PVW_UV_EXE override would bring uv back for a run that remembered conda
        bad = mutate(mutate(self.text, self.MEMORY_TEST, ""), self.OVERRIDE_TEST, self.OVERRIDE_TEST + self.MEMORY_TEST)
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("must stand in this order" in f for f in found), found)

    def test_a_remembered_conda_tested_before_a_forced_conda_is_reported(self):
        bad = mutate(self.text, self.FORCED_TEST + self.MEMORY_TEST, self.MEMORY_TEST + self.FORCED_TEST)
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("must stand in this order" in f for f in found), found)

    def test_a_memory_that_is_read_after_it_is_tested_is_reported(self):
        bad = mutate(mutate(self.text, "call :provider_memory_read\n", ""), self.MEMORY_TEST, self.MEMORY_TEST + "call :provider_memory_read\n")
        found = lastchance_claim_problems(bad)
        self.assertTrue(any("must be read before the line that tests HP_PM_START_CONDA" in f for f in found), found)
        self.assertFalse(any("must stand in this order" in f for f in found), found)

    def test_a_skip_label_that_still_acquires_uv_is_reported(self):
        bad = mutate(self.text, ':uv_skip_provider_memory\nset "HP_UV_EXE="\n', ":uv_skip_provider_memory\n")
        found = lastchance_claim_problems(bad)
        self.assertTrue(any(":uv_skip_provider_memory must leave HP_UV_EXE empty" in f for f in found), found)
        bad = mutate(self.text, 'call :log "[INFO] uv: skipped (provider memory: conda)."\ngoto :uv_acquire_done\n',
                     'call :log "[INFO] uv: skipped (provider memory: conda)."\ngoto :pvw_uv_exe_skip\n')
        found = lastchance_claim_problems(bad)
        self.assertTrue(any(":uv_skip_provider_memory must leave HP_UV_EXE empty" in f for f in found), found)

    # --- the general hint ---
    def hint_call(self, i):
        return 'call :log "%s %s"\n' % (HINT_TAG, HINT_LINES[i])

    def test_a_hint_line_that_is_missing_is_reported(self):
        for i in range(len(HINT_LINES)):
            found = hint_batch_problems(mutate(self.text, self.hint_call(i), ""))
            self.assertTrue(any("found 0 place(s)" in f for f in found), (i, found))
            self.assertTrue(any("exactly 2 lines" in f for f in found), (i, found))

    def test_a_changed_hint_line_is_reported(self):
        bad = mutate(self.text, self.hint_call(0), self.hint_call(0).replace("often", "sometimes"))
        self.assertTrue(any("found 0 place(s)" in f for f in hint_batch_problems(bad)))

    def test_a_third_hint_line_is_reported_wherever_it_stands(self):
        extra = 'call :log "%s a third line"\n' % HINT_TAG
        bad = mutate(self.text, self.hint_call(0), self.hint_call(0) + extra)
        self.assertTrue(any("exactly 2 lines" in f for f in hint_batch_problems(bad)))
        anchor = 'call :log "[HINT][HIDDEN_IMPORT] Hidden import likely missing: %HP_HINT_MOD%"\n'
        bad = mutate(self.text, anchor, anchor + extra)
        found = hint_batch_problems(bad)
        self.assertTrue(any("exactly 2 lines" in f for f in found), found)
        self.assertFalse(any("found 0 place(s)" in f for f in found), found)

    def test_the_old_hint_wording_is_reported(self):
        old = ('call :log "[HINT][RUNTIME_MISMATCH] Standalone EXE behavior differs from the Python runtime '
               'possible PyInstaller packaging issue in the EXE, or a dependency problem in the environment."\n')
        bad = mutate(self.text, self.hint_call(0), old)
        found = hint_batch_problems(bad)
        self.assertTrue(any("old wording of the hint" in f for f in found), found)
        self.assertTrue(any("found 0 place(s)" in f for f in found), found)

    def test_a_hint_whose_json_line_is_gone_is_reported(self):
        json_line = ('if defined HINT_JSON powershell -NoProfile -ExecutionPolicy Bypass -Command '
                     '"Write-Host ([PSCustomObject]@{hint_type=\'RUNTIME_MISMATCH\'}|ConvertTo-Json -Compress)"\n')
        bad = mutate(self.text, json_line, "")
        self.assertTrue(any("JSON hint line" in f for f in hint_batch_problems(bad)))


class DemoDocShowsTheWording(unittest.TestCase):
    """docs/demo-bootstrapper-output.md shows every line of the three wordings, and none of the old last-chance wording."""

    @classmethod
    def setUpClass(cls):
        cls.text = norm(DEMO.read_text(encoding="utf-8"))

    NEEDED = [CKPT_REASON, CKPT_RISK] + LC_LINES + HINT_LINES

    @staticmethod
    def missing(text):
        return [ln for ln in DemoDocShowsTheWording.NEEDED if ln not in text]

    def test_every_line_of_the_three_wordings_is_shown(self):
        self.assertEqual(self.missing(self.text), [])

    def test_the_old_last_chance_wording_is_not_shown(self):
        # the offer had no scenario before the wording changed, so no captured block can hold the old text
        for old in LC_OLD:
            self.assertNotIn(old, self.text)

    def test_the_check_can_fail(self):
        # a line may stand in several scenarios, so every place that shows it is replaced (mutate() wants exactly one)
        for line in self.NEEDED:
            self.assertIn(line, self.text, line)
            bad = self.text.replace(line, "x")
            self.assertEqual(self.missing(bad), [line])


if __name__ == "__main__":
    unittest.main()
