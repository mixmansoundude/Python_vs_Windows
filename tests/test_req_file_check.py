"""README REQ-005.17 to .25: tools/req_file_check.py puts beginner mistakes in requirements.txt right before anything
reads the list: a file that Windows PowerShell saved as UTF-16 or Notepad as ANSI, and lines that name modules of Python itself. Found by the
real-world programs watermark_utf16_reqs and sales_report_stdlib_reqs (PR 612). The real runs are the rows of
tests/selfapps_req_file.ps1. ASCII only.
"""
import base64
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
TOOL = REPO / "tools" / "req_file_check.py"
MERGE = REPO / "tools" / "autopep_merge.py"
BATCH = REPO / "run_setup.bat"


def run_tool(data, extra=None):
    """Run the tool as the batch file does, in a folder with this requirements.txt. Return (bytes after, stdout, exit code)."""
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "requirements.txt"
        if data is not None:
            path.write_bytes(data)
        if extra:
            extra(Path(d))
        p = subprocess.run([sys.executable, "-I", str(TOOL)], cwd=d, capture_output=True, text=True, timeout=60)
        left = [f.name for f in Path(d).iterdir()
                if f.is_file() and f.name not in ("requirements.txt", "requirements.original.txt")]
        assert not left, left
        keep = Path(d) / "requirements.original.txt"
        if extra is None and data is not None:  # a changed file is kept as it was, an unchanged one is not copied
            changed = path.read_bytes() != data
            assert keep.exists() == changed and (not changed or keep.read_bytes() == data), (changed, keep.exists())
        return (path.read_bytes() if path.exists() else None), p.stdout, p.returncode


class Utf16(unittest.TestCase):
    TEXT = "# made on my PC\r\nsix==1.16.0\r\npandas>=2\r\n"

    def test_a_powershell_file_becomes_utf8_with_the_same_lines(self):
        for encoding, mark in (("utf-16-le", b"\xff\xfe"), ("utf-16-be", b"\xfe\xff")):
            with self.subTest(encoding):
                after, said, code = run_tool(mark + self.TEXT.encode(encoding))
                self.assertEqual((after, code), (self.TEXT.encode("ascii"), 0))
                self.assertIn("saved as UTF-16", said)
                self.assertIn("saved it again as UTF-8, with the same lines", said)
                self.assertIn("pip freeze | Out-File -Encoding ascii requirements.txt", said)

    def test_letters_outside_ascii_survive(self):
        text = "six  # f\u00fcr \u6570\u636e\r\n"
        self.assertEqual(run_tool(b"\xff\xfe" + text.encode("utf-16-le"))[0], text.encode("utf-8"))

    def test_a_file_an_earlier_setup_damaged_is_read_again(self):
        """The dependency scan used to add its finds as plain bytes behind the UTF-16 text."""
        with tempfile.TemporaryDirectory() as d:
            req, scan = Path(d) / "requirements.txt", Path(d) / "scan.txt"
            req.write_bytes(b"\xff\xfe" + "six==1.16.0\r\n".encode("utf-16-le"))
            scan.write_text('# dependencies = [\n#     "colorama",\n# ]\n', encoding="ascii")
            subprocess.run([sys.executable, str(MERGE), str(scan), str(req)], check=True, capture_output=True, timeout=60)
            damaged = req.read_bytes()
        self.assertTrue(damaged.endswith(b"colorama\n") and damaged.startswith(b"\xff\xfe"), damaged)
        self.assertEqual(run_tool(damaged)[0].split(), [b"six==1.16.0", b"colorama"])

    def test_letters_whose_bytes_look_like_ascii_survive_at_the_end_of_the_file(self):
        """U+6570 is the two bytes "pe", and no line ending follows it."""
        text = "six\r\n./\u6570"
        self.assertEqual(run_tool(b"\xff\xfe" + text.encode("utf-16-le"))[0], text.encode("utf-8"))

    def test_letters_whose_bytes_hold_a_line_end_are_not_taken_for_added_lines(self):
        """U+4E0A U+0A38 are the four bytes "\\nN8\\n", and no line ending follows them (CodeRabbit on PR 615)."""
        text = "six==1.16.0\r\n# note \u4e0a\u0a38"
        self.assertEqual(run_tool(b"\xff\xfe" + text.encode("utf-16-le"))[0], text.encode("utf-8"))

    def test_a_file_that_is_not_utf16_after_its_mark_is_left_alone(self):
        for data in (b"\xff\xfes\0i\0x\0\xe9", b"\xff\xfe\0\0s\0\0\0", b"\xff\xfe\x00\xd8x\0"):
            with self.subTest(data):
                after, said, code = run_tool(data)
                self.assertEqual((after, code), (data, 0))
                self.assertIn("[WARN] requirements.txt cannot be read", said)
                self.assertIn("Encoding: UTF-8", said)


