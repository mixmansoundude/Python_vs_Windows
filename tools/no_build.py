"""no_build (HP_NO_BUILD): a package that uv could not install has no ready-made build for this Python, but one for an older Python.
README REQ-018.80 to .83.

no_build.py <entry> <provider> <error output of the run, or - before the run> <uv.exe>. Runs in the program's folder. Exit 2: printed, 0: nothing to say,
3: undecided. Reads ~uv_install.txt, what uv said when it installed requirements.txt, and asks uv itself which Python has a build
(uv pip compile installs nothing). Loads ~old_python.py for the wording and the oldest Python the program's own code can use.
Payload source; sync tested.
"""
import importlib.metadata
import re
import runpy
import subprocess
import sys
import time

ME = sys.version_info[1]
# "Failed to build `pygame==2.6.1`", or for a package that comes with no source "we only found wheels for `tensorflow`".
FAILED = re.compile(r'Failed to (?:download and )?build `([\w.-]+)|only found wheels for `([\w.-]+)`')
END = time.time() + 60
# Modules of Python itself that came after 3.13. ~old_python.py has no room for them.
LATER = {'annotationlib': 14, 'compression': 14, 'concurrent.interpreters': 14, 'pathlib.types': 14, 'string.templatelib': 14, 'profiling': 15}


def text(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8', 'replace')


def installed(name):
    try:
        return bool(importlib.metadata.version(name))
    except importlib.metadata.PackageNotFoundError:
        return False


def fits(uv, name, minor):
    # Would requirements.txt install on Python 3.<minor> with a ready-made build of this package? A line like "pygame; python_version >= '3.14'"
    # can leave the package out there, so look for it in the answer.
    done = subprocess.run(
        [uv, 'pip', 'compile', '-q', '--no-header', '--no-annotate', '--python', sys.executable, '--python-version', '3.%d' % minor, '--only-binary', name,
         'requirements.txt'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        timeout=max(1, END - time.time()))
    if done.returncode > 1:
        raise OSError  # 1: nothing fits. 2: uv could not find out, for example without a connection.
    return not done.returncode and re.search(r'(?m)^%s\b(?!-)' % re.escape(name), done.stdout.decode('utf-8', 'replace'))


def hint(entry, mode, err, uv):
    failed = [a or b for a, b in FAILED.findall(text('~uv_install.txt'))]
    # A later repair may have put another version in.
    failed = [n for n in dict.fromkeys(failed) if not installed(n)]
    # The run has to have stopped on a missing module, or to name the package itself ("please install pygame").
    if not failed or err != '-' and not re.search(r'No module named|\b(%s)\b' % '|'.join(map(re.escape, failed)), text(err), re.I):
        return ()
    name = failed[0]
    old = runpy.run_path('~old_python.py')
    keys, floor, _ = old['uses'](entry)
    floor = max([floor] + [LATER[m] for m in LATER for k in keys if (k + '.').startswith(m + '.')])
    if fits(uv, name, ME):
        return ()  # There is a build, so the install failed for another reason.
    for minor in range(ME - 1, floor - 1, -1):
        if fits(uv, name, minor):
            return ('HINT: setup could not install %s: there is no ready-made %s for Python 3.%d.' % (name, name, ME),
                    'The newest Python that has one is Python 3.%d.' % minor, old['pin'](minor, mode))
    return ()


if __name__ == '__main__':
    try:
        out = hint(*sys.argv[1:5])
        for x in out:
            print('*** %s ***' % x)
        sys.exit(2 if out else 0)
    except Exception:
        sys.exit(3)
