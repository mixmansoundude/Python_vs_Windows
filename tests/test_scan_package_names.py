"""README REQ-005.15 and .16: tools/scan_package_names.py puts the package name in place of an import name in the two
dependency scans (requirements.auto.txt of pipreqs, ~requirements.autopep.txt of autopep723), and run_setup.bat calls it on
each before the scan is used. The Windows run is row self.scan.names (tests/selfapps_scan_names.ps1). ASCII only.
"""
import base64
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "scan_package_names.py"
TABLE = ROOT / "tools" / "runtime_module_scan.py"
BATCH = ROOT / "run_setup.bat"


class Rename(unittest.TestCase):
    def run_tool(self, scan, requirements=None, local=(), fails=False):
        """(the scan file afterwards, the printed lines); the tool runs from the app folder, as the batch runs it."""
        with tempfile.TemporaryDirectory() as d:
            app = Path(d)
            (app / "~scan_package_names.py").write_bytes(TOOL.read_bytes())
            (app / "~table.py").write_bytes(TABLE.read_bytes())
            (app / "scan.txt").write_text(scan, encoding="utf-8")
            if requirements is not None:
                (app / "requirements.txt").write_text(requirements, encoding="utf-8")
            for name in local:
                (app / name).parent.mkdir(parents=True, exist_ok=True)
                (app / name).write_text("", encoding="ascii")
            p = subprocess.run([sys.executable, "~scan_package_names.py", "scan.txt", "~table.py", "requirements.txt"],
                               cwd=d, capture_output=True, text=True, timeout=60)
            self.assertEqual((p.returncode, bool(p.stderr)), (0, fails), p.stderr)
            return (app / "scan.txt").read_text(encoding="utf-8"), p.stdout.splitlines()

    def test_the_five_names_of_the_requirement(self):
        scan = "attr~=0.3.2\ndocx~=0.2.4\nfitz~=0.0.0\npptx\nskimage~=0.0\n"
        text, said = self.run_tool(scan)
        self.assertEqual(text, "attrs\npython-docx\npymupdf\npython-pptx\nscikit-image\n")
        self.assertEqual(said, ["attr attrs", "docx python-docx", "fitz pymupdf", "pptx python-pptx", "skimage scikit-image"])

    def test_the_wrong_package_s_version_goes_and_every_other_line_stays(self):
        text, said = self.run_tool("beautifulsoup4~=4.15.0\ndocx~=0.2.4\npython_dateutil~=4.0.0\nopenpyxl~=3.1.5\n")
        self.assertEqual(text, "beautifulsoup4~=4.15.0\npython-docx\npython_dateutil~=4.0.0\nopenpyxl~=3.1.5\n")
        self.assertEqual(said, ["docx python-docx"])

    def test_the_autopep723_format(self):
        head = '# /// script\n# requires-python = ">=3.13"\n# dependencies = [\n'
        text, said = self.run_tool(head + '#     "docx",\n#     "openpyxl",\n# ]\n# ///\n')
        self.assertEqual(text, head + '#     "python-docx",\n#     "openpyxl",\n# ]\n# ///\n')
        self.assertEqual(said, ["docx python-docx"])

    def test_a_package_the_user_already_lists_is_not_announced(self):
        text, said = self.run_tool("docx~=0.2.4\nfitz~=0.0.0\n", requirements="Python_Docx==1.1.2\npymupdf-fonts\n")
        self.assertEqual(text, "python-docx\npymupdf\n")
        self.assertEqual(said, ["fitz pymupdf"])

    def test_a_byte_order_mark_does_not_hide_the_first_requirement(self):
        self.assertEqual(self.run_tool("docx~=0.2.4\n", requirements="\ufeffpython-docx==1.1.2\n"), ("python-docx\n", []))

    def test_a_write_that_fails_leaves_the_scan_whole(self):
        # CodeRabbit, PR 608: a scan cut short would be copied to requirements.txt. A folder in the way makes the write fail.
        text, said = self.run_tool("docx~=0.2.4\nopenpyxl~=3.1.5\n", local=("~scan_package_names.tmp/x",), fails=True)
        self.assertEqual((text, said), ("docx~=0.2.4\nopenpyxl~=3.1.5\n", []))

    def test_two_modules_of_one_package_make_one_line(self):
        text, said = self.run_tool("win32api\nwin32con\nrequests\n")
        self.assertEqual(text, "pywin32\nrequests\n")
        self.assertEqual(said, ["win32api pywin32"])

    def test_the_program_s_own_module_and_the_standard_library_keep_their_names(self):
        text, said = self.run_tool("docx\ngit\n", local=("docx.py",))
        self.assertEqual((text, said), ("docx\ngitpython\n", ["git gitpython"]))
        # a deeper one too, as autopep_merge.py reads it, but not one in a folder that is not the program's (CodeRabbit, PR 608)
        text, said = self.run_tool("docx\ngit\n", local=(
            "src/lib/docx.py", "venv/git.py", ".uv_env/git.py", "~x/git.py", "my-env/Lib/site-packages/git/__init__.py"))
        self.assertEqual((text, said), ("docx\ngitpython\n", ["git gitpython"]))
        if sys.version_info < (3, 13):  # 3.13 dropped cgi
            self.assertEqual(self.run_tool("cgi\n"), ("cgi\n", []))

    def test_a_module_inside_an_environment_of_any_name_does_not_count(self):
        # CodeRabbit, PR 628: an environment holds installed packages, not the program's modules, whatever its folder is called.
        for local in (("tutorial-env/pyvenv.cfg", "tutorial-env/Include/git.py"), ("git/pyvenv.cfg",),
                      ("git/conda-meta/history",)):
            with self.subTest(local=local):
                self.assertEqual(self.run_tool("git\n", local=local), ("gitpython\n", ["git gitpython"]))
        for local in (("git/__init__.py",), ("git/helpers.py",)):  # the program's own folder, with or without __init__.py
            with self.subTest(local=local):
                self.assertEqual(self.run_tool("git\n", local=local), ("git\n", []))

    def test_a_missing_scan_or_table_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            for args in (["none.txt", str(TABLE), "r.txt"], [str(TOOL), "none.py", "r.txt"], []):
                p = subprocess.run([sys.executable, str(TOOL)] + args, cwd=d, capture_output=True, text=True, timeout=60)
                self.assertEqual((p.returncode, p.stdout), (0, ""), args)
            self.assertEqual(list(Path(d).iterdir()), [])


class Batch(unittest.TestCase):
    def setUp(self):
        self.text = BATCH.read_bytes().decode("ascii", "replace").replace("\r\n", "\n")

    def test_the_payload_is_the_tool(self):
        line = re.search(r'^set "HP_SCAN_PACKAGE_NAMES=([A-Za-z0-9+/=]+)"$', self.text, re.M)
        self.assertIsNotNone(line, "no HP_SCAN_PACKAGE_NAMES payload")
        self.assertEqual(base64.b64decode(line.group(1)), TOOL.read_bytes().replace(b"\r\n", b"\n"))

    def test_each_scan_is_corrected_before_it_is_used(self):
        order = [self.text.index(x) for x in (
            'if "%HP_PIPREQS_PHASE_RESULT%"=="ok" if not defined HP_PIPREQS_AUTO_UNTRUSTED call :scan_package_names "requirements.auto.txt"',
            'copy /y "requirements.auto.txt" "requirements.txt"',
            'autopep723 check "%HP_ENTRY%" > "~requirements.autopep.txt"',
            'call :scan_package_names "~requirements.autopep.txt"',
            '"%HP_PY%" -I "~autopep_merge.py" "~requirements.autopep.txt" "requirements.txt"')]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
