# Agent Lessons Learned -- Python_vs_Windows

This file is loaded automatically by Claude Code via the `@docs/agent-lessons-learned.md`
import in CLAUDE.md. It collects standalone hazards, hard-won rules, budgets, gotchas, and
procedures discovered while working on this repo -- the things that are easy to get wrong
again and cost a CI cycle (or worse) to rediscover.

**Categorization principle (shared with `docs/agent-interconnect.md`):**
- **interconnect** = a dependency between two or more components such that changing one
  requires understanding the other ("touch A, must understand B"). Lives in
  `docs/agent-interconnect.md`.
- **lessons learned** = a discovered fact, hazard, budget, or procedure that stands on its
  own. Lives here.

**AGENT DIRECTIVE: keep this file AND `docs/agent-interconnect.md` current -- update existing
entries, not just append new ones -- in the SAME commit as the change that taught (or
invalidated) the lesson. Most lessons in this repo are batch/CMD syntax quirks and Windows
shell gotchas; record those here. Record cross-component effects in the interconnect map. If
a lesson is later disproven or fixed at the source, edit the entry to say so rather than
leaving stale guidance.**

**House rule: distill to the load-bearing rule; move the narrative to
`docs/agent-closed-backlog.md`'s "Interconnect Narrative Archive".** This file is auto-loaded
every session -- keep each entry to the CURRENT-STATE rule plus, where an obvious alternative
fix exists, one line on why it doesn't work. The "which review round caught it / which fix
attempt was wrong first / confirming commit or CI run" detail lives in the archive, referenced
by section title where it matters.

---

## `$IsWindows` is undefined under Windows PowerShell 5.1 -- use `OSVersion.Platform` instead

