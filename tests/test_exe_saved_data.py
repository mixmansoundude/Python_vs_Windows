"""README REQ-016.25 to .29: which programs get the note that the EXE does not keep what they save.

tools/exe_saved_data.py is run on small programs the way the batch file runs it. LOST are ways a program saves a file in
the folder of its own __file__, KEPT are programs that must not be told anything. tests/selfapps_exe_saved_data.ps1 shows
on Windows that the file of the first one is really gone and that the advice keeps it.
"""
import base64
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / 'tools' / 'exe_saved_data.py'
BATCH = REPO / 'run_setup.bat'
NOTE = "   Line %d of %s saves a file in the program's folder (from __file__, line %d of %s)."

# name: (program, line of the write, line of __file__), as the note has to name them
LOST = {
    'expense tracker': ('''\
        import json
        from pathlib import Path
        DATA_FILE = Path(__file__).parent / "expenses.json"
        def save(expenses):
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(expenses, f)
        ''', 5, 3),
    'os.path': ('''\
        import os
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(BASE_DIR, "data", "notes.txt")
        f = open(path, mode="a")
        ''', 4, 2),
    'path method': ('''\
        import pathlib
        here = pathlib.Path(__file__).resolve().parent
        (here / "score.txt").write_text("1")
        ''', 3, 2),
    'path open': ('''\
        from pathlib import Path
        p = Path(__file__).with_name("log.txt")
        with p.open("a") as f:
            f.write("x")
        ''', 3, 2),
    'chdir to the script': ('''\
        import os
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        FILENAME = "tasks.json"
        def save(tasks):
            with open(FILENAME, "w") as f:
                f.write(str(tasks))
        ''', 5, 2),
    'sqlite': ('''\
        import os, sqlite3
        DB = os.path.join(os.path.dirname(__file__), "app.db")
        def connect():
            return sqlite3.connect(DB)
        ''', 4, 2),
    'class that is given the path': ('''\
        from pathlib import Path
        class Store:
            def __init__(self, path):
                self.path = Path(path)
            def save(self, text):
                with open(self.path, "w") as f:
                    f.write(text)
        store = Store(Path(__file__).parent / "todo.txt")
        ''', 6, 8),
    'default value': ('''\
        from pathlib import Path
        DEFAULT = Path(__file__).parent / "todo.txt"
        def save(text, path=DEFAULT):
            path.write_text(text)
        ''', 4, 2),
    'function that gives the path': ('''\
        import os
        def data_path(name):
            return os.path.join(os.path.dirname(__file__), name)
        def save(df):
            df.to_excel(data_path("report.xlsx"), index=False)
        ''', 5, 3),
    'class attribute': ('''\
        from pathlib import Path
        class Config:
            DATA = Path(__file__).parent / "settings.json"
        def save():
            Config.DATA.write_text("{}")
        ''', 5, 3),
    'f-string and Excel workbook': ('''\
        import os
        from openpyxl import Workbook
        folder = os.path.dirname(os.path.realpath(__file__))
        wb = Workbook()
        wb.save(f"{folder}/out.xlsx")
        ''', 5, 3),
    'string addition': ('''\
        import os
        folder = os.path.dirname(__file__)
        open(folder + "/out.txt", "w").write("x")
        ''', 3, 2),
    'path changed step by step': ('''\
        from pathlib import Path
        p = Path(__file__).parent
        p = p / "data"
        p = p / "x.csv"
        p.write_text("x")
        ''', 5, 2),
    'log file': ('''\
        import logging
        from pathlib import Path
        logging.basicConfig(filename=Path(__file__).parent / "app.log")
        ''', 3, 3),
    'only when nothing else is given': ('''\
        import sys
        from pathlib import Path
        out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "out.csv"
        open(out, "w").write("x")
        ''', 4, 3),
    'button handler inside a function': ('''\
        import os
        def main():
            path = os.path.join(os.path.dirname(__file__), "notes.txt")
            def on_click():
                open(path, "w").write("x")
            return on_click
        ''', 5, 3),
    'copy': ('''\
        import shutil
        from pathlib import Path
        shutil.copy("input.txt", Path(__file__).parent / "backup.txt")
        ''', 3, 3),
    'chdir there and back': ('''\
        import os
        old = os.getcwd()
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        open("state.txt", "w").write("x")
        os.chdir(old)
        ''', 4, 3),
    'chdir to the same folder twice': ('''\
        import os
        HERE = os.path.dirname(os.path.abspath(__file__))
        os.chdir(HERE)
        def save():
            os.chdir(HERE)
            open("state.txt", "w").write("x")
        ''', 6, 2),
    'async function of a bot': ('''\
        from pathlib import Path
        async def save(text):
            path = Path(__file__).with_name("a.txt")
            path.write_text(text)
        ''', 4, 3),
    'open for reading and writing': ('''\
        from pathlib import Path
        p = Path(__file__).with_name("counter.txt")
        with open(p, "r+") as f:
            f.write("2")
        ''', 3, 2),
    'path open for reading and writing': ('''\
        from pathlib import Path
        with Path(__file__).with_name("counter.bin").open("rb+") as f:
            f.write(b"2")
        ''', 2, 2),
    'open with the name of its argument': ('''\
        from pathlib import Path
        with open(file=Path(__file__).with_name("a.txt"), mode="w") as f:
            f.write("x")
        ''', 2, 2),
    'the default of an argument that needs its name': ('''\
        from pathlib import Path
        def save(text, *, path=Path(__file__).with_name("a.txt")):
            path.write_text(text)
        save("x")
        ''', 3, 2),
    'an argument without a name': ('''\
        from pathlib import Path
        def save(path, /, text):
            path.write_text(text)
        save(Path(__file__).with_name("a.txt"), "x")
        ''', 3, 4),
    'the word frozen in its own code': ('''\
        from pathlib import Path
        class Player:
            frozen = False
        Player.frozen = True
        Path(__file__).with_name("state.txt").write_text("frozen")
        ''', 5, 5),
    'an import under another name': ('''\
        from pathlib import Path as P
        P(__file__).with_name("state.txt").write_text("x")
        ''', 2, 2),
    'a module under another name': ('''\
        import os, sqlite3 as db
        db.connect(os.path.join(os.path.dirname(__file__), "app.db"))
        ''', 2, 2),
    'sqlite with the name of its argument': ('''\
        import sqlite3
        from pathlib import Path
        sqlite3.connect(database=Path(__file__).parent / "state.db").close()
        ''', 3, 3),
    'set again only in a branch': ('''\
        from pathlib import Path
        p = Path(__file__).with_name("a.txt")
        if len("x") > 1:
            p = Path("out.txt")
        p.write_text("x")
        ''', 5, 2),
    'a name joined onto itself over two lines': ('''\
        import os
        p = os.path.dirname(__file__)
        p = os.path.join(
            p, "x.txt")
        open(p, "w").write("x")
        ''', 5, 2),
}

