"""PR 581 ([HINT][NAME_CLASH]): the rename hint of :hint_check_name_clash in run_setup.bat prints only for a file that
imports its own name.

Python's "partially initialized module 'X' from '...\\X.py'" also comes from an ordinary circular import between two
files of a program (alpha.py and beta.py importing each other), where renaming nothing would help (CodeRabbit, PR 581).
The PowerShell command that decides is cut out of run_setup.bat as text and run with pwsh in a scratch folder, so the
test runs the real line; without pwsh only the text checks run.
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BATCH = REPO / "run_setup.bat"
PWSH = shutil.which("pwsh")

SHADOW_ERR = ("AttributeError: partially initialized module 'qrcode' from "
              "'C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\_MEI000019d42\\qrcode.py' has no attribute 'QRCode' "
              "(most likely due to a circular import).\n")
# `from qrcode import QRCode` in qrcode.py: the frozen EXE puts the path in parentheses after the message instead
FROM_ERR = ("ImportError: cannot import name 'QRCode' from partially initialized module 'qrcode' "
            "(most likely due to a circular import) "
            "(C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\_MEI000019d42\\qrcode.py)\n")
FROM_CIRCULAR_ERR = ("ImportError: cannot import name 'VALUE' from partially initialized module 'alpha' "
                     "(most likely due to a circular import) (C:\\Users\\me\\app\\alpha.py)\n")
CIRCULAR_ERR = ("AttributeError: partially initialized module 'alpha' from "
                "'C:\\Users\\me\\app\\alpha.py' has no attribute 'VALUE' (most likely due to a circular import).\n")


def clash_command():
    text = BATCH.read_text(encoding="ascii")
    sec = text[text.index("\n:hint_check_name_clash"):]
    line = next(ln for ln in sec.splitlines() if ln.startswith('for /f "usebackq delims=" %%C in (`powershell'))
    m = re.search(r'-Command "(.*)"`\) do set "HP_HINT_CLASH=%%C"$', line)
    return m.group(1)


class NameClashText(unittest.TestCase):
    def test_the_command_is_found_and_reads_the_file_it_names(self):
        cmd = clash_command()
        self.assertIn("partially initialized module", cmd)
        self.assertIn("Test-Path -LiteralPath $f", cmd)
        self.assertIn("'+$n+'\\b|from\\s+'+$n+'\\s+import\\b", cmd)

    def test_the_error_pattern_reads_both_wordings_of_the_message(self):
        # The first [regex]::Match of the command, read with Python's re (the pattern uses nothing the two engines read
        # differently), so the wording is checked on a host without pwsh too.
        pattern = re.search(r"\[regex\]::Match\(\$t,'((?:''|[^'])*)'\)", clash_command()).group(1).replace("''", "'")
        in_parentheses = FROM_ERR.replace("RUNNER~1", "Jo (work)")
        for err in (SHADOW_ERR, FROM_ERR, in_parentheses):
            with self.subTest(err=err):
                m = re.search(pattern, err)
                self.assertIsNotNone(m, pattern)
                self.assertEqual(m.groups(), ("qrcode", "qrcode"))


@unittest.skipUnless(PWSH, "pwsh not available")
class NameClashRuns(unittest.TestCase):
    def _run(self, files, err):
        with tempfile.TemporaryDirectory() as d:
            for name, body in files.items():
                (Path(d) / name).write_text(body, encoding="ascii")
            (Path(d) / "~exe_out.txt").write_text(err, encoding="ascii")
            env = dict(os.environ, HP_HINT_FILE="~exe_out.txt")
            proc = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", clash_command()], cwd=d,
                                  env=env, capture_output=True, text=True, timeout=60, check=False)
            # an empty answer must come from the detector, not from a PowerShell error (CodeRabbit, PR 581)
            self.assertEqual((proc.returncode, proc.stderr.strip()), (0, ""), proc.stderr)
            return proc.stdout.strip()

    def test_a_file_that_imports_its_own_name_is_named(self):
        self.assertEqual(self._run({"qrcode.py": "import qrcode\nqr = qrcode.QRCode()\n"}, SHADOW_ERR), "qrcode")

    def test_a_self_import_in_a_list_or_after_a_semicolon_is_named(self):
        # CodeRabbit, PR 581: both forms import the script itself too
        for body in ("import os, qrcode\nqr = qrcode.QRCode()\n", "import os; import qrcode\nqr = qrcode.QRCode()\n",
                     "import sys as s, qrcode\n", "from qrcode import QRCode\n"):
            with self.subTest(body=body):
                self.assertEqual(self._run({"qrcode.py": body}, SHADOW_ERR), "qrcode")

    def test_the_from_import_wording_names_the_file(self):
        body = "from qrcode import QRCode\nqr = QRCode()\n"
        self.assertEqual(self._run({"qrcode.py": body}, FROM_ERR), "qrcode")

    def test_two_files_that_import_names_from_each_other_are_not_called_a_name_clash(self):
        files = {"alpha.py": "from beta import shown\nVALUE = 1\n", "beta.py": "from alpha import VALUE\nshown = VALUE\n"}
        self.assertEqual(self._run(files, FROM_CIRCULAR_ERR), "")

    def test_a_hash_inside_a_string_does_not_hide_a_later_self_import(self):
        # CodeRabbit, PR 581: a # inside quotes is not a comment, so the import after the semicolon still counts
        for body in ("marker = '#'; import qrcode\nqrcode.QRCode()\n", 'marker = "#"; import qrcode\nqrcode.QRCode()\n',
                     # CodeRabbit, PR 581: a backslash-escaped quote does not end the string
                     "x = 'a\\'b #'; import qrcode\n", 'x = "a\\"b #"; import qrcode\n'):
            with self.subTest(body=body):
                self.assertEqual(self._run({"qrcode.py": body}, SHADOW_ERR), "qrcode")

    def test_a_self_import_inside_a_comment_is_not_a_self_import(self):
        # CodeRabbit, PR 581: a semicolon after a # is part of the comment
        files = {"alpha.py": "import beta\nx = 1  # note; import alpha\nVALUE = 1\n",
                 "beta.py": "import alpha\nprint(alpha.VALUE)\n"}
        self.assertEqual(self._run(files, CIRCULAR_ERR), "")

    def test_a_longer_name_that_starts_with_the_module_is_not_a_self_import(self):
        self.assertEqual(self._run({"qrcode.py": "import qrcodex\n"}, SHADOW_ERR), "")

    def test_two_files_that_import_each_other_are_not_called_a_name_clash(self):
        files = {"alpha.py": "import beta\nVALUE = 1\n", "beta.py": "import alpha\nprint(alpha.VALUE)\n"}
        self.assertEqual(self._run(files, CIRCULAR_ERR), "")

    def test_a_missing_hint_file_prints_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, HP_HINT_FILE="~exe_out.txt")
            proc = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", clash_command()], cwd=d,
                                  env=env, capture_output=True, text=True, timeout=60, check=False)
            self.assertEqual((proc.returncode, proc.stderr.strip(), proc.stdout.strip()), (0, "", ""), proc.stderr)


if __name__ == "__main__":
    unittest.main()
