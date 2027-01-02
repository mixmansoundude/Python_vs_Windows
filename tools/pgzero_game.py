"""pgzero_game (HP_PGZERO_GAME): what a Pygame Zero game needs so that an EXE or a plain start with Python can run it. README REQ-018.85, REQ-007.30.

pgzero_game.py <entry>. Exit 2: such a game, the lines to add are printed. 0: not one, nothing printed. 3: undecided.
pgzero_game.py <entry> --build. For a game that imports pgzrun, the options that put its files into the EXE, one line each: P for PyInstaller,
N for Nuitka. A third line, F, has the folders among them. Nothing for another program.
Pygame Zero games are started with "pgzrun game.py", which puts names like Actor and screen into the program and calls its draw and
update. Its own documents name the two lines that do the same from inside the file. Reads the program's text and starts nothing.
Must parse on Python 3.7. Payload source; sync tested.
"""
import ast
import os
import re
import symtable
import sys
import tokenize

GIVEN = {'Actor', 'animate', 'clock', 'images', 'keyboard', 'music', 'screen', 'sounds', 'tone'}
# The folders Pygame Zero loads from, next to the game.
FOLDERS = 'images', 'sounds', 'music', 'fonts'


def runner(tree):
    # How the program can call pgzrun's go, from its imports: "pgzrun.go", or another name after "as".
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == 'pgzrun':
                    yield (a.asname or a.name) + '.go'
        elif isinstance(n, ast.ImportFrom) and n.module == 'pgzrun':
            for a in n.names:
                if a.name in ('go', '*'):
                    yield a.asname or 'go'


def scopes(table):
    yield table
    for t in table.get_children():
        yield from scopes(t)


def missing(text, tree):
    # The lines that are not in the program, or nothing when it is no Pygame Zero game.
    nodes = list(ast.walk(tree))
    go = list(runner(tree))
    if go:
        called = {n.func.id if isinstance(n.func, ast.Name) else '%s.%s' % (getattr(n.func.value, 'id', ''), n.func.attr)
                  for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))}
        return [] if called & set(go) else [go[0] + '()']
    if any(isinstance(n, ast.ImportFrom) and n.names[0].name == '*' for n in nodes):
        return []
    own, used = set(), set()
    for table in scopes(symtable.symtable(text, 'game', 'exec')):
        for s in table.get_symbols():
            if table.get_type() == 'module' or s.is_global():
                if s.is_assigned() or s.is_imported():
                    own.add(s.get_name())
                if s.is_referenced():
                    used.add(s.get_name())
    started = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)} & {'draw', 'update'}
    return ['import pgzrun', 'pgzrun.go()'] if used & GIVEN - own and started else []


def advice(entry, text, tree):
    lines = missing(text, tree)
    if not lines:
        return []
    name = os.path.basename(entry)
    out = ['*** HINT: this is a Pygame Zero game, and %s needs %s to start here. ***' % (
        name, 'two more lines' if len(lines) == 2 else 'one more line'),
        '*** The command pgzrun does not need them. An EXE and a plain start with Python do. ***',
        '*** Open %s in the editor you wrote it with, or in Notepad. ***' % name]
    # Python reads the line that names the file's encoding only as line 1, or as line 2 below an empty line or a comment (PEP 263).
    coding = 0
    for number, line in enumerate(text.split('\n')[:2], 1):
        if re.match(r'[ \t\f]*#.*?coding[:=][ \t]*[-\w.]', line):
            coding = number
        if coding or not re.match(r'[ \t\f]*(?:#|$)', line):
            break
    # Python wants "from __future__ import" before every other import.
    future = max([getattr(n, 'end_lineno', n.lineno) for n in tree.body if isinstance(n, ast.ImportFrom) and n.module == '__future__'] or [0])
    top = 'at the very top'
    if future:
        top = 'right below line %d, the line with "from __future__ import"' % future
    elif coding:
        top = 'right below line %d, the line with "coding"' % coding
    for line in lines:
        out += ['*** Put this line %s: ***' % (top if line[:6] == 'import' else 'at the very end'), '      ' + line]
    return out + ['*** Save the file and run this batch again. ***']


def build(tree):
    # In the EXE pgzero looks for its icon and the game's files in the unpack folder. An empty folder would make PyInstaller stop.
    if not list(runner(tree)):
        return []
    has = [d for d in FOLDERS if any(names for _, _, names in os.walk(d))]
    return [' '.join(['P', '--collect-data=pgzero'] + ['--add-data=%s%s%s' % (d, os.pathsep, d) for d in has]),
            ' '.join(['N', '--include-package-data=pgzero'] + ['--include-data-dir=%s=%s' % (d, d) for d in has])] + (
                ['F ' + ' '.join(has)] if has else [])


def main(entry, mode=''):
    with tokenize.open(entry) as f:
        text = f.read()
    tree = ast.parse(text)
    if mode:
        print('\n'.join(build(tree)))
        return 0
    out = advice(entry, text, tree)
    if not out:
        return 0
    # The command type shows UTF-16 with its mark right in every console, so a name with an accent stays as it is.
    sys.stdout.reconfigure(encoding='utf-16-le', errors='backslashreplace')
    print('\ufeff' + '\n'.join(out))
    return 2


if __name__ == '__main__':
    try:
        sys.exit(main(*sys.argv[1:3]))
    except Exception:
        sys.exit(3)
