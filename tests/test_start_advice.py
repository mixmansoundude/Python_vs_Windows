"""README REQ-018.75 and .90 to .97: what a person is told when a plain start does not start the program, or when this computer lacks a key or a
browser the program needs.

tools/start_advice.py and tools/need_advice.py are run the way the batch file runs them, on small programs and on the error text that the
real packages print (openai, anthropic, google-genai and playwright, copied on 2026-12-27). tests/selfapps_start_advice.ps1 follows the
advice on Windows. The Streamlit app is in tests/test_run_advice.py.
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
START = REPO / 'tools' / 'start_advice.py'
NEED = REPO / 'tools' / 'need_advice.py'
BATCH = REPO / 'run_setup.bat'
DOC = REPO / 'docs' / 'demo-bootstrapper-output.md'

TRACE = 'Traceback (most recent call last):\n  File "app.py", line 3, in <module>\n%s\n[PYI-6112:ERROR] Failed to execute script \'app\' due to unhandled exception!\n'
OPENAI = TRACE % ('openai.OpenAIError: Missing credentials. Please pass an `api_key`, `workload_identity`, `admin_api_key`, or set the '
                  '`OPENAI_API_KEY` or `OPENAI_ADMIN_KEY` environment variable.')
ANTHROPIC = TRACE % ('  File "anthropic\\_client.py", line 9, in validate\nTypeError: "Could not resolve authentication method. Expected one of '
                     'api_key, auth_token, or credentials to be set. Or for the `Authorization` header to be explicitly omitted"')
GEMINI = TRACE % ('  File "google\\genai\\client.py", line 9, in __init__\nValueError: No API key was provided. Please pass a valid API key. '
                  'Learn how to create an API key at https://aistudio.google.com/docs/api-key.')
RELOAD = TRACE % 'RuntimeError: Script runserver does not exist.'
PLAYWRIGHT = TRACE % ('  File "playwright\\_impl\\_channel_owner.py", line 410, in _mapped\nplaywright._impl._errors.Error: BrowserType.launch: '
                      "Executable doesn't exist at C:\\Users\\me\\AppData\\Local\\Temp\\_MEI0000107c2\\playwright\\driver\\package\\"
                      '.local-browsers\\chromium_headless_shell-1260\\chrome-headless-shell-win64\\chrome-headless-shell.exe\n'
                      '?????\n? Please run the following command to download new browsers: ?\n?     playwright install      ?\n?????')

FASTAPI = 'from fastapi import FastAPI\n\napi = FastAPI()\n\n\n@api.get("/")\ndef home():\n    return {"pets": 2}\n'
FLASK = 'from flask import Flask\n\napp = Flask(__name__)\n\n\n@app.route("/")\ndef home():\n    return "hi"\n'
MANAGE = '''\
    import os
    import sys


    def main():
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mysite.settings")
        from django.core.management import execute_from_command_line
        execute_from_command_line(sys.argv)


    if __name__ == "__main__":
        main()
    '''
TESTS = 'import pytest\n\n\ndef add(a, b):\n    return a + b\n\n\ndef test_add():\n    assert add(1, 2) == 3\n'


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, files):
        for name, content in files.items():
            path = self.dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(content), encoding='utf-8')

    def tool(self, tool, *args, **env):
        done = subprocess.run([sys.executable, *self.flags(), str(tool), *args], cwd=str(self.dir), capture_output=True, timeout=60,
                              env={**{k: v for k, v in os.environ.items() if not k.endswith('_KEY')}, **env})
        self.assertEqual(done.stderr, b'')
        # UTF-16 with its mark is what the command type shows right on every console, whatever code page it has.
        text = done.stdout.decode('utf-16' if done.stdout[:2] == b'\xff\xfe' else 'ascii')
        return done.returncode, text.replace('\r\n', '\n')

    def flags(self):
        return ['-I']


class Start(Base):
    """The helper looks whether a package is there. `stub` puts empty ones on the path, so the answer is the same on every machine."""
    PACKAGES = ('uvicorn', 'flask', 'pytest')

    def flags(self):
        # -I would hide PYTHONPATH too. What -I is for, a user file named like a module, is pinned in Batch below.
        return ['-S']

    def start(self, files, entry='app.py', error='', args=(), packages=PACKAGES):
        self.write(files)
        self.write({'~run.err.txt': error})
        stub = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, stub, True)
        for name in packages:
            (Path(stub) / name).mkdir()
            (Path(stub) / name / '__init__.py').write_text('')
        return self.tool(START, entry, '~run.err.txt', *args, PYTHONPATH=stub)

    def command(self, out):
        return re.search(r'^      "%s" (.*)$' % re.escape(sys.executable), out, re.M).group(1)

    def test_fastapi(self):
        code, out = self.start({'my api.py': FASTAPI}, 'my api.py')
        self.assertEqual(code, 4)
        self.assertEqual(out.splitlines(), [
            '*** HINT: this is a FastAPI app, a web page or service, and its web server is not running yet. ***',
            '*** The .exe and a plain start with Python only load it and end. To start it: ***',
            '*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***',
            '*** 2. Paste this line into the window that opens, and press Enter: ***',
            '      "%s" -m uvicorn "my api:api"' % sys.executable,
            '*** 3. Leave that window open, and open this address in your browser: http://127.0.0.1:8000/docs ***',
            '*** To stop the app, close that window. ***'])

    def test_flask(self):
        code, out = self.start({'app.py': FLASK})
        self.assertEqual(code, 4)
        self.assertEqual(self.command(out), '-m flask --app "app.py:app" run')
        self.assertIn('http://127.0.0.1:5000 ***', out)

    def test_the_server_is_not_installed(self):
        for name, text, package, end in (('app.py', FASTAPI, 'uvicorn', 'start it'), ('test_a.py', TESTS.replace('import pytest', ''), 'pytest', 'run the tests')):
            with self.subTest(package):
                code, out = self.start({name: text}, name, packages=())
                self.assertEqual(code, 4)
                self.assertIn('*** For that it needs one more package, %s: ***\n' % package, out)
                self.assertIn('add a line with just this word: %s ***\n' % package, out)
                self.assertIn('The last lines then say how to %s. ***\n' % end, out)
                self.assertNotIn(sys.executable, out)

    def test_an_app_that_starts_its_own_server(self):
        for name, text in (
                ('uvicorn.run', 'import uvicorn\n' + FASTAPI + '\nif __name__ == "__main__":\n    uvicorn.run(api)\n'),
                ('app.run', FLASK + '\nif __name__ == "__main__":\n    app.run(debug=True)\n'),
                ('waitress', FLASK + '\nfrom waitress import serve\nserve(app)\n'),
                ('a desktop window', FLASK + '\nimport webview\nwebview.create_window("x", app)\nwebview.start()\n'),
                ('no app', 'import flask\nprint(flask.__name__)\n'),
                ('a word in a text', 'print("FastAPI and Flask, and def test")\n')):
            with self.subTest(name):
                self.assertEqual(self.start({'app.py': text}), (0, ''))

    def test_django(self):
        code, out = self.start({'manage.py': MANAGE, 'dist/shop.exe': ''}, 'manage.py')
        self.assertEqual(code, 4)
        self.assertIn('*** Started without a command, manage.py only lists what it can do. To open the site: ***\n', out)
        self.assertEqual(self.command(out), '"manage.py" runserver')
        self.assertIn('http://127.0.0.1:8000 ***', out)
        self.assertTrue(out.endswith('only with --noreload, and it can lose what the site saves: ***\n      dist\\shop.exe runserver --noreload\n'))

    def test_django_could_not_restart_itself_in_the_exe(self):
        code, out = self.start({'manage.py': MANAGE}, 'manage.py', RELOAD, ['runserver'])
        self.assertEqual(code, 4)
        self.assertIn('*** It starts itself a second time, which an .exe cannot do. Python can: ***\n', out)
        self.assertNotIn('dist\\', out)

    def test_django_with_another_command_or_error(self):
        for name, error, args in (('a command that worked', '', ['migrate']), ('a command with an error', TRACE % 'ValueError: x', ['runserver']),
                                  ('an error of the site', TRACE % 'ModuleNotFoundError: No module named \'shop\'', [])):
            with self.subTest(name):
                self.assertEqual(self.start({'manage.py': MANAGE}, 'manage.py', error, args), (0, ''))

    def test_a_file_of_tests(self):
        code, out = self.start({'test_prices.py': 'import prices\n' + TESTS, 'prices.py': 'x = 1\n', 'conftest.py': ''}, 'test_prices.py')
        self.assertEqual(code, 4)
        self.assertIn('*** HINT: test_prices.py holds tests, and none of them has run yet. ***\n', out)
        self.assertEqual(self.command(out), '-m pytest "test_prices.py"')
        self.assertTrue(out.endswith('for example: ***\n      run_setup.bat "prices.py"\n'))

    def test_what_counts_as_a_file_of_tests(self):
        plain = TESTS.replace('import pytest', '')
        for name, entry, text, code in (
                ('by its name', 'prices_test.py', plain, 4),
                ('by its import', 'checks.py', TESTS, 4),
                ('a class', 'test_a.py', 'class TestA:\n    def test_x(self):\n        assert 1\n', 4),
                ('its first lines are calls', 'test_a.py', 'import sys\nsys.path.insert(0, "..")\n' + plain, 4),
                ('neither', 'checks.py', plain, 0),
                ('it runs them itself', 'test_a.py', TESTS + '\nif __name__ == "__main__":\n    pytest.main()\n', 0),
                ('it calls them', 'test_a.py', TESTS + '\ntest_add()\nprint("ok")\n', 0),
                ('unittest', 'test_a.py', 'import unittest\n\n\nclass TestA(unittest.TestCase):\n    def test_x(self):\n        pass\n', 0),
                ('no tests', 'test_a.py', 'import pytest\nX = 1\n', 0)):
            with self.subTest(name):
                self.assertEqual(self.start({entry: text}, entry)[0], code)

    def test_an_error_comes_first(self):
        error = TRACE % "ModuleNotFoundError: No module named 'sqlalchemy'"
        for entry, text in (('app.py', FASTAPI), ('app.py', FLASK), ('test_a.py', TESTS)):
            self.assertEqual(self.start({entry: text}, entry, error), (0, ''))

    def test_an_accent_in_a_name(self):
        # Shown as \xe9 the line would name a file that is not there.
        for files, entry, shown in (({'Jos\u00e9.py': FASTAPI}, 'Jos\u00e9.py', '-m uvicorn "Jos\u00e9:api"'),
                                    ({'Jos\u00e9.py': FLASK}, 'Jos\u00e9.py', '-m flask --app "Jos\u00e9.py:app" run'),
                                    ({'test_a.py': TESTS, 'Jos\u00e9.py': 'print(1)\n'}, 'test_a.py', '\n      run_setup.bat "Jos\u00e9.py"\n')):
            with self.subTest(shown):
                code, out = self.start(files, entry)
                self.assertEqual(code, 4)
                self.assertIn(shown, out)
                (self.dir / 'Jos\u00e9.py').unlink()

    def test_code_it_cannot_read(self):
        self.assertEqual(self.start({'app.py': 'import flask\nprint "x"\n'}), (3, ''))


class Need(Base):
    def need(self, error, files=(), **env):
        self.write({'app.py': 'print(1)\n', **dict(files), '~run.err.txt': error})
        return self.tool(NEED, 'app.py', '~run.err.txt', **env)

    def test_a_key(self):
        code, out = self.need(OPENAI)
        self.assertEqual(code, 2)
        self.assertEqual(out.splitlines(), [
            '*** HINT: your program needs a key that is not on this computer yet: OPENAI_API_KEY ***',
            '*** It looks for it in an environment variable, a value that Windows keeps under a name. ***',
            '*** The key comes from your own account at the service that the program uses. Setup never asks for it. ***',
            '*** 1. Open the Start menu, type cmd and press Enter. ***',
            '*** 2. Type this line with your own key in place of YOUR-KEY, and press Enter: ***',
            '      setx OPENAI_API_KEY "YOUR-KEY"',
            '*** 3. Close this window and start run_setup.bat again. Windows that were open before do not know the new value. ***',
            '*** Treat the key like a password: do not write it into the program or send it to anyone. ***'])

    def test_packages_that_do_not_name_the_variable(self):
        for error, name in ((ANTHROPIC, 'ANTHROPIC_API_KEY'), (GEMINI, 'GEMINI_API_KEY')):
            with self.subTest(name):
                code, out = self.need(error)
                self.assertEqual(code, 2)
                self.assertIn('      setx %s "YOUR-KEY"\n' % name, out)

    def test_a_name_the_program_reads_itself(self):
        error = TRACE % "  File \"os.py\", line 717, in __getitem__\nKeyError: 'WEATHER_CITY'"
        code, out = self.need(error, {'app.py': 'import config\n', 'config.py': 'import os\nCITY = os.environ["WEATHER_CITY"]\n'})
        self.assertEqual(code, 2)
        self.assertIn('needs a value that is not on this computer yet: WEATHER_CITY ***', out)
        self.assertIn('      setx WEATHER_CITY "YOUR-VALUE"\n', out)
        self.assertNotIn('password', out)

    def test_a_program_that_reads_a_dotenv_file(self):
        code, out = self.need(OPENAI, {'app.py': 'from dotenv import load_dotenv\nload_dotenv()\n'})
        self.assertEqual(code, 2)
        self.assertIn('"YOUR-KEY"\n*** Your program also reads a file named .env. In place of step 2, this line in that file, next to your program, '
                      'works too: ***\n      OPENAI_API_KEY=YOUR-KEY\n*** 3. ', out)

    def test_nothing_for_another_error(self):
        for name, error, files in (
                ('a missing column', TRACE % "KeyError: 'PRICE'", {'app.py': 'import os\nos.environ["HOME"]\nrow["PRICE"]\n'}),
                ('a setting of Django', TRACE % ('django.core.exceptions.ImproperlyConfigured: Requested setting X, but settings are not configured. '
                                                 'You must either define the environment variable DJANGO_SETTINGS_MODULE or call settings.configure()'), {}),
                ('an earlier error', OPENAI + TRACE % 'ValueError: x', {}),
                ('words of the program', 'Set the environment variable OPENAI_API_KEY\n', {}),
                ('nothing', '', {})):
            with self.subTest(name):
                self.assertEqual(self.need(error, files), (0, ''))

    def test_a_key_that_is_there_is_not_asked_for_and_never_printed(self):
        self.assertEqual(self.need(OPENAI, OPENAI_API_KEY='sk-secret'), (0, ''))
        self.assertNotIn('sk-secret', self.need(ANTHROPIC, OPENAI_API_KEY='sk-secret')[1])

    def test_playwright(self):
        code, out = self.need(PLAYWRIGHT, LOCALAPPDATA=str(self.dir))
        self.assertEqual(code, 4)
        self.assertEqual(out.splitlines(), [
            '*** HINT: Playwright needs a browser of its own, and it did not find one. ***',
            '*** The .exe looks for it inside itself, so start this program with Python instead: ***',
            '*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***',
            '*** 2. Paste this line into the window that opens, and press Enter. It downloads the browser, which you need once: ***',
            '      "%s" -m playwright install chromium' % sys.executable,
            '*** 3. When that is done, paste this line. It starts your program: ***',
            '      "%s" "app.py"' % sys.executable])

    def test_an_accent_in_a_name(self):
        self.write({'Jos\u00e9.py': 'print(1)\n', '~run.err.txt': PLAYWRIGHT})
        code, out = self.tool(NEED, 'Jos\u00e9.py', '~run.err.txt', LOCALAPPDATA=str(self.dir))
        self.assertEqual(code, 4)
        self.assertTrue(out.endswith('\n      "%s" "Jos\u00e9.py"\n' % sys.executable), out)

    def test_playwright_when_the_browser_is_there(self):
        (self.dir / 'ms-playwright' / 'chromium_headless_shell-1260').mkdir(parents=True)
        code, out = self.need(PLAYWRIGHT, LOCALAPPDATA=str(self.dir))
        self.assertEqual(code, 4)
        self.assertNotIn('install', out)
        self.assertTrue(out.endswith('It starts your program: ***\n      "%s" "app.py"\n' % sys.executable))


class Batch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BATCH.read_bytes().decode('ascii').replace('\r\n', '\n')

    def block(self, start, end):
        self.assertIn('\n%s\n' % start, self.text)
        return self.text.split('\n%s\n' % start, 1)[1].split('\n%s\n' % end, 1)[0]

    def test_payload_sync(self):
        for name, tool in (('HP_START_ADVICE', START), ('HP_NEED_ADVICE', NEED)):
            with self.subTest(name):
                line = re.search(r'^set "%s=([A-Za-z0-9+/=]+)"$' % name, self.text, re.M)
                self.assertIsNotNone(line, 'run_setup.bat has no %s payload' % name)
                self.assertEqual(base64.b64decode(line.group(1)), tool.read_bytes().replace(b'\r\n', b'\n'))
                self.assertLessEqual(len(line.group(0)), 8191)

    def test_the_error_is_looked_at_before_the_kind_of_program(self):
        block = self.block(':run_advice', ':run_advice_once')
        steps = ['"%HP_PY%" -I "~need_advice.py" "%HP_ENTRY%"', '"%HP_PY%" -I "~start_advice.py" "%HP_ENTRY%"', '"%HP_PY%" -I "~run_advice.py" "%HP_ENTRY%"']
        self.assertEqual(sorted(steps, key=block.index), steps)

    def test_findstr_lets_every_known_error_through(self):
        words = re.search(r'^findstr /i /l (/c:"KeyError.*?) "%~1"', self.block(':run_advice', ':run_advice_once'), re.M).group(1)
        words = [w.lower() for w in re.findall(r'/c:"([^"]*)"', words)]
        for error in (OPENAI, ANTHROPIC, GEMINI, PLAYWRIGHT, "KeyError: 'X'"):
            self.assertTrue(any(w in error.lower() for w in words), error)

    def test_no_success_is_claimed_for_a_program_that_is_not_started(self):
        for start, end, away in ((':print_postflight_briefing', ':pfb_not_started', 'Your standalone application is ready'),
                                 (':print_no_exe_briefing', ':noexe_not_started', 'YOUR CODE RAN')):
            with self.subTest(start):
                block = self.block(start, ':pfb_dll_hint' if 'pfb' in end else ':print_fastpath_ambiguous_note')
                self.assertLess(block.index('if defined HP_ADVICE_APP goto %s\n' % end), block.index(away))
                self.assertIn('IS NOT STARTED YET', self.text.split('\n%s\n' % end, 1)[1][:200])

    def test_the_demo_doc_shows_the_advice(self):
        # The helpers print these lines, so tests/test_demo_doc_ratchet.py does not ask for them.
        doc = DOC.read_text(encoding='utf-8')
        for line in ('this is a FastAPI app, a web page or service, and its web server is not running yet.', 'this is a Django site, and its web server is not running yet.',
                     'test_prices.py holds tests, and none of them has run yet.', 'your program needs a key that is not on this computer yet: OPENAI_API_KEY',
                     'Playwright needs a browser of its own, and it did not find one.'):
            self.assertTrue('\n*** HINT: %s ***\n' % line in doc, line)


if __name__ == '__main__':
    unittest.main()
