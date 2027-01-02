"""How to start a web app, a site or tests (REQ-018.75, .90). Exit 4: printed."""
import ast
import glob
import importlib.util
import os
import re
import sys
import tokenize

LEAVE = '3. Leave that window open, and open this address in your browser: http://127.0.0.1:'
OWN = r"'(uvicorn|hypercorn|granian|gunicorn|waitress|cheroot|gevent|wsgiref|webview|flask_socketio)[.']|serving|test_?client"


def show(lines):  # UTF-16 for type.
  sys.stdout.reconfigure(encoding='utf-16-le', errors='backslashreplace')
  print('\ufeff' + '\n'.join(x if x[:2] == '  ' else '*** %s ***' % x for x in lines))
  return 4


def say(head, why, command, *after):
  env = os.path.relpath(sys.prefix) if sys.prefix[:1].lower() == os.getcwd()[:1].lower() else '..'
  here = env[:2] != '..'
  return show([
      head, why, '1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter.',
      '2. Paste this line into the window that opens, and press Enter:',
      '      "%s" %s' % (os.path.relpath(sys.executable) if here else sys.executable, command), *after,
      *['Keep the folder %s, because the line uses it.' % env] * here])


def lacks(head, package, what):
  return not importlib.util.find_spec(package) and show([
      head, 'For that it needs one more package, %s:' % package,
      '1. Open requirements.txt in the folder of your program with Notepad and add a line with just this word: %s' % package,
      '2. Save it and run this batch again. The last lines then say how to %s.' % what])


def app_name(tree, maker):
  for n in tree.body:
    f = getattr(getattr(n, 'value', 0), 'func', 0)
    if maker in (getattr(f, 'id', ''), getattr(f, 'attr', '')) and not isinstance(n, ast.Expr):
      return getattr((getattr(n, 'targets', 0) or [n.target])[0], 'id', '')


def is_tests(tree, name, mods):
  found = 0
  for n in tree.body:
    # A line that does something may run the tests.
    if isinstance(n, (ast.If, ast.For, ast.While, ast.With)) or isinstance(n, ast.Expr) and isinstance(
        n.value, ast.Call) and not re.search(r"attr='(path|importorskip)'", ast.dump(n)):
      return 0
    found |= getattr(n, 'name', '').lower().startswith('test') and not getattr(n, 'bases', 0)
  return found and ('pytest' in mods or re.match(r'test_.*\.py$|.*_test\.py$', name))


def main(entry, errors, args):
  with tokenize.open(entry) as f:
    tree = ast.parse(f.read())
  name = os.path.basename(entry)
  code = ast.dump(tree)
  mods = [a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names]
  mods += [getattr(n, 'module', 0) for n in tree.body]
  err = failed = ''
  if os.path.isfile(errors):
    with open(errors, 'rb') as f:
      err = f.read().decode('utf-8', 'replace')
    failed = 'Traceback (most recent' in err or os.environ.get('HP_SMOKE_RC') != '0'

  # Not if it starts itself, or a file error comes first.
  if 'streamlit' in mods and not (re.search(r"streamlit\.web|web\.(cli|bootstrap)|'streamlit(\.exe)?'\)?, .*'run'", code)
      or re.search(r"UnicodeDecodeError: 'utf-8'|(FileNotFoundError|Cannot save).*['\"](\w:|\\\\)", err)):
    return say('HINT: this is a Streamlit app, a web page that only Streamlit can start.',
               'Neither the .exe nor a plain start with Python shows the page. To open it:',
               '-m streamlit run "%s"' % name + ' --' * bool(args) + ''.join(' "%s"' % a for a in args),
               '3. If it asks for an email address, just press Enter. The page then opens in your browser.',
               'To stop the app, close that window.')

  if 'django' in code and 'execute_from_command_line' in code:
    again = args[:1] == ['runserver'] and re.search(r'RuntimeError: Script \S+ does not exist', err)
    if not again and (args or failed):
      return 0
    exe = glob.glob('dist/*.exe')
    return say('HINT: this is a Django site, and its web server is not running yet.',
               'It starts itself a second time, which an .exe cannot do. Python can:' if again else
               'Started without a command, %s only lists what it can do. To open the site:' % name,
               '"%s" runserver' % name, LEAVE + '8000',
               'If it reports unapplied migrations, press Ctrl+C, use the same line once with migrate in place of runserver, then start '
               'it again.', 'To stop the site, close that window.',
               *[x for e in exe[:len(exe) == 1] for x in ('The .exe can show the site only with --noreload, and it can lose what the site saves:',
                                          '      dist\\%s runserver --noreload' % os.path.basename(e))])

  if failed:
    return 0
  for kind, server, start, page in (('FastAPI', 'uvicorn', '-m uvicorn "%s:%s"', '8000/docs'),
                                    ('Flask', 'flask', '-m flask --app "%s.py:%s" run', '5000')):
    app = kind.lower() in mods and app_name(tree, kind)
    if not app or re.search(OWN + r"|id='%s'.{0,40}attr='run'" % app, code, re.I) or '.' in name[:-3]:
      continue
    head = 'HINT: this is a %s app, a web page or service, and its web server is not running yet.' % kind
    return lacks(head, server, 'start it') or say(
        head, 'The .exe and a plain start with Python only load it and end. To start it:', start % (name[:-3], app), LEAVE + page,
        'To stop the app, close that window.')

  if not is_tests(tree, name, mods):
    return 0
  head = 'HINT: %s holds tests, and none of them has run yet.' % name
  more = sorted(set(glob.glob('[!~]*.py')) - set(glob.glob('test_*.py') + glob.glob('*_test.py') + [name, 'conftest.py']))[:1]
  return lacks(head, 'pytest', 'run the tests') or say(
      head, 'Only pytest runs them, not the .exe and not a plain start with Python. To run them:', '-m pytest "%s"' % name,
      '3. The last line then says how many tests passed.',
      *[x for m in more for x in ('To set up your program instead of its tests, type its name after run_setup.bat there, for example:',
                                  '      run_setup.bat "%s"' % m)])


try:
  sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
except Exception:
  sys.exit(3)
