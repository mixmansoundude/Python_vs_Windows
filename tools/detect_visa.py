"""detect_visa (HP_DETECT_VISA) -- scans the project directory for
NI-VISA-instrument-control imports (pyvisa) to decide whether the REQ-008
NI-VISA driver install branch should run.

Run from the application directory; recursively walks the current directory
(skipping "~"/"."-prefixed subdirectories and files) and prints one digit to
stdout (no newline): "0" no scanned .py file matches a pyvisa-style import, "1" at least one match sits in the folder next to run_setup.bat, "2" every match
sits below a subfolder (an archived older program, say). The batch asks
before installing the driver for "2" and installs without asking for "1"
(Item 78 slice 2, README REQ-008).

It also logs up to three matching files on stderr, which the batch appends
to the setup log, and writes the first one to ~visa.where for the prompt.
A path can hold characters cmd.exe treats as operators, so every path is
reduced to ASCII letters, digits and ". _ - space \\" before it is printed.

A match is a line that, after any indentation, starts with "import" or "from" and then
"pyvisa" or "visa" ("from visa import ResourceManager" is the old package name used as a
source, Item 102). PATTERNS anchor on the full module name with a trailing \b, so a dotted
submodule ("import pyvisa.constants") matches and an unrelated package that merely starts with
those letters ("import pyvista", "import vision") does not.

The second pattern finds pyvisa or visa later in a plain import list
("import sys, os, pyvisa, csv"): a line
that starts with "import", then a comma, then the name. It stops at "#", so
a name in a comment is not read, and it needs the comma right before the
name, so "import os, my.pyvisa" is not a match. A "from x import a, visa"
line imports a name called visa, not the module, and is not a match.

Two more modes serve a program that asks PyVISA for its simulator (README REQ-008.24 to .27) by a
text that ends in "@sim", which no import scan sees. They print nothing when it does not ask:
  --sim-add <file>  adds pyvisa-sim to a requirements list that has pyvisa, prints its name
  --sim-flags       prints the PyInstaller options for it, if it is installed

Canonical source of the HP_DETECT_VISA payload of run_setup.bat; after editing, run
tools/sync_payload.py (tests/test_detect_visa.py compares the two).
"""
import os, re, sys

ROOT = os.getcwd()
PATTERNS = [
    r"(?m)^\s*(?:from|import)\s+(?:py)?visa\b",
    r"(?m)^[ \t]*import[ \t]+[^#\n]*,[ \t]*(?:py)?visa\b",
]

def safe(rel):
    rel = rel.replace(os.sep, '\\')
    return ''.join(c if (c.isascii() and (c.isalnum() or c in '._- \\')) else '_' for c in rel)[:100]

def matches():
    found = []
    for current, dirs, files in os.walk(ROOT):
        dirs[:] = [item for item in dirs if not item.startswith(('~', '.')) and item != 'site-packages']
        for name in files:
            if not name.endswith('.py') or name.startswith('~'):
                continue
            path = os.path.join(current, name)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as handle:
                    text = handle.read()
            except OSError:
                continue
            if any(re.search(pattern, text) for pattern in PATTERNS):
                found.append((os.path.relpath(path, ROOT), current == ROOT))
                if len(found) == 3:
                    return found
    return found

# derived requirement: no space before "@", so a sentence that ends in "@sim" does not ask.
SIM = re.compile(r"(?:\A|\S)@sim\Z")
# The folders pipreqs leaves out, and an environment under any name.
SIM_SKIP = ('venv', 'env', 'build', 'dist', '__pycache__', 'tests', 'site-packages')

def asks_for_sim():
    import ast
    for current, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d[:1] not in '~.' and d.lower() not in SIM_SKIP]
        for name in files:
            if name.startswith('~') or not name.endswith('.py'):
                continue
            try:
                with open(os.path.join(current, name), 'rb') as handle:
                    raw = handle.read()
                if b'@sim' in raw and any(isinstance(node, ast.Constant) and isinstance(node.value, str)
                                          and SIM.search(node.value) for node in ast.walk(ast.parse(raw))):
                    return True
            except (OSError, SyntaxError, ValueError, RecursionError):
                continue
    return False

def add_sim(path):
    try:
        with open(path, 'rb') as handle:
            raw = handle.read()
    except OSError:
        return
    names = [re.split(r'[^a-z0-9.-]', line.strip().lower().replace('_', '-'))[0]
             for line in raw.decode('utf-8-sig', 'replace').splitlines()]
    if 'pyvisa' not in names or 'pyvisa-sim' in names or not asks_for_sim():
        return
    end = b'\r\n' if b'\r\n' in raw else b'\n'
    with open(path, 'ab') as handle:
        handle.write((b'' if raw.endswith(b'\n') else end) + b'pyvisa-sim' + end)
    print('pyvisa-sim')

def main():
    if sys.argv[1:]:
        # Never import the program's own ast.py.
        sys.path[:] = [p for p in sys.path if p not in ('', ROOT)]
        if sys.argv[1] == '--sim-add':
            return add_sim(sys.argv[2])
        from importlib.util import find_spec
        if find_spec('pyvisa_sim') and asks_for_sim():
            print('--hidden-import=pyvisa_sim --collect-data=pyvisa_sim')
        return
    where = os.path.join(ROOT, '~visa.where')
    try:
        if os.path.exists(where):
            os.remove(where)
    except OSError:
        pass
    found = matches()
    for rel, top in found:
        sys.stderr.write('[VISA] pyvisa/visa import found in: %s (%s)\n' % (safe(rel), 'top folder' if top else 'subfolder'))
    if found:
        try:
            with open(where, 'w', encoding='ascii') as handle:
                handle.write(safe(found[0][0]) + '\n')
        except OSError:
            pass
    sys.stdout.write('0' if not found else ('1' if any(top for _, top in found) else '2'))

if __name__ == '__main__':
    main()
