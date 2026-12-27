"""HP_EXE_SAVED_DATA <entry>: finds a file its EXE does not keep. README REQ-016.25.
Exit 2: place printed, 0: none, 3: undecided. Runs nothing."""
import ast
import os
import sys
from os.path import abspath, dirname, isfile, join, relpath

# Write to argument 1 or 2; give a path back.
FIRST = set('''save savefig imwrite to_csv to_excel to_json to_parquet to_pickle ExcelWriter Workbook write_html
write_image FileHandler RotatingFileHandler basicConfig'''.split())
SECOND = 'copy copy2 copyfile move'.split()
SAME = 'Path str fspath abspath realpath join dirname'.split()
METHOD = 'resolve absolute with_name with_suffix joinpath'.split()


def name(n):
    return getattr(n, 'id', getattr(n, 'attr', ''))


def writes(nodes):
    m = [str(getattr(n, 'value', '')) for n in nodes[:1]]
    return m and m[0][:1] in tuple('wax') and len(m[0]) < 4


class Program:
    def __init__(self, entry):
        self.cwd, self.seen, self.vals, self.defs, self.calls = 0, set(), {}, {}, []
        todo = [abspath(entry)]
        root = dirname(todo[0])
        for path in todo:
            with open(path, 'rb') as f:
                tree = ast.parse(f.read())
            self.file = relpath(path, root)
            self.visit(tree, None, None)
            for n in ast.walk(tree):
                for a in n.names if isinstance(n, (ast.Import, ast.ImportFrom)) else ():
                    sub = join(dirname(path) if getattr(n, 'level', 0) else root,
                               *(getattr(n, 'module', '') or a.name).split('.'))
                    todo += [p for p in (sub + '.py', join(sub, a.name + '.py'), join(sub, '__init__.py'))
                             if isfile(p) and p not in todo]
        for c in self.calls:
            for d in self.defs.get(name(c.func), ()):
                a = [p.arg for p in d.args.args if p.arg not in ('self', 'cls')]
                for p, v in list(zip(a, c.args)) + [(k.arg, k.value) for k in c.keywords]:
                    self.put(d, p, v)
        for c in self.calls:
            if name(c.func) == 'chdir':
                self.cwd = self.first(c.args)

    def put(self, fn, key, value):
        self.vals.setdefault((fn, key), []).append(value)

    def visit(self, n, fn, cls):
        # Values by function, or '.' for an attribute, and name.
        for c in ast.iter_child_nodes(n):
            c.fn, c.file, inner = fn, self.file, fn
            if isinstance(c, (ast.Assign, ast.AnnAssign)):
                for t in getattr(c, 'targets', 0) or [c.target]:
                    self.put('.' if cls and not fn or not hasattr(t, 'id') else fn, name(t), c.value)
            elif isinstance(c, ast.Return):
                self.put(fn, 'return', c.value)
            elif isinstance(c, ast.Call):
                self.calls.append(c)
            elif isinstance(c, ast.FunctionDef):
                inner = c
                self.defs.setdefault(cls if c.name == '__init__' else c.name, []).append(c)
                for p, v in zip(c.args.args[::-1], c.args.defaults[::-1] + [None] * 99):
                    self.put(c, p.arg, v)
            elif {name(c), getattr(c, 'value', 0)} & {'frozen', '_MEIPASS'}:
                sys.exit(0)  # It knows about the EXE.
            self.visit(c, inner, c.name if isinstance(c, ast.ClassDef) else cls)

    def get(self, *key):
        if key not in self.seen:
            self.seen.add(key)
            return self.first(self.vals.get(key, ()))

    def first(self, nodes):
        return next(filter(None, map(self.at, filter(None, nodes))), None)

    def at(self, n):
        # In the EXE's temporary folder: folders left to go up, file, line of __file__.
        s = getattr(n, 'value', None)
        if isinstance(n, ast.Name):
            if n.id == '__file__':
                return 1 + n.file.count(os.sep), n.file, n.lineno
            fn = n.fn
            while fn and (fn, n.id) not in self.vals:
                fn = fn.fn
            return self.get(fn, n.id)
        if isinstance(n, ast.Attribute):
            return self.above(s) if n.attr == 'parent' else self.get('.', n.attr) or self.get(None, n.attr)
        if isinstance(s, str):  # A relative path, after os.chdir.
            return s[:1] not in tuple('/\\:') and s[1:2] != ':' and self.cwd
        if isinstance(n, (ast.JoinedStr, ast.FormattedValue, ast.BoolOp, ast.IfExp)):
            return self.first(getattr(n, 'values', 0) or [getattr(n, 'body', s), getattr(n, 'orelse', s)])
        if '..' in ast.dump(n):
            return None
        if isinstance(n, ast.BinOp):
            return self.at(n.left)
        if isinstance(n, ast.Call):
            f = name(n.func)
            if f in METHOD or f in SAME and n.args:
                p = n.func.value if f in METHOD else n.args[0]
                return self.above(p) if f == 'dirname' else self.at(p)
            return self.first(v for d in self.defs.get(f, ()) for v in self.vals.get((d, 'return'), ()))

    def above(self, n):
        hit = self.at(n)
        return hit and hit[0] and (hit[0] - 1,) + hit[1:]

    def places(self):
        for c in self.calls:
            f, a = name(c.func), c.args + [k.value for k in c.keywords if k.arg in ('filename', 'path_or_buf')]
            mode = [k.value for k in c.keywords if k.arg == 'mode']
            on = getattr(c.func, 'value', 0)
            if f in ('write_text', 'write_bytes') or f == 'open' and writes(a or mode):
                a = [on]
            elif f in SECOND:
                a = a[1:]
            elif not (f in FIRST or f in ('open', 'ZipFile') and writes(mode or a[1:]) or name(on) in ('sqlite3', 'shelve')):
                continue
            self.seen = set()
            hit = self.first(a[:1])
            if hit:
                yield c.lineno, c.file, hit[2], hit[1]


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='ascii', errors='replace')
        for x in Program(sys.argv[1]).places():
            print("   Line %d of %s saves a file in the program's folder (from __file__, line %d of %s)." % x)
            sys.exit(2)
    except Exception:
        sys.exit(3)
