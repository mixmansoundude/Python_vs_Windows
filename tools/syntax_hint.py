r"""syntax_hint (HP_SYNTAX_HINT): what to do about two pasted lines behind a syntax error. README REQ-021.18 and .19.

syntax_hint.py <entry>: prints the hint for a pasted pip command or a "C:\Users" string at the line Python stopped at,
and nothing for any other error. Runs none of the user's code and changes no file. Must parse on Python 3.7.
"""
import io
import re
import sys
import tokenize
import warnings

PIP = r'(?i)[!%$>]*\s*((python|py)[\d.]*(\s+-[\d.]+)?\s+-m\s+)?pip[\d.]*\s+install\b'
# Python's message for a string, and for a bytes string such as b"C:\xampp".
ESCAPE = r'unicodeescape|invalid \\x escape'
# A string on one line, in three quotes or in one, or a comment, which is skipped so that a quote in it opens nothing.
TRIPLE = r'"""(?:\\.|[^\\])*?"""|' + r"'''(?:\\.|[^\\])*?'''"
SINGLE = r'"(?:\\.|[^"\\])*"|' + r"'(?:\\.|[^'\\])*'"
TEXT = r'#.*|(?<!\w)([a-z]{0,2})(' + TRIPLE + '|' + SINGLE + ')'
# A string that starts like C:\name, or like C:\a\ with a folder of one letter. n, r and t are left out there: text such as
# "A:\n\n" ends lines with them.
DRIVE = r'''["']{1,3}[A-Za-z]:\\(?:[^\\"']{2}|[^\\"'nrt]\\)'''


def error(code):
    # The (line, message) Python stops at, (0, '') when it does not.
    try:
        compile(code, 'x', 'exec', dont_inherit=True)
    except SyntaxError as exc:
        return exc.lineno or 0, exc.msg
    return 0, ''


def raw(m):
    # The string with an r in front if Python cannot read it as it is, or if it is a path such as "C:\temp\new",
    # which Python reads with a tab and a new line in it. u and r do not go together.
    start, quoted = m.group(1), m.group(2)
    if quoted and 'r' not in start.lower() and (re.match(DRIVE, quoted) or re.search(ESCAPE, error(m.group())[1])):
        return 'r' + re.sub('(?i)u', '', start) + quoted
    return m.group()


def indent(line):
    return line[:len(line) - len(line.lstrip())]


def deeper(above, below):
    # The indentation of a block under the statement that ends the lines above, which can run over several.
    # The first line of code below shows the indentation the file uses, when it is in that block.
    pad, first = '', True
    for t in tokenize.generate_tokens(io.StringIO('\n'.join(above) + '\n').readline):
        if t.type == tokenize.NEWLINE:
            first = True
        elif first and t.type not in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            pad, first = indent(t.line), False
    lower = indent(([x for x in below if x.strip() and not x.lstrip().startswith('#')] or [''])[0])
    return lower if lower != pad and lower.startswith(pad) else pad + '    '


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
    pad = indent(line)
    if re.match(PIP, text):
        end = no
        # A \ at the end of a line carries the command on to the next one.
        while end < len(lines) and lines[end - 1].rstrip().endswith('\\') and lines[end].strip():
            end += 1
        command = ' '.join(x.strip().rstrip('\\').strip() for x in lines[no - 1:end])
        many = end > no
        where = 'lines %d to %d' % (no, end) if many else 'line %d' % no
        yield 'HINT: %s %s a command for a notebook or a command window, not Python code.' % (where, 'are' if many else 'is')
        yield 'It is not needed here: run_setup.bat installs the packages that your program imports.'
        # A comment is enough, except where a block needs a line of its own. An indented line can be that line.
        if re.match('unexpected indent|unindent|inconsistent', msg):
            pad = ''
        elif msg.startswith('expected an indented block'):
            pad = deeper(lines[:no - 1], lines[end:])
        if pad:
            yield 'Change %s to this%s:' % (where, ' one line' if many else '')
        else:
            yield 'Delete %s, or change %s:' % (where, 'them to this one line' if many else 'it to this')
        yield pad + ('pass  # ' if pad else '# ') + command,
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
