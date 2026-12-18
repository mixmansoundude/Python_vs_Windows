"""Item 134: the short Windows recipes of docs/lessons-uv-pyinstaller-recipe.md, and the script that runs them as written.

`tests/selfapps_uv_recipe.ps1` (contract-uv lane, gating) reads each recipe out of the doc, runs it under Windows PowerShell 5.1 against a
fictional PEP 723 program, and judges what it leaves behind: an EXE under the Python the header (or runtime.txt) asks for, holding the
pinned packages, built without running the program, without editing the user's files and without the bootstrapper.

This file does NOT judge the recipes in the doc: only the Windows run can say whether a recipe works, and the doc is free to change them
(that is what the page is for). It pins what the script assumes (its six literal row ids and their registry entries, the workflow step and
its uploads, its own exit codes, CRLF and ASCII), runs the script's judging functions through a real pwsh on synthetic runs that must each
be red for their own reason (skipped where pwsh is absent), and runs copies of the script with one comparison broken at a time, which must
change the verdict of the run built for it. Synthetic cases prove each rule can fail.
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import judge_support as js

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tests" / "selfapps_uv_recipe.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"
DOC = REPO / "docs" / "lessons-uv-pyinstaller-recipe.md"

ROW_IDS = [
    "self.uvrecipe.shape",
    "self.uvrecipe.header",
    "self.uvrecipe.pin",
    "self.uvrecipe.reqtxt",
    "self.uvrecipe.runtime",
    "self.uvrecipe.badruntime",
    "self.uvrecipe.short",
]
BUILD_ROWS = ROW_IDS[1:]
RECIPES = ["header", "reqtxt", "runtime", "short"]
JUDGES = ["Get-RecipeCode", "Get-ShapeProblems", "Get-BuildProblems", "Get-BadRuntimeProblems", "Get-PinProblems"]
BAD_RUNTIME_PHRASE = "runtime.txt names no Python version"
STEP_NAME = "Self-test: the uv + PyInstaller recipes of the lessons doc build an EXE (contract-uv only)"

GOOD_EXE_LINE = '{"minor": "3.13", "py": "3.13.1", "frozen": true, "pkgs": ["openpyxl=3.1.5", "pandas=2.2.3", "pyserial=3.5"]}'
GOOD_RECIPE = [
    "irm https://astral.sh/uv/install.ps1 | iex",
    "# a comment line is not a command and mentions 3.12 on purpose",
    '$py = (uv python find --managed-python --script solve_my_probs.py)',
    "uv venv --clear --python $py .venv",
    "uv pip install --python .venv -r solve_my_probs.py pyinstaller   # trailing comment about python 3.12 and run_setup",
    ".\\.venv\\Scripts\\pyinstaller.exe --clean --noconfirm --onefile solve_my_probs.py",
]


def script_text():
    return SCRIPT.read_text(encoding="ascii")


def doc_recipe(name):
    """The lines of the powershell fence after `<!-- recipe: NAME -->`, read the way the script reads them."""
    text = DOC.read_text(encoding="ascii")
    m = re.search(r"<!-- recipe: %s -->\s*```powershell\r?\n(.*?)\r?\n```" % re.escape(name), text, re.S)
    return m.group(1).splitlines() if m else []


def good_bad_runtime(**over):
    args = dict(RecipeRc=1, TimedOut=False, VenvExists=False, BuildExists=False, SentinelExists=False, FilesIntact=True,
                LogText="At ~recipe.ps1:2 char:1\nruntime.txt names no Python version")
    args.update(over)
    return args


def good_build(**over):
    args = dict(RecipeName="header", ExeExists=True, SentinelAfterBuild=False, SentinelAfterExe=True, UserFilesUnchanged=True,
                ExtraFiles=[], ExeLine=GOOD_EXE_LINE, WantMinors=["3.12", "3.13"], WantPackages=["openpyxl=3.1.", "pandas=2.2.", "pyserial=3."])
    args.update(over)
    return args


def good_shape(**over):
    args = dict(RecipeName="header", Code=list(GOOD_RECIPE))
    args.update(over)
    return args


def shape_with(lines, name="header"):
    return js.case("shape", "Get-ShapeProblems", RecipeName=name, Code=lines)


class StaticPins(unittest.TestCase):
    """What the script, the workflow and the registry must keep saying."""

    def test_the_script_is_ascii_with_crlf(self):
        raw = SCRIPT.read_bytes()
        raw.decode("ascii")
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""), "tests/*.ps1 are CRLF in the working tree")

    def test_every_row_id_is_a_literal_at_its_call_site(self):
        # tools/check_ndjson_registry.py reads `id = '...'` as text, so a shared variable would hide the row
        text = script_text()
        self.assertEqual(text.count("Write-RecipeRow -Id '%s' -Pass ($shapePass)" % "self.uvrecipe.shape") + text.count("-Id 'self.uvrecipe.shape' -Pass $shapePass"), 1)
        for rid in BUILD_ROWS:
            self.assertEqual(text.count("-Id '%s' -Pass $true" % rid), 1, "%s has no skip row for a non-Windows host" % rid)
            self.assertEqual(text.count("-Id '%s' -Pass (" % rid), 1, "%s has no real row" % rid)
        found = set(re.findall(r"-Id '(self\.uvrecipe\.[a-z]+)'", text))
        self.assertEqual(found, set(ROW_IDS))

    def test_the_harness_gives_the_recipe_the_exit_code_of_its_last_native_command(self):
        # powershell.exe -File ends with 0 unless the script exits or throws, so the recipe file the harness writes ends with
        # `exit $LASTEXITCODE` (the doc's recipes do not carry it)
        text = js.norm(script_text())
        self.assertIn("'exit $LASTEXITCODE'", text)
        self.assertIn("[System.IO.File]::WriteAllText($recipeFile, $recipeText,", text)
        for name in RECIPES:
            self.assertNotIn("exit $LASTEXITCODE", "\n".join(doc_recipe(name)), "recipe %s carries the harness's own last line" % name)

    def test_every_build_verdict_gets_the_exit_codes(self):
        calls = re.findall(r"Get-BuildProblems -RecipeName [^\r\n]*", script_text())
        self.assertEqual(len(calls), 5, "header, the pin loop, reqtxt, runtime and short each judge a build: %r" % calls)
        for call in calls:
            for pattern in (r"-RecipeRc \$\w+\.Rc\b", r"-TimedOut \$\w+\.TimedOut\b", r"-ExeRc \$\w+\.ExeRc\b"):
                self.assertTrue(re.search(pattern, call), "%s missing in: %s" % (pattern, call[:80]))

    def test_the_run_folder_is_cleared_by_reset_folder_and_a_failure_is_red(self):
        # CodeRabbit, PR 553: Remove-Item with SilentlyContinue plus New-Item -Force used a folder that could not be emptied
        text = js.norm(script_text())
        self.assertIn("$resetProblem = Reset-Folder -Path $root -Create", text)
        self.assertNotIn("Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue", text)
        block = text.split("$resetProblem = Reset-Folder -Path $root -Create", 1)[1].split("\n}\n", 1)[0]
        for rid in BUILD_ROWS:
            self.assertIn("-Id '%s' -Pass $false" % rid, block, "%s is not red when the folder cannot be cleared" % rid)
        self.assertIn("exit 1", block)

    def test_the_script_ends_with_its_own_exit_codes(self):
        # the pwsh step appends exit $LASTEXITCODE, so a script that just stops hands a native command's last code to the job
        text = js.norm(script_text()).rstrip()
        self.assertTrue(text.endswith("if ($anyRed) { exit 1 }\nexit 0"), "the script has to end with `if ($anyRed) { exit 1 }` and `exit 0`")
        self.assertEqual(text.count("exit 0"), 2, "one exit 0 for the non-Windows branch and one at the end")

    def test_the_scrub_and_the_closed_input_are_there(self):
        text = script_text()
        # CodeRabbit, PR 553, fifth round: "closed standard input" is two operations, and ProcessStartInfo alone shows neither
        for needle in ("HP_", "PVW_", "UV_", "NOINPUT", "VIRTUAL_ENV", "taskkill", "/F /T", "PSModulePath", "ProcessStartInfo",
                       "$psi.RedirectStandardInput = $true", "$p.StandardInput.Close()"):
            self.assertIn(needle, text, "the script no longer mentions %s" % needle)
        # the input is closed after the program started and before the wait, so the redirect has to come first
        self.assertLess(text.index("$psi.RedirectStandardInput = $true"), text.index("$p.StandardInput.Close()"))

    def test_the_workflow_step_gates_on_contract_uv_only(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        step = js.step_block(text, "selfapps_uv_recipe.ps1")
        self.assertIsNotNone(step, "no workflow step runs tests/selfapps_uv_recipe.ps1")
        self.assertIn(STEP_NAME, step)
        self.assertIn("matrix.mode == 'contract-uv' && !cancelled()", step)
        self.assertNotIn("continue-on-error", step, "a new test gates from its first run (AGENTS.md)")
        self.assertIn("shell: pwsh", step)
        self.assertEqual(text.count("selfapps_uv_recipe.ps1"), 1, "the script is run by exactly one step")

    def test_the_logs_are_uploaded(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        # solve_my_probs.py is the program the scenario built and ran: a red row cannot be read without it (CodeRabbit, PR #553, fourth round)
        for pat in ("tests/~selftest_uvrecipe/*/~recipe.*", "tests/~selftest_uvrecipe/*/requirements.txt", "tests/~selftest_uvrecipe/*/runtime.txt",
                    "tests/~selftest_uvrecipe/*/solve_my_probs.py"):
            self.assertEqual(text.count(pat), 1, "the upload pattern %s has to be in the test-logs list once" % pat)

    def test_the_rows_are_registered_with_their_section(self):
        text = REGISTRY.read_text(encoding="utf-8")
        head = "## selfapps-uv-recipe NDJSON rows (selfapps_uv_recipe.ps1, contract-uv lane only, GATING)"
        self.assertEqual(text.count(head), 1)
        section = text.split(head, 1)[1].split("\n## ", 1)[0]
        self.assertEqual(js.registry_ids(section), set(ROW_IDS))

    def test_the_doc_exists_and_is_ascii(self):
        self.assertTrue(DOC.exists(), "docs/lessons-uv-pyinstaller-recipe.md is what the script reads")
        DOC.read_text(encoding="ascii")

    def test_the_runtime_recipe_says_what_it_does_with_a_runtime_txt_that_names_no_version(self):
        recipe = "\n".join(doc_recipe("runtime"))
        self.assertIn("throw", recipe)
        self.assertIn(BAD_RUNTIME_PHRASE, recipe, "the message is what self.uvrecipe.badruntime looks for")
        doc = DOC.read_text(encoding="ascii")
        self.assertNotIn("an odd line (`python-3.12.x`) stops the recipe", doc, "python-3.12.x is read as 3.12 now, and a line with no version stops the recipe with a message")
        self.assertEqual(len([ln for ln in doc_recipe("runtime") if ln.strip() and not ln.strip().startswith("#")]), 5)


LIMITS_HEADING = "## Known limits compared with the bootstrapper"
GOOD_LIMITS = (
    LIMITS_HEADING + "\n\n"
    "- no Miniconda, embedded Python or system Python fallback: if uv cannot be installed or cannot fetch a Python, there is no other way to get one;\n"
    "- a failed command does not stop the recipe: Windows PowerShell 5.1 goes on to the next line after a `uv` or `pyinstaller.exe` command exits with an\n"
    "  error, so read the first red message and treat the build as done only when the `pyinstaller.exe` line itself finished without an error\n"
    "  (`$LASTEXITCODE` is 0 straight after it); an EXE that an earlier run left in `dist\\solve_my_probs.exe` passes a check for the file, so delete it\n"
    "  before a repeat run;\n"
    "- no retries.\n\n## Next section\n"
)
# the wording of the second round: the file is the only sign, which an EXE left by an earlier run satisfies (CodeRabbit, PR 553, third round)
PREVIOUS_LIMITS = (
    LIMITS_HEADING + "\n\n"
    "- no Miniconda, embedded Python or system Python fallback: if uv cannot be installed or cannot fetch a Python, there is no other way to get one;\n"
    "- a failed command does not stop the recipe: Windows PowerShell 5.1 goes on to the next line after a `uv` or `pyinstaller.exe` command exits with an\n"
    "  error, so read the first red message and treat the build as done only when `dist\\solve_my_probs.exe` exists;\n"
    "- no retries.\n\n## Next section\n"
)
OLD_LIMITS = (
    LIMITS_HEADING + "\n\n"
    "- no Miniconda, embedded Python or system Python fallback: if uv cannot be installed or cannot fetch a Python, the recipe stops;\n"
    "- no retries.\n\n## Next section\n"
)


def failed_command_limit_problems(doc):
    """What the limits section of the doc must say about a failed native command (CodeRabbit, PR 553, second and third round): Windows PowerShell 5.1 goes on
    to the next line after `uv` or `pyinstaller.exe` exits with an error, so the doc may not claim the recipe stops, must say that the build counts only when
    the `pyinstaller.exe` line itself finished without an error, and must not give the existence of `dist\\solve_my_probs.exe` as the sign, because an EXE
    that an earlier run left there passes that check when a `uv` line failed before PyInstaller started."""
    m = re.search(r"(?ms)^" + re.escape(LIMITS_HEADING) + r"[ \t]*\r?\n(.*?)(?=^## |\Z)", doc)
    if not m:
        return ["the doc has no section '%s'" % LIMITS_HEADING]
    text = " ".join(m.group(1).split())
    problems = []
    if "cannot fetch a Python, the recipe stops" in text:
        problems.append("the fallback bullet says the recipe stops when uv cannot fetch a Python, but Windows PowerShell 5.1 goes on to the next line after a failed uv command")
    if "Windows PowerShell 5.1" not in text or "does not stop" not in text:
        problems.append("the limits do not say that a failed uv or pyinstaller command does not stop the recipe under Windows PowerShell 5.1")
    if "the `pyinstaller.exe` line itself finished without an error" not in text or "`$LASTEXITCODE` is 0" not in text:
        problems.append("the limits do not say that the build counts only when the pyinstaller.exe line finished without an error ($LASTEXITCODE is 0 after it)")
    if "dist\\solve_my_probs.exe" not in text or "before a repeat run" not in text:
        problems.append("the limits do not say that an EXE left in dist\\solve_my_probs.exe by an earlier run passes a check for the file and is deleted before a repeat run")
    if "only when `dist\\solve_my_probs.exe` exists" in text:
        problems.append("the limits give the existence of dist\\solve_my_probs.exe as the only sign that the build worked, which an EXE left by an earlier run satisfies")
    return problems


class DocSaysAFailedCommandDoesNotStop(unittest.TestCase):
    """A native command that exits with an error does not end a Windows PowerShell 5.1 script (the old `runtime` recipe went on and failed three commands
    later, run 47507579979), and guarding each line would double the five lines the maintainer asked for, so the doc says so instead of claiming it stops.
    What it tells the reader to trust is the exit code of the `pyinstaller.exe` line, not a file that a build of an earlier run may have left."""

    def test_the_real_doc_says_it(self):
        self.assertEqual(failed_command_limit_problems(DOC.read_text(encoding="ascii")), [])

    def test_the_old_wording_is_refused_with_all_four_problems(self):
        problems = failed_command_limit_problems(OLD_LIMITS)
        self.assertEqual(len(problems), 4, problems)
        self.assertIn("the recipe stops when uv cannot fetch a Python", problems[0])
        self.assertIn("does not stop the recipe under Windows PowerShell 5.1", problems[1])
        self.assertIn("pyinstaller.exe line finished without an error", problems[2])
        self.assertIn("before a repeat run", problems[3])

    def test_the_wording_of_the_second_round_is_refused_because_an_old_exe_satisfies_it(self):
        problems = failed_command_limit_problems(PREVIOUS_LIMITS)
        self.assertEqual(len(problems), 3, problems)
        self.assertIn("pyinstaller.exe line finished without an error", problems[0])
        self.assertIn("before a repeat run", problems[1])
        self.assertIn("only sign that the build worked", problems[2])

    def test_the_new_wording_passes(self):
        self.assertEqual(failed_command_limit_problems(GOOD_LIMITS), [])

    def test_each_phrase_is_needed(self):
        for old, expect in [
            ("Windows PowerShell 5.1", "Windows PowerShell 5.1"),
            ("does not stop", "does not stop"),
            ("`$LASTEXITCODE` is 0", "pyinstaller.exe line finished without an error"),
            ("line itself finished without an error", "pyinstaller.exe line finished without an error"),
            ("before a repeat run", "before a repeat run"),
        ]:
            self.assertEqual(GOOD_LIMITS.count(old), 1, old)
            problems = failed_command_limit_problems(GOOD_LIMITS.replace(old, "x"))
            self.assertEqual(len(problems), 1, (old, problems))
            self.assertIn(expect, problems[0])

    def test_the_stop_claim_in_the_good_wording_is_refused(self):
        bad = GOOD_LIMITS.replace("there is no other way to get one", "the recipe stops")
        problems = failed_command_limit_problems(bad)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("the recipe stops when uv cannot fetch a Python", problems[0])

    def test_a_doc_with_no_limits_section_is_refused(self):
        self.assertEqual(failed_command_limit_problems("# Title\n\n## Other\n\ntext\n"), ["the doc has no section '%s'" % LIMITS_HEADING])

    def test_a_stop_claim_after_the_section_ends_is_not_read(self):
        doc = GOOD_LIMITS + "\nuv cannot fetch a Python, the recipe stops\n"
        self.assertEqual(failed_command_limit_problems(doc), [])


OVERWRITE_HEADING = "## What a run overwrites"
RECIPE_HEADINGS = ["## Recipe 1:", "## Recipe 2:", "## Recipe 3:", "## The shortest form:"]
GOOD_OVERWRITE_DOC = (
    "# Title\n\n" + OVERWRITE_HEADING + "\n\n"
    "- **`.venv`** (recipes 1 to 3): `uv venv --clear` deletes an existing `.venv` in the script folder and makes a new one, so anything installed\n"
    "  into it by hand is lost. To keep one, run the recipe in a new folder.\n"
    "- **`solve_my_probs.spec`**: PyInstaller replaces a spec file that already exists. Keep a customized spec under another name.\n\n"
    "## Recipe 1: header\n\nSee What a run overwrites.\n\n"
    "## Recipe 2: requirements\n\nSee What a run overwrites.\n\n"
    "## Recipe 3: runtime\n\nSee What a run overwrites.\n\n"
    "## The shortest form: no environment folder\n\nSee What a run overwrites.\n\n"
    + LIMITS_HEADING + "\n\n- a recipe deletes and recreates `.venv` and replaces `solve_my_probs.spec`, see What a run overwrites;\n- no retries.\n"
)


def doc_sections(doc):
    """{heading line: the section's text with its whitespace flattened}; the part before the first heading is not a section."""
    parts = re.split(r"(?m)^(## .*?)[ \t]*\r?$", doc)
    return {parts[i]: " ".join(parts[i + 1].split()) for i in range(1, len(parts), 2)}


def overwrite_problems(doc):
    """What the page must say about the files a recipe run replaces in the script folder (CodeRabbit, PR 553, third round): `uv venv --clear` deletes an
    existing `.venv` and PyInstaller replaces an existing `solve_my_probs.spec`, so each recipe points at the warning and the limits repeat it."""
    secs = doc_sections(doc)
    problems = []
    body = secs.get(OVERWRITE_HEADING)
    if body is None:
        problems.append("the doc has no section '%s'" % OVERWRITE_HEADING)
    else:
        if "deletes an existing `.venv`" not in body or "--clear" not in body:
            problems.append("the warning does not say that `uv venv --clear` deletes an existing `.venv` in the script folder")
        if "run the recipe in a new folder" not in body:
            problems.append("the warning does not say what to do to keep a `.venv`: run the recipe in a new folder")
        if "`solve_my_probs.spec`" not in body or "replaces a spec file that already exists" not in body:
            problems.append("the warning does not say that PyInstaller replaces an existing `solve_my_probs.spec`")
        if "under another name" not in body:
            problems.append("the warning does not say to keep a customized spec under another name")
    for prefix in RECIPE_HEADINGS:
        found = [text for head, text in secs.items() if head.startswith(prefix)]
        if len(found) != 1:
            problems.append("the doc needs exactly one section that starts with '%s' (found %d)" % (prefix, len(found)))
        elif "What a run overwrites" not in found[0]:
            problems.append("the section '%s' does not point at 'What a run overwrites'" % prefix)
    limits = secs.get(LIMITS_HEADING)
    if limits is None:
        problems.append("the doc has no section '%s'" % LIMITS_HEADING)
    elif "`.venv`" not in limits or "`solve_my_probs.spec`" not in limits or "What a run overwrites" not in limits:
        problems.append("the limits do not repeat that a recipe deletes `.venv` and replaces `solve_my_probs.spec`, with a pointer to 'What a run overwrites'")
    return problems


class DocSaysWhatARunOverwrites(unittest.TestCase):
    """`uv venv --clear` removes an existing `.venv` and PyInstaller writes `solve_my_probs.spec` over one that is there: the page called both disposable and
    never said that a recipe run deletes or replaces files a person may have made by hand (CodeRabbit, PR 553, third round). It stays a warning in the page,
    because a separate environment folder would change the five lines of every recipe and the rows that read them."""

    def test_the_real_doc_says_it(self):
        self.assertEqual(overwrite_problems(DOC.read_text(encoding="ascii")), [])

    def test_the_good_page_passes(self):
        self.assertEqual(overwrite_problems(GOOD_OVERWRITE_DOC), [])

    def test_a_page_with_no_such_section_is_refused_everywhere(self):
        bad = GOOD_OVERWRITE_DOC.replace(OVERWRITE_HEADING, "## Something else")
        problems = overwrite_problems(bad)
        self.assertEqual(problems[0], "the doc has no section '%s'" % OVERWRITE_HEADING)

    def test_each_phrase_of_the_warning_is_needed(self):
        for old, expect in [
            ("deletes an existing `.venv`", "deletes an existing `.venv` in the script folder"),
            ("--clear", "deletes an existing `.venv` in the script folder"),
            ("run the recipe in a new folder", "run the recipe in a new folder"),
            ("replaces a spec file that already exists", "replaces an existing `solve_my_probs.spec`"),
            ("under another name", "under another name"),
        ]:
            self.assertEqual(GOOD_OVERWRITE_DOC.count(old), 1, old)
            problems = overwrite_problems(GOOD_OVERWRITE_DOC.replace(old, "x"))
            self.assertEqual(len(problems), 1, (old, problems))
            self.assertIn(expect, problems[0])

    def test_each_recipe_has_to_point_at_the_warning(self):
        for prefix in RECIPE_HEADINGS:
            lines = GOOD_OVERWRITE_DOC.split("\n")
            at = next(i for i, ln in enumerate(lines) if ln.startswith(prefix))
            self.assertEqual(lines[at + 2], "See What a run overwrites.", prefix)
            lines[at + 2] = "Nothing to see."
            problems = overwrite_problems("\n".join(lines))
            self.assertEqual(len(problems), 1, (prefix, problems))
            self.assertIn("'%s'" % prefix, problems[0])

    def test_a_missing_recipe_section_is_refused(self):
        problems = overwrite_problems(GOOD_OVERWRITE_DOC.replace("## Recipe 3:", "## Recipe three:"))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("exactly one section that starts with '## Recipe 3:' (found 0)", problems[0])

    def test_the_limits_have_to_repeat_it(self):
        bad = GOOD_OVERWRITE_DOC.replace("a recipe deletes and recreates `.venv` and replaces `solve_my_probs.spec`, see What a run overwrites;", "nothing.")
        problems = overwrite_problems(bad)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("the limits do not repeat", problems[0])


@unittest.skipUnless(js.PWSH, "pwsh is not installed")
class Judges(unittest.TestCase):
    """The script's judging functions, run alone and in strict mode on synthetic runs; each case is red for its own reason."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="uvrecipe_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_judges(self, cases, script=SCRIPT):
        return js.run_cases(script, JUDGES, cases, self.tmp)

    def test_the_good_runs_have_no_problem(self):
        out = self.run_judges([
            js.case("shape", "Get-ShapeProblems", **good_shape()),
            js.case("build", "Get-BuildProblems", **good_build()),
            js.case("pin", "Get-PinProblems", MinorFirst="3.12", MinorSecond="3.13", WantFirst="3.12", WantSecond="3.13", SameRecipeText=True),
        ])
        self.assertEqual(out["shape"], [])
        self.assertEqual(out["build"], [])
        self.assertEqual(out["pin"], [])

    def test_a_comment_line_and_a_trailing_comment_are_not_commands(self):
        # GOOD_RECIPE holds a comment line and a trailing comment that name 3.12 and run_setup; only a command may trip a rule
        out = self.run_judges([js.case("shape", "Get-ShapeProblems", **good_shape())])
        self.assertEqual(out["shape"], [])

    def test_the_recipe_is_read_out_of_the_doc_in_both_line_ends(self):
        body = "irm https://astral.sh/uv/install.ps1 | iex\nuv --version"
        doc_lf = "intro\n<!-- recipe: header -->\n```powershell\n%s\n```\nrest\n<!-- recipe: short -->\n```powershell\nuv run x\n```\n" % body
        doc_crlf = doc_lf.replace("\n", "\r\n")
        out = self.run_judges([
            js.case("lf", "Get-RecipeCode", DocText=doc_lf, RecipeName="header"),
            js.case("crlf", "Get-RecipeCode", DocText=doc_crlf, RecipeName="header"),
            js.case("other", "Get-RecipeCode", DocText=doc_lf, RecipeName="short"),
            js.case("missing", "Get-RecipeCode", DocText=doc_lf, RecipeName="runtime"),
        ])
        self.assertEqual(out["lf"], body.split("\n"))
        self.assertEqual(out["crlf"], body.split("\n"))
        self.assertEqual(out["other"], ["uv run x"])
        self.assertEqual(out["missing"], [])

    def test_each_shape_rule_has_a_run_that_breaks_only_it(self):
        base = list(GOOD_RECIPE)
        six = base + ["Write-Host done"]
        cases = {
            "empty": ([], "is not in the doc"),
            "six_commands": (six, "has 6 command lines"),
            "no_uv_first": (base[1:] + ["uv --version"], "does not start by getting uv"),
            "bootstrapper": (base[:-1] + [".\\run_setup.bat"], "uses the bootstrapper"),
            "pvw_word": (base[:-1] + ["$env:PVW_PROVIDER = 'conda'"], "uses the bootstrapper"),
            "uv_add": (base[:3] + ["uv add --script solve_my_probs.py pyinstaller"] + base[-1:], "edits the header or runs the program"),
            "autopep": (base[:3] + ["uvx autopep723 solve_my_probs.py"] + base[-1:], "edits the header or runs the program"),
            "py_flag": (base[:3] + ["uv venv --python 3.13 .venv"] + base[-1:], "hard-codes a Python version"),
            "py_literal": (base[:3] + ["$py = '3.12'"] + base[-1:], "hard-codes a Python version"),
            "no_onefile": (base[:-1] + [".\\.venv\\Scripts\\pyinstaller.exe --clean solve_my_probs.py"], "does not call pyinstaller with --onefile"),
            "no_pyinstaller": (base[:4] + ["Write-Host ready --onefile"], "does not call pyinstaller with --onefile"),
        }
        want = {name: sentence for name, (_, sentence) in cases.items()}
        out = self.run_judges([shape_with(lines) | {"name": name} for name, (lines, _) in cases.items()])
        for name, sentence in want.items():
            self.assertTrue(any(sentence in p for p in out[name]), "%s: expected a problem with %r, got %r" % (name, sentence, out[name]))
        # the six-command recipe is red for that alone, and the comment-only line of the good recipe was not counted
        self.assertEqual(len(out["six_commands"]), 1, out["six_commands"])

    def test_the_names_that_need_a_file_must_mention_it(self):
        reqtxt_ok = list(GOOD_RECIPE[:3]) + ["uv pip install --python .venv -r requirements.txt pyinstaller", GOOD_RECIPE[-1]]
        out = self.run_judges([
            shape_with(GOOD_RECIPE, name="reqtxt") | {"name": "reqtxt_without_file"},
            shape_with(reqtxt_ok, name="reqtxt") | {"name": "reqtxt_with_file"},
            shape_with(reqtxt_ok, name="runtime") | {"name": "runtime_without_runtime_txt"},
            shape_with(reqtxt_ok + [], name="header") | {"name": "header_with_requirements"},
        ])
        self.assertTrue(any("does not read requirements.txt" in p for p in out["reqtxt_without_file"]), out)
        self.assertEqual(out["reqtxt_with_file"], [])
        self.assertTrue(any("does not read both requirements.txt and runtime.txt" in p for p in out["runtime_without_runtime_txt"]), out)
        self.assertTrue(any("must work from the header alone" in p for p in out["header_with_requirements"]), out)

    def test_each_build_rule_has_a_run_that_breaks_only_it(self):
        cases = {
            "no_exe": (good_build(ExeExists=False, ExeLine=""), "was not built"),
            "ran_program": (good_build(SentinelAfterBuild=True), "the recipe ran the program"),
            "sentinel_never_works": (good_build(SentinelAfterExe=False), "the sentinel proves nothing"),
            "user_file_changed": (good_build(UserFilesUnchanged=False), "a file of the user's changed"),
            "litter": (good_build(ExtraFiles=["stray.txt", "other.bin"]), "left files nobody asked for: stray.txt, other.bin"),
            "no_json": (good_build(ExeLine="Traceback (most recent call last)"), "printed no JSON line"),
            "not_frozen": (good_build(ExeLine=GOOD_EXE_LINE.replace("true", "false")), "not run as a frozen EXE"),
            "wrong_minor": (good_build(ExeLine=GOOD_EXE_LINE.replace('"3.13"', '"3.11"')), "runs under Python 3.11"),
            "missing_package": (good_build(ExeLine=GOOD_EXE_LINE.replace('"pandas=2.2.3", ', "")), "holds no pandas 2.2."),
            "wrong_pin": (good_build(ExeLine=GOOD_EXE_LINE.replace("pandas=2.2.3", "pandas=2.3.3")), "holds no pandas 2.2."),
        }
        out = self.run_judges([js.case(name, "Get-BuildProblems", **args) for name, (args, _) in cases.items()])
        for name, (_, sentence) in cases.items():
            self.assertTrue(any(sentence in p for p in out[name]), "%s: expected %r in %r" % (name, sentence, out[name]))
            self.assertLessEqual(len(out[name]), 2, "%s breaks one rule and should not trip many: %r" % (name, out[name]))
        # a recipe that built no EXE must not also be told its (absent) EXE printed no JSON
        self.assertEqual(len(out["no_exe"]), 1, out["no_exe"])

    def test_a_recipe_that_stopped_on_a_bad_runtime_txt_has_no_problem(self):
        out = self.run_judges([js.case("bad", "Get-BadRuntimeProblems", **good_bad_runtime())])
        self.assertEqual(out["bad"], [])

    def test_each_bad_runtime_rule_has_a_run_that_breaks_only_it(self):
        cases = {
            "timed_out": (good_bad_runtime(TimedOut=True, RecipeRc=-1), "did not finish in time"),
            "exit_zero": (good_bad_runtime(RecipeRc=0), "ended with exit code 0"),
            "venv_made": (good_bad_runtime(VenvExists=True), "an environment folder (.venv) was made"),
            "build_made": (good_bad_runtime(BuildExists=True), "an EXE build (dist) was made"),
            "program_ran": (good_bad_runtime(SentinelExists=True), "the program ran"),
            "user_file_changed": (good_bad_runtime(FilesIntact=False), "a file of the user's changed"),
            "silent": (good_bad_runtime(LogText="Cannot convert value latest to type System.Version"), "never says `%s`" % BAD_RUNTIME_PHRASE),
            # the echo of the old recipe's own source line names the file and must not be taken for the message
            "echo_of_source_line": (good_bad_runtime(LogText="+ $py = ([version]((Get-Content runtime.txt -Raw) -replace 'x','').Trim()).ToString(2)"), "never says `%s`" % BAD_RUNTIME_PHRASE),
        }
        out = self.run_judges([js.case(name, "Get-BadRuntimeProblems", **args) for name, (args, _) in cases.items()])
        for name, (_, sentence) in cases.items():
            self.assertTrue(any(sentence in p for p in out[name]), "%s: expected %r in %r" % (name, sentence, out[name]))
            self.assertEqual(len(out[name]), 1, "%s breaks one rule and should trip one: %r" % (name, out[name]))

    def test_a_failed_or_timed_out_recipe_is_red_even_when_an_exe_exists(self):
        # CodeRabbit, PR 553: the verdicts read the files a recipe left and never its exit code, so a recipe that built the EXE and
        # then failed (or hung until the limit) passed
        cases = {
            "recipe_failed": (good_build(RecipeRc=1), "the recipe ended with exit code 1"),
            "recipe_timed_out": (good_build(RecipeRc=-1, TimedOut=True), "did not finish in time"),
            "exe_failed": (good_build(ExeRc=3), "the EXE exited with code 3"),
        }
        out = self.run_judges([js.case(name, "Get-BuildProblems", **args) for name, (args, _) in cases.items()])
        for name, (_, sentence) in cases.items():
            self.assertTrue(any(sentence in p for p in out[name]), "%s: expected %r in %r" % (name, sentence, out[name]))
            self.assertEqual(len(out[name]), 1, "%s breaks one rule and should trip one: %r" % (name, out[name]))
        # a timed out run reports the time out and not also its (-1) exit code, and no EXE means no EXE exit code to judge
        quiet = self.run_judges([js.case("no_exe", "Get-BuildProblems", **good_build(ExeExists=False, ExeLine="", ExeRc=-1))])
        self.assertEqual(len(quiet["no_exe"]), 1, quiet["no_exe"])

    def test_each_pin_rule_has_a_run_that_breaks_only_it(self):
        base = dict(MinorFirst="3.12", MinorSecond="3.13", WantFirst="3.12", WantSecond="3.13", SameRecipeText=True)
        cases = {
            "other_text": (dict(base, SameRecipeText=False), "did not use the same recipe text"),
            "first_wrong": (dict(base, MinorFirst="3.13"), "the first pin wanted Python 3.12"),
            "second_wrong": (dict(base, MinorSecond="3.12"), "the second pin wanted Python 3.13"),
            "both_same": (dict(base, MinorFirst="3.13", MinorSecond="3.13"), "both pins gave the same Python"),
        }
        out = self.run_judges([js.case(name, "Get-PinProblems", **args) for name, (args, _) in cases.items()])
        for name, (_, sentence) in cases.items():
            self.assertTrue(any(sentence in p for p in out[name]), "%s: expected %r in %r" % (name, sentence, out[name]))


@unittest.skipUnless(js.PWSH, "pwsh is not installed")
class DocRuntimeParseLine(unittest.TestCase):
    """The parse line of the runtime recipe is taken out of the doc and run through pwsh on real files, then the next line of the script
    runs only if the line did not stop it. CodeRabbit (PR 553) showed that the first version, a `[version]` cast, left `$py` empty when
    runtime.txt held an odd line and went on to `uv venv --python` with nothing, so the recipe failed several commands later and not at
    the line that was wrong. Windows PowerShell 5.1 treats a failed cast as a statement error only, which pwsh does too."""

    def parse_line(self):
        lines = [ln for ln in doc_recipe("runtime") if ln.lstrip().startswith("$py") and "runtime.txt" in ln]
        self.assertEqual(len(lines), 1, "the runtime recipe needs exactly one line that reads runtime.txt into $py: %r" % lines)
        return lines[0]

    def run_line(self, content):
        with tempfile.TemporaryDirectory(prefix="uvrecipe_rt_") as d:
            folder = Path(d)
            if content is not None:
                (folder / "runtime.txt").write_bytes(content)
            script = folder / "t.ps1"
            script.write_text(self.parse_line() + "\nSet-Content -LiteralPath after.txt -Value ('PY=' + $py)\n", encoding="ascii")
            proc = subprocess.run([js.PWSH, "-NoProfile", "-NonInteractive", "-File", str(script)], cwd=str(folder),
                                  capture_output=True, text=True, timeout=120)
            after = folder / "after.txt"
            return proc.returncode, (after.read_text().strip() if after.exists() else None), proc.stdout + proc.stderr

    def test_a_version_is_read_as_its_minor(self):
        for name, content in (("python-3.12.4", b"python-3.12.4\r\n"), ("bare minor", b"3.12\n"), ("patch placeholder", b"python-3.12.x\n"),
                              ("byte order mark", b"\xef\xbb\xbfpython-3.12.4\r\n"), ("two digit minor", b"python-3.13.1")):
            with self.subTest(content=name):
                rc, after, out = self.run_line(content)
                self.assertEqual(rc, 0, out)
                self.assertEqual(after, "PY=" + re.search(r"\d+\.\d+", content.decode("ascii", "ignore")).group(0), out)

    def test_a_runtime_txt_with_no_version_stops_the_script_with_its_message(self):
        for name, content in (("a word", b"latest\r\n"), ("empty", b""), ("major only", b"python-3\n"), ("no file", None)):
            with self.subTest(content=name):
                rc, after, out = self.run_line(content)
                self.assertNotEqual(rc, 0, out)
                self.assertIsNone(after, "the line after the parse line ran: %s" % out)
                self.assertIn(BAD_RUNTIME_PHRASE, out)


@unittest.skipUnless(js.PWSH, "pwsh is not installed")
class BadRuntimeBuildExistsLine(unittest.TestCase):
    """The caller of `Get-BadRuntimeProblems` decides what counts as a build left behind (CodeRabbit, PR 553, second round): the first version looked at the
    EXE and `build` and not at `dist` itself, so a recipe that made an empty `dist` before it rejected `latest` passed the row although the judge's contract
    forbids `dist`. The line is run as written, on real folders, the way `Invoke-RecipeRun` leaves them."""

    OLD_LINE = "$buildExists = ($run.ExeExists -or (Test-Path -LiteralPath (Join-Path $dir 'build')))"

    @staticmethod
    def real_line():
        found = re.findall(r"^\$buildExists = .*$", script_text(), re.M)
        return found

    def evaluate(self, line, make, exe_exists=False):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "badruntime"
            folder.mkdir()
            for name in make:
                if name.endswith("/"):
                    (folder / name.rstrip("/")).mkdir()
                else:
                    (folder / name).write_text("x", encoding="ascii")
            # the folder travels in the child's environment, never in the driver's text: a path with an apostrophe ends a single-quoted string and a
            # letter outside ASCII cannot be written to an ASCII file (CodeRabbit, PR 553, third round)
            driver = Path(d) / "t.ps1"
            driver.write_text("$dir = $env:BADRUNTIME_TEST_DIR\n$run = @{ ExeExists = $%s }\n%s\n[Console]::Out.Write($buildExists)\n" % (str(exe_exists).lower(), line), encoding="ascii")
            env = dict(os.environ, BADRUNTIME_TEST_DIR=str(folder))
            proc = subprocess.run([js.PWSH, "-NoProfile", "-NonInteractive", "-File", str(driver)], capture_output=True, text=True, timeout=120, env=env)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            return proc.stdout.strip()

    def evaluate_under(self, parent_name, make):
        """`evaluate` with the temporary folder under a parent whose name a driver that embeds the path in its text cannot survive (CodeRabbit, PR 553,
        third round): an apostrophe ends a single-quoted PowerShell string, and a letter outside ASCII cannot be written with encoding="ascii". On Windows
        the default temporary folder is under the user profile, so a user name like that reaches both."""
        with tempfile.TemporaryDirectory() as outer:
            parent = Path(outer) / parent_name
            try:
                parent.mkdir()
            except (UnicodeEncodeError, OSError) as e:
                self.skipTest("this file system cannot make the folder %r: %s" % (parent_name, e))
            with mock.patch.object(tempfile, "tempdir", str(parent)):
                return self.evaluate(self.real_line()[0], make)

    def test_a_temporary_folder_with_an_apostrophe_in_its_path(self):
        self.assertEqual(self.evaluate_under("O'Brien", ["dist/"]), "True")
        self.assertEqual(self.evaluate_under("O'Brien", ["solve_my_probs.py"]), "False")

    def test_a_temporary_folder_with_a_letter_outside_ascii_in_its_path(self):
        self.assertEqual(self.evaluate_under("Zo\u00eb", ["dist/"]), "True")
        self.assertEqual(self.evaluate_under("Zo\u00eb", ["solve_my_probs.py"]), "False")

    def test_the_script_has_exactly_one_such_line(self):
        self.assertEqual(len(self.real_line()), 1, self.real_line())

    def test_the_first_version_of_the_line_misses_an_empty_dist_so_the_case_can_fail(self):
        self.assertEqual(self.evaluate(self.OLD_LINE, ["dist/"]), "False")
        self.assertEqual(self.evaluate(self.OLD_LINE, ["build/"]), "True")

    def test_an_empty_dist_is_a_build_left_behind(self):
        self.assertEqual(self.evaluate(self.real_line()[0], ["dist/"]), "True")

    def test_each_other_trace_is_one_too(self):
        line = self.real_line()[0]
        self.assertEqual(self.evaluate(line, ["build/"]), "True")
        self.assertEqual(self.evaluate(line, [], exe_exists=True), "True")

    def test_a_folder_with_only_the_users_files_is_not(self):
        self.assertEqual(self.evaluate(self.real_line()[0], ["solve_my_probs.py", "requirements.txt", "runtime.txt", "~recipe.ps1"]), "False")


@unittest.skipUnless(js.PWSH, "pwsh is not installed")
class ResetFolderBehavior(unittest.TestCase):
    """`Reset-Folder` makes the run's folder empty or says why it could not (CodeRabbit, PR 553; the same function and the same cases as
    tests/selfapps_sysbuild_accept.ps1 had after PR 537). The first version removed `~selftest_uvrecipe` with SilentlyContinue and made it with
    New-Item -Force, which does not empty a folder, so an old `dist\\solve_my_probs.exe` that could not be removed would have been built on."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        (cls.base / "full" / "dist").mkdir(parents=True)
        (cls.base / "full" / "dist" / "solve_my_probs.exe").write_text("old", encoding="ascii")
        (cls.base / "a_file").write_text("not a folder", encoding="ascii")
        cases = [
            js.case("missing", "Reset-Folder", Path=str(cls.base / "missing"), Create=True),
            js.case("full", "Reset-Folder", Path=str(cls.base / "full"), Create=True),
            js.case("under_a_file", "Reset-Folder", Path=str(cls.base / "a_file" / "child"), Create=True),
        ]
        with tempfile.TemporaryDirectory() as d:
            cls.r = js.run_cases(SCRIPT, ["Reset-Folder"], cases, d)

    def test_a_missing_folder_is_made_and_a_full_one_is_made_empty(self):
        self.assertEqual(self.r["missing"], [""])
        self.assertEqual(self.r["full"], [""])
        self.assertTrue((self.base / "missing").is_dir())
        self.assertEqual(list((self.base / "full").iterdir()), [], "the old dist folder is gone")

    def test_a_folder_that_cannot_be_made_is_reported_with_its_path(self):
        found = self.r["under_a_file"]
        self.assertEqual(len(found), 1, found)
        self.assertIn("could not be made", found[0])
        self.assertIn("a_file", found[0])


