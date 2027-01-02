"""Unit test of tests/selfapps_req_fallback.ps1 (README REQ-005.26 to .29): one bad line in requirements.txt.

What really happens is checked on Windows by that script (rows self.reqfallback.*, contract-uv lane).
This file keeps the parts a reader on any machine can check: the literal row ids and tags, the registry entry, the gating
contract-uv step with its uploaded evidence, and the judging function run alone through a real pwsh in strict mode, one red
case per rule (tests/judge_support.py). ASCII only.
"""
import re
import tempfile
import unittest
from pathlib import Path

from judge_support import PWSH, case, registry_ids, run_cases, step_block

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tests" / "selfapps_req_fallback.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
NDJSON_DOC = REPO / "docs" / "agent-ndjson.md"
ROWS = [("self.reqfallback.uv", "REQ-005.26, REQ-005.27, REQ-005.29"),
        ("self.reqfallback.pip", "REQ-005.26, REQ-005.27"), ("self.reqfallback.hashes", "REQ-005.28")]
JUDGE = "Get-ReqFallbackProblems"
EVIDENCE = ("~req_fallback_console.log", "~req_fallback_launch.cmd", "~setup.log", "requirements.txt", "~run.out.txt",
            "~run.err.txt", "~bootstrap.status.json")

GOOD = dict(
    Console="so setup tries its lines one at a time\r\nNot installed: line 3 of requirements.txt: pkg==1.0\r\n",
    Told="one at a time|Not installed: line 3", NotTold="", Provider="UV",
    SetupText="Selected Python provider: UV.\r\n[INFO] EXE smokerun: exited 0 (ok)\r\n",
    RunOut="REQ_FALLBACK_OK six 1.16.0 True\r\n", Six="1.16.0", LockExists=False, NoLock=True, TryFileExists=False,
    StatusState="ok", State="ok", ExitCode=0, TimedOut=False)

CASES = {
    # name: (changed arguments, words of the one problem expected)
    "timed_out": (dict(TimedOut=True), "did not finish"),
    "other_provider": (dict(Provider="Local venv"), "did not use the provider Local venv"),
    "not_told": (dict(Console="so setup tries its lines one at a time\r\n"), "does not say: Not installed: line 3"),
    "said": (dict(NotTold="Not installed"), "the window says: Not installed"),
    "pin_lost": (dict(RunOut="REQ_FALLBACK_OK six 1.17.0 True\r\n"), "did not run with six 1.16.0"),
    "repaired": (dict(SetupText=GOOD["SetupText"] + "[INFO] Attempting to install: six\r\n"), "still had to install six"),
    "locked": (dict(LockExists=True), "recorded as complete"),
    "left_behind": (dict(TryFileExists=True), "was left behind"),
    "exe_failed": (dict(SetupText="Selected Python provider: UV.\r\n"), "did not exit 0"),
    "state_error": (dict(StatusState="error"), "expected ok"),
    "exit_one": (dict(ExitCode=1), "exited 1"),
}


class ScriptAndWorkflow(unittest.TestCase):
    def test_every_row_site_writes_the_literal_id_and_tags(self):
        sites = re.findall(r"id = '([^']+)'; req = '([^']+)'", SCRIPT.read_text(encoding="ascii"))
        self.assertEqual(sites, ROWS * 3, "the skip, the missing-batch and the verdict sites")

    def test_the_registry_lists_the_rows(self):
        ids = registry_ids(NDJSON_DOC.read_text(encoding="utf-8"))
        for row, _ in ROWS:
            self.assertIn(row, ids)

    def test_a_gating_contract_uv_step_runs_the_script_and_uploads_its_evidence(self):
        wf = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(wf, "selfapps_req_fallback.ps1")
        self.assertIsNotNone(block, "no step runs tests\\selfapps_req_fallback.ps1")
        self.assertIn("matrix.mode == 'contract-uv'", block)
        self.assertNotIn("continue-on-error", block)
        for folder in ("uv", "pip", "hashes"):
            for name in EVIDENCE:
                for line in ("            tests/~selftest_reqfallback_%s/%s\n" % (folder, name),
                             "            tests\\~selftest_reqfallback_%s\\%s\n" % (folder, name)):
                    self.assertTrue(line in wf, "the upload list lacks " + line.strip())


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgeCases(unittest.TestCase):
    def test_a_good_run_passes_and_each_rule_can_fail(self):
        cases = [case("good", JUDGE, **GOOD)] + [case(n, JUDGE, **dict(GOOD, **c)) for n, (c, _) in CASES.items()]
        with tempfile.TemporaryDirectory() as d:
            got = run_cases(SCRIPT, [JUDGE], cases, d)
        self.assertEqual(got["good"], [])
        for name, (_, words) in CASES.items():
            with self.subTest(name):
                self.assertEqual(len(got[name]), 1, got[name])
                self.assertIn(words, got[name][0])


if __name__ == "__main__":
    unittest.main()
