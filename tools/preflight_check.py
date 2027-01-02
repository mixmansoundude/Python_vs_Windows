"""preflight_check (HP_PREFLIGHT_CHECK) -- REQ-021 static syntax check of the entry file.

[--package] <entry.py>. Exit 0: valid. 1: syntax error on stderr. 2: (--package) belongs to a
package, facts as JSON for package_gate.py (REQ-021.8). 3: cannot decide, the caller goes on
(REQ-021.4). 4: not UTF-8 and no coding line, report on stderr (REQ-021.7).
compile() in memory: no .pyc, no user code runs. No 3.10+ syntax. Payload source.
"""
import os
import re
import sys
import traceback
import warnings

NOT_UTF8 = """*** [ERROR] REQ-021: Your Python program file is not saved as UTF-8, so Python cannot read it. ***
*** File: "%s", line %d. Notepad often saves as ANSI or Unicode, which is not UTF-8. ***
*** The mistake is in how the file was saved, not in installing dependencies or building the EXE. ***
*** To fix it in Notepad: File, Save As, set Encoding to UTF-8, Save, then run this batch again. ***
"""


def package_facts(path):
    import ast
    import json
    import keyword

    def ident(name):
        # ASCII name, not a keyword.
        fixed = re.sub(r'[^A-Za-z0-9_]', '_', name)
        if not fixed or fixed[0].isdigit() or keyword.iskeyword(fixed):
            fixed = 'pkg_' + fixed
        return fixed

    with open(path, 'rb') as f:
        data = f.read()
    tree = ast.parse(data)
    # Dot imports not under if, try or def.
    hit = [n for n in tree.body if isinstance(n, ast.ImportFrom) and n.level]
    # Only a write of __package__ counts, not a read (PEP 366).
    P = '__package__'
    own = [tree]
    for x in own:
        own += [y for y in ast.iter_child_nodes(x) if not hasattr(y, 'decorator_list')]

    def sets(x):
        store = isinstance(getattr(x, 'ctx', 0), ast.Store)
        seen = [x.slice] if store and hasattr(x, 'slice') else getattr(x, 'keys', [])
        f = getattr(x, 'func', 0)
        if getattr(f, 'attr', getattr(f, 'id', '')).strip('_') in ('setattr', 'setitem'):
            seen = x.args
        return (P in (getattr(x, 'arg', 0), *(getattr(x, 'names', 0) or [])) or store and getattr(x, 'attr', 0) == P
                or any(repr(P) in ast.dump(y) for y in seen if y))

    if not hit or any(getattr(x, 'id', 0) == P and isinstance(x.ctx, ast.Store) for x in own) or any(
            map(sets, ast.walk(tree))):
        return 0
    # Parsed, so no comment reaches the log.
    h = hit[0]
    text = 'from %s%s import %s' % ('.' * h.level, h.module or '', ', '.join(
        x.name + (' as ' + x.asname if x.asname else '') for x in h.names))
    path = os.path.abspath(path)
    fname = os.path.basename(path)
    folder = os.path.dirname(path)
    # Up past every __init__.py, at least as far as the deepest dot import.
    parts = []
    d = folder
    need = max(n.level for n in hit)
    while len(parts) < need or os.path.isfile(os.path.join(d, '__init__.py')):
        if os.path.dirname(d) == d:
            break
        parts.insert(0, os.path.basename(d))
        d = os.path.dirname(d)
    mod = os.path.splitext(fname)[0]
    names = [ident(x) for x in parts] + [ident(mod)]
    target = '.'.join(names)

    ok = [ast.dump(ast.parse(e, mode='eval').body) for e in ("__name__=='__main__'", "'__main__'==__name__")]
    g = tree.body[-1]
    c = getattr(g, 'body', [None])[0]
    rest = tree.body
    if (isinstance(g, ast.If) and not g.orelse and ast.dump(g.test) in ok and len(g.body) == 1
            and ast.dump(c) == ast.dump(ast.parse('main()').body[0])):
        rest = rest[:-1]
    m = [n.args for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    # main() alone: no arguments, and only one final main guard calls it.
    simple = m and not (m[-1].args or getattr(m[-1], 'posonlyargs', 0) or m[-1].kwonlyargs) and not any(
        getattr(getattr(x, 'func', 0), 'id', 0) == 'main' or isinstance(n, ast.If) and '__name__' in ast.dump(n.test)
        for n in rest if not isinstance(n, (ast.FunctionDef, ast.ClassDef)) for x in ast.walk(n))
    if simple:
        lines = ['from %s import main' % target, 'main()']
    else:
        # Never called: PyInstaller needs the import statement.
        lines = ['import runpy', 'def _pvw_bundle(): import %s as _pvw_main' % target,
                 'runpy.run_module("%s", run_name="__main__", alter_sys=True)' % target]
    fix = [['folder', x, y] for x, y in zip(parts, names) if x != y]
    if names[-1] != mod:
        fix.append(['file', fname, names[-1] + '.py'])
    json.dump({'file': fname, 'folder': os.path.basename(folder), 'line': h.lineno, 'text': text, 'lines': lines,
               'name': 'run_%s.py' % names[0], 'top': parts[0], 'above': d, 'levels': len(parts), 'fix': fix,
               'module': target[:-9] if target.endswith('.__main__') else target,
               'inline': b'# /// script' in data}, sys.stdout)
    return 2


try:
    if len(sys.argv) == 3 and sys.argv[1] == '--package':
        sys.exit(package_facts(sys.argv[2]))
    if len(sys.argv) != 2:
        sys.exit(3)
    with open(sys.argv[1], 'rb') as f:
        data = f.read()
    # REQ-021.7, PEP 263: line 2 counts only after a blank or comment line.
    L = data.splitlines()[:2] + [b'', b'']
    R = br'(\xef\xbb\xbf)?[ \t\f]*#.*?coding[:=][ \t]*[-\w.]'
    if not (re.match(R, L[0]) or re.match(br'(\xef\xbb\xbf)?[ \t\f]*(#|$)', L[0]) and re.match(R, L[1])):
        try:
            data.decode('utf-8')
        except UnicodeDecodeError as exc:
            name = os.path.basename(sys.argv[1]).encode('ascii', 'backslashreplace').decode('ascii')
            sys.stderr.write(NOT_UTF8 % (name, len((data[:exc.start] + b'.').splitlines())))
            sys.exit(4)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            compile(data, sys.argv[1], 'exec', dont_inherit=True)
    except (SyntaxError, ValueError) as exc:
        # ValueError: a null byte before 3.12.
        sys.stderr.write(''.join(traceback.format_exception_only(type(exc), exc)))
        sys.exit(1)
    sys.exit(0)
except SystemExit:
    raise
except Exception:
    # Not BaseException: Ctrl+C stops it.
    sys.exit(3)
