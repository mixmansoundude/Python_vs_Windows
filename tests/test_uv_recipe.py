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
import re
import shutil
import tempfile
import unittest
from pathlib import Path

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
    "self.uvrecipe.short",
]
BUILD_ROWS = ROW_IDS[1:]
RECIPES = ["header", "reqtxt", "runtime", "short"]
JUDGES = ["Get-RecipeCode", "Get-ShapeProblems", "Get-BuildProblems", "Get-PinProblems"]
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

    def test_the_script_ends_with_its_own_exit_codes(self):
        # the pwsh step appends exit $LASTEXITCODE, so a script that just stops hands a native command's last code to the job
        text = js.norm(script_text()).rstrip()
        self.assertTrue(text.endswith("if ($anyRed) { exit 1 }\nexit 0"), "the script has to end with `if ($anyRed) { exit 1 }` and `exit 0`")
        self.assertEqual(text.count("exit 0"), 2, "one exit 0 for the non-Windows branch and one at the end")

    def test_the_scrub_and_the_closed_input_are_there(self):
        text = script_text()
        for needle in ("HP_", "PVW_", "UV_", "NOINPUT", "VIRTUAL_ENV", "taskkill", "/F /T", "PSModulePath", "ProcessStartInfo"):
            self.assertIn(needle, text, "the script no longer mentions %s" % needle)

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
        for pat in ("tests/~selftest_uvrecipe/*/~recipe.*", "tests/~selftest_uvrecipe/*/requirements.txt", "tests/~selftest_uvrecipe/*/runtime.txt"):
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

    def test_the_same_python_rule_can_fail(self):
        case = js.case("same", "Get-PinProblems", MinorFirst="3.13", MinorSecond="3.13", WantFirst="3.13", WantSecond="3.13", SameRecipeText=True)
        self.assertEqual(self.verdict("if ($MinorFirst -eq $MinorSecond) {", "if ($false) {", case), [])


if __name__ == "__main__":
    unittest.main()