**Mechanically enforced**: `tools/check_delimiters.py` flags any live (non-comment) use of the
bare `$IsWindows` token; `tools/run_sanity_sweep.sh`'s "DELIMITER CHECK" step scans the whole
repo with it. `$IsWindows` is a PowerShell 6+ automatic variable -- under Windows PowerShell 5.1
(what a real Windows machine's `powershell.exe` launches, as opposed to `pwsh.exe`) it does not
exist at all, so `if (-not $IsWindows) { skip }` silently evaluates true on GENUINE Windows and a
real test quietly no-ops with a false `skip=true`. Every `batch-check.yml` step uses `shell: pwsh`
(which always defines it correctly), so this stays dormant until someone runs a script locally via
`powershell.exe`, a CI step ever switches to `shell: powershell`, or `pwsh` is used on a
non-Windows sandbox (safe there too, since `pwsh` defines `$IsWindows` as `$false` correctly).

**Fix, proven correct everywhere in this repo:**
```powershell
if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    # genuinely not Windows -- skip
}
```
A .NET API since .NET 1.0, not a PowerShell-edition automatic variable -- works identically under
`pwsh` (any OS) and Windows PowerShell 5.1.

**Rule for any PowerShell-line sanitizer in this repo's own tooling**: double-quoted string
content is not uniformly inert -- a `$variable` inside a double-quoted string is a live
interpolation reference and must survive a comment/string-stripping pass; single-quoted content
never interpolates and can be stripped wholesale. (History of the two rounds this checker needed
to get right: `docs/agent-closed-backlog.md`.)

---

## CodeRabbit review requires a manual trigger on every PR (repo has fewer than 10 stars)

This repo's CodeRabbit integration does NOT auto-review a newly opened or updated PR -- it posts a
"Review available on request" gate comment instead, and a push to an already-open PR resets to
that same gated state. **Standing procedure: reply `@coderabbitai review` (or `@coderabbitai full
review`) immediately after opening a PR, and again after every fix-commit push.**

**Rate limit**: roughly 1 included review/hour/developer. A rate-limited request replies "Next
review available in: N minutes" instead of running -- re-post after that window. Individual
finding threads CodeRabbit confirms as "Addressed in commit X" resolve independently of the full
formal review completing -- both signals are legitimate, check separately.

If CodeRabbit is stuck at CHANGES_REQUESTED after every actionable finding is confirmed resolved,
posting `@coderabbitai approve` has reliably cleared it.

---

## `.bat`/`.cmd` files: `-text`, not `eol=crlf` -- git's own normalization cannot make a raw download correct

A raw download of `run_setup.bat` (GitHub's "Raw" button, or `raw.githubusercontent.com` -- the
only realistic path for the Prime Directive's target user, a clean Windows machine with no git)
served pure LF, not CRLF, even with `.gitattributes`' `*.bat text eol=crlf`. Root cause: git's
`text=auto`/`text` attribute normalizes the STORED BLOB to LF on every commit unconditionally --
`eol=` only controls what a real `git checkout` writes to a working tree, a step raw/blob serving
never performs. Any repo relying on `eol=crlf` alone for a file that must also be byte-correct
when served raw has this gap.

**Fix: `-text` in `.gitattributes` for `.bat`/`.cmd`** -- disables git's line-ending handling
entirely, so the committed blob, working-tree bytes, and a raw URL's bytes are always identical.
Trades away git's "diffs stay clean regardless of editor" guarantee for "raw download is always
correct" -- the two are not simultaneously achievable through git normalization alone, so
byte-uniformity must be enforced by tooling instead:
- **`tools/check_crlf.py`** (check + `--fix`) enforces this on every git-tracked `*.bat`/`*.cmd`
  file. Wired into `tools/run_sanity_sweep.sh` AND a dedicated, independent, no-`continue-on-error`
  CI job (`crlf-check` in `batch-check.yml`). Its fix mode follows the safe-write pattern (build
  fixed bytes in memory, verify via fresh read-back, atomic replace) -- see "Never open a real
  source file in Python 'w' mode" below.
- CI enforcement is a real job conclusion, not automatically a merge gate -- per "gating is a
  GitHub branch-protection setting, not a YAML edit" (CLAUDE.md Item 35), someone with repo-admin
  access still has to add the check name to required-status-checks.
- No CI auto-fix-and-commit (only `tools/inline_model_fix.py`'s job may commit auto-fixes) --
  `--fix` is local/on-demand only.
- A contributor-facing warning banner (top of `run_setup.bat`/`run_tests.bat`/
  `tests/dynamic_tests.bat`) warns against editing via the GitHub web editor or a Mac/Linux tool --
  parallel to the runtime self-check (`run_setup.bat` detects a corrupted LF-only copy of ITSELF
  at startup and fails clearly).
- A second, independent distribution point (GitHub Pages, `publish_diag` job) republishes
  `run_setup.bat` decoupled from git blob/raw semantics entirely, and independently re-verifies
  CRLF via `tools/check_crlf.py` before publishing.

`.ps1`/`.psm1`/`.psd1` keep normal `text eol=crlf` unchanged -- never raw-fetched by end users
(embedded as base64 payloads, or contributor/CI-only scripts).

---

## Quote a variable before piping it into `findstr`, or `&` in its value splits the command line

`echo %VAR%| findstr ...` with `%VAR%` UNQUOTED: cmd.exe decides whether `&` is a command
separator purely from the current quote state as it scans left to right, in the SAME pass that
substitutes `%VAR%` -- it has no notion of "this `&` came from a variable." A path like `C:\Users\
Sales & Marketing\...` would silently split the line at the `&`, truncating what `findstr`
actually receives.

**Fix: `echo "%VAR%"| findstr ...`** -- the literal `"` characters toggle quote state before
`%VAR%` is substituted, so any `&` inside the expanded value is scanned "inside quotes." `echo`
does not strip the quote characters from what it prints, but a plain substring `findstr /C:"..."`
still matches fine against the quoted output. Applied to all system-directory checks
(`WINDIR`/`ProgramFiles`/`HP_PF86`).

---

## A child process started by the bootstrapper shares its redirected stdin, so a helper that never reads input can still eat the program's answers

When the bootstrapper's stdin is a file or a pipe (a test piping answers to a program, or any redirected launch),
every process it starts inherits that handle, and the user's program reads the same stream later. Item 78 added one
`fsutil dirty query %systemdrive%` to the top of every run to log whether the run is elevated, and the uv lane's
interactive round-trip (`self.interactive.stdin.roundtrip`: a built EXE whose `input()` calls must receive piped
answers in order) went red with `EOFError: EOF when reading a line` on every run, in both attempts. The setup log
differed from a green run only by the new `[INFO] Elevated: yes` line, which is how the single new process was
found. **Rule: give every incidental child process `<nul` (`fsutil ... <nul >nul 2>&1`) unless it is meant to read
the run's input.** `tests/test_elevation_stdin.py` fails if a live `fsutil` line loses the redirect, and the
interactive test reruns itself with `HP_TEST_NOT_ELEVATED=1` (no `fsutil` at all) when the first run fails, so a
second failure says at once whether the helper was involved. The connectivity tests that pipe answers to the
bootstrapper could not show this, because they consume their input before that line runs.

`fc` is a second such process, and a worse one: fc.exe reads a redirected stdin to its end. The dependency scan
compares `requirements.txt` with `requirements.auto.txt` with `fc`, so the real-world guessing game of Item 136 got
no answers, while the round-trip above, which sets `HP_SKIP_PIPREQS=1`, never reached that line. A probe on
windows-latest ran each step alone as `( step & reader ) < answers`: only `fc` left the reader at end of input
(python, uv, pipreqs, copy and `powershell -Command` did not). Both `fc` lines run with `<nul` now
(`tests/test_fc_stdin.py`), and `self.interactive.stdin.depscan` runs the round-trip with the scan on. A probe of
that shape is the quick way to test any new helper suspected of reading the input.

---

## Compare an environment variable whose value could be anything with `set NAME | findstr /x /l`, never with `==`

`if "%PVW_PROVIDER%"=="conda"` is parsed by cmd AFTER the value is substituted, so a value holding a quote, `&`, `|` or
`%` can end the string and run what follows (and any `:log` that echoes the value has the unquoted-echo hazard above).
`set PVW_PROVIDER| findstr /x /l /c:"PVW_PROVIDER=conda"` never gives cmd the value as syntax: `set` prints the
line raw to a pipe and `findstr /x` (whole line) `/l` (literal) compares it, case sensitively; `if errorlevel 1` is the
mismatch. **Nothing may sit between the name and the `|`**: cmd keeps the whitespace before a pipe or a redirect in
`set`'s argument, so `set NAME | findstr` or `set NAME 2>nul | findstr` looks up a variable called `NAME ` (with the
space), finds none and prints nothing, and the good value is refused like a bad one. The first version of Item 66 had
exactly that and only the real-lane `self.provider.fastpath` row noticed (the `invalid` row cannot tell, since it is
satisfied by refusing everything), so a switch like this needs at least one row that feeds a VALID value and asserts it
was accepted, not only rows for bad ones. Use it for any super-user switch that accepts a fixed list, and print a message that does NOT contain the
value (Item 66, `tests/selfapps_provider_memory.ps1` `self.provider.invalid` feeds `zz9&echo_pwn|v%PATH%^w`; Item 71's
`PVW_BUILDER` is the second user, with `/i` added to accept any case, and its `invalid` scenario feeds the same hostile
value after an `if /I "%PVW_BUILDER%"==...` version was caught by review). Companion
trick for finding JSON in a file with no interpreter available yet: `findstr /r /c:"provider.:.conda"` (a dot matches
each quote character, so the pattern holds no quote and needs no escaping). Both are for text that batch itself wrote or
for a value used only as a fixed-list key; anything richer needs an emitted helper.

---

## A multi-scenario PowerShell test's NDJSON `id` must stay a literal string at each `Write-NdjsonRow` call site, never a shared variable

`tools/check_ndjson_registry.py`'s static scan matches `id\s*=\s*['"]([...])['"]` -- a plain regex
over file TEXT, not a PowerShell parser, so it only matches an `id` key followed IMMEDIATELY by a
quoted literal. Consolidating a multi-scenario test's per-scenario id into one shared variable
(`$rowId = 'self.foo.bar'` in a `switch`, one `Write-NdjsonRow` call reading `$rowId`) is correct,
idiomatic PowerShell with identical runtime output, but silently breaks the regex -- the checker
reports the id as "no matching code emission site found," indistinguishable from a genuinely
stale/removed row, and this can hide even a PRE-EXISTING scenario's id if the refactor touches its
call site too.

**Fix: keep `id='literal.id.here'` as a literal at EVERY `Write-NdjsonRow` call site**, branching
on the scenario variable a second time right at the call site if needed, rather than one call fed
by a shared id variable. This check is advisory (non-gating) but the finding is real -- fix on
sight. Verify a new multi-scenario file:
`python3 -c "import re; print(re.findall(r'\bid\s*=\s*[\'\"]([A-Za-z0-9][A-Za-z0-9_.-]*)[\'\"]', open('tests/the_file.ps1').read()))"`

**The doc side is just as literal: `docs/agent-ndjson.md` is read by pairing ``` fence lines over the whole file, so ONE
unclosed fence turns every later prose block into "registered ids"** (PR #498: the registry job failed with 144 junk
"registered but never emitted" ids such as `CI`, `anything` and `REQ-005.1`, and every new row listed as unregistered,
while the doc looked fine in a viewer). Run `python3 tools/check_ndjson_registry.py` after editing the doc; the unit test
`test_agent_ndjson_doc_has_balanced_code_fences` names the section with the odd fence count.

---

## Never open a real source file in Python `'w'` mode as part of a "dry run" -- write to a NEW path and diff before overwriting

Python's `'w'` mode truncates a file to zero bytes THE MOMENT `open()` succeeds, regardless of
whether anything is ever written. A verification script meant only to preview a payload-line swap
opened `run_setup.bat` this way and left it at 0 bytes -- caught immediately via `git status` and
restored via `git checkout --` since nothing was uncommitted at the time (would have been lost
otherwise).

**Rule: a script that INSPECTS or PREVIEWS a change to an existing tracked file must never open it
in a write/truncate mode (`'w'`, `'wb'`), even speculatively.** Safe pattern: read as bytes, build
the modified content entirely in memory, diff the candidate against the original to confirm only
intended lines changed, THEN copy the verified candidate over the real file as the last step.

`tools/sync_payload.py` implements this exact procedure as a reusable tool -- see "Embedded Helper
Update Workflow" below; use it instead of a one-off inline snippet for every payload swap.

---

## `if exist` treats `*` and `?` as patterns and is true for folders, and `~setup.log` is not rotated per run

Small facts from Item 67, each of which would have made a test or a check pass for the wrong
reason. (1) `if exist "%~1.py"` is a PATTERN match: an argument of `*` becomes `*.py` and is "found"
as soon as any `.py` exists, so user-supplied names must be screened for `*` and `?` before any
`exist` test (`echo "%~1"| findstr /l /c:"*" /c:"?"`). (1b) `if exist` is also true for a FOLDER, so a
folder named `folder.py` is "found" too; pair the test with `if not exist "<name>\"` (a trailing
backslash is true only for a folder). (2) `~setup.log` is only rotated past 10 MB,
so it accumulates across runs in one folder; a test that runs the bootstrapper several times in one
scratch folder and checks the log for the absence of a line must read only the bytes that run
appended (record the length before the run), or an earlier run's line is read as this run's.
(3) cmd.exe has no `*>` operator: `cmd /c "run_setup.bat *> log"` hands the bootstrapper a literal `*` as its
first argument and only redirects stdout. `tests/selftests.ps1` did this for months unnoticed (the argument was
ignored); the Item 67 wildcard check rejected it and turned `self.bootstrap.state` and `self.empty_repo.msg`
red on every lane. Use `> log 2>&1` inside a cmd string; `*>` is correct only in PowerShell, outside the string.

---

## A `try/catch` around a cmdlet does not catch its non-terminating errors, so an unmeasurable value reads as 0 (REQ-025.4)

The free-space reading was `try { [math]::Floor((Get-PSDrive -Name $letter).Free / 1GB) } catch { '' }`, meant to print
nothing when the drive cannot be read. `Get-PSDrive` reports a drive it cannot find with `WriteError`, a NON-terminating
error, so the `catch` never ran; `$null.Free / 1GB` is 0 and the line printed `0`, which the batch file took for "0 GB
free". A program folder on a network share (no drive letter) would have been told "Only ~0 GB free disk space detected".
The first run of `self.stub.low_disk_unreadable` showed it on Windows (run `41213903374`, `contract-uv`: `warningLines` 2,
`unreadableLogged` false, run otherwise fine). Locally: `pwsh -Command "try { (Get-PSDrive -Name Q).Free } catch { 'CAUGHT' }"`
prints the error and not `CAUGHT`. **Rule: when a `catch` is the "unknown" branch of a one-line helper, put
`-ErrorAction Stop` on the cmdlet and emit a value only when the property exists (`if ($null -ne $d.Free)`); never let a
missing property flow into arithmetic.** To test the branch, ask for something that does not exist through a hook
(`HP_TEST_FORCE_DISK_READ_FAIL` swaps the drive name for `@`), because a CI runner's own drive can always be read, and give the
row a positive line to find (the DEBUG line in `~setup.log`): "no warning" alone also passes when the check never ran.

**The first fix made the empty reading reachable, and the next line of the batch file could not survive it** (run
`41237307501`, all eight lanes). The comparison was `if defined HP_FREE_GB if %HP_FREE_GB% LSS 2 (`: cmd expands `%HP_FREE_GB%`
when it reads the line, before it tests `defined`, so an empty value left `if LSS 2 (` and the batch file stopped on a syntax
error with exit code 255 (it would have done the same whenever PowerShell printed nothing, but no test had ever made it).
The row was green anyway: it checked the warning and the DEBUG line and recorded `bootstrapOk false`, `exitCode 255` in its
details without asserting them. **Rules: (1) a one-line `if defined X if %X% ...` guards nothing, test `defined` on its own line and `goto`
past the line that expands the variable (the repo's goto-dispatch rule, "Provider-cascade dispatch is goto-based on purpose");
(2) a row about an error path must assert that the run still ends the way the user needs (state `ok`, exit 0), and a row whose
details hold a failing value that its pass condition ignores is a false green: read the details of every new row, not its colour.**

---

## A static "this text exists" row can pass on dead code -- test the behavior of both branches

`batch.req005.warn_gate` checked that `run_setup.bat` contained `if not defined DEP_SOURCE (` and the
text of the pipreqs auto-detect warning, and stayed green for months while that gate could never be true:
`DEP_SOURCE` is initialized to `unknown` near the top of the file, so the warning never printed and
`dependency_source.txt` never said `pipreqs` (Item 68). **Rule: a feature that is gated on a variable
needs a behavior row for the branch that shows and the branch that is suppressed** (here
`self.wording.dep_source_warn_shown` and `self.pipreqs.warn.gated`), and a sentinel initial value means
every `defined` test on that variable must be re-read. A static text row is fine for a message whose
wording is the contract (`batch.wording.nuitka_duration`), not for proving a condition can fire.

---

## A row's premise has to be checked against the path its test mode takes, and a count is what shows a question asked twice (Items 107, 109)

Two first-run findings of the REQ-002/004/011 rows, both on every lane or on conda-full the first time they ran. (1) `self.entry.req011.case`
assumed that a dragged file spelled in another letter case would reach entry selection and be chosen. The scenario runs with
`HP_CI_SKIP_ENV=1`, and `:ci_skip_entry` ignores the dragged-file argument by design (it uses system Python and picks by precedence), so
the row was red for a reason that is not a product defect; the REQ-011 pre-flight, which runs BEFORE that path, is what the shall is about,
and the row now proves that comparison only (`spellingDiffers`, `pastPreflight`, `rejected`). Before writing a row about a feature, read
which labels the test mode skips. (2) `self.entry.picker.number` piped a number to the picker and checked the chosen file; it found that
`:determine_entry` runs twice per bootstrap, the second picker got no input and the default replaced the answer. A row that checks "the
result is the typed one" can pass by luck when both questions answer the same; counting the questions (`asked`, `pickerRuns`) is what
makes a once-per-run rule testable. The same applies to any question asked inside a subroutine that more than one call site reaches
(see `docs/agent-interconnect.md`, "The entry picker asks once per bootstrap"). (3) `for %%I in ("%CD%") do set "X=%%~nI"` is a file-name
parse: `%%~nI` drops the part after the last dot, `%%~nxI` keeps the whole name; a folder name is not a file name, and a static row that
pins the old spelling (`env.foldername`) has to change with the fix or goes red after the harness.

---

## `rem` needs a space after it -- `rem-word` is parsed as a command, not a comment

cmd.exe only treats a line as a comment when `rem` is followed by whitespace (or EOL) --
`rem-nested` (no space) is parsed as an attempt to run a nonexistent command literally named
`rem-nested`, leaving a nonzero errorlevel sitting before whatever real `if errorlevel 1` check
comes next, silently misattributing that stray comment's own failure to unrelated code. **Rule:
never split a hyphenated word across two `rem` lines by putting the second half at the start of
the next line** -- any time a `rem` line's very next character after "rem" is NOT whitespace,
cmd.exe executes that leading token as a command name.

Mechanically enforced: `tools/check_delimiters.py`'s `_check_bat_rem_comment_spacing`.

---

## Live-tee async output: chunk-based reads, single-in-flight polling, never `Register-ObjectEvent`, never `select.select()` on Windows

Multiple rounds of bugs (superseded implementations, kept here only as the load-bearing current
rule -- full bug-by-bug history in `docs/agent-closed-backlog.md`):

1. **Never trust ".NET async output handling has completed" from a documented `WaitForExit()`
   contract without empirical verification** -- calling the no-arg `WaitForExit()` after a timed
   one does NOT guarantee `Register-ObjectEvent`'s buffers are drained; a final line flushed only
   at process exit can arrive after both calls return, silently truncating the capture.
2. **`Register-ObjectEvent` has no ordering guarantee between queued events on the SAME stream**
   (confirmed upstream: PowerShell/PowerShell#11937) -- two lines arriving close together can have
   their callbacks run on different pool threads in either order, silently transposing output.
3. **Fix for both: poll a single in-flight async read per stream, never `Register-ObjectEvent`.**
   Only issue the next read after consuming the current one's `.Result` -- ordering is enforced by
   construction. A completed read task with a `$null`/0-length result IS the EOF signal (no
   separate flag-polling needed).
4. **`StreamReader.ReadLineAsync()` is LINE-buffered -- invisible for a prompt with no trailing
   newline.** Python's `input(prompt)` flushes its prompt WITHOUT a trailing newline; a line-based
   reader returns nothing until a later write happens to add a newline (or the process exits),
   leaving a live user staring at a blank screen. **Fix: `StreamReader.ReadAsync(char[], int,
   int)`** (chunk-based) on a fixed buffer -- any available bytes surface the moment they arrive.
   `[Console]::Out.Write($chunk)`/`[Console]::Error.Write($chunk)` (no auto-newline, chunks land at
   arbitrary boundaries); EOF is a 0-length read.
5. **Testing this class of bug requires driving stdin live via a test-controlled pipe and
   asserting readability BEFORE writing anything** -- `subprocess.run(capture_output=True)`/
   `proc.communicate()` both block until the whole exchange finishes and cannot distinguish
   "surfaced instantly" from "surfaced only once something else flushed a line."
6. **Never use `select.select()` on a `subprocess.Popen` pipe in code that must run on Windows** --
   passed 8 local Linux runs, then failed on 4 separate Windows CI lanes on its first real run
   (`OSError: [WinError 10038]`; CPython's `select.select()` on Windows only supports sockets).
   Fix: a background `threading.Thread` doing blocking `os.read()` into a `queue.Queue`, main
   thread calling `q.get(timeout=N)`.

**Companion fact**: Python's `input(prompt)` DOES flush stdout before blocking on stdin, even when
redirected/non-tty -- a program that asks setup questions via `input()` then loops is not at risk
of a drain-race, only `print()` calls made well before the next `input()`/exit are.

**Rule of thumb for any future async-output consumer**: prefer chunk/byte-based reads whenever the
producer might write meaningful, already-flushed content without a trailing newline.

---

## Ambient Python path leakage in uv sub-bootstrap venvs (fixed via `UV_PYTHON_PREFERENCE=only-managed`)

**Isolation-boundary leak in this bootstrapper, not a uv defect** -- in uv-first lanes, `uv venv`
was using the GitHub runner's own ambient/hosted-toolcache Python instead of a fresh managed
CPython, because nothing told uv to stay inside its own managed toolchain (this also surfaced as
malformed-pyproject-toml failures when a helper assumed 3.11+ `tomllib` on an ambient 3.9.x).

**Fix**: `set "UV_PYTHON_PREFERENCE=only-managed"` at the very start of the uv acquisition block in
`run_setup.bat`, before the `PVW_UV_EXE` branch and before the first uv invocation. Blinds uv to
ambient/system/conda interpreters; with no user constraint uv selects (downloading if needed) the
latest managed CPython. A user-provided version is still honored downstream via `uv venv --python
X.Y`. Lives inside the self-contained bootstrapper itself (a real double-click user has no CI
`env:` block) -- never move this into `batch-check.yml`.

**Two layers, deliberately decoupled**: the orchestration layer (bootstrapper, diagnostics, helper
scripts) is ALWAYS the latest managed CPython, never held hostage by the target app's version
constraints; the target layer (the user's app venv) honors an explicit user constraint via
`--python`.

**Verification**: `self.uv.managed.interpreter` (runtime proof, version-agnostic on purpose) and
`uv.python.preference.configured` (static config-presence check only).

### Embedded-helper Python baseline: target modern, degrade gracefully (syntax vs. feature)

Fallback paths (venv-fallback, system-Python consent, `HP_CI_SKIP_ENV`) can still hand `HP_PY` an
older ambient interpreter, so embedded `HP_*` helpers are neither "must run on 3.9" nor "modern
only":
- **Feature guards are fine.** Modern stdlib features (`tomllib`, etc.) may be used wrapped in
  `try/except ImportError` with a working fallback -- `HP_PYPROJ_DEPS` is the gold standard (tries
  `tomllib`, falls back to a regex TOML parser on failure).
- **Core token SYNTAX must stay parse-compatible with older interpreters.** A `SyntaxError` fires
  at parse/compile time, BEFORE any `try/except` runs, producing a hard crash. No bare
  `match`/`case` (3.10+), no `X | Y` runtime type unions in evaluated positions, no other grammar
  an older CPython would reject while tokenizing.
- **One test holds every Python payload to 3.9 grammar (Item 126, `tests/test_helper_grammar.py`).** Six helpers had their
  own `ast.parse(..., feature_version=(3, 9))` test and sixteen had none, so a `match` statement in one of them would have
  reached a user on the venv or system tier as a hard `SyntaxError`. The test reads every payload line of `run_setup.bat`, takes
  each one's kind from its emit site (`call :emit_from_base64 "<file>" HP_NAME`: a `.py` target is Python, `.ps1` is PowerShell,
  `~condarc` is neither; an unknown file kind or a payload nothing emits fails, so a new kind is a decision and not a silent skip)
  and parses each Python payload, so a payload added tomorrow is covered the day it is added. `feature_version` is not a complete guard
  on a newer host, which is why the test adds rules: the delimiter of an enclosing f-string, a backslash or a comment inside a
  replacement field (PEP 701, 3.12), an unparenthesised `a[*b]` (PEP 646, 3.11) and `X | Y` in an annotation that runs when the
  def runs (a `TypeError` on 3.9 unless `from __future__ import annotations`). A library call that an old interpreter lacks
  (`zip(strict=True)`, a `tomllib` import with no fallback) is not grammar and is not judged. The f-string rules need a 3.12 or
  newer `tokenize`, so they are skipped on an older host; the grammar parse itself runs everywhere.
  **A guard of this kind is wrong in two directions, and only a real 3.9 shows which** (CodeRabbit on PR #543: four false alarms
  and one gap in the first version of the rules, none of them reachable by a helper today). Variable annotations inside a def are
  never evaluated (PEP 526), so `x: int | None = None` runs on 3.9, while a class body inside a def is evaluated and a def's own
  signature always is. `f"{f'{x}'}"` and `f"""{ "ok" }"""` compile on 3.9 (a nested f-string is fine with another delimiter, and
  one `"` does not end a triple-quoted string); `f"{f"{x}"}"` and a `"""` inside a `"""` string do not. A backslash is refused in
  the expression part, which includes every string and nested f-string text in a field, but allowed in the literal text and the
  format spec of an f-string that is not itself in a field. **The backslash of a line continuation is in no token** (Python 3.12 and
  newer `tokenize` drops it), so `f"{x + \<newline> 1}"` shows no backslash to a check that reads token text: the check also reads
  the source text between two consecutive tokens inside a field (the literal text and format spec of an f-string are tokens of
  their own that touch their neighbours, so a gap that holds a backslash is always in an expression). 3.9 refuses it in a single or
  triple-quoted field and before the closing brace, and accepts it in the literal part and the format spec; a plain newline inside
  a triple-quoted field is fine. The first version of that check also tested for the token type of the neighbours; 14,040 generated
  literal and spec bodies (doubled braces, continuations) read the same with and without it, so it was removed as dead weight. `d[(*a,)]` is a tuple display and compiles; `d[*a]`, `d[(1), *a]` and
  `d[*a, (1)]` do not, so the test decides "parenthesised" from the tokens of the slice, not from its first or last character.
  `CPYTHON_39` in the test is the table of these answers taken with CPython 3.9's own `compile()`; the guard must agree with
  every row on every host, and a second test re-checks the table against a `python3.9` when one is on PATH (`uv python install
  3.9` gives one locally), so a recorded answer cannot drift from the interpreter it claims to describe.
  **Three more facts from a third review round, each checked on a real 3.9.** A single-quoted f-string is ONE string token to 3.9, so an
  unescaped line break anywhere in it, a replacement field included, is a `SyntaxError` (3.12 and newer accept it in a field); a backslash-newline
  continuation in the literal part or the format spec is legal, so the rule reads the whole span of the string for a newline with an even number of
  backslashes in front and does not count rows between tokens (a format-spec token can span rows). Format specs may nest two deep (`f"{x:{y}}"`);
  the third level is `f-string: expressions nested too deeply`, and the fourth is refused by every parser, so only the third needs a rule. `X | Y` is a type
  union only in a type position: the arguments of `Literal[...]` and the metadata of `Annotated[...]` are values (integer OR, runs on 3.9), while the first
  argument of `Annotated`, a union around a `Literal` and a union inside another generic still fail when the def runs; the rule goes by the name `Literal` or `Annotated` and
  cannot see an alias. What 3.9 does when the source RUNS is not a `compile()` answer, so `RUNS_ON_39` is a second table beside `CPYTHON_39`. When a mutation of a rule
  `ast.parse` stops at the grammar: `return`, `break` or `await` in the wrong place parse and are refused by the compiler, so the guard also compiles the parsed tree
  (`compile(tree, ...)`, version independent). When a mutation of a rule
  cannot be caught by any input on any host, the code is dead: remove it (the nested-field exclusion of the depth rule was) instead of keeping a test that only looks like it covers it.

---

### A helper that runs under the target interpreter has to run on 3.7 too (Item 142)

`find_entry.py` runs under `%HP_PY%`, and conda can give 3.7 for a `runtime.txt` that asks for it. There `ast.parse` makes
`Str`, `Ellipsis`, `Num`, `Bytes` and `NameConstant` nodes where 3.8 and newer make `Constant`, and `ast.Module` takes one
argument. So `isinstance(x, ast.Constant)` silently missed every `"__main__"` guard and `ast.Module([], [])` raised on the
first file that did not parse. The 3.9-grammar test reads syntax only and never calls a library. Compare a node by its
class name (`type(node).__name__`), never by `ast.Str` (deprecated in 3.12, gone in 3.14). Rows `self.entry.py37.*`, and
hand-built 3.7 nodes in `tests/test_find_entry.py`.

---

## REQ-013 connectivity check needed a bounded retry, split into two techniques by nesting depth

A single dropped ICMP echo plus a curl connect exceeding 5s (plausible under shared-runner network
contention) was enough to misclassify a genuinely-online host as offline -- REQ-022 already solved
this class of problem for `:try_conda_create` (detect, wait, retry once), just never applied here.

**Top-level checks** (not nested in a parenthesized block): a normal counter-variable retry loop
(`set /a HP_CONN_PING_ATTEMPT+=1` + `if %HP_CONN_PING_ATTEMPT% LSS 2 goto :label`) is safe -- every
line is freshly parsed at the top level.

**In-block checks** (nested inside `if /I "...=="y" ( ... )`): a counter variable does NOT work --
`set /a`-ing it and reading it via `if %VAR% LSS 2 goto` INSIDE the same parenthesized block hits
the parse-time `%VAR%`-expansion trap (see "Provider-cascade dispatch is goto-based on purpose"
below): the whole block is read once before any `set` inside it executes, so the read always sees
the pre-block value. Fixed instead by literally duplicating the check-and-retry pair a second time
(no variable at all -- nothing to freeze). **Rule of thumb**: inside a parenthesized block, prefer
literal duplication over a counter-variable retry loop for a small, fixed attempt count (2-3);
reserve the counter-loop idiom for top-level code.

---

## Batch / CMD.EXE syntax quirks (the most common source of regressions)

The bootstrapper is a single self-contained `.bat` file, so CMD.EXE parsing rules dominate the bug
surface. `CLAUDE.md`'s "Common Pitfalls"/"Key Conventions" are the authoritative list; the
recurring traps that have actually bitten us:

- **Parse-time vs. runtime variable expansion.** CMD expands `%VAR%` when it *parses* a
  parenthesized block, not when it executes each line -- a `%VAR%` set earlier in the SAME block
  still reads its OLD value. Fix: reference `%~1` directly, or restructure via `goto` instead of a
  parenthesized block (see "Provider-cascade dispatch is goto-based on purpose" below).
- **`%%` inside `for` loops.** Loop variables and any literal `%` must be doubled inside `for`
  bodies.
- **Special characters need escaping/quoting:** `&`, `|`, `<`, `>`, `^`, `!`, `~`, `%` in values
  require quoting/`^`-escaping; `%` must be doubled (`%%`).
- **A `(`/`)` pair inside echo/rem prose text, if nested inside ANY real open bracket at all --
  even one level deep, even same-line, even with no redirection -- corrupts a parenthesized
  block's parse.** cmd.exe determines where a parenthesized block's raw text ENDS by counting
  `(`/`)` characters in the raw text, with zero concept of "this paren is just prose," and it must
  do so BEFORE deciding whether to execute or skip the block -- so corruption happens regardless of
  whether the block's own runtime condition ever evaluates true. This shipped as a real regression
  THREE separate times (PR #408 cross-line in `echo` text; PR #445/Item 52 cross-line in `rem`
  text, breaking all 8 CI lanes; a same-line `(exit 3)` pair nested 4 levels deep in the same PR
  #445 code, breaking CI again after the first fix). A dedicated live-`cmd.exe` probe (CLAUDE.md
  Item 61) confirmed even the simplest possible case -- one level of nesting, same-line, no
  redirection -- corrupts identically to the cross-line case. **Rule, no exceptions: never let a
  literal `(`/`)` land in echo/rem prose text that is nested inside any open bracket, regardless of
  same-line vs. cross-line or redirection.** Reword around it (` -- ` or `,` instead of
  parentheses), or escape both as `^(`/`^)`. A top-level (non-nested) echo/rem statement's own
  same-line, self-contained pair remains safe (confirmed precedent:
  `:print_fastpath_ambiguous_note`) -- the hazard is specifically about NESTING, not parens in
  prose generally.
  `tools/check_delimiters.py` enforces this for both `echo` AND `rem` lines (generalized under
  CLAUDE.md Item 61 after the checker was found to skip `rem` lines from paren-scanning entirely) --
  same-line and cross-line nested pairs are flagged identically, with `^`-escaped brackets and
  quote characters on prose lines correctly treated as inert. Running the fixed checker against
  `run_setup.bat` found and fixed 89 previously-invisible violations across two passes (26 + 63).
  Tests: `tests/test_check_delimiters_import.py`'s `test_paren_*` cases.
- **Avoid `EnableDelayedExpansion`; if unavoidable, wrap it tightly.** `!` becomes special under
  delayed expansion, and a parent shell launched with `/V:ON` causes `!`-collisions.
  `tests/harness.ps1`'s `batch.bang.scan` enforces "no `!` in live batch code lines."
- **`call "%CONDA_BAT%" ...` for all conda invocations** so the parent batch keeps running after
  conda's own batch returns (a bare invocation can terminate the parent).
- **CMD `set` 8191-character hard limit** -- see the dedicated section below.
- **Line endings:** `.bat`/`.ps1` are CRLF, everything else LF, controlled by `.gitattributes` (do
  not hand-edit). LF-only edits to `.bat`/`.ps1` can fail locally before git normalizes on commit.
- **`:die` uses `exit /b`** (a subroutine return, NOT a process halt) -- execution routinely
  continues past a `call :die` line into whatever the enclosing block does next. Check
  `~bootstrap.status.json`/log markers, not just the process exit code, when reasoning about
  success. `:die` itself sets `HP_BOOTSTRAP_STATE=error` unconditionally as its first action
  (before `:write_status`), so this is centralized at the source rather than needing a companion
  `set` at every one of its ~26 call sites.
  - **`:die` is the END-of-run routine, so it must never be called from a subroutine whose caller goes
    on** (Item 46 Batch 6): it sets state `error`, writes the status file, releases the lock folder
    (REQ-024) and waits for a key press (REQ-016.8). `:tci_both_failed` called it while both callers
    continued with another provider, so a run that went on to succeed had shown a key-press prompt,
    given up its lock and reported `error`. A failure that is only the end of one TIER is a `call :log`
    plus the return; the `:die` belongs at the point where nothing else can be tried.
    `self.conda.installfail.*` reads the lock folder and the console text at the next provider's start.
  - **Classify a `:die` by what the call itself does to a run that goes on, not only by what follows it** (Item 46 Batch 4). The
    first pass called six sites "benign" because the code after them is harmless (a helper file that could not be written, a
    copy of `.condarc`), and left them: the `:die` is still a lock release, a forced state `error` and a key press in the middle
    of the run. A failed write of something the run can do without is a `[WARN]` plus the goto or flag that makes the later code
    read the skip (`HP_PREP_UNAVAILABLE`, `:visa_detector_unwritten`); it is `:die` only where nothing useful can follow. Give the
    skipped feature a visible consequence in the log (the VISA check says "skipped", never "no import found"). A row for such a
    site needs a control next to it, because "no key press" and "lock held" are only meaningful against a run that has them
    (`self.softfail.control.*`). A fix that adds a state `error` on purpose (the dependency-list copy) says so in the row's
    expected state, so the contrast with the other rows is asserted and not assumed.
  - **`:warn_build_incomplete`** is a non-pausing sibling of `:die` for the 3 PyInstaller-build-
    failure sites reached only AFTER the Nuitka fallback has ALSO failed, where genuinely useful
    verification work still follows (interpreter-fallback verification decides real
    success/failure). Sets `HP_BOOTSTRAP_STATE=error` but skips `:die`'s pause/`:release_lock`/
    `:write_status` (all premature there). Not every `:die` site qualifies -- classify
    doomed-vs-not-doomed before converting a new one (see CLAUDE.md's Item 46 / the plan doc it
    references).
  - **`:die` already `pause`s BEFORE its own `exit /b %RC%`** on the real-interactive-user path
    (`if not defined HP_CI_LANE`) -- so the commonly-cited risk of converting `:die` to a genuine
    halting `exit` ("closes the console before the user reads the message") does NOT actually
    apply; the pause already ran first.
  - **Two independently-tracked "exit code" concepts, do not confuse them**: the real OS-level
    process exit code (currently always 0 for nearly every `:die` site, since most fall through to
    `:success`'s unconditional `exit /b 0`) vs. the self-reported `exitCode` JSON field in
    `~bootstrap.status.json` (from `:write_status`'s `%RC%` argument, entirely independent,
    written to disk BEFORE `:die`'s pause/exit lines run). This is a deliberate signal-separation
    design ("did the bootstrapper run to completion" vs. "did the product succeed"). A full sweep
    (2026-08-18) found exactly ONE currently-gating test that hard-asserts the OLD always-0
    behavior as its own pass condition: `tests/selfapps_entrysmoke_no_interpreter.ps1:171`. **A
    future `:die`-halts-the-process change must update this test's contract deliberately** (or
    justify exempting it) and re-sweep for any new such assertion added since -- do not discover
    the breakage via a red CI run.
- **PowerShell adjacent traps:** `-or`/`-and` outside a conditional are parsed as parameter names
  ("parameter name 'or'"); `tools/check_delimiters.py` flags these, correctly tracking multi-line
  continuation (backtick, trailing `-and`/`-or`, an already-open bracket) so it doesn't
  false-positive on valid multi-line PowerShell. Multi-line `run:` PowerShell in YAML interacts
  badly with quote nesting -- run `actionlint` on changed workflows.

---

## A skipped test section is invisible to every "no red row" gate, and a step that maps exit codes to success undoes an upstream `exit` fix (Item 84)

Two bugs of one shape. (1) `run_tests.bat` ran the self-test scripts only after a harness exit of 0, so one red
`batch.*` row removed all their rows, and a gate that fails on `pass:false` cannot see a row that was never written.
Any conditional around a test section needs a does-it-run check beside it (here: the summary file is deleted before
the script and must be rewritten by it). (2) The CI step around `run_tests.bat` exited 0 whenever the root status said
`no_python_files`, true in every lane, so the `exit 1` statements added to `selftest.ps1` months earlier (see the
closed backlog) never reached the job and the comment claiming they did was false. A mapping that makes sense for one
runner (the bootstrapper on an empty folder) becomes a blanket swallow when the step is reused for another script:
before trusting "this exit code gates the lane", find the step that reads it and read its last line. Both were found
by reading the job log of a red run (`Static test exit code: 1` followed by `Runner rc=1 ... mapping to SUCCESS`),
not by any test; the step conclusion in the Actions API is the quick check (`gh api .../jobs`, step `conclusion`).

Two follow-ups from the same fix. (3) **A selfapps script that runs a native command and does not end with its own
`exit` hands that command's last exit code to the job**, because the pwsh step appends `exit $LASTEXITCODE`: the
contract script's last scenario runs a `run_tests.bat` copy that exits 1 on purpose, and the step failed on all eight
lanes with every row green (and the "Enforce NDJSON failures" step behind it was skipped). End such a script with
`if (a row is red) { exit 1 }` and `exit 0`; `tests/test_run_tests_step.py` pins that for the contract script
(`tests/selfapps_pvw_overrides.ps1` also ends without one and is fine only because its last command leaves 0). (4) **A
file used as proof that a section completed must be checked as deleted, not only requested deleted**: `del` failing
on a file another program holds open left the old summary in place, and it passed for this run's (`FileShare.Read`
reproduces it on a Windows runner). Prove a gate's failure path with a deliberately red row on a throwaway commit and
read the job steps and both NDJSON files of that run, then revert the row with a new commit.
(5) **The general fix is a list of rows that must exist, checked by the gate itself** (Item 98,
`tests/expected_rows/<lane>.txt`, `tools/check_expected_rows.py`): a gate that only reads `pass:false` rows is blind to
every absent row, whatever the cause (a crash before the first row, a parse error, a step that stopped running, a
conditional that went false). Rules that kept the list honest: take it from rows that appeared in EVERY one of several
green runs of that lane (a conditional row must not be listed); list ids, not counts (a count hides one row replaced by
another); do not list what the code does not always write; a lane's own declared infrastructure skip
(`self.cache.corrupted`) waives that lane only and the report says so; the check starts from a failing exit code and a
cleared `$LASTEXITCODE`, because a missing python leaves the aggregator's stale 0 behind; a removed or renamed row
must leave the list in the same change (a unit test checks the lists against `docs/agent-ndjson.md`). Prove it the
same way as any gate: one throwaway id nobody writes, read the red run, then remove it.
(6) **A list built once drifts, and a file the harness rewrites needs its own list** (Items 103 and 104). Within a week of
Item 98 a PR added 10 rows to two lanes and no list named them (Item 103), and the first lists could not see the rows of
`run_tests.bat` at all, because `harness.ps1` deletes the file the pre-harness snapshot was taken from and writes a new one
(about 119 ids per lane, Item 104). Rules: when a gate reads a file that a later step rewrites, snapshot the file after the
last writer and give that snapshot its own artifact, list and exit code; a second check that follows a first in one
PowerShell step must clear `$LASTEXITCODE` and start from its own failing value (`$postRc = 2`), or the first check's 0 answers
for a second that never ran; and an invariant such as "no id in both lists" needs the exception written down where it comes
from (`selftests.ps1` runs twice per lane, so its four rows belong in both; the first version of the unit test forbade any
overlap and the freshly generated lists failed it). Generated lists come from the artifacts of runs that contain every row
the PR knowingly added; read the generator's id counts against the previous lists before committing them.

---

## `"$var:text"` inside a double-quoted PowerShell string is a scope-qualified-variable parse error, not string interpolation followed by a literal colon

`"...$scenario: run_setup.bat not found"` looks like interpolation-then-colon, but PowerShell's
tokenizer reads `$scenario:` as a SCOPE-QUALIFIED variable attempt (`$scope:name`, same syntax as
`$env:VAR`) -- any bare `$name` immediately followed by `:` and non-identifier text is a
`ParserError`. This is a PARSE-time error, so the ENTIRE `.ps1` file fails to load -- not a
runtime exception in one function; every row the file emits is simply ABSENT from a CI artifact,
easy to misdiagnose as "never wired up" instead of "the file never parsed."

**Fix: `${scenario}:` (curly-brace delimiting)**, not string concatenation. Applies to ANY
interpolated variable immediately followed by `:` in a double-quoted string.

**This shipped and broke all 8 CI lanes of a PR because the sanity sweep's own PS parse check
silently discarded parse errors** -- `[...]::ParseFile($path, [ref]$tokens, [ref]$errors)` reports
errors via the `$errors` out-parameter, not a catchable exception; passing `[ref]$null` for it (as
both CLAUDE.md's inline sweep block and `tools/run_sanity_sweep.sh` did) silently discards every
parse error, and `try/catch` around the call does not catch them either. **Rule: any future
`[...]::ParseFile(...)` call in this repo's tooling must capture and check the errors
out-parameter -- never pass `[ref]$null` for it.**

---

## Windows `move` onto an existing destination: atomic replace for FILES, silent NESTING for DIRECTORIES

For a same-volume FILE `move /y` onto an existing destination, the operation is atomic (fully
replaces, source consumed) or fully fails (both untouched) -- so checking whether the SOURCE is
now gone reliably tells you the move succeeded (`:offer_optimized_build`'s pattern).

**That reasoning does NOT carry over to a DIRECTORY move.** A directory `move` onto an existing
destination silently NESTS the source inside it (`move srcdir destdir` where `destdir` exists
produces `destdir\srcdir\...`) -- neither "check destination" nor "check source gone" detects
this: if a preceding `rd /s /q` fails to fully clear the destination (a lock), the subsequent
`move` nests rather than erroring, so both checks read false-success.

**The only reliable fix for a directory swap: verify the PRECONDITION (destination actually
cleared) before attempting the move**, not the move's outcome afterward -- gate `move` itself on
`if exist "%DEST%" goto :skip_move_this_attempt` right after the `rd`, so `move` only ever runs
onto a confirmed-nonexistent target (`:embed_swap_retry`'s pattern). **Rule of thumb: before
reusing a Windows move/swap verification pattern proven for a FILE on a DIRECTORY (or vice versa),
re-derive the semantics explicitly** -- do not assume the same post-condition check transfers.

---

## A single trailing backslash before a closing quote silently corrupts a subprocess argument

Any native Windows console app's C-runtime argv parser (`CommandLineToArgvW`-equivalent) collapses
N backslashes immediately followed by `"` to `N/2` literal backslashes -- if N is ODD, the trailing
backslash escapes the quote instead of closing it, silently merging that argument with whatever
text follows into corrupted garbage. No error, no crash -- it just quietly never works. Confirmed
in two independent real instances: `findstr /C:"%WINDIR%\"` (odd count, never matched a real
target) and `~dll_bundle_scan.py` called with `"%HP_PY_DIR%"` (from `%~dpI`, always one trailing
backslash) immediately followed by another quoted argument (silently merged two args into one,
making a real, present DLL always report "could not locate").

**Rule: never let a `%VAR%`-expanded value that might end in `\` sit immediately before the
closing `"`** in any subprocess argument. Double the trailing backslash defensively
(`%WINDIR%\\"`, or a dedicated `_ARG` copy with one appended backslash), or restructure so the
closing quote is never adjacent to a variable-derived trailing backslash. This is a genuinely
general rule about Windows argv re-parsing, not specific to any one native executable.

---

## `:log` echoes UNQUOTED -- never route shell metacharacters through it

`:log` does `set "MSG=%~1"` then `echo %date% %time% %MSG%` -- echoed **unquoted**. A `<`/`>`/`|`/
`&` in `%MSG%` is parsed as a redirection/pipe operator at execution time, corrupting the log line
and/or creating a stray file. **Rule: never pass a value containing `<`/`>`/`|`/`&` into `:log`.**
If you must surface such a value, forward it only through a tightly double-quoted argument to the
actual command, and log a separate operator-free display string instead (e.g. `HP_UV_PY_REQ`,
quoted at the uv call site, vs. `HP_UV_PY_DISP`, safe for `:log`).

**Literal text is checked (`tests/test_conda_update.py`)**: no message handed to `:log`, `:die`, `:handle_conda_failure` or
`:warn_build_incomplete` may hold `<`, `>`, `|` or `&`. The conda base update's two messages did for months
(`< 30 days` read a file named 30 and printed nothing, `>=30 days` wrote the line into a new file named `30` in the
user's folder), because no lane ran that block. Write "less than" and "or more" in words.

**Deferred tech debt -- do NOT "fix" `:log` globally with delayed expansion.** Blocked by three CI
static checks (`batch.delayed.off`, `batch.delayed.enable_absent`, `batch.bang.scan` -- no `!` in
live batch lines), which exist because process-wide delayed expansion previously caused
`!`-collision pain. A global fix is its own isolated task that must also revisit those checks.

**Concrete unresolved instance, accepted risk**: `%HP_ENTRY%` is echoed unquoted at 4 call sites
(a filename with `<`/`>`/`&`/`|` would mis-parse -- requires a crafted drag-and-drop filename, not
a common vector); 3 of those 4 are also `call :log "..."` invocations, exposed to the second hazard
below too. Blocked on the same global `:log` rework.

**A second, independent hazard: `call :log "..."` triggers cmd.exe's OWN second expansion pass, so
`%`/`^` are just as dangerous as `<`/`>`/`|`/`&`.** `call` re-scans its own already-substituted
command line a second time before invoking the target. If a value's CONTENT happens to contain
text shaped like `%OTHER_VAR%` (captured external text -- a build-tool warning, not a literal
source reference), the caller's normal substitution inserts it first, then the SECOND `call`-scan
finds and expands `%OTHER_VAR%` too, potentially leaking an unrelated env var (a CI secret) into
`:log`'s output. **Rule: any display-only sanitization protecting a `call`-based subroutine's
unquoted internals must ALSO strip `%` and `^`, not just `<`/`>`/`|`/`&`.**

**To strip a literal `%`/`^` from a batch variable, do NOT use cmd.exe `:search=replace`
substitution** (`set "VAR=%VAR:%%=_%"` looks like a natural extension of the FOR-loop `%%i`
escaping rule but silently produces an EMPTY value instead) **and do NOT build the replacement
inside a `-Command` string that shares a cmd.exe logical line with any real `%VAR%` reference**
(cmd.exe pairs `%` characters via a left-to-right whole-line scan with zero quote-awareness -- a
lone unpaired `%` inside PowerShell text can pair with a real `%LOG%`/`%TEMP%` reference instead,
silently deleting everything between them; an EVEN total `%` count is NOT proof of safety, since
two lone `%`s can pair with EACH OTHER instead of each correctly pairing with a real reference).
This exact code path got "fixed" wrong THREE times in a row before landing on the actual fix,
each miss only caught by a live-`cmd.exe`-executed CI fixture, never by reasoning alone (full
trace: `docs/agent-closed-backlog.md`). **Final, correct fix: stop generating cmd.exe-unsafe
`-Command` text at all.** The moment a PowerShell one-liner needs to build or contain a literal
`%` or `^` (not just read an existing `%VAR%` the caller already substituted), use a real emitted
`.ps1` file invoked via `-File` (env-var names and output paths as plain argv) instead of
`-Command` -- removes cmd.exe's tokenizer from the equation entirely. See "PowerShell helpers:
prefer an emitted `.ps1` file" below.

---

## Provider-cascade dispatch is goto-based on purpose (parse-time expansion)

`:provider_cascade` routes via one-line `if /i ... goto` statements, never a big parenthesized
`if (...)` block -- inside such a path, `set "HP_ENV_MODE=conda"` then reading `%ENV_PATH%`
built from it in the SAME parenthesized block would read the OLD (pre-`set`) value (parse-time
`%VAR%` expansion, the classic drag-and-drop-empty-filename bug class). Splitting into
goto-reached labels means each `set`/read happens on a freshly parsed line. The identical bug
class also hit `%ERRORLEVEL%` (not just ordinary variables): reading `set "HP_SMOKE_RC=
%ERRORLEVEL%"` INSIDE a parenthesized `else ( ... )` clause froze it to whatever preceded the
dispatch (almost always `"0"`), so a genuinely broken cached EXE was never discarded via the
non-interactive CI branch. **Rule: any time a diff wraps a previously-top-level "launch a process,
read `%ERRORLEVEL%`" sequence inside a NEW `if (...) else (...)` block, stop and check whether the
read is safe** -- it produces no error, only a silently wrong captured value. If you refactor a
goto-dispatch cascade into nested blocks, re-verify every `%VAR%` you read was not `set` earlier
in the same block.

Two more cascade gotchas: `if defined VAR`/`if not defined VAR` are runtime checks (safe inside
blocks); `%VAR%` substitution is parse-time (not safe) -- per-tier no-retry guards use `if defined`
for exactly this reason. `:log` cascade messages say "uv to conda," never "uv -> conda" -- a `>`
is parsed as a redirection and silently eats the log line.

---

## A second `if` on the same line as an `else if` captures every later `else` (cmd dangling else)

`) else if "%MODE%"=="conda" if defined CONDA_BAT (` looks like one condition with two parts, but cmd
parses it as `else if A (if B ( ... ) else if C ( ... ) else ( ... ))`: the later `else` branches bind to
the NEAREST `if`, which is the inner `if defined`. Whenever `A` is false the whole inner statement,
including those branches, is skipped, so no branch runs and nothing is logged. This hid the warnfix
repair dispatch's venv, embed and system branches for the file's whole life after Item 36's review fix
(two uv-lane rows were red for it, CLAUDE.md Item 35). **Rule: never put a
second `if` on the same line as an `else if` inside a chain. Compute the combined condition into a flag
first (`set "FLAG="`, then `if A if B set "FLAG=1"`) and test `if defined FLAG`.** The symptom is a log
that says an action is starting and never says it ran; a row that counts "started" markers against
"attempted" lines (`repairWithoutAttempt` in `self.cascade.exec`) catches it. **Mechanically enforced**:
`tools/check_delimiters.py`'s `_check_bat_else_if_second_if` flags the shape (the system branch of that
dispatch has no gating row, so the shape is pinned rather than each branch); tests in
`tests/test_check_delimiters_import.py`.

---

## A declined/failed fallback tier must clear its own "selected provider" variable, not just return failure

`:try_system_fallback` set `HP_PY=%HP_SYS_EXE%` BEFORE the REQ-014 consent gate (ready to use
immediately on accept), but on either failure exit after that point it returned without clearing
`HP_PY`. Combined with `:die`'s call-frame-only-return quirk, the leaked, non-empty `HP_PY`
silently satisfied `:after_env_mode_selection`'s `if not defined HP_PY` guard -- the bootstrap
built and ran using the STALE interpreter path from the declined/failed attempt, reporting
`state=ok` out of a scenario where every real provider had failed or been declined. **Rule for any
fallback-tier subroutine that sets a "selected provider" variable speculatively before a gate that
can still decline**: every failure/decline exit after that point must clear the variable back to
its pre-tier state -- a failed subroutine must leave no trace of its attempt in shared state, since
callers may (and routinely do, via the `:die`-continues quirk) proceed past a declared failure
using whatever is left behind. (`:try_venv_fallback`'s `:venv_canary_fail` had the identical latent
bug, fixed the same way.)

---

## Env-var flags are scaffolding, not intended run paths (REQ-019)

The intended run paths are double-click and drag-and-drop with NO environment variables. Every
`HP_*`/`PVW_*` variable is test/CI/super-user scaffolding. **No Prime-Directive outcome may depend
on a user setting one, and the ABSENCE of a flag must never block a fallback tier that gets the
code running.** A flag may ADD diagnostic/CI behavior or a super-user override, or DISABLE/skip an
optional step (absence == full behavior) -- but an opt-in flag must never be the GATE for a
behavior the Prime Directive needs. (Bit us once for real: system Python was hard-gated behind
`HP_ALLOW_SYSTEM_FALLBACK==1`, a flag a double-click user never sets, making the last-resort tier
unreachable by default -- fixed by gating solely on the REQ-014 consent prompt, deprecating the
flag.) **When auditing, treat any `if "%HP_...%"=="1"` that ENABLES a Prime-Directive behavior as
a bug**; flags should only suppress, divert for tests, or add super-user overrides.
`HP_FORCE_CONDA_ONLY` (CI diagnostic) and `HP_OFFLINE_MODE` (auto-set by the connectivity check)
and `HP_SKIP_*` (disable-only) are all correctly scoped as suppression-only. **Standing directive:
re-run this specific check whenever a new `HP_*`/`PVW_*` flag is added** (see CLAUDE.md's
"Periodic Maintenance Checks" for the cadence).
The mechanical half is now enforced by `tests/test_flag_inventory.py` (every `HP_TEST_*` hook the batch
reads is named by a test or workflow, README env-table flags exist in code, `PVW_*` overrides are
documented); whether a flag *enables* a Prime Directive behavior still needs a human reading.

## CI-safe interactive gates: echo the prompt, then resolve the answer

Any `set /p` consent prompt reachable on a non-interactive CI path must be CI-safe or it hangs.
Established pattern (`:cascade_consent_gate`, `:system_python_consent_gate`):
1. **Echo the exact prompt string unconditionally** (a plain `echo`, not via `:log`) so prompt
   assertions see it even when input is skipped.
2. Branch: `if defined HP_TEST_<X>_ANSWER` (deterministic override, checked FIRST so an explicit
   `Y` can accept even in CI) `else if defined HP_CI_LANE` (auto-decline, no `set /p`) `else`
   interactive `set /p`.
3. Keep accept/decline log lines verbatim -- static and behavioral tests match them.

**`:cndf_prompt_loop` (REQ-013 connectivity-retry) is a DELIBERATE EXCEPTION to step 2's
`HP_CI_LANE` auto-decline -- verify before "fixing" it like every other gate.** It uses
`HP_TEST_CNDF_ANSWER` plus `HP_NONINTERACTIVE` auto-decline, but NOT bare `HP_CI_LANE`,
because three existing regression tests deliberately run this exact gate under `HP_CI_LANE=test`
while piping real Y/N answers via stdin to exercise the interactive Y-then-N retry loop -- a
mechanism a static override CANNOT replicate (the same env var would answer identically on both
passes, infinite-looping on `Y`). Adding a bare `HP_CI_LANE` auto-decline here would silently break
all three by bypassing `set /p` before it reads the piped stdin.

**A gate added in front of behavior that scenarios already exercise declines every one of them, in every CI lane (Item 97).**
The question in front of the `--hidden-import` repair loop (`:hidden_import_consent`) would have made
`selfapps_hidden_import.ps1`, `selfapps_hidden_import_exhaust.ps1`, `selfapps_exedyn_fail.ps1`, `selfapps_layered_e2e.ps1` and
the `repaired` scenario of `selfapps_hint_norerun.ps1` decline the repair (every lane is non-interactive) and read a failed check
as their final result, with rows going red on lanes nobody was working on. Find every script that reaches the gated code by
grepping `tests/` for the log lines it produces (`[REPAIR][HIDDEN_IMPORT]`), give each the gate's test answer around its bootstrap
call (`HP_TEST_REPAIR_ANSWER=Y`, restored in `finally`) in the same change, and list them in the interconnect entry so the next
scenario author knows. A second lesson from writing the red tests first: their "each rule can fail" mutation cases must run on a
SYNTHETIC good fixture (`GOOD_BATCH` in `tests/test_repair_consent.py`). Mutating the real file, which does not have the block
yet, made every mutation case fail for the wrong reason (nothing to mutate), which proves nothing about whether a rule can fail
and hides which tests are red for the right reason.

---

## GitHub Actions data-passing hazards

**Never pass data >32 KB through a step's `env:`** -- overflows Linux's `execve` ARG_MAX (bit this
repo at ~168 KB base64 passed via `INVENTORY_B64`). Write to a file in `$GITHUB_WORKSPACE` and read
from disk instead.

**`download-artifact@v6`'s `merge-multiple: true` silently overwrites same-named files** (seen on v6;
the v7 and v8 release notes list no change to it, so treat it as still true) when a
step downloads MULTIPLE artifacts matching a `pattern:` and each zips a file with the SAME local
filename -- only the LAST-downloaded artifact's content survives, no error anywhere. Bit this repo
twice (an NDJSON cross-check silently degraded to 1 observed lane instead of 8+; `selftest-gate`'s
verdict aggregation silently limited to whichever single lane survived). **Fix: drop
`merge-multiple` entirely** -- without it, each matched artifact lands in its own
`<path>/<artifact-name>/` subdirectory, so no collision is possible; every consumer already reads
via a recursive glob, so no other code change is needed. Safe to keep `merge-multiple: true` only
when the step downloads a SINGLE artifact by exact `name:` (no `pattern:` matching several). Before
setting it on any new multi-artifact download, trace the matching uploads and check whether their
`path:` is the same local filename across all of them.

**A `pwsh` `run:` block's own final `$LASTEXITCODE` becomes the step's exit code, even after later
PowerShell-only lines that never touch it.** GitHub Actions appends its own `exit $LASTEXITCODE` to
the end of every `pwsh`-shell block -- if the block invokes an external script via `&` that exits
non-zero, `$LASTEXITCODE` stays set through any number of later pure-PowerShell lines, so the step
(and job conclusion) can silently fail on that exit code even when the author only meant to capture
and act on it programmatically. **Rule: the moment a `run:` block invokes an external script/
command via `&` and captures `$LASTEXITCODE` to branch on programmatically (rather than letting
that failure genuinely fail the step), explicitly control the step's own final exit status at the
end of the block** (an explicit `exit 0`, or reset `$LASTEXITCODE`) -- do not assume "the script's
result is just a variable I read" is enough.

**A step output written at the END of a `pwsh` step is lost when anything before it throws (Item 100).** GitHub's pwsh shell
runs with `$ErrorActionPreference = 'stop'`, so the first failing cmdlet (a `New-Item` on a full disk or a refused name) ends the
step and the `echo "NAME=value" >> $env:GITHUB_OUTPUT` lines below it never run; every later step that reads
`steps.<id>.outputs.NAME` then gets an empty string, which in bash turns `"${DIR}/x"` into `/x`. `publish_diag`'s "Prep site
directories" did exactly that for the Pages publish. **Rule: compute and write every output whose value does not depend on the work
itself (paths, ids, short shas) FIRST, then do the work.** A job that must survive a failing step gets nothing from `if: always()`
on its later steps if the values they read were never written. `tests/test_publish_diag_prep.py` shows the test shape: run the
step's own text through `pwsh` with `$ErrorActionPreference = 'stop'`, once with an input that makes the work fail (a path
component of 300 characters is refused on Linux and Windows) and read `GITHUB_OUTPUT`; keep the old step as a harness check that
must lose its outputs on that input, so the test cannot go quiet.

**A job's `timeout-minutes` is a sum, and a retry's `sleep` and a step's own default timeout are terms in it (the Pages publish, run
`42384855330`).** `publish_diag` deploys the Pages artifact up to three times with a wait between. `actions/deploy-pages` gives up
on one attempt after its `timeout` input, which is 600000 ms (ten minutes) when nothing sets it. The Pages backend left attempts 1
and 2 running until that limit (606 s and 604 s), the 20 minute wait began about 22 minutes in, and the job's 40 minute limit
cancelled it in the middle: the job ended as cancelled and attempt 3 never ran (worst case about 54 minutes against 40). Rules:
(1) a job that retries holds the arithmetic (about 5 minutes of setup + every attempt's timeout + every `sleep`) at or below
`timeout-minutes`, and `tests/test_pages_deploy_budget.py` reads the workflow text and adds it up; (2) every attempt sets its
`timeout` itself, so the action's default is never silently a term in the sum (the test names a step that sets none); (3) when
attempts are likely to hang to their limit, shorten the early ones (now 5, 5 and 10 minutes with waits of 30 seconds and 10
minutes, about 36 minutes) rather than lengthening the job. The step that gave up is `continue-on-error`, so the job's own
conclusion hid the cut for a while: a "cancelled" `publish_diag` with a long `Wait before Pages deploy retry` step is this case.

**Never use "Re-run failed jobs" on a run of `batch-check.yml`.** It re-runs `publish_diag` too, which uploads a
second artifact named `github-pages` to the same run, and `actions/deploy-pages` then fails with "Multiple artifacts
named github-pages" (PR #488, run `39004972181`). The red `Publish diagnostics to Pages` job is a CI-mechanism
failure, not a code defect, and the next push publishes normally. To get a fresh answer for a flaky lane, push a
new commit instead. The step conclusion alone also misleads on the `uv` lane: its interactive step is
`continue-on-error`, so a re-run showed a green step while the artifact still held the same red row. Read the row.
Since the aggregate gate became real, a provider hiccup in ANY lane holds the PR: on PR #513 (run `41074512594`)
conda-forge answered `502 Bad Gateway` to the one `conda install --dry-run` of `tests/selfapps_reqspec.ps1` in the
`justme-test` lane, nine rows and the aggregate went red, and every other lane had the row ids and counts of the
previous full run. The answer is the next planned commit on the branch (or the merge of main), with one PR comment
that names the check and the cause; never an empty commit and never a re-run.

**A push that cancels the previous run of `batch-check.yml` leaves a red "Aggregate self-test verdicts" on the superseded
commit** (since Item 35 C6 made the gate real; run `40143017186`, head `896a1b9`, superseded by `9136983`). The gate job
is `if: always()` so it still starts, the cancelled lanes wrote no verdict, the aggregator fails closed, and the enforce
step runs (it was not skipped by `!cancelled()` in that case). That red belongs to the old commit and is not a finding
about the PR: the PR page shows the checks of its current head, so read the run of the head, never the check event of
an older sha.

---

## Pass a switch to a PowerShell script with a hashtable splat: an array splat hands `-Name` over as a positional string (Item 95)

The cache lane's "Validate restored conda binary" step built `$exactArgs = @('-ExactHit')` and called
`& .\tools\ci_cache_selfheal.ps1 -CondaDir '...' @exactArgs`. Splatting an ARRAY passes its items as positional values, so
the script was offered the string `-ExactHit` as a value, had no positional parameter left (`-CondaDir` is bound by name),
and PowerShell stopped with `A positional parameter cannot be found that accepts argument '-ExactHit'`. GitHub's `pwsh`
shell runs with `$ErrorActionPreference = 'stop'`, so on every EXACT cache hit (`cache-hit` is `'true'`, the ordinary case)
the step died before the health check ran, and `continue-on-error: true` plus the trailing `exit 0` kept the lane green:
the exit-1 branch of `tools/ci_cache_selfheal.ps1` (a corrupted exact-key restore) could not fire. A miss and a prefix
match pass no switch, so those runs were fine. **Rule: pass a switch or a named parameter to a PowerShell script with a
hashtable splat (`$extra = @{ ExactHit = $true }`, then `@extra`); an array splat is for native executables, which receive
the text as argv.** (A script or function whose `param` block has no `[Parameter()]` or `[CmdletBinding()]` attribute
swallows the stray value into `$args` without an error, which hides the bug the other way round.)
A step that is informational by design (`continue-on-error`, `exit 0`) cannot show that its body ran, so it needs a test
that runs the body: `tests/test_cache_health_step.py` (inside `self.pytest.unit`) runs the real step text
through `pwsh` the way the runner does against a stub with the real script's parameter block, and fails the repository if any
workflow, `tools/` or `tests/` file splats an array into a call of a `.ps1` file. Reproduce locally (single quotes
around the whole command, or bash expands the `$` names): `pwsh -Command 'function f { param([Parameter(Mandatory = $true)]
[string]$A, [switch]$S) "S=$($S.IsPresent)" }; $x = @("-S"); f -A 1 @x'` fails with the positional-parameter error, and
`$h = @{ S = $true }; f -A 1 @h` prints `S=True`.

---

## A bot config with one unknown option is rejected as a whole, and its only error is a check run on a pull request that touches it (Dependabot, Item 90)

`.github/dependabot.yml` was added 2026-08-17 with `open-pull-request-limit: 5`; the option is
`open-pull-requests-limit`. Dependabot validates the file against a schema that allows no extra properties. Its options
reference never mentions invalid options, so the evidence is the check run's text below and ten weeks without a single
pull request or `dependabot/*` branch while six of the nine pinned actions fell one or two majors behind: the one unknown
key left it with no usable configuration. Nothing a session reads showed it. The page that lists Dependabot's update
jobs and their errors is in the repository's Insights, which a session cannot read (`docs/open-questions.md` once asked
the maintainer to look). The only error text a session can reach is a failed check run named after the file, "Your
.github/dependabot.yml contained invalid details", with `The property '#/updates/0/' contains additional properties
["open-pull-request-limit"] outside of the schema when none are allowed`; Dependabot posts it on a pull request that
touches the file. It is not a required check and no workflow reads it, so it stayed red and unread until PR #513 edited
the file's comment.

**Rules:** (1) a configuration for a service that nothing in CI exercises needs a test of its own:
`tests/test_dependabot_config.py` reads the file as text (the pytest step installs no YAML library) and holds its keys
to the option names of Dependabot's options reference, inside `self.pytest.unit`, which the aggregate check gates.
(2) "The service has never produced anything" is a reason to list the check runs of the commit that last touched its
file before asking the maintainer to look at settings: `gh api repos/<owner>/<repo>/commits/<sha>/check-runs` with
`.app.slug` and `.output.summary` shows a third-party app's verdict. (3) When Dependabot gains an option this repository
wants, add its spelling to the test's list in the same change, because the list is what catches the next typo.

---

## A row whose premise is the runner's own network turns a runner blip into a red aggregate check

`self.ux.connectivity.online` drives the product's reachability check against the runner's live network and passes on the
"internet reachable" line. In run `41034407669` the `uv-dl-fallback` runner had no internet for a moment ("no internet
detected (ICMP and HTTPS check failed)" within about a second, after the product's own two pings and two curls), the row went
red, and with the aggregate gate real that holds a PR whose diff touches none of it. **Rule: for a row whose premise is
external (the runner has network), verify the premise inside the row and repeat the scenario only when the product itself
reports the premise failing** (here the offline line; up to three runs, 20 seconds apart), keep the pass condition on the last
run's real result so a network that stays down stays red, never retry an outcome with neither line (a real failure), and record
`attempts` in the row. Do not "fix" it with `pass:true` plus a flag, and do not use "Re-run failed jobs" (duplicate Pages
artifact, see the GitHub Actions entry): the fix is a new commit. `tests/test_connectivity_online_retry.py` pins the shape.

**A scenario's premise can also be broken by an earlier scenario's fallback in the same job, not only by the network.** Run
`43608572893` (PR #531, `real` lane): `~envsmoke` could not download uv from github.com ("uv: all download URLs failed"),
fell back to conda and really installed Miniconda into `C:\Users\Public\Documents\Miniconda3`, the runner's shared location.
Twenty-five minutes later the four `self.embed.version.*` rows found a Miniconda there, so the main flow computed `PYSPEC`
itself and the embed tier never printed its own "a Python version request was found" line, which each row requires. The
product was right (the swap happened and the program ran under the requested minor, `appLine`/`dlls` in the details), the
row's premise (no uv, no Miniconda: the chain the README names for this tier) was not true any more, and a PR whose diff
touched none of it was held. The `installfail` scenarios already point `PUBLIC` at a scratch folder; a scenario that assumes
"no Miniconda" must do the same, and a row that fails on a log line while its other details are right should say which
premise it needs (`requestLog` false with `swappedLog` true is this case). Fixed by Item 120: every bootstrap of
`tests/selfapps_embed_version.ps1` gets its own empty `PUBLIC` (`<work>_public`) from its launch file, the launch file records the
`PUBLIC` the bootstrap saw (`~embver_public.txt`), all five rows require it, and the fifth row (`self.embed.version.isolated`) puts a
decoy Miniconda in the PROCESS `PUBLIC` and requires that its `conda.bat` was never called. The first run of that row against the
unfixed script (run `43685182910`, real lane) was red for the right reason: the decoy's `conda.bat` was called once (`python -V`),
`publicSeen` was the decoy folder, no request line and no embed provider line. A scenario that must not see something the runner
may hold proves it with a planted copy of that thing, not only by running where it happens to be absent.

**A row that is green only while nothing before it has failed is not hermetic, however long it was green (Item 123, run
`44708489835`, PR #537).** `self.sysbuild.accept` builds an EXE with a private virtual environment standing in for the system Python and
passed on its first run (`43740185058`). The bootstrapper puts `%PUBLIC%\Documents\Miniconda3` (and its `condabin`, `Scripts` and
`Library\bin`) first on `PATH` whether or not the folder exists, and the system tier takes the first python that `where python` finds. In
`44708489835` the uv acquisition had failed in an earlier scenario of the same job (`~envsmoke`, the runner-image problem of Item 127), the
bootstrapper had fallen back to conda and installed Miniconda into the runner's shared `C:\Users\Public`, and the system tier took that
one: the interpreter line named `C:\Users\Public\Documents\Miniconda3\python.exe` and the row was red for that alone, with the product,
the build and the EXE fine.
**Rule: a scenario that assumes "no Miniconda" or "the first python on `PATH` is the one I made" runs with a `PUBLIC` of its own (an empty
folder next to its work folder, removed and made again before the run), records the `PUBLIC` the bootstrapper saw in a file, and has a judge
that requires that value to be that folder (case blind) and says what was seen and what was expected.** Writing the record and the judge
first, without the `set` line (commit `66891f9`, run `44799268601`), showed the judge red for the right reason: the launch file recorded
the runner's own Public folder and not the run's folder, and the interpreter line did not name the private venv. The same fix pattern, a
record of what the bootstrapper saw, is what made `self.embed.version.isolated` possible (Item 120); copy it for the next scenario instead of
trusting that the runner is clean.
---

## A conda call that talks to conda-forge needs one bounded retry, and a 502 on the sharded repodata path does not look like a conda error (Item 92)

Run `41074512594` (PR #513): the first conda dry run in `tests/selfapps_reqspec.ps1` (justme-test) exited 1 on one
`502 Server Error: Bad Gateway` for a repodata shard, the install and the other dry run in the same run worked, and nine
`reqspec.*` rows plus the required aggregate check went red for a provider blip. conda's sharded repodata path does not
wrap the failure: the crash ends in `requests.exceptions.HTTPError: 502 Server Error: Bad Gateway for url: ...msgpack.zst`,
which holds none of `CondaHTTPError`, `Failed to fetch`, `timed out` or `ConnectionError`. **Rule: a script that runs a
conda command against conda-forge goes through `Invoke-CondaCommand`** (one more attempt after a short wait, only when
the output matches `$script:CondaTransientPattern`, never for a solver answer or a 404, at most two attempts, the first
answer and a one-line notice appended to the log), and the pattern is tested against real conda text in both directions
(`reqspec.retry.classify`, `tests/test_reqspec_retry.py`). The helper is proven with a stub command that prints the real
502 line (`reqspec.retry.once`, `.bounded`, `.nontransient`), because a live network can never be made to fail on demand.
Locally, the same helper runs under `pwsh` on Linux with a PowerShell function named `cmd` standing in for the native
command (a function shadows an external command), which is how the unit test checks the loop without Windows. A new raw
`cmd /c $...Command` that reaches the network must go through the helper; the unit test keeps a short allow list for the
local ones. Not covered by this: the product's own REQ-022 / `:conda_bulk_install` retry detection matches those four
terms with `findstr`, so the same sharded-path 502 would not be recognised as transient there; that is a product question,
not a test one.

---

## pipreqs reads with the locale encoding; Python 3.15 hides that unless a test forces it off

pipreqs 0.4.13 opens every `.py` with `encoding=None` (the locale encoding, cp1252 on Western Windows)
outside its try block, so ONE undecodable file aborts the scan with a bare `UnicodeDecodeError` and no
file name (Item 63). U+201D (bytes `E2 80 9D`, 0x9D undefined in cp1252) in a UTF-8 file is the
common trigger. **Python 3.15 defaults to UTF-8 mode (PEP 686)**, and uv's newest managed CPython is now
3.15, so on a lane that provisions 3.15 the same file scans cleanly and a regression test for this bug
silently proves nothing. Any CI scenario about locale-encoding behavior must set `PYTHONUTF8=0` and record
the interpreter's `sys.flags.utf8_mode` and `locale.getpreferredencoding(False)` in its row
and fail unless it reads `0 cp1252` (`self.pipreqs.encoding.*` does all three via `encodingOk`; the first
version recorded the value but passed regardless). Item 63 is closed; history is in
`docs/agent-closed-backlog.md`. A local Linux check proves nothing either: the C locale forces UTF-8
mode there, so reproduce with `PYTHONUTF8=0 LC_ALL=C PYTHONCOERCECLOCALE=0`.

**A tool's output file left over from an earlier run must be deleted before the tool runs, never trusted
afterwards** (PR #480). pipreqs exits 0 and the file exists is the success test, so an older
`requirements.auto.txt` that a failed write could not replace passed it and was installed as if this scan
had produced it. `del /f /q` first (it removes a read-only file too), and treat a failed write as a failed
scan that names the file. A temp folder that a tool deletes before and after use needs a per-run name
(`pipreqs_stage_<token>`), or two runs at once delete each other's. CI can hold a file open with
`[System.IO.File]::Open(path, Open, Read, FileShare.Read)` in the test process: reads still work, delete and
overwrite fail, which is exactly the "another program has it open" case. **A delete that failed must be
remembered**, not only a write that failed: a scan that then crashes in every attempt never reaches a
copy-back, so the leftover file passed every later check. Set the "untrusted" flag where the delete fails and
clear it only when a scan of this run writes the file. To reach a crash path in CI, make the tool's own
network call fail: `REQUESTS_CA_BUNDLE` pointing at a missing file makes pipreqs die in its PyPI lookup while
uv ignores the variable; the test must also read the traceback from the tool's log, or it can pass or fail
for a reason it never checked (`crashSeen`).

Two smaller rules from the same fix: **`str.isalnum()` is Unicode-aware**, so a sanitizer that must emit
ASCII for a batch echo needs `c.isascii() and c.isalnum()` (a file named with an accented letter slipped
through the first version of `~pipreqs_precheck.py`'s `safe()`); and **`findstr /c:"[WARN]"` without `/l`
may be read as a regex character class**, so use `/l` for any literal that contains `[`, `.`, `*`, `^`, `$`
or `\`.

---

## A tool that walks the project folder must leave out the folders the bootstrapper makes inside it

pipreqs 0.4.13 takes every folder name and `.py` file name it walks for a module of the program, so it leaves those
names out of the requirements, and it reads the imports of every `.py` it walks. `~embed_python` (the embedded Python
tier: pip, pipreqs and their vendored code) sits inside the program folder, so the scan added pip's own imports
(`HTMLParser`, `chardet`, `brotli`: the single atomic install then failed and nothing was installed) and dropped a real
import whose name the folder holds (`requests`). `requirements.txt` kept the junk, so the folder stayed broken, and a
later uv run read it too. A grep of a captured `~setup.log` for `pipreqs pre-check: ~` shows it. **Rule: a new folder
the bootstrapper creates inside the program folder goes on `HP_PIPREQS_IGNORE` (and the robocopy `/XD` list) in the
same change.** The other walkers (`autopep_merge.local_names`, `collect_submodules`, `detect_visa`) skip every `~` or
dot folder already; `tools/fast_check.ps1` still hashes `~embed_python`, which only costs time.

---

## `py_compile` is not a read-only check: it writes a `.pyc` and fails when it cannot

`python -m py_compile entry.py` writes `__pycache__\entry.cpython-*.pyc` next to the file. When that write is
impossible (a read-only folder, a locked-down machine, a plain FILE named `__pycache__`) it prints an `OSError`
and exits 1 for a perfectly valid program, and `:preflight_compile` reported "Your Python program has a syntax
error" for it (Item 83, REQ-021.4). When the write works it leaves the `.pyc` in the user's folder (REQ-021.5).
**Rule: to ask "does this parse", call `compile(source_bytes, path, 'exec', dont_inherit=True)` in memory**
(`tools/preflight_check.py`); catch `SyntaxError` (covers `IndentationError`, `TabError`, bad encodings) and,
before 3.12, `ValueError` for a null byte, and treat everything else as "could not decide, continue". Passing
bytes to `compile` honours a coding cookie and a BOM exactly as the interpreter does. Reproduce locally with
`touch __pycache__` in a scratch folder and `python3 -m py_compile good.py`. **Grep for every call site, not just the
one in the report:** the first CI run of the regression test failed at a second `py_compile` (the bootstrapper's own
`~find_entry.py` check), earlier than the entry check, and the row had no field that said so; rows for a bug class
should record which stage stopped the run, not only that it stopped.

---

## A retry that keys on error text only works for the texts it was written against; test it with the real text and a stub, not a simulated hook (Item 93)

`:conda_bulk_install` and the create flow search conda's output with `findstr` for four phrases. The 502 of run
`41074512594` printed `requests.exceptions.HTTPError: 502 Server Error: Bad Gateway`, which holds none of them, so the product
would not have waited and retried for a real user either. The existing hooks (`HP_TEST_FORCE_CONDA_NETWORK_FAIL`) could never
have shown it: they write the CondaHTTPError text themselves, so they prove the flow and not the detection. **Rule: a test of
text-keyed detection feeds it the text a real failure produced**, here by running the real code block from `run_setup.bat`
against a stub program that prints that text and counts its calls (`tests/selfapps_conda_transient.ps1`), with a control
scenario that uses the old wording so a broken harness is told apart from a missing phrase. Cutting a block out of the batch
file is cheap to keep honest: the unit test checks the cut labels exist once and that the block reaches only names the driver
defines. Two batch details from writing the driver: write `echo RC=%X% > file` with a space before the `>` (a digit directly
before `>` can be read as a handle number), and escape `<` and `>` as `^<` `^>` in an `echo` that prints a URL in angle
brackets. The phrase list now also holds `Server Error`; a 404 says `Client Error`, so it is not retried, and a 429 (Too Many
Requests, also `Client Error`) still is not: add it only with its own evidence.

---

## A stdlib-only program still gets a warn file full of "missing" modules; `parse_warn.py` filters them by rule, not by install attempt

A real PyInstaller 6.22 build of a ten-line program that imports only `pkgutil`, `platform` and
`from multiprocessing import Pool, freeze_support` lists `pyimod02_importers` (PyInstaller's own runtime
hook, (delayed)), `multiprocessing.Pool`/`.freeze_support`/`.get_context`... (a name created at import
time, so the graph cannot see it), `java`, `'java.lang'`, `vms_lib` (platform.py's other-interpreter
branches), `'collections.abc'`, and on a non-Windows host `winreg`, `msvcrt`, `nt`, `_winapi`. Before
Item 64 every top-level name went to warnfix, which failed on all of them and raised the cascade prompt.
Rules now (README REQ-005.9): `sys.stdlib_module_names` (fallback before 3.10: `find_spec` origin outside
`*-packages`), `pyimod*`/`pyi_*` prefixes, the `SKIP` set, and `X.attr` with `X` already installed. Do NOT
replace the stdlib rule with "try the install and see": `multiprocessing` exists on PyPI as an
unbuildable Python 2 backport. A bare undotted name is deliberately not skipped just because it resolves
(that would blunt the cascade signal). Unit tests of this filter must patch `importlib.util.find_spec`
(`tests/test_parse_warn.py::_parse_lines`), or they pass or fail depending on what the machine has
installed. `HP_PARSE_WARN` is only ~40 characters under the 8191 limit (after the importer rule and its
review fixes): shrink the source or split the payload before the next change, and keep rationale text in
`docs/agent-closed-backlog.md`, not in the source.

**Who imports a missing module decides whether it is ours to install (Item 64 slice 2).** The importer
list on a 6.x line (`- imported by A (kinds), B (kinds)`) separates the program's own code from a
library's optional backends: a real pandas build lists about 30 names (pyarrow, numba, sqlalchemy, tables,
qtpy, PyQt4, pytest...) all imported by `pandas.*` or `numpy.*`, and `--collect-submodules=plotly` makes
PyInstaller list narwhals' and plotly's backends too. `_wanted()` in `parse_warn.py` keeps a line only when
some importer is NOT library-owned and its kinds include top-level/delayed/conditional. Library-owned =
`find_spec` places the top-level name (origin or search locations), or a path importer sits, under a
`site-packages` or `dist-packages` path COMPONENT (never a substring: a user's `C:\my-packages\app.py`
is the program's), or the name is in `sys.stdlib_module_names` and `find_spec` does not resolve it to a
real file outside `sys.prefix`/`sys.base_prefix` (a user's own `code.py` or `statistics.py` borrows a
stdlib name and stays the program's; `frozen`/`built-in`/unresolved origins stay stdlib). Two traps: library `(top-level)`
entries exist (plotly.basewidget imports traitlets at the top of a module nobody loads, narwhals imports
numpy at the top of its pandas-like backend), so the rule must not stop at delayed/conditional; and an
importer nothing can locate must count as the PROGRAM's (fail toward installing), or a user's helper
module would hide its own dependencies. Before Python 3.10 there is no stdlib list, so a stdlib importer
is treated as the program's and the old behaviour applies (the `_is_stdlib` origin fallback is not reused
here because it would call a helper module in the app folder "stdlib"). Library hard dependencies are not
lost: the package manager installs them with the library, and a missing one surfaces at run time
(Item 65). Fixture lines come from real builds (a Linux PyInstaller 6.22.3 pandas build and the CI plotly
scenario's warn file), importer lists shortened.

---

## A run that exits 0 can still have failed: read its stderr, and build the fixture without a GUI toolkit

tkinter (and most window toolkits) catch an exception raised in a callback, print the traceback to
stderr and keep running, so a missing module named while the user clicks leaves exit code 0 (Item 65, Aug
field report). Do not infer "the program worked" from the exit code alone. A CI fixture for this does not
need tkinter: catch the `ImportError` yourself, `traceback.print_exc()`, and exit 0
(`tests/selfapps_runtime_modnotfound.ps1`). Two details that keep the fixture honest: join the module name
at run time (`"".join(("xlsx", "writer"))`; a plain `"xlsx" + "writer"` is folded to a constant by the
compiler) so neither pipreqs nor PyInstaller sees the import and installs it up front, and make the row
prove its own precondition (`Entry smoke exit=0` AND the traceback in `~run.err.txt`) before judging the
new report. A stdlib name in that message is not a pip problem (the embeddable Python has no tkinter), so
`runtime_module_scan.py` skips it. See `docs/agent-interconnect.md`'s "Runtime missing-module scan".

**A package the program loads by a computed name is invisible to PyInstaller, so installing it is not
enough for an EXE** (Item 65 slice 2). The environment gets the package, but the rebuilt EXE only contains
what the build could see, so the install flow rebuilds with `--hidden-import=X --collect-submodules=X`. The
CI fixture proves this by accident of design: its check run can only pass if the flag was used.

**Re-running the verification subroutine from inside itself needs a flag that every elective step honors.**
`:runtime_install_offer` calls `:run_exe_smokerun`/`:verify_no_exe_interpreter` again with
`HP_RTI_VERIFYING=1`; the nested pass must not offer again, must not ask the elective checkpoint and
optimized-build questions, and must not clear `HP_EXE_EXIT` (the outer call reads it afterwards). When adding
a new prompt or cleanup to those subroutines, check it against that flag. A per-bootstrap guard
(`HP_RTI_OFFERED`) is separate and is what stops a cascade tier from asking twice.

**`HP_RUNTIME_MODULE_SCAN` has 10 characters of payload headroom left.** The slice 2 modes (package table,
requirements append) took most of it; check `tools/sync_payload.py`'s margin line before the next addition.

---

## An unguarded `Process.Start()` before a polling loop spins forever instead of failing (Item 87)

PowerShell turns a `$p.Start()` that throws into a statement-terminating error and carries on. The loop that follows
(`while (-not $p.HasExited -or ...)`) then evaluates `$p.HasExited` on a process object with no process, which errors,
and an error inside `-not (...)` reads as true, so the loop waits for output that can never arrive. The visible symptom
is a CI step that runs for ten minutes with no output (PR #499's first red commit seeded a text file as
`dist\<env>.exe`), not an error message. **Rule: any helper that starts a process it then polls must wrap `Start()` in
`try/catch`, write the reason to a file the caller can show, and return the failed-run result its caller already
understands.** The reason is arbitrary text, so the batch shows it with `type`, never `:log`. A test for this class must
run the helper under a hard timeout and report the hang as a failure (`tests/test_unlaunchable_exe.py::_run`), and a
bootstrapper scenario needs a watchdog (`taskkill /F /T` after 15 minutes) so a regression is a red row and not a held
job. Seed an unlaunchable program with a text file, a zero-byte file and a truncated copy of a real executable
(`sys.executable[:64]`); on Windows all three fail in `CreateProcess` with a Win32Exception, on Linux with an exec-format
error, which `pwsh` surfaces the same way.

---

## `powershell.exe` started by `cmd.exe` under a pwsh step inherits PowerShell 7's module folders, so a module cmdlet in `-Command` text can load PowerShell 7's copy (Item 127)

On Windows runner image 20261116.315.1 the bootstrapper downloaded uv's 14.8 MB archive in full and then had no `uv.exe`: the unpack line was
`powershell -NoProfile -Command "Expand-Archive -LiteralPath ... -DestinationPath ... -Force"` and it printed nothing (its `catch { exit 1 }`
threw the reason away), so 29 of 29 acquisitions on the new image fell back to Miniconda (120 of 120 had worked on image 20261103.298.1). The
reason, once the line printed it: `Cannot find an overload for "ExtractToDirectory" and the argument count: "3".` The chain probe
(`self.netres.uv.*` first run, then a throwaway job) showed the mechanism: every CI step is `pwsh` (7.6.10), whose `PSModulePath` starts with
`C:\Program Files\PowerShell\Modules;c:\program files\powershell\7\Modules` before the Windows PowerShell folders. pwsh resets that
variable for a `powershell.exe` it starts itself (the 5.1 of the earlier probes printed a clean one); the 5.1 that `cmd.exe` starts (pwsh then
`cmd.exe` then `powershell.exe`, the bootstrapper's chain) inherited it, so `Get-Command Expand-Archive` there resolved to `Microsoft.PowerShell.Archive` 1.2.7 from
`c:\program files\powershell\7\Modules`, which calls an overload that exists only in .NET Core. The same `Expand-Archive` line works from a
5.1 parent or a 5.1 that pwsh started itself (the earlier probes), which is why it never failed before and why a probe from the wrong parent
proves nothing. **Rules:** (1) in `-Command` text that cmd.exe starts, use .NET types (`[System.IO.Compression.ZipFile]`, `[System.IO.File]`,
`[System.Security.Cryptography.SHA256]`), not cmdlets from a module that PowerShell 7 also ships (`Microsoft.PowerShell.Archive`, and by the same
inheritance possibly `Utility` and `Management`; the older "prefer raw .NET types" entry's `Get-FileHash` failure in a `for /f` subshell may
have been this, not tested). The embedded Python tier's `tools/embed_extract.ps1` follows the rule and was green on the same image.
(2) A command whose failure decides a provider must print the reason it failed to the log, appended through the command's own output and never
through `:log`; the first version of this line could not say why. (3) A test of such a line has to start it from the chain the
product uses, and the chain is part of the premise: `self.netres.uv.acquire`/`.unpackfail` run the real block under `cmd.exe` from the pwsh
step, and the probe that started `powershell.exe` from `cmd.exe` under pwsh is what separated the working probes from the failing run.
(4) Pass paths to such a line as environment variables (`$env:HP_UV_ZIP`, `$env:HP_UV_BIN`) and keep percent signs out of the text, so a folder
name with an apostrophe cannot end a single-quoted literal and cmd cannot pair a stray `%`; `tests/test_net_resilience.py` (`uv_unpack_problems`)
pins both, the absence of `Expand-Archive` and entries written under their bare name.

---

## "The file I need exists" is not "the step that makes it succeeded": read the exit code, and clean up what a failed step left (Item 128)

The uv unpack line wrote `uv.exe` first, then `uvx.exe` and `uvw.exe` (archive order). The batch decided with `if exist "%HP_UV_BIN%\uv.exe"` and ignored the
exit code, so an unpack that failed on the second entry (a scanner or another program holding `uvx.exe` open) left a `uv.exe` that was accepted: this run used it, and a later run took it as the
cached binary, with the discovery guarded by `if exist "%HP_UVX_EXE%"` (REQ-005.12 and .13) silently off (CodeRabbit, PR #536). **Rules:** (1) when a step writes several files, the exit
code of the step is the verdict and the first file is not; set a flag on the two lines directly after the launch (`if errorlevel 1` and `if not errorlevel 0`, because `if errorlevel 1` is
false for a negative code) and decide with `if defined`, never a bare `if exist` in a block that the flag has to veto. (2) A failed step deletes what it left behind, by name, so that neither this run nor a
later run reads a partial result as a finished one; a file that cannot be deleted (it is held open) stays, so the failed step also leaves a marker file that only a successful step removes, and every reader of the result tests the marker first (a held `uv.exe` was otherwise taken as the cached binary by the next run, because `uv --version` answers; REQ-009.25). (3) A test needs a way to make the
step fail AFTER the first file was written: a held-open later file (`[System.IO.File]::Open(path, 'Open', 'Read', 'Read')`, writes fail, reads do not) does it deterministically on
Windows, and a second run of the same folder with the lock released is its own control (the full unpack must work, so the first failure was the lock and no state of the failed run lingers). A
bad archive that fails on entry one cannot show this, because nothing was written yet (`self.netres.uv.unpackfail` is that case). `tests/test_net_resilience.py` (`uv_unpack_problems`) pins the order.

---

## Clearing an environment variable for a child process: do not trust `SetEnvironmentVariable($name, $null)`; ask the child what it sees

A test that must start the bootstrapper with no `HP_*`/`PVW_*` variable (`tests/selfapps_noflag_default.ps1`,
T12) removed them with `[Environment]::SetEnvironmentVariable($name, $null)` and then read its own `Get-ChildItem Env:`:
on the Windows runner the job's four variables were still listed there AND in a launched `cmd` (`set HP_`), so both
`self.noflag.default.run` and `.rerun` went red twice while the bootstrapper plainly took the flag-free branches. Use
`Remove-Item -LiteralPath ('Env:' + $name)` in PowerShell, clear again in the launched shell with `set "NAME="`
(names validated as `[A-Za-z0-9_]+` first), and take the verdict from a listing the CHILD prints after its own clear,
keeping the before-clear listing in the details so a removal that stops working is visible by name. Never dump the
whole environment into a CI artifact (tokens): list by prefix only.

---

## A test that checks prompt text in the console must look only AFTER the prompt's heading

The EXE verification run is live-teed to the console (`~exe_smokerun.ps1`), so a program's own stderr, for
example the traceback's last line, is already on screen before any bootstrapper prompt that quotes it. A check
for "the console contains the error line" passes vacuously on the commit that adds the test, before the prompt
exists, and so proves nothing (Item 82). Find the prompt's heading first and search from there
(`Test-AfterOffer` in `tests/selfapps_lastchance.ps1`). The same rule applies to any prompt that repeats text the
user already saw scroll past. A second Item 82 detail: `set /p` on an empty line leaves the variable
unchanged, and `%VAR:~0,1%` of an undefined variable is not a reliable empty string in a batch file, so compare
against the letters you accept (W, C) and let everything else mean the default.
When another `%NAME%` follows on the same line it is worse: with the variable undefined the percent signs pair up wrongly, the
line becomes a syntax error and cmd ends the whole run with exit code 255 (run `52075743695`, PR #609). Put `if not defined ... exit /b 0` on the
line before.
**Confirmed on Windows (run `42231671003`, PR #523):** the connectivity prompt and the system-Python consent gate each tested
`"%CHOICE:~0,1%"==""` for an empty answer; with no answer (standard input closed) neither branch ever ran, both fell through to
the decline path and logged the wrong line ("user declined" instead of "empty input; declining"). The two rows
`self.ux.connectivity.empty` and `self.ux.system.gate.empty` went red on all eight lanes for exactly that, the behavior (decline,
proceed offline) being right. Test `if not defined CHOICE` after clearing the variable; never a substring for emptiness.

**A signal several causes can produce must be taken where only one of them acts** (Item 82 slice 2). The smoke
runner's result file reads `-1` for a force-stopped silent program, a failed launch, a result file that was never
written, and a program that exits with `-1` itself, so a question gated on `-1` alone would be asked in cases where
nothing was stopped. The runner now writes `~smokerun_killed.txt` inside the one branch that calls `Kill()`, and the
batch clears it before the launch and reads it after. Test the negative controls (self-exit, a stale marker from an
earlier tier) as well as the positive case; a negative control passes before the fix for the wrong reason, so the
red proof is the positive rows.

**"Did not wait" is proven by what was not shown, and only next to a run that does wait** (Item 94b, REQ-018.9). The
decline line of an elective offer is logged by the auto-decline branch and also by an interactive read that got end of
file, so the line alone cannot tell them apart. `tests/selfapps_offers_noninteractive.ps1` closes standard input
(`< nul`; an open, silent one would also hang the final `pause` of a run that sets only HP_NONINTERACTIVE), takes one signal per
scenario with the others scrubbed in the launched shell, and passes a run only when the offer's heading was reached, the
interactive prompt text is absent after the heading and the decline line is present (the last-chance offer logs
`automated` for a skipped read and `neither` for one that was asked). A fourth scenario with no signal must show the
prompts, which is what stops the other three from passing because a prompt never appears. No single program triggers all
four offers (the optimized build needs a program that exits 0, the last chance one that fails, the install offer a
missing module), so two small programs share the scenarios. The launch ledger counts program starts, so the same script
also shows that the missing-package program runs exactly once without consent; the failing program is not counted,
because the repair loop that follows a failed EXE run starts it a second time from `dist\` (announced, Item 97);
`tests/selfapps_hint_norerun.ps1` counts starts against announcements.

---

## A prompt that says what each answer does is a set of claims about the code, so hold each claim against the code (field feedback 2026-12-03)

The last-chance offer listed `[W] It actually worked. Nothing needs to change.` and `[N] Neither. Keep this build.`, and a reader asked
what `N` does that `W` does not, guessing that `W` saves settings for the next run. It saves none: `W` logs one line and sets
`HP_LC_STATE`/`HP_LC_PASS`, which only the NDJSON row reads, and never sets `HP_PM_PASS`, so for a person the two answers are one
outcome. The `:last_chance_offer` header comment had said `W` records "pass type user_confirmed for Item 66", true for the row and
misleading for the reader of the code. **Rules:** (1) write a prompt's wording from what the batch file does for each answer, read
line by line, never from the design note; (2) when two answers are one outcome, say so in the prompt (`Nothing is changed, same as W`),
because an invented difference sends the person looking for it; (3) pin each claim the new wording makes against the batch file in
the unit test (`lastchance_claim_problems` in `tests/test_prompt_clarity.py`: `W` and `N` log and nothing else, only `C` sets
`HP_CASCADE_APPROVED`, `HP_PM_PASS` is set only for a pass under Miniconda), so that a later change that makes `W` remember something
turns the test red until the six lines, the README shall and the demo doc change with it; (4) put the reason on the line directly
above the question, because a person reads that one first (the checkpoint's `As an extra diagnostic check, ...`). A CI console shows
the explanation lines of a gate in every run but the prompt line itself only where the real read is reached, so a row judges the
lines above it (`self.lastchance.choices` reads the consoles of the `worked` and the automated `errline` scenarios; the checkpoint has
no forced-interactive hook at all). **Mechanics that cost an edit each:** the shared `norm` helper of `tests/judge_support.py` converts
CRLF to LF and nothing more, so a sentence a test looks for has to sit on one physical line of the batch file; and wording that
moves a trigger word (`build`, `verify`) out of a message removes its entry from `tests/exe_wording_exempt.txt`, which a stale entry
fails (the cap came down from 34 to 33).

---

## A test that reads the redirected console log cannot see `[DEBUG]`/`[TRACE]` lines, and a delete is not a guard

`:log` keeps `[DEBUG]`, `[TRACE]` and `[INSTALL]` lines out of the console unless `HP_VERBOSE_CONSOLE=1` (they are in
`~setup.log` only), so a scenario that redirects the bootstrapper's stdout to a log and searches it for `warnfix: warn file
found` finds nothing even when the line was written (`nuitka_warnfile` carried that check in its first version, `warnFound`
false while the repair visibly ran). Assert on an `[INFO]`/`[WARN]`/`[REPAIR]` line, or read `~setup.log`. The same scenario
showed why `PVW_BUILDER=nuitka` deleting a stale PyInstaller warn file was not enough (Item 71): a delete fails when another
program holds the file open, and the warnfix scan reads the file by path, so the rule "PyInstaller never runs" has to be
enforced where the repair is dispatched (`HP_WARNFIX_NEEDED`), not only where the file is removed. Hold a file open for a test
with `[System.IO.File]::Open(path, 'Open', 'Read', 'Read')` and prove the lock with a delete that must fail (`lockHeld`).

---

## A log that is only appended to answers "did this run say X" only against a mark taken before the command (Item 80)

`~setup.log` keeps every earlier run's output (rotated past 10 MB, never reset), so `findstr` for Nuitka's "Python version is not
supported" line would report an answer from an old run as this one's. Count the matching lines right before the command and again
after it, and act on the difference (`:nuitka_unsupported_mark` / `:nuitka_unsupported_check`); a negative-control scenario that
seeds an old matching line and fails for a different reason keeps this honest. Two smaller facts from the same change: a stub
`nuitka.py` in the app folder shadows the installed package for `python -m nuitka` (the current folder comes first on `sys.path`; it
would not if `PYTHONSAFEPATH` were set, so the scenario also requires the stub's own line in the log), and `for /f ... in ('findstr ...')`
with `set /a` counts lines without a pipe, which avoids the `^|` escaping a `find /c /v ""` pipeline would need inside the quotes.

---

## A static Nuitka `--onefile` unpack folder fails when two launches race on a cold folder

`--onefile-tempdir-spec={CACHE_DIR}/...` keeps the unpacked files, so later launches are about 3.7 times faster, but
with the folder cold a launch that arrives while another is still unpacking can exit 2 with `failed to open '...' for
writing` (a DLL the first launch has loaded cannot be rewritten; run `40043297712`, Nuitka 4.3.1, one of three). Warm
concurrent launches, an overlapping launch and a launch killed mid-unpack were all fine. **Rule: `run_setup.bat`'s two
Nuitka command lines carry no tempdir spec**; `tests/test_nuitka_cachesafety.py` fails if one appears, and
`self.nuitka.cachesafety` (uv lane) keeps measuring so a Nuitka release that fixes it shows as `adoptable` (revisit
trigger in `docs/agent-cold-storage.md`). Inferred, and recorded by the same row's update scenario rather than assumed:
rebuilding while the old program is still open hits the same write failure, which in this bootstrapper would be the
verification launch of the new EXE. A hosted runner has Defender off, so the field benefit is unmeasured; a speed number
from a runner alone is not a reason to adopt.

---

## Heuristic dep-augmentation must strip pip extras before name lookup

`HP_PREP_REQUIREMENTS`'s `names_lower` list must strip `[...]` (pip extras, e.g. `pandas[excel]`)
before lowercasing/comparing -- otherwise `'pandas' in names_lower` returns `False` for a spec
written as `pandas[excel]`, and the openpyxl/xlsxwriter augmentation never fires for the exact
syntax modern documentation tells users to write. Fix:
```python
names_lower = [re.sub(r"\[.*?\]", "", re.split(r"[<>=!~,\s]", value, maxsplit=1)[0]).strip().lower() for value in pip_specs]
```

---

## Pre-build `--collect-submodules` must be DOUBLE-gated (used AND installed), never installed-only

`HP_COLLECT_SUBMODULES` emits `--collect-submodules=PKG` for a curated set (sklearn, matplotlib,
scipy, plotly) whose submodules load via dynamic dispatch PyInstaller's static analysis can't
trace. **The gate is deliberately on USED-by-source AND INSTALLED, not installed alone** --
"installed" alone would bundle hundreds of MB of an unused library merely because it sits in a fat
global/conda env; "used" alone could target a package that's imported but absent, making
PyInstaller error out. Do NOT simplify to a single gate; `tests/test_collect_submodules.py::
GatingMatrix` locks both halves. The curated set uses IMPORT names (`sklearn`, not `scikit-learn`)
and stays conservative on purpose (heavy stacks like torch/tensorflow excluded -- gigabyte EXEs).
`HP_PYI_COLLECT` must be computed in `:compute_collect_flags` and set BEFORE the build's
parenthesized `if/else` block, exactly like `HP_PYI_EXPAT` -- moving it inside would parse-time-
expand to its old (empty) value.

---

## --hidden-import auto-recovery must stay STRICT (ModuleNotFoundError + installed), never broaden to ImportError

`:hidden_import_recover` (via `~hidden_import_scan.py`) is deliberately gated on THREE conditions;
relaxing any is a mistake:
1. **`ModuleNotFoundError: No module named 'X'` only -- NOT a bare `ImportError`.** For MNFE, X
   *is* the exact `--hidden-import` target. For `ImportError: cannot import name 'Y' from 'Z'`, Z
   is ALREADY bundled and Y is an attribute, not a module -- no `--hidden-import` target is
   derivable, and broadening to ImportError would burn all 3 rebuild cycles for nothing. The
   genuine packaging case behind some ImportErrors (a dynamic fallback import whose target wasn't
   collected) is `--collect-submodules`/`--collect-all` territory, not this token extractor.
   Confirmed correct against a real production case (pygrib's own Cython-generated `ImportError:
   cannot import name version` -- no quotes, no `from 'packaging'` clause, since Cython's
   hand-rolled error format carries neither, so nothing in the runtime signal identifies the source
   package at all). Do not "improve" this with a heuristic guessing the source package from the
   last hidden-imported target -- a coincidental `find_spec` hit would silently burn an iteration
   with no way to distinguish it from a correct fix.
2. **X must be installed in the build interpreter (`find_spec`)** -- makes a user typo cost ZERO
   rebuilds (not installed, so the helper emits nothing) and correctly excludes a genuinely-missing
   dependency (warnfix's job, not this loop's).
3. **`dist\<env>.exe` must have been built by PyInstaller, not Nuitka**
   (`HP_NUITKA_FALLBACK_USED`) -- see `docs/agent-interconnect.md`'s Tier A section.

No-loop guarantee: an already-tried list plus a 3-iteration cap; a `-1` (timeout/hang) initial exit
skips recovery entirely (re-running a hung EXE would just hang again). `:hidden_import_recover` is
goto-based, not a parenthesized block, so `%HP_HIDDEN_ITER%` reads its runtime value on each pass.
Recovery rebuilds re-snapshot spec pre-existence (`HP_HID_SPEC_PRE`) at entry to avoid clobbering a
user's committed `.spec`.

**Test-authoring rule**: any XFAIL test building an EXE that fails on a MNFE for an INSTALLED
module will be auto-recovered and XPASS -- use a not-installed module or a non-MNFE failure for a
genuinely permanent xfail scenario.

---

## CMD.EXE 8191-Character Line Limit for HP_* Payloads

**Every `set "HP_VARNAME=..."` line in run_setup.bat must stay under 8191 total characters.**
Exceeding it crashes cmd.exe with exit code `-1073740791` (`STATUS_STACK_BUFFER_OVERRUN`) --
silently: `bootstrap.log` has only 1-3 early lines, the CI job completes in ~1s.

**Budget**: max b64 content = 8191 - `len('set "HP_VARNAME=')` - 1 (closing quote). Current
tightest margins (re-verify before expanding any payload): `HP_PREP_REQUIREMENTS` (268-char
margin), `HP_FIND_ENTRY` (27-char margin; the REQ-002.33 work of Item 136 batch 3 cut the module docstring to a pointer at README REQ-002, shares one import scan, `_roots`, between the test-module rule and the helper rule, and shortened two comments, and the Python 3.7 literal node names used 40 characters more), `HP_COLLECT_SUBMODULES` (459-char margin) -- others have 354 or more
(`HP_OLD_PYTHON` 7, `HP_RUNTIME_MODULE_SCAN` 10, `HP_RUN_ADVICE` 15, `HP_DEP_MERGE` 16, `HP_NEED_ADVICE` 18,
`HP_START_ADVICE` 25, `HP_AUTOPEP_MERGE` 28, `HP_PARSE_WARN` 39, see the payload table in CLAUDE.md); `tools/sync_payload.py`
prints the margin and refuses to write a line over the limit, so run it BEFORE writing a test that pins the new text.
```python
import base64
b64 = base64.b64encode(open('helper.py', 'rb').read()).decode('ascii')
line_len = len('set "HP_VARNAME=') + len(b64) + 1
assert line_len <= 8191, f"CMD line limit exceeded by {line_len-8191} chars!"
```

**Crash diagnosis checklist**: bootstrap.log has only 1-3 lines; CI job runtime ~1s; exit code
`-1073740791`/`0xC0000409`; failure at `call :define_helper_payloads`; run
`python -c "..." ` (see `check_delimiters.py`-style scan) to find any line over 8190 chars.

---

## Embedded Helper Update Workflow

**Preferred method (has a canonical `tools/` source, the common case): edit the source file, then
run `tools/sync_payload.py`.** Reads `run_setup.bat` as bytes, verifies the diff touches EXACTLY
the target `set "HP_VARNAME=..."` line, checks the 8191-char budget, and only then writes.
```bash
python tools/sync_payload.py HP_PYPROJ_DEPS tools/pyproj_deps.py         # write
python tools/sync_payload.py HP_PYPROJ_DEPS tools/pyproj_deps.py --check  # verify only
```
Then `python tools/check_delimiters.py run_setup.bat` and the payload's `PayloadSync` unit test.

**No canonical source yet**: decode to a scratch file, edit that, still hand it to
`tools/sync_payload.py` for the actual write -- never open `run_setup.bat` in write mode by hand.

**PayloadSync tests for a `.ps1`/`.bat`/`eol=crlf`-attributed canonical source must normalize
CRLF/LF before comparing bytes** (`.replace(b"\r\n", b"\n")` on both sides) -- `actions/checkout`
on Windows CI materializes CRLF regardless of what the payload was encoded from (e.g. LF on a
Linux dev sandbox), so a raw byte comparison mismatches even though content is logically identical
(the base64 string itself is immune -- test-assertion bug only). `.py`/`.sh` sources are `eol=lf`,
safe to compare raw.

**PowerShell helpers: prefer an emitted `.ps1` file over inline `-Command "..."` the moment the
body needs ANY literal `"` character anywhere** -- cmd.exe's naive quote-toggle tokenizer has no
concept of "this quote is inside a single-quoted PowerShell string," so a literal `"` anywhere
breaks its parsing of the `-Command` argument regardless of how it got there. A real `.ps1` file
(via `:emit_from_base64`) has no such exposure.

**Second, independent trigger for the same rule: a literal `%` anywhere in `-Command` text, even
with zero `"` characters involved** -- cmd.exe pairs `%` via a whole-line left-to-right scan with
zero PowerShell-quoting awareness (see "`:log` echoes UNQUOTED" above for the full trace of three
wrong fixes before landing on this rule). **The moment a PowerShell one-liner needs to build or
contain a literal `%`, stop and use `-File` instead of reasoning through cmd.exe's pairing
behavior again.**

**Prefer raw .NET types over Utility-module cmdlets (`Get-FileHash`, `Expand-Archive`,
`Get-Content`, `Set-Content`, `Get-Date`) in embedded `.ps1` helpers invoked from a `for /f`
backtick subshell -- module auto-loading is not guaranteed there on Windows PowerShell 5.1, and
this cannot be caught by local `pwsh` testing.** `Microsoft.PowerShell.Utility` genuinely failed to
auto-load in that specific invocation shape on real Windows CI (`Microsoft.PowerShell.Management`
cmdlets worked fine in the same run) -- `pwsh` never reproduces it. Use
`[System.Security.Cryptography.SHA256]`, `[System.IO.Compression.ZipFile]`,
`[System.IO.File]::ReadAllText/WriteAllText`, `[datetime]::Now` instead. Also check any `^`/`$`
regex anchor applied to file content that might carry Windows line endings -- .NET regex `$` in
multiline mode matches before `\n`, not `\r\n`, so an anchor like `^#import site$` silently fails
to match CRLF-terminated content; widen to `(?m)^#import site\r?$`.

**Two bounded-launch helpers, two different kill philosophies -- do not conflate them** (a third,
`~exe_hint_rerun.ps1`, was removed by Item 96: it started the EXE once more only to read its error text, which README
REQ-018.1 and REQ-018.2 do not allow without consent; the failure hints now read text a run already printed, see
`docs/agent-interconnect.md`):
- `~failfast_probe.ps1` (`HP_FAILFAST_PROBE_MS`, default 10000ms) -- a CLASSIFICATION checkpoint
  only, never kills; after the window, a second unbounded wait covers the user's real program.
- `~exe_smokerun.ps1` (`HP_SMOKERUN_KILL_MS`, default 30000ms) -- kills, but only if the process
  produced ZERO output by the deadline ("activity-aware": any output, even one chunk with no
  trailing newline, skips the kill for the rest of the run, unbounded).

**A helper that must kill a process it started has to kill the whole tree and bound every wait that follows.**
`Process.Kill()` alone only terminates the tracked process, not descendants -- a spawned child inheriting the redirected
pipe can keep it open forever after the parent dies. Use `taskkill /F /T /PID` (process-tree kill; .NET Framework has no
`Process.Kill(entireProcessTree)` overload) PLUS an independent bounded final read (`Task.Wait($drainMs)`, 5000ms) as a
second safety net. The removed hint helper proved both are load-bearing in a real triple-lane CI failure (the kill
eventually succeeded, just 40-60s late against a 500ms test deadline) traced to TWO unbounded waits in the kill path itself
(the blocking `taskkill.exe` invocation and the trailing `$p.WaitForExit()`); both were bounded to 5000ms each.
`tests/selfapps_layered_e2e.ps1`'s bounded launch of the built EXE follows the same pattern.

**The repair loop's own start line had both faults until Item 106** (`self.repair.cap`, run `43532440009`): `$p.Kill()` after
`WaitForExit(30000)` and then an unbounded `ReadToEndAsync().Result`, so a program that keeps printing was waited for until it ended by
itself (100 seconds on the program's own clock against a 30 second cap, and the TIMED OUT status only after that). A PyInstaller onefile
EXE is two processes, the bootloader you start and the program it starts, and `Kill()` ends the first only; the second keeps the output
pipes open, so killing the process the read is waiting behind frees nothing. The line now runs `taskkill /F /T /PID <id>` (waited for at
most 5 seconds, `Kill()` as the fallback when taskkill cannot be started) and reads each pipe with `Task.Wait(5000)`. It is one
`-Command "..."` of a `for /f` line, so its text holds none of `"`, `%`, `^`, `!`, `<`, `>`, `&`, and the exit code, or -1 for a run that did
not finish, stays the last line it prints (`for /f` keeps the last line). A test of a line like this needs a stand-in whose CHILD holds the
pipes, and the first version of the line kept as the control that must show the defect, or a green result proves nothing
(`tests/test_repair_cap.py`, `TheLineRunThroughPwsh`: the stand-in `taskkill` is a file whose name holds the backslashes the line spells,
found through `$env:SystemRoot`, which records its arguments). The optimized build's verification line had the same Kill-only shape and
got the same text (Item 110 slice (a), `self.optbuild.cap`, `tests/test_optbuild_cap.py`); two lines now share one stop text, so a change to
it is a change to both and to both unit tests. Two details from writing that test: a PowerShell `[System.Diagnostics.Process]::Start(...)
.WaitForExit(5000)` statement prints its `True`/`False` result as a stdout line unless it is cast to `[void]`, which breaks a unit test
that expects the exit code to be the whole output (harmless to `for /f`, which keeps the last line); and a mutation case that edits "the
repair line" by an anchor must select that line (`in_the_repair_line` in `tests/test_repair_cap.py`), because the same text now occurs in
two places and an exactly-once anchor stops being unique. `tools/exe_smokerun.ps1` had the same shape until PR #577 made it stop the tree and bound the wait on the pipes after the
stop (its `taskkill` call itself has no deadline).

**Why the fail-fast probe default is 10000ms, not 5000ms**: a PyInstaller *onefile* EXE must first
extract its bundled runtime and boot an embedded interpreter before ANY user code (or its failure)
can run -- commonly 1-3+ seconds even on an idle machine. A 5000ms window produced a genuine CI
flake (`discardedAndRebuilt: true` on one run, `false` on the very next run of the SAME commit) --
a pure timing race, worsened by shared-runner contention or a Defender on-access scan. Widening is
unconditionally safe (a classification-only value, never a kill point) -- the only cost is a few
extra seconds before a genuinely broken cached EXE is recognized and rebuilt.

---

## `cache` lane Miniconda-corruption handling lives only in `batch-check.yml` YAML comments

The `cache` CI lane restores Miniconda from a GitHub Actions cache to skip the ~99 MB
download/install. Self-healing logic is documented nowhere except inline YAML comments -- read
this instead of re-deriving it from the workflow file.

**Cache key includes the pipreqs version, not just a source hash** (`hashFiles('run_setup.bat')`
busts on any bootstrapper edit; a `pipreqs_version` suffix busts on a pin change).
`restore-keys`' prefix fallback means a stale/partial-match cache can still restore.

**Three-layer anti-corruption chain, keyed on `HP_CACHE_CORRUPTED`:**
1. Health check on restore (`conda.bat info`) -- sets the flag on failure but `exit 0`s regardless
   (informational, never fails the step outright). On an EXACT cache hit the step passes `-ExactHit` to the script
   (exit 1 = corrupted, flagged, not healed); until Item 95 the array splat that carried the switch threw instead,
   so this layer never ran on an exact hit (see the splat entry above).
2. Bootstrap-failure fallback -- if `run_setup.bat` itself fails in this lane even with a
   healthy-looking cache, this ALSO sets the flag.
3. Skip path -- when the flag is set, later steps write placeholder NDJSON rows
   (`self.cache.corrupted`/`self.cache.bootstrap.failed`, both `pass:true`) and skip the rest of
   the battery, treating it as infra, not a product regression.

**Save-side guard prevents a "rolling corruption factory"**: the cache-save step ALSO requires the
flag be unset (plus its own fresh health check) -- a corrupted cache is NEVER re-saved, so
corruption cannot compound run over run; `restore-keys`' prefix fallback will eventually pick up a
healthy cache from before the corruption, or fall through to a fresh install.

If touching any of `batch-check.yml`'s cache-lane steps, preserve this chain exactly: the health
check stays non-fatal, `HP_CACHE_CORRUPTED` gates both the skip-path steps and the save step, and
the cache key keeps including a value that changes whenever the cached content's own recipe could
have changed.

---

## `uv add --script` / PEP 723 empirical `uv` behavior (shared foundation for two features)

Two features (the automatic `run_setup.bat`-integrated PEP 723 write-back, and the manual "PVW
QuickStart" workflow) both rely on the same empirically-confirmed (never assumed from docs) `uv`
facts, consolidated here once:

- **`uv add --script` performs a genuine targeted merge, not a rewrite** -- re-adding an
  already-pinned package by bare name does not downgrade the pin; a mix of already-pinned and new
  packages in one call preserves every existing pin; a hand-added custom TOML key survives
  untouched. This lets both features feed the full current dependency list to `uv add --script`
  every time and let `uv`'s own merge logic do the rest.
- **Exit code 2 means "malformed TOML" ONLY after a caller has ruled out uv's other two exit-2
  triggers** -- non-UTF-8 input, and a pip-style package directive (`-e`/`-r`/`--hash`) passed as a
  plain spec. Both this repo's callers pre-filter these (UTF-8 pre-check, `-`-prefixed line
  filtering) before treating exit 2 as a malformed-header signal -- a future caller without the
  same guards must not assume exit 2 means malformed TOML. A missing/misnamed file is exit 1, not
  exit 2.
- **A closing `# ///` fence with trailing whitespace fails to parse (exit 2)** -- astral-sh/uv#10918.
  Header-repair logic must tolerate this on the STRIP side even though `uv` won't tolerate it on
  write.
- **A stray/duplicate leftover fence line is itself a hard error on newer `uv`** -- astral-sh/
  uv#19544. Header-strip logic should be a line-by-line state machine (track `in_block`), not a
  regex that could under/over-match.
- **`VIRTUAL_ENV` set in the environment produces only a benign stderr warning, never a failure**
  -- astral-sh/uv#15956. Judge success/failure solely by exit code.
- **An existing `<script>.py.lock` sidecar is silently rewritten as a side effect, no suppress
  flag.**
- **Open caching issue -- astral-sh/uv#15156**: `uv add --script` then `uv run --script` on the
  SAME filename can serve a stale cached resolution even after the header changed (cache key is
  filename-derived; renaming fixes it). Confirmed to bite a real shipped call site
  (`tools/pvw_known_idempotent.py`'s retry paths) -- fixed via `UV_NO_CACHE=1` on retry-only calls
  (never the first attempt, to keep normal caching speed for the common case).
- **`Get-Content -Raw` silently replaces any invalid-UTF-8 byte with U+FFFD on read** -- corrupts an
  in-memory "original" backup before a risky operation, so a later "restore" can silently hand back
  an altered file. Fix: `[System.IO.File]::ReadAllText/WriteAllText` with
  `[System.Text.Encoding]::GetEncoding("ISO-8859-1")` (round-trips any file's bytes exactly, 1:1
  byte-to-char, regardless of real encoding).
- **A genuinely new dependency's written form depends on the `uv` version** (bare name on one
  version, an auto-resolved lower bound on a later one) -- neither feature should assume or
  document one specific form.
- **The reader of a PEP 723 header must accept the layout `uv add --script` writes** (`#` plus four
  spaces, a trailing comma on every item, a `requires-python` line, CRLF on Windows) -- the
  bootstrapper's own write-back produces the header its next run reads back. The old inline
  PowerShell extractor accepted only `# "item"` (one space, no comma) and silently dropped every
  dependency uv had just written (Item 62). `tools/pep723_extract.py` (`HP_PEP723_EXTRACT`) is the
  single reader now; any test of a parser for a tool-written format needs a fixture copied
  byte-for-byte from that tool's real output, not a hand-typed lookalike (`self.pep723.uvformat`).
  The reader also honors one-line arrays and tolerates whitespace on the fences, so a test that
  seeds a "stale header must be replaced" fixture must mark it with something the reader ignores
  (a `[tool.*]` table), never a dependency: a declared dependency is now installed and correctly
  kept in the rewritten header (`self.pep723.writeback.trailing_ws_malformed`).

---

## `autopep723`'s own import-detection is environment-leaky under direct invocation, safe under `uvx`

`autopep723`'s own `get_builtin_modules()` walks `sys.path` of WHICHEVER process is currently
running it (`pkgutil.iter_modules()`) -- any package already installed in that process's own
environment is silently treated as "not third-party" and dropped from the discovered-imports
output, even though the target script genuinely needs it. Confirmed directly (a venv with only
`requests` pre-installed reported only `click` for a script importing both).

**Depends entirely on invocation method**:
- `uvx autopep723 check <file>` (an isolated `uv`-managed tool venv) is NOT fooled by an active
  `VIRTUAL_ENV` pointing at a dirty environment, but IS still fooled by a leaked `PYTHONPATH`.
- A DIRECT interpreter invocation (`python -m autopep723`, `conda run python -m autopep723`, or any
  invocation sharing the target script's own populated environment) is NOT protected at all.

**Practical rule: only ever invoke `autopep723` via `uvx`, never a direct/shared interpreter, and
only where `PYTHONPATH` is already known-clear.** This repo's pre-existing `set "PYTHONPATH="`
near the top of `run_setup.bat` (REQ-010 isolation) already satisfies the second condition for any
integrated use -- a design proposing direct invocation through a lane's own interpreter is NOT
safe as written.

**Also load-bearing**: `autopep723` has zero runtime dependencies and is strictly single-file, no
directory/glob mode -- passing a directory hits `IsADirectoryError`, caught and turned into an
EMPTY result with EXIT CODE 0 (not a failure). Any design invoking it against a directory rather
than the specific resolved entry file will silently produce zero discovered dependencies with no
error signal to branch on.

---

## Telling the user's edits from our own output needs a record of what we last wrote (Item 89)

A file that both the user and the bootstrapper write (`requirements.txt`, the PEP 723 header) cannot be merged by rank
alone: "the header outranks requirements.txt" threw away every later edit to `requirements.txt`, because the header was our
own output from run 1. The fix is a three-way compare against a **record of the lists as the last good run left them**
(`~dep_base.*.txt`): a difference is the user's change, and it wins. Rules that kept it safe: (1) take the record only
after an install that fully succeeded, and keep the old records when a step that was supposed to bring a list up to date
failed (a header removal that errored), so the next run sees the same change again instead of forgetting it; (2) record a
list only when we wrote it, because a header the user wrote has no record and is therefore only ever added to; (3) a file
we never rewrite (`pyproject.toml`) keeps a package alive, so a deletion elsewhere must say so and not silently lose; (4) a
cache keyed on names (the dep-check) cannot see an edited pin, so the merge raises a changed flag that overrides it;
(5) any failure of the merge falls back to the previous single-list behavior with a warning, never stops the run. The CI
proof is a script that runs one folder several times (`tests/selfapps_dep_merge_later.ps1`), because one bootstrap per
folder (the matrix) can only show a cold run. Removing from a PEP 723 header needs `uv remove --script` (`uv add --script`
only adds); removing a name that is not in the header exits 2, so only names the merge saw in the header are removed.

---

## A judging helper of a test script can be wrong in a way no scenario shows: PowerShell variable names are case-insensitive (Item 99)

`Get-GateProblems` in `tests/selfapps_runtime_install_edges.ps1` took a parameter `$Calls` and built a local `$calls` from the
driver's result file. PowerShell variable names ignore case, so the local overwrote the parameter, `$calls -ne $Calls` could never be
true and every gate scenario passed its call-count check (the same with `$headings` and `$Headings`). Nothing the script does would ever
show it, because the scenarios that pass are the ones with the right answer. **Rules: a script that judges real runs keeps its judging in
functions that take plain values and return a list of problems; `tests/test_edge_rows.py` runs each of them through real `pwsh` on a
synthetic run that MUST be red for each comparison (`gate_calls_mismatch`, `gate_headings_mismatch` are the two that found this); and a
parameter and a local never differ only by case (`$callsSeen`).** The unit test's driver evaluates each wanted function alone
(`Invoke-Expression` of its AST text) under `Set-StrictMode -Version 1.0`, and every variable of the driver itself carries a `$__`
prefix, so a judge that reads a variable it does not own fails loudly instead of passing. Neither half is automatic:
`Invoke-Expression` runs the text in the driver's own scope, so without the prefix the judge sees the driver's `$cases`, `$c`, `$h`
and reads them silently, and without strict mode an unset variable reads `$null` (a comparison against it can pass). The first
driver had neither (CodeRabbit, PR #525); `JudgeDriverIsStrict` in `tests/test_edge_rows.py` keeps both.

## A mutation case that replaces "the first match" can edit the wrong block when the file repeats a line (Item 99)

`run_setup.bat` holds the same `choice /C YN /N /T 30 /D N /M` text in `:hidden_import_consent` and `:runtime_install_offer`, and the
same `call :emit_from_base64 "~runtime_module_scan.py" HP_RUNTIME_MODULE_SCAN` in `:scan_runtime_missing_module` and
`:runtime_install_offer`. The first drafts of two "each rule can fail" cases mutated the earlier occurrence, so the pin under test never
saw the change and the cases reported no finding. A case that passes for the wrong block is the dangerous one, because it proves
nothing and looks like proof. **Rule: `mutate()` in `tests/test_edge_rows.py` asserts the anchor occurs exactly once (name a neighbouring
line that only the block under test has), and a case asserts that the finding names the rule being tested, not only that something is
reported.** The same applies to any test that edits a copy of `run_setup.bat` text. It applies to the workflow too: a new
step that repeats another step's `if:` line text (`if: ${{ !cancelled() && matrix.mode == 'contract-uv' }}`) made
`tests/test_edge_rows.py::test_a_step_on_another_lane_is_caught` fail its exactly-once assertion, so write the new step's
condition in another order (`matrix.mode == 'contract-uv' && !cancelled()`).

The mirror mistake lives in the pins themselves (Item 106): the first check of the repair loop's start line in `tests/test_repair_cap.py`
fell back to the whole file when its block was not found, and passed, because `:run_exe_smokerun` holds the same default `-1` line.
**A pin about one block reads only that block (cut by its labels) and checks the order of the lines inside it**, and a mutation case that
moves the line out of its place (here: after the test for 0) must turn it red.

## A gate that cuts real code out of the batch file must replace the console read, and the read has to be decided on purpose (Item 99)

The cut-out technique of `selfapps_conda_transient.ps1`, `selfapps_repair_consent.ps1` and `selfapps_runtime_install_edges.ps1` runs the
real block under cmd.exe. The one line that reads the console (`choice`) is replaced by a call of a stub that records its arguments and
answers errorlevel 2, because a real `choice` with closed standard input may answer nothing a test can rely on, and an answer of 0
(Ctrl+C) is now a decline at every timed gate, which `tests/selfapps_choice_cancel.ps1` proves with its own stub (Item 105). A scenario
that wants the console branch (no test answer, none of the three non-interactive signals) therefore asserts the recorded arguments
(`/C YN`, `/T 30`, `/D N`) and the decline, which is the shall (a bounded wait that defaults to N), and not what a person's keystroke
would do.

**The stub's answer is the one the defect would take, and a run with no signal shows the stub can be reached (Item 111).** The gate
`:visa_subfolder_gate` skips its question when a test answer, `HP_CI_LANE` or `HP_NONINTERACTIVE` is set, and every real bootstrap
of CI carries `HP_CI_LANE`, so for months only that one signal was ever shown to skip the wait: the lines for the other two could have been
deleted from the batch file with every row green. `tests/selfapps_visa_signals.ps1` cuts the gate out and runs it once per signal, and its
`choice` stub answers YES. Declined is the right outcome for a signal run, so a stub that answered no would let a gate that waits and a gate
that does not wait end in the same decline and prove nothing; with a yes, a gate that read the console in spite of the signal takes it,
accepts and says so, and the run turns red with the read counted. The same stub in a control run with no signal must be called exactly once,
with the 30 second wait and `/D N`, and its yes must be honored: that is what keeps the signal rows from passing because the gate never
asks at all (a typo in the cut, a label that moved). **Rule: a driver that fakes the one blocking read answers the way a broken gate would,
and the same driver without the signal must reach the read.** Both halves are in `tests/test_visa_signals.py` (`Get-SignalProblems` on a
signal run that read the console, a control that never reached the stub, a wrong wait).

## A rule about names the bootstrapper derives from the user's folder is only tested by a folder that is hostile to the derivation (Item 111)

README REQ-015.7 says nothing the user keeps or shares may have a name that starts with `~`, REQ-015.8 says deleting every `~` file must not
lose the user's work. In an ordinary folder name neither can fail: the environment name is the folder name, so `my_app` gives `my_app.exe`
and no derivation is exercised. `run_setup.bat` builds the name with `-replace '[^A-Za-z0-9_-]', '_'`, which turns a leading `~` into `_`
(`~tilde_work` gives `_tilde_work.exe`); a derivation that kept the tilde would name the EXE `~tilde_work.exe`, and a person following the
briefing's "SAFE TO DELETE" advice (delete the `~` files) would delete their own program. **Rule: when a shall is about a name built from
something the user chose, run it in a folder whose name breaks the derivation (a leading tilde, a space, a dot) and compare the NAME the
bootstrapper printed with the name it must have, not only that a file exists.** `tests/selfapps_tilde_files.ps1` does that and keeps both names
in the row. Two details from writing it: (1) the deletion step of REQ-015.8 removes the first run's own console log and setup log, so the
script reads both into memory before the deletion and writes its evidence file last, after every folder was listed, so that the file is
never taken for something the bootstrapper created; (2) the keep list is read from the console text of the briefing (the file names under
the heading, up to `SAFE TO DELETE`), and every name on it must exist, otherwise a keep line for a file the bootstrapper never writes is
invisible to a row that only checks the files it already knows.

## A shall that the CI marker switches off needs a row that removes the marker, scrubs the environment and holds input open (Item 130)

README REQ-016.8 says the window stays open at the end of a run unless the run carries the CI marker `HP_CI_LANE`. Every CI lane sets that marker,
so no row ever reached a pause and the shall was listed in `UNTRACED_SHALLS` as read from the code. Reading it that way missed four stops
(the system-folder guard, the REQ-011 pre-flight stop and both `Workspace path invalid` exits) that end with `exit /b 1` and no pause: a
person double-clicking the script on a network share saw the window close before the message could be read. **Rule: when a shall is
about behavior that a variable every CI lane sets suppresses, the proof is a row that starts the real run WITHOUT the variable, and
the runner's own environment must not be able to put it (or its relatives) back**: the script clears every `HP_`/`PVW_`
variable of the runner first, sets what the scenario needs after, and records what the launched shell saw (`STOP_LANE` defined or
undefined) so the judge can say the run was not the one the row means. A prompt is shown by holding standard input open, waiting for
`Press any key to continue`, checking five seconds later that the process is still alive (closed input makes `pause` return at once, which
looks like a pause that worked), then sending one line and requiring the run to end; the opposite row sets the marker and requires no prompt and a run
that ends by itself. The controls (the ends that already pause) must be green on the first run, or the harness is wrong and gets fixed
before anything else is read. Two reaches worth knowing: a UNC folder is reachable on a Windows runner as `\\localhost\<drive>$\...`
(the admin share), where `cd /d` fails ("CMD does not support UNC paths as current directories"), which is the second
`Workspace path invalid` stop; the row probes the share with a token file first and records a skip with the reason when it cannot read
it, so a runner without admin shares is told apart from a product defect.

## A text judge that lets negated wording off must tie the negation to the word it negates (Item 111 review)

`Get-CaveatSentenceProblems` rejected a sentence that names the dependencies or their installation together with a verification
word, unless the sentence held a negation word anywhere (`not`, `no`, `could not`). "Your dependencies were verified, not just
installed." holds both and passed (CodeRabbit, PR #530); so would "not only installed but verified" and "We could not verify the
app, but your dependencies were installed and verified". **Rule: judge each verification word on its own, and let it off only when a
negator stands a few words in front of it (at most two here) or the word is itself an un- form; a negator elsewhere in the sentence
takes nothing back.** The unit tests keep a rejecting case for each of those shapes and a mutation case that puts the old broad rule
back and must see all three accepted. The other error is the cheaper one and shows up red: the old rule also flagged the honest
"is unverified" (no negator word), which a person reads and fixes, and a judge in this repository errs in that direction. The same
review asked that a verdict which depends on a precondition (the caveat variant is the only briefing printed) check it itself, as its
sibling verdict did, so that a mixed console is not credited to one requirement by the row that forgot.

## `choice` leaves errorlevel 0 for Ctrl+C, and `if errorlevel 2` means "2 or more": a timed yes/no gate needs a second guard line (Item 105)

`choice /C YN ... /T 30 /D N` returns 1 for Y, 2 for N (and for the timeout default), 255 for an error and 0 for Ctrl+C or Ctrl+Break.
`if errorlevel N` is true for any code of N or more, so `if errorlevel 2 goto :decline` catches 2 and 255 but not 0, and three gates
(`:cascade_consent_gate`, `:visa_subfolder_gate`, `:runtime_install_offer`) went on to their accept line with 0. A person who pressed
Ctrl+C at the question and answered N to cmd's "Terminate batch job (Y/N)?" took the batch into a provider cascade, an NI-VISA install
or an install plus a rebuild, which README REQ-018.15 and REQ-008.11 say only an explicit yes may start. **Rule: a timed `choice` gate has
two guard lines directly after the read, `if errorlevel 2 goto <decline>` and `if not errorlevel 1 goto <decline>`, and only a code of
exactly 1 reaches the accept line** (`:hidden_import_consent` had both from the start). Nothing sits between the `choice` line and the
first guard, not even a `rem`: whether a comment resets errorlevel was not checked, and the rule is that the code `choice` left is the
code the guards read, so the explanation goes above the `choice` line. A static pin alone would not have found it: the old batch passed
every pin that looked for the `errorlevel 2` line. The proof is a driver row per gate that answers each of 1, 2, 0 and 255 and must see
the accept only for 1 (`tests/selfapps_choice_cancel.ps1`); `tests/test_choice_cancel.py` pins the two lines, their order, their target
and that nothing sits between. Adding the guard moved a line that two mutation cases in `tests/test_edge_rows.py` used as an anchor, and
they failed with "anchor not found" and not with a finding: when a fix inserts a line into a block that mutation cases edit, run them
before pushing and keep each anchor to one unique line.

## A CI runner can type at a hidden console, so "keys pressed before the question" is testable (README REQ-018.42, .44 to .48)

A `set /p` that follows a run of the program reads whatever was typed while the program ran (a `choice` does not: it discards the
pending keys itself, so its row passes with no flush line, and no red test can be had for it). A test cannot show that with a
redirected standard input. It can with a console of its own: start the driver in a hidden window, then from another process
call `FreeConsole`, `AttachConsole(<driver pid>)`, open `CONIN$` and write `INPUT_RECORD`s with `WriteConsoleInputW`
(`tests/selfapps_typed_keys.ps1`). Type the stray answer before the question, the real answer after the question has waited a few
seconds, and require that the question was still waiting. A control run with two bare `set /p` lines shows that typed keys reach a
question at all; without it, a test whose keys never arrive passes for the wrong reason. It runs on a hosted `windows-latest`
runner. The fix is one `[Console]::ReadKey($true)` loop guarded by `-not [Console]::IsInputRedirected`, so a piped answer is
never consumed. **Put the loop before the question's first line, not before the read** (Item 147): a drain that runs after
the question shows throws away the answer of a person who types at once, and a bare Enter then means no. Only a
test that types at the moment the question appears shows that (the `early` runs of the same script).

---

## `popd` leaves ERRORLEVEL as it was, and a relative log path follows the current folder (Item 132 slice 3)

The pipreqs staging scan ran `pipreqs`, then `popd`, then `if errorlevel 1` to report a failed `popd`: `popd` does not
reset ERRORLEVEL in this `.bat` file, so a scan that crashed with exit 1 printed `popd failed`, which was false. (The
same check after `pushd` is sound: `pushd` set it to 0 on success, where `robocopy` had just left 1.) And `LOG` is the
relative `~setup.log`, so the `call :log` that announced the scan between `pushd` and `popd` wrote into a `~setup.log`
inside the temporary copy, deleted with it: the console showed the line and the app's setup log lost it. **Rules: test
`popd` by comparing `%CD%` with the folder saved before `pushd`; log nothing while the current folder is a temporary
one.** Row `self.pipreqs.output.locked_crash` (`commandLogged`, `popdWarned`) holds both.

---

## `if errorlevel 1` after a program launch misses a negative exit code; copy `%ERRORLEVEL%` and compare it as text (Item 113)

`if errorlevel N` compares as a signed 32-bit number and is true for N or MORE. A program that cannot start because a DLL is missing exits with
`0xC0000135` (-1073741515), one that crashes on an access violation with `0xC0000005` (-1073741819), and a helper that returns `-1` does the same: all
of them are below 1, so `if errorlevel 1 goto :failed` falls through as if the program had succeeded. `:try_venv_fallback`'s canary probe did exactly
that, and a venv with a broken interpreter was selected (README REQ-023.1 to .4; the red run of `self.venvprobe.crash` is named in the Item 113 entry of `docs/agent-closed-backlog.md`).
**Rule: after a launch whose failure must stop the run, write `set "RC=%ERRORLEVEL%"` on the next line at the top level and test
`if not "%RC%"=="0"`.** The copy cannot be inside a parenthesized block (the parse-time expansion entry above), and nothing may sit between the launch
and the copy, because any command resets the code. `HP_HELPER_RC` and `HP_SMOKE_RC` already follow this. A row for such a branch has to be fed a
negative code: a stub that returns 1 proves only the case `if errorlevel 1` always handled (`tests/selfapps_venv_probe.ps1` feeds 1, 2, 255, -1,
-1073741515 and -1073741819, and `.crash` was the red one).

## A failed redirect does not set ERRORLEVEL, so check a write with `||` on its own line (Item 148)

`echo x> "file"` that cannot create the file prints `Access is denied.` and leaves ERRORLEVEL as it was. `if errorlevel 1`
after it is wrong twice over: a failed write is reported as a success, and a 1 left by an earlier command makes a
write that worked look failed. **Rule: write `echo x> "file" || goto :failed` (the `||` sees that line's own result)
and do not read ERRORLEVEL for a redirect.** A test of such a branch needs the three cases an old `if errorlevel` test
misses: a read-only file, a folder with the file's name, and a good write with a stale 1
(`self.provider.writefail`). `runtime.txt`'s two write checks still have the old shape.

## uv 0.11 records only the minor in a managed venv's `pyvenv.cfg`; a test that compares versions asks the interpreter (Item 114)

A `uv venv` on a managed CPython writes `version_info = 3.14` (no patch) to `pyvenv.cfg`, so a reader that wants `3.15.2` from the cfg alone gets nothing (the first run of
`self.contract.uv.pyver.nopin`, run `43636493617`: the reference venv's version read as empty while the bootstrap's own `.uv_env`, which had a fallback, gave 3.15.2). **Rule: read the
version of a venv with `Get-VenvInterpreterVersion` in `tests/selfapps_contract_uv.ps1` (cfg first, then `Scripts\python.exe --version`) for every venv a row compares, never from one of the two
places alone, and check a new reader against a venv folder of each shape** (`tests/test_pyver_rows.py` runs three-part, minor-only, no-cfg and empty folders through pwsh). Two venvs of one row that
are read by two different pieces of code are a comparison nobody can trust: the bug showed up only because one of them happened to have the fallback.

## uv 0.14 refuses an old-format source archive that pip installs (README REQ-005.7.1, Item 136 batch 3)

`uv pip install PyPDF2==1.26.0` fails under uv 0.14.0 with `Failed to extract archive`, `Invalid tar file`, `invalid tar
identity: found [0, 0, 0, 0, 0, 0, 0, 0]`: the sdist is a pre-POSIX (v7) tar with no `ustar` magic. uv 0.11.32 still
installs it, and so does pip. The bootstrapper downloads uv's latest release, so a uv update can turn a working pin into a
failed install with no change on our side. **Rule: when a uv install fails on a pin that pip handles, retry with the uv
venv's own pip only for that exact error** (`:uv_pip_tar_retry` reads `~uv_install.txt`); a blanket pip retry makes pip
build sdists of pins that have no wheel for the current Python (`pandas==1.1.0`) for minutes and still fail.

## A function of a Windows-only script that a unit test runs through `pwsh` on Linux must be handed a POSIX folder (Item 122)

`New-PresentDriver` in `tests/selfapps_visa_present.ps1` builds its file paths with `Join-Path $Dir '~driver_ledger.txt'`. The unit test that
runs it through real `pwsh` on the Linux host first passed the kind of folder the Windows script passes (`C:\w\visa\noinstall`), and
`Join-Path` threw "Cannot find drive. A drive with the name 'C' does not exist." before a single rule was judged. **Rule: a unit test that
evaluates such a function on Linux gives it a POSIX folder (`/w/visa/noinstall`), and the rules that read the text it generates accept both
separators (`[\\/]`).** Anything that parses a path (`Join-Path`, `Split-Path`, `Test-Path` on a drive letter) behaves differently on the
two hosts, and the failure is loud, so the cheap check is to run the function once on the host before the pins are written around it.
The same test showed a second trap of hand-built drivers: the generated batch file may hold a line twice (`set "NEED_VISA=1"` is in the
head and in the stub of the subfolder question), so a mutation case edits the head line by its index and not by a text search
(see the entry above on mutation anchors).

## A wording ratchet over console text judges messages the way a person reads them, and its escape hatch needs a ceiling (Item 123)

README REQ-007.20 asks that every message about the EXE build, its check run or its failure says EXE or names the tool. Of the 642 console
messages of `run_setup.bat`, 130 talk about building, bundling, packaging or verifying; 61 already named the EXE or a tool, 36 are about
something else and 33 did not (`Optimized build: declined.`, `the next run will rebuild.`, `Building with the fallback build system only.`),
which no test had ever shown. What made the rule usable and hard to cheat:
- **A message is what the console shows, not a line of the file.** A sentence wraps over several `echo` lines, so the unit is a run of
  consecutive line-start `echo` lines of one label (the trigger word on one line and the EXE on the next is one clean message). A
  `call :log "..."` text (also behind a `call :sub "[TAG] ..."`), a `set /p` or `choice /M` prompt, an inline `if ... echo` and each branch
  of a one-line if/else are messages too. `[DEBUG]`, `[TRACE]` and `[INSTALL]` lines never reach the console and are not judged.
- **A word rule needs an escape hatch, and the hatch needs a ceiling.** Most messages that say "build" are about something else (usage,
  the environment, the interpreter, the user's own program). `tests/exe_wording_exempt.txt` holds the exact normalized text of each, under a
  category with a sentence that says why. An entry no message reads, one the message no longer needs, a duplicate and a category nobody
  uses fail, and the count is capped in the test (33), so growing the list is a change to that number with a reason and never a quiet
  addition. Without the list the rule flags 69 messages and with it 33, so the list is the larger part of the judgement.
- **Reword by inserting or appending.** Tests pin prefixes and substrings of console text (`Optimized build: declined`,
  `[REPAIR] rebuild complete after warnfix.`, `attempting a fallback build`); an edit that only adds words keeps them. Before editing, scan
  `tests/`, the workflows and the docs for each old text, and read the end-anchored regexes by eye (a substring scan cannot see
  `declined\.$`); after editing run the whole suite, because a scan misses what a test builds from parts.
- **A judge of a real run needs floors, taken from a real run.** `self.sysbuild.wording` judges only the timestamped lines of the console
  (the `echo` text of the same messages is the static rule's job) and fails a run that read fewer than 30 lines, 6 about the build, 4 naming
  the EXE or 1 exempt: about two thirds of the first real run (48, 9, 7 after the rewording, 2). A console that stopped before the build
  would otherwise pass for want of violations. Set the first floors low, read the first real run, tighten them in the next commit.
- **A reader of cmd syntax has to apply cmd's rules, or its blind spots are the review findings** (PR #537, six findings and one hole, each real). The
  first reader (1) took `package` only as a noun's neighbour and so never saw the verb (`Package your app now?`, `We could not package
  your app`): the trigger now holds the verb form (`package` followed by `up` or a possessive, not after a determiner) and leaves the noun of
  the dependency messages alone; (2) read each command of a line on its own, so `(echo a & echo Building it) > f.txt` was judged as two
  console messages when cmd sends both to the file: a group that a redirect or a pipe follows is blanked first, while `||` is not a pipe and
  a redirect that follows one command (`echo b > f.txt`) is that command's own; (3) ended an `echo` at any `)`, caret-escaped or not, so
  `echo Note ^) Building it` lost its tail; (4) stopped reading a line at the first log call or prompt, so `call :log "..." & echo ...` hid its
  echo; (5) took everything after `set /p NAME=` for the prompt when no quote followed, so `set /p A=Ready? & echo Building it` hid its echo
  (and `set /p A=<file` was a prompt named `<`): `_prompt_span` ends an unquoted prompt at the first `&`, `|`, `<`, `>` or unmatched `)` that
  no quote or caret protects; (6) took every `<`, `>` or `|` after a group, an echo or a log call for a redirect of standard output, so
  `(echo a & echo Building it) 2>nul`, `echo Building it 2>nul` and `call :log "..." 2>> "%LOG%"`, which all print, were dropped, while
  `echo Step2> f.txt` was read as printing `Step2`: the reader now models what cmd does with a redirect (which stream it names, the
  order from left to right, a digit that starts a word is the handle, `>&2` copies a handle and chains nothing, a pipe ends the command);
  (7) a hole found while rereading, not by a reviewer: the `else` branch of a one-line if/else was read only when the first branch was
  an echo, so `if defined X (set A=1) else (echo Building it)` lost its echo (a command is now cut at the parenthesis that closes its
  group and the tail is read like any other statement). **A reader that answers "does a redirect follow" has to say which stream and in
  what order before it can be right: write the table of cases first (the red tests list about twenty shapes) and let the code follow it.**
  Each fix has a mutation case in `tests/test_exe_wording.py` that fails without it. The first check of rule (2) only asked that two
  words were absent that no line printed, so the group lines passed whatever the reader did: **assert the whole result (`== []`), not the
  absence of a string the case can never produce**.
- **A scenario that installs into "the system Python" must not install into the runner's.** The accept scenario makes a venv from the
  runner's python, puts its `Scripts` folder first on `PATH`, fails the other tiers by decree and answers Y to both consent questions, so
  PyInstaller lands in the venv. It does not verify what is specific to a python.org installation (its folder layout, its registry entries
  and the `py` launcher): the row shows only that the bootstrapper takes the first python it finds, builds with it and runs the EXE.

## A ratchet over existing debt is keyed on the text, has a stale rule and carries a count (Item 132)

`tools/audit_console_messages.py` listed 388 console lines of `run_setup.bat` (366 distinct texts) that the demo doc never quotes (the first
reader's count, see the last bullet for the widened one), and every new message could add to that. "Quote everything" cannot go green on day
one, so the debt is frozen and only new debt fails (`tests/demo_doc_baseline.txt`, `tests/test_demo_doc_ratchet.py`). What keeps a freeze like
that honest:
- **Key it on the message text, never on a line number.** Every edit of the batch file moves line numbers, so a baseline of `line N` entries
  goes red on an unrelated change; a text changes only when someone rewords the message, which is the event to catch. The failure shows the line
  numbers to the reader, the baseline holds none.
- **A frozen list needs a stale rule.** Without one the file can only grow: an entry whose message the doc quotes now, or that no line prints
  any more, keeps listing a debt that is gone. Both fail ("delete the line"), so a reword is reported as one new message and one stale line, and
  the fix is the policy itself (quote the new wording, drop the old line).
- **Put the size next to the list where a reviewer sees it in the diff** (`BASELINE_ENTRIES`, equal to the entry count). Adding a line to get
  green then needs a visible edit of a number, and the quiet way to pass is closed.
- **Check the reader before trusting an empty result.** The test compares what the tool extracts with what the baseline lists, so a tool that
  extracted nothing passes with both sides empty; a floor on the records read (`MIN_RECORDS`) makes that red. The proof that the rule can fail on
  real data, not only on synthetic files, is a run against the real batch file with an empty baseline (366 problems at the red commit, 322 after
  the first quoting slice) and a real baseline with one line dropped.
- **Decide what is not debt before freezing it.** Test-only scaffolding and the `[DEBUG]`, `[TRACE]` and `[INSTALL]` lines that `:log` keeps off
  the live console are not messages a user sees; the first count held 17 of the second kind, lines the doc is right not to show. The
  tool's third bucket, with the reason written next to its pattern, is what kept them off the list.
- **Spot-check the biggest "not quoted" groups against the doc before freezing the list.** The first extraction listed 24 more lines than the
  doc leaves out (412 against 388), because the matcher was stricter than a reader: a batch caret escape such as `^(` prints as `(`, and the
  console text the doc quotes has the plain character; and a quote in the doc that wraps over a line break (or keeps the console's own
  indentation) was compared as written, not as a message is read, with every run of whitespace as one space. Both are fixed in the tool
  (`normalize` drops the escape, `is_covered` flattens whitespace; `tests/test_audit_console_messages.py` has a case for each), and the
  baseline was generated after, so no entry on it is a message the doc already quotes. A frozen list built from a matcher with a flaw would
  start life with entries the stale rule asks to delete.
- **A reader of cmd syntax follows the rules the product follows, and it is widened BEFORE the baseline is merged.** The first reader saw an
  `echo` that starts a line and the first `call :log` of a line, with the text cut at the first quote of either kind. CodeRabbit's review of PR
  #559 named three gaps and the real file confirmed each: a `call :log` text with an apostrophe in it was cut there (18 lines, `it's` and the
  like; cmd's argument delimiter is the double quote, and no line uses a single-quoted form); the inline `if ... echo` and `|| echo`, the tagged
  calls (`call :die "[ERROR] ..." 3`, `:handle_conda_failure`, `:warn_build_incomplete`, which echo their text) and the prompts (`set /p`,
  `choice /M`) were not read at all, so a new `[ERROR]` line in a tagged call could have passed unquoted for good; and a log tag hid any message,
  though only `:log` hides one, a direct `echo [DEBUG] ...` prints. The repository already had a reader that follows cmd's own rules for what
  reaches the console (`tools/exe_wording.py`, Item 123), so the audit loads its `messages()` by path for the shapes the line reader cannot see
  and keeps the line reader for what it did, instead of growing a second reader of its own; the two are one record per message. Widening took
  the records from 842 to 891 (323 echo, 555 log, 13 prompt), kept every old record (18 of them now hold their full text), and the distinct
  unquoted texts from 322 to 346 (7 old texts that were cut at an apostrophe are gone, 31 new ones appeared). **That is why the widening belongs in
  the pull request that first merges the baseline**: afterwards the list may not take in new text, so a wider reader would have to add lines to a
  list that is only allowed to shrink, and the "never add a line to get green" rule would need an exception. The reader got its red proof first,
  too: the new cases (an apostrophe, an inline echo, a tagged call, a prompt, a second log call on one line, `2>>` on a log call, the kind of each
  record, the real command line under `python -I`) were pushed alone and no code changed until the run had been read (run `50267444383`: `self.pytest.unit` red in every lane with 12 failed and no other row red). Two checks before
  the order of merges was decided: a sentence in a docstring about how many lines a rule skips was counted against the file (16 redirected
  line-start echo lines: 12 write to a file, 4 are piped into `findstr`; the first draft said all 16 write to a file), and the reader was run on each
  of eight open pull requests at its head and at its merge base with main (the numbers are deltas): one of them adds six messages the doc does not
  quote, the others none.
- **A reader that decodes, dedupes and classifies must do each of the three once, and by the key that decides what the user sees** (CodeRabbit,
  second review of PR #559: six findings, all real, four of them with no line of the real file to show them today, which is why the real-file
  counts stayed 891 records and 346 entries). (1) Two readers each applied the caret rule to the same text, and a doubled caret
  (`2^^3`, printed `2^3`) became `23`: give each transformation one owner, and let the owner of the text's last step say which texts are
  already decoded (`normalize(..., decode_carets=False)` for what `exe_wording.messages()` has decoded). (2) The dedupe key was the text, so
  `call :log "[DEBUG] x" & echo [DEBUG] x` lost its visible echo and `classify()` then hid the remaining log call: the key is `(kind, text)`,
  because the kind is what decides whether `:log` may hide it. (3) An exemption must follow the mechanism that hides a message, not a property
  of its text: `:die` echoes `[DEBUG] ...` without any tag test, so a tagged call is its own kind and is never log-only. The sibling reader
  reports a log call and a tagged call both as `log`; the audit tells them apart by pairing each message with a `call :log` text of its
  source line (consume-once, by text), using the sibling's own patterns so the two cannot drift. (4) A skip rule keyed on a character (`>`)
  throws away what the character does not mean: `echo text 2>nul` prints; a line-start echo with a redirect goes to the reader that knows
  streams, and so does one with an unescaped `&` or `|` (third review: `echo [TEST] x & echo [WARN] y` was one test-only record that hid the message after the separator, and `echo done & set X=1` had
  `set X=1` in its text; the test that sends a line to the other reader only asks whether a separator is there, because whether it is text, behind a caret or between quotes, is that reader's rule).
  For each, the red tests were synthetic lines (eleven of them failed against the unchanged tool, each for the reason it names), and
  the proof that no real line changed is the record dump of the real file before and after (identical lines and texts, 29 records re-kinded
  from `log` to `tagged`, the same 374 lines and 346 distinct texts; the separator change of the third review moved no record, 891 before and after).
- **Two readers that split a file between them must own exactly the same lines, and "too short to need a quote" is a hole** (CodeRabbit, fourth review of PR #559: two
  findings, both real; the real file shows the first nowhere and the second once). (1) The audit's line reader took `echo text`, while `tools/exe_wording.py` also reads
  `echo.text`, which cmd.exe prints as `text`. The second reader drops a block whose first line the first one owns, so a line that one reads and the other does not is lost
  twice: `echo [INFO] documented message` then `echo.[WARN] newly visible message` was one block named for its first line, dropped as the line reader's, and the
  second message was never seen, so the ratchet could not ask for its quote. One pattern for the one shape (`^echo(?:\.|\s+)(.*)$`) and a test that runs both readers' patterns
  over every spelling and over every line of the real file and demands the same answer (`test_the_line_reader_and_exe_wording_own_the_same_echo_lines`) close it; the spellings
  neither reader knows (`echo(text)`, `echo:text`) are in the test with the fact that the file has none. (2) The first `is_covered` called a message of fewer than 6 characters
  covered, so a new `echo ERROR` needed neither a quote nor a baseline line, and judged a longer message with no 6-character piece by its whole text with the
  placeholders removed, so `dist\<V>.exe` stayed on the baseline although the doc quotes `dist\` and `.exe` around a value. A matcher with a floor on the length it trusts
  needs a rule for what is under the floor that saying nothing cannot satisfy: each piece with a letter or a digit has to be in the doc, decoration only is free. Both rules
  were run on the whole real file and the whole real doc before the fix was kept: 898 records before and after, one message flipped to covered (`dist\<V>.exe`, its baseline
  line deleted, 345 entries) and none flipped to uncovered, which is what shows the stricter rule costs no quote that exists.

## A time limit in the product is measured on the clock of the process it limits, and a test of "any output keeps it going" must hold the input open (Item 124, REQ-018.6)

README REQ-018.6 says the verification run of a new build is force-stopped only if the program printed nothing 30 seconds after it started.
The runner's own unit tests cut the wait to a fraction of a second; no row ran the wait production uses on an EXE the bootstrapper built.
What the two rows (`self.launch.cap.silent`, `.output`) had to get right:
- **The length of the bootstrap is not the stop.** A PyInstaller onefile EXE is two processes. The runner's `Kill()` ends the bootloader and
  its poll loop waits for both pipes to end with no bound of its own, so the bootstrap lasts until the program below the bootloader ends
  (75 seconds for the silent program, not 30). The runner prints `[INFO] Process ID <n>.` right after `Start()`; the script opens that
  process by id as soon as the line is on the console and reads its own start and exit time. The row records, and does not judge, whether
  the program below it outlived the stop (CLAUDE.md Item 110).
- **A silent standard input needs a process, not a redirect.** A file redirect is at its end and answers `input()` at once, so the program
  never waits and the row proves nothing about the cap. The script starts `cmd.exe` with `System.Diagnostics.Process`, keeps the redirected
  `StandardInput` and writes the answer 46 seconds after the program's own first ledger line (so the wait is by the program's clock, not the
  script's) and the judge requires the answer to have come at least 44 seconds after the start. A scenario that closes the input at once
  (`< nul`) is for the silent program only.
- **Do not assert how many problems a judge returns.** A judge written as `if ... elseif` silences a comparison that cannot apply (no answer, so
  no answer delay; no process id, so no lifetime), and the first test of the all-wrong case expected ten and got eight. The test now names each
  problem by its own words. A "can fail" case for a judge is one synthetic run per comparison; assert that the problem sentence names the number.
- **A mutation case needs behavior to change.** `$id = 0` followed by `if (-not [int]::TryParse(...)) { return 0 }` is the same function with
  or without the guard, so no input can show a mutation of it (TryParse leaves 0 behind on failure). The guard was removed from the script, and the
  case now mutates the parse itself into a cast, which throws on a number that does not fit an int and so ends the driver with an error.
- **A test must not print the container it searched.** `assertIn(rid, ids)` printed the whole registry set when an id was missing, which is
  several thousand characters of noise; assert `rid in ids` with a message that names the id and the file. The same mistake over the text of
  `batch-check.yml` (one `assertIn` of a line in the set of all its lines) filled a first run with 2.9 MB, which is how Item 131's unit test
  came to name the missing step or upload line in its own message instead.

## A flag whose effect the check cannot see needs a fixture that discriminates and a control built without the flag (Item 124, REQ-018.19)

README REQ-018.19 says the rebuild after a consented install passes `--hidden-import` and `--collect-submodules` for each installed
module. `self.runtime.install.accept` showed the first flag by behavior (its check run is clean only if the EXE holds the package) and the
second was only a text pin: no program of any row needed it. What it took to show it (`self.runtime.install.submodules`, `tests/test_submodule_row.py`):
- **Probe the premise with the real tool before writing the row.** A venv with PyInstaller 6.22.3 and pyinstaller-hooks-contrib 2026.10 built
  the same program twice on Linux. `--hidden-import=pytz` alone leaves `pytz.reference` out of the EXE (`ModuleNotFoundError: No module named
  'pytz.reference'` at run time), `--collect-submodules=pytz` has it. `xlsxwriter`, the package of the older rows, imports everything it
  has from its `__init__`, so no submodule of it can show the flag. The first guess of a fixture is a guess until a build says so.
- **The scan is blind to it, so the program's own output is the evidence.** `tools/runtime_module_scan.py` reports a TOP-LEVEL name that is
  not installed; a submodule missing from the EXE of an installed package reads as `verified`. The program prints `loaded <name>` for each
  name it loads (both names joined at run time, so neither pipreqs nor PyInstaller sees an import) and a last line, and the row reads
  `~run.out.txt` and `~run.err.txt`, which hold the CHECK run's output after the nested verification.
- **A control is the premise, not a garnish.** The script builds the same program by hand with the rebuild's command line minus the flag under
  test (`--hidden-import=pytz` alone, in `~control\`) and requires that EXE to load the package, lack the submodule and report it missing.
  Without it the row passes whenever the submodule happens to be in the EXE for another reason, and a later PyInstaller or contrib hook that
  starts bringing it with the first flag alone would leave a row that proves nothing and stays green. With it that day is a red row with
  the sentence "already holds pytz.reference", and the repair is another package, not a relaxed row. Pin that the control stays the rebuild
  minus the flag (`:rti_add_hidden` holds exactly the two flags, the control line has no `collect`).
- **A regex that finds a name inside a longer name judges the wrong thing.** `loaded pytz` is the start of `loaded pytz.reference`; the test
  is `(?m)^loaded pytz\s*$` and a mutation case loosens it and must see the run that holds only the submodule pass.
- **An isolating case may be unrealistic.** A control that holds the submodule and still reports it missing never happens, but it is the one
  run that violates only the "already holds" comparison, which is what the mutation case needs. The realistic run (two problems) is asserted
  as well. The control's own build writes files next to the program (`~control_build.log`, `~control_out.txt`, `~control_err.txt`), so they
  are named, in both slash spellings, in the workflow's upload list like the other scenario files.

## A row whose premise is an error the interpreter prints must not rely on the interpreter's wording (Item 124, REQ-018.13)

`self.runtime.scan.skipped` needed a standard library name in the program's stderr as `ModuleNotFoundError: No module named 'fcntl'`, so
that the scan's standard library rule had something to skip. It imported the module for real, and its first run (run `45973055196`, `real`
lane, the only red row of the PR) failed its own precondition with the product right: uv's newest CPython is 3.15, and CPython 3.15 words
a missing top-level standard library module differently, `Standard library module 'fcntl' was not found` in the frozen EXE of that run (a
package nobody installed and a module file next to the script kept the classic sentence there). The scan reads the classic sentence only, so
it skipped the line and named `xlsxwriter` alone, which is the correct outcome, while the row read "the program no longer shows the symptom".
A premise that holds on the interpreters of the sandbox (3.12 and 3.13 print the classic sentence for a missing standard library module)
stops holding the day the lane's interpreter moves.
- **Raise the sentence the contract is about yourself** (`raise ModuleNotFoundError("No module named '" + stdlib + "'")`, caught and
  printed with `traceback.print_exc()`), next to the real import. The row keeps showing what the product does with the classic
  sentence and no longer depends on which wording the interpreter picks. Keep the real import too: it is what proves the program really
  fails the way a user's would, and a later interpreter that goes back to the classic wording changes nothing.
- **A premise check names the sentence it needs** ("holds no `ModuleNotFoundError: No module named` line for fcntl"), so a red run says
  which wording it saw. The row records the lines it found (`stdlibLines`).
- **The unit tests build the stderr of the newest interpreter for the real fixture** (`stderr_python315`, `stderr_of_fixture_python315`,
  and a fixture program run on the host, `FixtureProgramRunsHere`) and show the vacuous pass without the hand-raised sentence:
  `test_the_hand_raised_classic_sentence_is_what_gives_the_standard_library_rule_something_to_skip`.
- **Read what an interpreter prints from a probe run, not from memory.** A probe that imports a missing standard library module, a missing
  package and a missing submodule, run under 3.12, 3.13 and 3.15.0b4 (`/root/.local/bin/python3.15` in the sandbox) with and without `-S`,
  showed the three wordings: the classic sentence, the 3.15 standard library sentence (`Unsupported platform for Windows-only standard
  library module 'msvcrt'` on Linux, the same with and without site) and the classic sentence with the `Site initialization is disabled`
  hint (3.15 with `-S`, and the frozen EXE). Which of them a frozen EXE prints for a given module is the real run's to say.

## "Not in the build" is shown by looking inside the build, with an instrument that is shown to see the thing (Item 131, REQ-007.12)

README REQ-007.12 says an installed library that the program does not use stays out of the EXE. Its only check was a unit test of the helper that
chooses the `--collect-submodules` flags, which shows what the helper prints and nothing about what PyInstaller put into the file. A negative claim
about an artifact ("X is not in it") also passes when the listing could not see X, when X could not have been collected whatever the flags were, or
when the program could not have used X anyway. `self.collect.unused` (`tests/selfapps_unused_pkg.ps1`) rules each out:
- **Read the artifact's own table of contents, not a log of the build.** PyInstaller's archive viewer
  (`python -m PyInstaller.utils.cliutils.archive_viewer -l -r -b <exe>`, `-r` goes into the inner archive) lists the frozen modules of a one-file
  EXE; a probe build of a program that uses the standard library only had 124 entries (PyInstaller 6.22.3, Linux). The listing names the EXE in its
  header, so no name it shows (the EXE's, the control's) may contain the package name, or "no line names plotly" can never be true.
- **Build a control with the thing in it and require the instrument to see it.** The same program built by hand with `--collect-submodules=plotly`
  had 1831 entries, 1522 of them plotly. A row that required "no plotly line" alone would pass on an empty listing or on a viewer that failed to
  run; the floors (at least 40 entries and a `json` entry for the default listing, at least 100 package lines for the control) turn both into a red
  row, because they require the evidence a real listing holds. **The floors do not say which file was listed**: that is decided by the path the
  script builds for the viewer (`dist\<env>.exe` of the program folder, its existence checked first, and the same file the row then starts), and
  `Get-ListingFacts` takes only the listing text and the package name, so it never compares the archive name with the expected EXE. A listing of
  some other stdlib-only EXE would pass the floors; the right file is the path's guarantee and the right content is the floors', and a change
  to either one keeps the two apart. When a later plotly or PyInstaller changes either build, the row says which half moved.
- **Ask the running EXE too.** The program asks `importlib.util.find_spec` for `json` and for the package, its name joined at run time so that no
  static scan sees an import; in a one-file EXE the answer is about what was frozen, so `unused=False` is the EXE saying it does not hold the
  package and the control's `unused=True` shows the question can say yes.
- **A premise the row does not control is asserted, not assumed.** The package is installed (the run's pip freeze lists it: a run that never installed
  it keeps nothing out), and the discovery steps that could add packages of their own (`HP_SKIP_PIPREQS`, `HP_SKIP_AUTOPEP_DISCOVERY`,
  `HP_SKIP_NIVISA`) are switched off so that only `requirements.txt` decides.

## A path or a note printed inside a block ends the block, and cmd refuses a redirect written in front of `for` (Items 139, 140)

`%VAR%` inside a `( )` block is put into the text when the block is read, so a `)` in it (`New folder (2)`, `app (1).py`, the note
`(pipreqs skipped for uv mode)`) closes the block early: the run stops with "was unexpected at this time" or a line is cut and both
branches of an if/else run. An unquoted `&` splits any line into two commands. Print such a value through
`for /f "eol=| delims=" %%L in ("%VAR%") do ... %%L`. A line kept out of a block (`if defined X >> "file" echo ...`) is safe from the
`)` only; a value that can hold `&` still needs the `for /f` form. `:log` and `:die` escape `&` in their own message. They must
not escape `^` too: they are reached only through `call`, which doubles every caret, quoted ones included, and the echo halves it
(`self.pathchars.caret`). **A redirect may not stand in front of `for` or `if`**: `> "file" for /f ...` stops the whole batch
with "for %L in was unexpected at this time." (exit 255). Write `(for /f ...) > "file"` or put the redirect after `do`.
`eol=|` is needed because FOR /F skips a string that begins with its default `;` and runs the body not at all, so a file named `;x.py`
vanishes from the line; `|` cannot be in a Windows file name.
`tests/test_block_paren_paths.py` holds both rules; `tests/selfapps_path_chars.ps1` (`self.pathchars.*`) runs such folders.

---

## Two optional `\s*` next to each other make a failing match take minutes (PR #587, CodeQL)

`dep_join.py`'s first line pattern read `\s*` in front of an operator and `\s*,?` behind the version, and `\s*\)?\s*` at the end.
The same run of spaces could be split between them in many ways, so a line that ends in something unexpected (a marker after
several spaced clauses) was tried every way before it failed. **Rule: every run of whitespace has exactly one place in the pattern
that can eat it: write `(?:,\s*)?` and `(?:\)\s*)?`, not `\s*,?` and `\s*\)?`.** Test the failing case with a timeout in a child
process, and check a rewritten pattern against the old one on random strings built from its own tokens.

---

## A frozen EXE words a self-shadowing import two ways; a hint that reads the error must read both (PR 590)

`qrcode.py` doing `import qrcode` ends as `AttributeError: partially initialized module 'qrcode' from '...\qrcode.py' has no attribute ...`.
`from qrcode import QRCode` in the same file ends as `ImportError: cannot import name 'QRCode' from partially initialized module 'qrcode'
(most likely due to a circular import) (...\qrcode.py)`: no `from '...'`, the path follows in brackets. Neither carries the "consider
renaming" text a plain interpreter adds, so probe wording with a real PyInstaller build, and give a row each form of the statement.

---

## A change that keeps text in a file has to check every program that reads that file (Item 145)

The merge began to keep the user's end-of-line comments in `requirements.txt`. The unit tests of the merge passed, and the
real-lane header row went red: `uv add --script` refuses an argument with a comment, so the script header got no list, and
`prep_requirements.py` dropped a version bound from the conda list. `uv pip install -r` reads comments, which is why the
install still worked. **Rule: when a file gains or keeps something, list its readers and give each one a test with that
input.** A step that turns a line into a command argument must strip ` #...` itself.

---

## A row that says "this was built" has to rule out a pip cache (PR 601 review)

`self.embed.sdist.build` requires that the embedded Python installs `docopt==0.6.2`, which ships no wheel. pip keeps the wheel
it builds and installs it from `%LOCALAPPDATA%\pip\Cache` the next time, and another scenario of the same job builds docopt,
so the row could pass with a broken build path. The run now has a `PIP_CACHE_DIR` of its own (`PIP_NO_CACHE_DIR` cleared, or
the cache is off) and the row counts `wheels\...\docopt-0.6.2-*.whl` in it. pip's `--isolated` ignores `PIP_` variables, but
only the uv tar retry (`:uv_pip_tar_retry`) passes it; the embedded tier's own pip calls do not, so the private cache works.
