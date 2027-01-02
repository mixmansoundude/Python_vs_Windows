"""README REQ-018.70 to .76 and REQ-002.40: what a person is told when the reason a program did not run can be named.

tools/run_advice.py is run the way the batch file runs it, on small programs and on the error output they leave: a path of
another computer and a file that is not UTF-8. tools/streamlit_run.py is run on programs that are Streamlit apps and on some that only
look like it. The advice is followed here where a Linux machine can do it; tests/selfapps_run_advice.ps1 does it on Windows.
"""
import ast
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
ADVICE = REPO / 'tools' / 'run_advice.py'
STREAMLIT = REPO / 'tools' / 'streamlit_run.py'
PGZERO = REPO / 'tools' / 'pgzero_game.py'
BATCH = REPO / 'run_setup.bat'
DOC = REPO / 'docs' / 'demo-bootstrapper-output.md'

CSV_1252 = 'First name,Table\nJos\u00e9,1\nZo\u00eb,2\n'.encode('cp1252')
UTF8_ERROR = '''\
Traceback (most recent call last):
  File "app.py", line 9, in <module>
  File "csv.py", line 174, in __next__
  File "<frozen codecs>", line 325, in decode
UnicodeDecodeError: 'utf-8' codec can't decode byte 0x%s in position %d: invalid continuation byte
[PYI-6112:ERROR] Failed to execute script 'app' due to unhandled exception!
'''
PANDAS_ERROR = UTF8_ERROR.replace('csv.py', 'pandas\\io\\parsers\\readers.py')
MISSING = '''\
Traceback (most recent call last):
  File "app.py", line 12, in <module>
FileNotFoundError: [Errno 2] No such file or directory: %r
[PYI-9136:ERROR] Failed to execute script 'app' due to unhandled exception!
'''


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, files):
        for name, content in files.items():
            path = self.dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else textwrap.dedent(content).encode('utf-8'))

    def tool(self, tool, *args):
        done = subprocess.run([sys.executable, '-I', str(tool), *args], cwd=str(self.dir), capture_output=True, timeout=60)
        self.assertEqual(done.stderr, b'')
        # UTF-16 with its mark is what the command type shows right on every console, whatever code page it has.
        text = done.stdout.decode('utf-16' if done.stdout[:2] == b'\xff\xfe' else 'ascii')
        return done.returncode, text.replace('\r\n', '\n')

    def advice(self, files, error):
        self.write(files)
        self.write({'~run.err.txt': error})
        return self.tool(ADVICE, 'app.py', '~run.err.txt')