@unittest.skipUnless(js.PWSH, "pwsh is not installed")
class FixtureBuilder(unittest.TestCase):
    """`New-RecipeFixture` writes the user's files: only the ones the scenario asks for. The first Windows run (47451642704) showed a
    requirements.txt in the header, pin and short folders: an unbound [string[]] parameter is $null and `@($null).Count` is 1, so the
    builder wrote an empty requirements.txt for every scenario that gave none, which made every header-only scenario look like it had one."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="uvrecipe_fx_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, name, script=SCRIPT, **args):
        folder = Path(self.tmp) / name
        js.run_cases(script, ["New-RecipeFixture"], [js.case(name, "New-RecipeFixture", Dir=str(folder), **args)], self.tmp)
        return folder

    def test_a_header_only_scenario_writes_the_program_and_nothing_else(self):
        folder = self.build("header_only", Requires=">=3.12,<3.14", Deps=["openpyxl~=3.1.2", "pyserial~=3.4"], Modules=["openpyxl", "serial"])
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["solve_my_probs.py"])
        text = (folder / "solve_my_probs.py").read_bytes().decode("ascii")
        self.assertTrue(text.startswith("# /// script\r\n# requires-python = \">=3.12,<3.14\"\r\n# dependencies = [\r\n#     \"openpyxl~=3.1.2\",\r\n"), text[:120])
        self.assertLess(text.index("RAN.sentinel"), text.index("import openpyxl"), "the sentinel is written before anything else can fail")

    def test_the_files_a_scenario_asks_for_are_written(self):
        folder = self.build("full", Requires=">=3.13", Deps=["openpyxl"], Modules=["openpyxl", "serial"], ReqLines=["openpyxl~=3.1.2", "pyserial~=3.4"], RuntimeText="python-3.12.4")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["requirements.txt", "runtime.txt", "solve_my_probs.py"])
        self.assertEqual((folder / "requirements.txt").read_bytes(), b"openpyxl~=3.1.2\r\npyserial~=3.4\r\n")
        self.assertEqual((folder / "runtime.txt").read_bytes(), b"python-3.12.4\r\n")

    def test_a_script_with_no_header_has_none(self):
        folder = self.build("noheader", Requires="", Deps=[], Modules=["openpyxl"], ReqLines=["openpyxl~=3.1.2"])
        text = (folder / "solve_my_probs.py").read_bytes().decode("ascii")
        self.assertNotIn("# ///", text)
        self.assertTrue((folder / "requirements.txt").exists())

    def test_the_old_null_count_would_write_a_stray_requirements_txt(self):
        old = "if ($ReqLines -and @($ReqLines).Count -gt 0) {"
        mutated = Path(self.tmp) / "mutated_fixture.ps1"
        mutated.write_text(js.mutate(script_text(), old, "if (@($ReqLines).Count -gt 0) {"), encoding="ascii")
        folder = self.build("stray", script=mutated, Requires=">=3.12,<3.14", Deps=["openpyxl~=3.1.2"], Modules=["openpyxl"])
        self.assertTrue((folder / "requirements.txt").exists(), "the first version of the builder wrote it, which is what the Windows run showed")


@unittest.skipUnless(js.PWSH, "pwsh is not installed")
class MutatedScripts(unittest.TestCase):
    """A copy of the script with one comparison broken must change the verdict of the run built for it (each rule can fail)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="uvrecipe_mut_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def verdict(self, old, new, case):
        mutated = Path(self.tmp) / "mutated.ps1"
        mutated.write_text(js.mutate(script_text(), old, new), encoding="ascii")
        return js.run_cases(mutated, JUDGES, [case], self.tmp)[case["name"]]

    def test_the_command_line_limit_can_fail(self):
        six = list(GOOD_RECIPE) + ["Write-Host done"]
        case = js.case("six", "Get-ShapeProblems", RecipeName="header", Code=six)
        self.assertNotEqual(js.run_cases(SCRIPT, JUDGES, [case], self.tmp)["six"], [], "the real script must be red for six commands")
        self.assertEqual(self.verdict("if ($cmdLines.Count -gt 5)", "if ($cmdLines.Count -gt 50)", case), [])

    def test_the_hard_coded_version_rule_can_fail(self):
        lines = list(GOOD_RECIPE[:3]) + ["uv venv --python 3.13 .venv", GOOD_RECIPE[-1]]
        case = js.case("v", "Get-ShapeProblems", RecipeName="header", Code=lines)
        self.assertNotEqual(js.run_cases(SCRIPT, JUDGES, [case], self.tmp)["v"], [], "the real script must be red for a hard-coded version")
        old = r"""if ($all -match '(?i)(--python|\s-p)\s+[''"]?\d|\b3\.\d{1,2}\b')"""
        self.assertEqual(self.verdict(old, "if ($false)", case), [])

    def test_the_sentinel_rule_can_fail(self):
        case = js.case("s", "Get-BuildProblems", **good_build(SentinelAfterBuild=True))
        self.assertEqual(self.verdict("if ($SentinelAfterBuild) {", "if ($false) {", case), [])

    def test_the_user_files_rule_can_fail(self):
        case = js.case("u", "Get-BuildProblems", **good_build(UserFilesUnchanged=False))
        self.assertEqual(self.verdict("if (-not $UserFilesUnchanged) {", "if ($false) {", case), [])

    def test_the_package_pin_rule_can_fail(self):
        line = GOOD_EXE_LINE.replace("pandas=2.2.3", "pandas=2.3.3")
        case = js.case("p", "Get-BuildProblems", **good_build(ExeLine=line))
        self.assertEqual(self.verdict("if ($hit.Count -eq 0) {", "if ($false) {", case), [])

    def test_the_minor_rule_can_fail(self):
        line = GOOD_EXE_LINE.replace('"3.13"', '"3.11"')
        case = js.case("m", "Get-BuildProblems", **good_build(ExeLine=line))
        self.assertEqual(self.verdict("if (@($WantMinors).Count -gt 0 -and", "if ($false -and", case), [])

    def test_the_recipe_exit_rules_can_fail(self):
        # each anchor occurs exactly once: the bad runtime judge has a time out line of its own, so the first one names the message;
        # the time out case has exit code 0 so that silencing its rule leaves nothing for the `elseif` that follows it to report
        for name, args, old, new in (
            ("timed_out", good_build(RecipeRc=0, TimedOut=True), 'if ($TimedOut) { [void]$found.Add("recipe ${RecipeName}: the recipe did not finish', 'if ($false) { [void]$found.Add("recipe ${RecipeName}: the recipe did not finish'),
            ("recipe_rc", good_build(RecipeRc=1), "elseif ($RecipeRc -ne 0) {", "elseif ($false) {"),
            ("exe_rc", good_build(ExeRc=3), "if ($ExeExists -and $ExeRc -ne 0) {", "if ($false) {"),
        ):
            with self.subTest(rule=name):
                case = js.case(name, "Get-BuildProblems", **args)
                self.assertNotEqual(js.run_cases(SCRIPT, JUDGES, [case], self.tmp)[name], [], "the real script must be red for %s" % name)
                self.assertEqual(self.verdict(old, new, case), [])

    def test_the_bad_runtime_rules_can_fail(self):
        for name, args, old, new in (
            ("exit_zero", good_bad_runtime(RecipeRc=0), "elseif ($RecipeRc -eq 0) {", "elseif ($false) {"),
            ("venv", good_bad_runtime(VenvExists=True), "if ($VenvExists) {", "if ($false) {"),
            ("build", good_bad_runtime(BuildExists=True), "if ($BuildExists) {", "if ($false) {"),
            ("sentinel", good_bad_runtime(SentinelExists=True), "if ($SentinelExists) {", "if ($false) {"),
            ("message", good_bad_runtime(LogText="runtime.txt only"), r"if ($LogText -notmatch 'runtime\.txt names no Python version') {", "if ($false) {"),
        ):
            with self.subTest(rule=name):
                case = js.case(name, "Get-BadRuntimeProblems", **args)
                self.assertNotEqual(js.run_cases(SCRIPT, JUDGES, [case], self.tmp)[name], [], "the real script must be red for %s" % name)
                self.assertEqual(self.verdict(old, new, case), [])

    def test_the_same_python_rule_can_fail(self):
        case = js.case("same", "Get-PinProblems", MinorFirst="3.13", MinorSecond="3.13", WantFirst="3.13", WantSecond="3.13", SameRecipeText=True)
        self.assertEqual(self.verdict("if ($MinorFirst -eq $MinorSecond) {", "if ($false) {", case), [])


if __name__ == "__main__":
    unittest.main()
