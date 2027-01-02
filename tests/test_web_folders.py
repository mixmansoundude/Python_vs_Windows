"""README REQ-007.25 to REQ-007.29 and REQ-007.32: the page folders of a Flask app go into its EXE (found by PR 617).

  * tools/web_folders.py names the folders Flask would look in, and no others;
  * tools/fast_check.ps1 takes the EXE as stale when a page in them changed since the build (through a real pwsh);
  * run_setup.bat hands the folders to every PyInstaller and Nuitka build line;
  * the judge of tests/selfapps_flask_pages.ps1 names each rule a bad run breaks. That script is the proof on Windows: it
    reads the pages of the running EXE (rows self.flask.pages*, contract-uv lane).
ASCII only.
"""
import base64
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from judge_support import PWSH, case, registry_ids, run_cases, step_block
from test_fast_check import make_unreadable

REPO = Path(__file__).resolve().parent.parent
HELPER = REPO / "tools" / "web_folders.py"
SCRIPT = REPO / "tests" / "selfapps_flask_pages.ps1"
BATCH = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace").replace("\r\n", "\n")
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
FLASK = "from flask import Flask\napp = Flask(__name__)\n"


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, files):
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def scan(self, files, entry="app.py"):
        """The record's folder lines, with / as the separator; [] when no record is written."""
        self.write(files)
        record = self.root / "~web_folders.txt"
        if record.exists():
            record.unlink()
        proc = subprocess.run([sys.executable, "-I", str(HELPER), entry, record.name], cwd=str(self.root),
                              capture_output=True, text=True, timeout=60)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "", ""))
        if not record.exists():
            return []
        self.lines = record.read_text(encoding="utf-8").replace(os.sep, "/").splitlines()
        return [ln for ln in self.lines if ln[:2] in ("D|", "S|")]


