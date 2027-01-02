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


def _pip_without_isolated(body):
    run = "\n".join(l for l in body.splitlines() if not re.search(r"(?i)\becho\b", l))
    return [l for l in run.splitlines() if " -m pip " in l and "--isolated" not in l]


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
        self.assertIn('"%HP_PY%" %HP_STD_SAFE% -m pip --isolated install -r requirements.txt >> "%LOG%" 2>&1', self.body)

    def test_success_clears_the_failure_and_logs(self):
        self.assertIn('set "HP_UV_DEP_FAIL="', self.body)
        self.assertIn("[INSTALL] REQ-005.7.2: pip installed requirements.txt.", self.body)
        self.assertIn("uv could not unpack a source archive, old tar format; pip gap fill from requirements.txt", self.body)

    def test_pip_failure_keeps_the_failure(self):
        fail = self.body.find('if not "%HP_PIP_RC%"=="0" (')
        clear = self.body.find('set "HP_UV_DEP_FAIL="')
        self.assertGreaterEqual(fail, 0)
        self.assertGreater(clear, fail)
        self.assertIn("exit /b 0", self.body[fail:clear])


class IndexSettingsKeepUv(unittest.TestCase):
    """README REQ-005.7.3 (CodeRabbit on PR #584): pip reads none of uv's index settings, so a run whose uv package index
    was changed (a private index, extra index or find-links) keeps the uv result instead of letting pip resolve the whole
    requirements.txt from its own default index."""

    # CodeRabbit's second review of PR #584 added UV_OFFLINE (pip would go online) and UV_CONFIG_FILE (an index in a file).
    NAMES = ("UV_INDEX_URL", "UV_DEFAULT_INDEX", "UV_INDEX", "UV_EXTRA_INDEX_URL", "UV_FIND_LINKS", "UV_OFFLINE",
             "UV_CONFIG_FILE")

    def setUp(self):
        self.body = _label(_text(), "uv_pip_tar_retry")
        self.assertIsNotNone(self.body)

    def test_every_index_setting_is_checked_before_pip(self):
        m = re.search(r"for %%V in \(([^)]*)\) do if defined %%V set \"HP_UV_IDX=%%V\"", self.body)
        self.assertIsNotNone(m, "the retry must look at uv's index settings")
        self.assertEqual(tuple(m.group(1).split()), self.NAMES)
        guard = self.body.find("if defined HP_UV_IDX exit /b 0")
        pip = self.body.find('"%HP_PY%" %HP_STD_SAFE% -m pip --isolated install')
        self.assertGreaterEqual(guard, 0)
        self.assertLess(guard, pip, "the index guard must come before pip")

    def test_the_skip_is_logged_with_the_setting_name(self):
        self.assertIn("[INSTALL] REQ-005.7.3: %HP_UV_IDX% configures uv, so pip is not used in its place.", self.body)

    def test_uv_config_files_are_checked_before_pip(self):
        # uv reads a uv.toml in the project, the user's and the system's config folder, and [tool.uv] in pyproject.toml.
        for needle in ('if not defined HP_UV_IDX if exist "uv.toml"',
                       'findstr /l /c:"[tool.uv" "pyproject.toml"',
                       'if exist "%APPDATA%\\uv\\uv.toml"',
                       'if exist "%PROGRAMDATA%\\uv\\uv.toml"'):
            with self.subTest(needle=needle):
                i = self.body.find(needle)
                self.assertGreaterEqual(i, 0, needle)
                self.assertLess(i, self.body.find("if defined HP_UV_IDX exit /b 0"))


