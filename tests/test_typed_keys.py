"""README REQ-018.42, .44 to .48 and .52: keys pressed while the program ran cannot answer a question that follows the run.

What really happens is checked on Windows by tests/selfapps_typed_keys.ps1 (eight rows, self.typedkeys.*, contract-uv lane),
which types into a real console. This file holds what that script assumes of run_setup.bat, runs its judging function on
synthetic runs, and pins the CI step and the registry. ASCII only.
"""
import re
import tempfile
import unittest
from pathlib import Path

from judge_support import PWSH, cut_block, live_bat, mutate, norm, registry_ids, run_cases, step_block, variables_in

REPO = Path(__file__).resolve().parents[1]
BATCH = REPO / "run_setup.bat"
SCRIPT = REPO / "tests" / "selfapps_typed_keys.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"

FLUSH = ('powershell -NoProfile -ExecutionPolicy Bypass -Command "try{if(-not [Console]::IsInputRedirected)'
         '{while([Console]::KeyAvailable){[void][Console]::ReadKey($true)}}}catch{}" >nul 2>&1')

# question -> (first label of the block, label after it, the read, what else may stand between the flush and the read,
#              what the block must call and no more)
QUESTIONS = {
    "checkpoint": (":run_postexec_checkpoint", ":offer_optimized_build",
                   'set /p "HP_CHECKPOINT_RAW=  Run again via the interpreter now? [Y/N] "', [],
                   {":log", ":run_failfast_probe"}),
    "window": (":last_chance_offer", ":lc_last_line", 'set /p "HP_LC_RAW=  Your answer, Y or N [N]: "', ['set "HP_LC_RAW="'],
               {":log", ":run_failfast_probe", ":lc_last_line", ":lc_row", ":provider_memory_note_pass"}),
    "conda": (":last_chance_offer", ":lc_last_line", 'set /p "HP_LC_RAW=  Your answer, Y or N [N]: "', ['set "HP_LC_RAW="'],
              {":log", ":run_failfast_probe", ":lc_last_line", ":lc_row", ":provider_memory_note_pass"}),
    "lastchance": (":last_chance_offer", ":lc_last_line", 'set /p "HP_LC_RAW=  Your choice, W or R or C or N [N]: "',
                   ['set "HP_LC_RAW="'],
                   {":log", ":run_failfast_probe", ":lc_last_line", ":lc_row", ":provider_memory_note_pass"}),
    "optbuild": (":offer_optimized_build", ":optbuild_build",
                 'set /p "HP_OPTBUILD_RAW=  Build the optimized version now? [Y/N] "', [], {":log", ":optbuild_build"}),
    "runtimeinstall": (":runtime_install_offer", ":rti_accepted",
                       'choice /C YN /N /T 30 /D N /M "  Install and check? [Y/N, defaults to N after 30s] "', [],
                       {":log", ":rti_accepted", ":rti_cleanup", ":rti_row", ":emit_from_base64"}),
    "repair": (":hidden_import_consent", ":run_exe_smokerun",
               'choice /C YN /N /T 30 /D N /M "  Start your program again to try the repair? [Y/N, defaults to N after 30s] "',
               [], {":log"}),
}

# Three questions stand in one block, and two of them read with the same line, so each read is looked for in its own part.
SECTIONS = {
    "lastchance": (":last_chance_offer", ":lc_window"),
    "window": (":lc_window", ":lc_conda"),
    "conda": (":lc_conda", ":lc_not_offered"),
}

