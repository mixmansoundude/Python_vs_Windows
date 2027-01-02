"""req_file_check (HP_REQ_FILE_CHECK): two beginner mistakes in requirements.txt, README REQ-005.17 to .22.

Runs in the app folder before anything reads the list. A file saved as UTF-16, as `pip freeze > requirements.txt` in
Windows PowerShell writes it, is saved again as UTF-8, because the later steps add lines to it byte by byte. A line that
names one of Python's own modules (os, tkinter) gets a # in front: PyPI has no such package, or an old copy of it, and
one unknown name stops the install of every other package. No line is deleted, and stdout says what was changed. A line
with a marker, a URL or an option, and a line continued with a backslash, stay as they are. Exit 0, or 3 on an error with the file left as it was.
"""
import os
import re
import sys

PATH = "requirements.txt"
TMP = "~req_file_check.tmp"  # tilde: a crash leaves no user-visible file
BOM8 = b"\xef\xbb\xbf"
LINE = re.compile(rb"[^\n]*\n|[^\n]+$")
# a name, version clauses, an optional comment; anything else on the line means it is left alone
SPEC = re.compile(rb"\s*([A-Za-z_][A-Za-z0-9_.]*)\s*(?:(?:[<>=!~]=|[<>])\s*[^,;@()<>=!~#\s]+\s*(?:,\s*)?)*(?:#.*)?$")
# what an earlier version of this setup added behind UTF-16 text: a line end, then whole lines of plain text
ADDED = re.compile(rb"\r?\n(?:(?:[A-Za-z0-9][ -~]*)?\r?\n)+")


def to_utf8(raw):
    """raw starts with a UTF-16 mark. Return UTF-8 bytes; ValueError when it is not UTF-16 text."""
    if raw[:2] == b"\xff\xfe":
        # Plain text in UTF-16 has a zero as every second byte.
        cut = next((i for i in range(2, len(raw), 2) if raw[i + 1:i + 2] != b"\0"), len(raw))
        if ADDED.fullmatch(raw, cut):
            return raw[2:cut].decode("utf-16-le").encode("utf-8") + raw[cut:]
    text = raw.decode("utf-16")
    if "\0" in text:
        raise ValueError("not UTF-16 text")
    return text.encode("utf-8")


def own_modules():
    names = getattr(sys, "stdlib_module_names", None)  # Python 3.10+
    if names is None:
        names = set(sys.builtin_module_names)
        lib = os.path.dirname(os.__file__)
        if os.path.isdir(lib):  # the embedded Python keeps it in a zip
            names.update(n[:-3] if n.endswith(".py") else n for n in os.listdir(lib))
    return names


def is_own(name, own):
    # Zope's DateTime is a real package, told from the module datetime by its capitals only
    return name != "DateTime" and name.split(".")[0].lower() in own


def switch_off(body, own):
    """Return (body, ["os (line 3)", ...]) with a # in front of each line that names one of Python's own modules."""
    head = BOM8 if body.startswith(BOM8) else b""
    out, hits, held = [], [], False
    for number, line in enumerate(LINE.findall(body[len(head):]), 1):
        text = line.rstrip(b"\r\n")
        goes_on = text.endswith(b"\\") and not text.lstrip().startswith(b"#")  # as pip reads it
        found = None if held or goes_on else SPEC.match(text)
        held = goes_on
        name = found.group(1).decode("ascii") if found else ""
        if name and is_own(name, own):
            line = b"# " + line
            hits.append("%s (line %d)" % (name, number))
        out.append(line)
    return head + b"".join(out), hits


def main():
    try:
        with open(PATH, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return 0
    body, report = raw, []
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            body = to_utf8(raw)
        except ValueError:
            print("[WARN] requirements.txt cannot be read: it starts like a UTF-16 file, but the rest is not UTF-16 text.")
            print("[WARN] Open it in Notepad, check the lines, and save it with File, Save As, Encoding: UTF-8.")
            return 0
        report += ["[INFO] requirements.txt was saved as UTF-16, as Windows PowerShell does for: pip freeze > requirements.txt",
                   "[INFO] Setup saved it again as UTF-8, with the same lines, because its later steps cannot read UTF-16.",
                   "[INFO] To write it that way yourself: pip freeze | Out-File -Encoding ascii requirements.txt"]
    body, hits = switch_off(body, own_modules())
    if hits:
        report += ["[INFO] These lines in requirements.txt name parts of Python itself, not packages: " + ", ".join(hits),
                   "[INFO] There is nothing to install for them, and one such line can stop the install of all the other packages.",
                   "[INFO] Setup put a # in front of them, so they are skipped. You can delete these lines."]
    if body == raw:
        return 0
    with open(TMP, "wb") as fh:
        fh.write(body)
    os.replace(TMP, PATH)
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # derived requirement: this check must never stop the run
        sys.stderr.write("req_file_check: %s\n" % str(exc).encode("ascii", "replace").decode())
        sys.exit(3)
