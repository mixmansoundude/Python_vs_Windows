"""Item 137: README shalls for behavior the tests already ran but the README never stated, and the rows that show them.

REQ-001.3 (the long steps of a run are announced) is `self.env.smoke.progress` in tests/selfapps_envsmoke.ps1. REQ-009.27 to
.30 (the PVW_PYTHON_EXE and PVW_WORKSPACE overrides) are the four `self.pvw.*` rows of tests/selfapps_pvw_overrides.ps1.
REQ-005.14 (the repair asks for a package by its own name) is `self.parse_warn.table`.

The judging functions of the two scripts run through a real pwsh on synthetic runs, one red case per comparison, so a judge
that cannot fail is found here and not by a green row (skipped where pwsh is absent). The console texts they look for are
read out of run_setup.bat.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from judge_support import PWSH, case, lines_of, live_bat, mutate, norm, run_cases  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BAT = REPO / "run_setup.bat"
ENVSMOKE = REPO / "tests" / "selfapps_envsmoke.ps1"
PVW = REPO / "tests" / "selfapps_pvw_overrides.ps1"
PARSEWARN = REPO / "tests" / "selfapps_parse_warn_table.ps1"

CREATE = "[INFO] Creating Python environment 'demo' -- this may take several minutes..."
INSTALL = "[INFO] Installing dependencies -- this may take a few minutes..."
BUILD = "[INFO] Building standalone executable -- this may take a minute or two..."
BUILT = "[INFO] PyInstaller produced dist\\demo.exe"
OVERRIDE = "[INFO] Python host: using super-user override PVW_PYTHON_EXE."
SMOKE = "[WARN] Interpreter smoke test failed (continuing)."
NOPY = "*** [ERROR] No Python interpreter is available; your program was not run and no EXE was built. ***"
PY = "C:\\w\\stage1\\.uv_env\\Scripts\\python.exe"
EXE_OK = "[INFO] EXE smokerun: exited 0 (ok)"
MARKED = "stage2-override-ok from-override-only-module\n"


def console(*lines):
    return "".join(line + "\n" for line in lines)


class TheMessagesExist(unittest.TestCase):
    def test_each_text_the_judges_look_for_is_a_live_line_of_the_batch_file(self):
        live = "\n".join(live_bat(lines_of(BAT.read_text(encoding="ascii"))))
        for text in (CREATE.replace("demo", "%ENVNAME%"), INSTALL, BUILD, BUILT.replace("demo", "%ENVNAME%"),
                     OVERRIDE, SMOKE, NOPY, EXE_OK):
            self.assertTrue(text in live, "no live line of run_setup.bat holds: " + text)


# README REQ-001.3 says "before": the announcement has to stand ahead of the first command of its own step. The row only
# orders the console messages, so it stays green when a message moves below its step but above the next message.
STEPS = (
    ("conda environment", "this may take several minutes...", r'call "%CONDA_BAT%" create '),
    ("dependency install", "Installing dependencies -- this may take a few minutes...",
     r'"%HP_PY%" %HP_STD_SAFE% -m pip install -r requirements\.txt|"%HP_UV_EXE%" pip install .*-r requirements\.txt|'
     r'call "%CONDA_BAT%" install .*%%P|call :conda_bulk_install'),
    ("EXE build", "Building standalone executable -- this may take a minute or two...",
     r'"%HP_PY%" %HP_STD_PYI% -m PyInstaller |"%HP_UV_EXE%" pip install .*\bpyinstaller\b|"%HP_PY%" %HP_STD_SAFE% -m pip install .*\bpyinstaller\b'),
)


def order_problems(bat_text):
    """One sentence for each step whose announcement does not stand ahead of the step's first command."""
    live = [ln.strip() for ln in live_bat(lines_of(bat_text))]
    found = []
    for step, message, command in STEPS:
        said = [i for i, ln in enumerate(live) if ln.startswith("call :log") and message in ln]
        ran = [i for i, ln in enumerate(live) if re.match(command, ln)]
        if len(said) != 1:
            found.append("%s: %d announcements, not one" % (step, len(said)))
        elif not ran:
            found.append("%s: no command of the step was found" % step)
        elif said[0] > ran[0]:
            found.append("%s: the announcement stands below %s" % (step, live[ran[0]]))
    return found