class PathOfAnotherComputer(Base):
    PROGRAM = '''\
        import pandas as pd

        # reading csv file into python
        df = pd.read_csv(
            r"c:\\PROJECT\\Drugs\\Reviews.csv"
        )  # Replace the path with your own file path
        print(df)
        '''

    def test_the_whole_path_is_in_the_program(self):
        code, out = self.advice({'app.py': self.PROGRAM}, MISSING % 'c:\\PROJECT\\Drugs\\Reviews.csv')
        self.assertEqual(code, 2)
        self.assertEqual(out.splitlines(), [
            '*** HINT: your program uses a folder that is not on this computer: ***',
            '      c:\\PROJECT\\Drugs',
            '*** The path is in line 5 of app.py. It is probably from the computer of the person who wrote the program. ***',
            '*** 1. Put your copy of Reviews.csv in the folder of your program. Skip this if the program makes it itself. ***',
            '*** 2. In line 5 of app.py, put just "Reviews.csv" in place of the whole path, then run this batch again. ***',
            '*** To start the .exe in the dist folder yourself, put a copy of Reviews.csv there too. ***'])

    def test_the_file_is_already_in_the_folder(self):
        code, out = self.advice({'app.py': self.PROGRAM, 'Reviews.csv': 'a\n1\n'}, MISSING % 'c:\\PROJECT\\Drugs\\Reviews.csv')
        self.assertEqual(code, 2)
        self.assertNotIn('Put your copy', out)
        self.assertIn('*** In line 5 of app.py, put just "Reviews.csv" in place of the whole path', out)

    def test_only_the_folder_is_in_the_program(self):
        text = 'import os\nBASE = "D:/data"\nopen(os.path.join(BASE, "in", "a.csv"))\n'
        code, out = self.advice({'app.py': text}, MISSING % 'D:/data\\in\\a.csv')
        self.assertEqual(code, 2)
        self.assertIn('line 2 of app.py', out)
        self.assertIn('Change it there to the folder on this computer that has your files', out)
        self.assertNotIn('put just', out)

    def test_the_path_is_in_another_file_of_the_program(self):
        code, out = self.advice({'app.py': 'import config\nopen(config.FILE)\n', 'config.py': '\nFILE = "C:\\\\Users\\\\bob\\\\a.txt"\n'},
                                MISSING % 'C:\\Users\\bob\\a.txt')
        self.assertEqual(code, 2)
        self.assertIn('line 2 of config.py', out)

    def test_a_file_that_pandas_cannot_write(self):
        # pandas names the folder only, without doubling the backslashes: \U would be an escape.
        text = 'df.to_excel(r"C:\\Users\\bob\\out\\report.xlsx")\n'
        code, out = self.advice({'app.py': text}, "OSError: Cannot save file into a non-existent directory: 'C:\\Users\\bob\\out'\n")
        self.assertEqual(code, 2)
        self.assertIn('put just "report.xlsx" in place of the whole path', out)

    def test_two_files_in_the_folder_that_pandas_names(self):
        error = "OSError: Cannot save file into a non-existent directory: 'C:\\Users\\bob\\out'\n"
        text = 'a.to_excel(r"C:\\Users\\bob\\out\\first.xlsx")\nb.to_excel(r"C:\\Users\\bob\\out\\second.xlsx")\n'
        self.assertEqual(self.advice({'app.py': text}, error), (0, ''))

    def test_the_path_itself_before_a_longer_one(self):
        # Q:, because the machines that run these tests on Windows have a D:.
        text = 'import os\nfor name in os.listdir(r"Q:\\Photos"):\n    print(name)\nopen(r"Q:\\Photos\\index.html")\n'
        code, out = self.advice({'app.py': text}, "FileNotFoundError: [WinError 3] The path: 'Q:\\\\Photos'\n")
        self.assertEqual(code, 2)
        self.assertIn('In line 2 of app.py, put just "Photos"', out)

    def test_an_accent_in_the_path(self):
        # The saved error output is ASCII, so each byte of the letter is a question mark there: one or two of them.
        text = 'open("C:/Users/Jos\u00e9/a.csv")\n'
        for saved in ('Jos?', 'Jos??', 'Jos\u00e9'):
            with self.subTest(saved):
                code, out = self.advice({'app.py': text}, MISSING % ('C:/Users/%s/a.csv' % saved))
                self.assertEqual(code, 2)
                self.assertIn('\n      C:/Users/Jos\u00e9\n', out)
        # Here the end of the path comes from the error output, so a letter of it is not known.
        self.assertEqual(self.advice({'app.py': 'BASE = "D:/data"\n'}, MISSING % 'D:/data/Jos?.csv'), (0, ''))

    def test_other_wordings_of_windows(self):
        text = 'import os\nprint(os.listdir(r"D:\\Photos"))\n'
        for words in ('[WinError 3] The system cannot find the path specified', '[WinError 3] Das System kann den Pfad nicht finden'):
            with self.subTest(words):
                self.assertEqual(self.advice({'app.py': text}, "FileNotFoundError: %s: 'D:\\\\Photos'\n" % words)[0], 2)

    def test_nothing_for_a_path_the_program_does_not_name(self):
        for name, text, path in (('typed by the person', 'open(input())\n', 'D:\\x\\a.csv'),
                                 ('a plain name', 'open("a.csv")\n', 'a.csv'),
                                 ('built from __file__', 'import os\nopen(os.path.join(os.path.dirname(__file__), "a.csv"))\n',
                                  'C:\\Temp\\_MEI00001a4c2\\a.csv')):
            with self.subTest(name):
                self.assertEqual(self.advice({'app.py': text}, MISSING % path), (0, ''))


