"""Item 136: the real-world programs under tests/fixtures/realworld stay what SOURCES.md says they are.

tests/selfapps_realworld_programs.ps1 (contract-uv lane, gating) runs each folder through the bootstrapper. This file
pins the parts that a Windows run cannot check for itself:
  - every folder in PROGRAMS exists and holds the files the scenario copies (a program file, and for a few the data
    file the program reads);
  - SOURCES.md has a row for every folder, every copied row names a commit and a license file that exists in licenses/,
    and no row names a folder that is not there;
  - the cp1252 program is really cp1252 (not valid UTF-8, decodes as cp1252 to accented letters) and .gitattributes
    keeps git from rewriting its bytes;
  - the scenario names every folder and writes every row id literally, ends with its own exit, and the workflow runs
    it in the contract-uv lane without continue-on-error and uploads its logs;
  - docs/agent-ndjson.md registers every row id;
  - the programs in KNOWN_ISSUES, and only those, run as known issues: each names the change that will fix it, the
    state and the log text of its recorded failure (which still matches the line the first runs logged), and its row
    passes only while the run fails that way, so a run that succeeds or fails another way is red.
Synthetic trees prove each rule about the folder can fail.
"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "realworld"
SCRIPT = ROOT / "tests" / "selfapps_realworld_programs.ps1"
WORKFLOW = ROOT / ".github" / "workflows" / "batch-check.yml"
REGISTRY = ROOT / "docs" / "agent-ndjson.md"

# folder -> files that must be present (the program and anything it reads)
PROGRAMS = {
    "pyjokes_repo": {"pyproject.toml", "pyjokes/__init__.py", "pyjokes/pyjokes.py", "pyjokes/cli/__init__.py"},
    "xml_to_json": {"converter.py", "input.xml", "requirements.txt"},
    "ascii_art_opencv": {"make_art.py", "sample_image.png", "requirements.txt"},
    "cli_todo_click": {"todo.py", "todo.txt", "requirements.txt"},
    "guessing_game_input": {"Guessing_Game.py"},
    "random_digit_spaces": {"Generate a random number between 0 to 9.py"},
    "progress_bar_unicode": {"progress.py"},
    "notepad_ansi": {"moyenne.py.cp1252"},
    # second batch (Item 136 follow-up, 2026-12-20)
    "web_scraper_bs4": {"scraper.py", "requirements.txt"},
    "site_checker_pkg": {"rpchecker/__main__.py", "rpchecker/checker.py", "rpchecker/cli.py", "requirements.txt",
                         "sample-urls.txt"},
    "gradebook_pandas": {"06-final-gradebook.py", "01-loading-the-data.py", "data/roster.csv",
                         "data/hw_exam_grades.csv", "data/quiz_1_grades.csv", "requirements.txt"},
    "png_to_ico_pillow": {"convert.py", "convertUI.py", "input.png", "requirements.txt"},
    "turtle_star": {"Turtle_Star.py"},
    "qrcode_shadow": {"qrcode.py"},
    "qrcode_shadow_from": {"qrcode.py"},
    "internet_check_compat": {"check_internet_con.py"},
    "local_module_names": {"main.py", "utils.py", "config.py"},
    # third batch (Item 136 follow-up, 2026-12-21): Excel, data processing and file-in, file-out conversions
    "excel_reviews_openpyxl": {"excel_to_pandas.py", "mapping.py", "reviews-sample.xlsx", "requirements.txt"},
    "pandas_excel_tutorial": {"excel_files.py", "countries.py", "requirements.txt"},
    "csv_to_excel_snippet": {"csv_to_excel.py", "sales.csv"},
    "merge_csv_pandas": {"merge_csv_files.py", "requirements.txt", "january.csv", "february.csv"},
    "merge_pdfs_pypdf2": {"merge_pdfs.py", "requirements.txt", "samplePdf1.pdf", "samplePdf2.pdf"},
    "image_to_pdf_argv": {"convert_image_to_pdf.py", "requirements.txt", "photo.jpg"},
    "excel_read_xlrd": {"read_excel_file.py", "sample.xlsx"},
    "excel_write_xlwt": {"write_excel_file.py"},
    # fourth batch (Item 136 follow-up, 2026-12-26): drag-and-drop converters, chat-style scripts, simulated instruments
    "json_to_csv_drop": {"convert.py", "requirements.txt", "orders.json"},
    "pdf_to_text_prompt": {"converter1.py", "samplePdf1.pdf"},
    "sort_files_alphabetically": {"main.py", "apple.txt", "zoo.txt"},
    "heic_to_jpg_drop": {"heic_to_jpg.py", "IMG_0412.HEIC"},
    "pdf_tables_to_excel_drop": {"pdf_tables_to_excel.py", "price_list.pdf"},
    "mail_merge_letters": {"mail_merge.py", "customers.xlsx"},
    "expense_tracker_json": {"expense_tracker.py"},
    "chat_paste_fences": {"bill_splitter.py.pasted"},
    "daq970a_scan_sim": {"daq970a_scan.py", "daq970a_sim.yaml", "requirements.txt"},
    "relay_34980a_sim": {"relay_test.py", "34980a_sim.yaml"},
    # fifth batch (Item 136 follow-up, 2026-12-27): classic beginner mistakes and file-in, file-out scripts
    "csv_to_json_prompt": {"convert.py", "requirements.txt", "contacts.csv"},
    "json_to_yaml_args": {"json2yaml.py", "requirements.txt", "example.json"},
    "merge_excel_prompt": {"Combine excel files into 1.py", "branches/north.xlsx", "branches/south.xlsx"},
    "image_compressor_dialog": {"Image_Compressor.py"},
    "watermark_utf16_reqs": {"app.py", "watermark.py", "requirements.txt", "fonts/PUT_FONTS_HERE.txt"},
    "csv_author_path": {"reading_csv.py"},
    "notebook_only": {"Bank Application .ipynb"},
    "sales_report_stdlib_reqs": {"sales_report.py", "sales.csv", "requirements.txt"},
    "csv_from_excel_ansi": {"make_name_tags.py", "guests.csv"},
    "practice_folder_random": {"dice_game.py", "random.py"},
    "colab_pip_line": {"student_scores.py.pasted", "scores.csv"},
    "windows_path_escape": {"clean_contacts.py.pasted"},
    "streamlit_dashboard": {"app.py", "requirements.txt"},
    # sixth batch (Item 136 follow-up, 2026-12-27): the steps of widely used getting-started tutorials
    "argparse_square": {"power.py"},
    "plot_rainfall_window": {"plot_rainfall.py", "rainfall.csv"},
    "contacts_pyqt": {"contacts.py", "contacts/__init__.py", "contacts/main.py", "contacts/database.py",
                      "contacts/window.py", "requirements.txt"},
    "discord_bot_dotenv": {"bot.py", "dotenv.txt"},
    "pygame_ball": {"bouncing_ball.py", "ball.png"},
    "pgzero_catch": {"catch.py", "images/apple.png", "images/basket.png"},
    "flask_guestbook": {"app.py", "templates/guestbook.html", "static/style.css", "requirements.txt"},
    "fastapi_first_api": {"main.py", "requirements.txt"},
    "django_first_site": {"manage.py", "mysite/__init__.py", "mysite/settings.py", "mysite/urls.py"},
    "openai_first_request": {"story.py"},
    "playwright_first_page": {"page_title.py"},
    "pytest_first_test": {"test_prices.py"},
    "venv_tutorial_env": {"web_check.py"},
    "src_layout_greeter": {"pyproject.toml", "src/greeter/__init__.py", "src/greeter/__main__.py",
                           "src/greeter/cli.py"},
}
# Programs a person uses by dropping a file on the finished EXE: folder -> (the dropped file, the file the EXE writes).
DROP_PROGRAMS = {
    "json_to_csv_drop": ("orders.json", "orders.xlsx"),
    "heic_to_jpg_drop": ("IMG_0412.HEIC", "IMG_0412.jpg"),
    "pdf_tables_to_excel_drop": ("price_list.pdf", "price_list_tables.xlsx"),
}
# A program with a window and no console output: the verification run is force-stopped after about 30 seconds
# (README REQ-018.6) and the bootstrapper logs "Run Status: TIMED OUT", the documented outcome for such a
# program. These rows ask for that line and an empty stderr instead of "EXE smokerun: exited 0 (ok)".
QUIET_GUI = {"turtle_star", "image_compressor_dialog", "watermark_utf16_reqs", "plot_rainfall_window",
             "contacts_pyqt", "pygame_ball"}
# Programs started with launch arguments, as the usage note of the bootstrapper says: folder -> what follows run_setup.bat.
RUN_ARGS = {"json_to_yaml_args": "json2yaml.py example.json example.yaml",
            "argparse_square": "power.py 4 --power 3 -v",
            "django_first_site": "manage.py runserver"}
# Web servers: folder -> the page the finished EXE has to answer during its check run.
PAGE_PROGRAMS = {"flask_guestbook": "http://127.0.0.1:5000/", "django_first_site": "http://127.0.0.1:8000/"}
# Programs that get a virtual environment made in their folder before the run: folder -> its name.
MADE_VENVS = {"venv_tutorial_env": "tutorial-env"}
CP1252_FILE = "notepad_ansi/moyenne.py.cp1252"

# Item 136, agreed 2026-12-18: a program the bootstrapper cannot handle yet runs as a known issue, so the PR that
# adds it can merge with the others green. A known-issue row passes only while its run fails the recorded way
# (AGENTS.md "No false green"). A fix PR flips its program in one commit: it deletes the -KnownIssue argument at the
# program's call in tests/selfapps_realworld_programs.ps1 and the program's entry here and in KNOWN_FAILURE_SAMPLES.
# notepad_ansi is a run the bootstrapper stops on purpose (README REQ-021.7), recorded the same way.
KNOWN_ISSUES = {"notepad_ansi",
                # second batch, first run 50653453392 (contract-uv lane, 2026-12-20)
                "site_checker_pkg", "gradebook_pandas", "qrcode_shadow",
                # review of the name-clash hint (PR 581): the from-import form of the same beginner mistake
                "qrcode_shadow_from",
                # third batch, first run 50915210202 (contract-uv lane, 2026-12-22)
                "image_to_pdf_argv", "excel_read_xlrd",
                # fourth batch, first run 52018457605 (contract-uv lane, 2026-12-26)
                "json_to_csv_drop", "pdf_to_text_prompt", "sort_files_alphabetically", "mail_merge_letters",
                "expense_tracker_json", "chat_paste_fences",
                # fifth batch, first run 52106223009 (these programs alone, one job, 2026-12-27)
                "watermark_utf16_reqs", "csv_author_path", "notebook_only", "sales_report_stdlib_reqs",
                "csv_from_excel_ansi", "practice_folder_random", "colab_pip_line", "windows_path_escape",
                "streamlit_dashboard",
                # sixth batch, first run 52118413946 (these programs alone, one job, 2026-12-27)
                "pygame_ball", "pgzero_catch", "flask_guestbook", "fastapi_first_api", "django_first_site",
                "openai_first_request", "playwright_first_page", "pytest_first_test", "venv_tutorial_env",
                "src_layout_greeter"}
# Programs whose person answers yes to the repair and install questions a failed check run leads to.
SAY_YES = {"daq970a_scan_sim", "relay_34980a_sim"}
# The checks a known issue can name as failing (`fails`), in the order tests/selfapps_realworld_programs.ps1 lists them.
KNOWN_FAILED_CHECKS = ("exitCode", "exeFiles", "exeOk", "entryOk", "outputOk", "fileOk", "batKept", "consoleOk", "dropOk",
                       "reqsOk", "pageOk")
# One line each run logged for the recorded failure (contract-uv lane of runs 50218579852 and 50244282933); the
# program's match pattern has to find it.
KNOWN_FAILURE_SAMPLES = {
    "notepad_ansi": "*** [ERROR] REQ-021: Your Python program file is not saved as UTF-8, so Python cannot read it. ***",
    "site_checker_pkg": "ModuleNotFoundError: No module named 'cgi'",
    "gradebook_pandas": "Sun 12/20/2026 17:25:07.56 [HINT][DATA_FILE] Missing data file detected: "
                        "C:\\\\Users\\\\RUNNER~1\\\\AppData\\\\Local\\\\Temp\\\\_MEI0000100c2\\\\data\\\\roster.csv",
    # the hint the fix PR adds (PR 576's run logged only the AttributeError of the circular import)
    "qrcode_shadow": "Mon 12/21/2026 23:00:00.00 [HINT][NAME_CLASH] Your file qrcode.py has the same name as the module "
                     "qrcode that it imports, so Python loads your file instead of the module. Rename qrcode.py, for "
                     "example to my_qrcode.py, and run run_setup.bat again.",
    "qrcode_shadow_from": "Wed 12/23/2026 00:00:00.00 [HINT][NAME_CLASH] Your file qrcode.py has the same name as the "
                          "module qrcode that it imports, so Python loads your file instead of the module. Rename "
                          "qrcode.py, for example to my_qrcode.py, and run run_setup.bat again.",
    "image_to_pdf_argv": "IndexError: list index out of range",
    "excel_read_xlrd": "xlrd.biffh.XLRDError: Excel xlsx file; not supported",
    # fourth batch, contract-uv lane of run 52018457605
    "json_to_csv_drop": "Usage: convert <input_file.json>",
    "pdf_to_text_prompt": "PyPDF2.errors.DeprecationError: PdfFileReader is deprecated and was removed in PyPDF2 "
                          "3.0.0. Use PdfReader instead.",
    "sort_files_alphabetically": "The batch file cannot be found.",
    "mail_merge_letters": "ModuleNotFoundError: No module named 'exceptions'. Site initialization is disabled",
    "expense_tracker_json": "Choose 1-3: What did you buy? How much was it? $Saved to "
                            "C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\_MEI000014a82\\expenses.json",
    "chat_paste_fences": "Sat 12/26/2026 23:23:15.54 [ERROR] REQ-021: entry failed the syntax check: bill_splitter.py",
    # fifth batch, run 52106223009 (the garbled character of uv's message is left out here)
    "watermark_utf16_reqs": "error: Unexpected '?', expected '-c', '-e', '-r' or the start of a requirement: "
                            "requirements.txt:8:1",
    "csv_author_path": "Sun 12/27/2026 12:13:15.32 [HINT][DATA_FILE] Missing data file detected: c:\\\\PROJECT\\\\"
                       "Drug_Recommendation_System\\\\drug_recommendation_system\\\\Drugs_Review_Datasets.csv",
    "notebook_only": "Sun 12/27/2026 12:13:20.66 [INFO] No Python files detected; skipping environment bootstrap.",
    "sales_report_stdlib_reqs": "ModuleNotFoundError: No module named 'xlsxwriter'. Site initialization is disabled",
    "csv_from_excel_ansi": "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 31: invalid "
                           "continuation byte",
    "practice_folder_random": "AttributeError: module 'random' has no attribute 'randint' (consider renaming",
    "colab_pip_line": "Sun 12/27/2026 12:15:05.69 [ERROR] REQ-021: entry failed the syntax check: student_scores.py",
    "windows_path_escape": "SyntaxError: (unicode error) 'unicodeescape' codec can't decode bytes in position 2-3: "
                           "truncated \\UXXXXXXXX escape",
    "streamlit_dashboard": "importlib.metadata.PackageNotFoundError: No package metadata was found for streamlit.",
    # sixth batch, run 52118413946
    "pygame_ball": "ModuleNotFoundError: No module named 'pygame'. Site initialization is disabled",
    "pgzero_catch": "NameError: name 'Actor' is not defined",
    "flask_guestbook": "jinja2.exceptions.TemplateNotFound: guestbook.html",
    "fastapi_first_api": "Sun 12/27/2026 14:29:44.03 [INFO] EXE smokerun: exited 0 (ok)",
    "django_first_site": "RuntimeError: Script runserver does not exist.",
    "openai_first_request": "openai.OpenAIError: Missing credentials. Please pass an `api_key`, `workloa"
                            "d_identity`, `admin_api_key`, or set the `OPENAI_API_KEY`",
    "playwright_first_page": "     playwright install",
    "pytest_first_test": "Sun 12/27/2026 14:32:31.16 [INFO] EXE smokerun: exited 0 (ok)",
    "venv_tutorial_env": "error: Failed to build `jnius==1.1.0`",
    "src_layout_greeter": "Sun 12/27/2026 14:33:11.64 [INFO] No Python files detected; skipping enviro"
                            "nment bootstrap.",
}


def _sources_rows(text):
    """Folder -> the cells of its row in the SOURCES.md table."""
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|(.*)\|\s*$", line)
        if m:
            rows[m.group(1)] = [c.strip() for c in m.group(2).split("|")]
    return rows


def check_tree(root):
    problems = []
    for name, files in PROGRAMS.items():
        folder = root / name
        if not folder.is_dir():
            problems.append("%s: folder is missing" % name)
            continue
        for rel in sorted(files):
            if not (folder / rel).is_file():
                problems.append("%s: %s is missing" % (name, rel))
    sources = root / "SOURCES.md"
    if not sources.is_file():
        return problems + ["SOURCES.md is missing"]
    text = sources.read_bytes().decode("utf-8")
    try:
        text.encode("ascii")
    except UnicodeEncodeError:
        problems.append("SOURCES.md: not ASCII")
    rows = _sources_rows(text)
    for name in PROGRAMS:
        if name not in rows:
            problems.append("SOURCES.md has no row for %s" % name)
            continue
        cells = rows[name]
        kind = cells[0] if cells else ""
        if kind == "copied":
            commit = cells[2] if len(cells) > 2 else ""
            if not re.search(r"`[0-9a-f]{40}`", commit):
                problems.append("SOURCES.md: %s is copied but names no 40-character commit" % name)
            lic = cells[3] if len(cells) > 3 else ""
            m = re.search(r"`licenses/([^`]+)`", lic)
            if not m:
                problems.append("SOURCES.md: %s is copied but names no file in licenses/" % name)
            elif not (root / "licenses" / m.group(1)).is_file():
                problems.append("SOURCES.md: %s names licenses/%s, which is missing" % (name, m.group(1)))
            # Some files of a permissively licensed repository carry their own notice (pyjokes' joke lists are
            # CC BY-SA 3.0 material); the row has to say so, not only the repository's license.
            noticed = [
                p.name for p in sorted((root / name).rglob("*.py"))
                if "__pycache__" not in p.parts and "CC BY-SA" in p.read_text(encoding="utf-8", errors="replace")
            ]
            if noticed and "CC BY-SA" not in lic:
                problems.append("SOURCES.md: %s has CC BY-SA files (%s) but its license column does not say so"
                                % (name, ", ".join(noticed)))
        elif kind != "written in style":
            problems.append("SOURCES.md: %s has kind %r (copied or written in style)" % (name, kind))
    for name in rows:
        if name not in PROGRAMS:
            problems.append("SOURCES.md names %s, which is not a program folder here" % name)
    cp = root / CP1252_FILE
    if cp.is_file():
        data = cp.read_bytes()
        try:
            data.decode("utf-8")
            problems.append("%s decodes as UTF-8, so it no longer shows a Notepad ANSI file" % CP1252_FILE)
        except UnicodeDecodeError:
            pass
        if "\u00e9" not in data.decode("cp1252", errors="replace"):
            problems.append("%s has no accented letter in cp1252" % CP1252_FILE)
    return problems


GOOD_SOURCES = (
    "| Folder | Kind | Source | Commit | License | Changes | What |\n|---|---|---|---|---|---|---|\n"
    + "".join(
        "| `%s` | copied | x | `%s` | MIT (`licenses/a.txt`) | none | x |\n" % (n, "a" * 40) for n in PROGRAMS
    )
)


def build_tree(root, sources=GOOD_SOURCES, drop=(), cp1252_bytes=None):
    for name, files in PROGRAMS.items():
        for rel in files:
            if "%s/%s" % (name, rel) in drop:
                continue
            p = root / name / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x = 1\n")
    (root / CP1252_FILE).write_bytes(
        cp1252_bytes if cp1252_bytes is not None else "print('termin\u00e9')\r\n".encode("cp1252")
    )
    (root / "licenses").mkdir(exist_ok=True)
    (root / "licenses" / "a.txt").write_text("MIT\n", encoding="ascii")
    (root / "SOURCES.md").write_bytes(sources.encode("utf-8"))
    return root


class RealTreeIsHonest(unittest.TestCase):
    def test_realworld_folder_matches_sources(self):
        self.assertEqual(check_tree(FIXTURES), [])

    def test_gitattributes_keeps_the_cp1252_bytes(self):
        text = (FIXTURES / ".gitattributes").read_text(encoding="ascii")
        self.assertRegex(text, r"(?m)^notepad_ansi/\*\.cp1252\s+-text\s*$")

    def test_no_program_folder_holds_a_tilde_file_or_pycache(self):
        # A ~file is something a run left behind; the scenario copies the folder whole. A __pycache__ that
        # the sanity sweep's compileall writes is ignored (as tests/test_example_fixtures.py does); a cache
        # committed to git is not.
        for p in FIXTURES.rglob("*"):
            if "__pycache__" in p.relative_to(FIXTURES).parts:
                continue
            self.assertFalse(p.name.startswith("~"), p)
        tracked = subprocess.run(
            ["git", "ls-files", "--", str(FIXTURES)], capture_output=True, text=True, cwd=str(FIXTURES)
        )
        if tracked.returncode == 0:
            self.assertNotIn("__pycache__", tracked.stdout)


class CheckerCanFail(unittest.TestCase):
    def _problems(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            return check_tree(build_tree(Path(tmp), **kw))

    def test_good_synthetic_tree_has_no_problems(self):
        self.assertEqual(self._problems(), [])

    def test_missing_program_file_is_reported(self):
        out = self._problems(drop=["xml_to_json/input.xml"])
        self.assertTrue(any("input.xml is missing" in p for p in out), out)

    def test_missing_sources_row_is_reported(self):
        sources = "\n".join(l for l in GOOD_SOURCES.splitlines() if "`cli_todo_click`" not in l) + "\n"
        out = self._problems(sources=sources)
        self.assertTrue(any("no row for cli_todo_click" in p for p in out), out)

    def test_copied_row_without_commit_is_reported(self):
        out = self._problems(sources=GOOD_SOURCES.replace("`%s`" % ("a" * 40), "main", 1))
        self.assertTrue(any("no 40-character commit" in p for p in out), out)

    def test_missing_license_file_is_reported(self):
        out = self._problems(sources=GOOD_SOURCES.replace("licenses/a.txt", "licenses/b.txt", 1))
        self.assertTrue(any("licenses/b.txt, which is missing" in p for p in out), out)

    def test_unknown_kind_is_reported(self):
        out = self._problems(sources=GOOD_SOURCES.replace("| copied |", "| borrowed |", 1))
        self.assertTrue(any("has kind 'borrowed'" in p for p in out), out)

    def test_row_for_a_folder_that_is_not_here_is_reported(self):
        out = self._problems(sources=GOOD_SOURCES + "| `ghost` | written in style | x | n/a | x | n/a | x |\n")
        self.assertTrue(any("names ghost" in p for p in out), out)

    def test_cp1252_file_saved_as_utf8_is_reported(self):
        out = self._problems(cp1252_bytes="print('termin\u00e9')\n".encode("utf-8"))
        self.assertTrue(any("decodes as UTF-8" in p for p in out), out)

    def test_non_ascii_sources_is_reported(self):
        out = self._problems(sources=GOOD_SOURCES + "caf\u00e9\n")
        self.assertTrue(any("SOURCES.md: not ASCII" in p for p in out), out)


class CcBySaNoticeMustBeRecorded(unittest.TestCase):
    def test_a_cc_by_sa_notice_in_a_copied_folder_needs_the_license_column_to_say_so(self):
        with tempfile.TemporaryDirectory() as d:
            root = build_tree(Path(d))
            name = next(iter(PROGRAMS))
            (root / name / "jokes.py").write_text("# provided under CC BY-SA 3.0\n", encoding="ascii")
            self.assertTrue(any("CC BY-SA" in p for p in check_tree(root)), check_tree(root))
            text = (root / "SOURCES.md").read_text(encoding="utf-8")
            row = "| `%s` | copied | x | `%s` | MIT (`licenses/a.txt`)" % (name, "a" * 40)
            (root / "SOURCES.md").write_text(text.replace(row, row + "; parts CC BY-SA 3.0"), encoding="utf-8")
            self.assertEqual(check_tree(root), [])


class ScenarioReadsTheFolder(unittest.TestCase):
    def _script(self):
        return SCRIPT.read_text(encoding="utf-8")

    def test_script_is_ascii(self):
        SCRIPT.read_bytes().decode("ascii")

    def test_script_runs_every_folder_and_writes_every_row_literally(self):
        text = self._script()
        self.assertIn("'realworld'", text)
        for name in PROGRAMS:
            self.assertRegex(text, r"-Name '%s'" % re.escape(name))
            # one literal id in the skip list and one at the real row
            self.assertGreaterEqual(len(re.findall(r"id = 'self\.realworld\.%s'" % re.escape(name), text)), 2, name)

    def test_script_renames_the_cp1252_file_and_types_the_game_answers(self):
        text = self._script()
        self.assertIn("'moyenne.py.cp1252' = 'moyenne.py'", text)
        self.assertRegex(text, r"-Name 'guessing_game_input'[^\n]*-Answers ")

    def test_pass_needs_the_packaged_exe_marker(self):
        # "Entry smoke exit=0" is also logged when the interpreter fallback ran instead of the EXE
        # (CodeRabbit on PR 566), so only the EXE's own success line counts as a verified EXE.
        text = self._script()
        self.assertIn(r"'EXE smokerun: exited 0 \(ok\)'", text)
        self.assertNotIn("'Entry smoke exit=0'", text)

    def test_quiet_gui_rows_ask_for_the_timed_out_line_and_an_empty_stderr(self):
        text = self._script()
        for name in PROGRAMS:
            self.assertEqual("-QuietGui" in self._call(name), name in QUIET_GUI, name)
        self.assertIn(r"'Run Status: TIMED OUT \(hit the ~30s verification cap'", text)
        self.assertIn("$d.quietStopOk = $d.quietStopSeen -and ($runErr.Trim() -eq '')", text)
        # a quiet GUI row swaps only the EXE marker; every other part of the verdict stays
        self.assertIn("$exeOk = if ($QuietGui) { $d.quietStopOk } else { $d.entrySmokeExit0 }", text)
        self.assertIn("($d.exeFiles.Count -ge 1) -and $exeOk -and $d.entryOk", text)

    def test_drop_programs_get_their_file_and_must_write_their_output(self):
        for name in PROGRAMS:
            call = self._call(name)
            self.assertEqual("-DropFile" in call, name in DROP_PROGRAMS, name)
            if name in DROP_PROGRAMS:
                dropped, written = DROP_PROGRAMS[name]
                self.assertIn("-DropFile '%s'" % dropped, call)
                self.assertIn("-DropExpectFile '%s'" % written, call)
                self.assertIn(dropped, PROGRAMS[name])
                # the output is not shipped: a file that is already there would prove nothing
                self.assertFalse((FIXTURES / name / written).exists(), name)

    def test_drop_start_runs_the_exe_like_explorer_and_counts_in_the_verdict(self):
        text = self._script()
        # the full path of the dropped file, quoted, is the only argument
        self.assertIn("-FilePath $exe.FullName -ArgumentList ('\"' + $dropped + '\"')", text)
        self.assertIn("$dropDir = Join-Path $Work 'my files'", text)
        self.assertIn("$Details.dropOk = (-not $Details.dropTimedOut) -and ($Details.dropExitCode -eq 0) "
                      "-and $Details.dropFileOk", text)
        # -NeedsFile excuses only the check run that had no file, never the start with one
        self.assertIn("if ($DropFile -ne '') { $exeOk = $d.dropOk -and ($NeedsFile -or $d.entrySmokeExit0) }", text)
        for name in PROGRAMS:
            if "-NeedsFile" in self._call(name):
                self.assertIn(name, DROP_PROGRAMS)
                # and the console has to say why the check run stopped
                self.assertIn("-ExpectConsole ", self._call(name))

    def test_drop_start_output_joins_the_uploaded_console_log_after_it_was_read(self):
        # CodeRabbit on PR 604: the ~drop_*.txt files are not uploaded, so their text goes into the log that is,
        # and only after $boot was read, or a drop start could satisfy a check of the bootstrapper's own console
        text = self._script()
        added = text.index("Add-Content -LiteralPath (Join-Path $work '~realworld_boot.log')")
        self.assertGreater(added, text.index("$boot = Read-Text (Join-Path $work '~realworld_boot.log')"))
        for name in ("~drop_out.txt", "~drop_err.txt"):
            self.assertIn("(Read-Text (Join-Path $work '%s'))" % name, text[added:])

    def test_the_bootstrapper_must_survive_every_program(self):
        text = self._script()
        self.assertIn("$d.batKept = Test-Path -LiteralPath (Join-Path $work 'run_setup.bat')", text)
        self.assertRegex(text, r"\$fullPass = [^\n]*-and \$d\.batKept -and \$d\.consoleOk -and")

    def test_say_yes_answers_both_questions_and_still_asks_for_a_working_exe(self):
        text = self._script()
        for name in PROGRAMS:
            self.assertEqual("-SayYes" in self._call(name), name in SAY_YES, name)
        # the answers come after the lines that clear every test override, or they would be cleared again
        answers = text.index("""if ($SayYes) { $lines += @('set "HP_TEST_REPAIR_ANSWER=Y"', 'set "HP_TEST_RTM_ANSWER=Y"') }""")
        self.assertGreater(answers, text.index("""foreach ($k in $clearVars) { $lines += ('set "' + $k + '="') }"""))
        self.assertLess(answers, text.index("$lines += (('call run_setup.bat '"))
        self.assertIn("if ($SayYes) { $exeOk = $d.entrySmokeExit0 -or $d.repairVerified }", text)
        batch = (ROOT / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        for needle in ("if defined HP_TEST_REPAIR_ANSWER goto", "if defined HP_TEST_RTM_ANSWER goto",
                       "EXE verified after hidden-import recovery", "Runtime install: verified."):
            self.assertIn(needle, batch)

    def test_pasted_chat_code_keeps_its_fence_lines(self):
        lines = (FIXTURES / "chat_paste_fences" / "bill_splitter.py.pasted").read_text(encoding="ascii").splitlines()
        self.assertEqual((lines[0], lines[-1]), ("```python", "```"))
        self.assertIn("'bill_splitter.py.pasted' = 'bill_splitter.py'", self._call("chat_paste_fences"))

    def test_beginner_mistakes_are_still_in_the_files(self):
        # each of these files is here for one mistake; a tidy-up or a line-ending rewrite must not repair it
        reqs = (FIXTURES / "watermark_utf16_reqs" / "requirements.txt").read_bytes()
        self.assertTrue(reqs.startswith(b"\xff\xfe"))
        self.assertIn("customtkinter==", reqs.decode("utf-16"))
        for name, wrong in (("csv_to_json_prompt", {"csv", "json"}), ("sales_report_stdlib_reqs", {"os", "tkinter"})):
            lines = (FIXTURES / name / "requirements.txt").read_text(encoding="ascii").split()
            self.assertLessEqual(wrong, set(lines), name)
        self.assertRegex((FIXTURES / "json_to_yaml_args" / "requirements.txt").read_text(encoding="ascii"),
                         r"(?m)^python=3\.7\.6=")
        guests = (FIXTURES / "csv_from_excel_ansi" / "guests.csv").read_bytes()
        self.assertIn("Jos\u00e9", guests.decode("cp1252"))
        with self.assertRaises(UnicodeDecodeError):
            guests.decode("utf-8")
        for name, file in (("colab_pip_line", "student_scores.py"), ("windows_path_escape", "clean_contacts.py")):
            code = (FIXTURES / name / (file + ".pasted")).read_text(encoding="ascii")
            with self.assertRaises(SyntaxError):
                compile(code, file, "exec")
            self.assertIn("'%s.pasted' = '%s'" % (file, file), self._call(name))
        self.assertEqual([p.name for p in (FIXTURES / "notebook_only").rglob("*.py")], [])
        # the files git must keep byte for byte
        attributes = (FIXTURES / ".gitattributes").read_text(encoding="ascii")
        for path in ("csv_from_excel_ansi/*.csv", "watermark_utf16_reqs/requirements.txt"):
            self.assertIn(path + " -text", attributes)

    def test_a_requirements_file_must_stay_readable(self):
        # the first run of watermark_utf16_reqs ended well although setup had appended ASCII lines to its UTF-16 file
        text = self._script()
        self.assertIn(r"$d.reqsOk = ([System.IO.File]::ReadAllText($reqs) -notmatch '[^\t\r\n\x20-\x7E]')", text)
        self.assertRegex(text, r"\$fullPass = [^\n]*-and \$d\.reqsOk -and")
        for path in FIXTURES.glob("*/requirements.txt"):
            data = path.read_bytes()
            shipped = data.decode("utf-16" if data[:2] == b"\xff\xfe" else "ascii")
            self.assertNotRegex(shipped, r"[^\t\r\n\x20-\x7E]", path)

    def test_launch_arguments_follow_the_batch_file(self):
        text = self._script()
        self.assertIn("(('call run_setup.bat ' + $RunArgs).TrimEnd() + ' > ~realworld_boot.log 2>&1 < ' + $stdin)", text)
        for name in PROGRAMS:
            call = self._call(name)
            self.assertEqual("-RunArgs" in call, name in RUN_ARGS, name)
            if name in RUN_ARGS:
                self.assertIn("-RunArgs '%s'" % RUN_ARGS[name], call)
                self.assertIn(RUN_ARGS[name].split()[0], PROGRAMS[name])

    def test_a_web_server_has_to_serve_its_page_from_the_finished_exe(self):
        text = self._script()
        for name in PROGRAMS:
            call = self._call(name)
            self.assertEqual("-PageUrl" in call, name in PAGE_PROGRAMS, name)
            if name in PAGE_PROGRAMS:
                self.assertIn("-PageUrl '%s'" % PAGE_PROGRAMS[name], call)
                self.assertIn("-PageExpect ", call)
        self.assertIn("$Details.pageOk = ($resp.StatusCode -eq 200) -and ([string]$resp.Content -match $PageExpect)", text)
        # the visit happens during the check run, before the wait for its end, and the answer has to come from the EXE
        self.assertLess(text.index("if ($PageUrl -ne '') { Invoke-PageVisit "),
                        text.index("if (-not $p.WaitForExit($leftMs))"))
        self.assertIn("$dist = (Join-Path $Work 'dist') + '\\*'", text)
        self.assertIn("($_.ProcessId -in $ids) -and ($_.ExecutablePath -like $dist)", text)
        # only the EXE marker is swapped; the page counts in the verdict and is a check of its own
        self.assertIn("if ($PageUrl -ne '') { $exeOk = $d.pageFromExe -and $d.pagePortFree }", text)
        self.assertRegex(text, r"\$fullPass = [^\n]*-and \(\$PageUrl -eq '' -or \$d\.pageOk\) -and")

    def test_the_port_of_a_server_is_free_before_and_after_and_the_visit_counts_as_run_time(self):
        # CodeRabbit on PR 617: another program on the port could answer in the place of the EXE, a server that was not
        # stopped would hold the port for the next run, and the visit came on top of -TimeoutSec
        text = self._script()
        before = text.index("if (($PageUrl -ne '') -and (Test-PortBusy ([uri]$PageUrl).Port)) { throw ")
        self.assertLess(before, text.index("$p = Start-Process -FilePath 'cmd.exe'"))
        self.assertLess(text.index("foreach ($lp in $left) { Stop-Process"),
                        text.index("$Details.pagePortFree = -not (Test-PortBusy $port)"))
        self.assertIn("$leftMs = [Math]::Max(1000, $TimeoutSec * 1000 - [int]$sw.ElapsedMilliseconds)", text)
        self.assertIn("if (-not $p.WaitForExit($leftMs))", text)

    def test_no_program_gets_a_key_of_the_person_who_runs_the_tests(self):
        # CodeRabbit on PR 617: .env does not replace a BOT_TOKEN that is already set, so the bot would go online
        text = self._script()
        cleared = text[text.index("$clearVars = @("):text.index("$clearVars += @(")]
        for name in ("BOT_TOKEN", "OPENAI_API_KEY", "OPENAI_ADMIN_KEY"):
            self.assertIn("'%s'" % name, cleared)

    def test_the_made_venv_is_real_and_its_packages_must_stay_out_of_the_list(self):
        text = self._script()
        for name in PROGRAMS:
            call = self._call(name)
            self.assertEqual("-MakeVenv" in call, name in MADE_VENVS, name)
            if name in MADE_VENVS:
                self.assertIn("-MakeVenv '%s'" % MADE_VENVS[name], call)
                self.assertIn("-ReqsOnly '^(requests|certifi)$'", call)
                # made by the scenario, never stored
                self.assertFalse((FIXTURES / name / MADE_VENVS[name]).exists(), name)
        self.assertIn("& python -m venv (Join-Path $work $MakeVenv)", text)
        self.assertIn("$d.reqsOk = $d.reqsOk -and ($listed.Count -gt 0) -and ($d.reqsExtra -eq '')", text)

    def test_tutorial_programs_still_do_what_their_tutorial_does(self):
        # each of these files is here for one step; a tidy-up must not take it away
        tutorials = list(PROGRAMS)[list(PROGRAMS).index("argparse_square"):]
        code = {name: "\n".join(p.read_text(encoding="ascii") for p in sorted((FIXTURES / name).glob("*.py")))
                for name in tutorials}
        self.assertNotIn("import", code["pgzero_catch"])
        self.assertNotIn("run(", code["fastapi_first_api"])
        self.assertIn("app.run(debug=True)", code["flask_guestbook"])
        self.assertNotIn("main()", code["pytest_first_test"])
        self.assertIn("playwright", code["playwright_first_page"])
        self.assertNotIn("api_key", code["openai_first_request"])
        self.assertIn("PyQt5==5.15.2", (FIXTURES / "contacts_pyqt" / "requirements.txt").read_text(encoding="ascii"))
        self.assertEqual([p.name for p in (FIXTURES / "src_layout_greeter").glob("*.py")], [])
        # the bot stays offline: the token it reads is the placeholder it looks for
        self.assertEqual((FIXTURES / "discord_bot_dotenv" / "dotenv.txt").read_text(encoding="ascii").strip(),
                         "BOT_TOKEN=paste-your-token-here")
        self.assertIn('token == "paste-your-token-here"', code["discord_bot_dotenv"])
        self.assertIn("'dotenv.txt' = '.env'", self._call("discord_bot_dotenv"))
        # no tutorial text or code is copied: SOURCES.md links each one instead
        rows = _sources_rows((FIXTURES / "SOURCES.md").read_text(encoding="ascii"))
        for name in tutorials:
            self.assertEqual(rows[name][0], "written in style", name)
            self.assertIn("https://", rows[name][1], name)

    def test_script_sets_its_own_exit_code(self):
        text = self._script().rstrip()
        self.assertTrue(text.endswith("exit 0"), text[-80:])
        self.assertIn("exit 1", text)

    def test_workflow_runs_the_script_in_contract_uv_and_uploads_its_logs(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        idx = text.index("tests\\selfapps_realworld_programs.ps1")
        step = text[text.rfind("- name:", 0, idx):idx]
        self.assertIn("matrix.mode == 'contract-uv'", step)
        self.assertNotIn("continue-on-error", step, "a new test gates from its first run")
        for name in ("~realworld_boot.log", "~setup.log", "~run.out.txt", "~run.err.txt", "~bootstrap.status.json"):
            self.assertIn("tests/~selftest_realworld_*/" + name, text)
            self.assertIn("tests\\~selftest_realworld_*\\" + name, text)

    def _call(self, name):
        """The text of one program's Invoke-RealworldRun call, up to the row it writes."""
        text = self._script()
        start = text.index("$r = Invoke-RealworldRun -Name '%s'" % name)
        return text[start:text.index("Write-NdjsonRow", start)]

    @staticmethod
    def _ps_string(call, key):
        m = re.search(r"\b%s\s*=\s*'((?:[^']|'')*)'" % key, call)
        return m.group(1).replace("''", "'") if m else None

    def test_only_the_listed_programs_run_as_known_issues(self):
        for name in PROGRAMS:
            call = self._call(name)
            self.assertEqual("-KnownIssue" in call, name in KNOWN_ISSUES, name)

    def test_each_known_issue_names_its_fix_state_and_recorded_failure(self):
        for name in KNOWN_ISSUES:
            call = self._call(name)
            fix = self._ps_string(call, "fix")
            self.assertTrue(fix and len(fix) > 20, (name, fix))
            self.assertIn(self._ps_string(call, "state"), ("ok", "error", "no_python_files", "timeout", "missing"), name)
            match = self._ps_string(call, "match")
            self.assertTrue(match, name)
            self.assertRegex(KNOWN_FAILURE_SAMPLES[name], match, name)
        self.assertEqual(set(KNOWN_FAILURE_SAMPLES), KNOWN_ISSUES)

    def test_known_issue_row_passes_only_while_the_run_fails_the_recorded_way(self):
        text = self._script()
        # the ordinary verdict is computed first and kept as fullPass
        self.assertIn("$fullPass = $d.fixtureFound -and (-not $d.timedOut) -and ($d.exitCode -eq 0)", text)
        # a known issue needs the full verdict to be false, the recorded state and the recorded text
        self.assertIn("$pass = $d.fixtureFound -and $timedOutOk -and (-not $d.error) -and (-not $fullPass) "
                      "-and $d.knownIssueStateOk -and $d.knownIssueSeen", text)
        # a timeout is allowed only for a known issue recorded as one, and then it is what the state check asks for
        self.assertIn("$timedOutOk = (-not $d.timedOut) -or ($d.knownIssueState -eq 'timeout')", text)
        # a known issue that starts to pass says so instead of passing quietly
        self.assertIn("$d.knownIssueFixed = $fullPass", text)
        # the recorded text is looked for in the logs and in the program's own stderr
        self.assertRegex(text, r"\$d\.knownIssueSeen = \[bool\]\(\(\$combined \+ \"`n\" \+ \$runErr\) -match ")

    def test_a_known_issue_excuses_only_the_checks_it_names(self):
        # CodeRabbit on PR 604: a recorded failure must not hide a second one. `fails` lists the checks that failed in the
        # recorded run, and the row needs exactly those to fail: json_to_csv_drop still has to convert the dropped file,
        # and sort_files_alphabetically still has to move apple.txt
        text = self._script()
        for check in KNOWN_FAILED_CHECKS:
            self.assertRegex(text, r"(?m)^        %s\s+= " % check, check)
        self.assertIn("$d.failedChecks = @($checks.Keys | Where-Object { -not $checks[$_] }) -join ' '", text)
        self.assertIn("$d.knownIssueFailsOk = ($d.failedChecks -eq $d.knownIssueFails)", text)
        self.assertIn("$pass = $pass -and $d.knownIssueFailsOk", text)
        for name in KNOWN_ISSUES:
            fails = (self._ps_string(self._call(name), "fails") or "").split()
            self.assertTrue(fails, name)
            # in the order of the script's list, so the two strings can be compared as they are
            self.assertEqual(fails, [c for c in KNOWN_FAILED_CHECKS if c in fails], name)
        self.assertNotIn("dropOk", self._ps_string(self._call("json_to_csv_drop"), "fails"))
        self.assertNotIn("fileOk", self._ps_string(self._call("sort_files_alphabetically"), "fails"))

    def test_a_known_hang_has_a_short_run_limit(self):
        # A known issue recorded as a timeout would otherwise hold the lane for the full 15 minutes on every run.
        for name in KNOWN_ISSUES:
            call = self._call(name)
            if self._ps_string(call, "state") == "timeout":
                m = re.search(r"-TimeoutSec (\d+)", call)
                self.assertTrue(m and int(m.group(1)) <= 300, name)
        self.assertIn("$p.WaitForExit($leftMs)", self._script())

    def test_a_known_hang_needs_the_left_over_stop_marker(self):
        # CodeRabbit on PR 576: the warning printed before the EXE starts is in every run, so a timeout known issue
        # also needs ~smokerun_killed.txt still in the scratch folder: the silent stop fired and the check never
        # returned (run_setup.bat deletes the marker once ~exe_smokerun.ps1 comes back). Any other hang stays red.
        text = self._script()
        self.assertIn("$d.smokerunKilledLeft = Test-Path -LiteralPath (Join-Path $work '~smokerun_killed.txt')", text)
        self.assertIn("$d.knownIssueStateOk = if ($d.knownIssueState -eq 'timeout') { $d.timedOut -and "
                      "$d.smokerunKilledLeft } else { ($d.statusState -eq $d.knownIssueState) }", text)

    def test_processes_left_running_from_the_scratch_folder_are_stopped(self):
        # CodeRabbit on PR 576: the one-file EXE's child outlives the stopped bootloader, so taskkill /T on the
        # launch shell cannot reach it; anything still running from the scratch folder is stopped after the run.
        text = self._script()
        self.assertIn("Get-CimInstance Win32_Process", text)
        self.assertRegex(text, r"ExecutablePath -like \(\$work \+ '\\\*'\)")
        self.assertIn("$d.leftoverStopped", text)
        # CodeRabbit on PR 576: the stop is checked, not only attempted; what still runs from the folder is counted
        self.assertIn("$d.leftoverRunning = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object { "
                      "$_.ExecutablePath -and ($_.ExecutablePath -like ($work + '\\*')) }).Count", text)

    def test_a_scratch_folder_that_cannot_be_deleted_fails_the_row(self):
        # CodeRabbit on PR 566: if the old scratch folder survives, an earlier run's logs could satisfy a known-issue
        # row, so a failed delete stops the run with an error instead of carrying on.
        text = self._script()
        self.assertIn("Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction Stop", text)
        self.assertIn("if (Test-Path -LiteralPath $work) { throw ", text)

    def test_every_hp_test_override_is_cleared_too(self):
        # CodeRabbit on PR 566: an HP_TEST_* value in the caller's shell would reach run_setup.bat.
        self.assertRegex(self._script(), r"\$clearVars \+= @\([^\n]*-like 'HP_TEST_\*'")

    def test_workflow_uploads_the_json_file_the_xml_program_writes(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        for path in ("tests/~selftest_realworld_*/output.json", "tests\\~selftest_realworld_*\\output.json",
                     "tests/~selftest_realworld_*/dist/output.json", "tests\\~selftest_realworld_*\\dist\\output.json"):
            self.assertIn(path, text)

    def test_registry_names_every_row(self):
        text = REGISTRY.read_text(encoding="utf-8")
        for name in PROGRAMS:
            self.assertIn("self.realworld.%s" % name, text)


if __name__ == "__main__":
    unittest.main()
