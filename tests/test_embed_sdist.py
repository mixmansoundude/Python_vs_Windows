"""Item 146: a package that ships no wheel has to build on the embedded Python tier (README REQ-009).

`self.embed.sdist.build` (tests/selfapps_embed_sdist.ps1, real lane, gating) starts one real bootstrap that reaches the
embedded Python and installs docopt==0.6.2, which has no wheel and which pipreqs needs. From Python 3.12 on get-pip.py
installs pip only, and the embedded interpreter's ._pth file keeps pip's separate build environment off the path, so
docopt could not be built.

This file pins what the row assumes of run_setup.bat (the console and log lines it reads), the script's launch settings
and its row, the workflow step and the registry, and runs the script's judging function through a real pwsh on synthetic
runs that must each be red for their own reason (skipped where pwsh is absent). Synthetic cases prove each rule can fail.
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
SCRIPT = REPO / "tests" / "selfapps_embed_sdist.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"
SCRIPT_NAME = "selfapps_embed_sdist.ps1"

ROW = "self.embed.sdist.build"
TAG = "REQ-009"
UPLOAD = "tests/~selftest_embed_sdist/~*.*"

# The batch lines the judging function reads. Each is one live line of the batch file.
BATCH_ONCE = (
    'call :log "[BOOT] REQ-009: Selected Python provider: Embedded Python (python.org)."',
)
BATCH_HOLDS = (
    "installed successfully; using it for dependency discovery",
    'call :log "[INFO] Host Python: %%Y"',
)

WORK = "C:\\Temp\\pvw_public_embsd_1234abcd"
GOOD_CONSOLE = "\r\n".join([
    "[BOOT] REQ-009: Selected Python provider: Embedded Python (python.org).",
    "[INFO] Host Python: 3.15.1",
]) + "\r\n"
GOOD_SETUP = "[INFO] pipreqs 0.4.13 installed successfully; using it for dependency discovery.\r\n"
GOOD_INSTALLED = "docopt==0.6.2\r\npipreqs==0.4.13\r\n"
GOOD_RUN = "EMBED_SDIST_OK 0.6.2\r\n"


def batch_problems(text):
    found = []
    stripped = [ln.strip() for ln in lines_of(text)]
    for wanted in BATCH_ONCE:
        n = sum(1 for ln in stripped if ln == wanted)
        if n != 1:
            found.append("the line %s occurs %d times, the row assumes exactly 1" % (wanted, n))
    for wanted in BATCH_HOLDS:
        if not any(wanted in ln for ln in stripped):
            found.append("no line holds %r" % wanted)
    return found


def script_problems(text):
    found = []
    pairs = len(re.findall(r"id='%s';\s*req='%s';" % (re.escape(ROW), re.escape(TAG)), text))
    if pairs != 4:
        found.append("%s with the tag %r is written at %d call sites, expected 4" % (ROW, TAG, pairs))
    for needle in (
        "function Get-EmbedSdistProblems",
        "-Value 'docopt==0.6.2'",
        "$launch.Add('set \"HP_TEST_FORCE_CONDA_FAIL=1\"')",
        "$launch.Add('set \"HP_OFFLINE_MODE=1\"')",
        "$launch.Add('set \"HP_TEST_FORCE_EMBED_REAL=1\"')",
        "$launch.Add('set \"PUBLIC=' + $pub + '\"')",
        "$launch.Add('set PUBLIC> ~embsd_public.txt')",
        "$launch.Add('set \"PIP_CACHE_DIR=' + $pipCache + '\"')",
        "$launch.Add('set \"PIP_NO_CACHE_DIR=\"')",
        "'docopt-0.6.2-*.whl'",
        "-BuiltWheels",
        "rd /s /q $pipCache",
        "$launch.Add('call run_setup.bat > ~embsd_bootstrap.log 2>&1 < nul')",
        "$_.Name -match '^(HP_|PVW_)'",
        "& taskkill.exe /F /T /PID $p.Id",
        "finally {",
    ):
        if needle not in text:
            found.append("the script no longer holds %r" % needle)
    if "HP_SKIP_PIPREQS" in text:
        found.append("the script switches the package scan off, so the pipreqs half of the row would not be real")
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
    if "if: ${{ matrix.mode == 'real' && !cancelled() }}" not in block:
        found.append("the step does not run on the real lane alone")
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
        base = {"Console": GOOD_CONSOLE, "SetupLog": GOOD_SETUP, "Installed": GOOD_INSTALLED, "RunOut": GOOD_RUN,
                "State": "embed_env", "ExitCode": 0, "PublicWant": WORK, "PublicSeen": WORK, "BuiltWheels": 1}

        def run(name, **over):
            return case(name, "Get-EmbedSdistProblems", **dict(base, **over))

        cases = [
            run("good"),
            run("good_other_case_of_the_folder", PublicSeen=WORK.upper() + "\\"),
            run("not_embed", Console=GOOD_CONSOLE.replace("Embedded Python (python.org).", "Conda (Portable).")),
            run("old_python", Console=GOOD_CONSOLE.replace("3.15.1", "3.11.9")),
            run("no_host_python", Console=GOOD_CONSOLE.replace("[INFO] Host Python: 3.15.1", "")),
            run("runner_public", PublicSeen="C:\\Users\\Public"),
            # pip keeps a wheel it built from a source archive in its cache and installs from there the next time, so the
            # row must show that this run built it.
            run("no_wheel", BuiltWheels=0),
            run("no_pipreqs", SetupLog="[WARN] pipreqs install failed (Python version incompatible with pipreqs).\r\n"),
            run("docopt_not_installed", Installed="pipreqs==0.4.13\r\n"),
            run("another_docopt", Installed="docopt==0.6.20\r\n"),
            run("did_not_run", RunOut=""),
            run("state_error", State="error"),
            run("exit_one", ExitCode=1),
            run("today", SetupLog="[WARN] pipreqs install failed (Python version incompatible with pipreqs).\r\n",
                Installed="", RunOut="", State="error", BuiltWheels=0),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cls.out = run_cases(SCRIPT, ["Get-EmbedSdistProblems"], cases, tmp)

    def assertNamed(self, name, needle):
        self.assertTrue(any(needle in p for p in self.out[name]), "%s: %s" % (name, self.out[name]))

    def test_the_good_runs_have_no_problem(self):
        self.assertEqual(self.out["good"], [])
        self.assertEqual(self.out["good_other_case_of_the_folder"], [])

    def test_each_bad_run_is_red_for_its_own_reason(self):
        for name, needle in (
            ("not_embed", "the embedded Python was not the provider"),
            ("old_python", "not 3.12 or newer (3.11)"),
            ("no_host_python", "not 3.12 or newer (3.-1)"),
            ("runner_public", "the bootstrapper saw PUBLIC="),
            ("no_wheel", "was not built from its source archive"),
            ("no_pipreqs", "pipreqs could not be installed"),
            ("docopt_not_installed", "docopt==0.6.2 is not installed"),
            ("another_docopt", "docopt==0.6.2 is not installed"),
            ("did_not_run", "did not run with docopt"),
            ("state_error", "state error"),
            ("exit_one", "exit code 1"),
        ):
            self.assertNamed(name, needle)

    def test_the_run_of_today_is_red(self):
        for needle in ("pipreqs could not be installed", "docopt==0.6.2 is not installed",
                       "did not run with docopt", "state error", "was not built from its source archive"):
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
        gone = mutate(text, 'call :log "[BOOT] REQ-009: Selected Python provider: Embedded Python (python.org)."',
                      "rem moved")
        self.assertTrue(any("Embedded Python" in p for p in batch_problems(gone)))

    def test_each_script_rule_can_fail(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for old, new, needle in (
            ("-Value 'docopt==0.6.2'", "-Value 'colorama'", "docopt==0.6.2"),
            ("$launch.Add('set \"HP_TEST_FORCE_EMBED_REAL=1\"')", "", "HP_TEST_FORCE_EMBED_REAL"),
            ("$launch.Add('set \"PIP_CACHE_DIR=' + $pipCache + '\"')", "", "PIP_CACHE_DIR"),
            ("'docopt-0.6.2-*.whl'", "'*.whl'", "docopt-0.6.2-*.whl"),
            (" 2>&1 < nul')", " 2>&1')", "< nul"),
            ("& taskkill.exe /F /T /PID $p.Id", "Stop-Process -Id $p.Id", "taskkill"),
            ("exit 0\n", "exit $LASTEXITCODE\n", "exit 0"),
        ):
            self.assertTrue(any(needle in p for p in script_problems(text.replace(old, new))), old)
        added = text.replace("$launch.Add('set \"HP_OFFLINE_MODE=1\"')",
                             "$launch.Add('set \"HP_OFFLINE_MODE=1\"')\n    $launch.Add('set \"HP_SKIP_PIPREQS=1\"')")
        self.assertTrue(any("package scan off" in p for p in script_problems(added)))

    def test_each_workflow_rule_can_fail(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(text, SCRIPT_NAME)
        self.assertIsNotNone(block)
        for bad in (block.replace("== 'real' &&", "== 'uv' &&"), block.replace("shell: pwsh", "shell: cmd"),
                    block + "\n        continue-on-error: true"):
            self.assertTrue(workflow_problems(mutate(text, block, bad)))
        self.assertTrue(workflow_problems(text.replace(UPLOAD, "tests/~nothing/*")))


if __name__ == "__main__":
    unittest.main()
