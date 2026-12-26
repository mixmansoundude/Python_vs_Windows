"""Item 141: README REQ-009 (a `uv venv` that fails cascades to the next provider tier, which is Miniconda) shown by one row.

`self.uv.venvfail.conda` (tests/selfapps_uv_venv_fail.ps1, contract-uv lane, gating) starts one real bootstrap of a folder
whose runtime.txt names python-3.7. uv has no Python 3.7 for Windows, so `uv venv` fails, and the bootstrapper says it
falls back to conda. The row requires that it then installs Miniconda, which the uv-first start had not downloaded, and
runs the program under Python 3.7.

This file pins what the row assumes of run_setup.bat (the console lines it reads), the script's launch settings and its
row, the workflow step and the registry, and runs the script's judging function through a real pwsh on synthetic runs that
must each be red for their own reason (skipped where pwsh is absent). Synthetic cases prove each rule can fail.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import PWSH, case, lines_of, mutate, registry_ids, run_cases, step_block  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BATCH = REPO / "run_setup.bat"
SCRIPT = REPO / "tests" / "selfapps_uv_venv_fail.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"
SCRIPT_NAME = "selfapps_uv_venv_fail.ps1"

ROW = "self.uv.venvfail.conda"
TAG = "REQ-009, REQ-004.1"
# Files only: `~*` would also match the folder ~uv_bin and upload uv.exe.
UPLOAD = "tests/~selftest_uv_venv_fail/~*.*"

# The batch lines the judging function reads on the console. Each is one live line of the batch file.
BATCH_ONCE = (
    'call :log "[INFO] uv-first: Miniconda download skipped."',
    'call :log "[WARN] UV_FALLBACK reason=venv_create_failed"',
    'call :log "[BOOT] REQ-009: Selected Python provider: Conda (Portable)."',
    'for /f "delims=" %%L in ("%HP_PY%") do echo Interpreter: %%L',
    'set "MC=%PUBLIC%\\Documents\\Miniconda3"',
)
# Printed where the main flow installs Miniconda and where the cascade does.
INSTALL_LINE = 'echo [INFO] Installing Miniconda into "%MINICONDA_ROOT%"...'

WORK = "C:\\Temp\\pvw_public_uvvf_1234abcd"
BASE = WORK + "\\Documents\\Miniconda3"
ENV_NAME = "_selftest_uv_venv_fail"
INTERPRETER = BASE + "\\envs\\" + ENV_NAME + "\\python.exe"
GOOD_CONSOLE = "\r\n".join([
    "[INFO] uv-first: Miniconda download skipped.",
    "[WARN] UV_FALLBACK reason=venv_create_failed",
    '[INFO] Installing Miniconda into "%s"...' % BASE,
    "[BOOT] REQ-009: Selected Python provider: Conda (Portable).",
    "Interpreter: %s   " % INTERPRETER,
]) + "\r\n"


def batch_problems(text):
    found = []
    stripped = [ln.strip() for ln in lines_of(text)]
    for wanted in BATCH_ONCE:
        n = sum(1 for ln in stripped if ln == wanted)
        if n != 1:
            found.append("the line %s occurs %d times, the row assumes exactly 1" % (wanted, n))
    n = sum(1 for ln in stripped if ln == INSTALL_LINE)
    if n < 2:
        found.append("the line %s occurs %d times, the row assumes the main flow and the cascade print it" % (INSTALL_LINE, n))
    return found


def script_problems(text):
    found = []
    pairs = len(re.findall(r"id='%s';\s*req='%s';" % (re.escape(ROW), re.escape(TAG)), text))
    if pairs != 4:
        found.append("%s with the tag %r is written at %d call sites, expected 4" % (ROW, TAG, pairs))
    for needle in (
        "function Get-VenvFailProblems",
        "$launch.Add('set \"PUBLIC=' + $pub + '\"')",
        "$launch.Add('set PUBLIC> ~uvvf_public.txt')",
        "$launch.Add('call run_setup.bat > ~uvvf_bootstrap.log 2>&1 < nul')",
        "$_.Name -match '^(HP_|PVW_)'",
        "-Value 'python-3.7'",
        "& taskkill.exe /F /T /PID $p.Id",
        "finally {",
    ):
        if needle not in text:
            found.append("the script no longer holds %r" % needle)
    order = [text.find(x) for x in ("set \"PUBLIC=' + $pub", "set PUBLIC> ~uvvf_public.txt", "call run_setup.bat >")]
    if -1 not in order and order != sorted(order):
        found.append("PUBLIC is not set, then recorded, then the bootstrapper called")
    if not text.rstrip().endswith("exit 0"):
        found.append("the script does not end with its own exit 0")
    if "exit 1\n" not in text:
        found.append("the script never exits 1")
    return found


def workflow_problems(text):
    block = step_block(text, SCRIPT_NAME)
    if block is None:
        return ["no step of batch-check.yml runs " + SCRIPT_NAME]
    found = []
    if "if: ${{ matrix.mode == 'contract-uv' && !cancelled() }}" not in block:
        found.append("the step does not run on the contract-uv lane alone")
    if "shell: pwsh" not in block:
        found.append("the step does not run under pwsh")
    if "continue-on-error" in block:
        found.append("the step does not gate (continue-on-error)")
    if sum(1 for ln in lines_of(text) if ln.strip() == UPLOAD) != 1:
        found.append("the upload list does not hold %s exactly once" % UPLOAD)
    return found


@unittest.skipIf(PWSH is None, "pwsh is not installed here")
class JudgingRunsInPwsh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = {"Console": GOOD_CONSOLE, "PublicWant": WORK, "PublicSeen": WORK, "CondaBatExists": True,
                "EnvName": ENV_NAME, "RunOut": "VENVFAIL_APP_RAN 3.7\r\n", "State": "ok", "ExitCode": 0,
                "RuntimeTxt": "python-3.7\r\n"}

        def run(name, **over):
            return case(name, "Get-VenvFailProblems", **dict(base, **over))

        def without(line):
            return GOOD_CONSOLE.replace(line, "")

        cases = [
            run("good"),
            run("good_other_case_of_the_folder", PublicSeen=WORK.upper() + "\\"),
            run("uv_did_not_start", Console=without("[INFO] uv-first: Miniconda download skipped.")),
            run("uv_did_not_fail", Console=without("[WARN] UV_FALLBACK reason=venv_create_failed")),
            run("runner_public", PublicSeen="C:\\Users\\Public"),
            run("not_installed", Console=without('[INFO] Installing Miniconda into "%s"...' % BASE)),
            run("installed_elsewhere", Console=GOOD_CONSOLE.replace(BASE, "C:\\Users\\Public\\Documents\\Miniconda3")),
            run("no_conda_bat", CondaBatExists=False),
            run("embed_selected", Console=GOOD_CONSOLE.replace(
                "Selected Python provider: Conda (Portable).", "Selected Python provider: Embedded Python (python.org).")),
            run("no_interpreter_line", Console=without("Interpreter: %s   " % INTERPRETER)),
            run("another_env", Console=GOOD_CONSOLE.replace("envs\\" + ENV_NAME, "envs\\other")),
            run("ran_under_310", RunOut="VENVFAIL_APP_RAN 3.10\r\n"),
            run("did_not_run", RunOut=""),
            run("state_error", State="error"),
            run("exit_one", ExitCode=1),
            run("runtime_rewritten", RuntimeTxt="python-3.10.11\r\n"),
            run("today", Console="\r\n".join([
                "[INFO] uv-first: Miniconda download skipped.",
                "[WARN] UV_FALLBACK reason=venv_create_failed",
                "[ERROR] conda env create failed.",
                "[BOOT] REQ-009: Selected Python provider: Embedded Python (python.org).",
                "Interpreter: C:\\w\\~embed_python\\python.exe",
            ]), CondaBatExists=False, RunOut="VENVFAIL_APP_RAN 3.10\r\n"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cls.out = run_cases(SCRIPT, ["Get-VenvFailProblems"], cases, tmp)

    def assertNamed(self, name, needle):
        self.assertTrue(any(needle in p for p in self.out[name]), "%s: %s" % (name, self.out[name]))

    def test_the_good_runs_have_no_problem(self):
        self.assertEqual(self.out["good"], [])
        self.assertEqual(self.out["good_other_case_of_the_folder"], [])

    def test_each_bad_run_is_red_for_its_own_reason(self):
        for name, needle in (
            ("uv_did_not_start", "uv did not run first"),
            ("uv_did_not_fail", "uv did not fail to create the environment"),
            ("runner_public", "the bootstrapper saw PUBLIC="),
            ("not_installed", "Miniconda was not installed into"),
            ("installed_elsewhere", "Miniconda was not installed into"),
            ("no_conda_bat", "no conda.bat under"),
            ("embed_selected", "conda was not the selected provider"),
            ("no_interpreter_line", "no Interpreter line"),
            ("another_env", "is not in"),
            ("ran_under_310", "did not run under Python 3.7"),
            ("did_not_run", "did not run under Python 3.7"),
            ("state_error", "state error"),
            ("exit_one", "exit code 1"),
            ("runtime_rewritten", "runtime.txt was changed to python-3.10.11"),
        ):
            self.assertNamed(name, needle)

    def test_the_run_of_today_is_red(self):
        for needle in ("Miniconda was not installed", "conda was not the selected provider",
                       "is not in", "did not run under Python 3.7"):
            self.assertNamed("today", needle)


class BatchSide(unittest.TestCase):
    def test_the_lines_the_row_reads_are_live_lines_of_the_batch(self):
        self.assertEqual(batch_problems(BATCH.read_text(encoding="utf-8", errors="replace")), [])


class ScriptSide(unittest.TestCase):
    def test_script_holds_its_row_and_parts(self):
        self.assertEqual(script_problems(SCRIPT.read_text(encoding="utf-8")), [])

    def test_script_is_crlf_ascii(self):
        raw = SCRIPT.read_bytes()
        self.assertTrue(all(b < 128 for b in raw), "non-ASCII byte in the script")
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""), "a bare LF in a .ps1 file")

    def test_the_step_is_gating_and_uploads_the_scenario(self):
        self.assertEqual(workflow_problems(WORKFLOW.read_text(encoding="utf-8")), [])

    def test_the_registry_lists_the_row(self):
        ids = registry_ids(REGISTRY.read_text(encoding="utf-8"))
        self.assertTrue(ROW in ids, "%s has no line in a fenced block of %s" % (ROW, REGISTRY.name))


class SyntheticRulesCanFail(unittest.TestCase):
    def test_a_moved_batch_line_is_caught(self):
        text = BATCH.read_text(encoding="utf-8", errors="replace")
        gone = mutate(text, 'call :log "[WARN] UV_FALLBACK reason=venv_create_failed"', "rem moved")
        self.assertTrue(any("venv_create_failed" in p for p in batch_problems(gone)))
        one = mutate(text, "  echo " + INSTALL_LINE[len("echo "):], "  echo changed")
        self.assertTrue(any("Installing Miniconda" in p for p in batch_problems(one)))

    def test_each_script_rule_can_fail(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for old, new, needle in (
            ("$launch.Add('set PUBLIC> ~uvvf_public.txt')", "", "set PUBLIC>"),
            (" 2>&1 < nul')", " 2>&1')", "< nul"),
            ("& taskkill.exe /F /T /PID $p.Id", "Stop-Process -Id $p.Id", "taskkill"),
            ("-Value 'python-3.7'", "-Value 'python-3.12'", "python-3.7"),
            ("exit 0\n", "exit $LASTEXITCODE\n", "exit 0"),
        ):
            self.assertTrue(any(needle in p for p in script_problems(text.replace(old, new))), old)
        moved = text.replace("$launch.Add('call run_setup.bat > ~uvvf_bootstrap.log 2>&1 < nul')\n", "")
        moved = moved.replace("$launch.Add('set PUBLIC> ~uvvf_public.txt')\n",
                              "$launch.Add('call run_setup.bat > ~uvvf_bootstrap.log 2>&1 < nul')\n"
                              "    $launch.Add('set PUBLIC> ~uvvf_public.txt')\n")
        self.assertTrue(any("then the bootstrapper called" in p for p in script_problems(moved)))

    def test_each_workflow_rule_can_fail(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(text, SCRIPT_NAME)
        self.assertIsNotNone(block)
        for bad in (block.replace("contract-uv' &&", "uv' &&"), block.replace("shell: pwsh", "shell: cmd"),
                    block + "\n        continue-on-error: true"):
            self.assertTrue(workflow_problems(mutate(text, block, bad)))
        self.assertTrue(workflow_problems(text.replace(UPLOAD, "tests/~nothing/*")))


if __name__ == "__main__":
    unittest.main()
