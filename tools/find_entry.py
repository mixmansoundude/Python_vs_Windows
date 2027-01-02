"""find_entry (REQ-002) -- deterministic entry-point selector.

Run from the application directory; prints the chosen entry script (one line) to
stdout and diagnostic [BOOT] lines to stderr. The selection order is README REQ-002
(REQ-002.10 to REQ-002.12, .27, .28, .33).

Canonical source of the HP_FIND_ENTRY payload in run_setup.bat; after editing run
`python tools/sync_payload.py HP_FIND_ENTRY tools/find_entry.py`.
"""
import ast
import os
import sys

PREFERRED = ("main.py", "app.py", "run.py", "cli.py")


def is_py(name):
    lower = name.lower()
    # "._": macOS AppleDouble files ("._main.py") left in a zip made on a Mac.
    return (
        lower.endswith(".py")
        and not lower.startswith("~")
        and not lower.startswith("._")
        and os.path.isfile(name)
    )


def _is_main_guard(test):
    """True if an If test is `__name__ == "__main__"` (either operand order)."""
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return False
    if not isinstance(test.ops[0], ast.Eq):
        return False
    names = set()
    consts = set()
    for side in (test.left, test.comparators[0]):
        if isinstance(side, ast.Name):
            names.add(side.id)
        elif isinstance(side, ast.Constant):
            consts.add(side.value)
        elif type(side).__name__ == "Str":  # 3.7
            consts.add(side.s)
    return "__name__" in names and "__main__" in consts


def _is_substantive(stmt):
    """A statement that does real work (not pass / docstring / bare ...)."""
    if isinstance(stmt, ast.Pass):
        return False
    if isinstance(stmt, ast.Expr) and type(stmt.value).__name__ in ("Constant", "Str", "Ellipsis", "Num", "Bytes", "NameConstant"):
        return False
    return True


def _parse(path):
    try:
        with open(path, "rb") as handle:
            src = handle.read()
        try:
            return ast.parse(src)  # bytes: honours a BOM and a coding cookie
        except Exception:
            return ast.parse(src.decode("utf-8-sig", "ignore"))
    except Exception:
        # Unparseable source is a poor entry candidate; do not resurrect the old
        # substring heuristic (which mis-fired on "__main__" in strings/comments).
        return None


def _roots(path):
    """Top-level names the file imports, anywhere in it."""
    roots = set()
    for node in ast.walk(_parse(path) or ast.Pass()):
        if isinstance(node, ast.Import):
            roots.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            roots.add((node.module or "").split(".")[0])
    return roots


def is_test_module(path):
    """REQ-002.27: test_X.py or X_test.py that imports unittest or pytest (a lab script
    named test_scope.py is a program, so the name alone is not enough)."""
    lower = path.lower()
    if not (lower.startswith("test_") or lower.endswith("_test.py")):
        return False
    return bool(_roots(path) & {"unittest", "pytest"})


def has_main(path):
    """True if the file has an `if __name__ == "__main__":` guard that does real work.

    A guard whose body is exclusively pass/comments/docstring/`...` does not count
    (it self-identifies the module as non-runnable), so a sibling real entry wins.
    """
    tree = _parse(path)
    if tree is None:
        return False
    # Only a module-level guard marks a runnable script; a guard nested inside a
    # function or class (e.g. a helper's `def run(): ... if __name__ == ...`) is not.
    for node in tree.body:
        if isinstance(node, ast.If) and _is_main_guard(node.test):
            if any(_is_substantive(stmt) for stmt in node.body):
                return True
    return False


def emit(path):
    print(os.path.normpath(path))


# Exit codes: 0 = a clear, unambiguous pick was emitted; AMBIGUOUS_RC (3) = the
# alphabetical fallback was used (multiple files, no clear winner) -- run_setup.bat
# reads this to decide whether to offer the interactive picker. stdout always holds
# the chosen entry regardless, so non-interactive callers are unaffected by the code.
AMBIGUOUS_RC = 3


def main():
    files = [name for name in os.listdir(".") if is_py(name)]

    if len(files) > 1:
        sys.stderr.write("[BOOT] REQ-002: Multiple scripts found: %r\n" % sorted(files))

    for candidate in PREFERRED:
        if candidate in files:
            if len(files) > 1:
                sys.stderr.write(
                    "[BOOT] REQ-002: Priority Logic Triggered: Found %r. "
                    "Selecting %r (REQ-002: Priority name match).\n"
                    % (sorted(files), candidate)
                )
            emit(candidate)
            return 0

    if len(files) == 1:
        emit(files[0])
        return 0

    # REQ-002.27/.28: test modules take no part below unless nothing else exists.
    tests_out = [name for name in files if not is_test_module(name)]
    base = tests_out or files
    candidates = [name for name in base if has_main(name)]
    if len(candidates) == 1:
        emit(candidates[0])
        return 0

    # Fallback (REQ-002.12): prefer files with a guard, else any file; exits
    # AMBIGUOUS_RC so the batch may offer the picker before this default.
    pool = candidates if candidates else base
    # REQ-002.33: skip a helper another candidate imports (countries.py beside excel_files.py).
    used = set()
    for name in tests_out:
        used |= _roots(name) - {name[:-3]}
    kept = [n for n in pool if n[:-3] not in used]
    for n in sorted(set(pool) - set(kept)) if kept else ():
        sys.stderr.write("[BOOT] REQ-002: skipping %r for the default: another file here imports it.\n" % n)
    pool = kept or pool
    if pool:
        choice = sorted(pool)[0]
        sys.stderr.write(
            "[BOOT] REQ-002: No clear entry found; selecting %r (alphabetical fallback).\n"
            % choice
        )
        emit(choice)
        return AMBIGUOUS_RC

    # No .py files at all -- the bootstrapper handles no-python-files separately.
    return 0


if __name__ == "__main__":
    sys.exit(main())
