"""Tests for the Miniconda question of the last-chance offer, CLAUDE.md Item 144.

A person who answers C at the last-chance offer gets the program run again under Miniconda. When it stopped with an error there
too, the run was over: nothing was asked, nothing was remembered and the next full setup started with uv again, although a
program that ends with a non-zero exit code may still have done its job. Now one question is asked on that tier, "Did it work
anyway?", and only an explicit yes remembers Miniconda. These tests pin where the question is reached from, the order of its
gates, that only a yes records anything, that pending keys are discarded before the console is read, and that the rows of
tests/selfapps_lastchance.ps1 judge the two lines the batch file prints. Each rule is run on the real files and on copies that
break it, and the script's judge is run through a real pwsh on synthetic consoles.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import PWSH, case, mutate, norm, registry_ids, run_cases  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
LASTCHANCE = REPO / "tests" / "selfapps_lastchance.ps1"
NDJSON_DOC = REPO / "docs" / "agent-ndjson.md"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"

STOPPED = "*** Your program stopped with an error under Miniconda, exit code %HP_LC_EXIT%. ***"
QUESTION = "*** Did it work anyway? If yes, later setups start with Miniconda. [y/N] ***"
ROUTE = ('if /i "%HP_ENV_MODE%"=="conda" if defined HP_CASCADE_TRIED_UV if not defined HP_CASCADE_APPROVED '
         'if not defined HP_PYSW_TO if "%HP_BOOTSTRAP_STATE%"=="ok" goto :lc_conda')
FLUSH = ('if not defined HP_CI_LANE if not defined HP_NONINTERACTIVE '
         'powershell -NoProfile -ExecutionPolicy Bypass -Command "try{if(-not [Console]::IsInputRedirected)'
         '{while([Console]::KeyAvailable){[void][Console]::ReadKey($true)}}}catch{}" >nul 2>&1')
BLOCK = [
    ":lc_conda",
    FLUSH,
    "echo.",
    "echo " + STOPPED,
    "echo " + QUESTION,
    'set "HP_LC_CHOICE="',
    "if defined HP_TEST_CONDAOK_ANSWER goto :lc_conda_gate_override",
    "if defined HP_TEST_FORCE_INTERACTIVE_CONDAOK goto :lc_conda_gate_interactive",
    "if defined HP_CI_LANE goto :lc_conda_gate_auto",
    "if defined HP_NONINTERACTIVE goto :lc_conda_gate_auto",
    "goto :lc_conda_gate_interactive",
    ":lc_conda_gate_override",
    'set "HP_LC_RAW=%HP_TEST_CONDAOK_ANSWER%"',
    'set "HP_LC_CHOICE=%HP_LC_RAW:~0,1%"',
    "goto :lc_conda_gate_resolve",
    ":lc_conda_gate_auto",
    'set "HP_LC_STATE=conda_automated"',
    'call :log "[INFO] Last chance: automated run, no Miniconda question asked."',
    "call :lc_row",
    "goto :lc_cleanup",
    ":lc_conda_gate_interactive",
    'set "HP_LC_RAW="',
    'set /p "HP_LC_RAW=  Your answer, Y or N [N]: "',
    'set "HP_LC_CHOICE=%HP_LC_RAW:~0,1%"',
    ":lc_conda_gate_resolve",
    'if /I "%HP_LC_CHOICE%"=="Y" goto :lc_conda_yes',
    'set "HP_LC_STATE=conda_declined"',
    'call :log "[INFO] Last chance: not confirmed under Miniconda; nothing is changed."',
    "call :lc_row",
    "goto :lc_cleanup",
    ":lc_conda_yes",
    'set "HP_LC_STATE=conda_confirmed"',
    'set "HP_LC_PASS=user_confirmed"',
    'set "HP_PM_PASS=user_confirmed"',
    'set "HP_EXE_VERIFY_FAILED="',
    'set "HP_NOEXE_VERIFY_FAILED="',
    'set "HP_LC_WORKED_EXIT=%HP_LC_EXIT%"',
    'call :log "[INFO] Last chance: you said it worked under Miniconda. Pass type: user_confirmed."',
    "call :lc_row",
    "goto :lc_cleanup",
]
JUDGES = ["Get-CondaQuestionProblems"]
ROW_TAGS = {"conda_yes": "REQ-009.9, REQ-018.49, REQ-018.50, REQ-018.51", "conda_enter": "REQ-018.49, REQ-018.50"}
ROWS = tuple(ROW_TAGS)


def offer_lines(bat_text):
    """The live, stripped lines from :last_chance_offer up to :lc_row."""
    t = norm(bat_text)
    start = re.search(r"(?m)^:last_chance_offer$", t).start()
    end = t.index("\n:lc_row\n", start)
    return [ln.strip() for ln in t[start:end].split("\n")
            if ln.strip() and not re.match(r"(?i)\s*(rem\b|::)", ln)]


def route_problems(bat_text):
    """One line leads to the question, after the silent-stop question and before the reasons for not offering."""
    lines = offer_lines(bat_text)
    found = []
    if lines.count(ROUTE) != 1:
        found.append("the line that leads to the Miniconda question must stand once in :last_chance_offer: " + ROUTE)
        return found
    at = lines.index(ROUTE)
    silent = 'if "%HP_LC_EXIT%"=="-1" goto :lc_window'
    if silent not in lines or lines.index(silent) != at - 1:
        found.append("the line that leads to the Miniconda question must come directly after: " + silent)
    if at + 1 >= len(lines) or lines[at + 1] != 'set "HP_LC_REASON="':
        found.append('the line that leads to the Miniconda question must come directly before set "HP_LC_REASON="')
    if sum(1 for ln in lines if ln.endswith("goto :lc_conda")) != 1:
        found.append("only one line may lead to :lc_conda")
    return found


def block_problems(bat_text):
    """The question is these lines, in this order: a gate order, a discard of pending keys, and a record only on a yes."""
    lines = offer_lines(bat_text)
    if ":lc_conda" not in lines:
        return ["the label :lc_conda is missing"]
    start = lines.index(":lc_conda")
    end = next((i for i in range(start + 1, len(lines)) if lines[i] == ":lc_not_offered"), len(lines))
    got = lines[start:end]
    for i in range(max(len(got), len(BLOCK))):
        have = got[i] if i < len(got) else "(nothing)"
        want = BLOCK[i] if i < len(BLOCK) else "(nothing)"
        if have != want:
            return ["line %d of the Miniconda question is %r, expected %r" % (i + 1, have, want)]
    return []


def judge_lines(script_text):
    """The two lines the script's judge expects, with the exit code written as the batch variable."""
    t = norm(script_text)
    m = re.search(r"function Get-CondaQuestionProblems \{.*?\$expected = @\(\n(.*?)\n\s*\)\n", t, re.S)
    if not m:
        return []
    out = []
    for raw in m.group(1).split("\n"):
        raw = raw.strip().rstrip(",")
        parts = re.findall(r"'((?:[^']|'')*)'|\$ExitCode", raw)
        out.append("".join("%HP_LC_EXIT%" if p == "" else p.replace("''", "'") for p in parts))
    return out


