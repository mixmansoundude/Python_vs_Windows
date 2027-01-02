"""Unit test of tests/selfapps_req_file.ps1 (README REQ-005.17 to .25): a UTF-16 or ANSI requirements.txt, and os or tkinter in it.

What really happens is checked on Windows by that script (rows self.reqfile.*, contract-uv lane).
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
SCRIPT = REPO / "tests" / "selfapps_req_file.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
NDJSON_DOC = REPO / "docs" / "agent-ndjson.md"
ROWS = [("self.reqfile.utf16", "REQ-005.17, REQ-005.18"), ("self.reqfile.ansi", "REQ-005.23, REQ-005.24, REQ-005.25"),
        ("self.reqfile.names", "REQ-005.19, REQ-005.20"),
        ("self.reqfile.nohelper", "REQ-005.22"), ("self.reqfile.helperfails", "REQ-005.22")]
JUDGE = "Get-ReqFileProblems"
EVIDENCE = ("~req_file_console.log", "~req_file_launch.cmd", "~setup.log", "requirements.txt", "requirements.auto.txt",
            "~requirements.autopep.txt", "~run.out.txt", "~run.err.txt", "~bootstrap.status.json", "requirements.original.txt")

GOOD = dict(
    Requirements="six==1.16.0\r\n# os\r\ncolorama\n", Lines="six==1.16.0|# os|colorama",
    Console="[INFO] name parts of Python itself, not packages: os (line 2)\r\n[INFO] Setup put a # in front of them\r\n",
    Told="os (line 2)|Setup put a # in front of them",
    SetupText="[INFO] EXE smokerun: exited 0 (ok)\r\n", RunOut="REQ_FILE_OK six 1.16.0 True\r\n",
    StatusState="ok", ExitCode=0, TimedOut=False, Backup="as-was", WantBackup="as-was")

CASES = {
    # name: (changed arguments, words of the one problem expected)
    "timed_out": (dict(TimedOut=True), "did not finish"),
    "garbled": (dict(Requirements="\ufffd\ufffd\r\n" + GOOD["Requirements"]), "is not UTF-8 text"),
    "no_backup": (dict(Backup="missing"), "is missing, expected as-was"),
    "backup_changed": (dict(Backup="changed"), "is changed, expected as-was"),
    "backup_not_wanted": (dict(WantBackup="missing"), "is as-was, expected missing"),
    "line_lost": (dict(Requirements="six==1.16.0\r\n# os\r\n"), "does not hold the line: colorama"),
    "line_changed": (dict(Requirements="six==1.16.0\r\nos\r\ncolorama\n"), "does not hold the line: # os"),
    "not_told": (dict(Console=GOOD["Console"].replace("(line 2)", "")), "does not say: os (line 2)"),
    "install_failed": (dict(SetupText=GOOD["SetupText"] + "[WARN] uv pip install -r requirements.txt failed; some"),
                       "install of requirements.txt failed"),
    "repaired": (dict(SetupText=GOOD["SetupText"] + "[INFO] Attempting to install: six\r\n"), "still had to install six"),
    "exe_failed": (dict(SetupText="[WARN] EXE smokerun: exited 1 (non-zero)"), "did not exit 0"),
    "pin_lost": (dict(RunOut="REQ_FILE_OK six 1.17.0 True\r\n"), "did not run with the six 1.16.0"),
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
        block = step_block(wf, "selfapps_req_file.ps1")
        self.assertIsNotNone(block, "no step runs tests\\selfapps_req_file.ps1")
        self.assertIn("matrix.mode == 'contract-uv'", block)
        self.assertNotIn("continue-on-error", block)
        for folder in ("utf16", "ansi", "names", "nohelper", "helperfails"):
            for name in EVIDENCE:
                self.assertIn("            tests/~selftest_reqfile_%s/%s\n" % (folder, name), wf)
                self.assertIn("            tests\\~selftest_reqfile_%s\\%s\n" % (folder, name), wf)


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
