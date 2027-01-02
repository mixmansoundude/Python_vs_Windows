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

    def test_indented_line_under_a_plain_line_is_not_given_a_pass(self):
        # "pass" at that depth is the same "unexpected indent" again.
        new, fixed = self.follow("import os\n  !pip install pandas\nprint(os.name)\n", 2)
        self.assertEqual(new, "# !pip install pandas")
        self.assertTrue(compiles(fixed))
        self.assertIn("Delete line 2", self.run_hint("import os\n  !pip install pandas\nprint(os.name)\n"))

    def test_line_where_a_block_is_expected_gets_a_pass(self):
        # The copy lost the indentation: a comment there leaves the block empty.
        text = "try:\n    import os\nexcept ImportError:\n!pip install pandas\nprint(os.name)\n"
        new, fixed = self.follow(text, 4)
        self.assertEqual(new, "    pass  # !pip install pandas")
        self.assertTrue(compiles(fixed))

    def test_header_over_two_lines_gives_the_indentation_of_its_first_line(self):
        # The continuation line of a header is indented further, or not at all: neither is where the block starts.
        for text, line, want in (
                ("def names(first,\n          second):\n!pip install pandas\n    return first\n", 3,
                 "    pass  # !pip install pandas"),
                ("def f():\n    if (1 and\n2):\n!pip install x\n", 4, "        pass  # !pip install x")):
            with self.subTest(text=text):
                new, fixed = self.follow(text, line)
                self.assertEqual(new, want)
                self.assertTrue(compiles(fixed))

    def test_block_keeps_the_indentation_of_the_lines_below(self):
        # Four spaces would not match the lines below in a file indented with two spaces or with tabs.
        for text, line, want in (
                ("try:\n!pip install pandas\n  import pandas\nexcept ImportError:\n  pass\n", 2,
                 "  pass  # !pip install pandas"),
                ("if 1:\n\tif 2:\n!pip install x\n\t\tpass\n", 3, "\t\tpass  # !pip install x")):
            with self.subTest(text=text):
                new, fixed = self.follow(text, line)
                self.assertEqual(new, want)
                self.assertTrue(compiles(fixed))

    def follow_lines(self, text, first, last):
        """Replace the lines the hint names by the one line it prints."""
        out = self.run_hint(text)
        self.assertRegex(out, r"\*\*\* HINT: lines %d to %d are a command" % (first, last))
        plain = [x for x in out.splitlines() if x and not x.startswith("***")]
        self.assertEqual(len(plain), 1, out)
        lines = text.splitlines()
        lines[first - 1:last] = plain
        return plain[0], "\n".join(lines) + "\n", out

    def test_command_continued_over_lines_is_one_command(self):
        # Commenting only the first line leaves "matplotlib" behind: "unexpected indent".
        text = "!pip install pandas \\\n    matplotlib \\\n    seaborn\nimport os\n"
        new, fixed, out = self.follow_lines(text, 1, 3)
        self.assertEqual(new, "# !pip install pandas matplotlib seaborn")
        self.assertTrue(compiles(fixed))
        self.assertIn("Delete lines 1 to 3, or change them to this one line:", out)

    def test_continued_command_that_is_a_block_keeps_the_block_valid(self):
        text = "try:\n    import os\nexcept ImportError:\n    !pip install pandas \\\n        openpyxl\n"
        new, fixed, out = self.follow_lines(text, 4, 5)
        self.assertEqual(new, "    pass  # !pip install pandas openpyxl")
        self.assertTrue(compiles(fixed))
        self.assertIn("Change lines 4 to 5 to this one line:", out)
        self.assertNotIn("Delete line", out)

    def test_backslash_at_the_end_of_the_file_is_one_line(self):
        out = self.run_hint("!pip install pandas \\\n")
        self.assertIn("HINT: line 1 is a command", out)
        self.assertIn("\n# !pip install pandas\n", out)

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

    def test_one_line_docstring_gets_the_r_in_front_of_all_three_quotes(self):
        # Not ""r"...""": Python reads that, but it is not what the message says to do.
        for old, new, head in (
                ('    """Reads C:\\Users\\me\\data.csv."""', '    r"""Reads C:\\Users\\me\\data.csv."""', "def f():\n"),
                ("p = '''C:\\Users\\me'''", "p = r'''C:\\Users\\me'''", "n = 1\n"),
                ('p = """Path C:\\Users\\a "quoted" text"""', 'p = r"""Path C:\\Users\\a "quoted" text"""', "n = 1\n")):
            with self.subTest(old):
                got, fixed = self.follow(head + old + "\n", 2)
                self.assertEqual(got, new)
                self.assertTrue(compiles(fixed))

    def test_other_windows_path_on_the_line_gets_the_r_too(self):
        # "C:\temp\new" runs, but with a tab and a new line in it: the next run would fail for another reason.
        got, _ = self.follow('n = 1\ncopy("C:\\Users\\a", "C:\\temp\\new")\n', 2)
        self.assertEqual(got, 'copy(r"C:\\Users\\a", r"C:\\temp\\new")')
        # Strings that are already right, and ones that are no paths, stay as they are.
        got, _ = self.follow('n = 1\ncopy("C:\\Users\\a", r"C:\\temp\\new", "C:\\\\ok", "re:\\d+", "a\\nb")\n', 2)
        self.assertEqual(got, 'copy(r"C:\\Users\\a", r"C:\\temp\\new", "C:\\\\ok", "re:\\d+", "a\\nb")')

    def test_drive_path_with_a_one_letter_folder_gets_the_r_too(self):
        # "C:\a\test" runs, but with a bell and a tab in it. A text such as "A:\n\n" is no path and keeps its line breaks.
        for old, new in (('f("C:\\a\\data.csv", "C:\\Users\\me")', 'f(r"C:\\a\\data.csv", r"C:\\Users\\me")'),
                         ('copy("C:\\Users\\a", "C:\\a\\test", "A:\\n", "A:\\n\\n", "Q:\\t\\t")',
                          'copy(r"C:\\Users\\a", r"C:\\a\\test", "A:\\n", "A:\\n\\n", "Q:\\t\\t")')):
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
        # The r is not enough here: the line has a second mistake.
        self.assert_advice_without_a_changed_line('p = "C:\\Users\\a" x\n')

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
