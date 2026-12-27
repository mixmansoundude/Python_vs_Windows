"""python_switch (HP_PYTHON_SWITCH): change runtime.txt to the Python that a hint named, if the user says so. README REQ-018.59 to .65.

python_switch.py check <hint file>       prints the version (exit 0), or why there is nothing to ask: tried, same or nothing (exit 5)
python_switch.py show <version> <log>    prints the old and the new runtime.txt and the two steps, also to the setup log
python_switch.py S|A <version> <log>     writes runtime.txt. A also writes ~python_switch.txt, the versions used since the user's start,
                                         which the new start of run_setup.bat reads and deletes. Exit 1: nothing was changed
Runs in the program's folder with HP_PYSW_TRIED from the batch file. Must parse on Python 3.7. Payload source; sync tested.
"""
import os
import re
import sys

FILE = 'runtime.txt'
WRITTEN = '~runtime_writeback.txt'
USED = '~python_switch.txt'
NEW = '~runtime_new.txt'
TRIED = os.environ.get('HP_PYSW_TRIED', '').split()


def lines(path):
    # Printable ASCII only: the text goes to the console and to the log.
    try:
        with open(path, 'rb') as f:
            text = f.read().decode('ascii', 'replace')
    except OSError:
        return []
    return [re.sub('[^ -~]', '?', x).strip() for x in text.splitlines() if x.strip()]


def check(hint):
    with open(hint, 'rb') as f:
        m = re.search(r'(?m)^\*\*\* Put (python-3\.\d+) in the file runtime\.txt', f.read().decode('ascii', 'replace'))
    if not m:
        return 5
    new = m.group(1)
    # The number that tools/detect_python.py takes from the file.
    now = re.search(r'\d+(\.\d+)?', ' '.join(lines(FILE)))
    why = 'same' if now and 'python-' + now.group() == new else 'tried' if new in TRIED else ''
    print(why or new)
    return 5 if why else 0


def show(new, log):
    now = lines(FILE)
    if now and now == lines(WRITTEN):
        now[0] += '  (setup wrote this line itself)'
    # The console gets a short form, the log the whole old content, because the file is about to be replaced.
    short = [x[:70] for x in now[:4]] if len(now) < 5 else [x[:70] for x in now[:3]] + ['and %d more lines' % (len(now) - 3)]
    print(screen(new, short))
    with open(log, 'a', encoding='ascii') as f:
        f.write(screen(new, now) + '\n')


def screen(new, now):
    out = ['', '*** Running it again without a change would give the same error. ***', '', 'What it needs:',
           '  1. Another Python version in %s:' % os.path.abspath(FILE),
           '       now:  ' + '\n             '.join(now or ['there is no such file']),
           '       new:  ' + new,
           '  2. Setup run again. It sets up Python %s for your program, installs the packages again' % new[7:],
           '     and builds the EXE again, so it needs the internet.']
    return '\n'.join(out).encode('ascii', 'backslashreplace').decode('ascii')


def write(new, again):
    try:
        if again:
            with open(USED, 'w', encoding='ascii') as f:
                f.write(' '.join(TRIED + [x for x in ('python-3.%d' % sys.version_info[1], new) if x not in TRIED]) + '\n')
        # Written next to it and swapped in, so a full disk or a locked file leaves the old runtime.txt whole.
        with open(NEW, 'wb') as f:
            f.write((new + '\r\n').encode('ascii'))
        os.replace(NEW, FILE)
    except OSError:
        drop(USED)
        drop(NEW)
        return 1
    # The line is the user's choice now, so a later run under conda must not drop it as one that setup wrote. That run compares the
    # two files, so a record that cannot be deleted here does no harm.
    drop(WRITTEN)
    return 0


def drop(path):
    try:
        os.remove(path)
    except OSError:
        pass


try:
    mode, what = sys.argv[1:3]
    if mode == 'check':
        sys.exit(check(what))
    sys.exit(show(what, sys.argv[3]) if mode == 'show' else write(what, mode == 'A'))
except Exception:
    sys.exit(3)
