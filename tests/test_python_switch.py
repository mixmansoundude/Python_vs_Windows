"""tools/python_switch.py and :python_switch_gate -- README REQ-018.59 to REQ-018.65 and REQ-021.17.

When a hint names a Python version for runtime.txt, the end of the run shows the old and the new file and asks A (change it and
run setup again), S (change it only) or N (nothing, the default). These tests pin the helper and how the batch file uses it.
The real bootstraps are the self.oldpy.switch* rows of tests/selfapps_old_python.ps1.
"""
import ast
import base64
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HELPER = REPO / "tools" / "python_switch.py"
ME = "python-3.%d" % sys.version_info[1]
PUT = "*** Put python-3.%s in the file runtime.txt in the folder of your program, as its only line, and run this batch again. ***\n"


class Helper(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_helper(self, *args, tried=""):
        r = subprocess.run([sys.executable, "-I", str(HELPER)] + list(args), cwd=str(self.dir), capture_output=True, text=True,
                           env=dict(os.environ, HP_PYSW_TRIED=tried))
        self.assertEqual(r.stderr, "")
        return r

    def check(self, text, runtime=None, tried=""):
        (self.dir / "hint.txt").write_text(text, encoding="ascii")
        if runtime is not None:
            (self.dir / "runtime.txt").write_text(runtime, encoding="ascii")
        r = self.run_helper("check", "hint.txt", tried=tried)
        return r.returncode, r.stdout.strip()

    def runtime(self):
        return (self.dir / "runtime.txt").read_bytes()

    def test_the_version_comes_from_the_line_the_two_hints_print(self):
        import importlib.util
        for name in ("old_python", "syntax_age"):
            spec = importlib.util.spec_from_file_location(name + "_pin", REPO / "tools" / (name + ".py"))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for mode in ("uv", "system"):
                with self.subTest(name=name, mode=mode):
                    self.assertEqual(self.check("*** HINT ***\n*** %s ***\n" % mod.pin(9, mode)), (0, "python-3.9"))

    def test_a_hint_without_a_version_gets_no_question(self):
        self.assertEqual(self.check("*** HINT: this looks like Python 2 code. ***\n"), (5, ""))

    def test_a_version_this_start_already_used_is_not_offered_again(self):
        self.assertEqual(self.check(PUT % 9, "python-3.10\n", "python-3.9 python-3.10"), (5, "tried"))
        self.assertEqual(self.check(PUT % 9, "python-3.10\n", "python-3.10 python-3.90"), (0, "python-3.9"))

    def test_a_file_that_already_names_the_version_needs_no_change(self):
        for text in ("python-3.9\n", "3.9.13", "# mine\npython-3.9.2\n"):
            with self.subTest(text=text):
                self.assertEqual(self.check(PUT % 9, text), (5, "same"))
        self.assertEqual(self.check(PUT % 9, "python-3.90\n"), (0, "python-3.9"))

    def test_the_version_is_the_one_detect_python_reads_also_after_a_long_line(self):
        self.assertEqual(self.check(PUT % 10, "# " + "x" * 80 + " python-3.9\npython-3.10\n"), (0, "python-3.10"))

    def test_only_the_hint_line_itself_names_the_version(self):
        text = "*** Your program Put python-3.1 in the file runtime.txt.py stops here ***\n"
        self.assertEqual(self.check(text + PUT % 9), (0, "python-3.9"))

    def show(self, short=False):
        if (self.dir / "log.txt").exists():
            (self.dir / "log.txt").unlink()
        r = self.run_helper("show", "python-3.9", "log.txt")
        self.assertEqual(r.returncode, 0)
        if not short:
            self.assertEqual((self.dir / "log.txt").read_text(encoding="ascii"), r.stdout)
        return r.stdout

    def test_the_old_and_the_new_file_are_shown(self):
        (self.dir / "runtime.txt").write_text("python-3.15.3\n", encoding="ascii")
        self.assertIn("\n".join([
            "What it needs:",
            "  1. Another Python version in %s:" % str(self.dir / "runtime.txt").encode("ascii", "backslashreplace").decode("ascii"),
            "       now:  python-3.15.3",
            "       new:  python-3.9",
            "  2. Setup run again. It sets up Python 3.9 for your program, installs the packages again",
            "     and builds the EXE again, so it needs the internet.", ""]), self.show())
        (self.dir / "~runtime_writeback.txt").write_text("python-3.15.3\n", encoding="ascii")
        self.assertIn("       now:  python-3.15.3  (setup wrote this line itself)\n", self.show())

    def test_no_file_and_a_file_with_more_lines(self):
        self.assertIn("       now:  there is no such file\n", self.show())
        (self.dir / "runtime.txt").write_bytes(b"# keep & 100% \xe9\r\n\r\npython-3.12\r\n" + b"x" * 500 + b"\r\n4\r\n5\r\n6\r\n")
        out = self.show(short=True)
        self.assertIn("       now:  # keep & 100% ?\n             python-3.12\n             " + "x" * 70 + "\n", out)
        self.assertIn("             and 3 more lines\n       new:  python-3.9\n", out)
        # README REQ-018.59: the log keeps the whole old content, since the file is about to be replaced.
        self.assertIn("             " + "x" * 500 + "\n             4\n             5\n             6\n       new:  python-3.9\n",
                      (self.dir / "log.txt").read_text(encoding="ascii"))

    def test_s_writes_the_one_line_and_nothing_else(self):
        (self.dir / "runtime.txt").write_text("python-3.15.3\n", encoding="ascii")
        (self.dir / "~runtime_writeback.txt").write_text("python-3.15.3\n", encoding="ascii")
        self.assertEqual(self.run_helper("S", "python-3.9", "log.txt").returncode, 0)
        self.assertEqual(self.runtime(), b"python-3.9\r\n")
        # The record says that setup wrote the line; now the user chose it, so conda must not drop it.
        self.assertEqual(sorted(os.listdir(str(self.dir))), ["runtime.txt"])

    def test_a_also_records_the_versions_used_so_far(self):
        self.assertEqual(self.run_helper("A", "python-3.9", "log.txt").returncode, 0)
        self.assertEqual((self.dir / "~python_switch.txt").read_text(encoding="ascii").strip(), ME + " python-3.9")
        self.assertEqual(self.run_helper("A", "python-3.8", "log.txt", tried="python-3.9 " + ME).returncode, 0)
        self.assertEqual((self.dir / "~python_switch.txt").read_text(encoding="ascii").strip(), "python-3.9 %s python-3.8" % ME)
        self.assertEqual(self.runtime(), b"python-3.8\r\n")

    def test_a_file_that_cannot_be_written_leaves_no_record(self):
        (self.dir / "runtime.txt").mkdir()
        for mode in "AS":
            self.assertEqual(self.run_helper(mode, "python-3.9", "log.txt").returncode, 1)
            self.assertFalse((self.dir / "~python_switch.txt").exists())

    def test_a_write_that_fails_leaves_the_old_file_whole(self):
        (self.dir / "runtime.txt").write_bytes(b"python-3.15.3\n")
        (self.dir / "~runtime_new.txt").mkdir()
        for mode in "AS":
            self.assertEqual(self.run_helper(mode, "python-3.9", "log.txt").returncode, 1)
            self.assertEqual(self.runtime(), b"python-3.15.3\n")
            self.assertFalse((self.dir / "~python_switch.txt").exists())

    def test_a_record_that_cannot_be_deleted_does_not_hide_the_change(self):
        # run_setup.bat compares it with runtime.txt, so one that is left over is harmless.
        (self.dir / "~runtime_writeback.txt").mkdir()
        self.assertEqual(self.run_helper("A", "python-3.9", "log.txt").returncode, 0)
        self.assertEqual(self.runtime(), b"python-3.9\r\n")
        self.assertTrue((self.dir / "~python_switch.txt").exists())


BAT = (REPO / "run_setup.bat").read_bytes().decode("ascii").replace("\r\n", "\n")


def block(start, end):
    a = BAT.index("\n%s\n" % start)
    return BAT[a:BAT.index("\n%s\n" % end, a + 1)]


class Batch(unittest.TestCase):
    def test_payload_matches_its_source(self):
        m = re.search(r'set "HP_PYTHON_SWITCH=([A-Za-z0-9+/=]+)"', BAT)
        self.assertIsNotNone(m, "HP_PYTHON_SWITCH payload not found in run_setup.bat")
        self.assertEqual(base64.b64decode(m.group(1)), HELPER.read_bytes())
        self.assertLessEqual(len(m.group(0)), 8191)
        ast.parse(HELPER.read_text(encoding="ascii"), feature_version=(3, 7))

    def test_the_syntax_is_checked_before_any_package_is_installed(self):
        at = BAT.index("\ncall :syntax_age_early\n")
        self.assertLess(BAT.index('call :determine_entry "%HP_ENTRY_FILE_ARG%"'), at)
        for later in ("call :pvw_known_idempotent_run", "call :dep_merge_inputs\n", "pip install -q --disable-pip-version-check pipreqs"):
            self.assertLess(at, BAT.index(later))

    def test_automated_runs_are_never_asked_and_nothing_is_the_default(self):
        gate = block(":python_switch_gate", ":write_runtime_txt")
        self.assertIn("\n".join([
            "if defined HP_TEST_PYSWITCH_ANSWER goto :ps_override",
            "if defined HP_CI_LANE goto :ps_auto", "if defined HP_NONINTERACTIVE goto :ps_auto"]), gate)
        resolve = gate[gate.index("\n:ps_resolve\n"):gate.index("\n:ps_file\n")]
        self.assertTrue(resolve.rstrip().endswith("goto :ps_cleanup"))
        self.assertIn("nothing was changed", resolve)
        # Item 147: the pending keys go before the screen, so a key pressed once the question shows is kept
        lines = gate.splitlines()
        show = next(i for i, ln in enumerate(lines) if ln.startswith('"%HP_PY%" -I "~python_switch.py" show '))
        self.assertIn("[Console]::KeyAvailable", lines[show - 1])
        self.assertEqual(sum("[Console]::KeyAvailable" in ln for ln in lines), 1)
        for ln in gate.splitlines():
            if ln.startswith('"%HP_PY%"'):
                self.assertTrue(ln.startswith('"%HP_PY%" -I '), ln)

    def test_the_new_start_drops_this_runs_values_and_is_not_a_call(self):
        lines = BAT[BAT.index("\n:python_switch_again\n"):].splitlines()
        line = next(ln for ln in lines if ln.startswith("endlocal"))
        self.assertEqual(line, 'endlocal & cd /d "%~dp0" && "%~f0" "%HP_ENTRY%"%HP_APP_ARGS%')

    def test_the_question_comes_after_the_records_of_the_run_and_before_the_key_press(self):
        end = block(":success", ":provider_memory_read")
        order = ["call :write_fast_hash", "call :dep_merge_snapshot", "call :release_lock", "call :python_switch_gate",
                 "goto :python_switch_again", "pause"]
        at = [end.index(x) for x in order]
        self.assertEqual(at, sorted(at))

    def test_the_list_of_versions_used_is_read_once_and_deleted(self):
        i = BAT.index('set "HP_PYSW_TRIED="')
        self.assertLess(BAT.index("\ncall :acquire_lock\n"), i)
        part = BAT[i:i + 700]
        self.assertIn("findstr /r /x", part)
        self.assertIn('del "~python_switch.txt"', part)

    def test_overrides_that_decide_the_python_get_no_question(self):
        sub = block(":python_switch_target", ":python_switch_gate")
        for name in ("PVW_TARGET_PY", "PVW_PYTHON_EXE", "PVW_WORKSPACE"):
            self.assertIn("if defined %s exit /b 0" % name, sub)

    def test_an_empty_answer_of_the_helper_never_reaches_the_line_that_cuts_it(self):
        # With HP_PYSW_SAID empty that line is a syntax error, which ends the whole run: every Python 2 program did.
        sub = block(":python_switch_target", ":python_switch_gate").splitlines()
        cut = next(i for i, ln in enumerate(sub) if ln.startswith('if "%HP_PYSW_SAID:~0,7%"'))
        self.assertEqual(sub[cut - 1], "if not defined HP_PYSW_SAID exit /b 0")


if __name__ == "__main__":
    unittest.main()
