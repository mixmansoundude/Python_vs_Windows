"""HP_STD_NAMES <entry>: the .py files here that have the name of a module of Python (README REQ-007.22, REQ-016.30).

Runs with -I: loads no file of the folder and runs none. Prints:
  SAFE  the option that leaves the folder out
  ALL   every such file
  HIDE  files that hide names the program takes from Python's module
  OWN   the others it imports
"""
import sys

STARTED = set(sys.modules)  # Python never looks for a file of these

import ast
import importlib
import os
import tokenize

DATA = {"input", "int", "float", "str", "len", "list", "sum", "open"}


def is_std(name):
    known = getattr(sys, "stdlib_module_names", None)  # Python 3.10
    if known is not None:
        return name in known
    lib = os.path.join(os.path.dirname(os.__file__), name)
    return os.path.isfile(lib + ".py") or os.path.isfile(os.path.join(lib, "__init__.py"))


def read(path):
    try:
        with tokenize.open(path) as f:
            return ast.parse(f.read())
    except (OSError, SyntaxError, ValueError, RecursionError):
        return None


def is_data(value, name):
    """choice = input(), number = random.randint(1, 10): nobody means that when calling random.choice()."""
    if isinstance(value, ast.Call):
        value = value.func
        while isinstance(value, ast.Attribute):
            value = value.value
        return isinstance(value, ast.Name) and value.id in DATA | {name}
    return isinstance(value, (ast.Constant, ast.JoinedStr, ast.List, ast.Dict, ast.Set, ast.Tuple, ast.BinOp))


def defines(tree, name):
    """(functions and the like, data) at the top level; what it imports from its own name is Python's."""
    made, data, todo = set(), set(), [tree]
    while todo:
        n = todo.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            made.add(n.name)
            continue
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value and not is_data(n.value, name):
            made.update(x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store))
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            data.add(n.id)
        elif isinstance(n, ast.Import):
            made.update((a.asname or a.name).split(".")[0] for a in n.names if a.name != name)
        elif isinstance(n, ast.ImportFrom) and (n.level or n.module != name):
            made.update(a.asname or a.name for a in n.names)
        todo.extend(ast.iter_child_nodes(n))
    return made, data


def uses(tree):
    """{module: names taken from it} for every import of the file; "." stands for a submodule, "x()" for a call."""
    out, alias = {}, {}
    calls = {n.func for n in ast.walk(tree) if isinstance(n, ast.Call)}
    calls |= {getattr(f, "value", f) for f in calls}  # x.y() counts for x too
    called = {getattr(f, "id", "") for f in calls}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                top, _, sub = a.name.partition(".")
                out.setdefault(top, set()).update(["."] if sub else [])
                if a.asname is None or not sub:
                    alias[a.asname or top] = top
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            top, _, sub = n.module.partition(".")
            got = ["."] if sub else [a.name for a in n.names]
            if "*" in got:  # any name of the file can come from there
                got = [x.id for x in ast.walk(tree) if isinstance(x, ast.Name)]
            out.setdefault(top, set()).update(got, [x + "()" for x in got if x in called])
            out[top].update(a.name + "()" for a in n.names if a.asname in called)
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in alias:
            out[alias[n.value.id]].update([n.attr, n.attr + "()" * (n in calls)])
    return out


def wants_std(name, path, names):
    if name in ("antigravity", "this"):  # importing it does something
        return False
    try:
        module = importlib.import_module(name)
    except Exception:  # no Tk, another system
        return False
    tree = read(path)
    made, data = defines(tree, name) if tree else (set(), set())
    if made & {"*", "__getattr__"}:
        return False
    # choice = input() is no reason when the program calls random.choice()
    data = {x for x in data if x + "()" not in names or not callable(getattr(module, x, None))}
    return bool(names & (set(dir(module)) | {"."})) and not names & (made | data)


def main(entry):
    files = {f[:-3]: f for f in sorted(os.listdir(".")) if f.endswith(".py") and os.path.isfile(f)}
    same = [n for n in files if n not in STARTED and n not in sys.builtin_module_names and n != "test" and is_std(n)]
    if not same:
        return
    # a program in another folder never looks here, only the tools do
    here = os.path.samefile(os.path.dirname(os.path.abspath(entry)), ".")
    wanted, seen, todo = {}, set(), [os.path.basename(entry)] if here else []
    while todo:
        path = todo.pop()
        tree = None if path in seen else read(path)
        seen.add(path)
        for top, names in (uses(tree) if tree else {}).items():
            if top in same:
                wanted.setdefault(top, set()).update(names)
            elif top in files:
                todo.append(files[top])
            elif top not in seen:
                seen.add(top)
                for sub, _, inner in os.walk(top) if top.isidentifier() else ():
                    todo.extend(os.path.join(sub, f) for f in inner if f.endswith(".py"))
    hide, own = [], []
    for name in sorted(wanted):
        (hide if wants_std(name, files[name], wanted[name]) else own).append(name)
    # only here: SAFE without OWN would be wrong when this stops halfway
    print("SAFE=" + ("-P" if sys.version_info >= (3, 11) else "-I"))
    for key, names in (("ALL", same), ("HIDE", hide), ("OWN", own)):
        if names:
            print(key + "=" + " ".join(names))


if __name__ == "__main__":
    main(sys.argv[1])
