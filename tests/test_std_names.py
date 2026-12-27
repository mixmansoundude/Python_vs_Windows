"""README REQ-007.22 to REQ-007.24 and REQ-016.30 to REQ-016.32: a .py file next to the program that has the name of a module
of Python. tools/std_names.py says which files those are and whether the program means Python's module or the file, and
run_setup.bat starts its own tools so that they do not load the file. tests/selfapps_std_names.ps1 shows it on Windows."""
import base64
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / 'tools' / 'std_names.py'
BATCH = REPO / 'run_setup.bat'
PRACTICE = 'import random\nprint("PRACTICE_RAN")\nprint(random.randint(1, 10))\n'
OPTION = '-P' if sys.version_info >= (3, 11) else '-I'

# what the program and the file next to it say: (program, file name, file)
PYTHONS_OWN = {
    'the dice game': ('import random\nprint(random.randint(1, 6))\n', 'random.py', PRACTICE),
    'from import': ('from random import randint, choice\n', 'random.py', PRACTICE),
    'another name': ('import random as r\ndef roll():\n    return r.randint(1, 6)\n', 'random.py', PRACTICE),
    'star import': ('from random import *\nprint(randint(1, 6))\n', 'random.py', PRACTICE),
    'a submodule': ('import email.message\nm = email.message.EmailMessage()\n', 'email.py', 'address = "a@b.c"\n'),
    'from a submodule': ('from concurrent.futures import Future\n', 'concurrent.py', 'x = 1\n'),
    'the file does not import the module': ('import json\nprint(json.dumps({}))\n', 'json.py', 'text = "{}"\n'),
    'a plain variable has the name too': ('import random\nprint(random.choice("ab"))\n', 'random.py', 'choice = input("a or b? ")\n'),
    'a method has the name too': ('import random\nrandom.shuffle([1])\n', 'random.py',
                                  'class Deck:\n    def shuffle(self):\n        self.cards = []\n'),
    'the file has a syntax error': ('import json\njson.dumps(1)\n', 'json.py', 'print "x"\n'),
    'the file imports the function': ('import random\nrandom.randint(1, 2)\n', 'random.py', 'from random import randint\n'),
}
ITS_OWN = {
    'its own function': ('import calendar\nprint(calendar.next_day(3))\n', 'calendar.py', 'def next_day(n):\n    return n + 1\n'),
    'its own constant': ('from calendar import HOLIDAYS\n', 'calendar.py', 'HOLIDAYS = ["1 May"]\n'),
    'its own mean, which Python has too': ('import statistics\nstatistics.mean([1])\n', 'statistics.py', 'def mean(x):\n    return x[0]\n'),
    'some of both': ('import calendar\ncalendar.next_day(1)\ncalendar.isleap(4)\n', 'calendar.py', 'def next_day(n):\n    return n + 1\n'),
    'star import of its own names': ('from string import *\nprint(shout("a"))\n', 'string.py', 'def shout(s):\n    return s.upper()\n'),
    'only imported': ('import calendar\n', 'calendar.py', 'print("hello")\n'),
    'a name nobody has': ('import calendar\ncalendar.nothing()\n', 'calendar.py', 'x = 1\n'),
    'it passes on names of another file': ('import calendar\ncalendar.isleap(4)\n', 'calendar.py', 'from dates import *\n'),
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
        self.assertEqual((done.returncode, done.stderr), (0, b''))
        return dict(line.split('=', 1) for line in done.stdout.decode('ascii').splitlines())


class Finder(Base):
    def test_the_program_wants_the_module_of_python(self):
        for name, (app, file, text) in PYTHONS_OWN.items():
            with self.subTest(name):
                self.assertEqual(self.run_tool({'app.py': app, file: text}), {'ALL': file[:-3], 'SAFE': OPTION, 'HIDE': file[:-3]})
                (self.dir / file).unlink()

    def test_the_program_means_its_own_file(self):
        for name, (app, file, text) in ITS_OWN.items():
            with self.subTest(name):
                self.assertEqual(self.run_tool({'app.py': app, file: text}), {'ALL': file[:-3], 'SAFE': OPTION, 'OWN': file[:-3]})
                (self.dir / file).unlink()

    def test_a_practice_file_the_program_does_not_import(self):
        self.assertEqual(self.run_tool({'app.py': 'print("hi")\n', 'random.py': PRACTICE}), {'ALL': 'random', 'SAFE': OPTION})

    def test_an_import_in_another_file_of_the_program_counts(self):
        files = {'app.py': 'import game.board\n', 'game/__init__.py': '', 'game/board.py': 'import random\nrandom.random()\n', 'random.py': PRACTICE}
        self.assertEqual(self.run_tool(files)['HIDE'], 'random')
        self.assertEqual(self.run_tool({'app.py': 'import board\n', 'board.py': 'import random\nrandom.random()\n'})['HIDE'], 'random')

    def test_the_program_itself_has_the_name(self):
        self.assertEqual(self.run_tool({'random.py': PRACTICE}, 'random.py'), {'ALL': 'random', 'SAFE': OPTION, 'HIDE': 'random'})

    def test_one_of_each(self):
        files = {'app.py': 'import random, calendar\nrandom.random()\ncalendar.next_day(1)\n', 'random.py': PRACTICE,
                 'calendar.py': 'def next_day(n):\n    return n\n'}
        self.assertEqual(self.run_tool(files), {'ALL': 'calendar random', 'SAFE': OPTION, 'HIDE': 'random', 'OWN': 'calendar'})

    def test_no_such_file(self):
        # os.py and sys.py are never looked for: Python has both loaded before the program starts. test.py is an everyday name
        # that no tool imports.
        self.assertEqual(self.run_tool({'app.py': 'import random\nrandom.random()\n', 'helper.py': '', 'my_random.py': PRACTICE,
                                        'os.py': 'x = 1\n', 'sys.py': 'x = 1\n', 'test.py': 'x = 1\n'}), {})

    def test_no_file_of_the_folder_is_run(self):
        files = {name + '.py': 'raise SystemExit("ran")\n' for name in ('ast', 'random', 'tokenize', 'importlib', 're', 'enum')}
        self.assertEqual(self.run_tool({'app.py': 'import random\nrandom.random()\n', **files})['HIDE'], 'random')

    def test_a_program_it_cannot_read(self):
        self.assertEqual(self.run_tool({'app.py': 'print "x"\n', 'random.py': PRACTICE}), {'ALL': 'random', 'SAFE': OPTION})


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BATCH.read_bytes().decode('ascii').replace('\r\n', '\n')

    def block(self, start, end):
        return self.text.split('\n%s\n' % start, 1)[1].split('\n%s\n' % end, 1)[0]

    def test_payload_sync(self):
        line = re.search(r'^set "HP_STD_NAMES=([A-Za-z0-9+/=]+)"$', self.text, re.M)
        self.assertIsNotNone(line, 'run_setup.bat has no HP_STD_NAMES payload')
        self.assertEqual(base64.b64decode(line.group(1)), TOOL.read_bytes().replace(b'\r\n', b'\n'))
        self.assertLessEqual(len(line.group(0)), 8191)

    def test_every_tool_that_setup_starts_with_m_gets_its_option(self):
        # PyInstaller and Nuitka put files into the EXE, so they get HP_STD_BUILD, which is empty when the program means its file.
        want = {'pip': 'HP_STD_SAFE', 'pipreqs.pipreqs': 'HP_STD_SAFE', 'PyInstaller': 'HP_STD_BUILD', 'nuitka': 'HP_STD_BUILD'}
        seen = {}
        for line in self.text.split('\n'):
            m = re.match(r'\s*"%HP_PY%" (.*?)-m (\S+) ', line)
            if m:
                with self.subTest(line=line.strip()[:90]):
                    self.assertEqual(m.group(1), '%' + want[m.group(2)] + '% ')
                seen[m.group(2)] = seen.get(m.group(2), 0) + 1
        self.assertEqual(sorted(seen), sorted(want))
        self.assertGreaterEqual(min(seen.values()), 2)

    def test_the_program_itself_never_gets_the_option(self):
        # with -P a program does not find its own other files
        for line in self.text.split('\n'):
            if 'HP_STD_SAFE%' in line or 'HP_STD_BUILD%' in line:
                if re.match(r'\s*"%HP_PY%"', line):
                    self.assertRegex(line, r' -m (pip|pipreqs\.pipreqs|PyInstaller|nuitka) ')
                else:
                    self.assertRegex(line, r'^\s*(if|set|echo|call :log)\b')

    def test_the_check_comes_before_the_first_tool_and_both_briefings_have_the_note(self):
        self.assertLess(self.text.index('\ncall :std_names_check\n'), self.text.index('-m pip install -q --disable-pip-version-check pipreqs'))
        self.assertIn('\ncall :pfb_std_names\n', self.block(':print_postflight_briefing', ':pfb_dll_hint'))
        self.assertIn('\ncall :pfb_std_names noexe\n', self.text.split('\n:print_no_exe_briefing\n', 1)[1])


if __name__ == '__main__':
    unittest.main()
