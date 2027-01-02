"""tools/old_python.py, tools/syntax_age.py and the table of removed standard library modules.

README REQ-018.53 to REQ-018.58, REQ-021.15, REQ-021.16 and REQ-004.13. The helpers are loaded with the version of the
interpreter replaced, so every rule runs on any host; the error lines are the ones CPython 3.8 to 3.15 printed for the same
programs. The real bootstraps are in tests/selfapps_old_python.ps1.
"""
import ast
import base64
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
TOOLS = REPO / "tools"


def load(name, me=None):
    spec = importlib.util.spec_from_file_location(name + "_under_test", TOOLS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if me is not None:
        mod.ME = me
    return mod


def hint(code, error, me=14, mode="uv", files=()):
    """The lines for a program and the last line of its error output, joined."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in dict(files, **{"app.py": code}).items():
            Path(d, name).parent.mkdir(parents=True, exist_ok=True)
            Path(d, name).write_text(text, encoding="utf-8")
        Path(d, "err.txt").write_text('Traceback (most recent call last):\n  File "app.py", line 1\n' + error + "\n",
                                      encoding="utf-8")
        out = load("old_python", me).hint(os.path.join(d, "app.py"), mode, os.path.join(d, "err.txt"))
        return "\n".join(x for x in out if x)


MAPPING = "ImportError: cannot import name 'Mapping' from 'collections' (C:\\Python\\collections\\__init__.py)"
NO_ATTR = "AttributeError: module '%s' has no attribute '%s'"


class OlderPython(unittest.TestCase):
    def test_the_last_python_and_the_new_name_are_given(self):
        text = hint("from collections import Mapping\n", MAPPING)
        self.assertIn("made for an older Python", text)
        self.assertIn("It uses collections.Mapping, which works only up to Python 3.9, and this run used Python 3.14.", text)
        self.assertIn("Put python-3.9 in the file runtime.txt", text)
        self.assertIn("Or change your program: use collections.abc.Mapping instead of collections.Mapping.", text)

    def test_every_kind_of_error_line_is_read(self):
        for code, error, last in (
                ("import base64\nbase64.encodestring(b'')\n", NO_ATTR % ("base64", "encodestring"), 8),
                ("import inspect\ninspect.getargspec\n", NO_ATTR % ("inspect", "getargspec"), 10),
                ("t.isAlive()\n", "AttributeError: 'Thread' object has no attribute 'isAlive'. Did you mean: 'is_alive'?", 8),
                ("self.assertEquals(1, 1)\n", "AttributeError: 'T' object has no attribute 'assertEquals'", 11),
                ("import binhex\n", "ModuleNotFoundError: No module named 'binhex'", 10),
                ("import asyncio\nasyncio.get_event_loop()\n",
                 "RuntimeError: There is no current event loop in thread 'MainThread'.", 13)):
            with self.subTest(error=error):
                self.assertIn("Put python-3.%d in" % last, hint(code, error))

    def test_the_oldest_of_several_old_names_decides(self):
        text = hint("from collections import Mapping\nfrom fractions import gcd\n", MAPPING)
        self.assertIn("Put python-3.8 in", text)
        self.assertIn("and math.gcd instead of fractions.gcd", text)

    def test_syntax_that_the_older_python_cannot_read_leaves_only_the_change_to_the_program(self):
        reused_quotes = 'd = {"a": 1}\nprint(f"{d["a"]}")\n'  # the host has to parse it, so it needs 3.12 itself
        for newer in ("x: int | None = None\n", "import tomllib\n") + ((reused_quotes,) if sys.version_info >= (3, 12) else ()):
            with self.subTest(newer=newer):
                text = hint("from collections import Mapping\n" + newer, MAPPING)
                self.assertNotIn("runtime.txt", text)
                self.assertIn("Change your program: use collections.abc.Mapping", text)

    @unittest.skipIf(sys.version_info < (3, 10), "the host cannot parse a match statement")
    def test_a_match_statement_is_too_new_for_3_9_and_fine_for_3_13(self):
        match = "match 1:\n    case 1:\n        pass\n"
        self.assertNotIn("runtime.txt", hint("from collections import Mapping\n" + match, MAPPING, me=sys.version_info[1]))
        if sys.version_info >= (3, 14):
            self.assertIn("python-3.13", hint("import ast\nast.Str\n" + match, NO_ATTR % ("ast", "Str")))

    def test_an_f_string_with_other_quotes_inside_is_no_new_syntax(self):
        text = hint("from collections import Mapping\nd = {'a': 1}\nprint(f\"{d['a']} and {d['a']}\")\n", MAPPING)
        self.assertIn("Put python-3.9 in", text)

    def test_new_syntax_in_a_comment_or_a_string_does_not_count(self):
        for text in ('# print(f"{d["a"]}")\n', """s = 'print(f"{d["a"]}")'\n"""):
            with self.subTest(text=text):
                self.assertIn("Put python-3.9 in", hint("from collections import Mapping\n" + text, MAPPING))

    def test_the_files_of_a_local_package_count_as_the_program(self):
        old, new = "from collections import Mapping\n", "x: int | None = None\n"
        for code, files in (("from pkg import run\n", {"pkg/__init__.py": old + new}),
                            ("import pkg.sub.deep\n", {"pkg/__init__.py": "", "pkg/sub/__init__.py": new, "pkg/sub/deep.py": old}),
                            ("from pkg import run\n", {"pkg/__init__.py": "from .other import y\n" + old, "pkg/other.py": new})):
            with self.subTest(code=code, files=sorted(files)):
                text = hint(code, MAPPING, files=files)
                self.assertIn("Change your program: use collections.abc.Mapping", text)
                self.assertNotIn("runtime.txt", text)

    def test_time_clock_has_no_python_to_offer(self):
        text = hint("import time\ntime.clock()\n", NO_ATTR % ("time", "clock"))
        self.assertNotIn("runtime.txt", text)
        self.assertIn("use time.perf_counter instead of time.clock", text)

    def test_a_name_that_only_a_package_uses_is_not_called_the_programs(self):
        text = hint("import oldlib\n", MAPPING)
        self.assertIn("or a package it uses", text)
        self.assertNotIn("change your program", text)
        self.assertIn("newer version of that package", text)

    def test_a_module_next_to_the_program_counts_as_the_program(self):
        text = hint("import helper\n", MAPPING, files={"helper.py": "from collections import Mapping\n"})
        self.assertIn("change your program", text)

    def test_a_name_in_a_try_that_expects_a_miss_does_not_count(self):
        code = "try:\n    from fractions import gcd\nexcept ImportError:\n    from math import gcd\nfrom collections import Mapping\n"
        self.assertIn("Put python-3.9 in", hint(code, MAPPING))

    def test_without_uv_or_conda_the_internet_is_named(self):
        self.assertIn("Connect to the internet first.", hint("import binhex\n", "No module named 'binhex'", mode="system"))
        self.assertNotIn("internet", hint("import binhex\n", "No module named 'binhex'", mode="conda"))


class OlderPythonEdges(unittest.TestCase):
    def test_the_fallback_import_in_a_handler_counts(self):
        code = "try:\n    import tomli as toml\nexcept ImportError:\n    import tomllib as toml\n"
        self.assertIn("Put python-3.11 in", hint(code, "ModuleNotFoundError: No module named 'tomllib'", me=10))

    @unittest.skipIf(sys.version_info < (3, 12), "the host must parse the f-string")
    def test_a_nested_f_string_does_not_lower_the_oldest_python(self):
        real = ast.parse

        def parse(src, *args, **kw):  # app.py stands for a program that needs 3.13
            if b"needs_313" in src and kw.get("feature_version", (3, 13)) < (3, 13):
                raise SyntaxError("3.13")
            return real(src, *args, **kw)

        with tempfile.TemporaryDirectory() as d:
            Path(d, "app.py").write_text("import helper\nneeds_313 = 1\n", encoding="utf-8")
            Path(d, "helper.py").write_text('d = {"a": 1}\nprint(f"{d["a"]}")\n', encoding="utf-8")
            mod = load("old_python", 14)
            with mock.patch.object(ast, "parse", parse):
                self.assertEqual(mod.uses(os.path.join(d, "app.py"))[1], 13)


class NoHint(unittest.TestCase):
    def test_ordinary_mistakes(self):
        for code, error in (
                ("print(undefined)\n", "NameError: name 'undefined' is not defined"),
                ("import argparse\nparser.parse()\n", "NameError: name 'parser' is not defined"),
                ("q = Queue()\n", "NameError: name 'Queue' is not defined"),
                ("import parser\n", "ModuleNotFoundError: No module named 'parser'"),
                ("class A:\n    def isAlive(self): pass\n", "AttributeError: 'B' object has no attribute 'isAlive'"),
                ("self.isAlive = True\n", "AttributeError: 'B' object has no attribute 'isAlive'"),
                ("import xlsxwriter\n", "ModuleNotFoundError: No module named 'xlsxwriter'")):
            with self.subTest(error=error, code=code):
                self.assertEqual(hint(code, error), "")

    def test_a_python_that_still_has_the_name(self):
        self.assertEqual(hint("from collections import Mapping\n", MAPPING, me=9), "")

    def test_a_missing_module_that_the_program_expects_and_prints(self):
        for name, me in (("urllib2", 14), ("tomllib", 9), ("binhex", 14)):
            code = "import traceback\ntry:\n    import %s\nexcept ImportError:\n    traceback.print_exc()\n" % name
            error = "ModuleNotFoundError: No module named '%s'" % name
            with self.subTest(name=name):
                self.assertEqual(hint(code, error, me=me), "")
                self.assertNotEqual(hint(code + "import %s\n" % name, error, me=me), "")

    def test_an_error_that_the_program_handled(self):
        chain = ("ModuleNotFoundError: No module named 'urllib2'\n\nDuring handling of the above exception, another exception "
                 "occurred:\n\nTraceback (most recent call last):\nModuleNotFoundError: No module named 'other'")
        self.assertEqual(hint("import other\n", chain), "")


class NewerPythonAndPython2(unittest.TestCase):
    def test_a_later_name(self):
        for error, need in (("ModuleNotFoundError: No module named 'tomllib'", 11),
                            ("AttributeError: 'str' object has no attribute 'removeprefix'", 9),
                            ("TypeError: 'type' object is not subscriptable", 9),
                            ("TypeError: unsupported operand type(s) for |: 'type' and 'NoneType'", 10)):
            with self.subTest(error=error):
                text = hint("x = 1\n", error, me=8)
                self.assertIn("needs Python 3.%d or newer, and this run used Python 3.8." % need, text)
                self.assertIn("Put python-3.%d in" % need, text)

    def test_the_type_error_is_an_ordinary_mistake_on_a_python_that_has_the_feature(self):
        self.assertEqual(hint("int[0]\n", "TypeError: 'type' object is not subscriptable", me=14), "")

    def test_python_2(self):
        for error, now in (("NameError: name 'raw_input' is not defined", "use input instead of raw_input"),
                           ("ModuleNotFoundError: No module named 'Tkinter'", "use tkinter instead of Tkinter"),
                           ("AttributeError: 'dict' object has no attribute 'iteritems'", "use items instead of iteritems")):
            with self.subTest(error=error):
                text = hint("x = 1\n", error)
                self.assertIn("written for Python 2", text)
                self.assertIn(now, text)


class SyntaxAge(unittest.TestCase):
    def _run(self, code, me):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "app.py")
            Path(path).write_bytes(code.encode("utf-8"))
            mod, buf = load("syntax_age", me), io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = mod.main(path, "uv")
            return rc, buf.getvalue()

    def test_python_2_statements(self):
        for code in ('import os\nprint "hello"\n', "x = 1\nprint x\n", 'raise ValueError, "text"\n'):
            with self.subTest(code=code):
                rc, text = self._run(code, 14)
                self.assertEqual(rc, 4, text)
                self.assertIn("this looks like Python 2 code", text)

    def test_ordinary_syntax_errors_get_nothing(self):
        for code in ('print(f"{name")\n', "def f(:\n", "if x = 3:\n    pass\n", "match = {\n", "print(1\n", "x = 1\n"):
            with self.subTest(code=code):
                self.assertEqual(self._run(code, 8), (0, ""))

    def test_the_table_names_the_version_of_each_new_statement(self):
        mod = load("syntax_age")
        for line, need in (("match command:", 10), ('case "go":', 10), ("except* ValueError:", 11), ("type X = int", 12),
                           ("def first[T](a: T): pass", 12), ("class Box[T]:", 12), ('print(f"{d["a"]}")', 12), ('x = t"a"', 14),
                           ('x = T"a"', 14), ("x = tr'a'", 14), ('x = Rt"a"', 14), ("def f(a, /):", 8), ("def f(a, /, b=1):", 8),
                           ("/,", 8), ("g = lambda a, /: a", 8), ("if (n := 3):", 8)):
            with self.subTest(line=line):
                self.assertEqual(mod.newer(line)[0], need)
        for line in ('print(f"{name")', "match = {", "print(f\"{d['a']}\")", "type(x) = 3", 'first"a"', 'x = 1 +  # t"a"',
                     """x = 'say t"a"' +""", """x = 1 + * "not \\" t'a'\"""", """x = 'it\\'s t"a"' +""", """x = "it's" 't"a"'""", "def f(a=1/2:", 'def f(p="/"', "x = 1 # (n := 3)", 'x = 1 # f"{d["a"]}"'):
            with self.subTest(line=line):
                self.assertEqual(mod.newer(line)[0], 0)

    def test_a_backslash_inside_an_f_string_field_needs_3_12(self):
        mod = load("syntax_age")
        for line in (r'''print(f"{'\n'.join(x)}")''', r'''s = f"{x.replace('\\', '/')}"'''):
            with self.subTest(line=line):
                self.assertEqual(mod.newer(line)[0], 12)
        for line in (r'''print(f"a\n{x}")''', r'''print(f"{{\n}}")''', r'''print(f"{x}\n{y}")''', r'''x = "{\n}"'''):
            with self.subTest(line=line):
                self.assertEqual(mod.newer(line)[0], 0)

    def test_only_a_real_line_break_ends_a_line(self):
        # Python counts lines at line breaks only: a form feed or U+2028 is no end of a line.
        for code in ('x = 1\n\f\nprint "hello"\n', '# a\u2028b\nprint "hello"\n', 'x = 1\r\nprint "hello"\r\n',
                     'x = 1\rprint "hello"\r'):
            with self.subTest(code=code):
                rc, text = self._run(code, 14)
                self.assertEqual(rc, 4, text)

    def test_the_advice_is_the_same_in_both_helpers(self):
        a, b = load("syntax_age"), load("old_python")
        for mode in ("uv", "conda", "embed", "venv", "system"):
            self.assertEqual(a.pin(11, mode), b.pin(11, mode))


