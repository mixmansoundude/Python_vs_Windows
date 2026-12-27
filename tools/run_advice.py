"""HP_RUN_ADVICE <entry> <error output>: a path of another computer, or a file not in UTF-8. README REQ-018.70.
Exit 2: printed, 0: nothing, 3: undecided. Runs nothing."""
import ast
import locale
import ntpath
import os
import re
import sys
import tokenize


def say(*lines):  # Indents of 2 save room.
  for x in lines:
    x = x if x[:2] == '  ' else '*** %s ***' % x
    print(x.encode('ascii', 'backslashreplace').decode('ascii'))


def program(entry):
  # It and the files next to it that it imports.
  todo, out = [entry], []
  for path in todo:
    with tokenize.open(path) as f:
      src = f.read()
    tree = ast.parse(src)
    out.append((os.path.basename(path), src, tree))
    for n in ast.walk(tree):
      if isinstance(n, (ast.Import, ast.ImportFrom)):
        for m in [getattr(n, 'module', '') or ''] + [a.name for a in n.names]:
          near = os.path.join(os.path.dirname(entry), m.split('.')[0] + '.py')
          if near not in todo and os.path.isfile(near):
            todo.append(near)
  return out


def text(n, names={}):
  n = names.get(getattr(n, 'id', 0), n)
  return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else ''


def low(path):
  return path.replace('/', '\\').rstrip('\\').lower()


def far_path(files, path):
  best = 0, '', '', 0
  for name, _, tree in files:
    for n in ast.walk(tree):
      v = low(text(n))
      a, b = low(path) + '\\', v + '\\'
      if re.match(r'[a-z]:\\|\\\\\w', v) and (a.startswith(b) or b.startswith(a)):
        best = max(best, (len(v), name, text(n), n.lineno))
  size, name, full, line = best
  if not size:
    return 0
  path = max(path, full, key=len)  # pandas names the folder only.
  folder, base = ntpath.split(path.rstrip('\\/'))
  spot = 'line %d of %s' % (line, name)
  if os.path.isdir(folder):
    say('HINT: your program uses %s, and that folder has no %s.' % (path, base),
        'Check the name in %s, also the ending: Windows can hide one, so data.csv may really be data.csv.txt.' % spot)
    return 2
  say('HINT: your program uses a folder that is not on this computer:', '      ' + folder,
      'The path is in %s. It is probably from the computer of the person who wrote the program.' % spot)
  if size < len(low(path)):
    say('Change it there to the folder on this computer that has your files, then run this batch again.')
    return 2
  have = os.path.exists(base)
  if not have:
    say('1. Put your copy of %s in the folder of your program. Skip this if the program makes it itself.' % base)
  say('%sIn %s, put just "%s" in place of the whole path, then run this batch again.' % ('' if have else '2. ', spot, base),
      'To start the .exe in the dist folder yourself, put a copy of %s there too.' % base)
  return 2


def encoding(files, err, byte, at):
  pandas = 'pandas' in err
  found = []
  for name, src, tree in files:
    names = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    for n in ast.walk(tree):
      f = getattr(n, 'func', 0)
      what = getattr(f, 'attr', getattr(f, 'id', ''))
      if not f or what not in (('read_csv', 'read_table') if pandas else ('open', 'read_text')):
        continue
      if what == 'open' and getattr(getattr(f, 'value', ast.Name('io')), 'id', '') != 'io':
        continue
      kw = {k.arg: k.value for k in n.keywords}
      if what == 'open' and re.search('[bwax]', text(kw.get('mode', n.args[1] if len(n.args) > 1 else 0))):
        continue
      old = ast.get_source_segment(src, kw['encoding']) if 'encoding' in kw else ''
      if not re.match(r"""(['"]utf[-_]?8([-_]sig)?['"]|None)?$""", old, re.I):
        continue
      arg = (n.args or getattr(getattr(f, 'value', 0), 'args', 0) or [0])[0]
      found.append((text(arg, names), name, n.lineno, ast.get_source_segment(src, n), old))
  code = getattr(locale, 'getencoding', lambda: locale.getpreferredencoding(False))()
  code = code if re.match(r'cp(?!65001)\d', code) else 'cp1252'
  if at == '0' and byte in ('ff', 'fe'):
    code = 'utf-16'
  sure = []
  for x in found:
    try:
      with open(x[0] or '.', 'rb') as f:
        data = f.read()
      data.decode('utf-8')
    except UnicodeDecodeError:
      if data[:2] == b'PK' or b'\0' in data and code != 'utf-16':
        return 0
      data.decode(code)  # Or say nothing.
      sure.append(x)
    except OSError:
      pass
  found = sure or found
  if len(found) != 1:
    return 0
  path, name, line, now, old = found[0]
  say('HINT: %s is not saved as UTF-8, the encoding your program reads it in.' % (path or 'a text file that your program opens'),
      'Excel saves a plain CSV that way, and so do some older Windows programs. The file is fine as it is.')
  if not pandas and not old and sys.version_info > (3, 15):
    say('Python 3.14 and older read such a file on Windows by themselves. This run used Python 3.%d, which does not.'
        % sys.version_info[1])
  new = 'encoding="%s"' % code
  if '\n' in now:
    say('In line %d of %s, put %s inside the brackets of the call, then run this batch again.' % (line, name, new))
    return 2
  new = now.replace(old, '"%s"' % code) if old else re.sub(r'[\s,]*\)$', ', %s)' % new, now).replace('(, ', '(')
  say('Change line %d of %s, then run this batch again:' % (line, name), '      now:  ' + now, '      new:  ' + new)
  return 2


def main():
  files = program(sys.argv[1])
  with open(sys.argv[2], 'rb') as f:
    err = f.read().decode('utf-8', 'replace')
  last = (re.findall(r'(?m)^(?:\w+\.)*\w*Error: .*', err) or [''])[-1].strip()
  bad = re.match(r"UnicodeDecodeError: 'utf-8' codec can't decode byte 0x(\w\w) in position (\d+)", last)
  if bad:
    return encoding(files, err, *bad.groups())
  save = re.match("OSError: Cannot save file into .*?: '(.*)'$", last)
  path = re.match(r"""FileNotFoundError: \[.*?\] .*: ('.*'|".*")$""", last)
  return far_path(files, save.group(1) if save else ast.literal_eval(path.group(1))) if save or path else 0


try:
  sys.exit(main())
except Exception:
  sys.exit(3)