# Variables that decide whether the console is read: an inherited one could answer for the run, so the script clears or sets each.
DECIDERS = {
    "checkpoint": ["HP_TEST_CHECKPOINT_ANSWER", "HP_CI_LANE", "HP_NONINTERACTIVE"],
    "window": ["HP_TEST_WINDOWOK_ANSWER", "HP_TEST_FORCE_INTERACTIVE_WINDOWOK", "HP_CI_LANE", "HP_NONINTERACTIVE",
               "HP_LC_EXIT", "HP_ENV_MODE", "HP_CASCADE_TRIED_UV", "HP_EXE_KILLED_SILENT", "HP_CASCADE_APPROVED",
               "HP_FASTPATH_USED"],
    "conda": ["HP_TEST_CONDAOK_ANSWER", "HP_TEST_FORCE_INTERACTIVE_CONDAOK", "HP_CI_LANE", "HP_NONINTERACTIVE",
              "HP_LC_EXIT", "HP_ENV_MODE", "HP_CASCADE_TRIED_UV", "HP_CASCADE_APPROVED", "HP_BOOTSTRAP_STATE",
              "HP_FASTPATH_USED"],
    "lastchance": ["HP_TEST_LASTCHANCE_ANSWER", "HP_TEST_FORCE_INTERACTIVE_LASTCHANCE", "HP_CI_LANE",
                   "HP_NONINTERACTIVE", "HP_LC_EXIT", "HP_ENV_MODE", "HP_CASCADE_TRIED_UV", "HP_CASCADE_APPROVED",
                   "HP_FASTPATH_USED", "HP_RTI_OFFERED", "HP_LC_CKPT_RC"],
    "optbuild": ["HP_TEST_OPTBUILD_ANSWER", "HP_CI_LANE", "HP_NONINTERACTIVE", "HP_BUILDER",
                 "HP_NUITKA_FALLBACK_USED", "HP_EXE_EXIT"],
    "runtimeinstall": ["HP_TEST_RTM_ANSWER", "HP_CI_LANE", "HP_NONINTERACTIVE", "HP_RTI_OFFERED",
                       "HP_RTI_VERIFYING", "HP_RTM_FOUND", "HP_ENV_MODE", "HP_NUITKA_FALLBACK_USED"],
    "repair": ["HP_TEST_REPAIR_ANSWER", "HP_CI_LANE", "HP_NONINTERACTIVE", "HP_PVW_KNOWN_IDEMPOTENT",
               "HP_HIC_ANSWER"],
}

# Every line the script's rows look for, as it appears in the batch file's call :log.
EXPECTED_LOG_TEXTS = [
    "post-execution checkpoint (%HP_CHECKPOINT_SITE%): declined (run footprint",
    "post-execution checkpoint (%HP_CHECKPOINT_SITE%): accepted; running a second time",
    "window not confirmed; keeping this build.",
    "you said the window opened and worked",
    "Last chance: not confirmed under Miniconda; nothing is changed.",
    "you said it worked under Miniconda",
    "Last chance: neither; keeping this build.",
    "you said it worked; keeping this build",
    "Optimized build: declined.",
    "Optimized build: accepted",
    "Runtime install: declined.",
    "Repair loop: declined.",
    "Repair loop: accepted.",
]

ROWS = {
    "self.typedkeys.control": "N/A",
    "self.typedkeys.checkpoint": "REQ-018.44",
    "self.typedkeys.window": "REQ-018.45",
    "self.typedkeys.conda": "REQ-018.52",
    "self.typedkeys.lastchance": "REQ-018.42",
    "self.typedkeys.optbuild": "REQ-018.46",
    "self.typedkeys.runtimeinstall": "REQ-018.47",
    "self.typedkeys.repair": "REQ-018.48",
}

UPLOADS = [
    "tests/~typed_keys_evidence.txt",
    "tests/~typed_keys/*/~*",
    "tests/~typed_keys/*/*.cmd",
]


def stripped_live(block):
    return [ln.strip() for ln in live_bat(block)]


def flush_problems(batch):
    """Each question's read stands once; a "set /p" read has the key-discarding line directly in front of it. A "choice"
    read needs none: choice.exe discards the pending keys itself (run 51463600580, the rows passed on the unfixed file)."""
    found = []
    for name, (start, end, read, between, _calls) in QUESTIONS.items():
        start, end = SECTIONS.get(name, (start, end))
        block = cut_block(batch, start, end)
        if block is None:
            found.append("%s: the block from %s to %s was not found" % (name, start, end))
            continue
        body = stripped_live(block)
        if body.count(read) != 1:
            found.append("%s: the read must stand exactly once: %s" % (name, read))
            continue
        if read.startswith("choice "):
            continue
        at = body.index(read)
        want = [FLUSH] + between
        if body[max(0, at - len(want)):at] != want:
            found.append("%s: the keys pressed before the question are not discarded directly in front of its read" % name)
    return found


