r"""tools/syntax_hint.py (HP_SYNTAX_HINT): the hint under a syntax error for two pasted lines, README REQ-021.18 and .19.

A "!pip install" line from a notebook or a chatbot answer, and a Windows path such as "C:\Users\..." in plain quotes,
ended with Python's own message only (real-world programs colab_pip_line and windows_path_escape, PR #612). The hint
names the line, says why it fails and prints the changed line. The advice itself is checked here: with the printed line
put in, the program compiles, or stops at another line. Windows rows: tests/selfapps_preflight.ps1.
"""
import ast
import base64
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "tools" / "syntax_hint.py"


def compiles(text):
    try:
        compile(text, "x", "exec")
    except SyntaxError:
        return False
    return True


class Hint(unittest.TestCase):
    def run_hint(self, text):
        data = text if isinstance(text, bytes) else text.encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "entry.py"
            entry.write_bytes(data)
            r = subprocess.run([sys.executable, "-I", str(SOURCE), str(entry)], capture_output=True, text=True)
            self.assertEqual(entry.read_bytes(), data, "the program must stay as it is")
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["entry.py"])
        self.assertEqual(r.stderr, "")
        r.stdout.encode("ascii")
        return r.stdout

    def follow(self, text, line):
        """Put in the line the hint prints, as the person would, and return it with the changed program."""
        out = self.run_hint(text)
        self.assertRegex(out, r"\*\*\* HINT: .*\bline %d\b" % line)
        plain = [x for x in out.splitlines() if x and not x.startswith("***")]
        self.assertEqual(len(plain), 1, out)
        lines = text.splitlines()
        lines[line - 1] = plain[0]
        return plain[0], "\n".join(lines) + "\n"


class PastedPip(Hint):
    def test_colab_line_names_the_line_the_reason_and_the_change(self):
        text = "!pip install pandas openpyxl\nimport os\nprint(os.name)\n"
        new, fixed = self.follow(text, 1)
        self.assertEqual(new, "# !pip install pandas openpyxl")
        self.assertTrue(compiles(fixed))
        out = self.run_hint(text)
        self.assertIn("not Python code", out)
        self.assertIn("run_setup.bat installs the packages", out)
        self.assertIn("Delete line 1", out)
        self.assertIn("requirements.txt", out)

    def test_other_ways_to_write_it(self):
        for cmd in ("%pip install pandas", "pip install pandas", "$ pip3 install pandas", "> pip install pandas",
                    "!pip3.11 install -q pandas", "python -m pip install pandas", "!python3 -m pip install 'pandas>=2'",
                    "py -m pip install pandas", "py -3.12 -m pip install pandas"):
            with self.subTest(cmd):
                new, fixed = self.follow("x = 1\n%s\nprint(x)\n" % cmd, 2)
                self.assertEqual(new, "# " + cmd)
                self.assertTrue(compiles(fixed))

    def test_only_line_of_a_block_keeps_the_block_valid(self):
        # Deleting it, or a plain comment, would leave an empty block: another syntax error.
        text = "try:\n    import os\nexcept ImportError:\n    !pip install pandas\n"
        new, fixed = self.follow(text, 4)
        self.assertEqual(new, "    pass  # !pip install pandas")
        self.assertTrue(compiles(fixed))
        self.assertNotIn("Delete line", self.run_hint(text))

    def test_line_is_found_the_way_python_counts_lines(self):
        # U+2028 and a form feed end a line for str.splitlines(), not for Python.
        for mark in ("\u2028", "\x0c", "\x85"):
            with self.subTest(mark):
                self.assertIn("\n# !pip install pandas\n",
                              self.run_hint("# a%sb\n!pip install pandas\n" % mark))
        self.assertIn("HINT: line 2 ", self.run_hint(b"x = 1\r!pip install pandas\r"))

    def test_declared_encoding_is_honored(self):
        head = b"# coding: cp1252\n# caf\xe9\n"
        self.assertIn("\n# !pip install pandas\n", self.run_hint(head + b"!pip install pandas\n"))
        self.assertIn('\np = r"C:\\Users\\a"\n', self.run_hint(head + b'p = "C:\\Users\\a"\n'))

    def test_other_errors_get_no_hint(self):
        for text in ("def f(:\n    pass\n", "print('a'\n", "!ls\n", "x = 1\n",
                     "s = 'pip install pandas'\ny = = 2\n", ""):
            with self.subTest(text):
                self.assertEqual(self.run_hint(text), "")