def script_problems(script_text):
    """The two rows are literal, run the branch they name and judge the question's lines and their own run."""
    t = norm(script_text)
    found = []
    if judge_lines(t) != [STOPPED, QUESTION]:
        found.append("the judge of the Miniconda question expects %r" % (judge_lines(t),))
    for name in ROWS:
        m = re.search(r"id\s*=\s*'self\.lastchance\.%s'\s*\n\s*req\s*=\s*'([^']*)'" % name, t)
        if not m:
            found.append("the row self.lastchance.%s with a literal req tag is missing" % name)
        elif m.group(1) != ROW_TAGS[name]:
            found.append("self.lastchance.%s must carry the literal req tag %r, found %r" % (name, ROW_TAGS[name], m.group(1)))
    needed = [
        "$cy = Invoke-LastChance -Name 'conda_yes' -AppCode $condaApp -EnvVars ($condaEnv + @{ HP_TEST_CONDAOK_ANSWER = 'Y' })",
        "$cyQuestion = @(Get-CondaQuestionProblems -ConsoleText $cy.Console -ExitCode '4')",
        "$cyAsked = $cy.CondaPrompt -and ($cy.PromptCount -eq 1) -and ($cyQuestion.Count -eq 0)",
        "$cyPass = $cyPrecond -and $cyAsked -and $cyLogged -and $cyRecorded -and $cyRemembered -and "
        "($cyEnding -eq 'plain') -and ($cyNote -eq 1)",
        "$ce = Invoke-LastChance -Name 'conda_enter' -AppCode $condaApp -Stdin \"`r`n\" -EnvVars "
        "($condaEnv + @{ HP_TEST_FORCE_INTERACTIVE_CONDAOK = '1' })",
        "$cePass = $cePrecond -and $ceAsked -and $ceNothing -and ($ceEnding -eq 'caveat')",
        "$condaEnv = @{ HP_TEST_LASTCHANCE_ANSWER = 'C'; HP_TEST_SYSCON_ANSWER = 'N' }",
    ]
    for ln in needed:
        if sum(1 for x in t.split("\n") if x.strip() == ln) != 1:
            found.append("the script must hold this line once: " + ln)
    if "($haQuestion.Count -eq 0)" not in t:
        found.append("the verdict of cascade_again must require the question's lines ($haQuestion.Count -eq 0)")
    return found