class RemovedModules(unittest.TestCase):
    STANDARD = "aifc asynchat asyncore chunk imghdr mailcap nntplib pipes smtpd sndhdr sunau telnetlib uu xdrlib".split()
    EXPECT = dict({m: "standard-" + m for m in STANDARD}, imp="zombie-imp", audioop="audioop-lts", cgi="legacy-cgi",
                  cgitb="legacy-cgi", distutils="setuptools")

    def test_the_three_tables_agree(self):
        scan, warn, autopep = load("runtime_module_scan"), load("parse_warn"), load("autopep_merge")
        self.assertEqual(autopep.PACKAGE, self.EXPECT)
        for mod, pkg in self.EXPECT.items():
            with self.subTest(module=mod):
                self.assertEqual(scan.package_for(mod, "uv"), pkg)
                if mod in warn.SKIP:
                    self.assertIn(mod, ("imp", "uu", "distutils"))
                else:
                    self.assertEqual(warn.TRANSLATIONS[mod], pkg)

    def test_a_name_left_out_of_the_package_advice_is_explained_by_the_hint(self):
        scan, old = load("runtime_module_scan"), load("old_python")
        for name in scan._NO_PACKAGE:
            self.assertTrue(name in old.OLD or name in old.PY2 or name in old.NEW, name)

    def test_autopep723_names_become_packages_or_are_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.txt").write_text('# /// script\n# dependencies = [\n#     "chunk",\n#     "requests",\n'
                                        '#     "urllib2",\n#     "zz_not_there",\n# ]\n# ///\n', encoding="utf-8")
            # A Python without chunk stands in for 3.13 and newer.
            code = ("import sys, importlib.util as u\nreal = u.find_spec\nu.find_spec = lambda n: None if n == 'chunk' else real(n)\n"
                    "sys.path.insert(0, %r)\nimport autopep_merge\nsys.argv = ['x', 'a.txt', 'r.txt']\n"
                    "autopep_merge.main()\n" % str(TOOLS))
            r = subprocess.run([sys.executable, "-c", code], cwd=d, capture_output=True, text=True)
            self.assertEqual(Path(d, "r.txt").read_text(encoding="utf-8").split(),
                             ["standard-chunk", "requests", "zz_not_there"], r.stdout + r.stderr)
            self.assertIn("left out, no package has it: urllib2", r.stdout)

    @unittest.skipIf(sys.version_info >= (3, 13), "this Python has no chunk module")
    def test_autopep723_names_that_this_python_still_has_are_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.txt").write_text('#     "chunk",\n#     "requests",\n', encoding="utf-8")
            subprocess.run([sys.executable, str(TOOLS / "autopep_merge.py"), "a.txt", "r.txt"], cwd=d, check=True, capture_output=True)
            self.assertEqual(Path(d, "r.txt").read_text(encoding="utf-8").split(), ["requests"])