class Helper(Folder):
    PAGES = {"templates/a.html": "a", "static/s.css": "s", "notes/n.txt": "n"}

    def test_the_two_usual_folders_and_nothing_else(self):
        self.assertEqual(self.scan({"app.py": FLASK, **self.PAGES}), ["D|static", "D|templates"])
        self.assertEqual([ln.split("|")[1] for ln in self.lines if ln.startswith("F|")], ["static/s.css", "templates/a.html"])

    def test_no_flask_no_record(self):
        for text in ("print('hi')\n", "import flask\n", "from x import Flask\nFlask(1)\n", "def broken(:\n"):
            with self.subTest(text=text):
                self.assertEqual(self.scan({"app.py": text, **self.PAGES}), [])

    def test_ways_to_write_it(self):
        for text in ("import flask\napp = flask.Flask(__name__)\n", "import flask as f\napp = f.Flask(__name__)\n",
                     "from flask import Flask as F\ndef make():\n    return F('x')\n",
                     "from flask import *\nfrom flask import Flask\napp = Flask(__name__, static_url_path='')\n"):
            with self.subTest(text=text):
                self.assertEqual(self.scan({"app.py": text, **self.PAGES}), ["D|static", "D|templates"])

    def test_a_star_import_gives_flask_and_blueprint(self):
        # CodeRabbit, PR 628: "from flask import *" recorded no folder, so the EXE answered every page with error 500.
        files = {
            "app.py": "from flask import *\nimport shop\napp = Flask(__name__)\n",
            "shop/__init__.py": "from flask import *\nbp = Blueprint('shop', __name__, template_folder='shop_pages')\n",
            "shop/shop_pages/s.html": "s",
            "templates/a.html": "a",
        }
        self.assertEqual(self.scan(files), ["D|shop/shop_pages", "D|templates"])

    def test_a_folder_the_program_names(self):
        app = "import os\nfrom flask import Flask\napp = Flask(__name__, template_folder='web/html', static_folder=None)\n"
        self.assertEqual(self.scan({"app.py": app, "web/html/a.html": "a", **self.PAGES}), ["D|web/html"])

    def test_a_folder_the_program_works_out(self):
        app = "import os\nfrom flask import Flask\napp = Flask(__name__, template_folder=os.path.join(os.getcwd(), 'templates'))\n"
        self.assertEqual(self.scan({"app.py": app, "templates/a.html": "a"}), ["D|templates"])

    def test_packages_and_blueprints(self):
        files = {
            "run.py": "from site_app import create_app\ncreate_app().run()\n",
            "site_app/__init__.py": "from flask import Flask\ndef create_app():\n    from . import shop\n    from .admin import views\n    return Flask(__name__)\n",
            "site_app/templates/a.html": "a",
            "site_app/shop.py": "from flask import Blueprint\nbp = Blueprint('shop', __name__, template_folder='shop_pages')\n",
            "site_app/shop_pages/s.html": "s",
            "site_app/admin/__init__.py": "",
            "site_app/admin/views.py": "from flask import Blueprint\nbp = Blueprint('admin', __name__, static_folder='../files')\n",
            "site_app/files/f.css": "f",
            "templates/not_this_one.html": "Flask looks next to the package, not here",
        }
        self.assertEqual(self.scan(files, "run.py"), ["D|site_app/files", "D|site_app/shop_pages", "D|site_app/templates"])

    def test_an_app_the_program_does_not_import_is_left_out(self):
        files = {"app.py": FLASK, "templates/a.html": "a", "old/app.py": FLASK, "old/templates/o.html": "o"}
        self.assertEqual(self.scan(files), ["D|templates"])

    def test_never_the_program_folder_or_one_outside(self):
        app = "from flask import Flask\nFlask(__name__, template_folder='.', static_folder='..')\nFlask(__name__, template_folder='/etc')\n"
        self.assertEqual(self.scan({"app.py": app, "a.html": "a"}), [])

    def test_missing_and_empty_folders_are_noted_and_not_used(self):
        (self.root / "static").mkdir()
        self.assertEqual(self.scan({"app.py": FLASK}), [])
        self.assertEqual(self.lines, ["N|static", "N|templates"])

    def test_a_dragged_entry_comes_with_its_full_path(self):
        self.assertEqual(self.scan({"app.py": FLASK, **self.PAGES}, str(self.root / "app.py")), ["D|static", "D|templates"])

    def test_folders_given_without_a_keyword(self):
        app = ("from flask import Blueprint, Flask\napp = Flask(__name__, None, 'assets')\n"
               "bp = Blueprint('shop', __name__, 'shop_files', None, 'shop_pages')\n")
        files = {"app.py": app, "assets/a.css": "a", "shop_files/f.css": "f", "shop_pages/s.html": "s", **self.PAGES}
        self.assertEqual(self.scan(files), ["D|assets", "D|shop_files", "D|shop_pages", "D|templates"])

    def test_an_app_named_after_a_package_looks_in_that_package(self):
        files = {"app.py": "import site_app\nfrom flask import Flask\napp = Flask('site_app')\n", "site_app/__init__.py": "",
                 "site_app/templates/a.html": "a", "templates/not_this_one.html": "n"}
        self.assertEqual(self.scan(files), ["D|site_app/templates"])

    @unittest.skipIf(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, "needs a file this user cannot read")
    def test_a_page_that_cannot_be_read_is_noted_so_the_next_run_builds_again(self):
        self.write({"app.py": FLASK, "templates/a.html": "a"})
        (self.root / "templates" / "a.html").chmod(0)
        self.assertEqual(self.scan({}), ["D|templates"])
        self.assertIn("F|templates/a.html|unreadable", self.lines)

    def test_a_page_whose_read_fails_is_noted_on_every_system(self):
        # CodeRabbit, PR 628: the test above needs a file its user cannot read, so Windows and root skip it. Here the read fails
        # by hand.
        self.write({"app.py": FLASK, "templates/a.html": "a"})
        spec = importlib.util.spec_from_file_location("web_folders_under_test", HELPER)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        real_open = open

        def locked(path, *args, **kwargs):
            if str(path).endswith("a.html"):
                raise OSError("held by another program")
            return real_open(path, *args, **kwargs)

        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)
        with mock.patch.object(helper, "open", locked, create=True):
            lines = [ln.replace(os.sep, "/") for ln in helper.record_lines("app.py")]
        self.assertEqual(lines, ["N|static", "D|templates", "F|templates/a.html|unreadable"])

    def test_a_folder_name_with_a_line_break_writes_no_second_line(self):
        # PR 628 review: the name went into the record as it is, and run_setup.bat reads the record line by line.
        for brk in ("\\n", "\\r"):
            with self.subTest(brk=brk):
                app = ("from flask import Flask\napp = Flask(__name__, template_folder='x%sD|static', static_folder=None)\n"
                       % brk)
                self.assertEqual(self.scan({"app.py": app, "static/s.css": "s"}), [])

    def test_a_name_that_is_not_safe_on_a_command_line_is_reported_not_used(self):
        app = "from flask import Flask\napp = Flask(__name__, template_folder='my pages')\n"
        self.assertEqual(self.scan({"app.py": app, "my pages/a.html": "a", "static/s.css": "s"}), ["S|my pages", "D|static"])