KEPT = {
    'only reads next to itself': '''\
        import json
        from pathlib import Path
        HERE = Path(__file__).parent
        config = json.loads((HERE / "config.json").read_text())
        with open(HERE / "words.txt", "r") as f, open(HERE / "more.txt", encoding="utf-8") as g:
            print(f.read(), g.read())
        ''',
    'reads there, writes to the working folder': '''\
        import csv, os
        base = os.path.dirname(__file__)
        rows = list(csv.reader(open(os.path.join(base, "in.csv"))))
        with open("out.csv", "w", newline="") as f:
            csv.writer(f).writerows(rows)
        ''',
    'writes where the config says': '''\
        import json
        from pathlib import Path
        config = json.load(open(Path(__file__).parent / "config.json"))
        target = config["output"]
        open(target, "w").write("x")
        ''',
    'no __file__': '''\
        import json
        with open("data.json", "w") as f:
            json.dump([], f)
        ''',
    'uses only its own name': '''\
        import os
        from pathlib import Path
        log = os.path.splitext(os.path.basename(__file__))[0] + ".log"
        open(log, "w").write("x")
        Path(Path(__file__).stem + ".txt").write_text("x")
        ''',
    'knows about the EXE': '''\
        import os, sys
        if getattr(sys, "frozen", False):
            base = os.path.dirname(sys.executable)
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        open(os.path.join(base, "data.txt"), "w").write("x")
        ''',
    'a parameter with the name of the script folder': '''\
        from pathlib import Path
        path = Path(__file__).parent / "names.txt"
        def save(path):
            open(path, "w").write("x")
        save(input("Save as: "))
        ''',
    'the advice': '''\
        import json, os, sys
        from pathlib import Path
        DATA_FILE = Path(os.path.abspath(sys.argv[0])).parent / "expenses.json"
        with open(DATA_FILE, "w") as f:
            json.dump([], f)
        ''',
    'saves outside its folder': '''\
        import os
        from pathlib import Path
        a = Path(__file__).resolve().parent.parent / "out"
        (a / "x.txt").write_text("x")
        open(os.path.join(os.path.dirname(__file__), "..", "y.txt"), "w").write("x")
        ''',
    'chdir, then only reads': '''\
        import os
        import pandas as pd
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        df = pd.read_csv("in.csv")
        open("words.txt").read()
        print("a b".replace("a", "b"), "r w".split("w"))
        df.to_csv(r"C:\\\\Reports\\\\out.csv")
        ''',
    'chdir somewhere else': '''\
        import os
        os.chdir(os.path.expanduser("~"))
        open("x.txt", "w").write("x")
        ''',
    'a picture is only shown': '''\
        import os
        from PIL import Image
        img = Image.open(os.path.join(os.path.dirname(__file__), "logo.png"))
        img.save("copy.png")
        ''',
    'chdir away before it saves': '''\
        import os
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        words = open("words.txt").read()
        os.chdir(os.path.expanduser("~"))
        open("out.txt", "w").write(words)
        ''',
    'a full path after the folder': '''\
        import os
        from pathlib import Path
        here = Path(__file__).parent
        (here / r"C:\\Reports\\out.txt").write_text("x")
        open(os.path.join(os.path.dirname(__file__), "D:/out.txt"), "w").write("x")
        open(os.path.join(os.path.dirname(__file__), "/out.txt"), "w").write("x")
        ''',
    'reads bytes there': '''\
        from pathlib import Path
        print(open(Path(__file__).with_name("a.bin"), "rb").read(), Path(__file__).open("rt").read())
        ''',
    'asks for the EXE folder': '''\
        import os, sys
        try:
            base = sys._MEIPASS
        except AttributeError:
            base = os.path.dirname(__file__)
        open(os.path.join(base, "data.txt"), "w").write("x")
        ''',
    'set again before it saves': '''\
        from pathlib import Path
        p = Path(__file__).parent / "input.txt"
        text = p.read_text() if p.exists() else "default"
        p = Path("output.txt")
        p.write_text(text)
        ''',
    'set again in a function': '''\
        from pathlib import Path
        def main():
            path = Path(__file__).parent / "names.txt"
            names = path.read_text() if path.exists() else ""
            path = "out.txt"
            open(path, "w").write(names)
        main()
        ''',
    'chdir only after it saves': '''\
        import os
        open("out.txt", "w").write("x")
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        ''',
    'chdir only after it saves, in a function': '''\
        import os
        def save():
            open("out.txt", "w").write("x")
            os.chdir(os.path.dirname(__file__))
        save()
        ''',
}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def run_tool(self, files, entry='app.py'):
        for name, text in files.items():
            path = self.dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding='utf-8')
        done = subprocess.run([sys.executable, '-I', str(TOOL), entry], cwd=str(self.dir), capture_output=True, timeout=60)
        self.assertEqual(done.stderr, b'')
        return done.returncode, done.stdout.decode('ascii').splitlines()


