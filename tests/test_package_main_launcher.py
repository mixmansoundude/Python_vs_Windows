"""REQ-002.31 and REQ-002.32: a folder with no top-level .py file and no pyproject.toml command, whose one package
folder has a __main__.py (the layout of PR #576's site_checker_pkg, started with python -m rpchecker), gets
run_<package>.py, which runs the package as python -m does and is used as the entry.

The behavior itself runs on Windows only (tests/selfapps_entry.ps1, rows self.entry.package_main and
self.entry.package_main.two). These checks read the files as text, so they run anywhere: the rows keep literal ids and
tags, run_setup.bat writes the file before it logs the Python file count and only when :pyproject_launcher made none,
the package name is checked as an identifier before any line expands it, and the launcher holds an import of the
package that PyInstaller can see (runpy names the package only as a string).
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BATCH = REPO / "run_setup.bat"


class PackageMainRows(unittest.TestCase):
    ROWS = (
        ("self.entry.package_main", "REQ-002.31,REQ-002.32"),
        ("self.entry.package_main.two", "REQ-002.31"),
        ("self.entry.package_main.unknown", "REQ-002.31"),
    )

    def setUp(self):
        self.text = (REPO / "tests" / "selfapps_entry.ps1").read_text(encoding="utf-8")

    def test_each_row_is_written_once_with_its_tag(self):
        for row_id, tag in self.ROWS:
            with self.subTest(row=row_id):
                pattern = re.compile(r"id\s*=\s*'%s'\s*\r?\n\s*req\s*=\s*'%s'" % (re.escape(row_id), re.escape(tag)))
                self.assertEqual(len(pattern.findall(self.text)), 1, row_id)

    def test_the_registry_names_every_row(self):
        doc = (REPO / "docs" / "agent-ndjson.md").read_text(encoding="utf-8")
        for row_id, _ in self.ROWS:
            with self.subTest(row=row_id):
                self.assertIn(row_id, doc)

    def test_the_readme_has_both_shalls(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        for req in ("REQ-002.31", "REQ-002.32"):
            with self.subTest(req=req):
                self.assertRegex(readme, r"- \*\*%s\*\* \[\w+\] The bootstrapper \*\*shall\*\*" % re.escape(req))


class PackageMainInBatch(unittest.TestCase):
    def setUp(self):
        self.text = BATCH.read_text(encoding="ascii")

    def test_the_launcher_is_made_after_the_pyproject_one_and_before_the_count_is_logged(self):
        pyproject = re.search(r'(?m)^if "%PYCOUNT%"=="0" call :pyproject_launcher\r?$', self.text)
        call = re.search(r'(?m)^if "%PYCOUNT%"=="0" if not defined HP_PSL_MADE call :package_main_launcher\r?$', self.text)
        count_log = self.text.index('call :log "[INFO] Python file count: %PYCOUNT%"')
        self.assertIsNotNone(call, "run_setup.bat must call :package_main_launcher when no .py file was counted")
        self.assertTrue(pyproject.start() < call.start() < count_log)

    def test_the_subroutine_exists_once(self):
        self.assertEqual(len(re.findall(r"(?m)^:package_main_launcher\r?$", self.text)), 1)

    def test_the_name_is_an_identifier_before_it_is_used(self):
        sub = self.text[self.text.index("\n:pml_candidate"):]
        check = sub.index('set HP_PML_NAME| findstr /x /r /c:"HP_PML_NAME=[A-Za-z_][A-Za-z0-9_]*"')
        copy = sub.index('set "HP_PML_PKG=%HP_PML_NAME%"')
        self.assertLess(check, copy)

    def test_a_keyword_name_makes_the_package_unknown(self):
        # CodeRabbit PR 582: import class.__main__ is a SyntaxError, so a keyword package must never get a launcher.
        sub = self.text[self.text.index("\n:pml_candidate"):]
        sub = sub[: sub.index("\n:pml_unknown")]
        loop = next(ln for ln in sub.splitlines() if ln.startswith("for %%K in ("))
        for kw in ("class", "import", "def", "None", "True", "async", "await", "lambda"):
            with self.subTest(keyword=kw):
                self.assertIn(" %s " % kw, loop.replace("(", "( ").replace(")", " )"))
        self.assertIn("goto :pml_unknown", loop)
        self.assertLess(sub.index("findstr /x /r"), sub.index("for %%K in ("))

    def test_hidden_package_folders_are_counted(self):
        # CodeRabbit PR 582: for /d skips hidden folders, so a hidden second package could leave the other looking
        # unique. dir /a:d lists every folder, hidden ones too.
        sub = self.text[self.text.index("\n:package_main_launcher"):]
        sub = sub[: sub.index("\n:pml_reserve")]
        self.assertNotRegex(sub, r"(?m)^for /d ")
        self.assertRegex(sub, r"(?m)^for /f \"delims=\" %%D in \('dir /b /a:d \"%HP_LOOK_IN%\.\" 2\^>nul'\) do ")

    def test_a_folder_the_exe_check_skips_makes_the_package_unknown(self):
        # CodeRabbit PR 582: the EXE reuse check (tools/fast_check.ps1) leaves out some folders, so a package in one
        # of them would be built once and then never rebuilt when it changes. dist is also where the EXE goes.
        ps = (REPO / "tools" / "fast_check.ps1").read_text(encoding="utf-8")
        line = next(ln for ln in ps.splitlines() if ln.startswith("$infraPattern = "))
        pattern = next(g for g in re.findall(r"\(([^()]*)\)", line) if "pycache" in g)
        names = [n for n in pattern.replace("\\.", ".").split("|") if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", n)]
        self.assertIn("dist", names)
        sub = self.text[self.text.index("\n:pml_candidate"):]
        sub = sub[: sub.index("\n:pml_unknown")]
        loop = next((ln for ln in sub.splitlines() if ln.startswith("for %%X in (")), "")
        for name in names:
            with self.subTest(folder=name):
                self.assertIn(" %s " % name, loop.replace("(", "( ").replace(")", " )"))
        self.assertIn("goto :pml_unknown", loop)
        self.assertLess(sub.index("findstr /x /r"), sub.index("for %%X in ("))

    def test_the_launcher_runs_the_package_and_lets_pyinstaller_see_it(self):
        self.assertIn('echo runpy.run_module("%HP_PML_PKG%", run_name="__main__", alter_sys=True)', self.text)
        self.assertIn("echo     import %HP_PML_PKG%.__main__", self.text)
        # The comment on the line nothing calls is the one the package screen shows in its starter.
        note = "  # never called; puts the package in the EXE"
        self.assertIn("echo def _pvw_bundle():" + note + " >> ", self.text)
        self.assertIn("as _pvw_main" + note, (REPO / "tools" / "preflight_check.py").read_text(encoding="ascii"))


if __name__ == "__main__":
    unittest.main()
