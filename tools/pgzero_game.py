"""pgzero_game (HP_PGZERO_GAME): the lines a Pygame Zero game needs so that an EXE or a plain start with Python can run it. README REQ-018.85.

pgzero_game.py <entry>. Exit 2: such a game, the lines to add are printed. 0: not one, nothing printed. 3: undecided.
Pygame Zero games are started with "pgzrun game.py", which puts names like Actor and screen into the program and calls its draw and
update. Its own documents name the two lines that do the same from inside the file. Reads the program's text and starts nothing.
Must parse on Python 3.7. Payload source; sync tested.
"""
import ast
import os
import sys
import tokenize

GIVEN = {'Actor', 'animate', 'clock', 'images', 'keyboard', 'music', 'screen', 'sounds', 'tone'}


def missing(tree):
    # The lines that are not in the program, or nothing when it is no Pygame Zero game.
    nodes = list(ast.walk(tree))
    imports = {a.name for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    if 'pgzrun' in imports:
        return [] if any(isinstance(n, ast.Attribute) and n.attr == 'go' for n in nodes) else ['pgzrun.go()']
    names = [n for n in nodes if isinstance(n, ast.Name)]
    own = {n.id for n in names if not isinstance(n.ctx, ast.Load)} | {n.arg for n in nodes if isinstance(n, ast.arg)}
    own |= {a.asname or a.name for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    own |= {n.name for n in nodes if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    given = {n.id for n in names} & GIVEN - own
    called = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)} & {'draw', 'update'}
    return ['import pgzrun', 'pgzrun.go()'] if given and called and '*' not in imports else []


def main(entry):
    with tokenize.open(entry) as f:
        lines = missing(ast.parse(f.read()))
    if not lines:
        return 0
    name = os.path.basename(entry)
    out = ['*** HINT: this is a Pygame Zero game, and %s needs %s to start here. ***' % (
        name, 'two more lines' if len(lines) == 2 else 'one more line'),
        '*** The command pgzrun does not need them. An EXE and a plain start with Python do. ***',
        '*** Open %s in the editor you wrote it with, or in Notepad. ***' % name]
    for line in lines:
        out += ['*** Put this line at the very %s: ***' % ('top' if line[0] == 'i' else 'end'), '      ' + line]
    out.append('*** Save the file and run this batch again. ***')
    # The command type shows UTF-16 with its mark right in every console, so a name with an accent stays as it is.
    sys.stdout.reconfigure(encoding='utf-16-le', errors='backslashreplace')
    print('\ufeff' + '\n'.join(out))
    return 2


try:
    sys.exit(main(sys.argv[1]))
except Exception:
    sys.exit(3)
