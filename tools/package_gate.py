"""HP_PACKAGE_GATE, REQ-021.8 to .12. See :package_gate in run_setup.bat. No 3.10+ syntax."""
import json
import os
import sys

# As HP_PIPREQS_IGNORE.
SKIP = {'venv', 'env', 'build', 'dist', 'tests', '__pycache__'}
HERE = 'It is there already.'
OTHER = 'A different file of that name is there, and setup does not replace it.'
seen = 0


def has_py(folder):
    # Too much to look through counts too.
    global seen
    for _, dirs, files in os.walk(folder):
        seen += len(dirs) + len(files) + 1
        if seen > 20000 or any(f.lower().endswith('.py') for f in files):
            return True
        dirs[:] = [d for d in dirs if d.lower() not in SKIP and d[0] not in '.~']
    return False


def others(above, top, name):
    out = []
    try:
        found = sorted(os.listdir(above))
    except OSError:
        return []
    for x in found:
        low = x.lower()
        full = os.path.join(above, x)
        if low in SKIP or x[0] in '.~' or low in (top.lower(), name.lower()):
            continue
        if has_py(full) if os.path.isdir(full) else low.endswith('.py'):
            out.append(x)
    return out[:4] + ['and %d more' % (len(out) - 4)] * (len(out) > 4)


def state(path, want, norm=bytes):
    if not os.path.lexists(path):
        return ''
    try:
        with open(path, 'rb') as f:
            return 'same' if norm(f.read()) == norm(want) else 'other'
    except OSError:
        return 'other'


def code(data):
    # Indentation counts; line ends, blank lines and comments do not.
    return [y for y in (x.split(b'#')[0].rstrip() for x in data.splitlines()) if y]


def say(text):
    print(text, flush=True)
    with open(sys.argv[4], 'a', encoding='ascii', errors='backslashreplace') as log:
        log.write(text + '\n')


def main():
    mode, facts, bat = sys.argv[1:4]
    with open(facts, encoding='ascii') as f:
        k = json.load(f)
    above, name, top = k['above'], k['name'], k['top']
    starter = os.path.join(above, name)
    copy = os.path.join(above, 'run_setup.bat')
    body = ''.join(x + '\r\n' for x in k['lines']).encode('ascii')
    with open(bat, 'rb') as f:
        setup = f.read()
    old = state(starter, body, code)
    old_bat = state(copy, setup)

    if mode in 'AS':
        # x: only a file made here is written or removed.
        made = []
        try:
            for path, data, was in [(starter, body, old), (copy, setup, old_bat)][:1 + (mode == 'A')]:
                if was == 'other':
                    raise OSError(0, 'a different %s is there' % os.path.basename(path))
                if not was:
                    with open(path, 'xb') as f:
                        made.append(path)
                        f.write(data)
        except OSError as exc:
            for x in made:
                os.remove(x)
            say('*** Could not write in %s (%s). Nothing was changed there. ***' % (above, exc.strerror))
            return 1
        say('*** Ready in %s: %s ***' % (above, name + (', run_setup.bat' if mode == 'A' else '')))
        return 0

    root = os.path.dirname(above) == above
    where = 'that new folder' if root else above
    steps = []
    for x in k['fix']:
        s = x[1][:-3] if x[0] == 'file' else x[1]
        why = (('', 'Accented letters can break later steps like the EXE build.') if s.isidentifier() and not s.isascii()
               else (' A name that Python can import', 'holds only letters, digits and underscores.'))
        steps.append(['Rename the %s "%s" to "%s".' % tuple(x) + why[0], why[1]])
    if root:
        steps.append(['Move the "%s" folder into a new folder. Setup should not run in' % top,
                      'the top folder of a drive.'])
    plain = not steps
    steps.append(['A small starter file, %s,' % (name + ' in that new folder' if root else starter),
                  'with these lines:'] + ['    ' + x for x in k['lines']])
    if old:
        steps[-1] += [HERE if old == 'same' else OTHER]
    steps.append(['A copy of run_setup.bat next to it, in %s' % where])
    if old_bat:
        steps[-1] += [HERE if old_bat == 'same' else 'A different one is there. Replace it only if this one is newer.']
    steps.append(['Setup run from there: run_setup.bat %s' % name])
    out = ['  %s is part of the "%s" package. Line %d is:' % (k['file'], k['folder'], k['line']),
           '      ' + k['text'],
           '  The dot means "from my own package", and Python can only follow it',
           '  when the program is started from the folder ABOVE "%s".' % top, '', 'What it needs:']
    for n, s in enumerate(steps, 1):
        out += ['  %d. %s' % (n, s[0])] + ['     ' + x for x in s[1:]]
    out += ['', 'Why a starter file? "python -m %s" also works once the packages it' % k['module'],
            "needs are installed, but you'd have to type it in the right folder each",
            "time, and an EXE can't be built from it. The starter file stays for later",
            'runs and for the EXE.', '',
            'Good to know: setup in %s puts its log, Python' % where,
            'environment and EXE there, writes or updates requirements.txt, and reads',
            'the .py files in and under that folder to decide which packages to install.']
    more = [] if root else others(above, top, name)
    if more:
        out += ['  It also holds: ' + ', '.join(more), '  Setup may install packages for those too.']
    lists = [x for x in [os.path.join(d, y) for d in (above, os.path.dirname(bat), os.path.dirname(above))
                         for y in ('requirements.txt', 'pyproject.toml')] if os.path.isfile(x)]
    if lists and os.path.dirname(lists[0]) != above:
        out += ['  It does not read ' + lists[0],
                '  To use its list, copy it there before setup runs.']
    if k['inline']:
        out += ['  It does not read the # /// script list in ' + k['file'],
                '  To use that list, copy it into %s before setup runs.' % name]
    say('\n'.join(out))
    return 5 if old == 'other' or not plain else 4 if old_bat == 'other' else 0


sys.stdout.reconfigure(errors='backslashreplace')
sys.exit(main())
