"""README REQ-005.7.1 (Item 136 batch 3, merge_pdfs_pypdf2): uv cannot unpack an old source archive, pip can.

uv 0.14 refuses a source archive packed in the pre-POSIX tar format (PyPDF2 1.26.0 on PyPI: `Invalid tar file`,
`invalid tar identity`), while pip unpacks it. The uv branch of the dependency install keeps uv's output in
~uv_install.txt (and still copies it to the setup log); when the install fails and that output names `Invalid tar
file`, :uv_pip_tar_retry installs requirements.txt once more with the environment's own pip (the uv venv is made with
--seed, so pip is there). Only that error triggers the retry: a package that pip would build from source for minutes
(pandas==1.1.0 in merge_csv_pandas) never reaches pip. The behavior row is self.realworld.merge_pdfs_pypdf2 in
tests/selfapps_realworld_programs.ps1 (contract-uv lane); this file pins the lines a Linux run can read.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAT = ROOT / "run_setup.bat"


def _text():
    return BAT.read_text(encoding="utf-8", errors="replace")


def _label(text, name):
    """Body of :name up to the next label line."""
    m = re.search(r"(?m)^:%s\r?\n(.*?)(?=^:[A-Za-z_])" % re.escape(name), text, re.S)
    return m.group(1) if m else None


def _uv_install_block(text):
    i = text.find('"%HP_UV_EXE%" pip install --python "%HP_PY%" -r requirements.txt > "~uv_install.txt" 2>&1')
    return text[i:i + 1600] if i >= 0 else None


class UvInstallKeepsItsOutput(unittest.TestCase):
    def test_uv_output_goes_to_a_file_and_the_log(self):
        block = _uv_install_block(_text())
        self.assertIsNotNone(block, "the uv install of requirements.txt must write ~uv_install.txt")
        self.assertIn('if errorlevel 1 set "HP_UV_DEP_FAIL=1"', block)
        self.assertIn('type "~uv_install.txt" >> "%LOG%"', block)

    def test_failure_calls_the_retry_before_the_warning(self):
        block = _uv_install_block(_text())
        self.assertIsNotNone(block)
        call = block.find("if defined HP_UV_DEP_FAIL call :uv_pip_tar_retry")
        warn = block.find("uv pip install -r requirements.txt failed; some packages may be missing.")
        self.assertGreaterEqual(call, 0)
        self.assertGreater(warn, call)
        self.assertIn("if defined HP_UV_DEP_FAIL (", block)


class RetryOnlyOnTheTarError(unittest.TestCase):
    def setUp(self):
        self.body = _label(_text(), "uv_pip_tar_retry")
        self.assertIsNotNone(self.body, ":uv_pip_tar_retry is missing")

    def test_only_invalid_tar_file_reaches_pip(self):
        first = self.body.strip().splitlines()
        code = [l for l in first if not l.strip().lower().startswith("rem")]
        self.assertTrue(code[0].strip().startswith('findstr /c:"Invalid tar file" "~uv_install.txt"'), code[0])
        self.assertIn("|| exit /b 0", code[0])

    def test_pip_of_the_environment_installs_requirements(self):
        self.assertIn('"%HP_PY%" -m pip install -r requirements.txt >> "%LOG%" 2>&1', self.body)

    def test_success_clears_the_failure_and_logs(self):
        self.assertIn('set "HP_UV_DEP_FAIL="', self.body)
        self.assertIn("[INSTALL] REQ-005.7.2: pip installed requirements.txt.", self.body)
        self.assertIn("uv could not unpack a source archive, old tar format; pip gap fill from requirements.txt", self.body)

    def test_pip_failure_keeps_the_failure(self):
        fail = self.body.find("if errorlevel 1 (")
        clear = self.body.find('set "HP_UV_DEP_FAIL="')
        self.assertGreaterEqual(fail, 0)
        self.assertGreater(clear, fail)
        self.assertIn("exit /b 0", self.body[fail:clear])


class IndexSettingsKeepUv(unittest.TestCase):
    """README REQ-005.7.3 (CodeRabbit on PR #584): pip reads none of uv's index settings, so a run whose uv package index
    was changed (a private index, extra index or find-links) keeps the uv result instead of letting pip resolve the whole
    requirements.txt from its own default index."""

    NAMES = ("UV_INDEX_URL", "UV_DEFAULT_INDEX", "UV_INDEX", "UV_EXTRA_INDEX_URL", "UV_FIND_LINKS")

    def setUp(self):
        self.body = _label(_text(), "uv_pip_tar_retry")
        self.assertIsNotNone(self.body)

    def test_every_index_setting_is_checked_before_pip(self):
        m = re.search(r"for %%V in \(([^)]*)\) do if defined %%V set \"HP_UV_IDX=%%V\"", self.body)
        self.assertIsNotNone(m, "the retry must look at uv's index settings")
        self.assertEqual(tuple(m.group(1).split()), self.NAMES)
        guard = self.body.find("if defined HP_UV_IDX exit /b 0")
        pip = self.body.find('"%HP_PY%" -m pip install')
        self.assertGreaterEqual(guard, 0)
        self.assertLess(guard, pip, "the index guard must come before pip")

    def test_the_skip_is_logged_with_the_setting_name(self):
        self.assertIn("[INSTALL] REQ-005.7.3: %HP_UV_IDX% sets uv's package index, so pip is not used in its place.", self.body)

    def test_the_guard_comes_after_the_tar_check(self):
        tar = self.body.find('findstr /c:"Invalid tar file"')
        guard = self.body.find("for %%V in (")
        self.assertGreaterEqual(tar, 0)
        self.assertGreater(guard, tar)


if __name__ == "__main__":
    unittest.main()
