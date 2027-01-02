"""web_folders v1 -- which page folders of a Flask app belong in the EXE.

Run from the program folder:  python ~web_folders.py ENTRY.py RECORD.txt

A one-file EXE holds only code, and Flask looks for its page folders by name
while the program runs, so PyInstaller cannot see them.

Reads the entry file and the modules of the program it imports, and starts
nothing. For each Flask(...) or Blueprint(...) it takes the folders Flask would
look in: template_folder and static_folder, or "templates" and "static" next to
that file. Only a folder that exists, holds a file and lies below the program
folder counts, so nothing else is swept into the EXE.

RECORD gets one "D|folder" line per folder and one "F|file|sha256" line per
file, taken before the build, and "N|folder" for a folder that is missing or
empty: tools/fast_check.ps1 rebuilds the EXE when one of them no longer holds.
No Flask: no RECORD is written. A folder whose path is not plain ASCII without
spaces gets an "S|" line and is left out, because the path goes into a command
line of cmd.exe.

Source of HP_WEB_FOLDERS in run_setup.bat: sync with tools/sync_payload.py.
"""
import ast
import hashlib
import os
import re
import sys

DEFAULTS = {"template_folder": "templates", "static_folder": "static"}
# Where import_name, template_folder and static_folder stand without a keyword.
PLACES = {"Flask": (0, 6, 2), "Blueprint": (1, 4, 2)}


def module_files(names):
    """The files in the program folder that these dotted module names load."""
    for name in names:
        parts = name.split(".")
        for end in range(1, len(parts) + 1):
            stem = os.path.join(*parts[:end])
            for path in (os.path.join(stem, "__init__.py"), stem + ".py"):
                if os.path.isfile(path):
                    yield os.path.normpath(path)
                    break


def read_file(path):
    """(dotted names the file imports, the folders its Flask objects use)."""
    try:
        with open(path, "rb") as handle:
            nodes = list(ast.walk(ast.parse(handle.read())))
    except (OSError, SyntaxError, ValueError):
        return [], []
    here = os.path.dirname(path)
    imports, makers, modules, folders = [], {}, set(), []
    for node in nodes:
        if isinstance(node, ast.Import):
            imports += [a.name for a in node.names]
            modules.update(a.asname or a.name for a in node.names if a.name == "flask")
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                up = here.split(os.sep) if here else []
                up = up[: len(up) - node.level + 1]
                base = ".".join(up + [base] if base else up)
            elif base.split(".")[0] == "flask":
                names = {a.asname or a.name: a.name for a in node.names}
                makers.update(dict(zip(PLACES, PLACES)) if "*" in names else names)
            imports += [base] if base else []
            imports += [(base + "." if base else "") + a.name for a in node.names]
    for node in nodes:
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute):
            kind = func.attr if getattr(func.value, "id", "") in modules else ""
        else:
            kind = makers.get(getattr(func, "id", ""), "")
        if kind not in PLACES:
            continue
        given = dict(zip(PLACES[kind], ("import_name", *DEFAULTS)))
        given = {given[i]: a for i, a in enumerate(node.args) if i in given}
        given.update((k.arg, k.value) for k in node.keywords)
        root = here
        named = getattr(given.get("import_name"), "value", None)
        if isinstance(named, str):  # Flask("shop") looks next to that module
            root = os.path.dirname((list(module_files([named])) or [path])[-1])
        for key, name in DEFAULTS.items():
            value = given.get(key)
            if value is None and kind == "Blueprint":
                continue
            # A path the program works out itself: take the usual name if that folder is there.
            if isinstance(value, ast.Constant):
                name = value.value
            if isinstance(name, str) and not os.path.isabs(name):
                folders.append(os.path.normpath(os.path.join(root, name)))
    return imports, folders


def web_folders(entry):
    # A file dragged onto run_setup.bat comes with its full path; it always lies in the program folder (REQ-011).
    todo, seen, found = [os.path.basename(entry) if os.path.isabs(entry) else os.path.normpath(entry)], set(), []
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen.add(path)
        imports, folders = read_file(path)
        todo += module_files(imports)
        found += folders
    top = (os.curdir, os.pardir)
    return sorted(f for f in set(found) if f.split(os.sep)[0] not in top)


def record_lines(entry):
    lines = []
    for folder in web_folders(entry):
        if folder.splitlines() != [folder]:  # a line break would write a second record line
            continue
        files = [os.path.join(d, n) for d, _, names in os.walk(folder) for n in names]
        if not files:
            lines.append("N|" + folder)
            continue
        if not re.match(r"\w[\w.\\/-]*$", folder, re.ASCII):
            lines.append("S|" + folder)
            continue
        lines.append("D|" + folder)
        for name in files:
            try:
                with open(name, "rb") as handle:
                    digest = hashlib.sha256(handle.read()).hexdigest()
            except OSError:
                digest = "unreadable"  # matches no file, so the next run builds again
            lines.append("F|%s|%s" % (name, digest))
    return lines


def main():
    lines = record_lines(sys.argv[1])
    if lines:
        with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