def cut_problems(batch):
    """What the script's driver needs from the blocks it cuts out: labels once, only calls it has a stub for."""
    found = []
    lines = [ln.strip() for ln in norm(batch).split("\n")]
    for name, (start, end, _read, _between, calls) in QUESTIONS.items():
        for label in (start, end):
            if lines.count(label) != 1:
                found.append("%s: the label %s must stand exactly once" % (name, label))
        block = cut_block(batch, start, end) or []
        called = set(re.findall(r"(?i)\bcall\s+(:[A-Za-z_0-9]+)", "\n".join(live_bat(block))))
        for extra in sorted(called - calls):
            found.append("%s: the block calls %s, which the driver of selfapps_typed_keys.ps1 does not define" % (name, extra))
        inside = set(ln.strip() for ln in block if ln.strip().startswith(":"))
        for target in re.findall(r"(?i)\bgoto\s+(:[A-Za-z_0-9]+)", "\n".join(live_bat(block))):
            if target not in inside | calls:
                found.append("%s: the block jumps to %s, which is outside it" % (name, target))
    return found


def script_problems(batch, script):
    text = norm(script)
    found = []
    for name, (start, end, _read, _between, _calls) in QUESTIONS.items():
        block = cut_block(batch, start, end) or []
        read_by_block = variables_in(block)
        for var in DECIDERS[name]:
            if ('set "%s=' % var) not in text:
                found.append("%s: the script neither sets nor clears %s, so the runner's value could answer" % (name, var))
            if var != "HP_CI_LANE" and var not in read_by_block:
                found.append("%s: the block no longer reads %s; update DECIDERS" % (name, var))
    echo_free = [ln.strip() for ln in live_bat(norm(batch).split("\n"))]
    for expected in EXPECTED_LOG_TEXTS:
        hits = [ln for ln in echo_free if "call :log" in ln and expected in ln]
        if len(hits) != 1:
            found.append("the log text %r must stand in exactly one live call :log line, found %d" % (expected, len(hits)))
    for row_id, req in ROWS.items():
        sites = re.findall(r"id = '%s'; req = '([^']*)'" % re.escape(row_id), text)
        if sites != [req, req]:
            found.append("%s must be emitted at two literal sites with req %s, found %s" % (row_id, req, sites))
    judged = re.findall(r"id = 'self\.typedkeys\.(?!control')(\w+)'; req = '[^']*'; pass = \(\$(\w+)\.Count -eq 0\)", text)
    if sorted(name for name, _ in judged) != sorted(QUESTIONS):
        found.append("every question row must pass on its own problem list, found %s" % [name for name, _ in judged])
    for name, var in judged:
        if not re.search(r"(?m)^\$%s \+= \$controlNote$" % var, text):
            found.append("%s: a failed control run must fail this row; $%s never takes $controlNote" % (name, var))
    if not re.search(r"\{ exit 1 \}\nexit 0\s*$", text):
        found.append("the script must end with its own exit 1 / exit 0")
    return found


def workflow_problems(text):
    found = []
    step = step_block(text, "selfapps_typed_keys.ps1")
    if step is None:
        return ["batch-check.yml has no step that runs selfapps_typed_keys.ps1"]
    if "matrix.mode == 'contract-uv'" not in step:
        found.append("the step must run on the contract-uv lane")
    if "continue-on-error" in step:
        found.append("the step must gate")
    if "shell: pwsh" not in step:
        found.append("the step must use pwsh")
    listed = [ln.strip() for ln in norm(text).split("\n")]
    for pattern in UPLOADS:
        if pattern not in listed:
            found.append("the artifact upload does not list %s" % pattern)
    return found


def read(path):
    return path.read_bytes().decode("utf-8", "replace")


class TheBatchFile(unittest.TestCase):
    def test_each_question_after_a_run_discards_the_pending_keys_first(self):
        self.assertEqual(flush_problems(read(BATCH)), [])

    def test_the_blocks_can_still_be_cut_out(self):
        self.assertEqual(cut_problems(read(BATCH)), [])


class TheScript(unittest.TestCase):
    def test_the_script_matches_the_batch_file(self):
        self.assertEqual(script_problems(read(BATCH), read(SCRIPT)), [])

    def test_the_script_is_ascii_and_crlf(self):
        raw = SCRIPT.read_bytes()
        raw.decode("ascii")
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))

    def test_the_step_gates_the_contract_uv_lane_and_uploads_the_evidence(self):
        self.assertEqual(workflow_problems(read(WORKFLOW)), [])

    def test_the_rows_are_registered(self):
        ids = registry_ids(read(REGISTRY))
        self.assertEqual([r for r in ROWS if r not in ids], [])


def good(**over):
    args = {"Label": "q", "Mode": "console", "StrayResult": "TYPED written=4", "PromptSeen": True, "AnsweredEarly": False,
            "LateResult": "TYPED written=4", "Finished": True, "Evidence": "STARTED\nQ: declined\nDONE", "Expect": "declined",
            "Forbid": "accepted"}
    args.update(over)
    return args


