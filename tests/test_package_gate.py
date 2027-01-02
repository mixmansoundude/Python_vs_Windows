"""Tests for tools/package_gate.py and :package_gate -- README REQ-021.8 to REQ-021.14 and REQ-016.20.

An entry file with a module-level dot import belongs to a package and can never start from its own folder. The
screen says why, shows the steps that start it from the folder above, and asks A (do them), S (starter file only)
or N (nothing, the default). These tests pin the screen, what A and S write and never replace, and how the batch
file uses the helper. What Windows does with it is checked by tests/selfapps_preflight.ps1 (self.preflight.package*).
"""
import ast
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GATE = REPO / "tools" / "package_gate.py"
CHECK = REPO / "tools" / "preflight_check.py"
BAT = (REPO / "run_setup.bat").read_text(encoding="ascii")
MAIN = "from .__about__ import __version__\n\ndef main():\n    print('OK', __version__)\n\nif __name__ == '__main__':\n    main()\n"


class Screen(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.above = Path(tmp.name) / "src"
        self.pkg = self.package("markitdown")
        self.starter = self.above / "run_markitdown.py"
        self.copy = self.above / "run_setup.bat"

    def package(self, name):
        pkg = self.above / name
        pkg.mkdir(parents=True)
        for file, text in (("__init__.py", ""), ("__about__.py", "__version__ = '1'\n"), ("__main__.py", MAIN),
                           ("run_setup.bat", "@echo off\r\n")):
            (pkg / file).write_text(text, encoding="ascii", newline="")
        return pkg

    def gate(self, mode, pkg=None, change=None, first=""):
        pkg = pkg or self.pkg
        facts = subprocess.run([sys.executable, str(CHECK), "--package", str(pkg / "__main__.py")],
                               capture_output=True, text=True)
        self.assertEqual(facts.returncode, 2, facts.stderr)
        text = facts.stdout
        if change:
            text = json.dumps(dict(json.loads(text), **change))
        (pkg / "~package_facts.json").write_text(text, encoding="ascii")
        # first: Python that runs inside the helper's process before it, to stand in for another program's timing.
        code = first + "\nimport runpy, sys; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
        r = subprocess.run([sys.executable] + (["-c", code] if first else []) +
                           [str(GATE), mode, "~package_facts.json", str(pkg / "run_setup.bat"), "~setup.log"],
                           capture_output=True, text=True, cwd=str(pkg))
        self.assertEqual(r.stderr, "")
        return r

    def test_screen_says_why_and_lists_the_three_steps(self):
        r = self.gate("show")
        self.assertEqual(r.returncode, 0)
        where = str(self.above)
        self.assertIn("\n".join([
            '  __main__.py is part of the "markitdown" package. Line 1 is:',
            "      from .__about__ import __version__"]), r.stdout)
        self.assertIn("\n".join([
            "  1. A small starter file, %s," % self.starter,
            "     with these lines:",
            "         from markitdown.__main__ import main",
            "         main()",
            "  2. A copy of run_setup.bat next to it, in %s" % where,
            "  3. Setup run from there: run_setup.bat run_markitdown.py"]), r.stdout)
        self.assertIn('"python -m markitdown" also works', r.stdout)
        self.assertIn("an EXE can't be built from it", r.stdout)
        self.assertNotIn("It also holds", r.stdout)
        self.assertNotIn("does not read", r.stdout)
        self.assertEqual((self.pkg / "~setup.log").read_text(encoding="ascii"), r.stdout)
        self.assertEqual(sorted(os.listdir(where)), ["markitdown"])

    def test_other_programs_above_are_named_and_noise_is_not(self):
        for name in ("old_project/deep", "photos", "venv", ".git", "dist"):
            (self.above / name).mkdir(parents=True)
        for name in ("old_project/deep/a.py", "test.py", "notes.txt", "photos/a.jpg", "venv/b.py", ".git/c.py", "dist/d.py", "~x.py"):
            (self.above / name).write_text("", encoding="ascii")
        self.assertIn("  It also holds: old_project, test.py\n  Setup may install packages for those too.\n", self.gate("show").stdout)
        for n in range(4):
            (self.above / ("z%d.py" % n)).write_text("", encoding="ascii")
        self.assertIn("It also holds: old_project, test.py, z0.py, z1.py, and 2 more\n", self.gate("show").stdout)

    def test_a_package_list_setup_would_not_read_is_named(self):
        # markitdown keeps its pyproject.toml one folder above src, and setup in src would guess from the imports.
        project = self.above.parent / "pyproject.toml"
        project.write_text("[project]\n", encoding="ascii")
        self.assertIn("  It does not read %s\n" % project, self.gate("show").stdout)
        mine = self.pkg / "requirements.txt"
        mine.write_text("x\n", encoding="ascii")
        self.assertIn("  It does not read %s\n" % mine, self.gate("show").stdout)
        (self.above / "requirements.txt").write_text("x\n", encoding="ascii")
        self.assertNotIn("It does not read", self.gate("show").stdout)

    def test_s_writes_exactly_the_lines_shown_and_nothing_else(self):
        self.assertEqual(self.gate("S").returncode, 0)
        self.assertEqual(self.starter.read_bytes(), b"from markitdown.__main__ import main\r\nmain()\r\n")
        self.assertEqual(sorted(os.listdir(str(self.above))), ["markitdown", "run_markitdown.py"])
        ran = subprocess.run([sys.executable, str(self.starter)], capture_output=True, text=True)
        self.assertEqual(ran.stdout, "OK 1\n", ran.stderr)

    def test_a_also_copies_the_batch_file(self):
        self.assertEqual(self.gate("A").returncode, 0)
        self.assertTrue(self.starter.is_file())
        self.assertEqual(self.copy.read_bytes(), (self.pkg / "run_setup.bat").read_bytes())
        # A second start in the package folder finds both and can go on with A.
        r = self.gate("show")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.count("     It is there already."), 2)
        self.assertEqual(self.gate("A").returncode, 0)

    def test_another_starter_file_is_never_replaced(self):
        self.starter.write_text("print('mine')\n", encoding="ascii")
        r = self.gate("show")
        self.assertEqual(r.returncode, 5)
        self.assertIn("A different file of that name is there, and setup does not replace it.", r.stdout)

    def test_another_batch_file_leaves_only_s(self):
        self.copy.write_text("mine", encoding="ascii")
        r = self.gate("show")
        self.assertEqual(r.returncode, 4)
        self.assertIn("A different one is there.", r.stdout)
        self.assertEqual(self.gate("S").returncode, 0)
        self.assertEqual(self.copy.read_text(encoding="ascii"), "mine")

    def test_a_name_to_change_first_becomes_step_1_and_asks_nothing(self):
        r = self.gate("show", self.package("my-app"))
        self.assertEqual(r.returncode, 5)
        self.assertIn('  1. Rename the folder "my-app" to "my_app".', r.stdout)
        self.assertIn("  4. Setup run from there: run_setup.bat run_my_app.py", r.stdout)

    def test_the_top_folder_of_a_drive_is_not_used(self):
        r = self.gate("show", change={"above": os.path.abspath(os.sep)})
        self.assertEqual(r.returncode, 5)
        self.assertIn('  1. Move the "markitdown" folder into a new folder.', r.stdout)
        self.assertIn("run_markitdown.py in that new folder", r.stdout)

    def test_a_failed_write_leaves_nothing_behind(self):
        r = self.gate("S", change={"above": str(self.above / "nope")})
        self.assertEqual(r.returncode, 1)
        self.assertIn("Nothing was changed there.", r.stdout)
        # A starter that was written before the copy failed goes away again.
        full = ("import builtins\nreal = open\ndef fake(p, m='r', *a, **k):\n"
                "    if 'b' in m and 'r' not in m and str(p) == %r:\n        raise OSError(28, 'No space left on device')\n"
                "    return real(p, m, *a, **k)\nbuiltins.open = fake" % str(self.copy))
        r = self.gate("A", first=full)
        self.assertEqual(r.returncode, 1)
        self.assertIn("(No space left on device). Nothing was changed there.", r.stdout)
        self.assertEqual(sorted(os.listdir(str(self.above))), ["markitdown"])

    def test_a_file_that_differs_now_stops_a_and_s(self):
        # The question can stay open for a long time, so what the screen found is looked at again.
        self.starter.write_text("print('mine')\n", encoding="ascii")
        for mode in "AS":
            r = self.gate(mode)
            self.assertEqual(r.returncode, 1, mode)
            self.assertIn("Nothing was changed there.", r.stdout)
        self.starter.unlink()
        self.copy.write_text("mine", encoding="ascii")
        self.assertEqual(self.gate("A").returncode, 1)
        self.assertEqual(self.copy.read_text(encoding="ascii"), "mine")
        self.assertEqual(sorted(os.listdir(str(self.above))), ["markitdown", "run_setup.bat"])

    def test_a_file_created_during_the_write_is_kept(self):
        # Setup in a sibling package can write the same two files; its lock covers its own folder only.
        for mine in (self.copy, self.starter):
            mine.write_text("mine", encoding="ascii")
            late = "import os\nreal = os.path.lexists\nos.path.lexists = lambda p: str(p) != %r and real(p)" % str(mine)
            r = self.gate("A", first=late)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertEqual(mine.read_text(encoding="ascii"), "mine")
            self.assertEqual(sorted(os.listdir(str(self.above))), ["markitdown", mine.name])
            mine.unlink()

    def test_a_starter_that_differs_only_in_indentation_is_another_file(self):
        pkg = self.package("tool")
        (pkg / "__main__.py").write_text("from .__about__ import __version__\nprint('OK')\n", encoding="ascii")
        starter = self.above / "run_tool.py"
        shown = "import runpy\ndef _pvw_bundle(): import tool.__main__ as _pvw_main\n"
        run = 'runpy.run_module("tool.__main__", run_name="__main__", alter_sys=True)\n'
        # Typed by hand: other line ends, a blank line and a space at a line's end still give the same program.
        starter.write_text(shown.replace("\n", " \n\n", 1) + run + "\n", encoding="ascii")
        self.assertIn("It is there already.", self.gate("show", pkg).stdout)
        starter.write_text(shown.replace("(): ", "():\n    ") + "    " + run, encoding="ascii")
        self.assertEqual(self.gate("show", pkg).returncode, 5)

    def test_a_starter_that_differs_only_in_comments_is_the_same_file(self):
        pkg = self.package("tool")
        (pkg / "__main__.py").write_text("from .__about__ import __version__\nprint('OK')\n", encoding="ascii")
        starter = self.above / "run_tool.py"
        bundle = "def _pvw_bundle(): import tool.__main__ as _pvw_main"
        run = 'runpy.run_module("tool.__main__", run_name="__main__", alter_sys=True)\n'
        # As shown now, and with other comments or none of them.
        for text in ("import runpy\n" + bundle + "  # never called; puts the package in the EXE\n" + run,
                     "# mine\nimport runpy\n\n" + bundle + "\n" + run + "# end\n"):
            starter.write_text(text, encoding="ascii")
            self.assertIn("It is there already.", self.gate("show", pkg).stdout, text)
        # A changed line is another file, whatever its comment says.
        starter.write_text("import runpy\n" + bundle + "\n" + run.replace("True", "False  # True"), encoding="ascii")
        self.assertEqual(self.gate("show", pkg).returncode, 5)

    def test_a_folder_with_the_name_of_a_file_is_a_different_file(self):
        self.copy.mkdir()
        self.assertEqual(self.gate("show").returncode, 4)
        self.starter.mkdir()
        self.assertEqual(self.gate("show").returncode, 5)

    def test_a_package_list_inside_the_entry_file_is_named(self):
        # PEP 723: the new run reads the starter file, so it never sees a list in the package's own file.
        self.assertNotIn("# /// script", self.gate("show").stdout)
        (self.pkg / "__main__.py").write_text("# /// script\n# dependencies = ['x']\n# ///\n" + MAIN, encoding="ascii")
        self.assertIn("  It does not read the # /// script list in __main__.py\n"
                      "  To use that list, copy it into run_markitdown.py before setup runs.\n", self.gate("show").stdout)

    def test_the_screen_says_that_setup_writes_requirements_txt(self):
        self.assertIn("writes or updates requirements.txt", " ".join(self.gate("show").stdout.split()))

    def test_a_name_with_accented_letters_gets_its_own_reason(self):
        # Python imports such a name, so the screen must not say it cannot.
        pkg = self.package("caf" + chr(0xE9))
        self.assertEqual(self.gate("show", pkg).returncode, 5)
        log = (pkg / "~setup.log").read_text(encoding="ascii")
        self.assertIn('  1. Rename the folder "caf\\xe9" to "caf_".\n'
                      "     Accented letters can break later steps like the EXE build.\n", log)
        self.assertNotIn("A name that Python can import", log)

    def test_another_unfit_name_keeps_the_reason_about_python(self):
        for name in ("my-app", "my-caf" + chr(0xE9)):
            pkg = self.package(name)
            self.assertEqual(self.gate("show", pkg).returncode, 5)
            log = (pkg / "~setup.log").read_text(encoding="ascii")
            self.assertIn("A name that Python can import\n", log, name)
            self.assertNotIn("Accented letters", log, name)

    def test_a_name_outside_ascii_reaches_the_log_as_ascii(self):
        other = self.above / "caf\u00e9.py"
        other.write_text("", encoding="ascii")
        self.assertEqual(self.gate("show").returncode, 0)
        self.assertIn("caf\\xe9.py", (self.pkg / "~setup.log").read_text(encoding="ascii"))


