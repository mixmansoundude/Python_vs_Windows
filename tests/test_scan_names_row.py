"""Unit test of tests/selfapps_scan_names.ps1 (README REQ-005.15 and .16): the dependency scan lists docx as python-docx.

What really happens is checked on Windows by that script (row self.scan.names, contract-uv lane). This file keeps the parts
a reader on any machine can check: the literal row id and tags, the registry entry, the gating contract-uv step with its
uploaded evidence, and the two judging functions run alone through a real pwsh in strict mode, one red case per rule
(tests/judge_support.py). ASCII only.
"""
import re
import tempfile
import unittest
from pathlib import Path

from judge_support import PWSH, case, registry_ids, run_cases, step_block

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tests" / "selfapps_scan_names.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
NDJSON_DOC = REPO / "docs" / "agent-ndjson.md"
ROW = "self.scan.names"
NOHELPER = "self.scan.names.nohelper"
JUDGE = "Get-ScanNamesProblems"
NOHELPER_JUDGE = "Get-NoHelperProblems"
EVIDENCE = ("~scan_names_console.log", "~scan_names_launch.cmd", "~setup.log", "requirements.txt", "requirements.auto.txt",
            "~requirements.autopep.txt", "~run.out.txt", "~run.err.txt", "~bootstrap.status.json")

TOLD = "[INFO] Your program imports %s, which is in the package %s. To run it without this setup: pip install %s\r\n"
GOOD = dict(
    Requirements="python-docx\r\npython-pptx\r\n",
    SetupText="[INFO] EXE smokerun: exited 0 (ok)\r\n",
    Console=TOLD % ("docx", "python-docx", "python-docx") + TOLD % ("pptx", "python-pptx", "python-pptx"),
    RunOut="SCAN_NAMES_OK 1 0\r\n", StatusState="ok", ExitCode=0, TimedOut=False)


def _with(**changes):
    return dict(GOOD, **changes)


CASES = {
    # name: (changed arguments, words of the one problem expected)
    "timed_out": (dict(TimedOut=True), "did not finish"),
    "name_missing": (dict(Requirements="python-docx\r\n"), "does not list python-pptx"),
    "import_name_kept": (dict(Requirements="docx~=0.2.4\r\npython-docx\r\npython-pptx\r\n"), "lists the import name docx"),
    "not_told": (dict(Console=GOOD["Console"].replace("imports docx", "imports x")), "does not say that docx is in python-docx"),
    "install_failed": (dict(SetupText=GOOD["SetupText"] + "[WARN] uv pip install -r requirements.txt failed; some"),
                       "install of requirements.txt failed"),
    "repaired": (dict(SetupText=GOOD["SetupText"] + "[INFO] Attempting to install: python-pptx\r\n"),
                 "still had to install python-pptx"),
    "exe_failed": (dict(SetupText="[WARN] EXE smokerun: exited 1 (non-zero)"), "did not exit 0"),
    "no_output": (dict(RunOut=""), "SCAN_NAMES_OK"),
    "state_error": (dict(StatusState="error"), "expected ok"),
    "exit_one": (dict(ExitCode=1), "exited 1"),
}


class ScriptAndWorkflow(unittest.TestCase):
    def test_every_row_site_writes_the_literal_id_and_tags(self):
        sites = re.findall(r"id = '([^']+)'; req = '([^']+)'", SCRIPT.read_text(encoding="ascii"))
        self.assertEqual(sorted(sites), [(ROW, "REQ-005.15, REQ-005.16")] * 3 + [(NOHELPER, "REQ-005")] * 2,
                         "the skip and the verdict of both rows, and the missing batch")

    def test_the_registry_lists_the_row(self):
        self.assertLessEqual({ROW, NOHELPER}, set(registry_ids(NDJSON_DOC.read_text(encoding="utf-8"))))

    def test_a_gating_contract_uv_step_runs_the_script_and_uploads_its_evidence(self):
        wf = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(wf, "selfapps_scan_names.ps1")
        self.assertIsNotNone(block, "no step runs tests\\selfapps_scan_names.ps1")
        self.assertIn("matrix.mode == 'contract-uv'", block)
        self.assertNotIn("continue-on-error", block)
        for name in EVIDENCE:
            self.assertIn("            tests/~selftest_scan_names/" + name + "\n", wf, name)
        for helper in ("hp_runtime_module_scan", "hp_scan_package_names"):
            for name in ("~setup.log", "requirements.auto.txt", "~requirements.autopep.txt"):
                self.assertIn("            tests/~selftest_scan_names_%s/%s\n" % (helper, name), wf, name)

NOHELPER_GOOD = dict(Helper="HP_SCAN_PACKAGE_NAMES", PipreqsScan="docx~=0.2.4\r\n", AutopepScan='#     "docx",\r\n#     "pptx",\r\n',
                     SetupText="[TEST] HP_TEST_FORCE_EMIT_FAIL=HP_SCAN_PACKAGE_NAMES: simulating", StatusState="ok", ExitCode=0, TimedOut=False)
NOHELPER_CASES = {
    "nh_timed_out": (dict(TimedOut=True), "did not finish"),
    "nh_no_failure": (dict(SetupText=""), "precondition"),
    "nh_pipreqs_cut": (dict(PipreqsScan=""), "docx line of pipreqs"),
    "nh_autopep_changed": (dict(AutopepScan='#     "docx",\r\n#     "python-pptx",\r\n'), "does not hold pptx"),
    "nh_told": (dict(SetupText=NOHELPER_GOOD["SetupText"] + " docx, which is in the package python-docx"), "names a package"),
    "nh_state": (dict(StatusState="error"), "expected ok"),
    "nh_exit": (dict(ExitCode=1), "exited 1"),
}


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgeCases(unittest.TestCase):
    def test_a_good_run_passes_and_each_rule_can_fail(self):
        cases = [case("good", JUDGE, **GOOD)] + [case(n, JUDGE, **_with(**c)) for n, (c, _) in CASES.items()]
        cases += [case("nh_good", NOHELPER_JUDGE, **NOHELPER_GOOD)]
        cases += [case(n, NOHELPER_JUDGE, **dict(NOHELPER_GOOD, **c)) for n, (c, _) in NOHELPER_CASES.items()]
        with tempfile.TemporaryDirectory() as d:
            got = run_cases(SCRIPT, [JUDGE, NOHELPER_JUDGE], cases, d)
        self.assertEqual((got["good"], got["nh_good"]), ([], []))
        for name, (_, words) in list(CASES.items()) + list(NOHELPER_CASES.items()):
            with self.subTest(name):
                self.assertEqual(len(got[name]), 1, got[name])
                self.assertIn(words, got[name][0])


if __name__ == "__main__":
    unittest.main()