# case name -> (arguments, what the single problem must say; None means no problem)
CASES = {
    "good": (good(), None),
    "good_redirected": (good(Mode="redirected", StrayResult="", PromptSeen=False, LateResult=""), None),
    "stray_not_typed": (good(StrayResult="TYPED written=0"), "before the question were not typed"),
    "no_stray_result": (good(StrayResult=""), "before the question were not typed"),
    "no_question": (good(PromptSeen=False, LateResult=""), "never shown"),
    "answered_early": (good(AnsweredEarly=True, LateResult=""), "typed before the question answered it"),
    "late_not_typed": (good(LateResult="TYPED failed x"), "typed after the question was not typed"),
    "not_finished": (good(Finished=False), "did not finish"),
    "line_missing": (good(Evidence="STARTED\nDONE"), "seen 0 time(s)"),
    "line_twice": (good(Evidence="declined declined"), "seen 2 time(s)"),
    "forbidden": (good(Evidence="declined, accepted"), "must not appear"),
}


@unittest.skipUnless(PWSH, "pwsh not available")
class TheJudgeOnSyntheticRuns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cases = [{"name": n, "fn": "Get-TypedKeysProblems", "args": a} for n, (a, _) in CASES.items()]
            cls.results = run_cases(SCRIPT, ["Get-TypedKeysProblems"], cases, tmp)

    def test_every_case(self):
        for name, (_args, say) in CASES.items():
            got = self.results[name]
            if say is None:
                self.assertEqual(got, [], name)
            else:
                self.assertEqual(len(got), 1, "%s: %s" % (name, got))
                self.assertIn(say, got[0], name)


class TheRulesCanFail(unittest.TestCase):
    def setUp(self):
        self.batch = norm(read(BATCH))

    def test_a_missing_flush_is_reported_for_that_question_alone(self):
        for name, part in SECTIONS.items():
            _start, _end, read_line, between, _ = QUESTIONS[name]
            section = "\n".join(cut_block(self.batch, *part))
            anchor = "".join(ln + "\n" for ln in between) + read_line
            without = mutate(section, FLUSH + "\n" + anchor, anchor)
            found = flush_problems(mutate(self.batch, section, without))
            self.assertEqual([f.split(":")[0] for f in found], [name], found)

    def test_a_choice_question_that_turns_into_set_p_is_reported(self):
        bad = mutate(self.batch, QUESTIONS["repair"][2], 'set /p "HP_HIC_RAW=  Start your program again? [Y/N] "')
        self.assertTrue(any(f.startswith("repair: the read must stand exactly once") for f in flush_problems(bad)))

    def test_a_block_that_calls_something_new_is_reported(self):
        bad = mutate(self.batch, "call :run_failfast_probe checkpoint\n", "call :run_failfast_probe checkpoint\ncall :new_thing\n")
        self.assertTrue(any(":new_thing" in f for f in cut_problems(bad)))

    def test_a_script_that_stops_clearing_a_decider_is_reported(self):
        script = read(SCRIPT).replace('set "HP_TEST_CHECKPOINT_ANSWER="', "rem gone")
        self.assertTrue(any("HP_TEST_CHECKPOINT_ANSWER" in f for f in script_problems(self.batch, script)))

    def test_a_row_that_ignores_the_control_run_is_reported(self):
        script = mutate(norm(read(SCRIPT)), "$lcProblems += $controlNote\n", "")
        self.assertTrue(any(f.startswith("lastchance: a failed control") for f in script_problems(self.batch, script)))

    def test_a_tag_change_is_reported(self):
        script = norm(read(SCRIPT)).replace("id = 'self.typedkeys.window'; req = 'REQ-018.45'",
                                            "id = 'self.typedkeys.window'; req = 'N/A'")
        self.assertTrue(any("self.typedkeys.window" in f for f in script_problems(self.batch, script)))

    def test_a_non_gating_step_is_reported(self):
        text = norm(read(WORKFLOW))
        step = step_block(text, "selfapps_typed_keys.ps1")
        bad = text.replace(step, step.replace("shell: pwsh", "shell: pwsh\n        continue-on-error: true"))
        self.assertTrue(any("must gate" in f for f in workflow_problems(bad)))


if __name__ == "__main__":
    unittest.main()