class TheAnnouncementsStandAheadOfTheirSteps(unittest.TestCase):
    def setUp(self):
        self.text = norm(BAT.read_text(encoding="ascii"))

    def test_the_batch_file_announces_each_step_before_it_starts(self):
        self.assertEqual(order_problems(self.text), [])

    def moved_below(self, message, command_start):
        """The batch file with the announcement cut out and put right after the first line that starts a command."""
        said = next(ln for ln in self.text.split("\n") if ln.strip().startswith("call :log") and message in ln)
        text = mutate(self.text, said + "\n", "")
        lines = text.split("\n")
        at = next(i for i, ln in enumerate(lines) if re.match(command_start, ln.strip()))
        lines.insert(at + 1, said)
        return "\n".join(lines)

    def test_an_announcement_moved_below_its_step_is_found(self):
        for step, message, command in STEPS:
            found = order_problems(self.moved_below(message, command))
            self.assertEqual(len(found), 1, "%s: %s" % (step, found))
            self.assertIn(step + ": the announcement stands below", found[0])

    def test_a_missing_announcement_is_found(self):
        for step, message, _ in STEPS:
            found = order_problems(self.text.replace(message, "working..."))
            self.assertEqual(found, ["%s: 0 announcements, not one" % step])


# The workspace.invalid run installs Miniconda into a PUBLIC folder of its own, which stayed on the runner afterwards. The
# removal uses Remove-Item because a native command here would change the exit code the step reads.
REMOVAL = "Remove-Item -LiteralPath $wsInvalidPublic -Recurse -Force -ErrorAction SilentlyContinue"
RUN_LINE = 'cmd /c "run_setup.bat > ~wsinvalid_bootstrap.log 2>&1"'


def scratch_folder_problems(text):
    text = norm(text)
    if text.count(REMOVAL) != 1:
        return ["$wsInvalidPublic is not removed exactly once"]
    run = text.find(RUN_LINE)
    if run < 0 or text.index(REMOVAL) < run:
        return ["$wsInvalidPublic is removed before the bootstrap that fills it has run"]
    return []


class TheScratchFolderOfTheRunIsRemoved(unittest.TestCase):
    def test_the_private_public_folder_is_removed_after_the_bootstrap(self):
        self.assertEqual(scratch_folder_problems(PVW.read_text(encoding="ascii")), [])

    def test_each_rule_can_fail(self):
        good = "New-Item $wsInvalidPublic\n" + RUN_LINE + "\nif (x) { " + REMOVAL + " }\n"
        self.assertEqual(scratch_folder_problems(good), [])
        self.assertTrue(any("not removed" in p for p in scratch_folder_problems(mutate(good, REMOVAL, "Write-Host ok"))))
        early = REMOVAL + "\n" + RUN_LINE + "\n"
        self.assertTrue(any("before the bootstrap" in p for p in scratch_folder_problems(early)))


class RowsAreTagged(unittest.TestCase):
    def test_each_row_names_its_shall_at_its_call_site(self):
        expected = (
            (ENVSMOKE, "self.env.smoke.progress", "REQ-001.3"),
            (PVW, "self.pvw.python_exe.valid", "REQ-009.27"),
            (PVW, "self.pvw.python_exe.invalid", "REQ-009.28"),
            (PVW, "self.pvw.workspace.valid", "REQ-009.29"),
            (PVW, "self.pvw.workspace.invalid", "REQ-009.30"),
        )
        for script, rid, req in expected:
            text = norm(script.read_text(encoding="ascii"))
            pattern = r"id\s*=\s*'%s'\n\s*req\s*=\s*'%s'" % (re.escape(rid), re.escape(req))
            self.assertIsNotNone(re.search(pattern, text), "%s has no tag %s in %s" % (rid, req, script.name))

    def test_the_name_table_row_names_the_shall(self):
        text = PARSEWARN.read_text(encoding="ascii")
        self.assertEqual(text.count("'REQ-007, REQ-005.14'"), 5)


