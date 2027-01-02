"""syntax_age (HP_SYNTAX_AGE): after a syntax error, is the code only too new or too old for this Python? README REQ-021.15, .16.

syntax_age.py <entry> <provider>. Exit 2: this Python is too old for the code, the report replaces the syntax error panel.
4: Python 2 code, the lines follow the panel. 0: neither, nothing printed. 3: could not decide.
Reads the line Python stopped at, runs nothing. Must parse on Python 3.7. pin() is the one of tools/old_python.py.
"""
import os
import re
import sys

ME = sys.version_info[1]
NEW = ((14, r'''(?i).*\b(t|tr|rt)["']''', 'a t-string'),
       (12, r'type\s+\w+(\[.*\])?\s*=[^=]', 'a type statement'),
       (12, r'(async\s+)?def\s+\w+\[|class\s+\w+\[', 'type parameters in square brackets'),
       (12, r'''.*\b[fF](["'])((?!\1)[^{}])*\{((?!\1)[^{}])*\1((?!\1)[^{}])*\1((?!\1)[^{}])*\}''', 'the same quotes inside an f-string'),
       (12, r'''.*\b[fF](["'])(?:\{\{|\}\}|\{[^{}\\]*\}|\\.|(?!\1)[^{}\\])*\{(?!\{)[^{}]*\\''', 'a backslash inside an f-string\'s braces'),
       (11, r'except\s*\*', 'except*'),
       (10, r'(match|case)\s.+:\s*(#.*)?$', 'a match statement'),
       (8, r'.*[(\s]\w+\s*:=', 'the := operator'),
       (8, r'(.*(def\s+\w+\s*\(|lambda\b).*)?/\s*([,):]|$)', 'the / that ends positional-only parameters'))
PY2 = ((r'print\s+[^(=\s]', 'print "hello"', 'print("hello")'),
       (r'except\s+[^:]+,\s*\w+\s*:', 'except ValueError, e:', 'except ValueError as e:'),
       (r'raise\s+[\w.]+\s*,', 'raise ValueError, "text"', 'raise ValueError("text")'),
       (r'exec\s+["\'\w]', 'exec "code"', 'exec("code")'))


def newer(line):
    # Version and name of the new syntax in a line, 0 for none. A comment says nothing about it, and of the text in quotes
    # only the f-string rows need it.
    quoted = r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''
    code = re.sub(quoted + '|#.*', r'\1', line)
    bare = re.sub(quoted, lambda m: m.group()[0] * 2, code)
    for need, new, name in NEW:
        if re.match(new, code if 'f-string' in name else bare):
            return need, name
    return 0, ''


def pin(minor, mode):
    return ('Put python-3.%d in the file runtime.txt in the folder of your program, as its only line, and run this batch '
            'again.' % minor + ('' if mode in ('uv', 'conda', 'embed') else ' Connect to the internet first.'))


def say(*lines):
    for x in lines:
        print(('*** %s ***' % x).encode('ascii', 'backslashreplace').decode('ascii'))


def main(entry, mode):
    with open(entry, 'rb') as f:
        data = f.read()
    try:
        compile(data, entry, 'exec', dont_inherit=True)
        return 0
    except SyntaxError as exc:
        no = exc.lineno or 1
    # Only a line break ends a line for Python: splitlines() also ends one at a form feed and a few other characters.
    text = data.decode('utf-8', 'replace').replace('\r\n', '\n').replace('\r', '\n')
    line = (text.split('\n') + [''] * no)[no - 1].strip()
    for bad, a, b in PY2:
        if re.match(bad, line):
            say('HINT: this looks like Python 2 code, and run_setup.bat runs programs with Python 3.',
                'Look for a version of the program for Python 3.',
                'You can change a small program yourself: %s is %s in Python 3.' % (a, b))
            return 4
    need, name = newer(line)
    if need > ME:
        say('[ERROR] REQ-021: Your program needs Python 3.%d or newer, and this run uses Python 3.%d.' % (need, ME),
            'File: "%s", line %d has %s, which came with Python 3.%d.' % (os.path.basename(entry), no, name, need),
            'That is not a mistake in your program. This Python is too old to read it.',
            pin(need, mode))
        return 2
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(*sys.argv[1:3]))
    except Exception:  # derived requirement: a hint that cannot be worked out never stops the run
        sys.exit(3)
