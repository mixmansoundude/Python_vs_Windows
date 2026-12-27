"""streamlit_run (HP_STREAMLIT_RUN): how to start a Streamlit app, which no EXE and no plain Python start can show. README REQ-018.75.

streamlit_run.py <entry>. Exit 4: a Streamlit app, the steps are printed. 0: not one, nothing printed. 3: undecided.
Reads the program's text and starts nothing. Must parse on Python 3.7. Payload source; sync tested.
"""
import ast
import os
import re
import sys
import tokenize


def is_app(tree):
    names = [a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names]
    names += [n.module for n in tree.body if isinstance(n, ast.ImportFrom)]
    # A program that names streamlit.web or runs the command streamlit starts Streamlit itself, so a plain start is right for it.
    own = re.search(r"streamlit\.web|web\.(cli|bootstrap)|'streamlit(\.exe)?'\)?, .*'run'", ast.dump(tree))
    return 'streamlit' in names and not own


def main(entry):
    with tokenize.open(entry) as f:
        if not is_app(ast.parse(f.read())):
            return 0
    inside = os.path.relpath(sys.prefix) if os.path.normcase(sys.prefix).startswith(os.path.normcase(os.getcwd()) + os.sep) else ''
    lines = ['*** HINT: this is a Streamlit app, a web page that only Streamlit can start. ***',
             '*** Neither the .exe nor a plain start with Python shows the page. To open it: ***',
             '*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***',
             '*** 2. Paste this line into the window that opens, and press Enter: ***',
             '      "%s" -m streamlit run "%s"' % (sys.executable, entry),
             '*** 3. If it asks for an email address, just press Enter. The page then opens in your browser. ***',
             '*** To stop the app, close that window. ***']
    if inside:
        lines.append('*** Keep the folder %s, because the line uses it. ***' % inside)
    # The command type shows UTF-16 with its mark right in every console, so a path with an accent can be copied.
    sys.stdout.reconfigure(encoding='utf-16-le', errors='backslashreplace')
    print('\ufeff' + '\n'.join(lines))
    return 4


try:
    sys.exit(main(sys.argv[1]))
except Exception:
    sys.exit(3)
