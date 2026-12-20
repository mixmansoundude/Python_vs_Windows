"""REQ-002.29: a folder with no top-level .py file whose pyproject.toml names one command in
[project.scripts] gets run_<command>.py, which is used as the entry.

The behavior itself runs on Windows only (tests/selfapps_entry.ps1, rows self.entry.pyproject_script
and self.entry.pyproject_script.two). These checks read the files as text, so they run anywhere:
the rows keep literal ids and tags (the trace scans read them as text), and run_setup.bat writes the
file before it logs the Python file count, so the count, the empty-folder branch and the cached-EXE
fast path all see the new file like any other .py file.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BATCH = REPO / "run_setup.bat"


class PyprojectLauncherRows(unittest.TestCase):
    ROWS = (
        ("self.entry.pyproject_script", "REQ-002.29"),
        ("self.entry.pyproject_script.two", "REQ-002.29"),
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


class PyprojectLauncherInBatch(unittest.TestCase):
    def setUp(self):
        self.text = BATCH.read_text(encoding="ascii")

    def test_the_launcher_is_made_before_the_count_is_logged(self):
        count_loop = self.text.index('do call :count_python "%%F"')
        count_log = self.text.index('call :log "[INFO] Python file count: %PYCOUNT%"')
        call = re.search(r'(?m)^if "%PYCOUNT%"=="0" call :pyproject_launcher\r?$', self.text)
        self.assertIsNotNone(call, "run_setup.bat must call :pyproject_launcher when no .py file was counted")
        self.assertTrue(count_loop < call.start() < count_log)

    def test_the_subroutine_exists_once(self):
        self.assertEqual(len(re.findall(r"(?m)^:pyproject_launcher\r?$", self.text)), 1)

    def test_it_reads_only_the_scripts_table(self):
        body = self.text[self.text.index("\n:pyproject_launcher"):]
        body = body[: body.index("\nexit /b 0", body.index("HP_PSL_MADE"))]
        self.assertIn(r"\[project\.scripts\]", body)
        # findstr's $ does not match before a bare LF, and a downloaded pyproject.toml is often LF only.
        for line in body.splitlines():
            if "findstr" in line:
                self.assertNotIn('$"', line, line)


if __name__ == "__main__":
    unittest.main()
