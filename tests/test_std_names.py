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
    'the exercise keeps what Python gave it': ('import random\nprint(random.choice("ab"))\n', 'random.py',
                                               'import random\nchoice = random.choice(["a", "b"])\nsample: int = 3\n'),
    'the exercise has the name of a class': ('import datetime\nprint(datetime.datetime.now())\n', 'datetime.py',
                                             'import datetime\ndatetime = datetime.datetime.now()\n'),
    'a method has the name too': ('import random\nrandom.shuffle([1])\n', 'random.py',
                                  'class Deck:\n    def shuffle(self):\n        self.cards = []\n'),
    'the file has a syntax error': ('import json\njson.dumps(1)\n', 'json.py', 'print "x"\n'),
    'the file imports the function': ('import random\nrandom.randint(1, 2)\n', 'random.py', 'from random import randint\n'),
}
ITS_OWN = {
    'its own function': ('import calendar\nprint(calendar.next_day(3))\n', 'calendar.py', 'def next_day(n):\n    return n + 1\n'),
    'its own constant': ('from calendar import HOLIDAYS\n', 'calendar.py', 'HOLIDAYS = ["1 May"]\n'),
    'its own constant, which Python has too': ('import calendar\nprint(calendar.MONDAY)\n', 'calendar.py', 'MONDAY = 42\n'),
    'its own list, which Python has too': ('from calendar import month_name as m\nprint(m[1].upper(), m.index("Jan"))\n', 'calendar.py',
                                           'month_name = ["", "Jan"]\n'),
    'its own number under the name of a function': ('import statistics\nprint(statistics.mean)\n', 'statistics.py', 'mean = sum([1, 3]) / 2\n'),
    'its own mean, which Python has too': ('import statistics\nstatistics.mean([1])\n', 'statistics.py', 'def mean(x):\n    return x[0]\n'),
    'its own class under a name Python has too': ('import queue\nqueue.Queue()\n', 'queue.py', 'from store import Shelf as Queue\n'),
    'a function under another name': ('import statistics\nstatistics.mean([1])\n', 'statistics.py', 'mean = lambda x: x[0]\n'),
    'a class made by a call': ('import queue\nqueue.Empty()\n', 'queue.py', 'from errors import make\nEmpty = make("Empty")\n'),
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

    def test_a_call_under_another_name_is_still_a_call(self):
        # CodeRabbit, PR 628: choice = input() in the user's random.py hides random.choice, also when it is called as pick().
        files = {'app.py': 'from random import choice as pick\nprint(pick([1, 2]))\n', 'random.py': 'choice = input()\n'}
        self.assertEqual(self.run_tool(files), {'ALL': 'random', 'SAFE': OPTION, 'HIDE': 'random'})

    def test_another_name_that_is_not_called_as_the_import_is_no_call(self):
        # CodeRabbit, PR 631: the user's random.py holds choice = [0]; "pick" is used, but nothing calls Python's choice.
        cases = {'a method of it': 'from random import choice as pick\npick.append(1)\n',
                 'a parameter of the same name': 'from random import choice as pick\ndef run(pick):\n    pick()\nrun(print)\n',
                 'a function of the same name': 'from random import choice as pick\ndef pick():\n    return 1\npick()\n'}
        for name, app in cases.items():
            with self.subTest(name):
                self.assertEqual(self.run_tool({'app.py': app, 'random.py': 'choice = [0]\n'}),
                                 {'ALL': 'random', 'SAFE': OPTION, 'OWN': 'random'})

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

    def test_a_program_in_another_folder_does_not_look_here(self):
        files = {'src/app.py': 'import random\nrandom.random()\n', 'random.py': PRACTICE}
        self.assertEqual(self.run_tool(files, 'src/app.py'), {'ALL': 'random', 'SAFE': OPTION})
        self.assertEqual(self.run_tool({'app.py': files['src/app.py']}, str(self.dir / 'app.py'))['HIDE'], 'random')

    def test_a_package_is_looked_through_once(self):
        files = {'pkg/m%d.py' % i: 'from pkg import helper\n' for i in range(30)}
        files.update({'app.py': 'import pkg\n', 'random.py': PRACTICE, 'pkg/sub/last.py': 'import random\nrandom.random()\n'})
        self.assertEqual(self.run_tool(files)['HIDE'], 'random')
        code = ('import os, runpy, sys; walk = os.walk; os.walk = lambda top: print("WALK", top) or walk(top); '
                'sys.argv = ["x", "app.py"]; runpy.run_path(%r, run_name="__main__")' % str(TOOL))
        done = subprocess.run([sys.executable, '-I', '-c', code], cwd=str(self.dir), capture_output=True, text=True, timeout=60)
        self.assertEqual((done.stderr, done.stdout.count('WALK pkg\n')), ('', 1))

    def test_a_check_that_stops_halfway_prints_nothing(self):
        # run_setup.bat would take SAFE without OWN for a program that does not use the file as its own
        self.run_tool({'app.py': 'import calendar\ncalendar.next_day(3)\n', 'calendar.py': 'def next_day(n):\n    return n\n'})
        code = ('import ast, runpy, sys; ast.walk = None; sys.argv = ["x", "app.py"]; runpy.run_path(%r, run_name="__main__")' % str(TOOL))
        done = subprocess.run([sys.executable, '-I', '-c', code], cwd=str(self.dir), capture_output=True, text=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout), (1, ''))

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
        # PyInstaller and Nuitka put files into the EXE, so they get HP_STD_BUILD or HP_STD_PYI, which are empty when the program means its file.
        want = {'pip': 'HP_STD_SAFE', 'pipreqs.pipreqs': 'HP_STD_SAFE', 'PyInstaller': 'HP_STD_PYI', 'nuitka': 'HP_STD_BUILD'}
        seen = {}
        for line in self.text.split('\n'):
            m = re.match(r'\s*"%HP_PY%" (.*?)-m (\S+) ', line)
            if m:
                with self.subTest(line=line.strip()[:90]):
                    self.assertEqual(m.group(1), '%' + want[m.group(2)] + '% ')
                seen[m.group(2)] = seen.get(m.group(2), 0) + 1
        self.assertEqual(sorted(seen), sorted(want))
        self.assertGreaterEqual(min(seen.values()), 2)

    def test_every_helper_leaves_the_folder_out(self):
        # They lie in the program's folder. Four look for the program's own files there and get HP_STD_LOOK; two import only sys.
        look = {'parse_warn', 'collect_submodules', 'hidden_import_scan', 'runtime_module_scan'}
        call = re.compile(r'(?:PY%"|CMD%"|run --no-project python|-n base python)(?: %HP_HELPER_ARGS%)?( -I| %HP_STD_LOOK%)? "?~(\w+)\.py(" --(?:packages|append))?')
        lines = [ln for ln in self.text.split('\n') if len(ln) < 1000 and not ln.startswith('rem ')]
        found = [m.groups() for m in map(call.search, lines) if m]
        self.assertGreater(len(found), 25)
        for option, name, mode in found:
            with self.subTest(name):
                want = ' %HP_STD_LOOK%' if name in look and not mode else None if name in ('print_pyver', 'last_error_line') else ' -I'
                self.assertEqual(option, want)

    def test_the_helpers_that_look_here_load_their_modules_from_python(self):
        code = re.search(r'^set "HP_STD_LOOK=%HP_STD_SAFE% -c "(.+)""$', self.text, re.M).group(1)
        self.assertNotRegex(code, '[%"&|<>^]')
        loads = set(re.match(r'import ([\w.,]+);', code).group(1).split(','))
        for name in ('parse_warn', 'collect_submodules', 'hidden_import_scan', 'runtime_module_scan'):
            source = (REPO / 'tools' / (name + '.py')).read_text(encoding='ascii')
            self.assertLessEqual(set(re.findall(r'(?m)^(?:import|from) ([\w.]+)', source)) - {'__future__'}, loads, name)
        with tempfile.TemporaryDirectory() as d:
            for name in ('re', 'ast', 'random', 'pkgutil'):  # runpy itself loads pkgutil late
                Path(d, name + '.py').write_text('print("PRACTICE_RAN")\n')
            Path(d, '~x.py').write_text('import re, sys, importlib.util\nprint(sys.argv, importlib.util.find_spec("random").origin, __name__)\n')
            done = subprocess.run([sys.executable, OPTION, '-c', code, '~x.py', 'a b'], cwd=d, capture_output=True, text=True, timeout=60)
            self.assertEqual(done.stderr, '')
            self.assertRegex(done.stdout, r"^\['~x\.py', 'a b'\] .*random\.py __main__\n$")
            self.assertIn(Path(d).name, done.stdout)

    def test_the_second_python_of_pyinstaller_gets_an_empty_pythonpath(self):
        code = re.search(r'^if defined HP_STD_BUILD set "HP_STD_PYI=%HP_STD_BUILD% -c "(.+)""$', self.text, re.M).group(1)
        self.assertNotRegex(code, '[%"&|<>^]')
        with tempfile.TemporaryDirectory() as d:  # a stand-in for the parts of PyInstaller the code touches
            pkg = Path(d, 'site', 'PyInstaller')
            (pkg / 'isolated').mkdir(parents=True)
            (pkg / '__init__.py').write_text('')
            (pkg / 'isolated' / '__init__.py').write_text('from . import _parent\n')
            (pkg / 'isolated' / '_parent.py').write_text('def _subprocess_env():\n    return {"A": "1", "PYTHONPATH": "folder"}\n')
            (pkg / '__main__.py').write_text('import sys\nfrom PyInstaller.isolated import _parent\nprint(sys.argv[1:], _parent._subprocess_env(), __name__)\n')
            start = 'import sys; sys.path.insert(0, %r);' % str(pkg.parent)
            done = subprocess.run([sys.executable, '-I', '-c', start + code, '-m', 'PyInstaller', '-y', 'a b.py'], capture_output=True, text=True, timeout=60)
            self.assertEqual((done.stdout, done.stderr), ("['-y', 'a b.py'] {'A': '1', 'PYTHONPATH': ''} __main__\n", ''))

    def test_the_program_itself_never_gets_the_option(self):
        # with -P a program does not find its own other files
        for line in self.text.split('\n'):
            if 'HP_STD_SAFE%' in line or 'HP_STD_BUILD%' in line or 'HP_STD_LOOK%' in line or 'HP_STD_PYI%' in line:
                if re.match(r'\s*"%HP_PY%"', line):
                    self.assertRegex(line, r' (-m (pip|pipreqs\.pipreqs|PyInstaller|nuitka) |%HP_STD_LOOK% "?~)')
                else:
                    self.assertRegex(line, r'^\s*(if|set|echo|for %%[NF] in .* do (call :log|set))\b')

    def test_the_check_comes_before_the_first_tool_and_both_briefings_have_the_note(self):
        self.assertLess(self.text.index('\ncall :std_names_check\n'), self.text.index('-m pip install -q --disable-pip-version-check pipreqs'))
        self.assertIn('\ncall :pfb_std_names\n', self.block(':print_postflight_briefing', ':pfb_dll_hint'))
        # only an EXE that this run built is known to have the right module, not one from an earlier run
        note = self.block(':pfb_std_names', ':pfb_std_names_blame')
        self.assertLess(note.index('\nif not defined HP_FRESH_BUILD_OK exit /b 0\n'), note.index('The .exe has the right module'))
        self.assertIn('\ncall :pfb_std_names noexe\n', self.text.split('\n:print_no_exe_briefing\n', 1)[1])


if __name__ == '__main__':
    unittest.main()
