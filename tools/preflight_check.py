"""preflight_check (HP_PREFLIGHT_CHECK) -- REQ-021 static syntax check of the entry file.

python preflight_check.py [--package] <entry.py>. Exit 0: valid. 1: syntax error, Python's message on
stderr. 2: (--package) dot-import launcher note on stdout (change 6). 3: could not decide; the caller
warns and goes on (REQ-021.4). 4: not UTF-8, no coding line, report on stderr (REQ-021.7).
compile() in memory: no .pyc, no user code runs. No 3.10+ syntax. Source of the payload in
run_setup.bat; tests/test_preflight_check.py checks the sync.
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


def package_note(path):
    import ast
    import keyword
    import os
    import re

    def ident(name):
        # ASCII letters, digits and _, not a keyword.
        fixed = re.sub(r'[^A-Za-z0-9_]', '_', name)
        if not fixed or fixed[0].isdigit() or keyword.iskeyword(fixed):
            fixed = 'pkg_' + fixed
        return fixed

    with open(path, 'rb') as f:
        data = f.read()
    tree = ast.parse(data)
    # Top-level dot imports only, not under try/if or in a function.
    hit = [n for n in tree.body if isinstance(n, ast.ImportFrom) and n.level]
    if not hit:
        return 0
    # The parsed import, not the line: no comment or other code goes to the log.
    h = hit[0]
    text = 'from %s%s import %s' % ('.' * h.level, h.module or '', ', '.join(
        x.name + (' as ' + x.asname if x.asname else '') for x in h.names))
    path = os.path.abspath(path)
    fname = os.path.basename(path)
    folder = os.path.dirname(path)
    # Climb every __init__.py folder, and at least as many as the deepest dot import needs.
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
    # main() alone, only if main takes no arguments and, beyond one final exact
    # `if __name__ == '__main__': main()`, nothing calls main() or tests __name__.
    simple = m and not (m[-1].args or getattr(m[-1], 'posonlyargs', 0) or m[-1].kwonlyargs) and not any(
        getattr(getattr(x, 'func', 0), 'id', 0) == 'main' or isinstance(n, ast.If) and '__name__' in ast.dump(n.test)
        for n in rest if not isinstance(n, (ast.FunctionDef, ast.ClassDef)) for x in ast.walk(n))
    if simple:
        lines = ['from %s import main' % target, 'main()']
    else:
        lines = ['import runpy', 'runpy.run_module("%s", run_name="__main__")' % target]
    name = 'run_%s.py' % names[0]
    out = ['',
           'Note: %s in the "%s" folder belongs to a Python package.' % (fname, os.path.basename(folder)),
           '  Line %d: %s' % (hit[0].lineno, text),
           '  A dot import like this only works when the folder is loaded as a package. Run as a loose',
           '  script, Python stops with "attempted relative import with no known parent package".']
    for old, new in zip(parts, names):
        if old != new:
            out.append('  Rename the folder "%s" to "%s" first: a package name may hold only letters,' % (old, new))
            out.append('  digits and underscores.')
    if names[-1] != mod:
        out.append('  Rename the file "%s" to "%s.py" first, for the same reason.' % (fname, names[-1]))
    out += ['  To run it, save these two lines as %s in the folder above the "%s" folder:' % (name, parts[0]),
            '      ' + lines[0], '      ' + lines[1],
            '  Then copy run_setup.bat next to %s and run: run_setup.bat %s' % (name, name), '']
    sys.stdout.write('\n'.join(out).encode('ascii', 'backslashreplace').decode('ascii') + '\n')
    return 2


try:
    if len(sys.argv) == 3 and sys.argv[1] == '--package':
        sys.exit(package_note(sys.argv[2]))
    if len(sys.argv) != 2:
        sys.exit(3)
    with open(sys.argv[1], 'rb') as f:
        data = f.read()
    # REQ-021.7: read as UTF-8 unless line 1 or 2 declares another encoding (PEP 263).
    if not re.search(br'^[ \t\f]*#.*?coding[:=]', b'\n'.join(data.splitlines()[:2]), re.M):
        try:
            data.decode('utf-8')
        except UnicodeDecodeError as exc:
            name = os.path.basename(sys.argv[1]).encode('ascii', 'backslashreplace').decode('ascii')
            sys.stderr.write(NOT_UTF8 % (name, data[:exc.start].count(b'\n') + 1))
            sys.exit(4)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            compile(data, sys.argv[1], 'exec', dont_inherit=True)
    except (SyntaxError, ValueError) as exc:
        # SyntaxError covers IndentationError, TabError and bad encodings; ValueError is the
        # null-byte case on interpreters before 3.12. Both make the file unrunnable.
        sys.stderr.write(''.join(traceback.format_exception_only(type(exc), exc)))
        sys.exit(1)
    sys.exit(0)
except SystemExit:
    raise
except Exception:
    # Exception, not BaseException: Ctrl+C (KeyboardInterrupt) must stop the check, not turn into exit 3.
    sys.exit(3)