@unittest.skipUnless(PWSH, "pwsh not available")
class Reuse(Folder):
    """The record is written before the build, the hash after the run, as run_setup.bat does."""

    def fresh(self, mode="check"):
        proc = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", str(REPO / "tools" / "fast_check.ps1"), "dist/a.exe", mode],
                              cwd=str(self.root), capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.stderr, "")
        return proc.stdout.strip() == "fresh"

    def build(self):
        self.scan({"app.py": FLASK, "templates/sub/a.html": "a", "templates/b.html": "b", "static/s.css": "s", "dist/a.exe": "x"})
        self.fresh("write")

    def test_the_same_pages_are_fresh_and_a_file_elsewhere_does_not_count(self):
        self.build()
        self.write({"uploads/u.txt": "u"})
        self.assertTrue(self.fresh())

    def test_a_changed_added_or_deleted_page_is_stale(self):
        changes = {
            "changed": lambda: self.write({"templates/sub/a.html": "A2"}),
            "added": lambda: self.write({"templates/c.html": "c"}),
            "deleted": lambda: (self.root / "static" / "s.css").unlink(),
            "record gone": lambda: (self.root / "~web_folders.txt").unlink(),
        }
        for name, change in changes.items():
            with self.subTest(name):
                self.build()
                self.assertTrue(self.fresh())
                change()
                self.assertFalse(self.fresh())
                extra = self.root / "templates" / "c.html"
                if extra.exists():
                    extra.unlink()

    def test_the_first_file_of_a_missing_or_an_empty_folder_is_stale(self):
        for name in ("static/s.css", "templates/a.html"):
            with self.subTest(name):
                (self.root / "templates").mkdir(exist_ok=True)
                self.scan({"app.py": FLASK, "dist/a.exe": "x"})
                self.fresh("write")
                self.assertTrue(self.fresh())
                self.write({name: "new"})
                self.assertFalse(self.fresh())
                (self.root / name).unlink()

    def test_a_page_that_cannot_be_read_is_not_fresh(self):
        # CodeRabbit, PR 628: a failed read kept the hash of the page before it, so a twin of that page still counted.
        self.scan({"app.py": FLASK, "templates/a.html": "same", "templates/b.html": "same", "dist/a.exe": "x"})
        self.fresh("write")
        self.assertTrue(self.fresh())
        make_unreadable(self, self.root / "templates" / "b.html")
        proc = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", str(REPO / "tools" / "fast_check.ps1"), "dist/a.exe",
                               "check"], cwd=str(self.root), capture_output=True, text=True, timeout=60)
        self.assertNotEqual(proc.stdout.strip(), "fresh", proc.stderr)  # stderr may hold PowerShell's own error text

    def test_a_page_changed_while_the_program_ran_is_stale(self):
        self.scan({"app.py": FLASK, "templates/a.html": "a", "dist/a.exe": "x"})
        self.write({"templates/a.html": "changed during the check run"})
        self.fresh("write")
        self.assertFalse(self.fresh())


class BatchSide(unittest.TestCase):
    def test_the_payload_is_in_sync(self):
        m = re.search(r'(?m)^set "HP_WEB_FOLDERS=([A-Za-z0-9+/=]+)"$', BATCH)
        self.assertIsNotNone(m)
        self.assertEqual(base64.b64decode(m.group(1)), HELPER.read_bytes().replace(b"\r\n", b"\n"))

    def test_called_once_after_the_curated_flags_and_before_the_build(self):
        call = "if defined HP_BUILD_OK call :web_folder_flags\n"
        self.assertEqual(BATCH.count(call), 1)
        self.assertLess(BATCH.index("call :compute_collect_flags\n"), BATCH.index(call))
        self.assertLess(BATCH.index(call), BATCH.index('"%HP_PY%" %HP_STD_PYI% -m PyInstaller -y'))

    def test_every_build_line_gets_the_folders(self):
        # %HP_STD_PYI% and %HP_STD_BUILD% hold the option that keeps the user's folder out of the tool's imports.
        run = re.compile(r'"%HP_PY%" (?:%HP_STD_[A-Z]+% )?-m ')
        lines = [ln.strip() for ln in BATCH.split("\n") if run.match(ln.strip())]
        pyinstaller = [ln for ln in lines if " -m PyInstaller -y " in ln]
        nuitka = [ln for ln in lines if " -m nuitka --onefile " in ln]
        self.assertEqual((len(pyinstaller), len(nuitka)), (5, 2))
        for ln in pyinstaller:
            self.assertIn(" %HP_PYI_COLLECT% ", ln)
        for ln in nuitka:
            self.assertIn(" --output-dir=dist%HP_WEB_NUITKA% -o ", ln)
        self.assertIn('set "HP_PYI_COLLECT=%HP_PYI_COLLECT%%HP_WEB_FLAGS%"\n', BATCH)


