"""scan_package_names (HP_SCAN_PACKAGE_NAMES): README REQ-005.15 and .16.

pipreqs and autopep723 write a name they do not know as it is imported: docx, where the package is python-docx. This puts
the package in its place in a scan result, never in a file the user wrote, and prints "import package" for each package that
requirements.txt does not name yet. The names are the table of tools/runtime_module_scan.py. The version goes with the wrong
name. A module the program's own folders or the standard library have keeps its name, as in autopep_merge.py.

Usage: scan_package_names.py <scan file> <runtime_module_scan.py> <requirements.txt>. Always exits 0.
"""
import importlib.util
import os
import re
import runpy
import sys

# 'docx~=0.2.4' (requirements.auto.txt) or '#     "docx",' (autopep723)
LINE = re.compile(r'(#\s+")?([A-Za-z_][A-Za-z0-9_]*)(?![A-Za-z0-9_.-])[^"]*("?,?)\s*\Z')
NOT_OWN = ("venv", "env", "site-packages", "build", "dist", "__pycache__", "tests")


def _read(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8-sig", "replace").splitlines()
    except OSError:
        return []


def _norm(line):
    m = re.match(r"\s*([A-Za-z0-9._-]*)", line)
    return re.sub(r"[-_.]+", "-", m.group(1)).lower()


def _is_env(path):  # a virtual or conda environment under any name, as in pipreqs_precheck.py
    return os.path.isfile(os.path.join(path, "pyvenv.cfg")) or os.path.isdir(os.path.join(path, "conda-meta"))


def _is_own_or_stdlib(name):
    for top, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in NOT_OWN and d[0] not in "~." and not _is_env(os.path.join(top, d))]
        if name.lower() in [d.lower() for d in dirs] or name.lower() + ".py" in [f.lower() for f in files]:
            return True
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return True
    if spec is None or spec.origin in (None, "namespace"):  # a folder without __init__.py that the walk left out
        return False
    return not re.search("(site|dist)-packages", spec.origin)


def rename(lines, table):
    """(the new lines, [(import name, package)])"""
    out, done = [], []
    for line in lines:
        m = LINE.match(line)
        package = table.get(m.group(2)) if m else None
        if package and not _is_own_or_stdlib(m.group(2)):
            new = (m.group(1) or "") + package + m.group(3)
            if new in out:
                continue
            done.append((m.group(2), package))
            line = new
        out.append(line)
    return out, done


def main(argv):
    try:
        scan, table, requirements = argv[1:4]
        lines, done = rename(_read(scan), runpy.run_path(table)["_PIP"])
        if done:
            with open("~scan_package_names.tmp", "wb") as f:  # whole or not at all: this list is what gets installed
                f.write("".join(x + "\n" for x in lines).encode("utf-8"))
            os.replace("~scan_package_names.tmp", scan)
        listed = set(map(_norm, _read(requirements)))
        for name, package in done:
            if _norm(package) not in listed:
                print(name, package)
    except Exception as exc:  # derived requirement: the scan stays as it was, and the setup goes on
        print("scan_package_names: %s" % type(exc).__name__, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
