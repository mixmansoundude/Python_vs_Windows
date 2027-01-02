"""HP_EXE_SAVED_DATA <entry>: README REQ-016.25. Exit 2: place printed, 0: none, 3: undecided. Runs nothing."""
import ast
import re
import sys
from os.path import abspath, dirname, isfile, join, relpath, sep

# Writers; path functions.
FIRST = '''save savefig imwrite to_csv to_excel to_json to_parquet to_pickle ExcelWriter Workbook write_html
write_image FileHandler RotatingFileHandler basicConfig'''.split()
SECOND = 'copy copy2 copyfile move'.split()
SAME = 'Path str fspath abspath realpath join dirname'.split()
METHOD = 'resolve absolute with_name with_suffix joinpath'.split()

seen, vals, defs, calls, plain, real = set(), {}, {}, [], {}, {}


def name(n): return real.get(getattr(n, 'id', 0)) or getattr(n, 'id', getattr(n, 'attr', ''))


def writes(nodes): return nodes and re.fullmatch('[wax][bt+]*|r.?[+].?', str(getattr(nodes[0], 'value', '')))


def put(fn, key, value):
    # '.': attributes. None: any file.
    for fn in {fn, None if fn == file else fn}:
        vals.setdefault((fn, key), []).append(value)


def visit(n, fn, cls):
    for c in ast.iter_child_nodes(n):
        c.fn, c.file, inner, t = fn, file, fn, type(c).__name__
        if 'Assign' in t:
            for x in getattr(c, 'targets', 0) or [c.target]:
                put('.' if cls and fn == file or not hasattr(x, 'id') else fn, name(x), c.value)
            if t != 'AugAssign' and c.value and (n is fn or not c.col_offset):
                plain[c.value] = getattr(c, 'end_lineno', c.lineno)
        elif t == 'Return': put(fn, 'return', c.value)
        elif t == 'Call': calls.append(c)
        elif 'FunctionDef' in t:
            inner, a = c, c.args
            defs.setdefault(cls if c.name == '__init__' else c.name, []).append(c)
            for p, v in zip((a.posonlyargs + a.args + a.kwonlyargs)[::-1], (a.defaults + a.kw_defaults)[::-1] + [None] * 99):
                put(c, p.arg, v)
        elif t == 'alias':  # Its own files too.
            if c.asname:
                real[c.asname] = c.name
                put(fn, c.asname, c)
            up, sub = getattr(n, 'level', 0), []
            base = abspath(join(path if up else root, *['..'] * up))
            for part in (getattr(n, 'module', '') or c.name).split('.'):
                base = join(base, part)
                sub.append(join(base, '__init__.py'))
            todo.extend(p for p in [base + '.py', join(base, c.name + '.py')] + sub if isfile(p) and p not in todo)
        visit(c, inner, c.name if t == 'ClassDef' else cls)


def get(fn, key, line=0):
    v = vals.get((fn, key), ())
    # A plain statement replaces earlier values.
    cut = max([x.lineno for x in v if plain.get(x, line) < line] or [0])
    if (fn, key, cut) not in seen:
        seen.add((fn, key, cut))
        return first(x for x in v if getattr(x, 'lineno', 0) >= cut)


def first(nodes): return next(filter(None, map(at, filter(None, nodes))), None)


def at(n):
    # Folders up, file, line of __file__.
    s, t = getattr(n, 'value', None), type(n).__name__
    if t == 'Name':
        if n.id == '__file__': return 1 + n.file.count(sep), n.file, n.lineno
        fn = n.fn
        while fn and (fn, n.id) not in vals:
            fn = getattr(fn, 'fn', None)
        return get(fn, n.id, fn == n.fn and n.lineno)
    if t == 'alias': return get(None, n.name)
    if t == 'Attribute': return above(s) if n.attr == 'parent' else get('.', n.attr) or get(None, n.attr)
    if isinstance(s, str):  # Relative, after os.chdir.
        return s[:1] not in tuple('/\\:') and s[1:2] != ':' and cwd
    if t in ('JoinedStr', 'FormattedValue', 'BoolOp', 'IfExp'):
        return first(getattr(n, 'values', 0) or [getattr(n, 'body', s), getattr(n, 'orelse', s)])
    # It goes up, or a full path follows.
    if re.search(r"\.\.|'\w:|(v\(\), right=|, )Constant\(value='[/\\]", ast.dump(n)): return None
    if t == 'BinOp': return at(n.left)
    if t == 'Call':
        f = name(n.func)
        if f in METHOD or f in SAME and n.args:
            p = n.func.value if f in METHOD else n.args[0]
            return above(p) if f == 'dirname' else at(p)
        return first(v for d in defs.get(f, ()) for v in vals.get((d, 'return'), ()))


def above(n):
    hit = at(n)
    return hit and hit[0] and (hit[0] - 1,) + hit[1:]


try:
    sys.stdout.reconfigure(encoding='ascii', errors='replace')
    todo = [abspath(sys.argv[1])]
    root = dirname(todo[0])
    for path in todo:
        with open(path, 'rb') as f:
            tree = ast.parse(f.read())
        if re.search("id='sys'[^']*'(frozen|_MEIPASS)'", ast.dump(tree)): sys.exit(0)
        file = relpath(path, root)
        visit(tree, file, None)
    for c in calls:
        for d in defs.get(name(c.func), ()):
            a = [p.arg for p in d.args.posonlyargs + d.args.args if p.arg not in ('self', 'cls')]
            for p, v in list(zip(a, c.args)) + [(k.arg, k.value) for k in c.keywords]:
                put(d, p, v)
    moves = [c for c in calls if name(c.func) == 'chdir']
    for c in calls:
        f, a = name(c.func), c.args + [k.value for k in c.keywords if k.arg in ('file', 'filename', 'path_or_buf', 'database')]
        mode = [k.value for k in c.keywords if k.arg == 'mode']
        on = getattr(c.func, 'value', 0)
        if f in ('write_text', 'write_bytes') or f == 'open' and writes(a or mode):
            a = [on]
        elif f in SECOND:
            a = a[1:]
        elif not (f in FIRST or f in ('open', 'ZipFile') and writes(mode or a[1:]) or name(on) in ('sqlite3', 'shelve')):
            continue
        # chdir above in this scope, else in another.
        cwd = 0
        for m in ([m for m in moves if m.fn == c.fn and m.lineno < c.lineno]
                  or [m for m in moves if m.fn != c.fn])[-1:]:
            seen.clear()
            cwd = first(m.args)
        seen.clear()
        hit = first(a[:1])
        if hit:
            print("   Line %d of %s saves a file in the program's folder (from __file__, line %d of %s)."
                  % (c.lineno, c.file, hit[2], hit[1]))
            sys.exit(2)
except Exception:
    sys.exit(3)