class OneFile(Base):
    def test_a_program_that_saves_next_to_itself_is_named(self):
        for name, (text, line, origin) in LOST.items():
            with self.subTest(name):
                code, out = self.run_tool({'app.py': text})
                self.assertEqual(code, 2)
                self.assertEqual(out, [NOTE % (line, 'app.py', origin, 'app.py')])

    def test_any_other_program_is_left_alone(self):
        for name, text in KEPT.items():
            with self.subTest(name):
                self.assertEqual(self.run_tool({'app.py': text}), (0, []))

    def test_code_it_cannot_read_is_no_finding(self):
        self.assertEqual(self.run_tool({'app.py': 'print "x"\n'}), (3, []))

    def test_a_name_the_console_cannot_show(self):
        code, out = self.run_tool({'a\u00f1o.py': LOST['path method'][0]}, 'a\u00f1o.py')
        self.assertEqual(code, 2)
        self.assertIn('Line 3 of a?o.py', out[0])

    def test_a_large_program_is_read_in_linear_time(self):
        # Twelve functions that hand a value on, each called six times: six to the twelfth paths without a visited set.
        text = ''.join('def f%d(x):\n' % i + '    f%d(x)\n' % (i + 1) * 6 for i in range(12))
        text += 'def f12(x):\n    open(x, "w")\nf0("a")\nf0(__file__)\n'
        self.assertEqual(self.run_tool({'app.py': text})[0], 2)


