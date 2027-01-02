"""README REQ-018.70 to .76 and REQ-002.40: what a person is told when the reason a program did not run can be named.

tools/run_advice.py is run the way the batch file runs it, on small programs and on the error output they leave: a path of
another computer and a file that is not UTF-8. tools/start_advice.py is run on programs that are Streamlit apps and on some that only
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
START = REPO / 'tools' / 'start_advice.py'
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
        # pandas decodes a file in its own compiled code, so its traceback has no codecs frame either.
        code, out = self.advice({'app.py': 'import sys\nimport pandas as pd\npd.read_csv(sys.argv[1])\n'},
                                "  File \"pandas\\_libs\\parsers.pyx\", line 2053, in x\n"
                                "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 0: invalid byte\n")
        self.assertEqual(code, 2, out)
        self.assertIn('      new:  pd.read_csv(sys.argv[1], encoding="cp1252")\n', out)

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

    def test_only_the_encoding_is_replaced(self):
        # Other arguments that hold the same word as the encoding stay as they are.
        for name, program, line, error in (
                ('pandas', 'import pandas as pd\nprint(pd.read_csv("guests.csv", header=None, encoding=None))\n',
                 'pd.read_csv("guests.csv", header=None, encoding="cp1252")', PANDAS_ERROR % ('e9', 20)),
                ('by place', 'f = open("guests.csv", "r", -1, None, None)\nf.read()\n',
                 'open("guests.csv", "r", -1, "cp1252", None)', UTF8_ERROR % ('e9', 20))):
            with self.subTest(name):
                _, out = self.changed(program, error=error)
                self.assertIn('      new:  %s\n' % line, out)

    def test_a_module_that_only_shares_a_name_is_not_read(self):
        # "from helpers import load_data" reads helpers.py, not a file load_data.py that lies next to it.
        files = {'app.py': 'from helpers import load_data\nload_data()\n',
                 'helpers.py': 'def load_data():\n    return open("guests.csv").read()\n',
                 'load_data.py': 'print "an old script"\n', 'guests.csv': CSV_1252}
        code, out = self.advice(files, UTF8_ERROR % ('e9', 20))
        self.assertEqual(code, 2, out)
        self.assertIn('*** Change line 2 of helpers.py', out)

    def test_nothing_when_the_change_would_be_a_guess(self):
        for name, files, error in (
                ('a workbook read as text', {'app.py': 'print(open("a.xlsx").read())\n', 'a.xlsx': b'PK\x03\x04\xe9\x00'}, UTF8_ERROR % ('e9', 4)),
                ('two files it cannot tell apart', {'app.py': 'a = open(input())\nb = open(input())\n'}, UTF8_ERROR % ('e9', 4)),
                ('bytes that were read as bytes', {'app.py': 'open("a.bin", "rb").read().decode()\n', 'a.bin': b'\xe9'}, UTF8_ERROR % ('e9', 0)),
                ('an encoding the program chose', {'app.py': 'open("a.txt", encoding="cp1250")\n', 'a.txt': b'\xe9'}, UTF8_ERROR % ('e9', 0)),
                ('an open of something else', {'app.py': 'from PIL import Image\nImage.open("a.txt")\n', 'a.txt': b'\xe9'}, UTF8_ERROR % ('e9', 0)),
                ('another error came last', {'app.py': 'open("a.txt")\n', 'a.txt': b'\xe9'}, UTF8_ERROR % ('e9', 0) + 'KeyError: 1\n'),
                ('the one file it names is UTF-8', {'app.py': 'open("a.txt")\n', 'a.txt': 'Jos\u00e9'.encode('utf-8')}, UTF8_ERROR % ('e9', 0)),
                # bytes.decode() and the output of a subprocess fail with no codecs frame, so no open() is the cause.
                ('a decode that no file call made', {'app.py': 'print(open(sys.argv[1]).read())\n'},
                 "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 0: unexpected end of data\n"),
                ('no error', {'app.py': 'print(1)\n'}, '')):
            with self.subTest(name):
                self.assertEqual(self.advice(files, error), (0, ''))


class StreamlitApp(Base):
    APP = 'import pandas as pd\nimport streamlit as st\n\nst.title("Budget")\n'

    def test_the_steps(self):
        self.write({'app.py': self.APP})
        code, out = self.tool(START, 'app.py', '~run.err.txt')
        self.assertEqual(code, 4)
        self.assertIn('*** HINT: this is a Streamlit app, a web page that only Streamlit can start. ***\n', out)
        self.assertIn('\n      "%s" -m streamlit run "app.py"\n' % sys.executable, out)

    def test_an_accent_in_the_path(self):
        self.write({'Jos\u00e9.py': self.APP})
        code, out = self.tool(START, 'Jos\u00e9.py', '~run.err.txt')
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
                self.assertEqual(self.tool(START, 'app.py', '~run.err.txt'), (0, ''))

    def test_code_it_cannot_read(self):
        self.write({'app.py': 'print "x"\n'})
        self.assertEqual(self.tool(START, 'app.py', '~run.err.txt'), (3, ''))

    def test_a_file_error_comes_first(self):
        # A path of another computer stops the app in the browser too, so that advice comes before the start command.
        self.write({'app.py': self.APP, '~run.err.txt': MISSING % r'C:\Users\sam\budget.csv'})
        self.assertEqual(self.tool(START, 'app.py', '~run.err.txt'), (0, ''))
        self.write({'~run.err.txt': MISSING % 'budget.csv'})
        self.assertEqual(self.tool(START, 'app.py', '~run.err.txt')[0], 4)

    def test_the_arguments_are_passed_on(self):
        self.write({'app.py': self.APP})
        code, out = self.tool(START, 'app.py', '~run.err.txt', 'my report.csv', 'a&b')
        self.assertEqual(code, 4, out)
        self.assertIn(' -m streamlit run "app.py" -- "my report.csv" "a&b"\n', out)


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BATCH.read_bytes().decode('ascii').replace('\r\n', '\n')

    def block(self, start, end):
        self.assertIn('\n%s\n' % start, self.text)
        return self.text.split('\n%s\n' % start, 1)[1].split('\n%s\n' % end, 1)[0]

    def test_payload_sync(self):
        for name, tool in (('HP_RUN_ADVICE', ADVICE),):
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
        for start, end, lead in ((':pfb_runapp', ':pfb_dll_hint', 'call :pfb_saved_data\n'),
                                 (':noexe_runapp', ':print_fastpath_ambiguous_note', '')):
            with self.subTest(start):
                self.assertTrue(self.block(start, end).startswith(lead + 'echo.\nif defined HP_ADVICE_APP goto '))
        # The note about saved data advises the EXE or plain Python, so a web app does not get it (README REQ-016.25, REQ-018.76).
        # A stale note of an earlier build is still removed first, or a cached EXE would show it.
        saved = self.block(':pfb_saved_data', ':pfb_saved_data_note')
        quit_at = saved.index('\nif defined HP_ADVICE_APP exit /b 0\n')
        self.assertGreater(quit_at, saved.index('del "~exe_saved_data.txt"'))
        self.assertLess(quit_at, saved.index('call :emit_from_base64 "~exe_saved_data.py"'))
        self.assertLess(quit_at, saved.index('type "~exe_saved_data.txt"'))

    def test_the_notebook_hint(self):
        empty = self.text.split('No Python files detected; skipping environment bootstrap."\n', 1)[1]
        # :check_src_hint comes first, so the notebook hint knows whether setup already said to start from src.
        self.assertTrue(empty.startswith('  call :check_src_hint\n  call :check_hidden_ext_hint\n  call :check_notebook_hint\n'))
        shown = re.findall(r'^ *echo (.*)$', self.block(':check_notebook_hint', ':check_subfolder_hint'), re.M)
        logged = re.findall(r'^ *>> "%LOG%" echo (.*)$', self.block(':check_notebook_hint', ':check_subfolder_hint'), re.M)
        self.assertEqual(shown, logged)
        self.assertGreater(len(shown), 4)

    def test_the_demo_doc_shows_the_advice(self):
        # The helpers print these lines, so tests/test_demo_doc_ratchet.py does not ask for them.
        doc = DOC.read_text(encoding='utf-8')
        for line in ('*** HINT: your program uses a folder that is not on this computer: ***',
                     '*** HINT: guests.csv is not saved as UTF-8, the encoding your program reads it in. ***',
                     '*** HINT: this is a Streamlit app, a web page that only Streamlit can start. ***'):
            self.assertIn('\n%s\n' % line, doc)


class Endings(unittest.TestCase):
    setUpClass = classmethod(Batch.setUpClass.__func__)
    block = Batch.block

    def test_a_yes_to_did_it_work_keeps_the_advice(self):
        # REQ-018.74: the advice of the failed run comes again after the briefing, also when the user said it worked.
        lines = self.block(':run_advice_last', ':pfb_streamlit').split('\n')
        self.assertIn('if not defined HP_LC_WORKED_EXIT if not defined HP_EXE_VERIFY_FAILED if not defined '
                      'HP_NOEXE_VERIFY_FAILED set "HP_ADVICE_ERR=~no_failed_run.txt"', lines)

    def test_the_notebook_hint_deletes_only_install_lines(self):
        block = self.block(':check_notebook_hint', ':check_subfolder_hint')
        self.assertIn('such as !pip install', block)
        self.assertNotIn('work only in a notebook, so delete them', block)


@unittest.skipUnless(os.name == 'nt' and shutil.which('cmd'), 'runs the batch subroutine through cmd.exe, Windows only')
class NotebookHintRun(Base):
    # With a src folder that holds the program, setup says to copy it into this folder. A notebook in the same folder
    # must not add a second, different instruction (README REQ-002.40; the src message comes from PR 623).
    def hint(self, src_hint):
        lines = BATCH.read_text(encoding='ascii').splitlines()
        sub = lines[lines.index(':check_notebook_hint'):lines.index(':check_subfolder_hint')]
        head = ['@echo off', 'setlocal', 'set "LOG=~driver.log"', 'set "HP_SRC_HINT=%s"' % src_hint,
                'call :check_notebook_hint', 'exit /b 0', ':log', 'exit /b 0']
        self.write({'notes.ipynb': b'{}', '~driver.bat': ('\r\n'.join(head + sub) + '\r\n').encode('ascii')})
        done = subprocess.run(['cmd', '/c', 'call', str(self.dir / '~driver.bat')], cwd=str(self.dir),
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        return done.stdout.decode('ascii', 'replace')

    def test_the_notebook_alone(self):
        self.assertIn('found a Jupyter notebook', self.hint(''))

    def test_nothing_after_the_src_message(self):
        self.assertEqual(self.hint('1').strip(), '')


if __name__ == '__main__':
    unittest.main()
