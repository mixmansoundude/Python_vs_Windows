# Item 89, README REQ-005.1. Exit 0 done, 1 nothing to do, 3 error.
import os
import re
import sys

RANK = ("pep723", "pyproject", "req")
LABEL = {"pep723": "the PEP 723 header", "pyproject": "pyproject.toml", "req": "requirements.txt"}
FILE = {"req": "requirements.txt", "pyproject": "~requirements.pyproject.txt", "pep723": "~requirements.pep723.txt"}
BASE = {"req": "~dep_base.requirements.txt", "pyproject": "~dep_base.pyproject.txt", "pep723": "~dep_base.pep723.txt"}
NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")


def read(path):
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    try:
        return data.decode("utf-8-sig").splitlines()
    except ValueError:  # uv wants UTF-8
        return data.decode("cp1252", "replace").splitlines()


def parse(lines):
    if lines is None:
        return None, []
    got, extra = {}, []
    for raw in lines:
        s = re.sub(r"\s+#.*$", "", raw.strip())
        if not s or s[0] == "#":
            continue
        m = NAME.match(s)
        if s[0] == "-" or not m or (s[m.end():m.end() + 1] and s[m.end()] not in " \t[(<>=!~;@,"):
            extra.append(s)
            continue
        key = re.sub(r"[-_.]+", "-", m.group()).lower()
        rest = re.sub(r"\s+", "", s[m.end():]).lower()
        if rest and ";" not in rest and "@" not in rest:
            rest = ",".join(sorted(rest.split(",")))
        got.setdefault(key, {})[s] = key + rest
    for key, lines_of in got.items():  # Item 138: keep every line
        got[key] = ("\n".join(lines_of), "|".join(sorted(lines_of.values())))
    return (got, extra) if got or extra else (None, [])


def merge(cur, base):
    out, report, dropped, gone = {}, [], [], {}
    for s in RANK:
        if cur[s] is not None and base[s] is not None:
            for k in base[s]:
                if k not in cur[s]:
                    gone.setdefault(k, []).append(s)

    def fresh(s, k):  # new or edited
        return base[s] is None or k not in base[s] or base[s][k][1] != cur[s][k][1]

    def said(srcs):
        return " and ".join(LABEL[s] for s in srcs)

    for k in dict.fromkeys(k for s in RANK[::-1] for k in cur[s] or {}):
        have = [s for s in RANK if cur[s] and k in cur[s]]
        new = [s for s in have if fresh(s, k)]
        live = [s for s in have if s == "pyproject" or s in new]  # we never rewrite it
        if k in gone and not live:
            dropped.append(k)
            report.append("[INFO] Removed %s: you removed it from %s since the last run, so it is removed everywhere."
                          % (k, said(gone[k])))
            continue
        if k in gone:
            report.append("[WARN] %s was removed from %s but %s still lists it, so it stays. Remove it there too."
                          % (k, said(gone[k]), said(live)))
        pool = new or have
        pool = [s for s in pool if cur[s][k][1] != k] or pool  # a bare name never beats a constraint
        win = pool[0]
        if len({cur[s][k][1] for s in pool}) > 1:
            report.append("[WARN] Conflict for %s: %s; using %s from %s, which ranks highest. Edit it there to change it."
                          % (k, ", ".join('%s says "%s"' % (LABEL[s], cur[s][k][0]) for s in pool),
                             cur[win][k][0], LABEL[win]))
        out[k] = cur[win][k][0]
    return out, dropped, report


def layout(old, out, extras):
    # comments stay, new lines go last
    want, rest, res, at = {k: t.split("\n") for k, t in out.items()}, list(extras), [], {}
    for raw in old or []:
        body = re.sub(r"\s+#.*$", "", raw.strip())
        if not body or body[0] == "#":
            res.append(raw)
        elif body in rest:
            rest.remove(body)
            res.append(raw)
        else:
            k = re.sub(r"[-_.]+", "-", NAME.match(body).group()).lower()
            tail, left = raw.strip()[len(body):], want.get(k)
            if left:
                line = body if body in left else left[0]
                left.remove(line)
                at[k] = len(res)
                res.append(raw if line == body else line + tail)
            elif k in at:  # no line left, not removed
                res[at[k]] += tail
    return res + [t for left in want.values() for t in left] + rest


def main():
    cur, base, extras, old_extras = {}, {}, [], []
    for s in RANK:
        cur[s], more = parse(read(FILE[s]))
        base[s], old_more = parse(read(BASE[s]))
        if s == "req":
            extras, old_extras = more, old_more
    here = [s for s in RANK if cur[s] is not None]
    later = any(base[s] is not None for s in RANK)
    if not here or (len(here) < 2 and not later):
        return 1
    out, dropped, report = merge(cur, base)
    # changed: do not skip the install
    changed = extras != old_extras or any(
        base[s] is None or {k: v[1] for k, v in cur[s].items()} != {k: v[1] for k, v in base[s].items()} for s in here)
    parts = ["%s %d" % (LABEL[s], len(cur[s])) for s in here]
    if len(here) > 1:
        report.insert(0, "[INFO] Dependency lists merged: %s; %d packages." % (", ".join(parts), len(out)))
    header = cur["pep723"] or {}
    tmp = "~requirements.merge.tmp"
    if here != ["req"]:
        kept = layout(read(FILE["req"]), out, extras)
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write("\n".join(kept) + "\n")
        os.replace(tmp, FILE["req"])
    with open("~dep_merge.removed.txt", "w", encoding="ascii") as fh:
        fh.write("".join(k + "\n" for k in dropped if k in header))
    with open("~dep_merge.report.txt", "w", encoding="ascii") as fh:
        for ln in report[:30]:
            fh.write(ln.replace("\n", " and ").encode("ascii", "replace").decode()[:300] + "\n")
    if changed:
        open("~dep_merge.changed.txt", "w").close()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # derived requirement: never stop the run
        sys.stderr.write("dep_merge: %s\n" % str(exc).encode("ascii", "replace").decode())
        sys.exit(3)