class Ansi(unittest.TestCase):
    TEXT = "# d\u00e9pendances \u2013 mon programme\r\nsix==1.16.0  # test\u00e9e\r\n"

    def test_a_notepad_ansi_file_becomes_utf8_with_the_same_lines(self):
        after, said, code = run_tool(self.TEXT.encode("cp1252"))
        self.assertEqual((after, code), (self.TEXT.encode("utf-8"), 0))
        self.assertIn("saved in the Windows (ANSI) encoding", said)
        self.assertIn("saved it again as UTF-8, with the same lines", said)
        self.assertIn("kept as requirements.original.txt", said)

    def test_a_utf8_file_with_the_same_letters_is_left_alone(self):
        for data in (self.TEXT.encode("utf-8"), b"\xef\xbb\xbf" + self.TEXT.encode("utf-8")):
            self.assertEqual(run_tool(data), (data, "", 0))

    def test_a_file_with_a_zero_byte_is_no_text_file_and_stays(self):
        after, said, code = run_tool(b"six\xe9\0\n")
        self.assertEqual((after, code), (b"six\xe9\0\n", 0))
        self.assertIn("[WARN] requirements.txt cannot be read", said)

    def test_an_ansi_file_that_also_names_a_module_of_python(self):
        after, said, _ = run_tool(b"# caf\xe9\r\nos\r\nsix\r\n")
        self.assertEqual(after, b"# caf\xc3\xa9\r\n# os\r\nsix\r\n")
        self.assertLess(said.index("(ANSI)"), said.index("os (line 2)"))


class KeptFile(unittest.TestCase):
    def test_an_earlier_copy_is_never_overwritten(self):
        def earlier(d):
            (d / "requirements.original.txt").write_bytes(b"first\n")
        with tempfile.TemporaryDirectory() as d:
            earlier(Path(d))
            (Path(d) / "requirements.txt").write_bytes(b"os\nsix\n")
            p = subprocess.run([sys.executable, "-I", str(TOOL)], cwd=d, capture_output=True, text=True, timeout=60)
            self.assertEqual((Path(d) / "requirements.original.txt").read_bytes(), b"first\n")
            self.assertEqual((Path(d) / "requirements.txt").read_bytes(), b"# os\nsix\n")
        self.assertEqual(p.returncode, 0)
        self.assertNotIn("kept as requirements.original.txt", p.stdout, "nothing was copied this time")

    def test_no_copy_means_no_change(self):
        after, said, code = run_tool(b"os\nsix\n", extra=lambda d: (d / "requirements.original.txt").mkdir())
        self.assertEqual((after, said, code), (b"os\nsix\n", "", 3))