def progress(name, text, conda=False):
    return case(name, "Get-ProgressProblems", Console=text, CondaSelected=conda)


PROGRESS_CASES = (
    ("good", console(INSTALL, BUILD, BUILT), False, []),
    ("good_conda", console(CREATE, INSTALL, BUILD, BUILT), True, []),
    ("no_exe", console(INSTALL, BUILD), False, ["no EXE was built"]),
    ("no_install", console(BUILD, BUILT), False, ["before the dependencies are installed"]),
    ("no_build", console(INSTALL, BUILT), False, ["before the EXE is built"]),
    ("install_late", console(BUILD, INSTALL, BUILT), False, ["comes after the build message"]),
    ("build_late", console(INSTALL, BUILT, BUILD), False, ["comes after the build"]),
    ("no_create", console(INSTALL, BUILD, BUILT), True, ["before the conda environment is created"]),
    ("create_late", console(INSTALL, CREATE, BUILD, BUILT), True, ["comes after the install message"]),
)


def valid(name, **change):
    args = dict(ExitCode=0, LogText=console(OVERRIDE, "Interpreter: " + PY, BUILT, EXE_OK), OverridePy=PY,
                RunText=MARKED, DepInOverride=True, DepInOwnEnv=False)
    args.update(change)
    return case(name, "Get-PyExeValidProblems", **args)


VALID_CASES = (
    (valid("good"), []),
    (valid("exit", ExitCode=1), ["exited with 1"]),
    (valid("no_override_line", LogText=console("Interpreter: " + PY, BUILT, EXE_OK)), ["override is used"]),
    (valid("other_interpreter", LogText=console(OVERRIDE, "Interpreter: C:\\x\\python.exe", BUILT, EXE_OK)),
     ["interpreter line"]),
    (valid("no_exe", LogText=console(OVERRIDE, "Interpreter: " + PY, EXE_OK)), ["no EXE was built"]),
    (valid("exe_failed", LogText=console(OVERRIDE, "Interpreter: " + PY, BUILT)), ["check run of the EXE"]),
    (valid("not_run", RunText=""), ["did not run"]),
    (valid("marker_missing", RunText="stage2-override-ok\n"), ["only the override interpreter has"]),
    (valid("dep_missing", DepInOverride=False), ["not installed with the override"]),
    (valid("dep_in_own_env", DepInOwnEnv=True), ["environment of the provider"]),
)


def invalid(name, **change):
    args = dict(LogText=console(OVERRIDE, SMOKE, NOPY), ExeCount=0, State="error")
    args.update(change)
    return case(name, "Get-PyExeInvalidProblems", **args)


INVALID_CASES = (
    (invalid("good"), []),
    (invalid("no_override_line", LogText=console(SMOKE, NOPY)), ["override is used"]),
    (invalid("no_smoke_warning", LogText=console(OVERRIDE, NOPY)), ["did not fail"]),
    (invalid("no_message", LogText=console(OVERRIDE, SMOKE)), ["no interpreter can be used"]),
    (invalid("built", ExeCount=1), ["an EXE was built"]),
    (invalid("state_ok", State="ok"), ["state error"]),
)


@unittest.skipUnless(PWSH, "pwsh not available")
class TheJudgesCanFail(unittest.TestCase):
    def check(self, script, fn, table):
        with tempfile.TemporaryDirectory() as tmp:
            got = run_cases(script, [fn], [c for c, _ in table], tmp)
        for c, wanted in table:
            found = got[c["name"]]
            self.assertEqual(len(found), len(wanted), "%s: %s" % (c["name"], found))
            for part, sentence in zip(wanted, found):
                self.assertIn(part, sentence, c["name"])

    def test_progress_messages(self):
        table = [(progress(name, text, conda), wanted) for name, text, conda, wanted in PROGRESS_CASES]
        self.check(ENVSMOKE, "Get-ProgressProblems", table)

    def test_python_override_taken(self):
        self.check(PVW, "Get-PyExeValidProblems", VALID_CASES)

    def test_python_override_that_does_not_run(self):
        self.check(PVW, "Get-PyExeInvalidProblems", INVALID_CASES)


if __name__ == "__main__":
    unittest.main()
