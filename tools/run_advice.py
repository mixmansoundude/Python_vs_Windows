"""HP_RUN_ADVICE <entry> <error output>: a path of another computer, or a file not in UTF-8. README REQ-018.70.
Exit 2: printed. Runs nothing."""
import ast
import locale
import ntpath
import os
import re
import sys
import tokenize


def say(*lines):  # Indents of 2 save room.
  for x in lines:
    print(x if x[:2] == '  ' else '*** %s ***' % x)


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


def low(path):  # The error output has ? for other letters.
  return re.sub('[^ ->@-~]+', '?', path.replace('/', '\\').rstrip('\\').lower())


def far_path(files, path):
  hits, long = [], len(low(path))
  for name, _, tree in files:
    for n in ast.walk(tree):
      v = low(text(n))
      a, b = low(path) + '\\', v + '\\'
      if re.match(r'[a-z]:\\|\\\\\w', v) and (a.startswith(b) or b.startswith(a)):
        hits.append((len(v), name, text(n), n.lineno))
  near = [x for x in hits if x[0] <= long]
  (size, name, full, line), = [max(near)] if near else hits  # pandas names the folder only.
  path = full if size >= long else path
  assert '?' not in path
  folder, base = ntpath.split(path.rstrip('\\/'))
  spot = 'line %d of %s' % (line, name)
  if os.path.isdir(folder):
    say('HINT: your program uses %s, and that folder has no %s.' % (path, base),
        'Check the name in %s, also the ending: Windows can hide one, so data.csv may really be data.csv.txt.' % spot)
    return
  say('HINT: your program uses a folder that is not on this computer:', '      ' + folder,
      'The path is in %s. It is probably from the computer of the person who wrote the program.' % spot)
  if size < long:
    say('Change it there to the folder on this computer that has your files, then run this batch again.')
    return
  have = os.path.exists(base)
  if not have:
    say('1. Put your copy of %s in the folder of your program. Skip this if the program makes it itself.' % base)
  say('%sIn %s, put just "%s" in place of the whole path, then run this batch again.' % ('' if have else '2. ', spot, base),
      'To start the .exe in the dist folder yourself, put a copy of %s there too.' % base)


def encoding(files, err, byte, at):
  pandas = 'pandas' in err
  code = getattr(locale, 'getencoding', lambda: locale.getpreferredencoding(False))()
  code = 'utf-16' if at == '0' and byte in ('ff', 'fe') else code if re.match(r'cp(?!65001)\d', code) else 'cp1252'
  found = []
  for name, src, tree in files:
    names = {getattr(n.targets[0], 'id', 1): n.value for n in tree.body if isinstance(n, ast.Assign)}
    for n in ast.walk(tree):
      f = getattr(n, 'func', 0)
      what = getattr(f, 'attr', getattr(f, 'id', ''))
      if not f or what not in (('read_csv', 'read_table') if pandas else ('open', 'read_text')):
        continue
      kw = {k.arg: k.value for k in n.keywords}
      args = n.args + [0] * 9
      if what == 'open' and (getattr(getattr(f, 'value', ast.Name('io')), 'id', '') != 'io'
          or re.search('[bwax]', text(kw.get('mode', args[1])))):
        continue
      old = kw.get('encoding', args[{'open': 3, 'read_text': 0}.get(what, 8)])
      old = ast.get_source_segment(src, old) if old else ''
      if not re.match(r"""(['"]utf[-_]?8([-_]sig)?['"]|None)?$""", old, re.I):
        continue
      arg = args[0] if what != 'read_text' else (getattr(f.value, 'args', 0) or [0])[0]
      now = ast.get_source_segment(src, n)
      new = now.replace(old, '"%s"' % code) if old else re.sub(
        r',?((\s+#.*\n)?\s*\))$', r', encoding="%s"\1' % code, now).replace('(, ', '(')
      found.append((text(arg, names), name, n.lineno, now, new, old))
  sure, unread = [], []
  for x in found:
    try:
      with open(x[0] or '.', 'rb') as f:
        data = f.read()
      data.decode('utf-8')
    except UnicodeDecodeError:
      assert data[:2] != b'PK' and (b'\0' not in data or code == 'utf-16')
      data.decode(code)  # Or say nothing.
      sure.append(x)
    except OSError:
      unread.append(x)
  (path, name, line, now, new, old), = sure or unread * (pandas or 'codecs' in err)
  say('HINT: %s is not saved as UTF-8, the encoding your program reads it in.' % (path or 'a text file that your program opens'),
      'Excel saves a plain CSV that way, and so do some older Windows programs. The file is fine as it is.')
  if not pandas and not old and sys.version_info > (3, 15):
    say('Python 3.14 and older read such a file on Windows by themselves. This run used Python 3.%d, which does not.'
        % sys.version_info[1])
  say('Change line %d of %s, then run this batch again:' % (line, name),
      *['      ' + x.replace('\n', '\n      ') for x in ('now:  ' + now, 'new:  ' + new)])


def main():
  files = program(sys.argv[1])
  with open(sys.argv[2], 'rb') as f:
    err = f.read().decode('utf-8', 'replace')
  last = (re.findall(r'(?m)^[\w.]*Error: .*', err) or [''])[-1].strip()
  bad = re.match(r"UnicodeDecodeError: 'utf-8' codec can't decode byte 0x(\w\w) in position (\d+)", last)
  if bad:
    return encoding(files, err, *bad.groups())
  save = re.match("OSError: Cannot save .*?: '(.*)'$", last)
  path = re.match(r"""FileNotFoundError: \[.*?\] .*: ('.*'|".*")$""", last)
  far_path(files, save.group(1) if save else ast.literal_eval(path.group(1)))


try:
  # What type shows right in every console.
  sys.stdout.reconfigure(encoding='utf-16-le', errors='backslashreplace')
  print(end='\ufeff')
  main()
  sys.exit(2)
except Exception:  # Say nothing.
  pass