def block(start, end):
    a = BAT.index("\n%s\n" % start)
    return BAT[a:BAT.index("\n%s\n" % end, a)]


class BatchCallSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = block(":package_gate", ":compute_collect_flags")

    def test_it_runs_before_any_package_is_installed(self):
        at = BAT.index("\ncall :package_gate\n")
        self.assertLess(BAT.index('call :determine_entry "%HP_ENTRY_FILE_ARG%"'), at)
        for later in ("call :pvw_known_idempotent_run", "call :dep_merge_inputs\n", "pip install -q --disable-pip-version-check pipreqs"):
            self.assertLess(at, BAT.index(later))
        self.assertEqual(BAT.count("call :package_gate\n"), 1)

    def test_automated_runs_are_never_asked_and_nothing_is_the_default(self):
        order = ["if defined HP_TEST_PACKAGE_ANSWER goto :pg_gate_override",
                 "if defined HP_TEST_FORCE_INTERACTIVE_PACKAGE goto :pg_gate_interactive",
                 "if defined HP_CI_LANE goto :pg_gate_auto", "if defined HP_NONINTERACTIVE goto :pg_gate_auto"]
        self.assertIn("\n".join(order), self.gate)
        resolve = self.gate[self.gate.index("\n:pg_gate_resolve\n"):self.gate.index("\n:pg_starter\n")]
        self.assertTrue(resolve.rstrip().endswith("goto :pg_stopped"))
        # REQ-021.13: the whole answer counts, so "Anything" is not A. The Windows test runs these lines
        # (self.preflight.package.starter); A counts only when the screen offered it.
        self.assertNotIn(":~0,1%", resolve)
        s, only, a = [resolve.index(x) for x in (
            'findstr /x /i /r /c:"HP_PKG_RAW= *S *" >nul && goto :pg_starter',
            'if not "%HP_PKG_RC%"=="0" goto :pg_nothing',
            'findstr /x /i /r /c:"HP_PKG_RAW= *A *" >nul && goto :pg_all')]
        self.assertTrue(s < only < a)

    def test_pending_keys_are_discarded_before_the_question(self):
        flush, first, second = self.gate[self.gate.index("[Console]::KeyAvailable"):].splitlines()[:3]
        self.assertIn('set /p "HP_PKG_RAW=  Your choice, A or S or N [N]: "', first)
        self.assertIn('set /p "HP_PKG_RAW=  Your choice, S or N [N]: "', second)

    def test_the_new_start_drops_this_runs_values_and_is_not_a_call(self):
        after = BAT[BAT.index("\n:package_gate_above\n"):BAT.index("\n:package_gate_done\n")]
        line = next(ln for ln in after.splitlines() if ln.startswith("endlocal"))
        self.assertEqual(line, 'endlocal & cd /d "%~dp0%HP_PKG_UP%" && ".\\run_setup.bat" "%HP_PKG_RUN%"%HP_APP_ARGS%')

    def test_helpers_run_isolated(self):
        for ln in self.gate.splitlines():
            if ln.startswith('"%HP_PY%"'):
                self.assertTrue(ln.startswith('"%HP_PY%" -I '), ln)

    def test_a_check_that_cannot_run_never_stops_the_run(self):
        # REQ-021.4: HP_PKG_NEXT is what stops the run, and the undecided branch is reached before it is set.
        self.assertNotIn("HP_PKG_NEXT", self.gate[self.gate.index("\n:pg_undecided\n"):])
        for ln in self.gate[:self.gate.index('set "HP_PKG_NEXT=stop"')].splitlines():
            self.assertNotIn("pg_stopped", ln)

    def test_a_screen_that_cannot_be_shown_still_stops_the_run(self):
        # The entry is known to belong to a package by then, so going on would only install packages and then fail.
        known = self.gate[self.gate.index('if not "%HP_PKG_RC%"=="2" goto :pg_cleanup'):self.gate.index("\n:pg_undecided\n")]
        self.assertNotIn("goto :pg_undecided", known)
        self.assertIn('if not exist "~package_gate.py" goto :pg_no_screen', known)
        self.assertIn('if not "%HP_PKG_RC%"=="5" goto :pg_no_screen', known)
        told = known[known.index("\n:pg_no_screen\n"):]
        self.assertIn('set "HP_PKG_NEXT=stop"', told)
        self.assertIn("goto :pg_stopped", told)


