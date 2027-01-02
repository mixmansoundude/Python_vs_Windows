"""detect_visa (HP_DETECT_VISA): does the program import pyvisa, so the REQ-008 NI-VISA step should run?

Run from the program folder ("~"/"." names and site-packages are skipped). Prints one digit, no newline: "0" no match,
"1" a match in the top folder (install without asking), "2" only in subfolders (the batch asks first, Item 78).
Up to three matching files go to stderr (the setup log) and the first to ~visa.where for the prompt, each path cut to
safe ASCII because cmd.exe acts on some characters.

A match is a line that starts, after indentation, with "import" or "from" and then "pyvisa" or "visa" (the old name,
Item 102), as a whole word. The second pattern finds the name later in a plain import list ("import sys, pyvisa"),
right after a comma and before any "#"; "from x import visa" is not a match.

For a program that asks for the simulator with a text ending in "@sim" (README REQ-008.24 to .27):
  --sim-add <file>  adds pyvisa-sim to a requirements list that has pyvisa, prints its name
  --sim-flags       prints its PyInstaller options if installed; --user-site also looks in the user's own packages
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
    lead = b'' if raw.endswith(b'\n') else end
    if raw.rstrip().endswith(b'\\'):  # pip joins the next line to one that ends in a backslash
        lead += end
    with open(path, 'ab') as handle:
        handle.write(lead + b'pyvisa-sim' + end)
    print('pyvisa-sim')

def main():
    if sys.argv[1:]:
        # Never import the program's own ast.py.
        sys.path[:] = [p for p in sys.path if p not in ('', ROOT)]
        if sys.argv[1] == '--sim-add':
            return add_sim(sys.argv[2])
        if '--user-site' in sys.argv[2:]:  # system Python: packages from "pip install --user"
            import site
            site.addsitedir(site.getusersitepackages())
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