class NotUtf8(Base):
    PROGRAM = '''\
        import csv

        with open("guests.csv") as f:
            for row in csv.reader(f):
                print(row)
        '''

    def changed(self, program, files=(), error=UTF8_ERROR % ('e9', 20)):
        """The new line the advice names, put into the program. Returns the program and the advice."""
        code, out = self.advice({'app.py': program, 'guests.csv': CSV_1252, **dict(files)}, error)
        self.assertEqual(code, 2, out)
        now, new = re.search(r'^      now:  (.*)\n      new:  (.*)$', out, re.M).groups()
        text = (self.dir / 'app.py').read_text(encoding='utf-8')
        self.assertEqual(text.count(now), 1)
        return text.replace(now, new), out

    def test_plain_open(self):
        text, out = self.changed(self.PROGRAM)
        self.assertIn('*** HINT: guests.csv is not saved as UTF-8, the encoding your program reads it in. ***', out)
        self.assertIn('*** Change line 3 of app.py, then run this batch again: ***', out)
        self.assertIn('      new:  open("guests.csv", encoding="cp1252")\n', out)
        self.assertEqual('Python 3.14 and older read such a file' in out, sys.version_info >= (3, 15))
        self.write({'app.py': text})
        done = subprocess.run([sys.executable, '-X', 'utf8', 'app.py'], cwd=str(self.dir), capture_output=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("['Jos\u00e9', '1']", done.stdout.decode('utf-8'))

    def test_other_ways_to_read_a_file(self):
        for name, program, new in (
                ('says utf-8', 'f = open("guests.csv", encoding="utf-8")\nf.read()\n', 'open("guests.csv", encoding="cp1252")'),
                ('mode and newline', 'f = open("guests.csv", "r", newline="")\nf.read()\n',
                 'open("guests.csv", "r", newline="", encoding="cp1252")'),
                ('a name for the file', 'FILE = "guests.csv"\nprint(open(FILE).read())\n', 'open(FILE, encoding="cp1252")'),
                ('pathlib', 'from pathlib import Path\nprint(Path("guests.csv").read_text())\n',
                 'Path("guests.csv").read_text(encoding="cp1252")'),
                ('pathlib, by place', 'from pathlib import Path\nprint(Path("guests.csv").read_text("utf-8"))\n',
                 'Path("guests.csv").read_text("cp1252")'),
                ('all by place', 'f = open("guests.csv", "r", -1, "utf-8")\nf.read()\n', 'open("guests.csv", "r", -1, "cp1252")'),
                ('all by place, None', 'f = open("guests.csv", "r", -1, None)\nf.read()\n', 'open("guests.csv", "r", -1, "cp1252")')):
            with self.subTest(name):
                text, out = self.changed(program)
                self.assertIn('      new:  %s\n' % new, out)
                compile(text, 'app.py', 'exec')

    def test_pandas(self):
        program = 'import pandas as pd\nnotes = open("notes.txt")\ndf = pd.read_csv("guests.csv", sep=",")\n'
        _, out = self.changed(program, {'notes.txt': b'plain'}, PANDAS_ERROR % ('e9', 20))
        self.assertIn('      new:  pd.read_csv("guests.csv", sep=",", encoding="cp1252")\n', out)
        self.assertNotIn('Python 3.14', out)

    def test_the_file_that_cannot_be_read_is_found_among_several(self):
        program = 'a = open("ok.csv").read()\nb = open("guests.csv").read()\n'
        _, out = self.changed(program, {'ok.csv': b'a,b\n'})
        self.assertIn('Change line 2 of app.py', out)

    def test_a_file_given_at_the_start(self):
        code, out = self.advice({'app.py': 'import sys\nprint(open(sys.argv[1]).read())\n'}, UTF8_ERROR % ('e9', 20))
        self.assertEqual(code, 2)
        self.assertIn('HINT: a text file that your program opens is not saved as UTF-8', out)
        self.assertIn('      new:  open(sys.argv[1], encoding="cp1252")\n', out)

    def test_a_call_on_several_lines(self):
        for name, program, new in (
                ('no encoding', 'import pandas as pd\ndf = pd.read_csv(\n    "guests.csv",\n    sep=",",  # a comment\n)\n',
                 '    sep=",", encoding="cp1252"  # a comment\n'),
                ('utf-8', 'import pandas as pd\ndf = pd.read_csv("guests.csv",\n                 encoding="utf-8",\n                 sep=",")\n',
                 '                 encoding="cp1252",\n')):
            with self.subTest(name):
                code, out = self.advice({'app.py': program, 'guests.csv': CSV_1252}, PANDAS_ERROR % ('e9', 20))
                self.assertEqual(code, 2)
                self.assertIn('*** Change line 2 of app.py, then run this batch again: ***', out)
                now, after = re.search(r'^      now:  (.*?)\n      new:  (.*)\n$', out, re.M | re.S).groups()
                now, after = now.replace('\n      ', '\n'), after.replace('\n      ', '\n')
                self.assertEqual(program.count(now), 1)
                self.assertIn(new, after)
                calls = [n for n in ast.walk(ast.parse(program.replace(now, after))) if isinstance(n, ast.Call)]
                self.assertEqual({k.arg: k.value.value for k in calls[0].keywords}, {'sep': ',', 'encoding': 'cp1252'})

    def test_a_utf16_file(self):
        text, out = self.changed(self.PROGRAM, {'guests.csv': CSV_1252.decode('cp1252').encode('utf-16')}, UTF8_ERROR % ('ff', 0))
        self.assertIn('open("guests.csv", encoding="utf-16")', text)

    def test_nothing_when_the_change_would_be_a_guess(self):
        for name, files, error in (
                ('a workbook read as text', {'app.py': 'print(open("a.xlsx").read())\n', 'a.xlsx': b'PK\x03\x04\xe9\x00'}, UTF8_ERROR % ('e9', 4)),
                ('two files it cannot tell apart', {'app.py': 'a = open(input())\nb = open(input())\n'}, UTF8_ERROR % ('e9', 4)),
                ('bytes that were read as bytes', {'app.py': 'open("a.bin", "rb").read().decode()\n', 'a.bin': b'\xe9'}, UTF8_ERROR % ('e9', 0)),
                ('an encoding the program chose', {'app.py': 'open("a.txt", encoding="cp1250")\n', 'a.txt': b'\xe9'}, UTF8_ERROR % ('e9', 0)),
                ('an open of something else', {'app.py': 'from PIL import Image\nImage.open("a.txt")\n', 'a.txt': b'\xe9'}, UTF8_ERROR % ('e9', 0)),
                ('another error came last', {'app.py': 'open("a.txt")\n', 'a.txt': b'\xe9'}, UTF8_ERROR % ('e9', 0) + 'KeyError: 1\n'),
                ('the one file it names is UTF-8', {'app.py': 'open("a.txt")\n', 'a.txt': 'Jos\u00e9'.encode('utf-8')}, UTF8_ERROR % ('e9', 0)),
                ('no error', {'app.py': 'print(1)\n'}, '')):
            with self.subTest(name):
                self.assertEqual(self.advice(files, error), (0, ''))


class StreamlitApp(Base):
    APP = 'import pandas as pd\nimport streamlit as st\n\nst.title("Budget")\n'

    def test_the_steps(self):
        self.write({'app.py': self.APP})
        code, out = self.tool(STREAMLIT, 'app.py')
        self.assertEqual(code, 4)
        self.assertIn('*** HINT: this is a Streamlit app, a web page that only Streamlit can start. ***\n', out)
        self.assertIn('\n      "%s" -m streamlit run "app.py"\n' % sys.executable, out)

    def test_an_accent_in_the_path(self):
        self.write({'Jos\u00e9.py': self.APP})
        code, out = self.tool(STREAMLIT, 'Jos\u00e9.py')
        self.assertEqual(code, 4)
        self.assertIn(' -m streamlit run "Jos\u00e9.py"\n', out)

    def test_other_programs(self):
        for name, text in (
                ('no Streamlit', 'import pandas\n'),
                ('a launcher', 'import sys\nimport streamlit.web.cli as stcli\nimport streamlit\nsys.exit(stcli.main())\n'),
                ('a launcher, from', 'import streamlit\nfrom streamlit.web import cli\n'),
                ('a launcher, command', 'import streamlit, subprocess\nsubprocess.run(["streamlit", "run", "page.py"])\n'),
                ('only if it is there', 'try:\n    import streamlit\nexcept ImportError:\n    streamlit = None\n')):
            with self.subTest(name):
                self.write({'app.py': text})
                self.assertEqual(self.tool(STREAMLIT, 'app.py'), (0, ''))

    def test_code_it_cannot_read(self):
        self.write({'app.py': 'print "x"\n'})
        self.assertEqual(self.tool(STREAMLIT, 'app.py'), (3, ''))


class PygameZeroGame(Base):
    GAME = 'hero = Actor("hero")\n\ndef draw():\n    screen.clear()\n    hero.draw()\n'

    def run_on(self, code):
        self.write({'app.py': code})
        return self.tool(PGZERO, 'app.py')

    def test_the_two_lines(self):
        code, out = self.run_on(self.GAME)
        self.assertEqual(code, 2)
        self.assertIn('*** HINT: this is a Pygame Zero game, and app.py needs two more lines to start here. ***\n', out)
        self.assertRegex(out, r'very top: \*\*\*\n      import pgzrun\n\*\*\* .* very end: \*\*\*\n      pgzrun\.go\(\)\n')

    def test_an_accent_in_the_name(self):
        self.write({'Jos\u00e9.py': self.GAME})
        code, out = self.tool(PGZERO, 'Jos\u00e9.py')
        self.assertEqual(code, 2)
        self.assertIn('*** Open Jos\u00e9.py in the editor you wrote it with, or in Notepad. ***\n', out)

    def test_a_game_that_would_end_without_an_error(self):
        # Nothing at the top level uses one of the names, so a plain start defines the functions and is done.
        self.assertEqual(self.run_on('def draw():\n    screen.fill("red")\n')[0], 2)
        self.assertEqual(self.run_on('def draw ():\n    screen.fill("red")\n')[0], 2)
        self.assertEqual(self.run_on('x = 0\ndef update(dt):\n    global x\n    if keyboard.left:\n        x -= 1\n')[0], 2)

    def test_only_the_last_line_is_missing(self):
        code, out = self.run_on('import pgzrun\n' + self.GAME)
        self.assertEqual(code, 2)
        self.assertIn('needs one more line', out)
        self.assertNotIn('import pgzrun', out)

    def test_the_lines_make_it_a_game_with_nothing_left_to_say(self):
        self.assertEqual(self.run_on('import pgzrun\n' + self.GAME + '\npgzrun.go()\n'), (0, ''))

    def test_go_under_another_name(self):
        for start, line in (('import pgzrun as runner\n', 'runner.go()'), ('from pgzrun import go\n', 'go()'), ('from pgzrun import go as run\n', 'run()')):
            with self.subTest(start):
                code, out = self.run_on(start + self.GAME)
                self.assertEqual(code, 2)
                self.assertIn('needs one more line', out)
                self.assertIn('very end: ***\n      %s\n' % line, out)
                self.assertEqual(self.run_on(start + self.GAME + line + '\n'), (0, ''))

    def test_another_go_does_not_start_the_game(self):
        for text in ('\nlight.go()\n', '\nstart = pgzrun.go\n'):
            with self.subTest(text):
                self.assertEqual(self.run_on('import pgzrun\n' + self.GAME + text)[0], 2)

    def test_a_name_that_only_another_function_has(self):
        for text in ('def helper(screen):\n    return screen\n', 'def helper():\n    screen = 1\n    return screen\n'):
            with self.subTest(text):
                self.assertEqual(self.run_on(text + 'def draw():\n    screen.clear()\n')[0], 2)

    def test_the_import_goes_below_the_imports_from_future(self):
        # Python wants those before every other import. Followed to the letter the file has to compile.
        text = '"""A game."""\nfrom __future__ import (\n    annotations)\n' + self.GAME
        code, out = self.run_on(text)
        self.assertEqual(code, 2)
        self.assertIn('*** Put this line right below line 3, the line with "from __future__ import": ***\n      import pgzrun\n', out)
        lines = text.split('\n')
        compile('\n'.join(lines[:3] + ['import pgzrun'] + lines[3:] + ['pgzrun.go()']), 'app.py', 'exec')

    def follow(self, code):
        """Puts the two lines where the advice says, byte for byte as an editor would, and returns the new file."""
        status, out = self.run_on(code)
        self.assertEqual(status, 2)
        placed = re.search(r'\*\*\* Put this line (at the very top|right below line (\d+)[^*]*): \*\*\*\n      import pgzrun\n', out)
        self.assertIsNotNone(placed, out)
        lines = code.split(b'\n')
        lines.insert(int(placed.group(2) or 0), b'import pgzrun')
        return b'\n'.join(lines) + b'pgzrun.go()\n'

    def test_the_import_goes_below_the_line_that_names_the_encoding(self):
        # Python reads that line only as line 1, or as line 2 below a comment. A line put above it turns it into a plain comment.
        rest = 'hero = Actor("hero")\nname = "Jos\u00e9"\n\ndef draw():\n    hero.draw()\n'
        for label, head in (
                ('first line', '# coding: cp1252\n'),
                ('below a first line for the shell', '#!/usr/bin/env python\n# -*- coding: latin-1 -*-\n'),
                ('above an import from future', '# coding: cp1252\nfrom __future__ import annotations\n')):
            with self.subTest(label):
                compile(self.follow((head + rest).encode('cp1252')), 'app.py', 'exec')

    def test_a_comment_that_python_does_not_read_as_the_encoding(self):
        for label, code in (('below a line of code', 'x = 1\n# coding: cp1252\n' + self.GAME),
                            ('a word in a comment', '# my first coding project\n' + self.GAME)):
            with self.subTest(label):
                self.assertRegex(self.run_on(code)[1], r'very top: \*\*\*\n      import pgzrun\n')

    def build(self, files):
        self.write(files)
        code, out = self.tool(PGZERO, 'app.py', '--build')
        self.assertEqual(code, 0)
        return out.strip().split('\n')

    def test_the_exe_takes_the_folders_of_the_game_along(self):
        # README REQ-007.30. An empty folder would make PyInstaller stop.
        (self.dir / 'music').mkdir()
        files = {'app.py': 'import pgzrun\npgzrun.go()\n', 'images/hero.png': 'x', 'sounds/deep/hit.wav': 'x', 'other/a.png': 'x'}
        self.assertEqual(self.build(files), [
            'P --collect-data=pgzero --add-data=images%simages --add-data=sounds%ssounds' % (os.pathsep, os.pathsep),
            'N --include-package-data=pgzero --include-data-dir=images=images --include-data-dir=sounds=sounds', 'F images sounds'])

    def test_a_game_without_folders_needs_the_data_of_pgzero_only(self):
        self.assertEqual(self.build({'app.py': 'import pgzrun\npgzrun.go()\n'}), ['P --collect-data=pgzero', 'N --include-package-data=pgzero'])

    def test_a_game_next_to_the_program_changes_nothing(self):
        self.assertEqual(self.build({'app.py': 'print(1)\n', 'game.py': 'import pgzrun\npgzrun.go()\n', 'images/hero.png': 'x'}), [''])

    def test_a_game_in_another_encoding(self):
        game = '# coding: cp1252\nimport pgzrun\n\u00e9 = 1\npgzrun.go()\n'.encode('cp1252')
        self.assertEqual(self.build({'app.py': game})[0], 'P --collect-data=pgzero')

    def test_other_programs(self):
        for name, text in (
                ('pygame', 'import pygame\nscreen = pygame.display.set_mode((9, 9))\ndef draw():\n    screen.fill((0, 0, 0))\ndraw()\n'),
                ('screen is handed in', 'def draw(screen):\n    screen.fill((0, 0, 0))\n'),
                ('names from another file', 'from game_tools import *\ndef draw():\n    screen.fill((0, 0, 0))\n'),
                ('its own module', 'import keyboard\ndef update():\n    return keyboard.is_pressed("q")\n'),
                ('its own class', 'class Actor:\n    pass\ndef update():\n    return Actor()\n'),
                ('a class with draw', 'class Shape:\n    def draw(self):\n        return screen\n'),
                ('no such name', 'def update():\n    return 1\nprint(update())\n')):
            with self.subTest(name):
                self.assertEqual(self.run_on(text), (0, ''))

    def test_code_it_cannot_read(self):
        self.assertEqual(self.run_on('print "x"\n'), (3, ''))


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BATCH.read_bytes().decode('ascii').replace('\r\n', '\n')

    def block(self, start, end):
        self.assertIn('\n%s\n' % start, self.text)
        return self.text.split('\n%s\n' % start, 1)[1].split('\n%s\n' % end, 1)[0]

    def test_payload_sync(self):
        for name, tool in (('HP_RUN_ADVICE', ADVICE), ('HP_STREAMLIT_RUN', STREAMLIT), ('HP_PGZERO_GAME', PGZERO)):
            with self.subTest(name):
                line = re.search(r'^set "%s=([A-Za-z0-9+/=]+)"$' % name, self.text, re.M)
                self.assertIsNotNone(line, 'run_setup.bat has no %s payload' % name)
                self.assertEqual(base64.b64decode(line.group(1)), tool.read_bytes().replace(b'\r\n', b'\n'))
                self.assertLessEqual(len(line.group(0)), 8191)

    def test_the_advice_replaces_the_general_hint(self):
        hints = self.block(':exe_smokerun_hints', ':scan_runtime_missing_module')
        self.assertLess(hints.index('call :run_advice '), hints.index('findstr '))
        advised = hints.index('if defined HP_ADVICE goto :hint_advised')
        self.assertLess(advised, hints.index('[HINT][RUNTIME_MISMATCH]'))
        # The line that names the missing file stays, the advice that cannot work for such a path does not follow it.
        after = hints.split('Missing data file detected: %HP_HINT_FILE_NAME%"\n', 1)[1]
        self.assertTrue(after.startswith("if defined HINT_JSON powershell ") and 'if defined HP_ADVICE goto :hint_advised\n' in after)
        self.assertEqual(hints.count("hint_type='DATA_FILE'"), 1)
        self.assertLess(after.index("hint_type='DATA_FILE'"), after.index('if defined HP_ADVICE goto :hint_advised\n'))

    def test_shown_again_at_the_end(self):
        success = self.block(':success', ':provider_memory_read')
        steps = ['call :run_advice_last\n', 'call :print_no_exe_briefing\n', 'if defined HP_ADVICE call :run_advice_show\n', '  pause\n']
        self.assertEqual(sorted(steps, key=success.index), steps)

    def test_the_last_advice_is_that_of_the_last_run(self):
        # ~run.err.txt is the first run of the EXE. The repair loop and the second run keep their output in other files, and what was
        # worked out from those stays. ~run.err.txt is read when there is nothing from them.
        last = self.block(':run_advice_last', ':pfb_streamlit')
        keep = 'if defined HP_ADVICE if "%HP_ADVICE_ERR%"=="~run.err.txt" exit /b 0\n'
        self.assertIn(keep, last)
        self.assertLess(last.index('set "HP_ADVICE_ERR=~no_failed_run.txt"'), last.index(keep))
        self.assertLess(last.index(keep), last.index('call :run_advice '))

    def test_the_briefings_do_not_send_a_streamlit_app_to_the_exe(self):
        for start, end in ((':pfb_runapp', ':pfb_dll_hint'), (':noexe_runapp', ':print_fastpath_ambiguous_note')):
            with self.subTest(start):
                self.assertTrue(self.block(start, end).startswith('echo.\nif defined HP_ADVICE_APP goto '))

    def test_a_pygame_zero_game_is_looked_for_whatever_the_error_was(self):
        advice = self.block(':run_advice', ':run_advice_once')
        look = advice.index('findstr /r /c:"def  *draw *(" /c:"def  *update *(" /c:"pgzrun" "%HP_ENTRY%"')
        self.assertLess(advice.index('\n:run_advice_error\n'), look)
        self.assertLess(look, advice.index('if not exist "%~1" goto :run_advice_none'))

    def test_the_files_of_a_pygame_zero_game_reach_every_build(self):
        # README REQ-007.30: all PyInstaller commands and both Nuitka ones. The first two lines clear what another provider left.
        flags = self.block(':compute_collect_flags', ':pgzero_build_files')
        for name in 'PNF':
            self.assertLess(flags.index('\nset "HP_GAME_%s="\n' % name), flags.index('exit /b 0'))
        look = flags.index('\nfindstr /l /c:"pgzrun" "%HP_ENTRY%" >nul 2>&1\nif not errorlevel 1 call :pgzero_build_files\nset "HP_PYI_COLLECT=%HP_GAME_P%"\n')
        self.assertLess(look, flags.index('if "%HP_ENV_MODE%"=="system" exit /b 0'))
        self.assertIn('do set "HP_PYI_COLLECT=%%F %HP_GAME_P%"\n', flags)
        files = self.block(':pgzero_build_files', ':system_build_consent_gate')
        self.assertIn('do set "HP_GAME_%%A=%%B"\n', files)
        self.assertIn('\nif defined HP_GAME_F call :log "[INFO] The standalone EXE gets a copy of the folders', files)
        builds = re.findall(r'"%HP_PY%" -m (PyInstaller|nuitka) .*', self.text)
        self.assertEqual((builds.count('PyInstaller'), builds.count('nuitka')), (5, 2))
        for m in re.finditer(r'"%HP_PY%" -m (PyInstaller|nuitka) .*', self.text):
            self.assertIn('%HP_PYI_COLLECT%' if m[1] == 'PyInstaller' else ' %HP_GAME_N% ', m[0])

    def test_a_package_the_scan_just_added_is_installed_before_the_build(self):
        # README REQ-005.23: ~dep_check.py says skip when all of pipreqs' names are there, and pipreqs does not know pgzrun.
        merge = self.text.index('findstr /b /l /c:"added:" "~autopep_merge.txt" >nul 2>&1 && set "HP_AUTOPEP_ADDED=1"')
        self.assertLess(self.text.index('\nset "HP_AUTOPEP_ADDED="\n'), merge)
        use = self.text.index('\nif defined HP_AUTOPEP_ADDED set "HP_DM_CHANGED=1"\n')
        self.assertLess(merge, use)
        self.assertLess(use, self.text.index('if not defined HP_DM_CHANGED set "HP_DEP_SKIP=1"'))
        self.assertIn("added: ", (REPO / 'tools' / 'autopep_merge.py').read_text(encoding='ascii'))

    def test_the_notebook_hint(self):
        empty = self.text.split('No Python files detected; skipping environment bootstrap."\n', 1)[1]
        self.assertTrue(empty.startswith('  call :check_hidden_ext_hint\n  call :check_notebook_hint\n'))
        shown = re.findall(r'^ *echo (.*)$', self.block(':check_notebook_hint', ':check_subfolder_hint'), re.M)
        logged = re.findall(r'^ *>> "%LOG%" echo (.*)$', self.block(':check_notebook_hint', ':check_subfolder_hint'), re.M)
        self.assertEqual(shown, logged)
        self.assertGreater(len(shown), 4)

    def test_the_demo_doc_shows_the_advice(self):
        # The helpers print these lines, so tests/test_demo_doc_ratchet.py does not ask for them.
        doc = DOC.read_text(encoding='utf-8')
        for line in ('*** HINT: your program uses a folder that is not on this computer: ***',
                     '*** HINT: guests.csv is not saved as UTF-8, the encoding your program reads it in. ***',
                     '*** HINT: this is a Streamlit app, a web page that only Streamlit can start. ***',
                     '*** HINT: this is a Pygame Zero game, and catch.py needs two more lines to start here. ***'):
            self.assertIn('\n%s\n' % line, doc)


if __name__ == '__main__':
    unittest.main()