def wiring_problems(doc_text, workflow_text):
    """The rows are registered and their evidence files are uploaded."""
    found = []
    ids = registry_ids(doc_text)
    for name in ROWS:
        rid = "self.lastchance." + name
        if rid not in ids:
            found.append("docs/agent-ndjson.md does not list %s inside a fenced block" % rid)
        for leaf in ("~lc_%s_bootstrap.log" % name, "~setup.log", "~run.err.txt", "~sub.ndjson", "~provider.state.json"):
            path = "tests/~selftest_lastchance_%s/%s" % (name, leaf)
            if not re.search(r"(?m)^\s+%s$" % re.escape(path), norm(workflow_text)):
                found.append("the test-logs upload does not list " + path)
    return found


def good_console(**over):
    parts = dict(before="[INFO] Entry smoke exit=4\r\n", stopped=STOPPED.replace("%HP_LC_EXIT%", "4"), question=QUESTION,
                 between="", after="  Your answer, Y or N [N]: ", eol="\r\n")
    parts.update(over)
    eol = parts["eol"]
    body = [parts["before"].rstrip("\r\n"), "", parts["stopped"]]
    if parts["between"]:
        body.append(parts["between"])
    body += [parts["question"], parts["after"]]
    return eol.join(body) + eol


def question_cases():
    stopped = STOPPED.replace("%HP_LC_EXIT%", "4")
    fn = "Get-CondaQuestionProblems"
    return [
        case("good", fn, ConsoleText=good_console(), ExitCode="4"),
        case("good_lf_only", fn, ConsoleText=good_console(eol="\n"), ExitCode="4"),
        case("good_trailing_blanks", fn, ConsoleText=good_console(stopped=stopped + "  ", question=QUESTION + " "),
             ExitCode="4"),
        case("empty", fn, ConsoleText="", ExitCode="4"),
        case("another_exit_code", fn, ConsoleText=good_console(stopped=STOPPED.replace("%HP_LC_EXIT%", "5")), ExitCode="4"),
        case("stopped_missing", fn, ConsoleText=good_console(stopped="x"), ExitCode="4"),
        case("question_missing", fn, ConsoleText=good_console(question="x"), ExitCode="4"),
        case("default_yes", fn, ConsoleText=good_console(question=QUESTION.replace("[y/N]", "[Y/n]")), ExitCode="4"),
        case("question_twice", fn, ConsoleText=good_console(after=QUESTION), ExitCode="4"),
        case("line_between", fn, ConsoleText=good_console(between="extra"), ExitCode="4"),
        case("question_first", fn, ConsoleText=good_console(stopped=QUESTION, question=stopped), ExitCode="4"),
    ]


@unittest.skipUnless(os.name == "nt" and shutil.which("cmd"), "runs the batch block through cmd.exe, Windows only")
class OneQuestionAtTheEnd(unittest.TestCase):
    """README REQ-018.49 and REQ-018.60: a failed run under Miniconda gets the question about another Python or this one."""

    def run_block(self, switch_to):
        lines = (REPO / "run_setup.bat").read_text(encoding="ascii").splitlines()
        block = lines[lines.index(":last_chance_offer"):lines.index(":pipreqs_precheck")]
        head = ["@echo off", "setlocal", 'set "LOG=~driver.log"', 'set "HP_NDJSON="', 'set "HP_ENV_MODE=conda"',
                'set "HP_CASCADE_TRIED_UV=1"', 'set "HP_CASCADE_APPROVED="', 'set "HP_BOOTSTRAP_STATE=ok"',
                'set "HP_FASTPATH_USED="', 'set "HP_RTI_OFFERED="', 'set "HP_LC_CKPT_RC="', 'set "HP_LC_EXIT=1"',
                'set "HP_LC_SITE=exe"', 'set "HP_TEST_CONDAOK_ANSWER=N"', 'set "HP_PYSW_TO=%s"' % switch_to,
                "call :last_chance_offer", "exit /b 0", ":log", "echo %~1", "exit /b 0"]
        with tempfile.TemporaryDirectory() as d:
            bat = Path(d) / "~driver.bat"
            bat.write_bytes(("\r\n".join(head + block) + "\r\n").encode("ascii"))
            done = subprocess.run(["cmd", "/c", "call", str(bat)], cwd=d, stdin=subprocess.DEVNULL, capture_output=True,
                                  timeout=60)
        return done.stdout.decode("ascii", "replace")

    def test_the_miniconda_question_alone(self):
        self.assertIn(QUESTION, self.run_block(""))

    def test_no_miniconda_question_when_another_python_is_offered(self):
        out = self.run_block("python-3.9")
        self.assertNotIn(QUESTION, out)
        self.assertIn("Last chance: not offered", out)


class RealFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        cls.script = LASTCHANCE.read_text(encoding="utf-8")

    def test_one_line_leads_to_the_question(self):
        self.assertEqual(route_problems(self.bat), [])

    def test_the_question_is_the_expected_lines(self):
        self.assertEqual(block_problems(self.bat), [])

    def test_the_rows_and_the_judge(self):
        self.assertEqual(script_problems(self.script), [])

    def test_the_rows_are_registered_and_uploaded(self):
        self.assertEqual(wiring_problems(NDJSON_DOC.read_text(encoding="utf-8"), WORKFLOW.read_text(encoding="utf-8")), [])


def synthetic_bat(route=ROUTE, block=None):
    """A batch file that holds only what these rules read, in the right order."""
    head = [":last_chance_offer", "if not defined HP_LC_EXIT exit /b 0", 'if "%HP_LC_EXIT%"=="-1" goto :lc_window', route,
            'set "HP_LC_REASON="', ":lc_window", "goto :lc_cleanup"]
    return "\r\n".join(head + (block if block is not None else BLOCK) + [":lc_not_offered", ":lc_cleanup", ":lc_row"]) + "\r\n"


def edited(old, new):
    """BLOCK with its one line `old` replaced by `new`."""
    assert BLOCK.count(old) == 1, old
    return [new if ln == old else ln for ln in BLOCK]