class PipRunsIsolatedAndChecksItsCode(unittest.TestCase):
    """README REQ-005.7.4 and the exit code (CodeRabbit's second review of PR #584): pip runs with --isolated, so PIP_TARGET,
    PIP_INDEX_URL and pip.ini are not read (uv read none of them either), and only exit code 0 is a success: a crash leaves
    a negative code, which `if errorlevel 1` does not catch."""

    def setUp(self):
        self.body = _label(_text(), "uv_pip_tar_retry")
        self.assertIsNotNone(self.body)

    def test_pip_is_isolated(self):
        self.assertIn('"%HP_PY%" %HP_STD_SAFE% -m pip --isolated install -r requirements.txt >> "%LOG%" 2>&1', self.body)
        # CodeRabbit, PR 628: the old assertion let options stand between the interpreter and -m. The echo lines show the
        # command; they do not run it.
        self.assertEqual(_pip_without_isolated(self.body), [])

    def test_the_isolation_check_reads_commands_only(self):
        # CodeRabbit, PR 631: "--isolated" in a trailing rem hid an added pip command, an "& echo" after one hid it too,
        # and a rem line counted as a command.
        for added in ('"%HP_PY%" -m pip install x & rem --isolated', '"%HP_PY%" -m pip install x & echo done'):
            with self.subTest(added=added):
                self.assertEqual(len(_pip_without_isolated(added)), 1)
        for quiet in ("rem python -m pip install shows the command", 'echo  run: "%HP_PY%" -m pip install x',
                      'if defined HP_UV_IDX echo  run: "%HP_PY%" -m pip install x'):
            with self.subTest(quiet=quiet):
                self.assertEqual(_pip_without_isolated(quiet), [])

    def test_only_code_zero_clears_the_failure(self):
        lines = [l.strip() for l in self.body.splitlines()]
        i = lines.index('"%HP_PY%" %HP_STD_SAFE% -m pip --isolated install -r requirements.txt >> "%LOG%" 2>&1')
        self.assertEqual(lines[i + 1], 'set "HP_PIP_RC=%ERRORLEVEL%"')
        self.assertEqual(lines[i + 2], 'if not "%HP_PIP_RC%"=="0" (')
        self.assertNotIn("if errorlevel 1 (", self.body)

    def test_the_guard_comes_after_the_tar_check(self):
        tar = self.body.find('findstr /c:"Invalid tar file"')
        guard = self.body.find("for %%V in (")
        self.assertGreaterEqual(tar, 0)
        self.assertGreater(guard, tar)




class TellsTheUser(unittest.TestCase):
    """README REQ-005.7.5 and REQ-005.7.6 (the maintainer on PR 584): the window says when pip stood in for uv, how to do
    that install yourself, and, when a uv setting kept pip out, why: pip ignores uv's settings, so it could go online when uv
    is offline or install a public package in place of a private one. [INSTALL] lines never reach the window, so these are
    echo lines."""

    def setUp(self):
        self.body = _label(_text(), "uv_pip_tar_retry")
        self.assertIsNotNone(self.body)
        self.echoes = [l.strip() for l in self.body.splitlines() if re.search(r"(?i)\becho\b", l)]

    def test_a_pip_install_is_shown_with_the_command_to_repeat_it(self):
        ok = self.body.find('set "HP_UV_DEP_FAIL="')
        tail = self.body[ok:]
        self.assertRegex(tail, r"(?m)^echo  NOTE: uv could not unpack an old package archive, so pip installed requirements\.txt in its place\.")
        self.assertIn('echo  To install it again yourself: "%HP_PY%" -m pip install -r requirements.txt', tail)

    def test_a_kept_uv_says_why_and_the_risk(self):
        kept = [l for l in self.echoes if l.startswith("if defined HP_UV_IDX echo ")]
        text = "\n".join(kept)
        self.assertIn("pip was not tried in its place because %HP_UV_IDX% configures uv", text)
        self.assertIn("go online", text)
        self.assertIn("a public package in place of a private one", text)
        self.assertIn('"%HP_PY%" -m pip install -r requirements.txt', text)
        exit_at = self.body.find("if defined HP_UV_IDX exit /b 0")
        for line in kept:
            self.assertLess(self.body.find(line), exit_at, "the reason must print before the subroutine returns")


if __name__ == "__main__":
    unittest.main()