class OwnModules(unittest.TestCase):
    def test_before_python_310_the_modules_in_the_dlls_folder_count_too(self):
        """On Windows select, unicodedata and winsound are .pyd files in DLLs, not files in Lib."""
        spec = importlib.util.spec_from_file_location("req_file_check", str(TOOL))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "DLLs").mkdir()
            for name in ("select.pyd", "unicodedata.pyd", "libffi-7.dll"):
                (Path(d) / "DLLs" / name).write_bytes(b"")
            old = SimpleNamespace(builtin_module_names=("sys",), base_prefix=d)  # no stdlib_module_names
            with mock.patch.object(tool, "sys", old):
                own = tool.own_modules()
        self.assertTrue({"sys", "os", "select", "unicodedata"} <= own, sorted({"sys", "os", "select", "unicodedata"} - own))

    def test_a_package_spelled_with_a_dot_is_not_taken_for_a_module_of_python(self):
        """PyPI reads importlib.metadata as importlib-metadata, a real backport."""
        for line in (b"importlib.metadata==6.7.0", b"importlib.resources", b"Typing.Extensions>=4", b"email.validator"):
            with self.subTest(line):
                self.assertEqual(run_tool(line + b"\n"), (line + b"\n", "", 0))

    def test_only_the_lines_that_name_python_s_own_modules_get_a_hash(self):
        after, said, code = run_tool(b"pandas>=2.0\r\nxlsxwriter\r\nos\r\n  tkinter  # the window\r\npathlib==1.0.1\r\nos.path\r\nSys")
        self.assertEqual(after, b"pandas>=2.0\r\nxlsxwriter\r\n# os\r\n#   tkinter  # the window\r\n# pathlib==1.0.1\r\n"
                                b"# os.path\r\n# Sys")
        self.assertEqual(code, 0)
        self.assertIn("os (line 3), tkinter (line 4), pathlib (line 5), os.path (line 6), Sys (line 7)", said)
        self.assertIn("nothing to install for them", said)
        self.assertIn("You can delete these lines.", said)

    def test_other_lines_are_left_byte_for_byte(self):
        for line in (b"six", b"os-sys", b"DateTime==5.5", b"importlib-metadata", b"# os", b"-r os.txt", b"--index-url https://x/os",
                     b'dataclasses==0.8; python_version < "3.7"', b"typing @ https://x/typing.whl", b"typing_extensions", b"tk",
                     b"json=2.0.9=py_0", b"./os", b"os \\", b"os==1.0\\", b"typing==3.10.0.0 --hash=sha256:0a", b"\xc3\xa9t\xc3\xa9", b""):
            with self.subTest(line):
                self.assertEqual(run_tool(line + b"\n"), (line + b"\n", "", 0))

    def test_a_continued_line_is_left_alone_with_the_lines_it_takes_in(self):
        after, _, _ = run_tool(b"--only-binary \\\n    typing\nsix==1.16.0 \\\n  --hash=sha256:0a\n# a note \\\nos\n")
        self.assertEqual(after, b"--only-binary \\\n    typing\nsix==1.16.0 \\\n  --hash=sha256:0a\n# a note \\\n# os\n")

    def test_a_second_run_changes_nothing_and_says_nothing(self):
        after, _, _ = run_tool(b"\xef\xbb\xbfos\nsix\n")
        self.assertEqual(after, b"\xef\xbb\xbf# os\nsix\n")
        self.assertEqual(run_tool(after), (after, "", 0))

    def test_both_mistakes_in_one_file(self):
        after, said, _ = run_tool(b"\xff\xfe" + "six\r\nos\r\n".encode("utf-16-le"))
        self.assertEqual(after, b"six\r\n# os\r\n")
        self.assertLess(said.index("saved as UTF-16"), said.index("os (line 2)"))

    def test_a_python_without_the_list_of_its_modules(self):
        """sys.stdlib_module_names came with Python 3.10."""
        code = ("import sys, runpy\nsys.path.insert(0, %r)\n"
                "if hasattr(sys, 'stdlib_module_names'): del sys.stdlib_module_names\n"
                "import req_file_check as r\nown = r.own_modules()\n"
                "print([n for n in ('os', 'sys', 'json', 'csv', 'pathlib', 'six', 'pandas') if r.is_own(n, own)])\n"
                % str(TOOL.parent))
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.stdout.strip(), "['os', 'sys', 'json', 'csv', 'pathlib']", p.stderr)


class Failures(unittest.TestCase):
    def test_no_file_is_fine(self):
        self.assertEqual(run_tool(None), (None, "", 0))

    def test_a_file_that_cannot_be_read_is_an_error_and_not_a_quiet_pass(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "requirements.txt").mkdir()  # open() fails with an OSError other than "not found"
            p = subprocess.run([sys.executable, "-I", str(TOOL)], cwd=d, capture_output=True, text=True, timeout=60)
        self.assertEqual((p.stdout, p.returncode), ("", 3))

    def test_a_file_that_cannot_be_replaced_stays_as_it_was(self):
        after, said, code = run_tool(b"os\nsix\n", extra=lambda d: (d / "~req_file_check.tmp").mkdir())
        self.assertEqual((after, said, code), (b"os\nsix\n", "", 3), "nothing is claimed that did not happen")


class Batch(unittest.TestCase):
    def setUp(self):
        self.text = BATCH.read_bytes().decode("ascii", "replace").replace("\r\n", "\n")

    def test_the_payload_is_the_tool(self):
        line = re.search(r'^set "HP_REQ_FILE_CHECK=([A-Za-z0-9+/=]+)"$', self.text, re.M)
        self.assertIsNotNone(line, "no HP_REQ_FILE_CHECK payload")
        self.assertEqual(base64.b64decode(line.group(1)), TOOL.read_bytes().replace(b"\r\n", b"\n"))

    def test_the_file_is_checked_before_the_lists_are_read(self):
        start = self.text.index("\n:dep_merge_inputs\n")
        check = self.text.index('if exist "requirements.txt" call :req_file_check\n', start)
        self.assertLess(check, self.text.index("call :dm_join_lines", start))
        self.assertLess(check, self.text.index("\n:dm_merge\n", start))

    def test_the_report_is_shown_and_logged_with_type(self):
        start = self.text.index("\n:req_file_check\n")
        block = self.text[start:self.text.index("\nexit /b 0", start)]
        self.assertIn('"%HP_PY%" -I "~req_file_check.py" > "~req_file_check.txt" 2>> "%LOG%"', block)
        self.assertIn('\ntype "~req_file_check.txt"\n', block)
        self.assertIn('type "~req_file_check.txt" >> "%LOG%"', block)


if __name__ == "__main__":
    unittest.main()