class PayloadSync(unittest.TestCase):
    def test_embedded_base64_matches_source(self):
        m = re.search(r'set "HP_PACKAGE_GATE=([A-Za-z0-9+/=]+)"', BAT)
        self.assertIsNotNone(m, "HP_PACKAGE_GATE payload not found in run_setup.bat")
        self.assertEqual(base64.b64decode(m.group(1)).decode("ascii"), GATE.read_text(encoding="ascii"),
                         "run: python tools/sync_payload.py HP_PACKAGE_GATE tools/package_gate.py")
        self.assertLessEqual(len(m.group(0)), 8191)

    def test_parses_as_python_39_grammar(self):
        ast.parse(GATE.read_text(encoding="ascii"), feature_version=(3, 9))


class OptionsNote(unittest.TestCase):
    """README REQ-016.20: a run of a starter file ends with how to see and pass the package's options."""

    def test_both_briefings_print_it(self):
        self.assertIn("\n:pfb_runapp_noninterp\ncall :pfb_package_help\n", BAT)
        self.assertIn("\ncall :pfb_package_help\n", block(":noexe_runapp", ":print_fastpath_ambiguous_note"))

    def test_only_a_starter_name_next_to_its_folder_counts(self):
        body = block(":pfb_package_help", ":print_no_exe_briefing")
        # A dragged file arrives with its full path, so its name alone is compared.
        self.assertIn('for %%E in ("%HP_ENTRY%") do set "HP_PH_NAME=%%~nxE"', body)
        self.assertIn(r'findstr /x /r /c:"HP_PH_NAME=run_[A-Za-z_][A-Za-z0-9_]*\.py" >nul 2>&1 || exit /b 0', body)
        self.assertIn('if not exist "%HP_PH_NAME:~4,-3%\\" exit /b 0', body)
        self.assertIn("run_setup.bat \"%HP_PH_NAME%\" --help", body)

    def check_script(self):
        body = block(":pfb_package_help", ":print_no_exe_briefing")
        lines = [x for x in body.split("\n") if x.startswith('"%HP_PY%" -I -c "')]
        self.assertEqual(len(lines), 1, "the note must ask the interpreter whether the entry file imports the folder")
        m = re.fullmatch(r'"%HP_PY%" -I -c "([^"%!^]*)" "%HP_ENTRY%" "%HP_PH_NAME:~4,-3%" >nul 2>&1 \|\| exit /b 0', lines[0])
        self.assertIsNotNone(m, lines[0])
        # It runs after the name and folder tests, and before anything is printed.
        self.assertLess(body.index('if not exist "%HP_PH_NAME:~4,-3%\\" exit /b 0'), body.index(lines[0]))
        self.assertLess(body.index(lines[0]), body.index("\necho."))
        return m.group(1)

    def imports(self, text, name="mypkg"):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / ("run_%s.py" % name)
            entry.write_text(text, encoding="utf-8")
            ran = subprocess.run([sys.executable, "-I", "-c", self.check_script(), str(entry), name],
                                 capture_output=True, text=True, cwd=tmp)
            return ran.returncode == 0

    def test_every_starter_shape_counts(self):
        # The starters of REQ-021.8, REQ-002.29 and REQ-002.31, and a file a person would write.
        for text in ("from mypkg.__main__ import main\nmain()\n",
                     "from mypkg import run as _pvw_entry\n_pvw_entry()\n",
                     "import runpy\ndef _pvw_bundle(): import mypkg.__main__ as _pvw_main\n"
                     'runpy.run_module("mypkg", run_name="__main__", alter_sys=True)\n',
                     "# made\nimport runpy\n\n\ndef _pvw_bundle():\n    import mypkg.__main__ as _pvw_main\n",
                     "import os, mypkg\nmypkg.go()\n",
                     "\ufefffrom mypkg.cli import main\n"):
            self.assertTrue(self.imports(text), text)

    def test_a_folder_the_file_does_not_import_does_not_count(self):
        # run_report.py beside a folder report that only holds data is not a package (PR #605 review).
        for text in ("print('report')\n", "# import mypkg\n", "s = 'from mypkg import x'\n",
                     "import mypkgs\n", "from mypkgs import x\n", "from . import mypkg\n",
                     "from .mypkg import x\n", "from other import mypkg\n", "import other.mypkg\n"):
            self.assertFalse(self.imports(text), text)


if __name__ == "__main__":
    unittest.main()
