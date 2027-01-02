"""Install requirements.txt one line at a time after its install as a whole failed (README REQ-005.26 to .28).

uv and pip install a requirements file as one unit, so one line that cannot be installed leaves every line out.
argv is the installer command, or "--pip" and the options of this Python for its own pip; "-r ~req_try.txt" is added. Each try holds the option lines of the file, the
lines that installed so far and one more line. What the user must read goes to stdout, and with the installer's own
output to stderr, which run_setup.bat appends to its log.

Exit 0: every line installed. 2: at least one line is not installed. 1: no line was tried.
"""
import os
import re
import subprocess
import sys

TRY = "~req_try.txt"
# Lines that are not a package: they go into every try.
OPTIONS = ("--index-url", "--extra-index-url", "--find-links", "--no-index", "--trusted-host", "--constraint",
           "--pre", "--prefer-binary", "--only-binary", "--no-binary", "--use-feature")
# What uv and pip print when a server cannot be reached, as opposed to a package it does not have.
NETWORK = ("error sending request", "dns error", "Request failed after", "after connection broken by",
           "NewConnectionError", "Max retries exceeded", "ConnectTimeoutError", "ReadTimeoutError",
           "ProxyError", "getaddrinfo failed")


def say(text):
    print(text, flush=True)
    sys.stderr.write(text + "\n")
    sys.stderr.flush()


def logical_lines(text):
    """(number, text) of each line of a requirements file: continued lines joined, comments off."""
    out, held, start = [], "", 0
    for number, line in enumerate(text.split("\n") + [""], 1):
        line = line.rstrip("\r")
        start = start or number
        if line.endswith("\\") and not line.lstrip().startswith("#"):
            held += line[:-1]
            continue
        whole = re.sub(r"(^|\s)#.*$", "", held + line).strip()
        if whole:
            out.append((start, whole))
        held, start = "", 0
    return out


def is_option(line):
    return line.split()[0].split("=")[0] in OPTIONS or line[:2] in ("-i", "-f", "-c")


def shown(line):
    """The line as the window may show it: plain ASCII, and no password of an address."""
    line = re.sub(r"(://)[^/\s]+@", r"\1***@", line)
    return line.encode("ascii", "replace").decode("ascii")


def install(command, lines):
    # latin-1 writes back the bytes that were read.
    with open(TRY, "w", encoding="latin-1", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    done = subprocess.run(command + ["-r", TRY], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    sys.stderr.flush()
    sys.stderr.buffer.write(done.stdout)
    sys.stderr.buffer.flush()
    return done.returncode == 0, done.stdout.decode("utf-8", "replace")


def main(command):
    if command[:1] == ["--pip"]:
        command = [sys.executable] + command[1:] + ["-m", "pip", "install"]
    with open("requirements.txt", "rb") as handle:
        data = handle.read()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    if b"\x00" in data:
        return 1
    lines = logical_lines(data.decode("latin-1"))
    if any("--hash" in line or line.startswith("--require-hashes") for _, line in lines):
        say("[INFO] requirements.txt uses --hash checks, so setup does not try its lines one at a time.")
        return 1
    options = [line for _, line in lines if is_option(line)]
    entries = [(number, line) for number, line in lines if not is_option(line)]
    if not entries:
        return 1
    say("[INFO] Installing requirements.txt failed, so setup tries its lines one at a time.")
    installed, left, stopped = [], [], False
    try:
        for position, (number, line) in enumerate(entries):
            ok, output = install(command, options + installed + [line])
            if ok:
                installed.append(line)
                continue
            # A line with an address of its own can name a dead server while the package index works.
            if "://" not in line and any(words in output for words in NETWORK):
                say("[WARN] The package server could not be reached, so setup stopped trying the lines of requirements.txt.")
                stopped = True
                left += entries[position:]
                break
            say("[WARN] Not installed: line %d of requirements.txt: %s" % (number, shown(line)))
            left.append((number, line))
    finally:
        if os.path.exists(TRY):
            os.remove(TRY)
    if not left:
        say("[INFO] Every line of requirements.txt installed one at a time.")
        return 0
    if stopped:
        return 2
    if installed:
        say("[WARN] The other lines of requirements.txt were installed. Fix or remove the lines left out and run setup again.")
    else:
        say("[WARN] None of the lines of requirements.txt could be installed one at a time.")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
