"""dep_join (Item 138): join the lines a dependency list holds for one package, README REQ-005.1.19 and .20.

`uv add --script` keeps only the last of two lines for a package, so the lists are joined before dep_merge.py and
the header write-back read them. When one of the lines pins an exact version, the last such pin replaces the other
constraints. A line with a marker, a URL or an option, and every line of a package named once, stays as written. A line continued
with a backslash is read with the lines it takes in, as pip reads it. A list is rewritten only when lines are joined,
and one line on stdout says what was done. The records of the last good run are joined the same way and nothing is
said, so a list joined today does not read as edited. Exit 0, or 3 on an error.
"""
import os
import re
import sys

LISTS = (("requirements.txt", "requirements.txt"), ("~requirements.pyproject.txt", "pyproject.toml"),
         ("~requirements.pep723.txt", "the PEP 723 header"), ("~dep_base.requirements.txt", ""),
         ("~dep_base.pyproject.txt", ""), ("~dep_base.pep723.txt", ""))  # no label: a record, joined silently
BOM = "\xef\xbb\xbf"
# name, extras, version clauses, an optional comment; anything else on the line means it is left alone
SPEC = re.compile(r"([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)\s*(?:\[([^\]]*)\]\s*)?(?:\(\s*)?"
                  r"((?:(?:[<>=!~]=|[<>])\s*[^,;@()<>=!~#\s]+\s*(?:,\s*)?)*)(?:\)\s*)?(#.*)?$")


def logical(lines):
    """Yield (indices, text) for each requirement, a continued line together with the lines it takes in."""
    held, text = [], ""
    for i, raw in enumerate(lines):
        body = raw.rstrip("\r\n")
        comment = body.lstrip().startswith("#")
        if comment and held:  # a comment line stays a line of its own
            yield held, text
            held, text = [], ""
        held.append(i)
        text += body
        if body.endswith("\\") and not comment:
            text = text[:-1]
            continue
        yield held, text
        held, text = [], ""
    if held:
        yield held, text


def join(lines, label):
    """lines keep their line endings. Return (lines, report lines)."""
    groups = {}
    for indices, text in logical(lines):
        found = SPEC.match(text.lstrip())  # keep the end of a comment
        if found:
            groups.setdefault(re.sub(r"[-_.]+", "-", found.group(1)).lower(), []).append((indices, found))
    out, report = list(lines), []
    for hits in groups.values():
        if len(hits) < 2:
            continue
        name = hits[0][1].group(1)
        extras = sorted({e.strip() for _, m in hits for e in (m.group(2) or "").split(",") if e.strip()})
        every = [c for _, m in hits for c in re.sub(r"\s+", "", m.group(3)).split(",") if c]
        specs = list(dict.fromkeys(every))
        # the last pin as written, so before the repeats are dropped; ==1.* pins no single version
        use = [c for c in every if c.startswith("==") and "*" not in c][-1:] or specs
        one = name + ("[%s]" % ",".join(extras) if extras else "") + ",".join(use)
        left = [c for c in specs if c not in use]
        report.append("[%s] %s has more than one line in %s; %s: %s%s"
                      % ("WARN" if left else "INFO", name, label,
                         "the file now holds one line" if label == "requirements.txt" else "they are read as one line", one,
                         " (%s is not used, because an exact version is pinned)" % ",".join(left) if left else ""))
        first = hits[0][0][0]
        for indices, _ in hits:
            for i in indices:
                out[i] = ""
        notes = "".join("  " + m.group(4) for _, m in hits if m.group(4))
        if notes.endswith("\\"):
            notes += " "  # without it pip reads the next line into the comment
        out[first] = one + notes + lines[first][len(lines[first].rstrip("\r\n")):]
    return out, report


def main():
    for path, label in LISTS:
        try:
            # latin-1 keeps every byte as it is, so a comment in another encoding survives the rewrite
            with open(path, encoding="latin-1", newline="") as fh:
                text = fh.read()
        except OSError:
            continue
        head = BOM if text.startswith(BOM) else ""
        lines, report = join(re.findall(r"[^\n]*\n|[^\n]+$", text[len(head):]), label)
        if not report:
            continue
        with open("~dep_join.tmp", "w", encoding="latin-1", newline="") as fh:  # tilde: a crash leaves no user-visible file
            fh.write(head + "".join(lines))
        os.replace("~dep_join.tmp", path)
        for ln in report if label else []:
            print(ln.encode("ascii", "replace").decode()[:300])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # derived requirement: joining lines must never stop the run
        sys.stderr.write("dep_join: %s\n" % str(exc).encode("ascii", "replace").decode())
        sys.exit(3)
