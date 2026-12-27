"""Unit test of tests/selfapps_warnfix_pypi_name.ps1 (README REQ-005.9): the warnfix repair installs cv2 as opencv-python
under uv, found by the real-world program ascii_art_opencv (Item 136).

What really happens is checked on Windows by that script (row self.warnfix.pypi_name, contract-uv lane). This file keeps the
parts a reader on any machine can check:
  * the row id and its tag stay literal at every row site (the registry and requirement-trace checks read text);
  * the row is in the registry of docs/agent-ndjson.md;
  * the program and its old pin are what the row says they are;
  * the workflow runs the script in the contract-uv lane only, gating, and uploads its evidence;
  * run_setup.bat swaps opencv for opencv-python before the repair for every provider but conda (the fix);
  * the judging function, run alone through a real pwsh in strict mode, passes a good run and names each rule a bad run
    breaks, one case per rule (tests/judge_support.py).
ASCII only.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

from judge_support import PWSH, case, registry_ids, run_cases, step_block

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
SCRIPT = REPO / "tests" / "selfapps_warnfix_pypi_name.ps1"
BATCH = REPO / "run_setup.bat"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
NDJSON_DOC = REPO / "docs" / "agent-ndjson.md"
ROW = "self.warnfix.pypi_name"
JUDGE = "Get-WarnfixPypiProblems"
EVIDENCE = (
    "tests/~selftest_warnfix_pypi/~warnfix_pypi_console.log",
    "tests/~selftest_warnfix_pypi/~setup.log",
    "tests/~selftest_warnfix_pypi/~run.out.txt",
    "tests/~selftest_warnfix_pypi/~run.err.txt",
    "tests/~selftest_warnfix_pypi/~bootstrap.status.json",
)

GOOD_SETUP = "\r\n".join([
    "[Fri 12/18/2026  4:02:00.17] [WARN] uv pip install -r requirements.txt failed; some packages may be missing.",
    "[Fri 12/18/2026  4:02:08.35] [INFO] Attempting to install: opencv-python",
    "[Fri 12/18/2026  4:02:10.00] [INFO] Installed: opencv-python",
    "[Fri 12/18/2026  4:02:24.01] [INFO] EXE smokerun: exited 0 (ok)",
]) + "\r\n"
GOOD = dict(SetupText=GOOD_SETUP, RunOut="WARNFIX_PYPI_OK 5.1.0\r\n", StatusState="ok", ExitCode=0, TimedOut=False)


def _with(**changes):
    args = dict(GOOD)
    args.update(changes)
    return args


def _cases():
    s = GOOD_SETUP
    return [
        case("good", JUDGE, **GOOD),
        case("timed_out", JUDGE, **_with(TimedOut=True)),
        case("pin_installed", JUDGE, **_with(SetupText=s.replace("[WARN] uv pip install -r requirements.txt failed", "[INFO] ok"))),
        case("asked_conda_name", JUDGE, **_with(SetupText=s.replace(
            "Attempting to install: opencv-python\r\n", "Attempting to install: opencv\r\n"))),
        case("not_installed", JUDGE, **_with(SetupText=s.replace(
            "[INFO] Installed: opencv-python", "[WARN] Repair failed: opencv-python"))),
        case("exe_failed", JUDGE, **_with(SetupText=s.replace("EXE smokerun: exited 0 (ok)", "EXE smokerun: exited 1 (non-zero)"))),
        case("no_output", JUDGE, **_with(RunOut="")),
        case("state_error", JUDGE, **_with(StatusState="error")),
        case("exit_one", JUDGE, **_with(ExitCode=1)),
    ]


class ScriptText(unittest.TestCase):
    def setUp(self):
        self.text = SCRIPT.read_text(encoding="ascii")

    def test_every_row_site_writes_the_literal_id_and_tag(self):
        sites = re.findall(r"id = '([^']+)'; req = '([^']+)'", self.text)
        self.assertEqual(len(sites), 3, "expected the skip, the missing-batch and the verdict row sites")
        self.assertEqual(set(sites), {(ROW, "REQ-005.9")})

    def test_the_program_and_its_pin(self):
        self.assertIn("'import cv2'", self.text)
        self.assertIn("WARNFIX_PYPI_OK", self.text)
        self.assertIn("-Value 'opencv-python==4.3.0.36'", self.text, "the pin that has no wheel for a current Python")

    def test_the_registry_lists_the_row(self):
        self.assertIn(ROW, registry_ids(NDJSON_DOC.read_text(encoding="utf-8")))


class WorkflowWiring(unittest.TestCase):
    def setUp(self):
        self.wf = WORKFLOW.read_text(encoding="utf-8")
        self.block = step_block(self.wf, "selfapps_warnfix_pypi_name.ps1")

    def test_a_gating_contract_uv_step_runs_the_script(self):
        self.assertIsNotNone(self.block, "no step runs tests\\selfapps_warnfix_pypi_name.ps1")
        self.assertIn("& tests\\selfapps_warnfix_pypi_name.ps1", self.block)
        self.assertIn("matrix.mode == 'contract-uv'", self.block)
        self.assertRegex(self.block, r"(?m)^        shell: pwsh\s*$")
        self.assertNotIn("continue-on-error", self.block)

    def test_the_evidence_is_uploaded(self):
        for path in EVIDENCE:
            self.assertIn("            " + path + "\n", self.wf, path)


class BatchSwap(unittest.TestCase):
    """The fix: run_setup.bat swaps opencv (conda-forge) for opencv-python (PyPI) in ~missing_modules.txt before the repair
    installs, for every provider but conda. It is in the batch because the HP_PARSE_WARN payload line has no room left under
    the 8191-character limit. These pins read the text; self.warnfix.pypi_name is the run that shows it works."""

    def setUp(self):
        self.lines = [ln.strip() for ln in BATCH.read_text(encoding="ascii", errors="replace").replace("\r\n", "\n").split("\n")]

    def test_the_swap_runs_after_parse_warn_and_before_the_repair_for_pip_providers(self):
        call = 'if defined HP_WARNFIX_NEEDED if /I not "%HP_ENV_MODE%"=="conda" call :warnfix_pypi_names'
        self.assertEqual(self.lines.count(call), 1, "the swap is not called once, gated on a provider other than conda")
        at = self.lines.index(call)
        parse = self.lines.index('"%HP_PY%" %HP_STD_LOOK% ~parse_warn.py "%ENVNAME%" > "~missing_modules.txt" 2>> "%LOG%"')
        repair = next(i for i in range(at, len(self.lines)) if self.lines[i] == "if defined HP_WARNFIX_NEEDED (")
        self.assertTrue(parse < at < repair, "the swap must sit between ~parse_warn.py and the repair dispatch")
        self.assertEqual(repair - at, 2, "only the stale-flag delete may sit between the swap and the repair dispatch")

    def test_the_swap_body(self):
        start = self.lines.index(":warnfix_pypi_names")
        end = self.lines.index("exit /b 0", start)
        body = self.lines[start + 1:end]
        for needed in (
            'findstr /x /l /c:"opencv" "~missing_modules.txt" >nul 2>&1',
            "if errorlevel 1 exit /b 0",
            'if "%%M"=="opencv" (',
            '>> "~missing_modules.pypi.txt" echo.opencv-python',
            '>> "~missing_modules.pypi.txt" echo.%%M',
            'move /y "~missing_modules.pypi.txt" "~missing_modules.txt" >nul 2>&1',
            'if not "%HP_WPN_OLD%"=="%HP_WPN_NEW%" goto :wpn_keep',
            "if errorlevel 1 goto :wpn_keep",
        ):
            self.assertIn(needed, body, needed)

    def test_the_two_names_it_bridges(self):
        # The swap exists because these two tables disagree on purpose; if either changes, the swap must be revisited.
        from tools.parse_warn import TRANSLATIONS
        from tools.runtime_module_scan import _CONDA, _PIP
        self.assertEqual((TRANSLATIONS["cv2"], _CONDA["cv2"], _PIP["cv2"]), ("opencv", "opencv", "opencv-python"))


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgeCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.r = run_cases(SCRIPT, [JUDGE], _cases(), d)

    def named(self, name, words):
        got = self.r[name]
        self.assertEqual(len(got), 1, "%s: %r" % (name, got))
        self.assertIn(words, got[0])

    def test_a_good_run_passes(self):
        self.assertEqual(self.r["good"], [])

    def test_each_rule_can_fail(self):
        self.named("timed_out", "did not finish")
        self.named("pin_installed", "precondition")
        self.assertEqual(sorted(self.r["asked_conda_name"]),
                         sorted(["the repair did not ask for opencv-python",
                                 "the repair asked a PyPI provider for opencv, the conda-forge name"]))
        self.named("not_installed", "did not install opencv-python")
        self.named("exe_failed", "did not exit 0")
        self.named("no_output", "WARNFIX_PYPI_OK")
        self.named("state_error", "expected ok")
        self.named("exit_one", "exited 1")


if __name__ == "__main__":
    unittest.main()
