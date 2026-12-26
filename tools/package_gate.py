"""package_gate (HP_PACKAGE_GATE) -- REQ-021.8 to REQ-021.12: the screen for an entry file that belongs to a package.

package_gate.py show|A|S <facts> <run_setup.bat> <setup log>; <facts> comes from preflight_check.py --package.
show prints why the program cannot start here and the steps that start it (:package_gate prints the heading and the
choices). Exit 0: offer A, S and N. 4: S and N. 5: no question, the steps are the user's.
S writes the starter file, A also copies run_setup.bat next to it. Exit 0: done. 1: not done, nothing left behind.
3: internal error. No 3.10+ syntax. Payload source; sync tested.
"""
import filecmp
import json
import os
import shutil
import sys

# Left out by the import scan too (HP_PIPREQS_IGNORE).
SKIP = {'venv', 'env', 'build', 'dist', 'tests', '__pycache__'}
HERE = 'It is there already.'
OTHER = 'A different file of that name is there, and setup does not replace it.'
seen = 0


def has_py(folder):
    # True also when there is too much to look through.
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
    there = ''
    if os.path.lexists(starter):
        with open(starter, 'rb') as f:
            there = 'same' if f.read().split() == body.split() else 'other'
    bat_there = os.path.lexists(copy)
    bat_other = bat_there and not filecmp.cmp(bat, copy, shallow=False)

    if mode in 'AS':
        made = []
        try:
            if not there:
                with open(starter, 'xb') as f:
                    made.append(starter)
                    f.write(body)
            if mode == 'A' and not bat_there:
                made.append(copy)
                shutil.copyfile(bat, copy)
        except OSError as exc:
            for x in filter(os.path.exists, made):
                os.remove(x)
            say('*** Could not write in %s (%s). Nothing was changed there. ***' % (above, exc.strerror))
            return 1
        say('*** Ready in %s: %s ***' % (above, name + (', run_setup.bat' if mode == 'A' else '')))
        return 0

    root = os.path.dirname(above) == above
    where = 'that new folder' if root else above
    steps = [['Rename the %s "%s" to "%s". A name that Python can import' % tuple(x),
              'holds only letters, digits and underscores.'] for x in k['fix']]
    if root:
        steps.append(['Move the "%s" folder into a new folder. Setup should not run in' % top,
                      'the top folder of a drive.'])
    plain = not steps
    steps.append(['A small starter file, %s,' % (name + ' in that new folder' if root else starter),
                  'with these lines:'] + ['    ' + x for x in k['lines']])
    if there:
        steps[-1] += [OTHER if there == 'other' else HERE]
    steps.append(['A copy of run_setup.bat next to it, in %s' % where])
    if bat_there:
        steps[-1] += ['A different one is there. Replace it only if this one is newer.' if bat_other else HERE]
    steps.append(['Setup run from there: run_setup.bat %s' % name])
    out = ['  %s is part of the "%s" package. Line %d is:' % (k['file'], k['folder'], k['line']),
           '      ' + k['text'],
           '  The dot means "from my own package", and Python can only follow it',
           '  when the program is started from the folder ABOVE "%s".' % top, '', 'What it needs:']
    for n, s in enumerate(steps, 1):
        out += ['  %d. %s' % (n, s[0])] + ['     ' + x for x in s[1:]]
    out += ['', 'Why a starter file? "python -m %s" also works once the packages it' % k['module'],
            "needs are installed, but you'd have to type it in the right folder each",
            "time, and an EXE can't be built from it. The starter file stays, so you",
            'can use it again and build an EXE from it.', '',
            'Good to know: setup in %s puts its log, Python' % where,
            'environment and EXE there, and reads the .py files in and under that',
            'folder to decide which packages to install.']
    more = [] if root else others(above, top, name)
    if more:
        out += ['  It also holds: ' + ', '.join(more), '  Setup may install packages for those too.']
    lists = [[x for x in (os.path.join(d, y) for y in ('requirements.txt', 'pyproject.toml')) if os.path.isfile(x)]
             for d in (above, os.path.dirname(bat), os.path.dirname(above))]
    if not lists[0] and lists[1] + lists[2]:
        out += ['  It does not read ' + (lists[1] + lists[2])[0],
                '  To use the packages listed in it, copy it there before setup runs.']
    say('\n'.join(out))
    return 5 if there == 'other' or not plain else 4 if bat_other else 0


try:
    sys.stdout.reconfigure(errors='backslashreplace')
    sys.exit(main())
except SystemExit:
    raise
except Exception:
    sys.exit(3)