class Batch(unittest.TestCase):
    def setUp(self):
        self.bat = (REPO / "run_setup.bat").read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")

    def _sub(self, label):
        i = self.bat.index("\n:%s\n" % label)
        return self.bat[i:self.bat.index("\nexit /b 0\n:", i)]

    def test_the_payloads_match_their_sources_and_fit_the_line_limit(self):
        for var, name in (("HP_OLD_PYTHON", "old_python"), ("HP_SYNTAX_AGE", "syntax_age")):
            with self.subTest(var=var):
                line = next(x for x in self.bat.splitlines() if x.startswith('set "%s=I' % var))
                self.assertLessEqual(len(line), 8191)
                self.assertEqual(base64.b64decode(line.split("=", 1)[1].rstrip('"')), (TOOLS / (name + ".py")).read_bytes())

    def test_the_hint_reads_every_run_and_comes_before_the_general_advice(self):
        self.assertIn('\nif not defined HP_OLDPY_THIS_RUN call :old_python_hint "%~2"\n', self._sub("scan_runtime_missing_module"))
        i = self.bat.index("\n:hint_check_mod\n")
        block = self.bat[i:self.bat.index("\n:hint_cleanup\n", i)]
        self.assertLess(block.index("call :old_python_hint"), block.index("goto :hint_cleanup"))
        self.assertLess(block.index("goto :hint_cleanup"), block.index("findstr"))

    def test_the_package_in_the_exe_advice_does_not_depend_on_what_is_installed(self):
        body = self._sub("hint_module_package")
        code = re.search(r'-c "([^"]+)" > "~hint_mod.txt"', body).group(1)
        with tempfile.TemporaryDirectory() as d:
            for name, expected in (("telnetlib", "telnetlib standard-telnetlib"), ("json", "json json"), ("a&b", "")):
                r = subprocess.run([sys.executable, "-c", code], env=dict(os.environ, HP_HINT_MOD=name), capture_output=True, text=True)
                Path(d, "m.txt").write_text(r.stdout, encoding="utf-8")
                r = subprocess.run([sys.executable, str(TOOLS / "runtime_module_scan.py"), "--packages", "m.txt", "uv"], cwd=d,
                                   capture_output=True, text=True)
                self.assertEqual(r.stdout.strip(), expected)

    def test_only_a_module_name_is_taken_from_the_error_of_the_exe(self):
        i = self.bat.index("\n:hint_hidden_import\n")
        lines = self.bat[i:].splitlines()
        self.assertIn("No module named ''([\\w.]+)''", lines[2])
        # :log echoes unquoted, so the placeholder of an error without a name must not reach it.
        self.assertEqual(lines[3], 'if "%HP_HINT_MOD%"=="<module>" goto :hint_check_name_clash')

    def test_code_for_a_newer_python_is_not_called_a_syntax_error(self):
        body = self.bat[self.bat.index("\n:preflight_compile\n"):self.bat.index("\n:preflight_not_utf8\n")]
        self.assertLess(body.index('if "%HP_SYNTAX_AGE_RC%"=="2" goto :preflight_old_python'), body.index("has a syntax error and cannot run"))

    def test_another_python_in_the_uv_environment_is_seen_before_it_is_reused(self):
        self.assertLess(self.bat.index("\ncall :uv_env_other_python\n"), self.bat.index("uv: reusing existing .uv_env"))
        body = self._sub("uv_env_other_python")
        self.assertIn("if defined PVW_WORKSPACE exit /b 0", body)
        # The record goes first: a run that is stopped in between must not leave it for the next environment.
        self.assertLess(body.index('del /f /q "~environment.lock.txt"'), body.index('move "%HP_UV_ENV_PATH%"'))
        self.assertIn('if exist "~environment.lock.txt" goto :uv_env_other_kept', body)

    def test_a_kept_environment_is_not_recorded_as_built_for_the_new_python(self):
        # "Close the programs and run again" only works when the next run does not reuse the EXE of this one.
        self.assertIn('set "HP_UVENV_KEPT=1"', self._sub("uv_env_other_kept"))
        self.assertIn('if defined HP_UVENV_KEPT if "%HP_ENV_MODE%"=="uv" exit /b 0', self._sub("write_fast_hash"))

    def test_the_version_check_of_the_uv_environment(self):
        line = next(x for x in self.bat.splitlines() if "os.environ['PYSPEC']" in x)
        code = re.search(r'-c "([^"]+)"', line).group(1)
        here = "python=%d.%d" % sys.version_info[:2]
        # "python-3" in runtime.txt names no minor version, so any Python 3 environment fits it.
        major = ("python=%d" % sys.version_info[0], 0)
        for spec, rc in (major, ("python=%d" % (sys.version_info[0] - 1), 7), (here, 0), (here + ".99", 0), ("python=3.1", 7), ("python=3.1.4", 7), ("python>=3.1", 0), ("python==3.1", 0), ("python>=3.9,<3.10", 0)):
            with self.subTest(spec=spec):
                r = subprocess.run([sys.executable, "-c", code], env=dict(os.environ, PYSPEC=spec))
                self.assertEqual(r.returncode, rc)


if __name__ == "__main__":
    unittest.main()