class MoreFiles(Base):
    CONFIG = 'from pathlib import Path\nDATA = Path(__file__).parent / "data.json"\n'

    def test_the_path_comes_from_another_file(self):
        for load, use in (('from config import DATA', 'DATA'), ('import config', 'config.DATA'),
                          ('from config import DATA as target', 'target'), ('from config import *', 'DATA')):
            with self.subTest(load):
                code, out = self.run_tool({'config.py': self.CONFIG, 'app.py': '%s\nopen(%s, "w").write("x")\n' % (load, use)})
                self.assertEqual((code, out), (2, [NOTE % (2, 'app.py', 2, 'config.py')]))

    def test_another_file_saves(self):
        code, out = self.run_tool({'store.py': LOST['expense tracker'][0], 'app.py': 'import store\nstore.save([])\n'})
        self.assertEqual((code, out), (2, [NOTE % (5, 'store.py', 3, 'store.py')]))

    def test_a_package_folder_is_one_level_deeper(self):
        # pkg/store.py: its folder's parent is the temporary folder itself, the parent of that is not.
        up = 'from pathlib import Path\nROOT = Path(__file__).parent%s\ndef save():\n    (ROOT / "x.txt").write_text("x")\n'
        files = {'pkg/__init__.py': '', 'app.py': 'from pkg.store import save\nsave()\n'}
        self.assertEqual(self.run_tool({**files, 'pkg/store.py': up % '.parent'})[0], 2)
        self.assertEqual(self.run_tool({**files, 'pkg/store.py': up % '.parent.parent'}), (0, []))

    def test_the_same_name_in_two_files_is_two_values(self):
        config = 'from pathlib import Path\npath = Path(__file__).parent / "in.txt"\n'
        self.assertEqual(self.run_tool({'config.py': config, 'app.py': 'import config\npath = "out.txt"\nopen(path, "w").write("x")\n'}), (0, []))
        # The other way round the program does save there, and says so in its own file.
        code, out = self.run_tool({'config.py': 'path = "in.txt"\n', 'app.py': 'import config\n' + config + 'path.write_text("x")\n'})
        self.assertEqual((code, out), (2, [NOTE % (4, 'app.py', 3, 'app.py')]))

    def test_a_package_that_saves_when_a_module_of_it_is_imported(self):
        files = {'pkg/__init__.py': LOST['path method'][0], 'pkg/store.py': '', 'app.py': 'import pkg.store\n'}
        self.assertEqual(self.run_tool(files), (2, [NOTE % (3, os.path.join('pkg', '__init__.py'), 2, os.path.join('pkg', '__init__.py'))]))

    def test_two_dots_are_the_folder_above(self):
        files = {'pkg/__init__.py': '', 'pkg/sub/__init__.py': '', 'pkg/config.py': self.CONFIG,
                 'pkg/sub/worker.py': 'from ..config import DATA\ndef save():\n    DATA.write_text("x")\n',
                 'app.py': 'from pkg.sub.worker import save\nsave()\n'}
        self.assertEqual(self.run_tool(files), (2, [NOTE % (3, os.path.join('pkg', 'sub', 'worker.py'), 2, os.path.join('pkg', 'config.py'))]))

    def test_a_file_nobody_imports_does_not_count(self):
        self.assertEqual(self.run_tool({'old_tool.py': LOST['path method'][0], 'app.py': 'print("hi")\n'}), (0, []))


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BATCH.read_bytes().decode('ascii').replace('\r\n', '\n')

    def test_payload_sync(self):
        line = re.search(r'^set "HP_EXE_SAVED_DATA=([A-Za-z0-9+/=]+)"$', self.text, re.M)
        self.assertIsNotNone(line, 'run_setup.bat has no HP_EXE_SAVED_DATA payload')
        self.assertEqual(base64.b64decode(line.group(1)), TOOL.read_bytes().replace(b'\r\n', b'\n'))
        self.assertLessEqual(len(line.group(0)), 8191)

    def block(self, start, end):
        return self.text.split('\n%s\n' % start, 1)[1].split('\n%s\n' % end, 1)[0]

    def test_the_note_comes_before_the_program_is_started(self):
        briefing = self.block(':print_postflight_briefing', ':pfb_dll_hint')
        self.assertLess(briefing.index('call :pfb_saved_data\n'), briefing.index('RUNNING YOUR APP'))
        fast = self.block(':try_fast_exe', ':try_fast_exe_discard_check')
        shown = fast.index('if exist "~exe_saved_data.txt" type "~exe_saved_data.txt"')
        self.assertLess(shown, fast.index('"%HP_FAST_EXE%"%HP_APP_ARGS%'))
        self.assertLess(shown, fast.index('call :run_failfast_probe fastpath'))

    def test_a_run_that_built_no_exe_keeps_the_note(self):
        # A run that stops at a syntax error leaves the last EXE in dist, and undoing the edit makes it the cached EXE again.
        deletes = re.findall(r'^.*\bdel "~exe_saved_data\.txt".*$', self.text, re.M)
        self.assertEqual(len(deletes), 1)
        self.assertTrue(deletes[0].startswith('if defined HP_FRESH_BUILD_OK '), deletes[0])

    def test_a_run_that_built_no_exe_does_not_write_the_note_again(self):
        # The last EXE is still in dist, and the changed code may save somewhere else than the code it was built from.
        block = self.block(':pfb_saved_data', ':pfb_saved_data_note')
        skip = '\nif not defined HP_FRESH_BUILD_OK goto :pfb_saved_data_show\n'
        self.assertIn(skip, block)
        self.assertLess(block.index(skip), block.index('call :emit_from_base64 "~exe_saved_data.py"'))
        shown = block.split('\n:pfb_saved_data_show\n', 1)[1]
        self.assertIn('type "~exe_saved_data.txt"', shown)
        self.assertNotIn('call :pfb_saved_data_note', shown)

    def test_the_demo_doc_shows_the_note(self):
        # The note is written to a file, so tests/test_demo_doc_ratchet.py does not ask for it.
        doc = (REPO / 'docs' / 'demo-bootstrapper-output.md').read_text(encoding='utf-8')
        lines = re.findall(r'^>> "~exe_saved_data\.txt" echo (.*)$', self.block(':pfb_saved_data_note', ':check_net_after_dl_fail'), re.M)
        self.assertGreater(len(lines), 6)
        for line in lines:
            if '%HP_PY%' not in line:
                self.assertIn('\n%s\n' % line, doc)


if __name__ == '__main__':
    unittest.main()
