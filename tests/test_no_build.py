"""tools/no_build.py and :no_build_hint -- README REQ-018.80 to REQ-018.83.

A package that uv could not install has no ready-made build for the Python in use, but one for an older Python. The hint names both, and
the question of REQ-018.60 offers the switch. uv is a stand-in here; the real one runs in self.oldpy.no_build of
tests/selfapps_old_python.ps1.
"""
import ast
import base64
import importlib.util
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HELPER = REPO / "tools" / "no_build.py"
ME = sys.version_info[1]
MISSING = "Traceback (most recent call last):\n  File \"app.py\", line 1, in <module>\nModuleNotFoundError: No module named '%s'\n"
# The first lines of uv 0.14 (seen with pgzero and tensorflow on Python 3.15), and the box form of uv 0.11.
BUILD = "Resolved 3 packages in 232ms\n   Building pygame==2.6.1\nerror: Failed to build `pygame==2.6.1`\n  cause: The build backend returned an error\n"
BOX = "  \u00d7 Failed to build `pygame==2.6.1`\n  \u251c\u2500\u25b6 The build backend returned an error\n"
WHEELS = ("error: No solution found when resolving dependencies\n  cause: Because tensorflow==2.20.0 has no wheels with a matching Python ABI tag "
          "(e.g., `cp315`)\n\nhint: You require CPython 3.15 (`cp315`), but we only found wheels for `tensorflow` (v2.20.0) with the following "
          "Python ABI tags: `cp39`, `cp310`\n")


