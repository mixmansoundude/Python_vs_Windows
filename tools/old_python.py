"""HP_OLD_PYTHON: names the Python a program needs when its run shows it had the wrong one. README REQ-018.53 to .56.
old_python.py <entry> <provider> <stderr>. Exit 2: printed, 0: nothing, 3: undecided."""
import ast
import os
import re
import sys

ME = sys.version_info[1]  # Indents of 2 save room.
# Name, last 3.x that has it, what to use now. .b is an attribute.
OLD = """fractions.gcd 8 math.gcd|base64.encodestring 8 base64.encodebytes|base64.decodestring 8 base64.decodebytes
.isAlive 8 is_alive|.getchildren 8 list(element)|dummy_threading 8 threading
inspect.getargspec 10 inspect.getfullargspec|asyncio.coroutine 10 async def|binhex 10|.assertEquals 11 assertEqual
configparser.SafeConfigParser 11 configparser.ConfigParser|lib2to3 12
ast.Str 13 ast.Constant|asyncio.get_event_loop 13 asyncio.run|time.clock 7 time.perf_counter"""
OLD = {p[0]: (int(p[1]), ''.join(p[2:])) for p in (x.split(' ', 2) for x in re.split(r'[|\n]', OLD))}
for n in 'Callable Iterable Mapping MutableMapping Sequence Set'.split():
  OLD['collections.' + n] = 9, 'collections.abc.' + n
PY2 = dict(x.split(':') for x in """raw_input:input unicode:str xrange:range basestring:str .iteritems:items
urllib2:urllib.request Queue:queue Tkinter:tkinter ConfigParser:configparser cPickle:pickle StringIO:io""".split())
NEW = {'tomllib': 11, 'zoneinfo': 9, 'enum.StrEnum': 11, 'datetime.UTC': 11, '.removeprefix': 9, 'list[int] as a type': 9,
   'int | None as a type': 10}
ERR = re.compile(r"No module named '(\w+)|cannot import name '(\w+)' from '(\w+)'|module '(\w+)' has no attribute '(\w+)|"
        r"object has no attribute '(\w+)|name '(raw_input|unicode|xrange|basestring)' is not defined|"
        r"(current event loop in thread 'MainThread)|('type' object is not subsc)|(for \|: 'type' and)")
NESTED = re.compile(r'''\b[fF](["'])((?!\1)[^{}\n])*\{[^{}\n]*\1[^{}\n]*\1[^{}\n]*\}''')


def pin(minor, mode):
  return ('Put python-3.%d in the file runtime.txt in the folder of your program, as its only line, and run this batch '
      'again.' % minor + ('' if mode in ('uv', 'conda', 'embed') else ' Connect to the internet first.'))


def walk(n):  # Not into a try that expects a miss.
  if isinstance(n, ast.Try) and re.search(
      'ImportE|AttributeE|ModuleN|NameE', str([ast.dump(h.type) for h in n.handlers if h.type])):
    return
  yield n
  for c in ast.iter_child_nodes(n):
    yield from walk(c)


def read(path):
  with open(path, 'rb') as f:
    return f.read()


def imports(n):
  if isinstance(n, ast.Import):
    return [a.name for a in n.names]
  return [str(n.module)] + ['%s.%s' % (n.module, a.name) for a in n.names] if isinstance(n, ast.ImportFrom) else []


def uses(entry):
  # Names in the program and its modules, the oldest 3.x for it, imports it may miss.
  keys, tried, floor, todo = set(), set(), 8, [entry]
  for path in todo:
    src = read(path)
    tree = ast.parse(src)
    for n in ast.walk(tree):
      tried.update(imports(n))
      if isinstance(n, ast.JoinedStr) and NESTED.search(ast.get_source_segment(src.decode('utf-8', 'replace'), n)):
        floor = 12
    while floor < ME:
      try:
        ast.parse(src, feature_version=(3, floor))
        break
      except SyntaxError:
        floor += 1
    for n in walk(tree):
      keys.update(imports(n))
      if isinstance(n, ast.Attribute):
        if isinstance(n.ctx, ast.Store):
          keys.add('def ' + n.attr)
        keys.update(['.' + n.attr, getattr(n.value, 'id', '') + '.' + n.attr])
      elif isinstance(n, ast.FunctionDef):
        keys.add('def ' + n.name)
      elif isinstance(n, ast.BinOp) and getattr(n.right, 'value', 0) is None:
        keys.add('int | None as a type')
    for k in keys:
      for near in entry, path:
        near = os.path.dirname(near)
        for part in k[0] != '.' and k.replace('None.', '').split('.') or ():
          near = os.path.join(near, part)
          todo += [x for x in (near + '.py', near + '/__init__.py') if x not in todo and os.path.isfile(x)]
  return keys, max([floor] + [NEW.get(k, 0) for k in keys]), tried - keys


def hint(entry, mode, err):
  # Of chained errors the last counts.
  text = re.sub(r'(?s)Traceback \(most((?!Traceback \(most).)*?During handling of the above exception', '', read(err).decode('utf-8', 'replace'))
  keys, floor, tried = uses(entry)
  for m in ERR.finditer(text):
    a, b, c, d, e, f, g, loop, sub, _ = m.groups()
    h = (a or g or b and c + '.' + b or d and d + '.' + e or f and '.' + f or loop and 'asyncio.get_event_loop'
      or sub and 'list[int] as a type' or 'int | None as a type')
    name = h.strip('.')
    used = 'It uses %s, which %s, and this run used Python 3.' + str(ME) + '.'
    if 'def ' + name in keys or a in tried:
      continue
    if h in PY2:
      return ('HINT: your program looks like it was written for Python 2.',
          'It uses %s, which Python 3 does not have. run_setup.bat runs programs with Python 3.' % name,
          'Look for a version of it for Python 3, or change it: use %s instead of %s.' % (PY2[h], name))
    if NEW.get(h, 0) > ME:
      return 'HINT: your program needs a newer Python.', used % (name, 'needs Python 3.%d or newer' % NEW[h]), pin(max(floor, NEW[h]), mode)
    if OLD.get(h, (99,))[0] < ME:
      old = [h] + sorted(k for k in keys - {h} if k[0] != '.' and OLD.get(k, (99,))[0] < ME)
      last = min(OLD[k][0] for k in old)
      own, fits = h in keys, floor <= last
      fix = ', and '.join('%s instead of %s' % (OLD[k][1], k.strip('.')) for k in old if OLD[k][1])
      return ('HINT: your program%s was made for an older Python.' % ('' if own else ', or a package it uses,'),
          used % (name, 'works only up to Python 3.%d' % OLD[h][0]), fits and pin(last, mode),
          own and fix and '%shange your program: use %s.' % ('Or c' if fits else 'C', fix),
          not own and 'Or ask for a newer version of that package in requirements.txt.')
  return ()


if __name__ == '__main__':
  try:
    out = [x for x in hint(*sys.argv[1:4]) if x]
    for x in out:
      print('*** %s ***' % x)
    sys.exit(2 if out else 0)
  except Exception:
    sys.exit(3)