class EachRuleCanFail(unittest.TestCase):
    def test_the_synthetic_file_is_clean(self):
        self.assertEqual(route_problems(synthetic_bat()), [])
        self.assertEqual(block_problems(synthetic_bat()), [])

    def test_a_missing_route_is_reported(self):
        self.assertTrue(route_problems(synthetic_bat(route="rem nothing")))

    def test_a_route_without_the_state_guard_is_reported(self):
        bad = synthetic_bat(route=ROUTE.replace('if "%HP_BOOTSTRAP_STATE%"=="ok" ', ""))
        self.assertTrue(route_problems(bad))

    def test_a_route_that_also_asks_when_another_python_follows_is_reported(self):
        self.assertTrue(route_problems(synthetic_bat(route=ROUTE.replace("if not defined HP_PYSW_TO ", ""))))

    def test_a_route_without_the_tried_uv_guard_is_reported(self):
        bad = synthetic_bat(route=ROUTE.replace("if defined HP_CASCADE_TRIED_UV ", ""))
        self.assertTrue(route_problems(bad))

    def test_a_route_before_the_silent_stop_question_is_reported(self):
        lines = synthetic_bat().split("\r\n")
        a = lines.index(ROUTE)
        lines[a], lines[a - 1] = lines[a - 1], lines[a]
        self.assertTrue(any("directly after" in f for f in route_problems("\r\n".join(lines))))

    def test_a_second_way_in_is_reported(self):
        bad = mutate(norm(synthetic_bat()), ":lc_window\ngoto :lc_cleanup\n", ":lc_window\nif defined X goto :lc_conda\ngoto :lc_cleanup\n")
        self.assertTrue(any("only one line" in f for f in route_problems(bad)))

    def test_a_missing_label_is_reported(self):
        self.assertEqual(block_problems(synthetic_bat(block=[])), ["the label :lc_conda is missing"])

    def test_a_question_that_defaults_to_yes_is_reported(self):
        bad = synthetic_bat(block=edited('if /I "%HP_LC_CHOICE%"=="Y" goto :lc_conda_yes',
                                         'if /I not "%HP_LC_CHOICE%"=="N" goto :lc_conda_yes'))
        self.assertTrue(block_problems(bad))

    def test_a_swapped_gate_order_is_reported(self):
        block = list(BLOCK)
        i = block.index("if defined HP_TEST_CONDAOK_ANSWER goto :lc_conda_gate_override")
        block[i], block[i + 2] = block[i + 2], block[i]
        self.assertTrue(block_problems(synthetic_bat(block=block)))

    def test_a_question_without_the_key_discard_is_reported(self):
        self.assertTrue(block_problems(synthetic_bat(block=[ln for ln in BLOCK if ln != FLUSH])))

    def test_a_pass_given_to_an_automated_run_is_reported(self):
        block = list(BLOCK)
        block.insert(block.index('set "HP_LC_STATE=conda_automated"') + 1, 'set "HP_PM_PASS=user_confirmed"')
        self.assertTrue(block_problems(synthetic_bat(block=block)))

    def test_a_yes_that_forgets_to_remember_is_reported(self):
        self.assertTrue(block_problems(synthetic_bat(block=[ln for ln in BLOCK if ln != 'set "HP_PM_PASS=user_confirmed"'])))

    def test_a_yes_that_starts_a_cascade_is_reported(self):
        block = list(BLOCK)
        block.insert(block.index(":lc_conda_yes") + 1, "set \"HP_CASCADE_APPROVED=1\"")
        self.assertTrue(block_problems(synthetic_bat(block=block)))

    def test_a_judge_that_expects_another_line_is_reported(self):
        script = norm(LASTCHANCE.read_text(encoding="utf-8"))
        bad = mutate(script, "'*** Did it work anyway? If yes, later setups start with Miniconda. [y/N] ***'",
                     "'*** Did it work anyway? [y/N] ***'")
        self.assertTrue(any("the judge of the Miniconda question" in f for f in script_problems(bad)))

    def test_a_row_that_stops_judging_its_question_is_reported(self):
        script = norm(LASTCHANCE.read_text(encoding="utf-8"))
        bad = mutate(script, " -and ($cyQuestion.Count -eq 0)\n", "\n")
        self.assertTrue(any("$cyAsked" in f for f in script_problems(bad)))

    def test_a_row_that_stops_requiring_the_memory_is_reported(self):
        script = norm(LASTCHANCE.read_text(encoding="utf-8"))
        bad = mutate(script, " -and $cyRemembered -and ($cyEnding", " -and ($cyEnding")
        self.assertTrue(any("$cyPass" in f for f in script_problems(bad)))

    def test_an_unregistered_row_and_a_missing_upload_are_reported(self):
        doc = NDJSON_DOC.read_text(encoding="utf-8").replace("self.lastchance.conda_enter", "self.lastchance.other")
        found = wiring_problems(doc, "")
        self.assertTrue(any("self.lastchance.conda_enter inside a fenced block" in f for f in found), found[:3])
        self.assertTrue(any("does not list" in f and "~provider.state.json" in f for f in found), found[:3])


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgeOnSyntheticConsoles(unittest.TestCase):
    """The script's judge, alone and in strict mode, on consoles built here: a good one passes and each wrong one is named."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.r = run_cases(LASTCHANCE, JUDGES, question_cases(), d)

    def only(self, name, *needles):
        found = self.r[name]
        self.assertEqual(len(found), 1, (name, found))
        for needle in needles:
            self.assertIn(needle, found[0], (name, found))

    def test_a_good_console_is_clean_in_both_line_endings_and_with_trailing_blanks(self):
        for name in ("good", "good_lf_only", "good_trailing_blanks"):
            self.assertEqual(self.r[name], [], name)

    def test_an_empty_console_names_both_lines(self):
        self.assertEqual(len(self.r["empty"]), 2, self.r["empty"])

    def test_each_wrong_console_is_named(self):
        self.only("another_exit_code", "exit code 4", "0 time(s)")
        self.only("stopped_missing", "under Miniconda, exit code 4", "0 time(s)")
        self.only("question_missing", "Did it work anyway", "0 time(s)")
        self.only("default_yes", "Did it work anyway", "0 time(s)")
        self.only("question_twice", "Did it work anyway", "2 time(s)")
        self.only("line_between", "does not directly follow")
        self.only("question_first", "does not directly follow")


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgeCanFail(unittest.TestCase):
    def run_mutated(self, old, new, names):
        text = mutate(norm(LASTCHANCE.read_text(encoding="utf-8")), old, new)
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "mutated.ps1"
            script.write_text(text, encoding="utf-8")
            return run_cases(script, JUDGES, [c for c in question_cases() if c["name"] in names], d)

    def test_a_judge_that_forgets_the_order_is_caught(self):
        got = self.run_mutated("if ($places[1] -ne ($places[0] + 1)) {", "if ($false) {", ["line_between"])
        self.assertEqual(got["line_between"], [])

    def test_a_judge_that_ignores_case_is_caught(self):
        got = self.run_mutated("$condaOut[$i] -ceq $asked", "$condaOut[$i] -eq $asked", ["default_yes"])
        self.assertEqual(got["default_yes"], [])

    def test_a_judge_that_accepts_a_repeated_line_is_caught(self):
        got = self.run_mutated("if ($seen.Count -ne 1) {", "if ($seen.Count -lt 1) {", ["question_twice"])
        self.assertEqual(got["question_twice"], [])


if __name__ == "__main__":
    unittest.main()
