"""<entry> <error output> [arguments]: a program stopped for lack of a key or a browser (REQ-018.95). Reads no value.
Exit 2: steps for a variable, 4: for Playwright, 0: other."""
import os
import re
import subprocess
import sys

# These two say that a key is missing, but not under which name they look for it.
UNNAMED = (('Could not resolve authentication method', 'anthropic', 'ANTHROPIC_API_KEY'), ('No API key was provided', 'genai', 'GEMINI_API_KEY'))


def show(lines):
  # The command type shows UTF-16 with its mark right in every console, so a path with an accent can be copied.
  sys.stdout.reconfigure(encoding='utf-16-le', errors='backslashreplace')
  print('\ufeff' + '\n'.join(x if x[:2] == '  ' else '*** %s ***' % x for x in lines))


def variable(entry, trace, error):
  name = re.match(r"KeyError: '([A-Za-z_]\w*)'\s*$", error.split('\n')[0])
  if name:
    # Only when os.environ raised it: a KeyError is mostly about something else.
    return name.group(1) if re.search(r'[" \\/]os(\.pyc?|>)", line \d+, in __getitem__\n(    .*\n)*KeyError', trace) else ''
  if re.search(r'environment[ _]variable|env(ironment)? var', error, re.I):
    # The message may say which one is missing. Without that, only a word that is a secret by its ending counts.
    said = (re.search(r'\b([A-Z][A-Z0-9_]+) (?:environment variable )?is (?:not set|missing)|[Mm]issing environment variable:? '
                      r'([A-Z][A-Z0-9_]+)|variable not set: ([A-Z][A-Z0-9_]+)', error) or
            re.search(r'\b([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*_(?:KEY|TOKEN|SECRET|PASSWORD))\b', error))
    return said.group(said.lastindex) if said else ''
  for words, package, name in UNNAMED:
    if words in error and re.search(r'\b%s\b' % package, trace):
      return name
  return ''


def stored(name):
  """Whether setx was used for it before. The value is not looked at."""
  try:
    import winreg
    return winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment'), name)[0] != ''
  except (ImportError, OSError):
    return False


def quoted(arg):
  text = subprocess.list2cmdline([arg])
  return '"%s"' % text if text[:1] != '"' and re.search('[&|<>^()]', text) else text


def main(entry, errors, args):
  with open(errors, 'rb') as f:
    trace = f.read().decode('utf-8', 'replace').replace('\r\n', '\n').split('Traceback (most recent call last)')
  if len(trace) < 2:
    return 0
  # The first line after those of the traceback, which are all indented, and what follows it.
  trace = trace[-1]
  error = re.search(r'\n(\S.*)', trace[2:], re.S)
  error = re.split(r'\n\[PYI-', error.group(1))[0] if error else ''

  name = variable(entry, trace, error)
  if name and name not in os.environ and stored(name):
    show(['HINT: Windows already keeps a value for %s, but this window was opened before that.' % name,
          'Close this window and start run_setup.bat again. If it is the terminal of an editor such as VS Code, close the editor too.'])
    return 2
  if name and name not in os.environ:
    key = re.search('KEY|TOKEN|SECRET|PASS', name)
    mine = 'YOUR-KEY' if key else 'YOUR-VALUE'
    with open(entry, 'rb') as f:
      dotenv = b'load_dotenv' in f.read()
    show(['HINT: your program needs %s that is not on this computer yet: %s' % ('a key' if key else 'a value', name),
          'It looks for it in an environment variable, a value that Windows keeps under a name.'] +
         (['The key comes from your own account at the service that the program uses. Setup never asks for it.'] if key else []) +
         ['1. Open the Start menu, type cmd and press Enter.',
          '2. Type this line with your own %s in place of %s, and press Enter:' % ('key' if key else 'value', mine),
          '      setx %s "%s"' % (name, mine)] +
         (['Your program also reads a file named .env. In place of step 2, this line in that file, next to your program, works too:',
           '      %s=%s' % (name, mine)] if dotenv else []) +
         ['3. Close this window and start run_setup.bat again. Windows that were open before do not know the new value.'] +
         (['Treat the key like a password: do not write it into the program or send it to anyone.'] if key else []))
    return 2

  if 'playwright' not in trace or "Executable doesn't exist at" not in error:
    return 0
  # ...\chromium_headless_shell-1260\chrome-headless-shell-win64\chrome-headless-shell.exe
  build = re.search(r'[\\/]((chromium|firefox|webkit)\w*-\d+[\\/].*)', error)
  browser = build.group(2) if build else ''
  there = browser and os.path.isfile(os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright', *re.split(r'[\\/]', build.group(1).strip())))
  # Without the folder in front, so that it can be moved.
  here = os.path.normcase(sys.prefix).startswith(os.path.normcase(os.getcwd()) + os.sep)
  python = os.path.relpath(sys.executable) if here else sys.executable
  lines = ['HINT: Playwright needs a browser of its own, and it did not find one.',
           'The .exe looks for it inside itself, so start this program with Python instead:',
           '1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter.']
  if not there:
    lines += ['2. Paste this line into the window that opens, and press Enter. It downloads the browser, which you need once:',
              '      "%s" -m playwright install %s' % (python, browser)]
  lines += ['3. When that is done, paste this line. It starts your program:' if not there else
            '2. Paste this line into the window that opens, and press Enter. It starts your program:',
            ' '.join(['      "%s" "%s"' % (python, os.path.basename(entry))] + [quoted(x) for x in args])]
  if here:
    lines += ['Keep the folder %s, because the lines use it.' % os.path.relpath(sys.prefix)]
  show([x.rstrip() for x in lines])
  return 4


try:
  sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
except Exception:
  sys.exit(3)