class PastedPath(Hint):
    def test_path_names_the_line_the_reason_and_the_change(self):
        text = 'import csv\n\ninput_file = "C:\\Users\\Maria\\Desktop\\contacts.csv"\n'
        new, fixed = self.follow(text, 3)
        self.assertEqual(new, 'input_file = r"C:\\Users\\Maria\\Desktop\\contacts.csv"')
        self.assertTrue(compiles(fixed))
        out = self.run_hint(text)
        self.assertIn("as the start of a special character", out)
        self.assertIn("letter r in front of the opening quote", out)

    def test_changed_line(self):
        for old, new in (("p = 'C:\\xampp\\htdocs'", "p = r'C:\\xampp\\htdocs'"),
                         ('p = "D:\\New folder\\a"', 'p = r"D:\\New folder\\a"'),
                         ('p = f"C:\\Users\\{n}\\a"', 'p = rf"C:\\Users\\{n}\\a"'),
                         ('p = b"C:\\xampp"', 'p = rb"C:\\xampp"'),
                         ('p = u"C:\\Users\\a"', 'p = r"C:\\Users\\a"'),
                         ('copy("C:\\Users\\a", "ok\\n", "C:\\Users\\b")', 'copy(r"C:\\Users\\a", "ok\\n", r"C:\\Users\\b")'),
                         ('p = "C:\\Users\\a\\\\"  # it\'s mine', 'p = r"C:\\Users\\a\\\\"  # it\'s mine')):
            with self.subTest(old):
                got, fixed = self.follow("n = 1\n" + old + "\n", 2)
                self.assertEqual(got, new)
                self.assertTrue(compiles(fixed))

    def test_two_lines_in_a_row_are_met_one_after_the_other(self):
        text = 'a = "C:\\Users\\a"\nb = "C:\\Users\\b"\n'
        _, once = self.follow(text, 1)
        self.assertIn("any other line like it", self.run_hint(text))
        _, twice = self.follow(once, 2)
        self.assertTrue(compiles(twice))

    def assert_advice_without_a_changed_line(self, text):
        out = self.run_hint(text)
        self.assertIn("letter r in front of the opening quote", out)
        self.assertEqual([x for x in out.splitlines() if x and not x.startswith("***")], [])

    def test_text_over_several_lines_gets_the_advice_only(self):
        self.assert_advice_without_a_changed_line('"""Reads files.\n\nUsage: C:\\Users\\me\n"""\nx = 1\n')

    def test_changed_line_that_would_not_run_is_not_shown(self):
        self.assert_advice_without_a_changed_line('p = """Path C:\\Users\\a "quoted" text"""\n')

    def test_accents_get_the_advice_only(self):
        # The console could show the accent as another character, and the line is there to be copied.
        self.assert_advice_without_a_changed_line('p = "C:\\Users\\Jos\u00e9\\a"\n')

    def test_file_that_cannot_be_read_is_silent(self):
        r = subprocess.run([sys.executable, "-I", str(SOURCE), "no such file.py"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (3, "", ""))


class CallSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bat = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")

    def test_hint_follows_pythons_message_inside_the_report(self):
        panel = self.bat[self.bat.index("echo *** [ERROR] REQ-021: Your Python program has a syntax error"):]
        panel = panel[:panel.index("echo *** Fix the syntax error shown above")]
        self.assertLess(panel.index('type "~preflight.err.txt" >> "%LOG%"'), panel.index("call :syntax_hint\n"))

    def test_hint_goes_to_the_console_and_the_log_and_is_cleaned_up(self):
        self.assertIn("\n:syntax_hint\n", self.bat)
        body = self.bat[self.bat.index("\n:syntax_hint\n"):]
        body = body[:body.index("\nexit /b 0\n", body.index('"%HP_PY%"'))]
        self.assertIn('call :emit_from_base64 "~syntax_hint.py" HP_SYNTAX_HINT', body)
        # Only a helper that this run has written is started, not a file left there by something else.
        self.assertIn('HP_SYNTAX_HINT\nif errorlevel 1 exit /b 0\n', body)
        self.assertIn('"%HP_PY%" -I "~syntax_hint.py" "%HP_ENTRY%" > "~syntax_hint.txt" 2>nul', body)
        self.assertIn('type "~syntax_hint.txt"\n', body)
        self.assertIn('type "~syntax_hint.txt" >> "%LOG%"', body)
        for name in ("~syntax_hint.py", "~syntax_hint.txt"):
            self.assertIn('del "%s"' % name, body)


class Payload(unittest.TestCase):
    def test_parses_on_old_pythons_and_is_ascii(self):
        ast.parse(SOURCE.read_bytes().decode("ascii"), feature_version=(3, 7))

    def test_embedded_base64_matches_source(self):
        bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'^set "HP_SYNTAX_HINT=([A-Za-z0-9+/=]+)"$', bat, re.M)
        self.assertIsNotNone(m, "HP_SYNTAX_HINT payload not found in run_setup.bat")
        self.assertLessEqual(len(m.group(0)), 8191)
        self.assertEqual(base64.b64decode(m.group(1)), SOURCE.read_bytes(),
                         "run: python tools/sync_payload.py HP_SYNTAX_HINT tools/syntax_hint.py")


if __name__ == "__main__":
    unittest.main()
