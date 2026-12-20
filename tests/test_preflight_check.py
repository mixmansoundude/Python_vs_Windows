"""Tests for tools/preflight_check.py -- the REQ-021 static syntax check (CLAUDE.md Item 83).

The old pre-flight ran `python -m py_compile`, which writes a .pyc into __pycache__. It exited 1 for
a valid program when it could not write there (a read-only or file-shaped __pycache__), and the
bootstrapper reported a syntax error that was not there (REQ-021.4); when it could write it left the
.pyc behind (REQ-021.5). The helper compiles in memory instead, so these tests pin: the exit codes,
that nothing is written next to the entry, that an unwritable __pycache__ changes nothing, that the
message still carries the interpreter's own wording, the embedded-helper Python 3.9 grammar rule,
and the HP_PREFLIGHT_CHECK payload sync.

The script is a flat top-level sys.exit() script (matching its payload form), so it is exercised
via subprocess, like tests/test_pep723_extract.py.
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
SOURCE = REPO / "tools" / "preflight_check.py"


def run_check(*args):
    return subprocess.run([sys.executable, str(SOURCE), *args], capture_output=True, text=True)


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def write(self, name, content, binary=False):
        path = self.dir / name
        if binary:
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def listing(self):
        return sorted(p.name for p in self.dir.rglob("*"))


class ValidSyntax(Fixture):
    def test_valid_file_exits_0_with_no_output(self):
        entry = self.write("entry.py", "print('hello')\n")
        r = run_check(str(entry))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_valid_file_leaves_the_folder_unchanged(self):
        # REQ-021.5: py_compile left __pycache__/entry.cpython-*.pyc behind.
        entry = self.write("entry.py", "print('hello')\n")
        before = self.listing()
        run_check(str(entry))
        self.assertEqual(self.listing(), before)
        self.assertFalse((self.dir / "__pycache__").exists())

    def test_file_named_pycache_does_not_matter(self):
        # REQ-021.4: a FILE where py_compile wants a directory made it exit 1 for valid code.
        entry = self.write("entry.py", "print('hello')\n")
        (self.dir / "__pycache__").write_text("not a directory", encoding="ascii")
        r = run_check(str(entry))
        self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                     "a read-only directory only blocks writes for a non-root POSIX user")
    def test_read_only_pycache_directory_does_not_matter(self):
        entry = self.write("entry.py", "print('hello')\n")
        cache = self.dir / "__pycache__"
        cache.mkdir()
        cache.chmod(0o500)
        self.addCleanup(cache.chmod, 0o700)
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_utf8_bom_is_accepted(self):
        entry = self.write("entry.py", b"\xef\xbb\xbfprint('hi')\n", binary=True)
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_declared_latin1_encoding_is_accepted(self):
        entry = self.write("entry.py", b"# -*- coding: latin-1 -*-\nprint('caf\xe9')\n", binary=True)
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_crlf_line_endings_are_accepted(self):
        entry = self.write("entry.py", b"x = 1\r\nprint(x)\r\n", binary=True)
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_invalid_escape_warning_is_not_an_error_and_prints_nothing(self):
        entry = self.write("entry.py", 'print("\\d")\n')
        r = run_check(str(entry))
        self.assertEqual((r.returncode, r.stderr), (0, ""))

    def test_empty_file_is_valid(self):
        entry = self.write("entry.py", "")
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_valid_file_with_an_unimportable_name_is_still_valid(self):
        entry = self.write("my app (1).py", "print(1)\n")
        self.assertEqual(run_check(str(entry)).returncode, 0)


class SyntaxErrors(Fixture):
    def test_syntax_error_exits_1_and_names_the_line(self):
        entry = self.write("entry.py", "x = 1\ndef f(:\n    pass\n")
        r = run_check(str(entry))
        self.assertEqual(r.returncode, 1)
        self.assertIn("SyntaxError", r.stderr)
        self.assertIn("line 2", r.stderr)
        self.assertIn("entry.py", r.stderr)

    def test_indentation_error_exits_1(self):
        entry = self.write("entry.py", "if True:\nprint(1)\n")
        r = run_check(str(entry))
        self.assertEqual(r.returncode, 1)
        self.assertIn("IndentationError", r.stderr)

    def test_inconsistent_tabs_exit_1(self):
        entry = self.write("entry.py", "if True:\n        x = 1\n\ty = 2\n")
        r = run_check(str(entry))
        self.assertEqual(r.returncode, 1)
        self.assertIn("Error", r.stderr)


    def test_null_byte_exits_1(self):
        entry = self.write("entry.py", b"x = 1\x00\n", binary=True)
        self.assertEqual(run_check(str(entry)).returncode, 1)

    def test_errors_only_the_compiler_reports_exit_1(self):
        # REQ-021.6: the parser accepts these, the compiler rejects them, so a check that only parsed
        # (ast.parse) would let each one through to the build. The cases name the exact wording the
        # interpreter prints so the user sees its own message.
        cases = {
            "return_outside_function": ("x = 1\nreturn x\n", "outside function"),
            "break_outside_loop": ("break\n", "outside loop"),
            "continue_outside_loop": ("continue\n", "not properly in loop"),
            "await_outside_function": ("await x\n", "outside function"),
            "nonlocal_at_module_level": ("nonlocal x\n", "nonlocal"),
        }
        for name, (source, wording) in cases.items():
            with self.subTest(name):
                entry = self.write("entry_%s.py" % name, source)
                r = run_check(str(entry))
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn("SyntaxError", r.stderr)
                self.assertIn(wording, r.stderr)

    def test_syntax_error_writes_nothing_either(self):
        entry = self.write("entry.py", "def f(:\n")
        before = self.listing()
        run_check(str(entry))
        self.assertEqual(self.listing(), before)

    def test_syntax_error_still_exits_1_next_to_a_file_named_pycache(self):
        entry = self.write("entry.py", "def f(:\n")
        (self.dir / "__pycache__").write_text("x", encoding="ascii")
        self.assertEqual(run_check(str(entry)).returncode, 1)

    def test_user_code_is_never_executed(self):
        marker = self.dir / "ran.txt"
        entry = self.write(
            "entry.py",
            "open(%r, 'w').write('x')\n" % str(marker),
        )
        self.assertEqual(run_check(str(entry)).returncode, 0)
        self.assertFalse(marker.exists())


class NotUtf8(Fixture):
    """REQ-021.7 (real-world program notepad_ansi, PR #566): Notepad saves "ANSI" (cp1252 on a Western
    machine) or "Unicode" (UTF-16). Python reads a .py file as UTF-8 unless its first two lines declare
    another encoding (PEP 263), so such a file never runs. The report used to call it a syntax error
    and showed Python's "'utf-8' codec can't decode byte 0xe9"; it must say the file is not saved as
    UTF-8 and how to resave it. Exit 4 is that report; the batch file shows it and stops (REQ-021.6)."""

    NOTEPAD_ANSI = (b"# average of my test scores\r\n# fait par moi, \xe9l\xe8ve d\xe9butant\r\n"
                    b"scores = [12, 15]\r\nprint(\"Moyenne g\xe9n\xe9rale :\", sum(scores) / 2)\r\n")

    def assert_report(self, r, line):
        self.assertEqual(r.returncode, 4, r.stderr)
        self.assertEqual(r.stdout, "")
        r.stderr.encode("ascii")
        self.assertIn("not saved as UTF-8", r.stderr)
        self.assertIn("line %d" % line, r.stderr)
        self.assertIn("Save As", r.stderr)
        self.assertNotIn("syntax error", r.stderr.lower())
        self.assertNotIn("codec", r.stderr)

    def test_notepad_ansi_file_exits_4_and_says_it_is_not_utf8(self):
        entry = self.write("moyenne.py", self.NOTEPAD_ANSI, binary=True)
        r = run_check(str(entry))
        self.assert_report(r, 2)
        self.assertIn('"moyenne.py"', r.stderr)

    def test_accent_in_a_comment_only_is_caught_too(self):
        # compile() of the bytes accepts this file, but `python file.py` stops with "Non-UTF-8 code
        # starting with '\xe9'", so the old check passed it and the run failed later.
        entry = self.write("entry.py", b"x = 1\n# caf\xe9\nprint(x)\n", binary=True)
        self.assert_report(run_check(str(entry)), 2)

    def test_notepad_unicode_utf16_file_exits_4(self):
        entry = self.write("entry.py", "print('hi')\r\n".encode("utf-16"), binary=True)
        self.assert_report(run_check(str(entry)), 1)

    def test_other_undecodable_bytes_exit_4(self):
        entry = self.write("entry.py", b"print('\xff\xfe')\n", binary=True)
        self.assert_report(run_check(str(entry)), 1)

    def test_utf8_accents_are_valid(self):
        entry = self.write("entry.py", "# \u00e9l\u00e8ve\nprint('g\u00e9n\u00e9rale')\n")
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_declared_cp1252_on_line_2_is_valid(self):
        entry = self.write("entry.py", b"#!/usr/bin/env python\n# -*- coding: cp1252 -*-\nprint('caf\xe9')\n",
                           binary=True)
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_wrong_declared_encoding_is_still_a_syntax_error(self):
        # A file that declares an encoding is left to the compiler: exit 1, the interpreter's words.
        entry = self.write("entry.py", b"# coding: utf-8\nprint('caf\xe9')\n", binary=True)
        r = run_check(str(entry))
        self.assertEqual(r.returncode, 1)
        self.assertIn("SyntaxError", r.stderr)

    def test_file_name_outside_ascii_is_escaped(self):
        entry = self.write("\u00e9l\u00e8ve.py", self.NOTEPAD_ANSI, binary=True)
        self.assert_report(run_check(str(entry)), 2)

    def test_cr_only_line_ends_count_lines(self):
        # Python takes a lone CR as a line end too, so the accent sits on line 2 in both files.
        for data in (b"x = 1\r# caf\xe9\r", b"x = 1\r\n# caf\xe9\r\n"):
            with self.subTest(data=data):
                self.assert_report(run_check(str(self.write("entry.py", data, binary=True))), 2)

    def test_coding_line_python_ignores_does_not_count(self):
        # Python reads line 2 only when line 1 is blank or a comment, and wants a codec name, so it
        # stops on these files with "no encoding declared": the resave report applies.
        for data, line in ((b"x = 1\n# coding: cp1252\nprint('caf\xe9')\n", 3),
                           (b"# coding:\nprint('caf\xe9')\n", 2)):
            with self.subTest(data=data):
                self.assert_report(run_check(str(self.write("entry.py", data, binary=True))), line)

    def test_coding_line_on_line_2_after_a_blank_line_is_valid(self):
        entry = self.write("entry.py", b"\n# coding: cp1252\nprint('caf\xe9')\n", binary=True)
        self.assertEqual(run_check(str(entry)).returncode, 0)

    def test_coding_line_after_a_utf8_bom_is_left_to_the_compiler(self):
        # A BOM in front of a coding line is still a declaration: the compiler's own complaint
        # (a BOM that says UTF-8 next to a line that says cp1252), exit 1, not the resave report.
        entry = self.write("entry.py", b"\xef\xbb\xbf# coding: cp1252\n# caf\xe9\n", binary=True)
        r = run_check(str(entry))
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("SyntaxError", r.stderr)
        self.assertNotIn("not saved as UTF-8", r.stderr)


class NotUtf8CallSite(unittest.TestCase):
    """:preflight_compile shows the exit-4 report as written by the helper, with no syntax-error
    heading or closing line around it, logs it, and stops the run (REQ-021.7)."""

    @classmethod
    def setUpClass(cls):
        bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")
        start = bat.index("\n:preflight_compile\n")
        end = bat.index("\n:preflight_no_helper\n", start)
        cls.body = bat[start:end]
        # A label, not a parenthesized block: a file name with ")" in it ("moyenne (1).py") would end the
        # block early when %HP_ENTRY% expands inside it.
        i = cls.body.find("\n:preflight_not_utf8\n")
        cls.branch = cls.body[i:] if i >= 0 else ""

    def test_exit_4_goes_to_its_own_branch_before_the_syntax_error_panel(self):
        self.assertTrue(self.branch, "no :preflight_not_utf8 branch in :preflight_compile")
        self.assertIn('if "%HP_PREFLIGHT_RC%"=="4" goto :preflight_not_utf8', self.body)
        self.assertLess(self.body.index('if "%HP_PREFLIGHT_RC%"=="4"'),
                        self.body.index("Your Python program has a syntax error"))
        self.assertTrue(self.branch.rstrip().endswith("exit /b 0"))

    def test_report_goes_to_console_and_log_and_stops_the_run(self):
        self.assertIn('type "~preflight.err.txt"', self.branch)
        self.assertIn('type "~preflight.err.txt" >> "%LOG%"', self.branch)
        self.assertIn('set "HP_PREFLIGHT_FAILED=1"', self.branch)

    def test_the_file_name_does_not_reach_log(self):
        # :log echoes unquoted, so a file name with & in it must not reach it; the report names the file.
        self.assertNotIn("%HP_ENTRY%", self.branch)

    def test_no_syntax_error_wording_in_the_branch(self):
        self.assertNotIn("syntax error and cannot run", self.branch)
        self.assertNotIn("Fix the syntax error", self.branch)


class CouldNotDecide(Fixture):
    def test_missing_file_is_exit_3(self):
        self.assertEqual(run_check(str(self.dir / "nope.py")).returncode, 3)

    def test_no_argument_is_exit_3(self):
        self.assertEqual(run_check().returncode, 3)

    def test_two_arguments_are_exit_3(self):
        entry = self.write("entry.py", "x = 1\n")
        self.assertEqual(run_check(str(entry), str(entry)).returncode, 3)

    def test_directory_instead_of_a_file_is_exit_3(self):
        self.assertEqual(run_check(str(self.dir)).returncode, 3)


class PackageHint(Fixture):
    """Change 6 (maintainer, 2026-12-17): an entry file with a module-level dot import (markitdown's
    `from .__about__ import __version__`) belongs to a package. Run as a loose script, Python stops it with
    "attempted relative import with no known parent package". `--package <entry>` exits 2 and prints a plain
    note with a two-line launcher; any other file exits 0 and prints nothing; 3 means it could not decide."""

    def package(self, folder, files):
        pkg = self.dir / folder
        pkg.mkdir()
        for name, text in files.items():
            (pkg / name).write_text(text, encoding="utf-8")
        return pkg

    def test_markitdown_shape_exits_2_with_the_two_line_launcher(self):
        pkg = self.package("markitdown", {
            "__init__.py": "",
            "__about__.py": "__version__ = '0.1.0'\n",
            "__main__.py": "import sys\nfrom .__about__ import __version__\n\n"
                           "def main():\n    print(__version__)\n\n"
                           "if __name__ == '__main__':\n    main()\n",
        })
        r = run_check("--package", str(pkg / "__main__.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        out = r.stdout
        self.assertIn("belongs to a Python package", out)
        self.assertIn("from .__about__ import __version__", out)
        self.assertIn("attempted relative import with no known parent package", out)
        self.assertIn("run_markitdown.py", out)
        self.assertIn('"markitdown" folder', out)
        lines = [ln.strip() for ln in out.splitlines()]
        launcher = lines.index("from markitdown.__main__ import main")
        self.assertEqual(lines[launcher + 1], "main()")
        self.assertIn("run_setup.bat run_markitdown.py", out)

    def test_launcher_works_when_written_as_shown(self):
        # The advice itself is checked: the two lines, saved one folder up, run the package.
        pkg = self.package("mypkg", {
            "__init__.py": "",
            "__about__.py": "__version__ = '9.8.7'\n",
            "__main__.py": "from .__about__ import __version__\n\n"
                           "def main():\n    print('PKG_OK', __version__)\n",
        })
        r = run_check("--package", str(pkg / "__main__.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        lines = [ln.strip() for ln in r.stdout.splitlines()]
        start = lines.index("from mypkg.__main__ import main")
        launcher = self.dir / "run_mypkg.py"
        launcher.write_text(lines[start] + "\n" + lines[start + 1] + "\n", encoding="ascii")
        ran = subprocess.run([sys.executable, str(launcher)], capture_output=True, text=True, cwd=str(self.dir))
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn("PKG_OK 9.8.7", ran.stdout)
        # Control: the same file run as a loose script fails with the error the note names.
        loose = subprocess.run([sys.executable, str(pkg / "__main__.py")], capture_output=True, text=True,
                               cwd=str(pkg))
        self.assertNotEqual(loose.returncode, 0)
        self.assertIn("attempted relative import with no known parent package", loose.stderr)

    def test_module_without_main_gets_a_runpy_launcher_that_works(self):
        pkg = self.package("tool", {
            "__init__.py": "",
            "helpers.py": "VALUE = 5\n",
            "cli.py": "from . import helpers\nprint('CLI_OK', helpers.VALUE)\n",
        })
        r = run_check("--package", str(pkg / "cli.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        lines = [ln.strip() for ln in r.stdout.splitlines()]
        start = lines.index("import runpy")
        self.assertEqual(lines[start + 1], 'runpy.run_module("tool.cli", run_name="__main__")')
        launcher = self.dir / "run_tool.py"
        launcher.write_text(lines[start] + "\n" + lines[start + 1] + "\n", encoding="ascii")
        ran = subprocess.run([sys.executable, str(launcher)], capture_output=True, text=True, cwd=str(self.dir))
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn("CLI_OK 5", ran.stdout)

    def test_folder_name_that_is_not_a_package_name_is_named_for_renaming(self):
        pkg = self.package("my-app", {"__init__.py": "", "util.py": "", "main.py": "from .util import x\n"})
        r = run_check("--package", str(pkg / "main.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn('Rename the folder "my-app"', r.stdout)
        self.assertNotIn("from my-app", r.stdout)

    def test_note_never_quotes_the_traceback_prefix(self):
        # selfapps_preflight.ps1 counts the program as run only when "ImportError: attempted relative import" shows,
        # so the note itself must not carry that prefix (CodeRabbit, PR #562).
        pkg = self.package("np", {"__init__.py": "", "a.py": "", "m.py": "from . import a\n"})
        self.assertNotIn("ImportError:", run_check("--package", str(pkg / "m.py")).stdout)

    def test_nested_package_launcher_names_the_top_package(self):
        # CodeRabbit, PR #562: outer/inner/cli.py with `from ..shared import` needs outer.inner.cli, run from above outer.
        outer = self.package("outer", {"__init__.py": "", "shared.py": "VALUE = 7\n"})
        (outer / "inner").mkdir()
        (outer / "inner" / "__init__.py").write_text("", encoding="utf-8")
        (outer / "inner" / "cli.py").write_text("from ..shared import VALUE\nprint('NESTED_OK', VALUE)\n",
                                                encoding="utf-8")
        r = run_check("--package", str(outer / "inner" / "cli.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("run_outer.py", r.stdout)
        self.assertIn('"outer" folder', r.stdout)
        lines = [ln.strip() for ln in r.stdout.splitlines()]
        start = lines.index("import runpy")
        self.assertEqual(lines[start + 1], 'runpy.run_module("outer.inner.cli", run_name="__main__")')
        launcher = self.dir / "run_outer.py"
        launcher.write_text(lines[start] + "\n" + lines[start + 1] + "\n", encoding="ascii")
        ran = subprocess.run([sys.executable, str(launcher)], capture_output=True, text=True, cwd=str(self.dir))
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn("NESTED_OK 7", ran.stdout)

    def test_file_name_that_is_not_a_module_name_is_named_for_renaming(self):
        # CodeRabbit, PR #562: my-app.py or a.b.py cannot appear in an import statement.
        for name, fixed in (("my-app.py", "my_app"), ("a.b.py", "a_b")):
            with self.subTest(name=name):
                pkg = self.package("t" + fixed, {"__init__.py": "", "u.py": "",
                                                  name: "from . import u\ndef main():\n    pass\n"})
                r = run_check("--package", str(pkg / name))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn('Rename the file "%s" to "%s.py"' % (name, fixed), r.stdout)
                self.assertIn("t%s.%s" % (fixed, fixed), r.stdout)
                self.assertNotIn(name[:-3] + " import", r.stdout)

    def test_guard_that_passes_arguments_keeps_the_guard(self):
        # CodeRabbit, PR #562: `if __name__ == "__main__": main([])` must still run its own guard, so runpy is used.
        pkg = self.package("gpkg", {"__init__.py": "", "v.py": "X = 3\n",
                                    "app.py": "from .v import X\ndef main(argv):\n    print('GUARD_OK', X, argv)\n"
                                              "if __name__ == '__main__':\n    main([])\n"})
        r = run_check("--package", str(pkg / "app.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        lines = [ln.strip() for ln in r.stdout.splitlines()]
        start = lines.index("import runpy")
        self.assertEqual(lines[start + 1], 'runpy.run_module("gpkg.app", run_name="__main__")')
        launcher = self.dir / "run_gpkg.py"
        launcher.write_text(lines[start] + "\n" + lines[start + 1] + "\n", encoding="ascii")
        ran = subprocess.run([sys.executable, str(launcher)], capture_output=True, text=True, cwd=str(self.dir))
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn("GUARD_OK 3 []", ran.stdout)

    def test_guard_with_an_extra_condition_keeps_the_guard(self):
        # CodeRabbit, PR #562: `if __name__ == "__main__" and os.getenv(...)` must keep its extra check, so runpy is
        # used. With the variable unset, main() must not run.
        pkg = self.package("cpkg", {"__init__.py": "", "v.py": "X = 4\n",
                                    "app.py": "import os\nfrom .v import X\ndef main():\n    print('COND_RAN', X)\n"
                                              "if __name__ == '__main__' and os.getenv('HP_TEST_UNSET_VAR'):\n"
                                              "    main()\nprint('COND_LOADED')\n"})
        r = run_check("--package", str(pkg / "app.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        lines = [ln.strip() for ln in r.stdout.splitlines()]
        start = lines.index("import runpy")
        self.assertEqual(lines[start + 1], 'runpy.run_module("cpkg.app", run_name="__main__")')
        launcher = self.dir / "run_cpkg.py"
        launcher.write_text(lines[start] + "\n" + lines[start + 1] + "\n", encoding="ascii")
        env = dict(os.environ)
        env.pop("HP_TEST_UNSET_VAR", None)
        ran = subprocess.run([sys.executable, str(launcher)], capture_output=True, text=True, cwd=str(self.dir),
                             env=env)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn("COND_LOADED", ran.stdout)
        self.assertNotIn("COND_RAN", ran.stdout)

    def test_reversed_exact_guard_still_gets_the_direct_launcher(self):
        # `if "__main__" == __name__:` is the same exact check, so the short launcher stays.
        pkg = self.package("rpkg", {"__init__.py": "", "v.py": "X = 5\n",
                                    "app.py": "from .v import X\ndef main():\n    print('REV_OK', X)\n"
                                              "if '__main__' == __name__:\n    main()\n"})
        r = run_check("--package", str(pkg / "app.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("from rpkg.app import main", r.stdout)

    def assert_runpy_launcher(self, files, target):
        pkg = self.package(target.split(".")[0], files)
        r = run_check("--package", str(pkg / (target.split(".")[-1] + ".py")))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertNotIn("import main", r.stdout)
        self.assertIn('runpy.run_module("%s", run_name="__main__")' % target, r.stdout)

    def test_guard_that_calls_main_twice_gets_runpy(self):
        # CodeRabbit, PR #562: a bare main() launcher would call main() once, not twice.
        self.assert_runpy_launcher({"__init__.py": "", "v.py": "X = 1\n",
                                    "app.py": "from .v import X\ndef main():\n    pass\n"
                                              "if __name__ == '__main__':\n    main()\n    main()\n"}, "tpkg.app")

    def test_statement_after_the_guard_gets_runpy(self):
        # CodeRabbit, PR #562: importing the module would run the trailing print before main(), not after.
        self.assert_runpy_launcher({"__init__.py": "", "v.py": "X = 1\n",
                                    "app.py": "from .v import X\ndef main():\n    pass\n"
                                              "if __name__ == '__main__':\n    main()\nprint('after')\n"}, "apkg.app")

    def test_main_called_inside_an_assignment_gets_runpy(self):
        # CodeRabbit, PR #562: `result = main()` already runs main() on import, so a launcher call would repeat it.
        self.assert_runpy_launcher({"__init__.py": "", "v.py": "X = 1\n",
                                    "app.py": "from .v import X\ndef main():\n    return 1\nresult = main()\n"},
                                   "spkg.app")

    def test_guard_on_a_named_constant_gets_runpy(self):
        # CodeRabbit, PR #562: a guard that compares __name__ with a constant is still a startup decision.
        self.assert_runpy_launcher({"__init__.py": "", "v.py": "X = 1\n",
                                    "app.py": "import os\nfrom .v import X\nMAIN = '__main__'\ndef main():\n"
                                              "    pass\nif __name__ == MAIN and os.getenv('RUN'):\n    main()\n"},
                                   "npkg.app")

    def test_note_shows_the_import_not_the_rest_of_the_line(self):
        # CodeRabbit, PR #562: the note goes to the setup log, so it must not copy a comment or another
        # statement from the same source line.
        pkg = self.package("lpkg", {"__init__.py": "", "v.py": "X = 1\n",
                                    "app.py": "from .v import X; TOKEN = 'hide-me'  # note hide-me too\nprint(X)\n"})
        r = run_check("--package", str(pkg / "app.py"))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("Line 1: from .v import X", r.stdout)
        self.assertNotIn("hide-me", r.stdout)

    def test_plain_script_exits_0_and_prints_nothing(self):
        entry = self.write("entry.py", "import os\nfrom os import path\nprint(path.sep)\n")
        r = run_check("--package", str(entry))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_guarded_dot_import_is_not_reported(self):
        # A file that falls back to a plain import runs as a script, so it is left alone.
        entry = self.write("entry.py", "try:\n    from .x import y\nexcept ImportError:\n    from x import y\n")
        r = run_check("--package", str(entry))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_dot_import_inside_a_function_is_not_reported(self):
        entry = self.write("entry.py", "def f():\n    from . import x\n    return x\nprint(1)\n")
        r = run_check("--package", str(entry))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_syntax_error_or_missing_file_is_exit_3(self):
        bad = self.write("bad.py", "def f(:\n")
        self.assertEqual(run_check("--package", str(bad)).returncode, 3)
        self.assertEqual(run_check("--package", str(self.dir / "nope.py")).returncode, 3)

    def test_user_code_is_never_executed(self):
        marker = self.dir / "ran.txt"
        pkg = self.package("pk", {"__init__.py": "", "a.py": "",
                                  "m.py": "from . import a\nopen(%r, 'w').write('x')\n" % str(marker)})
        self.assertEqual(run_check("--package", str(pkg / "m.py")).returncode, 2)
        self.assertFalse(marker.exists())

    def test_output_is_ascii(self):
        pkg = self.package("caf\u00e9", {"__init__.py": "", "a.py": "", "m.py": "from . import a\n"})
        r = subprocess.run([sys.executable, str(SOURCE), "--package", str(pkg / "m.py")], capture_output=True)
        self.assertEqual(r.returncode, 2, r.stderr)
        r.stdout.decode("ascii")


class PackageHintCallSite(unittest.TestCase):
    """:preflight_compile runs the package check only after the syntax check passed, shows its text on the
    console and in the setup log, and goes on with the run (REQ-021.4: a valid program is never stopped)."""

    @classmethod
    def setUpClass(cls):
        bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")
        start = bat.index("\n:preflight_package_hint\n")
        end = bat.index("\n:preflight_package_done\n", start)
        cls.body = bat[start:end]
        pre = bat[bat.index("\n:preflight_compile\n"):bat.index("\n:preflight_no_helper\n")]
        cls.valid_branch = pre[pre.index('if "%HP_PREFLIGHT_RC%"=="0" ('):pre.index('if not "%HP_PREFLIGHT_RC%"=="1"')]

    def test_called_from_the_valid_syntax_branch(self):
        self.assertIn("call :preflight_package_hint", self.valid_branch)

    def test_runs_the_helper_in_package_mode(self):
        # -I: the helper runs from the program's folder, so a user ast.py or keyword.py there must not be imported
        # in place of the standard library (CodeRabbit, PR #562).
        self.assertIn('"%HP_PY%" -I "~preflight_check.py" --package "%HP_ENTRY%" > "~package_hint.txt"', self.body)

    def test_text_goes_to_console_and_log_and_never_stops_the_run(self):
        self.assertIn('type "~package_hint.txt"', self.body)
        self.assertIn('type "~package_hint.txt" >> "%LOG%"', self.body)
        self.assertNotIn("HP_PREFLIGHT_FAILED=1", self.body)
        self.assertNotIn("HP_BOOTSTRAP_STATE", self.body)

    def test_shown_once_per_run(self):
        self.assertIn("if defined HP_PKG_HINT_SHOWN", self.body)
        self.assertIn('set "HP_PKG_HINT_SHOWN=1"', self.body)


class PackageScenarioOrder(unittest.TestCase):
    """selfapps_preflight.ps1 checks that the package note is in the setup log before the first start of the
    program. The first start is whichever marker comes first; a default run builds an EXE, so the EXE path's
    marker must be one of them, or the order check finds nothing and the row is red (run 50228346667)."""

    EXE_MARKER = "Running entry script smoke test via packaged EXE"

    @classmethod
    def setUpClass(cls):
        ps1 = (REPO / "tests" / "selfapps_preflight.ps1").read_text(encoding="ascii")
        line = next(l for l in ps1.splitlines() if l.startswith("$pkgLogRunAt = "))
        cls.markers = re.findall(r"'([^']+)'", line.split("ForEach-Object")[0])
        cls.bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")

    def test_the_exe_path_marker_is_listed(self):
        self.assertIn(self.EXE_MARKER, self.markers)

    def test_every_marker_is_written_by_a_live_log_line(self):
        live = [l for l in self.bat.splitlines() if not l.lstrip().lower().startswith("rem ")]
        for m in self.markers:
            self.assertTrue(any(m in l and ("call :log" in l or '"%LOG%"' in l) for l in live),
                            "%s is not written to the setup log by run_setup.bat" % m)


class BatchCallSite(unittest.TestCase):
    """Pins how :preflight_compile uses the helper: no py_compile, and a helper that cannot
    decide never blocks a program (REQ-021.4)."""

    @classmethod
    def setUpClass(cls):
        bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")
        start = bat.index("\n:preflight_compile\n")
        end = bat.index("\n:compute_collect_flags", start)
        cls.body = bat[start:end]

    def live_lines(self):
        return [ln for ln in self.body.splitlines() if not ln.lstrip().lower().startswith("rem ")]

    def test_py_compile_is_not_invoked(self):
        self.assertFalse([ln for ln in self.live_lines() if "py_compile" in ln and "-m py_compile" in ln])

    def test_helper_is_emitted_and_run_on_the_entry(self):
        self.assertIn('call :emit_from_base64 "~preflight_check.py" HP_PREFLIGHT_CHECK', self.body)
        self.assertIn('"%HP_PY%" -I "~preflight_check.py" "%HP_ENTRY%"', self.body)

    def test_only_exit_1_reports_a_syntax_error(self):
        # The error panel must sit behind an exit-code-1 test; any other nonzero code only warns.
        self.assertRegex(self.body, r'if not "%HP_PREFLIGHT_RC%"=="1"')
        self.assertIn("[WARN] REQ-021: syntax pre-check could not decide", self.body)


class FindEntryHelperCheck(unittest.TestCase):
    """:verify_find_entry_helper used to py_compile ~find_entry.py in the app folder. That wrote into
    __pycache__ too, so a read-only or file-shaped __pycache__ failed a good helper and the run stopped
    with "Could not determine entry point" (found by self.preflight.pycache.unwritable, REQ-021.4)."""

    @classmethod
    def setUpClass(cls):
        bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")
        start = bat.index("\n:verify_find_entry_helper\n")
        end = bat.index("\n:append_helper_syntax_row", start)
        cls.body = bat[start:end]

    def test_py_compile_is_not_invoked(self):
        live = [ln for ln in self.body.splitlines() if not ln.lstrip().lower().startswith("rem ")]
        self.assertFalse([ln for ln in live if "py_compile" in ln])

    def test_helper_is_emitted_and_run_on_the_find_entry_helper(self):
        self.assertIn('call :emit_from_base64 "~preflight_check.py" HP_PREFLIGHT_CHECK', self.body)
        self.assertIn('"~preflight_check.py" "%HP_FIND_ENTRY_ABS%"', self.body)

    def test_exit_1_is_the_only_failure(self):
        # Exit 0 verifies the helper; exit 1 leaves HP_HELPER_SYNTAX_PASS at 0 (a real syntax error in
        # it); any other code, or a checker that could not be written, is "could not run": a [WARN] is
        # logged and the run goes on (REQ-021.4), as the entry check does.
        self.assertIn('if "%HP_HELPER_RC%"=="0" set "HP_HELPER_SYNTAX_PASS=1"', self.body)
        self.assertIn('if "%HP_HELPER_RC%"=="1" goto :vfeh_record', self.body)
        self.assertIn("[WARN] REQ-021: the find_entry syntax check could not run", self.body)
        unchecked = self.body[self.body.index("\n:vfeh_unchecked\n"):self.body.index("\n:vfeh_record\n")]
        self.assertIn('set "HP_HELPER_SYNTAX_PASS=1"', unchecked)
        self.assertIn('set "HP_HELPER_SYNTAX_UNCHECKED=1"', unchecked)

    def test_exit_code_is_read_at_top_level(self):
        # if errorlevel N is signed, so a negative exit code would read as 0; the code is copied first.
        self.assertIn('set "HP_HELPER_RC=%ERRORLEVEL%"', self.body)
        self.assertNotIn("if errorlevel 1 goto :vfeh", self.body)

    def test_row_says_whether_the_helper_was_really_checked(self):
        bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")
        start = bat.index("\n:append_helper_syntax_row")
        row = bat[start:start + 3000]
        self.assertIn("checked=(-not $unchecked)", row)


class EmbeddedHelperBaseline(unittest.TestCase):
    def test_parses_as_python_39_grammar(self):
        # Fallback tiers can hand the bootstrapper an older interpreter; a SyntaxError there is a
        # hard crash no try/except can catch (docs/agent-lessons-learned.md, embedded-helper baseline).
        ast.parse(SOURCE.read_text(encoding="utf-8"), feature_version=(3, 9))

    def test_payload_line_fits_cmd_limit(self):
        b64 = base64.b64encode(SOURCE.read_bytes())
        self.assertLessEqual(len('set "HP_PREFLIGHT_CHECK=') + len(b64) + 1, 8191)

    def test_source_is_ascii(self):
        SOURCE.read_bytes().decode("ascii")


class PayloadSync(unittest.TestCase):
    def test_embedded_base64_matches_source(self):
        bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'set "HP_PREFLIGHT_CHECK=([A-Za-z0-9+/=]+)"', bat)
        self.assertIsNotNone(m, "HP_PREFLIGHT_CHECK payload not found in run_setup.bat")
        decoded = base64.b64decode(m.group(1)).decode("utf-8")
        source = SOURCE.read_text(encoding="utf-8")
        self.assertEqual(
            decoded, source,
            "HP_PREFLIGHT_CHECK base64 is out of sync with tools/preflight_check.py; "
            "run: python tools/sync_payload.py HP_PREFLIGHT_CHECK tools/preflight_check.py",
        )


if __name__ == "__main__":
    unittest.main()
