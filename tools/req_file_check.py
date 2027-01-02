"""HP_REQ_FILE_CHECK: README REQ-005.17 to .25. Exit 0, or 3 on an error with requirements.txt unchanged."""
import os
import re
import sys

PATH = "requirements.txt"
KEEP = "requirements.original.txt"  # never overwritten
# packages on PyPI whose first word is a module
BACKPORTS = ("importlib-metadata", "importlib-resources", "typing-extensions", "email-validator")
TMP = "~req_file_check.tmp"
BOM8 = b"\xef\xbb\xbf"
LINE = re.compile(rb"[^\n]*\n|[^\n]+$")
# name, versions, comment; any other line is left alone
SPEC = re.compile(rb"\s*([A-Za-z_][A-Za-z0-9_.]*)\s*(?:(?:[<>=!~]=|[<>])\s*[^,;@()<>=!~#\s]+\s*(?:,\s*)?)*(?:#.*)?$")
# plain lines an earlier setup added behind UTF-16 text
ADDED = re.compile(rb"\r?\n(?:(?:[A-Za-z0-9][ -~]*)?\r?\n)+")


def to_utf8(raw):
    if raw[:2] == b"\xff\xfe":
        cut = next((i for i in range(2, len(raw), 2) if raw[i + 1:i + 2] != b"\0"), len(raw))
        # the old append began a new line; real letters can look like it
        if raw[cut - 2:cut] == b"\n\0" and ADDED.fullmatch(raw, cut):
            return raw[2:cut].decode("utf-16-le").encode("utf-8") + raw[cut:]
    text = raw.decode("utf-16")
    if "\0" in text:
        raise ValueError("not UTF-16 text")
    return text.encode("utf-8")


def from_ansi(raw):
    try:
        return raw.decode("mbcs")  # ANSI, also in UTF-8 mode
    except (LookupError, ValueError):
        return raw.decode("cp1252")


def own_modules():
    names = getattr(sys, "stdlib_module_names", None)  # Python 3.10+
    if names is None:
        names = set(sys.builtin_module_names)
        lib = os.path.dirname(os.__file__)
        if os.path.isdir(lib):  # the embedded Python keeps it in a zip
            names.update(n[:-3] if n.endswith(".py") else n for n in os.listdir(lib))
        dlls = os.path.join(sys.base_prefix, "DLLs")  # select.pyd
        if os.path.isdir(dlls):
            names.update(n.split(".")[0] for n in os.listdir(dlls) if n.endswith(".pyd"))
    return names


def is_own(name, own):
    # Zope's DateTime is a real package, told from the module datetime by its capitals only
    if name == "DateTime" or name.lower().replace(".", "-") in BACKPORTS:
        return False
    return name.split(".")[0].lower() in own


def switch_off(body, own):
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


def save(path, data):
    try:
        with open(TMP, "wb") as fh:
            fh.write(data)
        os.replace(TMP, path)
    finally:
        if os.path.exists(TMP):
            os.remove(TMP)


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
    else:
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError:
            try:
                if b"\0" in raw:
                    raise ValueError("not a text file")
                body = from_ansi(raw).encode("utf-8")
            except ValueError:
                print("[WARN] requirements.txt cannot be read: it is not text in UTF-8 or in the Windows encoding.")
                print("[WARN] Open it in Notepad, check the lines, and save it with File, Save As, Encoding: UTF-8.")
                return 0
            report += ["[INFO] requirements.txt was saved in the Windows (ANSI) encoding, which the installer cannot read.",
                       "[INFO] Setup saved it again as UTF-8, with the same lines."]
    body, hits = switch_off(body, own_modules())
    if hits:
        report += ["[INFO] These lines in requirements.txt name parts of Python itself, not packages: " + ", ".join(hits),
                   "[INFO] There is nothing to install for them, and one such line can stop the install of all the other packages.",
                   "[INFO] Setup put a # in front of them, so they are skipped. You can delete these lines."]
    if body == raw:
        return 0
    if not os.path.isfile(KEEP):
        save(KEEP, raw)
        report.append("[INFO] Your file as it was is kept as " + KEEP + ".")
    save(PATH, body)
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # derived requirement: this check must never stop the run
        sys.stderr.write("req_file_check: %s\n" % str(exc).encode("ascii", "replace").decode())
        sys.exit(3)
