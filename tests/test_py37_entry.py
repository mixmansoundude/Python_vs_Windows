"""Item 142: README REQ-002.11 and REQ-002.12 under Python 3.7, shown by two rows.

find_entry.py runs under the environment's own interpreter. A runtime.txt of python-3.7 makes that a 3.7 (conda only: uv has
no Python 3.7 for Windows), where the parser gives strings as other nodes, so a `__name__ == "__main__"` guard was never
recognized, and where `ast.Module([], [])` is a TypeError, so one unparseable file crashed the helper and no program was run.

`self.entry.py37.guard` and `self.entry.py37.unparseable` (tests/selfapps_py37_entry.ps1, conda-full lane, gating) each start
one real bootstrap of its own folder. This file pins what the rows assume of run_setup.bat and find_entry.py, the script's
launch settings and rows, the workflow step and the registry; runs the fixtures through find_entry.py on the host's Python
(they must already mean what the rows say there); and runs the script's judging function through a real pwsh on synthetic
runs that must each be red for their own reason (skipped where pwsh is absent). Synthetic cases prove each rule can fail.
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import PWSH, case, lines_of, mutate, registry_ids, run_cases, step_block  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BATCH = REPO / "run_setup.bat"
FIND_ENTRY = REPO / "tools" / "find_entry.py"
SCRIPT = REPO / "tests" / "selfapps_py37_entry.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"
SCRIPT_NAME = "selfapps_py37_entry.ps1"

ROWS = {
    "self.entry.py37.guard": "REQ-002.11, REQ-004.1",
    "self.entry.py37.unparseable": "REQ-002.12, REQ-004.1",
}
# Files only: `~*` would also match the folder ~uv_bin and upload uv.exe.
UPLOADS = ("tests/~selftest_py37_guard/~*.*", "tests/~selftest_py37_unparseable/~*.*")
STEP_IF = "if: ${{ !cancelled() && matrix.mode == 'conda-full' && steps.conda_avail.outputs.available == 'true' }}"

FIXTURES = {
    "guard": {
        "aaa_notes.py": ['import sys', '', 'print("PY37_NOTES_RAN %d.%d" % sys.version_info[:2])'],
        "zz_start.py": ['import sys', '', '', 'def main():',
                        '    print("PY37_START_RAN %d.%d" % sys.version_info[:2])', '', '',
                        'if __name__ == "__main__":', '    main()'],
    },
    "unparseable": {
        "a_report.py": ['import sys', '', 'print("PY37_REPORT_RAN %d.%d" % sys.version_info[:2])'],
        "old_py2_tool.py": ['print "leftover from Python 2"'],
    },
}
FALLBACK = "[BOOT] REQ-002: No clear entry found; selecting 'a_report.py' (alphabetical fallback)."
NO_ENTRY = "[INFO] No entry script detected; skipping PyInstaller packaging."

# The batch lines the judging function reads, or relies on. Each is a live line of the batch file.
BATCH_ONCE = (
    'call :log "%s"' % NO_ENTRY,
    'for /f "delims=" %%L in ("%HP_PY%") do echo Interpreter: %%L',
)


def ps_array(text, key):
    """The single-quoted strings of `'key' = @( ... )` in a PowerShell file (no escaped quotes are used)."""
    opener = re.search(r"'%s'\s*=\s*@\(" % re.escape(key), text)
    assert opener, "no array for %s in the script" % key
    at = opener.end()
    items = []
    while True:
        if text[at] == "'":
            end = text.index("'", at + 1)
            items.append(text[at + 1:end])
            at = end + 1
        elif text[at] == ")":
            return items
        else:
            at += 1


def run_find_entry(files):
    """find_entry.py on a folder that holds these files, under the interpreter that runs this test."""
    with tempfile.TemporaryDirectory() as tmp:
        for name, lines in files.items():
            Path(tmp, name).write_text("\n".join(lines) + "\n", encoding="ascii")
        done = subprocess.run([sys.executable, str(FIND_ENTRY)], cwd=tmp, capture_output=True, text=True, timeout=60)
        return done.returncode, done.stdout.strip(), done.stderr


def batch_problems(text):
    found = []
    stripped = [ln.strip() for ln in lines_of(text)]
    for wanted in BATCH_ONCE:
        n = sum(1 for ln in stripped if ln == wanted)
        if n != 1:
            found.append("the line %s occurs %d times, the rows assume exactly 1" % (wanted, n))
    if not any(ln == 'for /f "eol=| delims=" %%L in ("%HP_CRUMB%") do echo Chosen entry: %%L' for ln in stripped):
        found.append("no line prints the chosen entry")
    if stripped.count('set "HP_FIND_ENTRY_NAME=~find_entry.py"') != 1:
        found.append("the helper is no longer named ~find_entry.py, the name the traceback check looks for")
    runs = [ln for ln in stripped if ln.startswith('"%HP_ENTRY_CMD%"')]
    if len(runs) < 1 or not all(ln.endswith('2>> "%LOG%"') for ln in runs):
        found.append("the helper's error output no longer goes to the setup log")
    return found


def script_problems(text):
    found = []
    for row, tag in ROWS.items():
        pairs = len(re.findall(r"id='%s';\s*req='%s';" % (re.escape(row), re.escape(tag)), text))
        if pairs != 3:
            found.append("%s with the tag %r is written at %d call sites, expected 3" % (row, tag, pairs))
    for needle in (
        "function Get-Py37Problems",
        "$launch.Add('set \"HP_FORCE_CONDA_ONLY=1\"')",
        "$launch.Add('call run_setup.bat > ~py37_bootstrap.log 2>&1 < nul')",
        "$_.Name -match '^(HP_|PVW_)'",
        "-Value 'python-3.7'",
        "print('%d.%d' % sys.version_info[:2])",
        "& taskkill.exe /F /T /PID $p.Id",
        "finally {",
    ):
        if needle not in text:
            found.append("the script no longer holds %r" % needle)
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
    if STEP_IF not in block:
        found.append("the step does not run on the conda-full lane alone")
    if "shell: pwsh" not in block:
        found.append("the step does not run under pwsh")
    if "continue-on-error" in block:
        found.append("the step does not gate (continue-on-error)")
    for upload in UPLOADS:
        if sum(1 for ln in lines_of(text) if ln.strip() == upload) != 1:
            found.append("the upload list does not hold %s exactly once" % upload)
    return found


class FixturesOnTheHost(unittest.TestCase):
    def test_the_script_writes_these_files(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for files in FIXTURES.values():
            for name, lines in files.items():
                self.assertEqual(ps_array(text, name), lines, name)

    def test_the_guard_fixture_has_one_clear_entry(self):
        rc, chosen, _err = run_find_entry(FIXTURES["guard"])
        self.assertEqual((rc, chosen), (0, "zz_start.py"))

    def test_the_unparseable_fixture_falls_back_to_the_first_name(self):
        rc, chosen, err = run_find_entry(FIXTURES["unparseable"])
        self.assertEqual((rc, chosen), (3, "a_report.py"))
        self.assertTrue(FALLBACK in err, err)

    def test_the_second_file_of_the_unparseable_fixture_cannot_be_parsed(self):
        with self.assertRaises(SyntaxError):
            compile("\n".join(FIXTURES["unparseable"]["old_py2_tool.py"]) + "\n", "old_py2_tool.py", "exec")


@unittest.skipIf(PWSH is None, "pwsh is not installed here")
class JudgingRunsInPwsh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        guard = {"Console": "Chosen entry: zz_start.py\r\n", "SetupLog": "", "RunOut": "PY37_START_RAN 3.7\r\n",
                 "State": "ok", "ExitCode": 0, "RuntimeTxt": "python-3.7\r\n", "PyVersion": "3.7",
                 "Entry": "zz_start.py", "Marker": "PY37_START_RAN", "FallbackLine": ""}
        report = dict(guard, Console="Chosen entry: a_report.py\r\n", SetupLog=FALLBACK + "\r\n",
                      RunOut="PY37_REPORT_RAN 3.7\r\n", Entry="a_report.py", Marker="PY37_REPORT_RAN",
                      FallbackLine=FALLBACK)

        def run(name, base, **over):
            return case(name, "Get-Py37Problems", **dict(base, **over))

        cases = [
            run("good_guard", guard),
            run("good_unparseable", report),
            run("premise_newer_python", guard, PyVersion="3.10"),
            run("premise_no_python", guard, PyVersion=""),
            run("no_entry", report, Console=NO_ENTRY + "\r\n", RunOut="", SetupLog=""),
            run("wrong_entry", guard, Console="Chosen entry: aaa_notes.py\r\n", RunOut="PY37_NOTES_RAN 3.7\r\n"),
            run("no_chosen_line", guard, Console="nothing\r\n"),
            run("chosen_twice_last_wins", guard, Console="Chosen entry: aaa_notes.py\r\nChosen entry: zz_start.py\r\n"),
            run("ran_under_312", guard, RunOut="PY37_START_RAN 3.12\r\n"),
            run("did_not_run", guard, RunOut=""),
            run("traceback", report, SetupLog=FALLBACK + '\r\n  File "C:\\w\\~find_entry.py", line 101, in _roots\r\n'),
            run("no_fallback_line", report, SetupLog=""),
            run("state_error", guard, State="error"),
            run("exit_one", guard, ExitCode=1),
            run("runtime_rewritten", guard, RuntimeTxt="python-3.7.12\r\n"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cls.out = run_cases(SCRIPT, ["Get-Py37Problems"], cases, tmp)

    def assertNamed(self, name, needle):
        self.assertTrue(any(needle in p for p in self.out[name]), "%s: %s" % (name, self.out[name]))

    def test_the_good_runs_have_no_problem(self):
        self.assertEqual(self.out["good_guard"], [])
        self.assertEqual(self.out["good_unparseable"], [])
        self.assertEqual(self.out["chosen_twice_last_wins"], [])

    def test_each_bad_run_is_red_for_its_own_reason(self):
        for name, needle in (
            ("premise_newer_python", 'is Python "3.10"'),
            ("premise_no_python", 'is Python ""'),
            ("no_entry", "no program was run"),
            ("wrong_entry", "was \"aaa_notes.py\" and not zz_start.py"),
            ("no_chosen_line", "was \"\" and not zz_start.py"),
            ("ran_under_312", "did not run under Python 3.7"),
            ("did_not_run", "did not run under Python 3.7"),
            ("traceback", "failed with a traceback"),
            ("no_fallback_line", "lacks the line"),
            ("state_error", "state error"),
            ("exit_one", "exit code 1"),
            ("runtime_rewritten", "runtime.txt was changed to python-3.7.12"),
        ):
            self.assertNamed(name, needle)


class BatchSide(unittest.TestCase):
    def test_the_lines_the_rows_read_are_live_lines_of_the_batch(self):
        self.assertEqual(batch_problems(BATCH.read_text(encoding="utf-8", errors="replace")), [])

    def test_the_fallback_line_is_the_one_the_helper_writes(self):
        text = FIND_ENTRY.read_text(encoding="utf-8")
        self.assertEqual(text.count('"[BOOT] REQ-002: No clear entry found; selecting %r (alphabetical fallback).\\n"'), 1)


class ScriptSide(unittest.TestCase):
    def test_script_holds_its_rows_and_parts(self):
        self.assertEqual(script_problems(SCRIPT.read_text(encoding="utf-8")), [])

    def test_script_is_crlf_ascii(self):
        raw = SCRIPT.read_bytes()
        self.assertTrue(all(b < 128 for b in raw), "non-ASCII byte in the script")
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""), "a bare LF in a .ps1 file")

    def test_the_step_is_gating_and_uploads_the_scenarios(self):
        self.assertEqual(workflow_problems(WORKFLOW.read_text(encoding="utf-8")), [])

    def test_the_registry_lists_the_rows(self):
        ids = registry_ids(REGISTRY.read_text(encoding="utf-8"))
        for row in ROWS:
            self.assertTrue(row in ids, "%s has no line in a fenced block of %s" % (row, REGISTRY.name))


class SyntheticRulesCanFail(unittest.TestCase):
    def test_a_moved_batch_line_is_caught(self):
        text = BATCH.read_text(encoding="utf-8", errors="replace")
        for old, new, needle in (
            ('call :log "%s"' % NO_ENTRY, "rem moved", "No entry script detected"),
            ('\nfor /f "delims=" %%L in ("%HP_PY%") do echo Interpreter: %%L\n',
             '\nfor /f "delims=" %%L in ("%HP_PY%") do echo Python: %%L\n', "Interpreter"),
            ('set "HP_FIND_ENTRY_NAME=~find_entry.py"', 'set "HP_FIND_ENTRY_NAME=~entry.py"', "~find_entry.py"),
            ('"%HP_ENTRY_CMD%" "%HP_FIND_ENTRY_ABS%" > "%HP_ENTRY_CRUMB%" 2>> "%LOG%"',
             '"%HP_ENTRY_CMD%" "%HP_FIND_ENTRY_ABS%" > "%HP_ENTRY_CRUMB%"', "setup log"),
        ):
            with self.subTest(needle=needle):
                self.assertTrue(any(needle in p for p in batch_problems(mutate(text, old, new))), batch_problems(text))

    def test_each_script_rule_can_fail(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for old, new, needle in (
            ("$launch.Add('set \"HP_FORCE_CONDA_ONLY=1\"')", "", "HP_FORCE_CONDA_ONLY"),
            (" 2>&1 < nul')", " 2>&1')", "< nul"),
            ("-Value 'python-3.7'", "-Value 'python-3.12'", "python-3.7"),
            ("& taskkill.exe /F /T /PID $p.Id", "Stop-Process -Id $p.Id", "taskkill"),
            ("exit 0\n", "exit $LASTEXITCODE\n", "exit 0"),
            ("id='self.entry.py37.guard'; req='REQ-002.11, REQ-004.1'; pass=($guard",
             "id='self.entry.py37.guard'; req='REQ-002.11'; pass=($guard", "3"),
        ):
            with self.subTest(needle=needle):
                self.assertTrue(any(needle in p for p in script_problems(text.replace(old, new))), old)

    def test_each_workflow_rule_can_fail(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(text, SCRIPT_NAME)
        self.assertIsNotNone(block)
        for bad in (block.replace("conda-full' &&", "real' &&"), block.replace("shell: pwsh", "shell: cmd"),
                    block + "\n        continue-on-error: true"):
            self.assertTrue(workflow_problems(mutate(text, block, bad)))
        for upload in UPLOADS:
            self.assertTrue(workflow_problems(text.replace(upload, "tests/~nothing/*")))


if __name__ == "__main__":
    unittest.main()
