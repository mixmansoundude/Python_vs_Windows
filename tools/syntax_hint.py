r"""syntax_hint (HP_SYNTAX_HINT): what to do about two pasted lines behind a syntax error. README REQ-021.18 and .19.

syntax_hint.py <entry>: prints the hint for a pasted pip command or a "C:\Users" string at the line Python stopped at,
and nothing for any other error. Runs none of the user's code and changes no file. Must parse on Python 3.7.
"""
import re
import sys
import tokenize
import warnings

PIP = r'(?i)[!%$>]*\s*((python|py)[\d.]*(\s+-[\d.]+)?\s+-m\s+)?pip[\d.]*\s+install\b'
# Python's message for a string, and for a bytes string such as b"C:\xampp".
ESCAPE = r'unicodeescape|invalid \\x escape'
# A string on one line, or a comment, which is skipped so that a quote in it opens nothing.
TEXT = r'''#.*|(?<!\w)([a-z]{0,2})("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''


def error(code):
    # The (line, message) Python stops at, (0, '') when it does not.
    try:
        compile(code, 'x', 'exec', dont_inherit=True)
    except SyntaxError as exc:
        return exc.lineno or 0, exc.msg
    return 0, ''


def raw(m):
    # The string with an r in front if Python cannot read it as it is; u and r do not go together.
    if m.group(2) and re.search(ESCAPE, error(m.group())[1]):
        return 'r' + re.sub('(?i)u', '', m.group(1)) + m.group(2)
    return m.group()


def hint(path):
    with open(path, 'rb') as f:
        no, msg = error(f.read())
    # The text and its lines as Python reads them: a coding line counts, and only CR and LF end a line.
    with tokenize.open(path) as f:
        lines = f.read().split('\n')
    if not 0 < no <= len(lines):
        return
    line = lines[no - 1]
    text = line.strip()
    pad = line[:len(line) - len(line.lstrip())]
    if re.match(PIP, text):
        yield 'HINT: line %d is a command for a notebook or a command window, not Python code.' % no
        yield 'It is not needed here: run_setup.bat installs the packages that your program imports.'
        # An indented line can be the only one in its block, so something has to stay there.
        yield 'Change line %d to this:' % no if pad else 'Delete line %d, or change it to this:' % no
        yield pad + ('pass  # ' if pad else '# ') + text,
        yield 'Do the same with any other line like it. If a package is missing after that, write its name'
        yield 'as it stands in that line into a file named requirements.txt, one name per line.'
    elif re.search(ESCAPE, msg):
        yield 'HINT: the text in quotes at line %d has a \\ in it, as Windows paths do. Python reads a \\' % no
        yield 'there as the start of a special character, such as \\n for a new line, and it cannot read this one.'
        lines[no - 1] = fixed = re.sub('(?i)' + TEXT, raw, line)
        after = error('\n'.join(lines))[0]
        if fixed != line and fixed.isascii() and (not after or after > no):
            yield 'Put the letter r in front of the opening quote. Line %d is then:' % no
            yield fixed,
        else:
            yield 'Put the letter r in front of the opening quote, for example r"C:\\Users\\me\\data.csv".'
        yield 'Do the same with any other line like it.'


if __name__ == '__main__':
    try:
        warnings.simplefilter('ignore')
        # A line of the program stands alone, so it can be copied.
        out = [x[0] if isinstance(x, tuple) else '*** %s ***' % x for x in hint(sys.argv[1])]
        if out:
            print('\n'.join([''] + out).encode('ascii', 'backslashreplace').decode('ascii'))
    except Exception:  # derived requirement: a hint that cannot be worked out never stops the run
        sys.exit(3)
