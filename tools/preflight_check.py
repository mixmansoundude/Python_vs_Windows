"""preflight_check (HP_PREFLIGHT_CHECK) -- REQ-021 static syntax check of the entry file.

Usage: python preflight_check.py <entry.py>
       python preflight_check.py --package <entry.py>

Exit codes:
  0 - the entry file's syntax is valid
  1 - the entry file has a syntax error; the interpreter's own message goes to stderr
  3 - the check could not decide (unreadable file, wrong arguments, internal error); the
      caller logs a warning and carries on, so a broken check never blocks a valid program
  2 - (--package) a module-level dot import: a launcher note goes to stdout (change 6), and the
      caller shows it and carries on (REQ-021.4). Any other file: exit 0, no output.

Why not `python -m py_compile`: py_compile writes a .pyc into __pycache__ next to the entry.
It exits 1 for a perfectly valid file when it cannot write there (a read-only __pycache__,
or a FILE named __pycache__), which the bootstrapper then reported as a syntax error that
was not there (Item 83), and when it can write it leaves the .pyc behind in the user's
folder (REQ-021.5). compile() uses the same parser and writes nothing. The check executes
none of the user's code.

Runs on any interpreter the bootstrapper may hold, so no 3.10+ syntax.

Canonical source for the HP_PREFLIGHT_CHECK base64 payload embedded in run_setup.bat;
tests/test_preflight_check.py asserts the payload matches.
"""
import sys
import traceback
import warnings



def package_note(path):
    import ast
    import keyword
    import os
    import re

    def ident(name):
        # A name an import statement can hold: ASCII letters, digits and _, not a keyword.
        fixed = re.sub(r'[^A-Za-z0-9_]', '_', name)
        if not fixed or fixed[0].isdigit() or keyword.iskeyword(fixed):
            fixed = 'pkg_' + fixed
        return fixed

    with open(path, 'rb') as f:
        data = f.read()
    tree = ast.parse(data)
    # Only a top-level dot import is checked; one under try/if or in a function is outside this check.
    hit = [n for n in tree.body if isinstance(n, ast.ImportFrom) and n.level]
    if not hit:
        return 0
    text = data.decode('utf-8', 'replace').splitlines()[hit[0].lineno - 1].strip()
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

    def is_main_call(n):
        return (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and not n.value.args
                and not n.value.keywords and getattr(n.value.func, 'id', '') == 'main')
    mains = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    simple = bool(mains) and not (mains[-1].args.args or getattr(mains[-1].args, 'posonlyargs', None)
                                  or mains[-1].args.kwonlyargs)
    guards = [n for n in tree.body if isinstance(n, ast.If) and '__main__' in ast.dump(n.test)]
    if any(isinstance(n, ast.Expr) and getattr(getattr(n, 'value', None), 'func', None) is not None
           and getattr(n.value.func, 'id', '') == 'main' for n in tree.body):
        simple = False
    # Only an exact __name__ == '__main__' guard may become a bare main() call.
    ok = [ast.dump(ast.parse(e, mode='eval').body) for e in ("__name__=='__main__'", "'__main__'==__name__")]
    for g in guards:
        if g.orelse or ast.dump(g.test) not in ok or not all(is_main_call(n) for n in g.body):
            simple = False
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