FLAGS = "--add-data shop\\pages;shop\\pages --add-data static;static --add-data templates;templates"
CONSOLE = "\r\n".join([
    "x [INFO] Your Flask app shows pages from these folders, so setup puts a copy of them in the EXE: shop\\pages static templates",
    "x [INFO] After you change a file in them, run run_setup.bat again. It builds a new EXE with the change.",
    "x [INFO] To build the EXE yourself, add this to the PyInstaller command: " + FLAGS,
    "x [INFO] Building standalone executable -- this may take a minute or two...",
])
GOOD = dict(Kind="first", HomePage="200 <h1>HOME_ONE</h1>", CssPage="200 h1 { color: rebeccapurple; }", ShopPage="200 SHOP_PAGE",
            FromExe=True, Console=CONSOLE, Listing=" 'templates\\\\home.html'", ExitCode=0, TimedOut=False)
EDIT = dict(GOOD, Kind="edit", HomePage="200 <h1>HOME_TWO</h1>", Listing="",
            Console="x [INFO] Fast path: a changed file in the page folders of your Flask app counts as such a change too.\r\n" + CONSOLE)
REUSE = dict(EDIT, Kind="reuse", Console="x [INFO] Fast path: reusing dist\\a.exe")
BAD = {
    "error_500": (dict(GOOD, HomePage="500 Internal Server Error"), "the home page"),
    "no_answer": (dict(GOOD, HomePage=""), "the home page"),
    "css_404": (dict(GOOD, CssPage="404 Not Found"), "style sheet"),
    "shop_500": (dict(GOOD, ShopPage="500 Internal Server Error"), "shop package"),
    "not_the_exe": (dict(GOOD, FromExe=False), "not the EXE"),
    "exit_one": (dict(GOOD, ExitCode=1), "exited 1"),
    "timed_out": (dict(GOOD, TimedOut=True), "15 minutes"),
    "no_note": (dict(GOOD, Console=CONSOLE.replace("After you change", "If you change")), "the console lacks"),
    "swept": (dict(GOOD, Listing="'templates\\\\home.html' 'private\\\\price_list.txt'"), "folder private"),
    "no_listing": (dict(GOOD, Listing=""), "does not name home.html"),
    "old_page": (dict(EDIT, HomePage="200 HOME_ONE"), "HOME_TWO"),
    "edit_not_built": (dict(EDIT, Console=CONSOLE.replace("Building standalone", "x")), "no EXE was built"),
    "edit_not_explained": (dict(EDIT, Console=CONSOLE), "a changed page makes it build again"),
    "built_again": (dict(REUSE, Console=CONSOLE), "built again"),
}


class Scenario(unittest.TestCase):
    def test_the_row_ids_are_registered_and_the_step_is_wired(self):
        text = SCRIPT.read_text(encoding="ascii")
        rows = dict(re.findall(r"id = '([^']+)'; req = '([^']+)'", text))
        self.assertEqual(rows, {"self.flask.pages": "REQ-007.25, REQ-007.26, REQ-007.27, REQ-007.29, REQ-007.32", "self.flask.pages.edit": "REQ-007.28", "self.flask.pages.reuse": "REQ-007.28"})
        self.assertLessEqual(set(rows), registry_ids((REPO / "docs" / "agent-ndjson.md").read_text(encoding="utf-8")))
        workflow = WORKFLOW.read_text(encoding="utf-8")
        block = step_block(workflow, "selfapps_flask_pages.ps1")
        self.assertIsNotNone(block)
        self.assertIn("matrix.mode == 'contract-uv'", block)
        self.assertNotIn("continue-on-error", block)
        self.assertIn("            tests/~selftest_flaskpages/~*.log\n", workflow)

    @unittest.skipUnless(PWSH, "pwsh not available")
    def test_the_judge(self):
        cases = [case(n, "Get-FlaskPagesProblems", **a) for n, a in (("good", GOOD), ("edit", EDIT), ("reuse", REUSE))]
        cases += [case(n, "Get-FlaskPagesProblems", **a) for n, (a, _) in BAD.items()]
        with tempfile.TemporaryDirectory() as tmp:
            got = run_cases(SCRIPT, ["Get-FlaskPagesProblems"], cases, tmp)
        for name in ("good", "edit", "reuse"):
            self.assertFalse(got[name], name)
        for name, (_, words) in BAD.items():
            self.assertIn(words, str(got[name]), name)


if __name__ == "__main__":
    unittest.main()