def load():
    spec = importlib.util.spec_from_file_location("no_build_t", HELPER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Hint(unittest.TestCase):
    def hint(self, said=BUILD, err=MISSING % "pygame", builds=(ME - 2, ME - 3), code="import pygame\n", have=(), broken=(), without=(), me=ME):
        self.asked = []

        def run(cmd, **kw):
            self.assertLess(0, kw["timeout"])
            self.assertEqual(cmd[:3], ["uv.exe", "pip", "compile"])
            self.assertEqual(cmd[-1], "requirements.txt")
            minor = int(cmd[cmd.index("--python-version") + 1][2:])
            name = cmd[cmd.index("--only-binary") + 1]
            self.asked.append((name, minor))
            # uv ends with 1 when nothing fits and with 2 when it could not find out. It prints the packages it chose.
            chosen = b"numpy==2.4.0\n" + (b"" if minor in without else name.encode() + b"==2.6.1\n")
            return types.SimpleNamespace(returncode=2 if minor in broken else 0 if minor in builds else 1, stdout=chosen)

        mod = load()
        mod.ME = me
        mod.subprocess = types.SimpleNamespace(run=run, DEVNULL=None, PIPE=None)
        mod.installed = lambda name: name in have
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(tmp.name)
        shutil.copy(str(REPO / "tools" / "old_python.py"), "~old_python.py")
        for name, text in (("~uv_install.txt", said), ("err.txt", err or ""), ("app.py", code)):
            Path(name).write_text(text, encoding="utf-8")
        out = mod.hint("app.py", "uv", "err.txt" if err else "-", "uv.exe")
        os.chdir(here)
        return "\n".join(out)

    def test_the_newest_python_with_a_build_is_named(self):
        for said in (BUILD, BOX):
            with self.subTest(said=said[:20]):
                self.assertEqual(self.hint(said), "\n".join([
                    "HINT: setup could not install pygame: there is no ready-made pygame for Python 3.%d." % ME,
                    "The newest Python that has one is Python 3.%d." % (ME - 2),
                    "Put python-3.%d in the file runtime.txt in the folder of your program, as its only line, and run this batch again." % (ME - 2)]))
        self.assertEqual(self.asked, [("pygame", ME), ("pygame", ME - 1), ("pygame", ME - 2)])

    def test_a_package_without_source_code(self):
        self.assertIn("no ready-made tensorflow", self.hint(WHEELS, MISSING % "tensorflow"))

    def test_the_package_can_be_one_that_another_package_needs(self):
        self.assertIn("no ready-made pygame", self.hint(err=MISSING % "pgzrun"))

    def test_a_program_that_asks_for_the_package_itself(self):
        self.assertIn("no ready-made pygame", self.hint(err="Please install PyGame first.\n"))

    def test_silent_when_the_repair_installed_another_version(self):
        self.assertEqual(self.hint(have=("pygame",)), "")
        self.assertEqual(self.asked, [])

    def test_silent_when_the_run_stopped_for_another_reason(self):
        self.assertEqual(self.hint(err="ZeroDivisionError: division by zero\n"), "")
        self.assertEqual(self.asked, [])

    def test_silent_when_the_install_failed_for_another_reason(self):
        self.assertEqual(self.hint("error: Failed to fetch: `https://pypi.org/simple/pygame/`\n"), "")
        self.assertEqual(self.hint(builds=(ME, ME - 1)), "")
        self.assertEqual(self.asked, [("pygame", ME)])

    def test_silent_when_no_python_has_a_build(self):
        self.assertEqual(self.hint(builds=()), "")
        self.assertEqual(self.asked[-1], ("pygame", 8))

    def test_never_a_python_too_old_for_the_program(self):
        code = "import pygame\nx = 1\nmatch x:\n    case 1:\n        pass\n"
        self.assertEqual(self.hint(builds=(9,), code=code), "")
        self.assertEqual(self.asked[-1], ("pygame", 10))

    def test_never_a_python_without_a_module_the_program_uses(self):
        for code in ("import annotationlib\n", "import compression.zstd\n", "from string import templatelib\n", "from concurrent import interpreters\n"):
            with self.subTest(code=code):
                self.assertEqual(self.hint(code=code + "import pygame\n", me=15, builds=(13, 12)), "")
                self.assertIn("is Python 3.14.", self.hint(code=code + "import pygame\n", me=15, builds=(14, 13)))

    def test_undecided_when_uv_could_not_find_out(self):
        for broken in (ME, ME - 1):
            with self.subTest(broken=broken), self.assertRaises(Exception):
                self.hint(broken=(broken,))

    def test_a_python_for_which_the_list_leaves_the_package_out_does_not_count(self):
        # pygame ; python_version >= "3.x"
        self.assertIn("is Python 3.%d." % (ME - 2), self.hint(builds=(ME - 1, ME - 2), without=(ME - 1,)))

    def test_before_a_run_there_is_no_error_output_to_look_at(self):
        self.assertIn("no ready-made pygame", self.hint(err=None))

    def test_a_real_package_check(self):
        mod = load()
        self.assertFalse(mod.installed("no-such-package-pvw"))


BAT = (REPO / "run_setup.bat").read_bytes().decode("ascii").replace("\r\n", "\n")


def block(start, end):
    a = BAT.index("\n%s\n" % start)
    return BAT[a:BAT.index("\n%s\n" % end, a + 1)]


class Batch(unittest.TestCase):
    def test_payload_matches_its_source(self):
        m = re.search(r'set "HP_NO_BUILD_PY=([A-Za-z0-9+/=]+)"', BAT)
        self.assertIsNotNone(m, "HP_NO_BUILD_PY payload not found in run_setup.bat")
        self.assertEqual(base64.b64decode(m.group(1)), HELPER.read_bytes())
        self.assertLessEqual(len(m.group(0)), 8191)
        ast.parse(HELPER.read_text(encoding="ascii"), feature_version=(3, 8))

    def test_it_runs_when_the_table_of_old_names_says_nothing_and_before_that_helper_is_deleted(self):
        hint = block(":old_python_hint", ":scan_runtime_missing_module")
        call = hint.index('\nif not defined HP_OLDPY_FOUND call :no_build_hint "%~1"\n')
        self.assertLess(hint.index('set "HP_OLDPY_FOUND=1"'), call)
        self.assertLess(call, hint.index('\ndel "~old_python.py"'))
        self.assertIn('\nset "HP_NO_BUILD="\n', hint[:call])

    def test_only_after_a_failed_install_by_uv(self):
        hint = block(":no_build_hint", ":scan_runtime_missing_module")
        ask = hint.index(chr(34) + "~no_build.py" + chr(34) + " HP_NO_BUILD_PY")
        for gate in ('if /I not "%HP_ENV_MODE%"=="uv" exit /b 0', "if not defined HP_UV_DEP_FAIL exit /b 0",
                     'if not exist "~uv_install.txt" exit /b 0'):
            self.assertLess(hint.index(gate), ask)

    def test_the_advice_to_add_the_module_is_left_out(self):
        scan = block(":scan_runtime_missing_module", ":report_runtime_missing_module")
        leave = scan.index("\nif defined HP_NO_BUILD if not defined HP_RTI_VERIFYING exit /b 0\n")
        self.assertLess(scan.index('call :old_python_hint "%~2"\n'), leave)
        self.assertLess(leave, scan.index("~runtime_missing_modules.txt"))

    def test_a_hint_from_the_whole_output_of_a_run_is_not_lost_to_its_error_output(self):
        # A failed EXE is read twice: first all it printed, then only its error output, which can be empty.
        hints = block(":exe_smokerun_hints", ":old_python_hint")
        self.assertIn('\ncall :old_python_hint "%HP_HINT_FILE%"\nset "HP_OLDPY_THIS_RUN=%HP_OLDPY_FOUND%"\n', hints)
        scan = block(":scan_runtime_missing_module", ":report_runtime_missing_module")
        self.assertIn('\nif not defined HP_OLDPY_THIS_RUN call :old_python_hint "%~2"\nset "HP_OLDPY_THIS_RUN="\n', scan)

    def test_the_next_provider_is_not_offered(self):
        detect = block(":warnfix_cascade_detect", ":pep723_writeback")
        self.assertLess(detect.index("\nif defined HP_CASCADE_CANDIDATE call :no_build_cascade\n"), detect.index("call :cascade_consent_gate"))
        early = block(":no_build_cascade", ":scan_runtime_missing_module")
        self.assertIn('\ncall :no_build_hint "-"\n', early)
        self.assertLess(early.index("if not defined HP_NO_BUILD exit /b 0"), early.index('set "HP_CASCADE_CANDIDATE="'))


if __name__ == "__main__":
    unittest.main()
