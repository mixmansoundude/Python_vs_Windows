# Demo: what the user actually sees

**Status: living demo report, NOT an authoritative or direction-providing document.** This walks
through specific tested scenarios and shows exactly what text lands on the user's screen. Purpose:
let a human review the actual console output, spot anything confusing or alarming, and catch code
paths that report something unexpected. **This doc reflects the LATEST state of the code only --
it is not a history of how things changed.** When a message's wording changes, replace the quote
in place; don't keep the old one around for context. Ongoing investigation notes, dead ends, and
day-to-day refinement-pass checks belong in `docs/agent-scratchlog.md` (internal working notes),
not here. Unresolved design questions belong in `docs/open-questions.md`, not here.

**House style, stated once here rather than repeated per-scenario:** this doc describes CURRENT
behavior, not a changelog of how it got that way. Avoid narrating this document's own revision
history inside scenario prose (phrasing like "not yet re-confirmed against a fresh capture," "the
earlier scan of this scenario quoted only X," or hedging a quote as "the CURRENT shipped wording"
as if some other wording still mattered) -- that's bookkeeping for whoever edits this file next,
not something a reader trying to understand the bootstrapper needs. Likewise, don't cite this
repo's own internal backlog-item numbers or "Active Backlog item N" bookkeeping as part of the
user-facing description; point to `docs/agent-lessons-learned.md` /
`docs/agent-interconnect.md` / `docs/agent-closed-backlog.md` directly instead if a pointer is
genuinely useful. **A real historical GOTCHA is a different thing and stays welcome** -- a bug that
shaped current behavior, worth knowing so a reader doesn't rediscover it the hard way, is exactly
the kind of content this doc wants (see Scenario 29, Scenario 39 for two kept in full). The
distinction is between explaining what the reader is looking at right now versus narrating how
this document itself was assembled. When a mechanism is genuinely covered by README.md or
`run_setup.bat`'s own source/comments, cite those first -- they're the product-facing docs a reader
of this file is more likely to already be looking at; reach for the internal `docs/agent-*.md`
engineering docs only for detail that has no README/source equivalent (implementation-level
CMD/PowerShell quirks, cross-component interconnects, and similar maintainer-facing reasoning).

**See also:** `docs/lessons-uv-pyinstaller-recipe.md` shows, in five commented PowerShell lines per recipe, how to get a one-file EXE from a single PEP 723 script with uv alone, with no bootstrapper, and what those lines leave out compared with everything described below.

**House rule -- minimum context per scenario:** every scenario (each numbered "Scenario N" or
equivalent standalone walkthrough entry) shows at least 5 distinct user-visible-output quotes
(lines drawn from the actual bootstrapper console/log output shown in the fenced blocks below it),
not counting input/output *file* contents (`.py`, `.toml`, `requirements.txt`, etc.) or raw
NDJSON/status-file dumps shown only as supporting evidence. A scenario this thin on real quotes
usually means not enough was captured to give a reader real context -- add more before considering
it done, even if the mechanism itself is fully explained in prose.

**House rule -- no internal-only text in a user-visible quote:** a fenced block presented as "what
the user sees" must never contain something a real end user, double-clicking `run_setup.bat` with
no environment variables set, would not actually see on their own screen -- this includes literal
`[TEST]` tags, `HP_TEST_FORCE_*`/other env-var names, "simulating"/"for this test" phrasing, or any
other CI-test-harness-only artifact. When a real capture's own trigger was a test hook, say so in
the surrounding PROSE (never inside the quoted block itself), and either omit the corresponding
line entirely (if the real mechanism is silent at that point) or replace it with the genuine
real-user-equivalent line, extrapolated from `run_setup.bat`'s own source and clearly labeled
`[Extrapolated Branch]` if it isn't independently confirmed by a different real capture.

**House rule -- every console message is quoted here:** each message that `run_setup.bat` prints to the
console (an `echo`, a `call :log` or tagged call such as `call :die "[ERROR] ..."`, or a prompt, with the
literal parts of its text matching a quote anywhere in this doc) is quoted in this doc or is on the frozen
list `tests/demo_doc_baseline.txt`, which holds the messages this doc does not quote yet. A `[DEBUG]`,
`[TRACE]` or `[INSTALL]` message that goes through `:log` is hidden from the console by default (`:log` keeps it in
`~setup.log` and shows it only when `HP_VERBOSE_CONSOLE=1` is set), and the test-only lines this doc already leaves
out are not counted. The unit test
`tests/test_demo_doc_ratchet.py`, which every CI lane runs, fails when `run_setup.bat` gains or rewords a message
that neither this doc nor the list has, and when a listed message becomes quoted here or is no longer printed, so
the list only shrinks: quote a message in the scenario that shows it, then delete its line from the list and lower
the count the test names. `python tools/audit_console_messages.py` prints the messages this doc does not quote yet,
with their lines in `run_setup.bat`.

**Sourcing convention:** every quoted block carries one explicit provenance label -- REAL CI
CAPTURE (copied verbatim from a real GitHub Actions job log, cited with run ID, job ID, lane, and
test file), a source excerpt (taken directly from `run_setup.bat`'s current source because no CI
run has exercised that exact wording yet), or, for the composite walkthroughs in Part VII,
`[Extrapolated Branch]` (assembled by splicing several independently-real fragments together, each
already cited in its own originating scenario). A source excerpt or a composite splice is never
described as a job log or presented as a single real capture.

**Wording added after a capture** is never edited into a captured block. Item 94a (2026-10-31) added
one sentence to each of two prompts and one line to the syntax-error report, all source excerpts:
`*** A second run repeats whatever your program does, such as changing files or sending messages, so say
no if running it twice could cause harm. ***` (second line of the post-execution checkpoint prompt),
`*** Building it starts your program once more for up to 30 seconds to check it works, so say no if
running it twice could cause harm. ***` (last line of the optimized-build offer's text) and `*** The
mistake is in your own program. It is not a problem with installing dependencies or with building the
EXE. ***` (the line after the syntax-error report's heading). Scenario 5 shows both prompts with their
sentence, and the extrapolated walkthroughs (Scenarios 32, 33 and 35) carry them too, as does the checkpoint panel of
Scenario 34; the captured blocks of
every other scenario were taken before the change and do not contain them. Item 97 (2026-11-06) added one question
before the `--hidden-import` repair loop starts the program again (five heading lines, the timed `choice` text and a
log line, all source excerpts); Scenario 35 carries it, and the captured blocks of Scenario 16 and the other repair
scenarios were taken before it and do not contain it. Item 123 (2026-11-15) put the word EXE, or the tool's name, into 33 messages that said
build, rebuild, bundle, package or verify without saying what they were about, by inserting or appending words only: `[INFO] Optimized build:
declined.` now continues `No optimized EXE was built and your current EXE is unchanged.`, `[REPAIR] rebuild complete after warnfix.` continues
`The standalone EXE was rebuilt.`, `warnfix: some modules could not be automatically bundled` continues `into the EXE`, and the optimized-build
offer has a third line (`*** It is a second standalone EXE, built with Nuitka, and it replaces your current EXE only if it builds and runs. ***`).
Scenario 5 (a capture taken after the change), Scenario 40d and the source excerpts (the no-interpreter message of Scenario 29, Scenario 35
and the disk-space message of Scenario 18) carry the new wording; the captured blocks of the
other scenarios were taken before the change and show the shorter text, and so do the extrapolated walkthroughs that splice them.
On 2026-12-05 three prompts were reworded after a field report that their purpose was not clear, all source excerpts: the
second line of the post-execution checkpoint now opens with its reason (`*** As an extra diagnostic check, ...`), each
choice of the last-chance offer says what it does and what it leaves unchanged (Scenario 45), and the closing
`[HINT][RUNTIME_MISMATCH]` note after a failed EXE run is two plain lines that say an EXE and the interpreter often behave
differently (Scenario 31). On 2026-12-26 the lines of the last-chance offer about `[W]` and `[N]` were reworded so that
neither speaks of a warning the reader has not seen, and a program that still stops with an error after `[C]` under
Miniconda is now asked one question, `Did it work anyway?` (both Scenario 45, source excerpts). Scenario 5, the extrapolated walkthroughs (Scenarios 32, 33 and 35) and the checkpoint panel of
Scenario 34 carry the new checkpoint line, Scenario 31 shows the new note after its two captures, and the captured blocks of
the other scenarios were taken before the change and show the older checkpoint line. The `[INFO] Elevated: yes|no` line (README
REQ-008.17) that every run prints right after the host lines is shown in Scenario 2 from a current capture; the older captured
blocks of the other scenarios were taken before it existed and do not contain it.
On 2026-12-18 the note before the EXE build about the drive message was reworded after field feedback that
it called two lines one line and named a missing drive, a source excerpt: `[INFO] Windows may print one or more lines next saying it cannot find the drive specified. Your program is not running yet, so they do not come from it, and the EXE build carries on. They are safe to ignore.`
Scenario 4 shows it after its capture and the extrapolated walkthrough of Scenario 32 carries it; the
captured blocks of Scenarios 4 and 37 were taken before the change and show the older note.

**Scope:** grouped by feature area, ordered roughly the way a real user would actually encounter
each area -- the default happy path and its immediate variations first, narrower and more advanced
topics last -- rather than the order each was originally reviewed. Fifteen Parts total; see the table
of contents for the full current list. Extend with a new Part as new feature areas get reviewed,
rather than growing any existing Part indefinitely.

**Console vs. `~setup.log`:** the bootstrapper writes to two different places that are easy to
conflate:
- The **live console** (what a real user watching the window sees) -- everything `:log` echoes,
  plus a handful of raw tool-output lines that aren't redirected.
- **`~setup.log`** (the internal file record) -- receives everything the console does, PLUS extra
  content deliberately redirected away from the console (e.g. the full raw PyInstaller warn-file
  dump). A CI test's "bootstrap log" capture (`cmd /c "call run_setup.bat > log 2>&1"`) matches the
  CONSOLE view, not `~setup.log`. Quotes below are from the console-equivalent capture unless
  stated otherwise.

## Table of contents

- [Part I: Default double-click happy path (uv-first, fresh machine, zero flags)](#part-i-default-double-click-happy-path-uv-first-fresh-machine-zero-flags)
  - [Scenario 1: No `.py` files at all -- the graceful `no_python_files` exit](#scenario-1-no-py-files-at-all----the-graceful-no_python_files-exit)
  - [Scenario 2: Pre-flight guards, lock acquisition, and entry detection on a clean run](#scenario-2-pre-flight-guards-lock-acquisition-and-entry-detection-on-a-clean-run)
  - [Scenario 3: Provider acquisition and dependency install (uv-first)](#scenario-3-provider-acquisition-and-dependency-install-uv-first)
  - [Scenario 4: Build, verify, and the final status panel](#scenario-4-build-verify-and-the-final-status-panel)
  - [Scenario 5: The two elective prompts a real user faces after every successful run](#scenario-5-the-two-elective-prompts-a-real-user-faces-after-every-successful-run)
- [Part II: Second run, nothing changed (repeat-run fast paths)](#part-ii-second-run-nothing-changed-repeat-run-fast-paths)
  - [Scenario 6: The EXE fast path (nothing changed at all)](#scenario-6-the-exe-fast-path-nothing-changed-at-all)
  - [Scenario 7: Source touched just enough to force a rebuild, but the environment is reused](#scenario-7-source-touched-just-enough-to-force-a-rebuild-but-the-environment-is-reused)
- [Part III: User configuration and CLI overrides](#part-iii-user-configuration-and-cli-overrides)
  - [Scenario 8: `PVW_PYTHON_EXE` / `PVW_UV_EXE` / `PVW_TARGET_PY` / `PVW_WORKSPACE` / `PVW_BUILDER`](#scenario-8-pvw_python_exe--pvw_uv_exe--pvw_target_py--pvw_workspace--pvw_builder)
  - [Scenario 9: `PVW_CONDA_EXE` and its interaction with the conda self-heal flow](#scenario-9-pvw_conda_exe-and-its-interaction-with-the-conda-self-heal-flow)
  - [Scenario 10: Drag-and-drop / CLI entry-file override (REQ-011 same-directory rule + REQ-002 priority)](#scenario-10-drag-and-drop--cli-entry-file-override-req-011-same-directory-rule--req-002-priority)
- [Part IV: Adversarial and recovery branches](#part-iv-adversarial-and-recovery-branches)
  - [Scenario 11: Network connectivity check and transient-retry (REQ-013 + REQ-022)](#scenario-11-network-connectivity-check-and-transient-retry-req-013--req-022)
  - [Scenario 12: Corrupted-conda self-heal (detect / decline / accept)](#scenario-12-corrupted-conda-self-heal-detect--decline--accept)
  - [Scenario 13: Miniconda install chain (AllUsers -> JustMe -> both-failed)](#scenario-13-miniconda-install-chain-allusers---justme---both-failed)
  - [Scenario 14: Standalone embed-tier download (REQ-009 Tier 5) -- decline and real success](#scenario-14-standalone-embed-tier-download-req-009-tier-5----decline-and-real-success)
  - [Scenario 15: REQ-009 provider cascade -- one real run showing the FULL chain](#scenario-15-req-009-provider-cascade----one-real-run-showing-the-full-chain)
  - [Scenario 16: `--hidden-import` auto-recovery (success and exhaustion)](#scenario-16---hidden-import-auto-recovery-success-and-exhaustion)
  - [Scenario 17: Warnfix repair loop (success, and the failure that feeds the cascade)](#scenario-17-warnfix-repair-loop-success-and-the-failure-that-feeds-the-cascade)
  - [Scenario 18: Pre-flight guards actually firing](#scenario-18-pre-flight-guards-actually-firing)
  - [Scenario 19: Concurrent-instance lock contention (REQ-024)](#scenario-19-concurrent-instance-lock-contention-req-024)
- [Part V: Remaining branches (dependency source precedence, write-back, and misc)](#part-v-remaining-branches-dependency-source-precedence-write-back-and-misc)
  - [Scenario 20: Git config merge (`.gitignore`/`.gitattributes`, REQ-015)](#scenario-20-git-config-merge-gitignoregitattributes-req-015)
  - [Scenario 21: Python-version precedence (REQ-004) and dependency-source precedence (`pyproject.toml`)](#scenario-21-python-version-precedence-req-004-and-dependency-source-precedence-pyprojecttoml)
  - [Scenario 22: PEP 723 dependency write-back (REQ-005.11) -- the fresh-install trigger](#scenario-22-pep-723-dependency-write-back-req-00511----the-fresh-install-trigger)
  - [Scenario 23: `HP_PVW_KNOWN_IDEMPOTENT` execute-mode discovery (REQ-005.13)](#scenario-23-hp_pvw_known_idempotent-execute-mode-discovery-req-00513)
  - [Scenario 24: NI-VISA detection and install outcome (REQ-008)](#scenario-24-ni-visa-detection-and-install-outcome-req-008)
  - [Scenario 25: pandas/openpyxl heuristic dependency augmentation (REQ-005.8)](#scenario-25-pandasopenpyxl-heuristic-dependency-augmentation-req-0058)
  - [Scenario 26: Conda base periodic update](#scenario-26-conda-base-periodic-update)
  - [Scenario 27: REQ-014 system-Python consent -- ACCEPT](#scenario-27-req-014-system-python-consent----accept)
- [Part VI: Additional branches found in a full-file sweep](#part-vi-additional-branches-found-in-a-full-file-sweep)
  - [Scenario 28: Interactive entry picker -- multiple `.py` files, no clear winner (REQ-002)](#scenario-28-interactive-entry-picker----multiple-py-files-no-clear-winner-req-002)
  - [Scenario 29: Pre-flight syntax-error rejection (REQ-021), and a real bug it exposed](#scenario-29-pre-flight-syntax-error-rejection-req-021-and-a-real-bug-it-exposed)
  - [Scenario 30: REQ-007 system-Python build consent, and the resulting no-EXE interpreter path](#scenario-30-req-007-system-python-build-consent-and-the-resulting-no-exe-interpreter-path)
  - [Scenario 31: EXE smoke-run diagnostic hints (companion to Scenario 16)](#scenario-31-exe-smoke-run-diagnostic-hints-companion-to-scenario-16)
- [Part VII: Full startup-to-shutdown walkthroughs](#part-vii-full-startup-to-shutdown-walkthroughs)
  - [Scenario 32: Full walkthrough -- the ordinary happy path, start to shutdown](#scenario-32-full-walkthrough----the-ordinary-happy-path-start-to-shutdown)
  - [Scenario 33: Full walkthrough -- uv can't resolve a dependency, cascades to conda, which does](#scenario-33-full-walkthrough----uv-cant-resolve-a-dependency-cascades-to-conda-which-does)
  - [Scenario 34: Full walkthrough -- warnfix repair and rebuild, start to finish](#scenario-34-full-walkthrough----warnfix-repair-and-rebuild-start-to-finish)
  - [Scenario 35: Full walkthrough -- `--hidden-import` auto-recovery succeeds on the first rebuild](#scenario-35-full-walkthrough------hidden-import-auto-recovery-succeeds-on-the-first-rebuild)
  - [Scenario 36: Full walkthrough -- `HP_PVW_KNOWN_IDEMPOTENT`, with the actual input and output files](#scenario-36-full-walkthrough----hp_pvw_known_idempotent-with-the-actual-input-and-output-files)
- [Part VIII: AV-Safe Build Path (Nuitka fallback)](#part-viii-av-safe-build-path-nuitka-fallback)
  - [Scenario 37: PyInstaller build fails, Tier A (Nuitka) fallback succeeds](#scenario-37-pyinstaller-build-fails-tier-a-nuitka-fallback-succeeds)
  - [Scenario 38: PyInstaller build fails, Tier A fallback ALSO fails (tier exhaustion)](#scenario-38-pyinstaller-build-fails-tier-a-fallback-also-fails-tier-exhaustion)
    - [38a. `execfail` -- the PyInstaller build command itself fails](#38a-execfail----the-pyinstaller-build-command-itself-fails)
    - [38b. `output_vanish` -- PyInstaller succeeds, then the EXE disappears immediately](#38b-output_vanish----pyinstaller-succeeds-then-the-exe-disappears-immediately)
  - [Scenario 39: Tier A + hidden-import auto-recovery skip guard](#scenario-39-tier-a--hidden-import-auto-recovery-skip-guard)
  - [Scenario 40: Requirement 9 -- elective "want an optimized build too?" offer](#scenario-40-requirement-9----elective-want-an-optimized-build-too-offer)
    - [40a. `accept` -- a real optimized build succeeds and is swapped in](#40a-accept----a-real-optimized-build-succeeds-and-is-swapped-in)
    - [40b. `forcefail` -- accepted, but the build fails; original EXE is left untouched](#40b-forcefail----accepted-but-the-build-fails-original-exe-is-left-untouched)
    - [40c. `swapfail` -- verified build, but the final swap step fails; original EXE is left untouched](#40c-swapfail----verified-build-but-the-final-swap-step-fails-original-exe-is-left-untouched)
    - [40d. `decline` -- the question is asked and the answer is no](#40d-decline----the-question-is-asked-and-the-answer-is-no)
    - [Reactive-only failure hint (both Tier A and requirement 9's real-build-failure paths)](#reactive-only-failure-hint-both-tier-a-and-requirement-9s-real-build-failure-paths)
- [Part IX: CLI interactivity, argv passthrough & honest messaging](#part-ix-cli-interactivity-argv-passthrough--honest-messaging)
  - [Scenario 41: Interactive verification -- live-tee, activity-aware kill, and the quit-prompt hint](#scenario-41-interactive-verification----live-tee-activity-aware-kill-and-the-quit-prompt-hint)
  - [Scenario 42: Argv passthrough (REQ-026) -- launch arguments through the bootstrapper](#scenario-42-argv-passthrough-req-026----launch-arguments-through-the-bootstrapper)
  - [Scenario 43: Honest ambiguous-exit messaging (REQ-027)](#scenario-43-honest-ambiguous-exit-messaging-req-027)
    - [43a. No-EXE path, interpreter also failed](#43a-no-exe-path-interpreter-also-failed)
    - [43b. Cached-EXE fast path, kept despite a non-zero exit](#43b-cached-exe-fast-path-kept-despite-a-non-zero-exit)
    - [43c. Argument hint after a failed check run (REQ-016.10 to REQ-016.13)](#43c-argument-hint-after-a-failed-check-run-req-01610-to-req-01613)
    - [43d. An EXE that loses what the program saves (REQ-016.25 to REQ-016.29)](#43d-an-exe-that-loses-what-the-program-saves-req-01625-to-req-01629)
- [Part X: Confirmed layered multi-mechanism recovery chain (real E2E evidence)](#part-x-confirmed-layered-multi-mechanism-recovery-chain-real-e2e-evidence)
  - [Scenario 44: Full walkthrough -- cascade, warnfix, hidden-import recovery, and native-DLL bundling, all in one real run](#scenario-44-full-walkthrough----cascade-warnfix-hidden-import-recovery-and-native-dll-bundling-all-in-one-real-run)
- [Part XI: Questions after a failed run (last-chance offer and window question)](#part-xi-questions-after-a-failed-run-last-chance-offer-and-window-question)
  - [Scenario 45: The last-chance offer after a failed run, and the window question](#scenario-45-the-last-chance-offer-after-a-failed-run-and-the-window-question)
- [Part XII: A project laid out as a package (change 6)](#part-xii-a-project-laid-out-as-a-package-change-6)
  - [Scenario 46: A `__main__.py` further down, and an entry file that belongs to a package](#scenario-46-a-__main__py-further-down-and-an-entry-file-that-belongs-to-a-package)
- [Part XIII: Packages a program asks for while it runs (the runtime install offer)](#part-xiii-packages-a-program-asks-for-while-it-runs-the-runtime-install-offer)
  - [Scenario 47: A program that names a missing module while it runs, and the one question that follows](#scenario-47-a-program-that-names-a-missing-module-while-it-runs-and-the-one-question-that-follows)
- [Part XIV: Where the package list comes from (dependency lists, the dependency scan and the install)](#part-xiv-where-the-package-list-comes-from-dependency-lists-the-dependency-scan-and-the-install)
  - [Scenario 48: Three dependency lists become one, and a change you make stays](#scenario-48-three-dependency-lists-become-one-and-a-change-you-make-stays)
  - [Scenario 49: The dependency scan, and what it says when it cannot finish](#scenario-49-the-dependency-scan-and-what-it-says-when-it-cannot-finish)
  - [Scenario 50: Installing the packages, and what the console says when it does not work](#scenario-50-installing-the-packages-and-what-the-console-says-when-it-does-not-work)
- [Part XV: When the preferred Python provider cannot be used](#part-xv-when-the-preferred-python-provider-cannot-be-used)
  - [Scenario 51: uv cannot be used, or cannot make the environment](#scenario-51-uv-cannot-be-used-or-cannot-make-the-environment)
  - [Scenario 52: The embedded Python](#scenario-52-the-embedded-python)
  - [Scenario 53: A local virtual environment](#scenario-53-a-local-virtual-environment)
  - [Scenario 54: Miniconda, the PVW_PROVIDER switch and the memory of what worked](#scenario-54-miniconda-the-pvw_provider-switch-and-the-memory-of-what-worked)

---

## Part I: Default double-click happy path (uv-first, fresh machine, zero flags)

**Scope note:** this Part opens the document with what a completely ordinary run looks like end to
end -- one `.py` file, no test hooks, no prior state, no flags, uv reachable (the REQ-009 default,
`uv -> conda -> embed -> venv -> system`). This is what the large majority of real users actually
see; narrower/advanced feature areas (the AV-Safe Build Path's Nuitka fallback, CLI-interactivity
internals) are covered later, in Part VIII and Part IX. Evidence is pulled from a recent fully-green
run (`30328748330`, commit `5872028`, all lanes
green) rather than any single dedicated "happy path" test -- no such test exists as one file, so
each piece below is sourced from whichever real, non-`HP_CI_SKIP_ENV` sub-bootstrap in that run
exercises it most faithfully (mainly `tests/selfapps_envsmoke.ps1`'s real env-smoke sub-bootstrap
and `tests/selftest.ps1`'s stub-app fast path), cited individually per item.

**A structural caveat that applies to every scenario in this Part, stated once here instead of
repeated per-scenario:** every CI lane sets `HP_CI_LANE` at the job level (`batch-check.yml`),
which silently auto-declines every consent prompt in the file the instant it's reached, with no
wait. A genuine double-click has neither `HP_CI_LANE` nor `HP_NONINTERACTIVE` set, so any
prompt this Part encounters would, for a real user, actually pause and wait for a keypress (or,
for the one genuinely timed gate, wait up to its timeout) instead of resolving instantly. Scenario
11 below covers this distinction in detail for the two prompts that fire on this exact happy path;
it applies identically to every other consent gate documented elsewhere in this file.

### Scenario 1: No `.py` files at all -- the graceful `no_python_files` exit

**What's tested:** `self.empty_repo.msg` (`tests/selftest.ps1`, `real` lane, real, passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

Referenced throughout this document (e.g. Scenario 3's note that this repo's own bootstrapper
root, which has no loose `.py` files, exercises this exact path) but never shown directly: when
`PYCOUNT` (a plain `dir /b /a-d *.py` count) is zero, the bootstrapper takes the shortest path in
the entire file -- no provider selection, no dependency install, nothing network-touching at all,
skipping straight to a graceful, successful exit:

```
[INFO] Environment name: _selftest_empty
[INFO] Host OS: Microsoft Windows [Version 10.0.26100.32995]
[INFO] Host PowerShell: 5.1.26100.32995
[INFO] Python file count: 0
Python file count: 0
No Python files detected; skipping environment bootstrap.
[INFO] No Python files detected; skipping environment bootstrap.
```

(the last message genuinely appears twice, back to back, in the real captured log -- once as a
plain `echo` straight to console with no timestamp, once through `:log`'s own timestamped form
written to both console and `~setup.log`; the block above shows both, with the second line's
real timestamp prefix, e.g. `Tue 07/28/2026  4:29:15.97`, omitted here since it carries no
information beyond confirming the two lines are adjacent). `~bootstrap.status.json` reads
`{"state":"no_python_files","exitCode":0,
"pyFiles":0}` -- a real user who double-clicks the bootstrapper in an empty folder, or in the
wrong folder entirely, gets a clear, immediate, non-alarming message rather than the bootstrapper
attempting (and inevitably failing) to build an environment for nothing.

**Two hints for two ordinary mistakes.** A run that finds no `.py` file looks twice more before it
ends, because two mistakes give the same silence. The exit code stays 0 and the status stays
`no_python_files` either way.

A file saved as `script.py.txt` (Windows hides the `.txt` by default) gets the first hint. It does not
name the file, because a name can hold an `&` that the console would read as a command.

**Source:** source excerpt, `run_setup.bat` `:check_hidden_ext_hint`; row `self.empty_repo.pytxt_hint` (`tests/selftest.ps1`).

```
Hint: found a file ending in .py.txt -- Windows may be hiding known file extensions.
In File Explorer's View tab, turn on File name extensions, then rename the file so it ends in .py instead of .py.txt.
[INFO] REQ-002: found a *.py.txt file -- Windows may be hiding known file extensions.
```

A `.py` file one folder down, the layout an unzipped project often has, gets the second (timestamps
omitted):

**Source:** REAL CI CAPTURE, run `51834370226`, job `160250298498` (`conda-full` lane), row `self.empty_repo.subfolder_hint` (`tests/selftest.ps1`).

```
[INFO] Python file count: 0
Python file count: 0
No Python files detected; skipping environment bootstrap.
[INFO] No Python files detected; skipping environment bootstrap.
Hint: found .py file(s) in a subfolder, but this script only looks in the exact folder it is in.
Move run_setup.bat next to your scripts, or move your scripts up into this folder, then run it again.
[INFO] REQ-002: found .py file(s) in an immediate subfolder; this script only scans its own folder.
```

**A folder with a Jupyter notebook and no `.py` file** (source excerpt of `:check_notebook_hint`, README REQ-002.40). Before, the empty-folder
lines above were all a person with a notebook got to see. These follow them now, and nothing else changes:

```
Hint: found a Jupyter notebook, a file ending in .ipynb. This script runs .py files, so save the notebook as one first:
  In Jupyter: File, Save and Export Notebook As, Executable Script.
  In VS Code: Export, at the top of the notebook, then Python Script.
  With neither: open it at colab.research.google.com, which needs a Google account, then File, Download, Download .py.
Put the .py file in this folder. Lines in it that start with ! or get_ipython work only in a notebook, so delete them:
this script installs the packages itself. Then run it again.
[INFO] REQ-002: found a *.ipynb file and no .py file; said how to save a notebook as a .py file.
```

### Scenario 2: Pre-flight guards, lock acquisition, and entry detection on a clean run

**What's tested:** no single dedicated test asserts the CLEAN (non-firing) pass of these checks --
`docs/agent-ndjson.md` only registers rows for the *firing* branches (`self.warn.onedrive`,
`self.longpath.near.at`, `self.warn.sysdir`, `self.stub.lock_held_decline`, etc.). The evidence below
is the incidental byproduct of `tests/selfapps_envsmoke.ps1`'s full, real bootstrap, which captures
every byte of console output via `cmd /c .\run_setup.bat > '~envsmoke_bootstrap.log'`.

**Source:** REAL CI CAPTURE, run `30328748330`, `tests/~envsmoke/~envsmoke_bootstrap.log`
(published diagnostics site), identical across all 6 lanes checked (`real`, `uv`, `conda-full`,
`justme-test`, `contract-uv`, `contract-uv-fail`):

```
Tue 07/28/2026  4:29:43.96 [INFO] REQ-015: Appending standard ignores to .gitignore.
Tue 07/28/2026  4:29:43.97 [INFO] REQ-015: Appending standard attributes to .gitattributes.
```

Before that first line, nothing prints -- `HP_APP_ARGS` capture (REQ-026, pure variable
assignment), the workspace-path-exists check, `cd /d`, `HP_SCRIPT_ROOT` construction, and the
top-of-file UNC-path check (`if "%HP_SCRIPT_LAUNCH_DIR:~0,2%"=="\\"`, which prints a much louder
`*** WARNING: UNC/network paths detected...` banner when it genuinely fires) are all silent on an
ordinary, non-UNC path. Both `.gitignore`/`.gitattributes` lines come from the same
`:merge_git_config` call (the first output-producing call after `run_setup.bat` sets up its own
log file) -- on a fresh scratch directory neither file yet has the bootstrapper's signature
comment, so both append branches fire back to back.

The file's own start-up checks are just as silent. Among the checks at the very top, ahead of that first line, are five about the
machine and the copy of the file: PowerShell has to be installed, PowerShell has to be able to read this file, the file's line
endings have to be Windows-style (CRLF), the folder has to accept a new file, and PowerShell has to be able to decode embedded
data, write a file and prepare to launch a process (a managed machine can forbid that with Constrained Language Mode, AppLocker
or WDAC). Each prints nothing when its check passes; when one fails it prints a banner and ends the run, and Scenario 18 shows
each banner.

Immediately after that, the same real capture shows the environment-name and host-diagnostics
lines every run prints (same run, same underlying artifact -- also quoted in Scenario 6 below,
where the exact values are unchanged since they describe the same CI host, not anything specific
to a fresh vs. repeat run):

```
[INFO] Environment name: _envsmoke
[INFO] Host OS: Microsoft Windows [Version 10.0.26100.32995]
[INFO] Host PowerShell: 5.1.26100.32995
```

**Every run then logs whether it is elevated (README REQ-008.17).** The capture above was taken before that line existed, so it is
not in it. A current run of the same test prints it between the host lines and the Python file count (the first seven lines of
that run's console log):

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346428` (`real` lane), `tests/~envsmoke/~envsmoke_bootstrap.log`:

```
Sat 12/12/2026  0:51:58.79 [INFO] REQ-015: Appending standard ignores to .gitignore.
Sat 12/12/2026  0:51:58.83 [INFO] REQ-015: Appending standard attributes to .gitattributes.
Sat 12/12/2026  0:52:00.57 [INFO] Environment name: _envsmoke
Sat 12/12/2026  0:52:00.60 [INFO] Host OS: Microsoft Windows [Version 10.0.26100.33828]
Sat 12/12/2026  0:52:00.78 [INFO] Host PowerShell: 5.1.26100.33822
Sat 12/12/2026  0:52:00.84 [INFO] Elevated: yes
Sat 12/12/2026  0:52:00.87 [INFO] Python file count: 1
```

The runner's account is an administrator, so its runs say `yes`; a person on an ordinary account without administrator rights sees
`no`. The line is there so that a report of a failed NI-VISA driver install shows whether that run had administrator rights. The
`no` form comes from a different test: the cascade run of `tests/selfapps_conda_install_fail.ps1` (folder
`~selftest_installfail_cascade`) sets `HP_TEST_NOT_ELEVATED=1`, which makes the bootstrapper believe it is not elevated:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346232` (`contract-uv` lane),
`tests/~selftest_installfail_evidence/cascade_console.log` (first seven lines):

```
Sat 12/12/2026  0:51:36.13 [INFO] REQ-015: Appending standard ignores to .gitignore.
Sat 12/12/2026  0:51:36.19 [INFO] REQ-015: Appending standard attributes to .gitattributes.
Sat 12/12/2026  0:51:38.33 [INFO] Environment name: _selftest_installfail_cascade
Sat 12/12/2026  0:51:38.37 [INFO] Host OS: Microsoft Windows [Version 10.0.26100.33828]
Sat 12/12/2026  0:51:38.59 [INFO] Host PowerShell: 5.1.26100.33822
Sat 12/12/2026  0:51:38.64 [INFO] Elevated: no
Sat 12/12/2026  0:51:38.68 [INFO] Python file count: 1
```

**How the environment name is made from the folder name, and a folder name that gives no usable one** (README REQ-004.7 to REQ-004.12).
The environment is named after the folder, and that name is the one `conda create -n` uses and the name of `dist\<name>.exe`. The batch
file applies the rules in this order: every `&` is first written as the word `and` (`Sales & Marketing` becomes `Sales_and_Marketing`, not
`Sales___Marketing`); then every character other than letters, digits, `_` and `-` (spaces and dots included) is written as `_`; a run of
hyphens at the start is replaced by one `_`, because a name that starts with `-` would be read as an option; a name longer than 64
characters is cut to 64 and any `_` or `-` the cut leaves at its end is removed; and when nothing but `_` and `-` is left, the name `env`
is used and a `[WARN]` line says so before the name is logged. `self.guardrail.g1` (`tests/selftest.ps1`) bootstraps a folder named
`~@~`, which holds no Python file, so the run stops right after counting them (Scenario 1); it shows the last rule only:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346428` (`real` lane),
`tests/~selftest_guardrail_g1/~@~/~g1_bootstrap.log`:

```
Sat 12/12/2026  2:03:05.55 [INFO] REQ-015: Appending standard ignores to .gitignore.
Sat 12/12/2026  2:03:05.59 [INFO] REQ-015: Appending standard attributes to .gitattributes.
Sat 12/12/2026  2:03:07.28 [WARN] Env name could not be derived from '~@~'; defaulting to 'env'.
Sat 12/12/2026  2:03:07.30 [INFO] Environment name: env
Sat 12/12/2026  2:03:07.33 [INFO] Host OS: Microsoft Windows [Version 10.0.26100.33828]
Sat 12/12/2026  2:03:07.50 [INFO] Host PowerShell: 5.1.26100.33822
Sat 12/12/2026  2:03:07.55 [INFO] Elevated: yes
Sat 12/12/2026  2:03:07.58 [INFO] Python file count: 0
```

**The four REQ-025-family pre-flight guards (path-length, OneDrive, system-directory, disk-space --
also part of that unlabeled prologue) are completely silent unless they fire.** Confirmed by both
the absence of any related text anywhere in the captured log, AND by reading the source: none of
the four has an `else` branch that prints a success/clean message -- each is a bare `if (...) (
echo/log ... )` with nothing on the false path. A real user on an ordinary setup (short path, not
under OneDrive, not under `Windows`/`Program Files`, plenty of free disk) sees zero output from
any of these four checks.

**`:acquire_lock` is equally silent on an uncontended acquire.** The `mkdir "%HP_LOCK_DIR%"` call
succeeds immediately (no prior lock directory), jumps straight to `:lock_acquired`, writes a
transient `~bootstrap.lock\owner.txt` marker (a file, not console output), and returns -- every
`echo`/`:log` call inside `:acquire_lock` lives inside the "another instance is already running"
branch, only reached on a genuine `mkdir` failure. The lock directory (and its `owner.txt`) is
gone again by the time the run completes (`:release_lock`, called from both `:die` and `:success`,
is equally silent).

**Entry detection for the common single-`.py`-file case** (`:determine_entry` ->
`tools/find_entry.py` -> `:record_chosen_entry`) produces exactly one line, sourced from
`tests/~envsmoke/~setup.log` (same run, the real, non-`HP_CI_SKIP_ENV` `:determine_entry` call
site inside `:after_env_bootstrap` -- not the separate `HP_CI_SKIP_ENV`-only `:ci_skip_entry`
implementation that
`tests/selfapps_entry.ps1`/`selfapps_single.ps1` exercise, which looks textually similar but is a
different code path):

```
Chosen entry: app.py
```

This is identical whether the sole `.py` file has a preferred name (`main.py`/`app.py`/`run.py`/
`cli.py`) or an arbitrary one (`tools/find_entry.py`'s `len(files) == 1` branch handles both the
same way, with zero stderr diagnostics either way) -- the interactive picker
(`:pick_entry_interactive`) is only ever reached when more than one `.py` file is ambiguous, which
this scenario deliberately doesn't have. `:determine_entry` actually runs twice in a normal
bootstrap (once early, for PEP 723/autopep723 discovery purposes, well before `:after_env_bootstrap`,
and once again at the real entry-selection call site inside `:after_env_bootstrap` that produces
this console line) -- only the second call's result is what a user sees echoed.

---

### Scenario 3: Provider acquisition and dependency install (uv-first)

**What's tested:** `tests/selfapps_envsmoke.ps1`'s real sub-bootstrap (`self.env.smoke.*` rows),
uv-first lane, against a stub `app.py` that genuinely does `import colorama` -- a real, if small,
dependency, chosen deliberately over a zero-dependency stub so the dependency-discovery/install
machinery actually has something to do.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` ("real" lane),
`tests/~envsmoke/~envsmoke_bootstrap.log` (what a real user's terminal shows) and
`tests/~envsmoke/~setup.log` (internal detail file, receives everything the console does PLUS
extra content this repo deliberately never puts on-screen -- see this doc's own "Console vs.
`~setup.log`" note at the top). Both are cited below, labeled.

**IMPORTANT: this exact CI run's job-level "Bootstrap environment (run_setup.bat)" step is NOT
representative evidence for this scenario** -- that step runs `run_setup.bat` against the
bootstrapper repo's OWN root (no loose `.py` files there), so it takes the `no_python_files`
graceful-exit path and produces nothing relevant. The genuinely representative evidence is the
"Self-test: real env smoke (CI-only)" step's own inner sub-bootstrap, which runs `run_setup.bat`
for real against a scratch app directory instead.

**uv acquisition** (console, first-ever run, no cached `~uv_bin` -- every fresh CI scratch dir
starts this way, matching a real user's first-ever double-click):

```
[INFO] uv: UV_PYTHON_PREFERENCE=only-managed (orchestration uses managed Python).
[INFO] uv: downloading to ~uv_bin...
[INFO] Downloading uv from https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip...
[INFO] uv: acquired at ~uv_bin\uv.exe
[INFO] uv-first: Miniconda download skipped.
```

(`~setup.log`-only, never shown on-screen: curl's own progress-bar text between the "downloading"
and "acquired" lines, plus uv's own managed-CPython fetch triggered by the version-detection call
-- `Downloading cpython-3.14.6-windows-x86_64-none (download) (21.5MiB)` /
`Downloaded cpython-3.14.6-windows-x86_64-none (download)`. On a REPEAT run with `~uv_bin` already
populated, the cached-binary branch just before `:uv_acquire_download` instead logs `[INFO] uv:
cached binary found at ~uv_bin\uv.exe` -- not independently captured here since every CI scratch
dir is fresh; see this doc's repeat-run scenarios, added in a later pass, for the dedicated
treatment.)

**uv venv creation** (console, no pre-existing version pin -- this app has neither `runtime.txt`
nor a `pyproject.toml` constraint):

```
[INFO] uv: creating venv at .uv_env...
[INFO] uv: venv created at .uv_env
[INFO] HP_ENV_MODE=uv
[BOOT] REQ-009: Selected Python provider: UV.
[INFO] runtime.txt written: python-3.14.6
```

A version-constrained app (e.g. `pyproject.toml` with `requires-python = ">=3.9"`) instead logs
`[INFO] uv: creating venv at .uv_env with Python 3.9 or newer...` -- confirmed via a second real
capture in the same run (`tests/~pyproject_prec/~pyproject_prec_bootstrap.log`), an exact pin like
`python==3.11` templates to `...with Python 3.11...` per the `HP_UV_PY_DISP` derivation just
above `:uv_venv_ready` (not independently captured, but the template is a literal source string,
not inferred). `~setup.log`-only detail: uv's own raw venv output (`Using CPython 3.14.6`,
`Creating virtual environment with seed packages at: .uv_env`, a `Failed to hardlink files;
falling back to full copy` warning, `+ pip==26.1.2`, `Activate with: .uv_env\Scripts\activate`) --
none of this reaches the console.

**Dependency discovery** -- pipreqs and the REQ-005.12 `autopep723 check` Tier 1 merge running
TOGETHER, genuine production behavior (no `HP_SKIP_PIPREQS` test-isolation flag involved, unlike
the dedicated `selfapps_autopep_discovery.ps1`/`selfapps_pvw_idempotent.ps1` tests that deliberately
isolate one mechanism from the other):

```
[INFO] pipreqs 0.4.13 installed successfully; using it for dependency discovery.
[INFO] pipreqs (direct) command: pipreqs . --force --mode compat --savepath "...\requirements.auto.txt" --ignore ".git,.github,.venv,venv,env,.uv_env,build,dist,__pycache__,tests"
*** [WARN] Dependencies were auto-detected via pipreqs
*** [WARN] Auto-detection may be incomplete or incorrect
*** [INFO] Consider adding requirements.txt or PEP 723 metadata for reliability
[INFO] REQ-005.5: dependency source diff computed -- ~pipreqs.diff.txt
[INFO] REQ-005.12: autopep723 discovery merge complete.
```

When a program imports a module under another name than its package has, and neither scan knows it (REQ-005.15 and .16), one
line for each such module stands before the "dependency source diff" line, or after it for one that only autopep723 found.
Captured from `self.scan.names`, run 52079880008, a program with `import docx`, without the date and time in front:

```
[INFO] Your program imports docx, which is in the package python-docx. To run it without this setup: pip install python-docx
```

The "pipreqs (direct) command:" line is a DISPLAY-ONLY string (`HP_PIPREQS_CMD_LOG`, built for
human readability as the CLI-equivalent form) -- the actual invocation, per this repo's own
"never depend on console scripts during bootstrap" rule, is
`"%HP_PY%" -m pipreqs.pipreqs . --force --mode compat --savepath ... --ignore ...`, never the
bare `pipreqs` command shown on screen. Since Item 63 (`docs/agent-closed-backlog.md`) both the display line and the real
invocation also carry `--encoding utf-8` right after `--savepath <target>`; the captured line above
predates that change and is kept verbatim.

The line has changed again since that capture: the path and the folder list now stand in single quotes, so that a program folder
with `&` or `)` in its name prints the whole line (Items 139 and 140). Source excerpt (`run_setup.bat`), not a capture:

```
[INFO] pipreqs (direct) command: pipreqs . --force --mode compat --savepath '<program folder>\requirements.auto.txt' --encoding utf-8 --ignore '.git,.github,.venv,venv,env,.uv_env,build,dist,__pycache__,tests'
```

**Not shown above because it doesn't apply to this run, not omitted:** since this app had no
pre-existing `requirements.txt` (`docs/agent-closed-backlog.md`'s Item 21), `requirements.txt`
was freshly copied from `requirements.auto.txt` a few lines earlier in `:after_pipreqs_run`, so the
`fc` diff genuinely finds no differences and stays file-only. When a user's own pre-existing
`requirements.txt` DOES differ from what pipreqs auto-detects, the diff is now also printed to the
console right after the line above:

```
[INFO] requirements.txt differs from the auto-detected dependency scan; details below:
***** requirements.txt
requests==2.31.0
***** requirements.auto.txt
requests==2.31.0
colorama==0.4.6
*****
```

(`[Extrapolated Branch]` -- `fc`'s own output format, not independently captured; genuine content
depends entirely on the two files' real contents).

**A real quirk worth flagging so it isn't misread**: the bootstrap log around this point also shows
`DEP_FINAL_COUNT=0` even though `colorama` is a genuine, real dependency that gets installed a few
steps later -- this count is taken BEFORE `requirements.auto.txt` is copied into `requirements.txt`
a few lines further down, still inside `:after_pipreqs_run`'s own tail, so `DEP_FINAL_COUNT=0`
here does not mean "pipreqs found nothing"; it's a pre-existing ordering quirk in the log sequence, not a bug in this
run. `~setup.log`-only (pipreqs's raw output is redirected to a SEPARATE file entirely,
`~pipreqs_direct.log`, not even `~setup.log` -- a real user never sees any of the following):

```
WARNING: Import named "colorama" not found locally. Trying to resolve it at the PyPI server.
WARNING: Import named "colorama" was resolved to "colorama:0.4.6" package (https://pypi.org/project/colorama/).
Please, verify manually the final list of requirements.txt to avoid possible dependency confusions.
INFO: Successfully saved requirements file in ...\requirements.auto.txt
```

plus a handful of cosmetic `SyntaxWarning` lines from pipreqs 0.4.13's own bundled `docopt`/`yarg`
dependencies. `~setup.log` also shows the autopep723 merge's own uvx tool-bootstrap noise
(`Installed 1 package in 26ms`) and its own result line, `no-op: all autopep723 dependencies
already present` -- because pipreqs already found `colorama` first, autopep723's own independent
discovery of the same import is redundant here, a real working example of this repo's "augment,
never replace" design for the two mechanisms.

**Dependency install:**

```
[INFO] UV_USED=1
[INFO] DEP_INSTALLED_CAPTURED=1
[INFO] Environment snapshot written: ~environment.lock.txt
[INFO] REQ-005.11: PEP 723 header write-back succeeded via uv add --script.
```

`~setup.log`-only (`uv pip install --python ... -r requirements.txt`'s own raw output, never on
console): `Using Python 3.14.6 environment at: .uv_env`, `Resolved 1 package in 257ms`, `Prepared
1 package in 43ms`, `Installed 1 package in 15ms`, ` + colorama==0.4.6`. The real
`~environment.lock.txt` (uv mode copies the pip-freeze output here) contains more than just
`colorama` -- it also lists pipreqs's OWN transitive dependencies (`certifi`, `charset-normalizer`,
`docopt`, `idna`, `pipreqs`, `requests`, `urllib3`, `yarg`), because in `HP_ENV_MODE=uv`, pipreqs
is installed via `uv pip install --python "%HP_PY%"` into the SAME venv as the target app (inside
the pipreqs install step, before `:pipreqs_direct_done`), not an isolated tool venv. This is
genuine, expected production behavior
-- a real user's `.uv_env` always ends up with pipreqs's own dependency footprint mixed in
alongside their actual dependencies, not a CI artifact.

---

### Scenario 4: Build, verify, and the final status panel

**What's tested:** `self.stub.fastpath` (`tests/selftest.ps1`, real lane), a genuine first-run
(non-cached) build of a trivial one-line stub app (`hello_stub.py` = `print("hello-from-stub")`).
Chosen over Scenario 3's `colorama`-importing app for this piece specifically because it produces
a single, fully self-consistent, real capture spanning build through the final status panel,
quoted unmodified -- unlike the similar block quoted in Scenario 37 (Part VIII), where two lines
had to be patched to current wording. The note before the drive lines is the older wording, and
the current one follows the block.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` ("real" lane),
`tests/~selftest_stub/~stub_bootstrap.log`:

```
Tue 07/28/2026  4:55:47.55 [INFO] Building standalone executable -- this may take a minute or two...
Tue 07/28/2026  4:55:47.55 [INFO] (A stray one-line Windows message about a missing drive may appear next -- that is a known side effect from an unrelated background process, unrelated to your app; safe to ignore.)
The system cannot find the drive specified.
The system cannot find the drive specified.
Tue 07/28/2026  4:55:58.01 [INFO] PyInstaller produced dist\_selftest_stub.exe
Tue 07/28/2026  4:55:58.02 [DEBUG] warnfix: warn file found
Tue 07/28/2026  4:55:58.02 [INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically.
Tue 07/28/2026  4:55:58.39 [INFO] PyInstaller build artifacts cleaned up.
Tue 07/28/2026  4:55:58.40 [INFO] EXE smokerun: testing dist\_selftest_stub.exe
Tue 07/28/2026  4:55:58.41 [INFO] Running entry script smoke test via packaged EXE.
Tue 07/28/2026  4:55:58.43 [WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] Process ID 6076. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
hello-from-stub
Tue 07/28/2026  4:55:59.87 [INFO] EXE smokerun: exited 0 (ok)
Tue 07/28/2026  4:55:59.88 [INFO] Entry smoke exit=0
Tue 07/28/2026  4:55:59.88 [STATUS] Run Status: SUCCESS (Exit Code: 0)
```

The note before the two drive lines was reworded after this capture. Its current wording, a source
excerpt from `run_setup.bat`, printed in the same place:

```
[INFO] Windows may print one or more lines next saying it cannot find the drive specified. Your program is not running yet, so they do not come from it, and the EXE build carries on. They are safe to ignore.
```

Build took ~10.5s wall-clock here (this run has effectively zero dependencies, so it's near the
fast end of what's possible). This run's PyInstaller build DID trigger the warnfix path (`warn
file found` -- expected, since even a bare stub still needs the platform-module filter pass) but
needed no repair install, so the informational filter messaging is present but purely
informational -- the "no warnfix repair needed" success case this doc previously had no example
of. `hello-from-stub` is the stub program's OWN real stdout, live-teed via
`tools/exe_smokerun.ps1`'s chunk-based `ReadAsync` reader (see Scenario 41's fuller writeup of that
mechanism) -- landing exactly between the PID line and the "exited 0" line, precisely where a real
user's own program output appears. The `[INFO] Process ID <n>. If it seems stuck: Task Manager >
Details tab...` line is the already-shipped stuck-program recovery aid (`tools/exe_smokerun.ps1`,
see `docs/agent-interconnect.md`'s "Process-ID display for stuck-program recovery" section) --
confirmed here as a genuine, working console line, not just source text.

Immediately following (elective prompts, both auto-declined by CI -- see Scenario 5 below for
what a real user experiences here instead) and then the final panel -- with the "You can also run
it directly via the interpreter" line and its path updated in place to reflect current source
(this real capture predates the postflight briefing always showing that line; every other line
below is unmodified real capture):

```
*** Verification finished -- see the Run Status above. ***
*** You can run your program again now via the interpreter as an extra diagnostic check. (Optional) ***
Tue 07/28/2026  4:55:59.91 [INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
Tue 07/28/2026  4:55:59.94 [INFO] Optimized build: declined.

============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\_selftest_stub.exe

 RUNNING YOUR APP
   Double-click dist\_selftest_stub.exe to run it.
   You can also run it directly via the interpreter at any time:
     ".uv_env\Scripts\python.exe" "hello_stub.py"

   STARTUP MAY BE SLOW: a one-file .exe unpacks itself each time it
   starts, so allow 10-15 seconds (longer for big libraries like
   numpy/scipy/matplotlib, or when extra packages were bundled to fix
   missing imports) before assuming it has hung.

   If the window flashes and closes instantly: that's normal if
   your program finished quickly or hit an error before printing
   anything. To see what happened, open Command Prompt, cd to
   this folder, and run:
     dist\_selftest_stub.exe
   This keeps the window open so you can read any messages.

   A progress indicator that updates in place may appear all at
   once instead of live when run as the .exe -- that is a stdout
   buffering difference between the .exe and the script, not an error.

   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "hello_stub.py" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\_selftest_stub.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
   build\            -- PyInstaller build cache
============================================================

Tue 07/28/2026  4:56:00.03 [INFO] REQ-016: Post-flight briefing printed.
```

The companion `tests/~selftest_stub/~bootstrap.status.json` reads:

```json
{"state":"ok","exitCode":0,"pyFiles":1}
```

`exitCode` here means "did the bootstrapper's own env/build lifecycle succeed" (a hardcoded `0`
written unconditionally at the success label), NOT the user program's own exit code -- that's
separately surfaced via the console's `[STATUS] Run Status: SUCCESS (Exit Code: 0)` line above.
Both happen to be 0 in this clean run, so the distinction isn't visible here, but it's worth
knowing they're two independent things (see CLAUDE.md's "User-code exit-code semantics" Known
Finding).

**The closing panel today** also says how to use the interpreter. REAL CI CAPTURE, run `51834370226` (commit `af8053b`,
now part of `main`), job `160250298420` (`real` lane), `real/tests/~selftest_offers_control_rti/~offers_console.log`:

```
 RUNNING YOUR APP
   Double-click dist\_selftest_offers_control_rti.exe to run it.
   You can also run it directly via the interpreter at any time:
     "D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_offers_control_rti\.uv_env\Scripts\python.exe" "app.py"
     Running that interpreter with no script opens an interactive Python prompt.
     To run pip, use the interpreter's -m option, for example:
       "D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_offers_control_rti\.uv_env\Scripts\python.exe" -m pip list
```

---

### Scenario 5: The two elective prompts a real user faces after every successful run

**What's tested:** the two prompts in a real console, from the run of
`tests/selfapps_offers_noninteractive.ps1` that sets no non-interactive signal (row `self.offers.control`). CI answers both
questions itself in every other run, so only that run shows the question lines.

**Source:** REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298420` (`real` lane),
`real/tests/~selftest_offers_control_rti/~offers_console.log`. The test closes standard input, so nothing is typed after a
question and the next message follows it on the same line.

**Relationship to README.md's `[REQ-018]` spec:**
`:run_postexec_checkpoint`'s own log line is explicitly tagged `REQ-018` in source (`[INFO]
REQ-018: post-execution checkpoint (...): accepted/declined...`), so it -- not a separate,
undocumented prompt -- is the shipped implementation of README REQ-018.8. One nuance worth flagging
explicitly: the offered rerun uses the INTERPRETER, not a second launch of the packaged EXE. README's "offer to launch the
application untimed for real" phrasing reads as if it means the EXE specifically, but the accepted-path log line says
"running a second time via the interpreter", and a companion note the same subroutine prints for the EXE call site spells
this out too ("this diagnostic run uses the interpreter, not the packaged EXE, so behavior can differ").

Right after a normal successful verification run (Scenario 4's tail), a real double-click user
sees:

```
*** Verification finished -- see the Run Status above. ***
*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***
*** A second run repeats whatever your program does, such as changing files or sending messages, so say no if running it twice could cause harm. ***
Run again via the interpreter now? [Y/N] Fri 12/25/2026 19:47:12.27 [INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).
```

The cursor waits after `[Y/N] ` with no timeout (`:run_postexec_checkpoint`, an UNBOUNDED
`set /p`). Keys pressed while the program ran are discarded just before the
question is read, so a stray `y` cannot start a second run (README REQ-018.44). Any answer other than a leading `Y`/`y` -- including just
pressing Enter -- resolves to decline. If accepted, the entry program runs a second time via the
interpreter (not the packaged EXE) as a diagnostic; if declined, the bootstrap immediately
continues to the second prompt:

```
*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
*** It is a second standalone EXE, built with Nuitka, and it replaces your current EXE only if it builds and runs. ***
*** Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm. ***
Build the optimized version now? [Y/N] Fri 12/25/2026 19:47:12.49 [INFO] Optimized build: declined. No optimized EXE was built and your current EXE is unchanged.
```

(same shape -- `:offer_optimized_build`, also an unbounded `set /p`, also defaults to decline on
anything but a leading Y). Keys pressed while the program ran are discarded just before this question is read too
(README REQ-018.46). Both prompts genuinely fire on essentially every
successful default run (the checkpoint is called after every clean verification; the optimized-
build offer only skips if the AV-Safe-Build-Path Tier A Nuitka fallback already ran, or the
verification itself failed) -- **this is not an edge case, it's what most real users see twice in
a row at the very end of an otherwise fully successful first run.**

**For contrast, briefly (full treatment is Pass 4/adversarial-recovery territory, not this
Part):** not every consent gate in this file shares the "blocks forever" shape. The REQ-009
provider-cascade gate (`:cascade_consent_gate`, only reached if a build succeeds but a dependency
repair genuinely fails) is the one gate that's genuinely TIMED for a real user -- `choice /C YN /N
/T 30 /D N`, defaulting to decline after 30 seconds with no answer, so it structurally cannot hang
forever even for a truly unattended user. The REQ-014 system-Python consent gate
(`:system_python_consent_gate`, only reached as the absolute last-resort Tier 4) is unbounded like
the two documented above, but its full question text (unusually, including the actual `[y/n]`
wording) IS an unconditional `echo` rather than living inside `set /p`, so CI logs show the complete question for that one in
every run that reaches it, e.g.
`Proceed with System Python? (Global pollution risk) [y/n]: y to accept, n to decline.` (REAL CI
CAPTURE, run `30328748330`, job `90179708091`) -- only its own terse follow-up `"Your choice [y/n]: "` line
is hidden. Neither of these two gates fires on this Part's happy path; both are
documented fully in Pass 4.

**When you say yes to the second run** (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298420` (`real` lane),
`real/tests/~selftest_launch_ledger_d/~ledger_d.log`):

```
Fri 12/25/2026 19:41:57.86 [INFO] REQ-018: post-execution checkpoint (exe): accepted; running a second time via the interpreter.
Fri 12/25/2026 19:41:57.87 [INFO] REQ-018: note -- this diagnostic run uses the interpreter, not the packaged EXE, so behavior can differ (e.g. bundled resources).
```

---

## Part II: Second run, nothing changed (repeat-run fast paths)

**Scope note:** this Part documents the success side of running the bootstrapper a SECOND time in
the same folder with nothing changed -- same entry file, same requirements, no test flags. The
FAILURE side of one of these fast paths (a stale cached EXE that's kept and later exits non-zero)
is already documented as Scenario 43b (Part IX); this Part doesn't repeat that. Evidence again
comes from a recent clean green run (`30328748330`, commit `5872028`) rather than one single
dedicated "repeat run" test file -- `tests/selfapps_envsmoke.ps1` re-invokes `run_setup.bat` a
second time in the same scratch directory with nothing changed (the EXE fast path), and
`tests/selftest.ps1`'s stub scenario and `tests/selfapps_depcheck.ps1` go one step further --
`Run 1` (fresh bootstrap), `Run 2` (identical, EXE fast path), then deliberately touch the source
file and run a THIRD time -- exercising the "source changed just enough to force a rebuild, but
the environment itself doesn't need recreating" fast paths this Part's second scenario covers.

### Scenario 6: The EXE fast path (nothing changed at all)

**What's tested:** `self.fastpath` (`tests/selfapps_envsmoke.ps1`'s second, back-to-back
invocation of `run_setup.bat` in the same scratch directory, zero CLI arguments, nothing touched).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` ("real" lane), the console
capture of that second invocation (`~envsmoke_fastpath.log`) plus the matching block of
`~setup.log`.

**What fires FIRST, before any provider/entry/dependency logic even starts:** `:try_fast_exe` is
called immediately after environment-name derivation and the Python-file count, right at the top
of the file -- before uv acquisition, before Miniconda, before `:determine_entry`, before
anything else. It runs exactly ONE real check: compare a hash of the program's sources (every `.py`
file below the folder except the bootstrapper's own `~` helper files and the infrastructure folders,
plus `requirements.txt`, `pyproject.toml` and `runtime.txt`) with the hash recorded when
`dist\<env>.exe` was built (via the embedded `HP_FAST_CHECK` helper; README REQ-007.4 and
REQ-007.5, so a file's timestamp does not decide). If the two hashes are equal, the cached EXE is
started in place of a new build (the console text below), and once it has run the whole rest of
the bootstrap short-circuits straight to `:success`. The one exception is a cached EXE that exits
non-zero: it is deleted and the bootstrap goes on to a full rebuild, unless an interactive run had
already been running past the probe's short classification window (about 10 seconds), in which case
the exit is taken as the program's own outcome and the EXE is kept (Scenario 43b).

**Non-interactive console text (what CI captures -- this is also exactly what a real user would
see if they ran the bootstrapper non-interactively, e.g. from a script):**

```
Tue 07/28/2026  4:30:33.81 [INFO] Environment name: _envsmoke
Tue 07/28/2026  4:30:33.83 [INFO] Host OS: Microsoft Windows [Version 10.0.26100.32995]
Tue 07/28/2026  4:30:34.04 [INFO] Host PowerShell: 5.1.26100.32995
Tue 07/28/2026  4:30:34.10 [INFO] Python file count: 1
Tue 07/28/2026  4:30:34.98 [INFO] Fast path: reusing dist\_envsmoke.exe
Tue 07/28/2026  4:30:35.96 [INFO] Entry smoke exit=0
Tue 07/28/2026  4:30:35.97 [STATUS] Run Status: SUCCESS (Exit Code: 0)
Tue 07/28/2026  4:30:35.99 [INFO] Fast path: skipping PyInstaller rebuild for existing dist\_envsmoke.exe
```

No "SETUP COMPLETE" postflight banner appears -- confirmed both structurally (that dispatch is
gated on the fast path NOT having fired) and in the raw capture, which ends right after the last
line above. `~setup.log` shows one extra line between "Fast path: reusing" and "Entry smoke
exit=0" that never reaches the console (`Fast path command: "dist\_envsmoke.exe" > "~run.out.txt"
2> "~run.err.txt"`) -- a raw log-file-only write, not part of what a user actually sees.

**Interactive console text (what a genuine double-click end user sees -- differs from CI because
`HP_CI_LANE` is unset, so `:try_fast_exe` takes its OTHER branch, `:try_fast_exe_probe`, which
launches the cached EXE through the same never-kills fail-fast probe mechanism Scenario 41
documents rather than the plain redirect above).** Assembled from real, independently-confirmed
fragments (the header and PID lines are genuine captured text from a different test that forces
this same interactive branch; their pairing into a clean, fast, successful sequence is
`[Extrapolated Branch]`, grounded directly in source rather than guessed):

```
Tue 07/28/2026  4:30:33.81 [INFO] Environment name: _envsmoke
Tue 07/28/2026  4:30:33.83 [INFO] Host OS: Microsoft Windows [Version 10.0.26100.32995]
Tue 07/28/2026  4:30:34.04 [INFO] Host PowerShell: 5.1.26100.32995
Tue 07/28/2026  4:30:34.10 [INFO] Python file count: 1
Tue 07/28/2026  4:30:34.98 [INFO] Launching your program now via the cached standalone EXE (PyInstaller build): dist\_envsmoke.exe
[INFO] Process ID 7692. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
                                                          <- the app's own live stdout/stderr tees here, if any
Tue 07/28/2026  4:30:35.96 [INFO] Entry smoke exit=0
Tue 07/28/2026  4:30:35.97 [STATUS] Run Status: SUCCESS (Exit Code: 0)
Tue 07/28/2026  4:30:35.99 [INFO] Fast path: skipping PyInstaller rebuild for existing dist\_envsmoke.exe
Press any key to continue . . .
```

The "still running after Nms, keep waiting?" WARN line that the fail-fast probe can print is
conditional on the process actually exceeding its short classification window (confirmed absent
here via real CI capture of the same forced-interactive mechanism failing fast in an unrelated
scenario) -- omitted above since "nothing changed, app still runs fine" implies a normal-speed
exit. `Press any key to continue . . .` is `cmd.exe`'s own native output from a `pause` at the
very end of the main line, gated on `HP_NOPAUSE` being unset (Item 135: set by `HP_CI_LANE` or
`HP_NONINTERACTIVE`) -- real end-user only, never appears in any CI log.

**Why it's fast -- everything this run skips entirely, not just runs faster:** once `:try_fast_exe`
succeeds, the bootstrap jumps to `:success` before any of the following ever execute: the
`HP_CI_SKIP_ENV` dispatch, the entire uv acquisition block (no download, no `uv venv`, no
`UV_PYTHON_PREFERENCE` even gets set), `:select_conda_bat` and all Miniconda install/probe logic,
the env-state fast path (moot -- conda was never considered), `:conda_base_update`, the
`HP_PREP_REQUIREMENTS` heuristic dependency augmentation, `:determine_entry` (the cached EXE's
identity is trusted as-is, no REQ-002 re-selection), pipreqs entirely (no `pipreqs.install`/
`pipreqs.run`, no `requirements.auto.txt` diff), and -- the single biggest reason this is fast --
`:run_entry_smoke` never runs, meaning no `py_compile` preflight and no PyInstaller build
invocation of any kind, cached or otherwise. The reused EXE genuinely gets EXECUTED, not merely
detected -- confirmed by the real `Entry smoke exit=0`/`[STATUS]` lines above, which come from an
actual process launch.

**A cached EXE that does not run** is thrown away and built again. REAL CI CAPTURE, run `51834370226`, job
`160250298420` (`real` lane), `real/tests/~selftest_unlaunch_fast/~unlaunch_run2.log` (a test had replaced the EXE
with a text file):

```
[WARN] The program could not be started, so it was not run.
    The reason Windows gave is:
The specified executable is not a valid application for this OS platform.
Fri 12/25/2026 19:58:51.81 [INFO] Entry smoke exit=-1
Fri 12/25/2026 19:58:51.83 [STATUS] Run Status: FAILED (Exit Code: -1)
Fri 12/25/2026 19:58:51.85 [WARN] Fast path standalone EXE (PyInstaller build) exited -1; discarding cached EXE and rebuilding.
```

Other things this shortcut can say (source excerpts, `[Extrapolated Branch]`). A cached EXE that ran past the probe window
and then exited non-zero is kept, because that is your program's own result (Scenario 43b); a helper that cannot be
written skips the shortcut; and a hash that cannot be saved means the next run builds again:

```
[INFO] Fail-fast probe: still running after <number> <unit>; this is your program's real run, not a reason to rebuild the EXE. If it has a GUI it may have opened minimized or on another window; if it is a background/console app with no window, that is expected. The bootstrapper is waiting for it to finish so it can report the final result -- it will not force-stop it.
[WARN] dist\<env>.exe (standalone EXE, PyInstaller build) ran to completion and exited non-zero after passing the fail-fast probe; treated as your program's own result, not a rebuild trigger.
[WARN] Fail-fast probe: could not emit ~failfast_probe.ps1; treating as a failed run.
[WARN] Fast path: could not emit ~fast_check.ps1; skipping fast path.
[WARN] Fast-path hash write failed; the next run will rebuild the EXE.
```

---

### Scenario 7: Source touched just enough to force a rebuild, but the environment is reused

**What's tested:** `tests/selftest.ps1`'s stub scenario and `tests/selfapps_depcheck.ps1`, both of
which do Run 1 (fresh) -> Run 2 (Scenario 6's EXE fast path) -> touch the entry file's content
and modification time -> Run 3, which is the case documented here: the EXE fast-path freshness
check now fails (the sources no longer match the hash recorded when the EXE was built), so PyInstaller reruns and produces a new
EXE -- but the ENVIRONMENT itself (the uv venv or conda env, and already-satisfied dependencies)
is recognized as still valid and reused rather than recreated from scratch.

**Source:** REAL CI CAPTURE, run `30328748330`, jobs `90179708091` ("real" lane, uv-first) and
`90179708094` ("conda-full" lane).

**The rebuild is announced first (README REQ-007.6).** A run whose cached EXE is stale prints one line, right after the Python file
count and before anything is acquired or reused, that says the EXE is not used and why. `self.wording.rebuild_notice`
(`tests/selfapps_honest_wording.ps1`) edits `main.py` between two runs of one folder; this is the start of the second run, before
the provider lines that Scenario 3 shows:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346428` (`real` lane),
`tests/~selftest_honest_wording/~wording_run2.log` (first six lines):

```
Sat 12/12/2026  1:39:25.23 [INFO] Environment name: _selftest_honest_wording
Sat 12/12/2026  1:39:25.26 [INFO] Host OS: Microsoft Windows [Version 10.0.26100.33828]
Sat 12/12/2026  1:39:25.44 [INFO] Host PowerShell: 5.1.26100.33822
Sat 12/12/2026  1:39:25.49 [INFO] Elevated: yes
Sat 12/12/2026  1:39:25.57 [INFO] Python file count: 1
Sat 12/12/2026  1:39:26.23 [INFO] Fast path: not reusing dist\_selftest_honest_wording.exe because your .py or requirements files changed since it was built, or no build record was found; it will be rebuilt.
```

The reason covers both ways a cached EXE becomes stale: the sources changed (the hash of the `.py` and requirements files no longer
matches the one recorded at the build) or no build record was found (README REQ-007.5 counts both as stale), so the same line also
appears for an EXE whose record is missing. A first build, with no EXE yet, prints no such line. The two captures below, from an
older run, continue with the environment that is reused:

**uv-first lane** (`.uv_env\Scripts\python.exe` already exists and its `import pip` canary
succeeds, so venv creation is skipped -- the gate just above `:uv_venv_ready`):

```
[INFO] uv: reusing existing .uv_env
[INFO] HP_ENV_MODE=uv
[BOOT] REQ-009: Selected Python provider: UV.
```

**`runtime.txt` was changed since the environment was made** (source excerpt of `:uv_env_other_python`, README REQ-004.13; the
second line is for a `.uv_env` that another program holds open). Until this rule the old environment was reused and the
change had no effect:

```
[INFO] uv: runtime.txt asks for another Python than .uv_env has, so .uv_env is set up again.
[INFO] uv: creating venv at .uv_env with Python 3.9...
```

```
[WARN] uv: runtime.txt asks for another Python than .uv_env has, but a file in this folder is in use, so .uv_env stays as it is. Close the programs that use it and run this batch again.
[INFO] uv: reusing existing .uv_env
```

**conda-full lane** (`~env.state.json` is valid and the conda env's `python.exe` is present --
`:env_state_fast_path`; this mechanism is explicitly bypassed in uv mode, since it exists purely
for the conda-specific case):

```
[INFO] Env-state fast path: reusing conda env _selftest_stub.
[BOOT] REQ-009: Selected Python provider: Conda (Portable) [fast path].
```

Confirmed firing across every scratch env in that job's log (not a one-off), so this is a broadly
reliable fast path, not a narrow coincidence. `self.stub.state_skip`'s own NDJSON assertion checks
for EITHER phrase, which is why one shared test scenario validates both depending on which lane
it runs under.

**Both lanes then converge on the same dependency-install skip, immediately after dependency
discovery** (pipreqs + the Tier 1 autopep723 merge from Scenario 3 still run normally here --
neither of the two fast paths above touches dependency DISCOVERY, only environment creation):

```
[INFO] Dep-check: all pipreqs packages satisfied in lock; skipping conda install.
```

This message literally says "skipping conda install" even in uv mode -- confirmed intentional
(a shared log line covering both providers via the same `HP_DEP_SKIP` flag), not a copy-paste
bug, so don't read it as evidence the wrong provider was used. **One nuance worth flagging so it
isn't misread as a second, real install still happening:** in conda mode specifically, an
unconditional "pip gap fill from `requirements.txt`" step still runs immediately after this skip
line, even though nothing was found missing -- it's a fast, harmless no-op safety net (confirmed
completing in well under a second in the real capture), not evidence the skip failed to take
effect.

**Net effect for the user:** a rebuild triggered by an ordinary source edit is meaningfully faster
than the very first run -- no fresh uv/conda acquisition, no fresh venv/env creation, and (when
nothing about the dependency set changed) no re-running of the actual install step -- while still
producing a genuinely fresh PyInstaller build and a real verification run of the new EXE.

---

## Part III: User configuration and CLI overrides

**Scope note:** argv passthrough (extra launch arguments forwarded to the user's program, REQ-026)
is already fully covered as Scenario 42 -- cross-reference it rather than re-documenting it here.
This Part covers the remaining configuration surface: the `PVW_*` super-user override
environment variables (distinct from `HP_TEST_*`, which are CI-only and out of scope for this
doc), and the CLI-argument/drag-and-drop entry-file override. `PVW_PYTHON_EXE`, `PVW_UV_EXE`,
`PVW_TARGET_PY`, `PVW_WORKSPACE` and `PVW_BUILDER` are Scenario 8, `PVW_CONDA_EXE` is Scenario 9 and
`PVW_PROVIDER` is Scenario 54.

**Five of them (`PVW_PYTHON_EXE`, `PVW_UV_EXE`, `PVW_CONDA_EXE`, `PVW_TARGET_PY`, `PVW_WORKSPACE`) share
one generic acknowledgment line**, written the instant the variable is defined, before any real
detection/acquisition work runs and regardless of whether the value ever turns out to be usable. It is a
`[DEBUG]` line, so it goes to `~setup.log` and not to the screen:

```
[DEBUG] Using super-user override for PVW_<NAME>: <value>
```

**A real nuance worth stating up front rather than repeating per-variable:** the source's own
header comment describes all five uniformly as bypassing auto-detection, but that's only literally
true for two of them. `PVW_UV_EXE` and `PVW_WORKSPACE` genuinely skip the corresponding
detection/creation branch outright. `PVW_PYTHON_EXE` and `PVW_TARGET_PY` do NOT skip anything --
the full normal detection logic still runs to completion (including real network/disk work), and
the override simply overwrites the *result* variable afterward. `PVW_CONDA_EXE` (Scenario 9) is
its own case again, discussed separately since it has a unique interaction with the conda
self-heal flow.

### Scenario 8: `PVW_PYTHON_EXE` / `PVW_UV_EXE` / `PVW_TARGET_PY` / `PVW_WORKSPACE` / `PVW_BUILDER`

**What's tested:** `PVW_BUILDER` has its own rows (`self.builder.override` in `tests/selfapps_pvw_builder.ps1`, and the
system-Python question under `nuitka` in `tests/selfapps_sysbuild.ps1`). The other four now have real, valid-value
end-to-end CI coverage; `PVW_PYTHON_EXE` and
`PVW_WORKSPACE` also each have a real, invalid-value CI scenario (`tests/selfapps_pvw_overrides.ps1`,
`uv` lane -- confirmed passing in the same fully-green CI run this whole document's
release cycle was verified against: run `30709255610`, job `91393894838`). Neither `PVW_UV_EXE`
nor `PVW_TARGET_PY` has invalid-value coverage of its own; that half of 8b/8c below stays
`[Extrapolated Branch]`, traced from source.

**8a. `PVW_PYTHON_EXE`** overrides `HP_PY` at the shared convergence point every REQ-009 provider
path (uv, conda, embed, venv, system, and every provider-cascade re-entry) funnels into after
already selecting and setting up a working interpreter -- so it does NOT skip provider
acquisition, it only overwrites the final result:

```
[INFO] Python host: using super-user override PVW_PYTHON_EXE.
```

Real, confirmed via `tests/selfapps_pvw_overrides.ps1`'s `self.pvw.python_exe.valid` scenario
(a two-stage test: stage 1 does an ordinary uv bootstrap to materialize a real interpreter, stage 2
is a genuinely fresh scratch directory pointing `PVW_PYTHON_EXE` at stage 1's interpreter) -- the
override log line fires and the app runs successfully via the borrowed interpreter. Invalid-value
trace, confirmed by the same file's `self.pvw.python_exe.invalid` scenario (a nonexistent path): no
existence/executability check on the path itself; the first real probe is a non-fatal interpreter
smoke test (`[WARN] Interpreter smoke test failed (continuing).`) that does NOT abort the run --
every subsequent `pip install` call is similarly wrapped in a WARN-only failure handler, so the
bootstrap proceeds all the way to the PyInstaller build attempt with a broken interpreter before
finally hitting a real failure there (the pre-existing, already-documented `:die`/`state=error`
path). A bad `PVW_PYTHON_EXE` is therefore detected early (one WARN) but not treated as fatal
until several steps downstream, not at the point of misuse.

**8b. `PVW_UV_EXE`** overrides `HP_UV_EXE` and genuinely skips the entire uv download/acquire
branch (jumps straight past it):

```
[INFO] uv: using super-user override PVW_UV_EXE.
```

REAL CI CAPTURE, run `30328748330`, job `90179708086` (`contract-uv` lane),
`tests/selfapps_contract_uv.ps1`'s dedicated uv-version-forwarding scenarios (which reuse an
already-downloaded `uv.exe` via this override specifically to avoid re-downloading it for each of
several sub-bootstraps):

```
[DEBUG] Using super-user override for PVW_UV_EXE: D:\a\...\~envsmoke\~uv_bin\uv.exe
[INFO] uv: using super-user override PVW_UV_EXE.
[INFO] uv: creating venv at .uv_env with Python 3.12...
```

Invalid-value trace (`[Extrapolated Branch]`, no test forces a bad path): a broken/invalid
`PVW_UV_EXE` is fully absorbed by the existing REQ-009 provider-cascade fallback machinery -- the
uv-first Python-detection probe fails gracefully (WARN, falls toward Miniconda), and even if venv
creation is separately attempted with the same bad binary, an independent, exit-code-agnostic
on-disk check (`if not exist "...\Scripts\python.exe" goto :uv_venv_fail`) catches a binary that
misleadingly reports success without doing real work -- no crash, no silent success, clean
fall-through to conda.

**8c. `PVW_TARGET_PY`** overrides `PYSPEC` at the shared merge point both the uv-first and
conda-base detection paths converge on -- like `PVW_PYTHON_EXE`, detection still runs to
completion first:

```
[INFO] Python version: using super-user override PVW_TARGET_PY.
```

REAL CI CAPTURE, run `30328748330`, job `90179708094` (`conda-full` lane),
`tests/selfapps_pipgap.ps1` (sets this to `python=3.12` to pin conda's Python version so a
specific `opencv-python` wheel is guaranteed available for a different test purpose entirely):

```
[DEBUG] Using super-user override for PVW_TARGET_PY: python=3.12
[INFO] Python version: using super-user override PVW_TARGET_PY.
```

Invalid-value trace (`[Extrapolated Branch]`): no format validation; a garbage value becomes an
invalid conda package spec or an invalid `uv venv --python` request, surfacing as a real,
correctly-handled provider failure absorbed by the same fallback/cascade machinery as 8b --
reaching a graceful `:die` (`state=error`) only if every fallback tier is also exhausted, never an
uncontrolled crash.

**8d. `PVW_WORKSPACE`** overrides `HP_UV_ENV_PATH` (the uv venv's path) with a clean, immediate
override -- the default is assigned and instantly replaced before any use, unlike 8a/8c's
"let it run, override the result" pattern. **Scope limitation worth flagging explicitly: this
variable only takes effect in uv mode.** Conda's own environment path has no corresponding check
at all -- a conda-mode run ignores `PVW_WORKSPACE` entirely.

Uniquely among 8a to 8d, **there is no dedicated confirmation log line at its actual point of
use** -- only the generic top-of-file `[DEBUG]` line, which fires purely because the variable is
defined, before it's even known whether uv mode (where this variable matters at all) will be
selected. Real, confirmed via `tests/selfapps_pvw_overrides.ps1`'s own `self.pvw.workspace.valid`
scenario:

```
[DEBUG] Using super-user override for PVW_WORKSPACE: <path>
```

with `Scripts\python.exe` genuinely present at the custom path afterward (and the default
`.uv_env` never created). Invalid-value trace, confirmed by the same test file's
`self.pvw.workspace.invalid` scenario (a path already occupied by a plain file, so uv cannot
create a venv "inside" it): no path validation up front, but the failure lands on exactly the
already-established `:uv_venv_fail` fallback chain 8b/8c also use, reaching the log line `falling
back to conda create` -- no crash, no silent success.

**8e. `PVW_BUILDER`** picks what builds the standalone EXE. `auto`, the default, is PyInstaller, with the Nuitka fallback of
Part VIII and the elective optimized-build offer of Scenario 40. `pyinstaller` switches that fallback and that offer off,
`nuitka` builds with Nuitka only, and `both` builds the PyInstaller EXE first and then the Nuitka one without asking. The
case of the value does not matter. The captures below are from the push run `51834370226` (commit `af8053b`, now part of
`main`); where a test forced a build to fail, its own line is left out of the block and named in the text.

**A value it does not know** (REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_pvw_builder_invalid/~pvw_builder_invalid_bootstrap.log`). The value itself is not repeated, and the
run goes on as `auto`. The test made PyInstaller fail, so the run also shows what `auto` does next:

```
Fri 12/25/2026 19:35:02.48 [WARN] PVW_BUILDER is not one of auto, pyinstaller, nuitka or both; using auto.
Fri 12/25/2026 19:35:12.07 [INFO] The standard EXE build did not complete; attempting a fallback build with Nuitka. This can take a long time, tens of minutes or more for a large app, and the screen stays quiet while it works. Progress is written to ~setup.log.
```

**`pyinstaller`** (REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_pvw_builder_pyinstaller_nofallback/~pvw_builder_pyinstaller_nofallback_bootstrap.log`). The test
made PyInstaller fail. No fallback runs, so the program is checked through Python and no EXE is left:

```
Fri 12/25/2026 19:35:15.13 [INFO] Using super-user override for PVW_BUILDER: pyinstaller
Fri 12/25/2026 19:35:26.33 [INFO] PVW_BUILDER=pyinstaller: the fallback build system is switched off, so the failed standard build stands.
Fri 12/25/2026 19:35:26.74 [WARN] EXE smokerun: dist\_selftest_pvw_builder_pyinstaller_nofallback.exe not found; skipping
Fri 12/25/2026 19:35:26.76 [INFO] Running entry script smoke test via uv interpreter.
Fri 12/25/2026 19:35:26.83 [STATUS] Run Status: SUCCESS (Exit Code: 0)
```

The line between the second and third ones names the test that forced the failure, so it is not shown. A real failed build
prints this there (source excerpt, `[Extrapolated Branch]`):

```
[WARN] PyInstaller execution failed; will verify your code directly via Python instead. reason=build_error
```

**`nuitka`, when it works** (REAL CI CAPTURE, run `51834370226`, job `160250298536` (`uv` lane),
`uv/tests/~selftest_pvw_builder_nuitka/~pvw_builder_nuitka_bootstrap.log`). PyInstaller is not installed at all:

```
Fri 12/25/2026 19:52:36.40 [INFO] Using super-user override for PVW_BUILDER: nuitka
Fri 12/25/2026 19:52:45.87 [INFO] PVW_BUILDER=nuitka: PyInstaller is not installed for this run.
Fri 12/25/2026 19:52:45.88 [INFO] PVW_BUILDER=nuitka: skipping the standard PyInstaller build.
Fri 12/25/2026 19:52:45.92 [INFO] Building the standalone EXE with the fallback build system only. This can take a long time, tens of minutes or more for a large app, and the screen stays quiet while it works. Progress is written to ~setup.log.
Fri 12/25/2026 19:53:07.06 [INFO] Fallback build succeeded: dist\_selftest_pvw_builder_nuitka.exe was produced using the fallback build system.
```

**`nuitka`, when the build fails** (REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_pvw_builder_nuitka_failother/~pvw_builder_nuitka_failother_bootstrap.log`; a test stand-in for Nuitka
failed). There is no PyInstaller to fall back to:

```
Fri 12/25/2026 19:37:26.44 [WARN] Fallback build did not complete successfully. No fallback EXE was built.
Fri 12/25/2026 19:37:26.50 [WARN] Hint: if you have Visual Studio 2022 (or newer) with the 'Desktop development with C++' workload installed, this fallback should use it automatically -- no extra setup needed. If not, installing the free Visual Studio Build Tools with that workload can help this fallback succeed.
Fri 12/25/2026 19:37:26.53 [WARN] The fallback build failed and PVW_BUILDER=nuitka skipped PyInstaller; will verify your code directly via Python instead. reason=builder_nuitka
```

**No repair rebuild under `nuitka`** (REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_pvw_builder_nuitka_warnfile/~pvw_builder_nuitka_warnfile_bootstrap.log`). The repair for missing
modules ends in a PyInstaller rebuild, so it is skipped:

```
Fri 12/25/2026 19:36:27.45 [INFO] PVW_BUILDER=nuitka: the warnfix repair is skipped because it ends in a PyInstaller rebuild.
```

**`both`** (REAL CI CAPTURE, run `51834370226`, job `160250298536` (`uv` lane),
`uv/tests/~selftest_pvw_builder_both/~pvw_builder_both_bootstrap.log`). The question of Scenario 40 is not asked:

```
Fri 12/25/2026 19:53:11.90 [INFO] Using super-user override for PVW_BUILDER: both
Fri 12/25/2026 19:53:28.24 [INFO] PyInstaller produced dist\_selftest_pvw_builder_both.exe
Fri 12/25/2026 19:53:30.55 [INFO] PVW_BUILDER=both: building the optimized version now without asking. It starts your program once more for up to 30 seconds to check it works. The result is a second standalone EXE built with Nuitka, and your current EXE is only replaced if it builds and runs. This can take a long time, tens of minutes or more for a large app, and the screen stays quiet while it works. Progress is written to ~setup.log.
Fri 12/25/2026 19:53:51.72 [INFO] Optimized build succeeded and verified: dist\_selftest_pvw_builder_both.exe now uses the fallback build system.
```

Scenario 40b shows the failure of that optimized build. When the first EXE did not pass its check, `both` builds nothing
more, and a cached EXE that is still fresh is used whatever the value says, with a line that says so for every value but
`auto` (source excerpts, `[Extrapolated Branch]`):

```
[INFO] PVW_BUILDER=both: the optimized build is skipped because the standard EXE build did not run cleanly.
[INFO] PVW_BUILDER=<choice>: the cached EXE is still fresh, so no build runs this time. Delete dist\<env>.exe to build again.
```

**With the system Python** the question that asks for consent to build names Nuitka when the value is `nuitka` (REAL CI
CAPTURE, run `51834370226`, job `160250298420` (`real` lane), `real/tests/~selftest_sysbuild_nuitka/~sysbuild_test.log`;
the answer was no):

```
*** PVW_BUILDER=nuitka is set, so the standalone EXE build installs Nuitka into your system Python. ***
*** PyInstaller is not used. Nuitka compiles your program, which can take a long time, and it may ***
*** download a C compiler on the first build. ***
Fri 12/25/2026 20:32:53.00 [INFO] REQ-007: system-Python EXE build consent: declined.
```

The question line itself reads (source excerpt, `[Extrapolated Branch]`):

```
Build the standalone EXE now? [Y/N]
```

After a no, the next line names the tool it skips (source excerpt, `[Extrapolated Branch]`):

```
[INFO] REQ-007: system-Python EXE build not consented; skipping the Nuitka build of the standalone EXE. The environment and dependencies are installed; run the app directly via the prepared Python.
```

---

### Scenario 9: `PVW_CONDA_EXE` and its interaction with the conda self-heal flow

**What's tested:** `self.corrupt.conda.override_exit` (`tests/selftest.ps1`), self-contained by
construction (no ordering dependency on Miniconda already being installed elsewhere in the job,
unlike its sibling corrupt-conda scenarios).

**Source:** REAL CI CAPTURE, run `30328748330`, both `real` and `conda-full` lanes (`real` job `90179708091` and
`conda-full` job `90179708094`), both `pass: true`, `exitCode: 2`.

`PVW_CONDA_EXE` overrides the resolved conda batch-file path unconditionally, the instant it's
defined -- and because this happens BEFORE the "install Miniconda if missing" block, setting it
also skips the Miniconda download/install entirely:

```
[DEBUG] Using super-user override for PVW_CONDA_EXE: <path>
```

**The special interaction, and the whole reason this variable gets its own scenario:** normally,
when a health check on the resolved conda binary fails, the bootstrapper offers an interactive
Y/N self-heal prompt that (on accept) deletes and rebuilds the entire Miniconda root. When
`PVW_CONDA_EXE` is set, this self-heal path is skipped outright -- the very FIRST check in the
corruption-handling subroutine, ahead of every other check including the CI auto-decline logic --
because the bootstrapper will never auto-delete a path it doesn't own:

```
================================================================
  CORRUPTED PYTHON ENVIRONMENT DETECTED
================================================================

  The local conda installation appears to be broken.
  This can happen after a Windows update or OS migration
  (example: DLL load error 0xc000007b).

  Affected path: <MINICONDA_ROOT>

  This binary was specified via PVW_CONDA_EXE:
    <path to PVW_CONDA_EXE>

  Automatic self-healing is not available for user-managed conda.
  Please fix or replace the binary at the path above, then re-run.
```

followed by the exact error/exit sequence:

```
[ERROR] Corrupt user-managed conda (PVW_CONDA_EXE); fix manually.
```

and the process exits with code **2** -- notably, there is no Y/N prompt at all in this path, even
for a genuinely interactive real user; the override check runs before the interactivity dispatch
even has a chance to matter.

---

### Scenario 10: Drag-and-drop / CLI entry-file override (REQ-011 same-directory rule + REQ-002 priority)

**What's tested:** three real, currently-passing NDJSON rows across two test files --
`self.entry.req011.crossdir` and `self.entry.req011.sameDir` (`tests/selfapps_isolation.ps1`), and
`self.entry.override` (`tests/selfapps_ux_hardening.ps1`, which specifically proves the override
wins over auto-detection, not merely that dragging works at all).

**Source:** REAL CI CAPTURE, run `30328748330`, both `real` and `conda-full` lanes (`real` job `90179708091` and
`conda-full` job `90179708094`), all three rows `pass: true` in both.

A user can either type a `.py` filename as the first CLI argument to `run_setup.bat`, or literally
drag a `.py` file onto the `.bat` file's icon in Windows Explorer (Windows translates the drop
into the identical `%1` argument). **REQ-011's rule: the file must be in the SAME directory as
`run_setup.bat` itself**, checked twice for defense-in-depth (once as an early pre-flight check,
for instant feedback before any environment work begins, and once again inside the entry-selection
subroutine itself). A cross-directory attempt genuinely terminates the whole process (`exit /b 1`,
not merely a `call`-frame return) with:

```
[ERROR] REQ-011: Dragged files must reside in the bootstrapper root folder for environment cleanliness.
```

A real run prints two lines for this stop: the long, untimestamped line above and, straight after it, a shorter line of the same
message with the console's timestamp, which `:log` also writes to the setup log. Without the CI marker `HP_CI_LANE` or `HP_NONINTERACTIVE` the window then
waits at `cmd.exe`'s own `pause` until a key is pressed (README REQ-016.8), so a person who started the script by double-click can
read the message. `self.stoppause.req011` (`tests/selfapps_stop_pause.ps1`) removes the marker and starts a real run with a file from
another folder as the first argument; this is what it read (the first of the three lines is the one shown above):

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346232` (`contract-uv` lane),
`tests/~stop_pause_evidence.txt` (the `req011` run, started without the CI marker):

```
[ERROR] REQ-011: Dragged files must reside in the bootstrapper root folder for environment cleanliness.
Sat 12/12/2026  1:00:50.15 [ERROR] REQ-011: Dragged files must reside in the bootstrapper root folder.
Press any key to continue . . .
```

**A first argument that names no file of the folder stops the run just as early (README REQ-002.6).** `run_setup.bat nosuchfile`
-- the name as typed, or with `.py` added, has to be an existing `.py` file in the folder -- ends the run before anything is built,
installed or run. It prints the usage line together with what was given, writes state `error` to `~bootstrap.status.json`
(REQ-002.7), exits with code 1 (REQ-002.21), leaves an existing EXE alone (REQ-002.8), releases the lock (REQ-002.9) and then
waits at the same `pause`. `self.stoppause.usage` starts the script with `nosuchfile`:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346232` (`contract-uv` lane),
`tests/~stop_pause_evidence.txt` (the `usage` run, started without the CI marker):

```
*** [ERROR] The first argument must be one of your Python files in this folder.
***   You gave: "nosuchfile"
***   Usage: run_setup.bat your_script.py [arguments for your program]
***   You can leave off the .py. Nothing was built, installed, or run.
Sat 12/12/2026  1:00:41.68 [ERROR] REQ-002: first argument is not an existing .py file in this folder; stopping before any build or run.
Press any key to continue . . .
```

A same-directory file succeeds and prints the filename (a historical bug that once printed this
line with an EMPTY filename -- see `docs/agent-lessons-learned.md`'s "Provider-cascade dispatch is
goto-based on purpose" entry -- is long fixed; the current, correct text is shown below):

```
*** Using drag-and-drop file: <filename>
```

**A name typed without `.py` works too (README REQ-002.5).** `run_setup.bat entry` runs `entry.py`, even with a `main.py`
in the folder that plain auto-detection would prefer. `self.entryarg.noext`
(`tests/selfapps_entryarg.ps1`) is that run, in a fresh folder; the console shows how the argument was read:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346428` (`real` lane),
`tests/~selftest_entryarg/~entryarg_run1.log` (lines 7 and 8):

```
Sat 12/12/2026  1:36:50.02 [INFO] Python file count: 2
Sat 12/12/2026  1:36:50.05 [INFO] REQ-002: first argument had no .py extension; using the .py file of that name.
```

**The argument decides which program a cached EXE may stand for (README REQ-002.3; decided 2026-12-21, open question of PR #559,
item 1).** After a real build, run_setup.bat writes the name of the entry file next to the hash, in `~fast_check.entry.txt`. A run
with a first argument reuses a fresh `dist\<name>.exe` only when it was built from that same file; otherwise it is rebuilt from the
named file, and one line says why. A run without an argument keeps reusing the fresh EXE, whatever file it was built from, until one
of the program's own files changes. An EXE from an older run_setup.bat has no record, so the first run that names a file rebuilds it
once. `self.entryarg.other_entry_rebuilds` is `run_setup.bat main` after `entry.py` was built; the console shows:

**Source:** REAL CI CAPTURE, run `50956008410`, job `157328560424` (`real` lane),
`tests/~selftest_entryarg/~entryarg_run8.log` (line 7):

```
Tue 12/22/2026  4:19:11.47 [INFO] Fast path: not reusing dist\_selftest_entryarg.exe because it was built from entry.py, not main.py; it will be rebuilt.
```

With no record (`self.entryarg.no_record_rebuilds_once`, `~entryarg_run11.log` of the same run), the line reads `because it was
built from a file this run_setup.bat has no record of, not main.py; it will be rebuilt.`

**Interaction with the REQ-002 interactive entry picker: fully and structurally skipped.**
Providing a valid same-directory file makes entry selection return immediately, before the
auto-detection block (and therefore the picker, which is only ever invoked from inside that same
block) is even reached -- this is REQ-002's documented "priority 0": a co-located override always
wins over auto-detected names, and can never trigger the ambiguous-case timed picker. Confirmed
positively (not just "dragging works," but that override genuinely beats auto-detection) by
`self.entry.override`'s real capture: a scratch directory staged with BOTH `main.py` (which would
win plain auto-detection by name-priority) and `zzz_override.py`, with `zzz_override.py` passed as
the override -- the real run confirms the drag message names the override file, the entry-selected
log line names `zzz_override.py` (not `main.py`), and the override file's own distinguishing output
is what actually ran. The exact console sequence that test asserts against (`tests/
selfapps_ux_hardening.ps1` lines 1161-1164 -- a scratch directory staged with both `main.py`
containing `print("from-main")` and `zzz_override.py` containing `print("from-override")`,
launched as `run_setup.bat .\zzz_override.py`):

```
*** Using drag-and-drop file: .\zzz_override.py
[BOOT] REQ-002: Entry selected: zzz_override.py
from-override
```

The third line is the override script's own stdout, captured in `~run.out.txt` -- the test asserts
it contains `from-override` and specifically does NOT contain `from-main`, confirming the override
genuinely ran instead of the higher-name-priority file sitting right next to it.

---

## Part IV: Adversarial and recovery branches

**Scope note:** excludes `HP_TEST_*` CI-only flags as the documented subject -- they're the
mechanism a test uses to force a scenario deterministically, but the resulting console text below
is exactly what a real user hits when the same underlying condition occurs for real (a genuine
flaky connection, a genuinely corrupted conda install, a genuinely missing bundled module, and so
on). Evidence for this entire Part is pulled from run `30328748330` (commit `5872028`, all lanes
green): `real` (job `90179708091`), `conda-full` (job `90179708094`), `uv` (job `90179708109`),
`justme-test` (job `90179708103`).

### Scenario 11: Network connectivity check and transient-retry (REQ-013 + REQ-022)

**What's tested:** `self.ux.connectivity.*` rows (`tests/selfapps_ux_hardening.ps1`, real lane);
`self.stub.conda_retry`/`self.stub.conda_create_retry`/`self.stub.conda_perpkg`
(`tests/selftest.ps1`, conda-full lane). All real, all passing.

When a download genuinely fails, `:check_net_after_dl_fail` (REQ-013) pings `8.8.8.8` (2 attempts)
then, if ICMP is blocked, tries an HTTPS reachability check against `conda.anaconda.org` (2
attempts) before concluding the user is actually offline -- this doubled-attempt design exists
because a single dropped ICMP echo or a momentarily-contended connect on a busy machine is enough
to misclassify a genuinely-online host as offline (this was root-caused from a REAL CI flake, not
a hypothetical). If both checks fail, a real user sees an unbounded prompt. Here a test forces the check,
simulates a machine with no network and answers N (REAL CI CAPTURE, run `51834370226`, the push run of the batch
branch at commit `af8053b`, now part of `main`, job `160250298498` (`conda-full` lane),
`conda-full/tests/~selftest_connectivity/~conn_test.log`):

```
Fri 12/25/2026 20:24:11.35 [WARN] REQ-013: Connectivity check: no internet detected (ICMP and HTTPS check failed).
WARNING: No internet connection detected. Remote providers may fail. Retry? (Fix connection then press Y) or proceed offline (N):
Your choice [y/n]: Fri 12/25/2026 20:24:11.37 [INFO] REQ-013: Connectivity prompt: user chose offline (N).
```

The test reads the answer from a file, so the next log line follows the `Your choice [y/n]: ` prompt on the same
line. `Y` checks again (two pings, then two web requests); `N` proceeds offline (`HP_OFFLINE_MODE=1` for the rest of
the run).

**Ping fails but the network works.** The test runner blocks ping (REAL CI CAPTURE, same run and job,
`conda-full/tests/~selftest_connectivity_online/~conn_online_test.log`):

```
Fri 12/25/2026 20:25:59.89 [INFO] REQ-013: Connectivity check: internet reachable via HTTPS (ICMP blocked). Cascading to fallback.
```

**The other endings** (source excerpt of `:check_net_after_dl_fail`). Ping works:

```
[INFO] REQ-013: Connectivity check: internet reachable. Cascading to fallback.
```

Pressing Enter with no answer stays offline:

```
[INFO] REQ-013: Connectivity prompt: empty input; defaulting offline.
```

After `Y`, the run goes on when a ping or a web request works, and asks again when none does:

```
[INFO] REQ-013: Connectivity restored after retry.
[INFO] REQ-013: Connectivity restored after retry (HTTPS, ICMP blocked).
[INFO] REQ-013: Still offline after Y; re-prompting.
```

**Transient-retry for `conda create` and conda's bulk package install (REQ-022)** -- both use the
identical detect-and-retry-once pattern: scan the failure output for `CondaHTTPError`/`Failed to
fetch`/`timed out`/`ConnectionError`/`Server Error`, wait 15 seconds, retry exactly once. If the retry ALSO fails,
it falls straight through to the normal (non-transient) failure/fallback chain -- this is not an
infinite-retry loop.

`conda create` retry, REAL CI CAPTURE (`tests/selftest.ps1`'s conda-full sub-bootstrap):

```
Creating Python environment '_selftest_conda_create_retry' -- this may take several minutes...
Conda environment creation failed -- possible network or repository issue. Retrying once...
[INFO] conda create: transient failure detected; retrying after 15s.
Retrying environment creation...
[INFO] runtime.txt written: python-3.14.6
[BOOT] REQ-009: Selected Python provider: Conda (Portable).
```

Bulk package install retry, REAL CI CAPTURE (same test file, a different scratch env):

```
Conda install failed -- possible network or repository issue. Retrying once...
[INSTALL] conda bulk: transient failure detected; retrying after 15s.
Retrying package installation...
```

A NON-transient bulk failure (any error text that doesn't match the transient patterns above)
skips the retry entirely and instead falls back to installing packages one at a time
(`self.stub.conda_perpkg`, REAL CI CAPTURE, `[INSTALL] conda per-pkg fallback`) -- a completely
separate recovery path from the transient-retry one, chosen based on what kind of failure
actually occurred.

---

### Scenario 12: Corrupted-conda self-heal (detect / decline / accept)

**What's tested:** `self.corrupt.conda.detect`/`.heal.decline`/`.heal.accept`
(`tests/selftest.ps1`, conda-full lane, all three real and passing). The `PVW_CONDA_EXE`-override
variant is already covered in Scenario 9 -- this scenario is the DEFAULT case, where the
bootstrapper owns the conda install and can offer to fix it.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708094` (`conda-full` lane).

When a health check on the resolved conda binary fails, the user sees:

```
================================================================
  CORRUPTED PYTHON ENVIRONMENT DETECTED
================================================================

  The local conda installation appears to be broken.
  This can happen after a Windows update or OS migration
  (example: DLL load error 0xc000007b).

  Affected path: C:\Users\Public\Documents\Miniconda3
```

followed by an unbounded `[Y/N]` prompt (`  Would you like to delete it and rebuild? [Y/N] `,
`[Extrapolated Branch]` for the exact prompt line, same reasoning as Scenario 5's two prompts --
it lives inside `set /p`, never visible in a CI log even when a test forces the accept branch via
an answer override).

**Decline** (real capture):

```
  Exiting without changes. Delete the folder above manually,
  then run this setup again.
```

logged as `[ERROR] Corrupt conda env; user declined rebuild.`, exit code 2.

**Accept** (real capture; this specific test run additionally forces the actual re-download step
to be skipped for CI-safety reasons, so the "Downloading fresh copy..." line below is
`[Extrapolated Branch]`, cited from source, while everything else is real):

```
  [INFO] Removing corrupt Miniconda installation...
  [INFO] Corrupt installation removed. Downloading fresh copy...
```

```
[INFO] Self-healing: corrupt conda evicted from C:\Users\Public\Documents\Miniconda3.
[INFO] Workspace: ...\tests\~selftest_heal_accept
[INFO] Env name: _selftest_heal_accept
[INFO] HP_ENV_MODE=conda
[INFO] Creating Python environment '_selftest_heal_accept' -- this may take several minutes...
[INFO] runtime.txt written: python-3.14.6
[BOOT] REQ-009: Selected Python provider: Conda (Portable).
```

A real user's accept path re-downloads and reinstalls Miniconda from scratch (the full
acquisition sequence from Scenario 3), then proceeds exactly as a fresh first run would.

**What the current detection looks like** (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`),
job `160250298498` (`conda-full` lane), `conda-full/tests/~selftest_heal_decline/~heal_decline_bootstrap.log`; a test
faked the damage and answered no):

```
Fri 12/25/2026 20:39:07.25 [ERROR] Corrupt conda binary detected at: C:\Users\Public\Documents\Miniconda3\condabin\conda.bat
  Exiting without changes. Delete the folder above manually,
  then run this setup again.
Fri 12/25/2026 20:39:07.26 [ERROR] Corrupt conda env; user declined rebuild.
```

When the folder cannot be deleted, or the fresh install does not work, the run says so and stops (source excerpt,
`[Extrapolated Branch]`):

```
  [WARN] Could not fully remove <Miniconda folder>.
  Some files may be locked. Close any Python/conda windows and try again.
[ERROR] Could not delete corrupt conda dir; files may be locked.
[ERROR] Fresh Miniconda install failed after self-healing eviction.
```

---

### Scenario 13: Miniconda install chain (AllUsers -> JustMe -> both-failed)

**What's tested:** `conda.install.justme` (`tests/selftest.ps1`, `justme-test` lane, real,
passing) and `self.conda.bothfail` (`tests/selfapps_conda_bothfail.ps1`, `uv` lane, real,
passing).

**Source:** REAL CI CAPTURE, run `30328748330`, jobs `90179708103` (`justme-test`) and
`90179708109` (`uv`).

Miniconda install first attempts an AllUsers (machine-wide) install; if UAC rejects elevation (or
the process simply isn't elevated), it skips straight to a JustMe (per-user) install instead, no
wasted attempt. **Both the "skip, never attempted" path and a genuine post-attempt AllUsers
failure fall through to the same shared `:tci_justme` label** (`run_setup.bat`) -- the label checks
a flag set only right before the real AllUsers install attempt, so the two paths get distinct
wording instead of both unconditionally claiming AllUsers "failed." On the common non-elevated
machine (skip path, `[Extrapolated Branch]`, cited from source):

```
[INFO] Not elevated; skipping AllUsers Miniconda install.
[INFO] Miniconda AllUsers install skipped (not elevated); trying JustMe install instead.
[INFO] Miniconda installed (JustMe fallback).
```

A genuine, post-attempt AllUsers failure still gets the original WARN wording, now also carrying
the installer's own exit code and a reason token (`[Extrapolated Branch]`, cited from source --
this branch requires a real elevated process whose AllUsers installer genuinely fails, which no
current CI hook forces without also forcing the skip path):

```
[WARN] Miniconda AllUsers install failed (exitCode=1, reason=installer_failed); retrying with JustMe.
```

If the installer instead hits `:run_installer_timeout`'s own 60-minute ceiling (see that
subroutine's header comment), the exit code is a hardcoded sentinel, not the installer's real
exit code -- reported as `reason=timeout` with no fabricated `exitCode` field instead
(`[Extrapolated Branch]`, an even rarer sub-case of the one above, never observed in CI):

```
[WARN] Miniconda AllUsers install failed (reason=timeout); retrying with JustMe.
```

**If JustMe ALSO fails** (both installation options exhausted; REAL CI CAPTURE for the skip-path
lines, `[Extrapolated Branch]` for the now-corrected wording):

```
[INFO] Not elevated; skipping AllUsers Miniconda install.
[INFO] Miniconda AllUsers install skipped (not elevated); trying JustMe install instead.
[ERROR] Miniconda install failed (AllUsers skipped -- not elevated; JustMe also failed).
```

This is a genuine `:die` (`state=error`), not a graceful degrade -- with no Python interpreter
acquirable at all through conda, there's nothing left for this tier to hand back. Both installer
launches are bounded by a generous 60-minute timeout (not unbounded), based on real-world reports
of Miniconda's silent installer hanging indefinitely on some machines.

**Other lines of this stage.** The first is from the capture of a test that faked damage (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`),
job `160250298498` (`conda-full` lane), `conda-full/tests/~selftest_heal_decline/~heal_decline_bootstrap.log`):

```
Fri 12/25/2026 20:39:07.15 [INFO] Miniconda probe downloaded 165537176 bytes.
```

The rest are failures and housekeeping (source excerpts, `[Extrapolated Branch]`):

```
[INFO] Log: ~setup.log
[WARN] Miniconda download probe failed; continuing to bootstrap.
[WARN] PUBLIC env var not defined; Miniconda path may be invalid.
[ERROR] 'python' not found on PATH after bootstrap.
[ERROR] 'python -V' failed after bootstrap.
[ERROR] Conda not found at: <path to conda.bat>
[WARN] <name> installer exceeded its <number> ms timeout ceiling; terminated.
[WARN] Installer timeout helper could not be emitted; running <name> without a timeout ceiling.
[INFO] Conda base update: skipped (already ran this session).
```

---

### Scenario 14: Standalone embed-tier download (REQ-009 Tier 5) -- decline and real success

**What's tested:** `self.embed.fallback.decline`/`self.embed.fallback.real`
(`tests/selfapps_ux_hardening.ps1`, `uv` lane, both real and passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708109` (`uv` lane).

When uv and conda have both failed (or been declined/exhausted), the bootstrapper tries
downloading a private, checksummed Python interpreter directly from python.org -- no consent
prompt (unlike system Python), since this is a bootstrapper-controlled, disposable extraction:

```
[WARN] Attempting embedded Python download (REQ-009 Tier 5)...
```

**Real success** (a genuine end-to-end download/verify/extract/patch/pip-bootstrap/canary/build/
run, REAL CI CAPTURE):

```
[INFO] Downloading embedded Python 3.14.6 from https://www.python.org/ftp/python/3.14.6/python-3.14.6-embed-amd64.zip...
[INFO] embed fallback: 3.14.6 extracted and verified.
```

**Tier exhaustion** (this specific tier also fails, e.g. offline -- REAL CI CAPTURE):

```
[WARN] embed fallback: offline mode; cannot download embedded Python.
```

A genuine download failure (not offline, an actual failed transfer) retries the WHOLE
download+verify cycle once before giving up. The mechanism is confirmed real via
`self.embed.dl.retry` (`tests/selfapps_ux_hardening.ps1`, `uv` lane), which forces this path
deterministically for CI purposes without touching the network -- but what a real user watching
this happen would actually see is the two real, unconditional console lines the source always
prints on a genuine transfer failure (`[Extrapolated Branch]`, built from source: the download line
already shown above, then a real `curl` failure falling through to the PowerShell fallback, both
inside the SAME attempt, before the retry line fires):

```
*** curl download failed, trying PowerShell...
[WARN] embed fallback: download failed; retrying once.
```

followed by the tier succeeding end to end on the second attempt. A checksum mismatch is treated
the same way (redownload, not just re-verify, since a mismatch can mean a truncated download
rather than a bad pin) -- that specific trigger has no dedicated test of its own, `[Extrapolated
Branch]` for that one detail.

---

### Scenario 15: REQ-009 provider cascade -- one real run showing the FULL chain

**What's tested:** `self.cascade.exec` (`tests/selfapps_cascade.ps1`, `uv` lane, real, passing).
This single test happens to exercise BOTH mid-exhaustion (uv/conda/embed all cascade past) AND
full exhaustion (system Python, the final tier, declines) in one coherent real capture -- an
unusually complete real-world illustration of this mechanism.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708109` (`uv` lane).

After a build succeeds but a dependency repair genuinely fails (Scenario 17 covers what triggers
this), the user is offered (Scenario 5's timed `:cascade_consent_gate`, up to 30s, default
decline) a chance to try the next Python provider. On acceptance, the REAL capture below shows the
cascade working through every tier in order -- each hop re-attempts the full dependency phase
under the new provider, and each hop that ALSO can't fully resolve dependencies triggers another
verification failure and another cascade offer:

```
[INFO] REQ-009: cascading provider uv to conda; re-attempting dependencies.
*** [INFO] Trying the next Python provider (conda) to resolve dependencies...
```

```
[INFO] REQ-009: cascading provider conda to embed; re-attempting dependencies.
*** [INFO] Trying the next Python provider (embed) to resolve dependencies...
```

```
[INFO] REQ-009: cascading provider embed to venv; re-attempting dependencies.
*** [INFO] Trying the next Python provider (venv) to resolve dependencies...
```

**Note the log wording says "uv to conda", never "uv -> conda"** -- deliberate: `:log` echoes
unquoted, so a literal `>` would be parsed as shell redirection and silently eat the line.

Right before each cascade offer, the elective postexec-checkpoint/optimized-build prompts from
Scenario 5 are SKIPPED (not just auto-declined) once cascade is approved -- confirmed in this
same real capture:

```
[INFO] Entry smoke exit=1
[STATUS] Run Status: FAILED (Exit Code: 1)
[INFO] REQ-009: cascade approved; skipping the post-verification offers for this build.
```

**Full exhaustion**, reached when venv ALSO can't fully resolve dependencies and the cascade
offers the absolute last resort, system Python (REQ-014's consent gate, Scenario 5's other
cross-referenced gate) -- declined here (CI auto-decline; a real interactive user sees the full
timed/untimed prompt sequence documented in Scenario 5):

```
[INFO] REQ-009: cascading provider venv to system; re-attempting dependencies.
[WARN] Attempting system Python fallback (degraded)...

*** WARNING: System Python Execution ***
*** Using global system Python may pollute shared packages. ***

Proceed with System Python? (Global pollution risk) [y/n]: y to accept, n to decline.
[INFO] REQ-014: System Python consent: user declined.
[INFO] REQ-014: System Python fallback aborted: consent not granted.
[WARN] REQ-009: cascade target system Python unavailable; keeping current build.
```

With every tier now exhausted, the bootstrapper keeps whatever build it had (venv, in this
capture) and prints the honest caveat panel (Scenario 43's REQ-027 messaging) instead of "SETUP
COMPLETE":

```
============================================================
 SETUP COMPLETE -- WITH A CAVEAT
============================================================
 We packaged your app, but couldn't fully verify it runs as a
 standalone program. Your Python environment was set up and the
 packaging step completed without a fatal error.

 RUNNING YOUR APP
   Double-click dist\_selftest_cascade_exec.exe to run it.
   You can also run it directly via the interpreter at any time:
     "<full path to>\.venv\Scripts\python.exe" "app.py"
```

**Both the caveat text and the interpreter line above are updated to reflect current source, not
the original real capture -- the rest of this panel (the exhausted-cascade log lines above it,
the header, and the file paths) is still the original evidence.** The original real capture showed
`"" "app.py"` here (a genuinely empty `HP_PY`) and the older, overclaiming "Your environment and
dependencies ARE installed correctly" wording. `:print_postflight_briefing` only prints a valid
interpreter command when `HP_PY` genuinely still points at a working interpreter at this point in
the flow -- when a declined cascade-to-system fallback tier clears its own `HP_PY` on the way out
(correct for a first-time provider chain, where nothing was working yet, but wrong once a cascade
re-entry has ALREADY produced a working build under an earlier tier), `:provider_cascade` now
saves `HP_PY` on entry and `:after_cascade_decision` restores it before falling through to this
panel, so the still-good venv interpreter path this exact panel is describing as ready to use
survives a declined later tier intact; `:print_postflight_briefing` also skips the interpreter
line entirely rather than print an empty command if `HP_PY` is ever undefined for any other
reason. The caveat wording above was separately narrowed to stop claiming dependency installation
was verified, since it isn't confirmed by this point in the flow regardless of which panel fires.
The corrected interpreter line above is therefore `[Extrapolated Branch]` (this specific fix has
not yet been re-exercised by a fresh real CI capture of this exact scenario) -- the general shape
(a `.venv\Scripts\python.exe` path, since the log lines above confirm venv was the tier actually
kept) is derived from `:try_venv_fallback`'s own `set "HP_PY=%CD%\.venv\Scripts\python.exe"` line,
not independently captured.

**Each tier is tried at most once as a cascade source** (`HP_CASCADE_TRIED_<tier>` guards),
`HP_ENV_MODE` only ever advances (`uv -> conda -> embed -> venv -> system`), so the cascade
structurally cannot loop -- it either lands on a working tier or exhausts and stops, exactly as
shown here.

**When you say no** the run keeps the build it has. REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of
`main`), job `160250298420` (`real` lane), `real/tests/~selftest_exefail/~exefail_bootstrap.log` (a program that imports a
module that does not exist):

```
Fri 12/25/2026 19:34:02.39 [REPAIR] missing modules detected; installing and rebuilding. The standalone EXE is rebuilt after the install.
Fri 12/25/2026 19:34:09.95 [REPAIR] rebuild complete after warnfix. The standalone EXE was rebuilt.
*** Some dependencies could not be installed under the current Python provider. ***
Fri 12/25/2026 19:34:10.34 [INFO] REQ-009: cascade consent: declined.
Fri 12/25/2026 19:34:10.36 [INFO] REQ-009: cascade declined; keeping current build.
Fri 12/25/2026 19:34:10.37 [WARN] REQ-009: dependencies for this provider may still be incomplete. If the run below fails or behaves unexpectedly, re-run and accept the cascade prompt to try a different provider, or check/edit requirements.txt yourself if you believe the automatic install missed something it shouldn't have.
Fri 12/25/2026 19:34:10.78 [WARN] Note: dependency installation for this run may be incomplete (see the earlier warning above) -- unexpected behavior below could stem from that rather than a bug in your own code.
```

The question itself (source excerpt, `[Extrapolated Branch]`, since a test answers it for the run), and the other ways the
offer ends:

```
Try the next Python provider to resolve them? [Y/N, defaults to N after <number>s]
[INFO] REQ-009: provider tiers exhausted after <provider>; keeping current build.
[WARN] REQ-009: cascade target embedded Python unavailable; keeping current build.
[WARN] REQ-009: cascade target venv unavailable; keeping current build.
```

---

### Scenario 16: `--hidden-import` auto-recovery (success and exhaustion)

**What's tested:** `self.exe.hidden_import` (success, `tests/selfapps_hidden_import.ps1`) and
`self.exe.hidden_import.exhaust` (`tests/selfapps_hidden_import_exhaust.ps1`), both real/conda-full
lanes, real, passing.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

When a frozen EXE fails at runtime with `ModuleNotFoundError` for a module that IS installed in
the build interpreter, the bootstrapper rebuilds with `--hidden-import=<module>` added, bounded to
3 attempts. This is strict by design -- an uninstalled module (a real missing dependency) or a
plain `ImportError` (not a missing module at all) never triggers a rebuild, since the fix is not
mechanically derivable.

**Success, one rebuild** (`self.exe.hidden_import`'s own fixture: a dynamic `importlib.import_module`
call on `colorama`, invisible to PyInstaller's static analysis, so the frozen EXE genuinely fails
its first run) -- exact sequence assembled from the log lines `tests/selfapps_hidden_import.ps1`
itself matches against (`run_setup.bat`'s own `:log` calls at the smokerun/recovery call sites).
`[Extrapolated Branch]` on the one `Adding --hidden-import=...` line specifically: the cited real
capture (run `30328748330`) predates CLAUDE.md Item 28's `--collect-submodules` pairing fix, so
that single line is traced from the CURRENT source instead of copied verbatim from that run; the
other 4 lines in this block are untouched by Item 28 and remain accurate to the original capture:

```
[WARN] EXE smokerun: exited 1 (non-zero)
[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=colorama --collect-submodules=colorama; rebuilding EXE (iter 1/3).
[REPAIR][HIDDEN_IMPORT] EXE verified after hidden-import recovery.
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
```

(CLAUDE.md Item 28: every `--hidden-import=X` this loop adds is now paired with
`--collect-submodules=X` on the same rebuild, so a compiled extension needing one of X's own
submodules -- invisible to PyInstaller's static scan the same way the original missing import
was -- gets a chance to be bundled in the same pass, rather than surfacing as a separate,
undiagnosable failure later.)

**Exhaustion** (three DIFFERENT modules missing across three rebuilds, still never fully
resolving -- REAL CI CAPTURE):

```
[WARN][HIDDEN_IMPORT] Auto-recovery exhausted after 3 attempts; module(s) still missing.
```

`~bootstrap.status.json` still reads `state: ok` in this case -- the user's own program repeatedly
failing to import something is not a bootstrapper failure (the environment and build lifecycle
both succeeded); see CLAUDE.md's "User-code exit-code semantics" Known Finding.

**Inside the repair loop** (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298420` (`real` lane),
`real/tests/~repair_consent_evidence.txt`; a test answered the consent question and one run set
`HP_PVW_KNOWN_IDEMPOTENT`):

```
[INFO] Repair loop: using the answer given earlier in this run.
[INFO] Repair loop: HP_PVW_KNOWN_IDEMPOTENT is set, so no question is asked and your program may be started again.
```

If a rebuild inside the loop fails, the loop stops (source excerpt, `[Extrapolated Branch]`):

```
[REPAIR][HIDDEN_IMPORT] PyInstaller rebuild failed; stopping recovery.
```

---

### Scenario 17: Warnfix repair loop (success, and the failure that feeds the cascade)

**What's tested:** `self.exe.warnfix.install`/`.pass` (success) and `.xfail` (a module install
genuinely fails), `tests/selfapps_warnfix.ps1`, real/conda-full lanes, all real, all passing.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

Unlike Scenario 16 (runs AFTER a launch fails), warnfix runs BEFORE the EXE is ever launched --
PyInstaller's own warn file lists modules it couldn't bundle statically, and the bootstrapper
tries to install and rebuild:

**Success** (real capture, a clean repair with no failures):

```
[INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically.
[REPAIR] missing modules detected; installing and rebuilding.
[REPAIR] rebuild complete after warnfix.
```

**A module that genuinely can't be installed** (real capture -- `StringIO`, a Python-2-only
module some Python-3 code still conditionally imports, which no Python-3 environment can satisfy):

```
[REPAIR] missing modules detected; installing and rebuilding.
[WARN] Repair failed: StringIO
[WARN] One or more repair attempts failed
[REPAIR] rebuild complete after warnfix.
```

The rebuild still happens (bundling whatever WAS successfully installed), but this specific
unresolved-after-rebuild situation is exactly what feeds `HP_CASCADE_CANDIDATE` -- setting up the
provider-cascade offer documented fully in Scenario 15.

If the rebuild itself fails, or leaves no EXE, the run says so and no longer trusts the earlier build (source excerpt,
`[Extrapolated Branch]`):

```
[ERROR] PyInstaller execution failed during warnfix rebuild; the previous build may no longer be valid.
[ERROR] PyInstaller did not produce dist\<env>.exe during warnfix rebuild.
```

---

### Scenario 18: Pre-flight guards actually firing

**What's tested:** the start-up stops at the very top of the file (`self.preflight.*`,
`tests/selfapps_lineending_check.ps1`, `real` lane); the system-folder and network-folder stops, run without the CI marker so that
the final `pause` shows (`self.stoppause.sysdir` and `self.stoppause.unc`, `tests/selfapps_stop_pause.ps1`, `contract-uv` lane);
the path-length warning (`self.longpath.near.below`, `.at` and `.over`, `tests/selfapps_longpath_near.ps1`, `real` lane); and
`self.warn.onedrive`, `self.warn.sysdir` and `self.stub.low_disk_warn` (`tests/selftest.ps1`, `real` lane, all real and passing).
Contrast with Scenario 2, which showed these same guards' CLEAN (silent) pass.

**Source:** the OneDrive and disk-space blocks are a REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane); every
other block below carries its own label.

**Guards at the very top of the file.** These five checks each end the run when they fail: PowerShell is missing (exit code 1),
PowerShell cannot read this file to check its line endings (exit code 2), the line endings are not Windows-style (exit code 1), the
folder does not accept a new file (exit code 1), or PowerShell cannot decode embedded data, write a file and prepare to launch a
process (exit code 1). The window then waits at `Press any key to continue . . .` (README REQ-016.8); a run that carries the CI
marker `HP_CI_LANE` skips that wait, which is why none of the logs below ends with it. On a normal run all five are silent
(Scenario 2). A runner has a working PowerShell, a correct copy of the file and a writable folder, so
`tests/selfapps_lineending_check.ps1` reaches each branch by making that one check fail (test settings that the blocks do not
show), and each log holds nothing but the banner.

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346428` (`real` lane), `tests/selfapps_lineending_check.ps1`; each block
is the whole console log of one run (`tests/~selftest_lineending_<name>/~lineending_bootstrap.log`).

**PowerShell is missing** (`self.preflight.no_powershell`, exit code 1):

```
***
*** [ERROR] PowerShell was not found on this machine.
*** This script requires PowerShell to run at all; please
*** repair or reinstall it, then run this script again.
***
```

**PowerShell cannot check the file** (`self.preflight.ps_check_fail`, exit code 2):

```
***
*** [ERROR] PowerShell could not check the line endings of this file.
*** This may mean PowerShell is restricted on this machine -- for
*** example, by a Constrained Language Mode policy -- please repair
*** or unblock PowerShell, then run this script again.
***
```

**The copy has the wrong line endings** (`self.preflight.lf_only`, exit code 1). This is the one a person can really meet: an old
cached download, or a copy that an editor re-saved, ends its lines differently (README, the TL;DR entry "Getting `run_setup.bat`"):

```
***
*** [ERROR] This copy of run_setup.bat has invalid line endings.
*** Every line ending in this file must be Windows-style (CRLF); at
*** least one is not, and the file will fail with confusing, partial,
*** hard-to-diagnose errors if run as-is.
***
***   Easiest fix: delete this copy and download run_setup.bat again --
***   the GitHub "Raw" link and the download page are both fine now.
***   This is usually an old cached copy, or one re-saved by an editor
***   that does not preserve Windows line endings.
***
***   Or open this file in an editor that shows line endings
***   (e.g. Notepad++, VS Code) and convert it to Windows (CRLF)
***   line endings, then save and run this script again.
***
```

**The folder is not writable** (`self.preflight.cwd_not_writable`, exit code 1; the folder named is the runner's work folder):

```
***
*** [ERROR] This folder does not appear to be writable: "D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_lineending_cwd_not_writable"
*** This script needs to create files here -- logs, a dependency cache, and
*** eventually a standalone program. Move this script and your .py files to
*** a folder you have write access to, then run it again.
***
```

**PowerShell is too restricted** (`self.preflight.ps_capability_fail`, exit code 1; a managed machine can forbid these operations with
Constrained Language Mode, AppLocker or WDAC). The test forces this stop and reads it, but its log is not kept, so this block is a
source excerpt of `run_setup.bat`, the text the stop prints:

**Source:** source excerpt of `run_setup.bat`:

```
***
*** [ERROR] PowerShell on this machine cannot perform an operation this
*** script needs -- decoding embedded data, writing files, or preparing
*** to launch a process. This is usually caused by a restrictive policy
*** such as Constrained Language Mode, AppLocker, or WDAC on a managed
*** or corporate machine. Ask an administrator to allow PowerShell Full
*** Language Mode for this script, or run it on an unrestricted machine.
***
```

**OneDrive** (real capture):

```
*** WARNING: Script appears to be in a OneDrive folder. File locking may cause failures.
[WARN] OneDrive path detected; file locking may cause failures.
```

**Disk space, REQ-025** (real capture -- warn-only, never a hard block, per REQ-001's rule that a
flag-detectable condition must never gate the Prime Directive). The block emits three raw `echo`
lines before the `[WARN]` line the underlying test asserts on; all four are console-visible in the
same run, so a real user sees the full four-line block below, not just the final `[WARN]`:

```
*** WARNING: Only ~0 GB free disk space detected on this drive.
*** Downloading Python/Miniconda and building your app can need several GB.
*** If setup fails partway through, freeing up disk space is a likely fix.
[WARN] REQ-025: low disk space detected (~0 GB free); continuing (warn-only).
```

The second line was reworded after this capture to say what takes the space (README REQ-007.20); the line as `run_setup.bat`
prints it now:

**Source:** source excerpt of `run_setup.bat`:

```
*** Downloading Python/Miniconda and building your app as a standalone EXE can need several GB.
```

**System directory guard** (of the four pre-flight guards -- path length, OneDrive, system folder and disk space -- the one that is a
hard stop and not a warning, exit code 1). The test copies the script under the Windows temp folder, which lies inside the Windows
folder, and starts it without the CI marker. The two `REQ-015` lines at the top are the git configuration entries that the run writes
before this guard fires:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346232` (`contract-uv` lane),
`tests/~stop_pause_evidence.txt` (the `sysdir` run, started without the CI marker):

```
Sat 12/12/2026  1:00:56.12 [INFO] REQ-015: Appending standard ignores to .gitignore.
Sat 12/12/2026  1:00:56.17 [INFO] REQ-015: Appending standard attributes to .gitattributes.
*** ERROR: This script is located inside a Windows system folder.
*** Placing it here does not "install" it. Windows restricts writes to this location
*** without administrator rights, and this bootstrapper needs to create files right
*** next to itself to work.
*** Please move this script (and your .py files) to a normal folder -- your Desktop
*** or Documents folder both work well -- then run it again from there.
Sat 12/12/2026  1:00:57.08 [ERROR] System-directory guard: script root is under a Windows system folder; aborting.
Press any key to continue . . .
```

The last line is `cmd.exe`'s own `pause` (README REQ-016.8): without it a double-click on a script in a system folder would close the
window before the message could be read. A run that carries the CI marker `HP_CI_LANE` or `HP_NONINTERACTIVE` has no such line. `self.stoppause.sysdir`
removes the marker.

**Workspace path invalid** (README REQ-003.4; a hard stop at the very top of the file, before the lock, the log or any write, so the
folder is left without a `dist` folder or a setup log). This is what a person sees who double-clicks the script on a network share:
`cmd.exe` cannot make a `\\server\share` folder its current folder. `self.stoppause.unc` starts the script through the runner's own
administrative share (`\\localhost\D$\...`) with the CI marker removed. The first four lines are the bootstrapper's UNC warning, the
quoted folder and `CMD does not support UNC paths as current directories.` are `cmd.exe`'s own words, and the `[ERROR]` line and the
`pause` are the bootstrapper's:

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346232` (`contract-uv` lane),
`tests/~stop_pause_evidence.txt` (the `unc` run, started without the CI marker):

```
*** WARNING: UNC/network paths detected (\\server\share).
*** This script may fail in this environment.
*** Recommended: Map the network path to a drive letter and re-run.
***
'\\localhost\D$\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_stoppause\unc\'
CMD does not support UNC paths as current directories.
[ERROR] Workspace path invalid: \\localhost\D$\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_stoppause\unc\
Press any key to continue . . .
```

**Path-length guard** (README REQ-003.5; a warning, not a stop -- the run goes on). A folder path of 200 characters or longer,
counting the closing backslash, prints the warning on the console and the same warning in the setup log. A GitHub-hosted runner has
no `LongPathsEnabled`, so a folder path past 260 characters cannot be entered at all; `self.longpath.near.below`, `.at` and `.over`
(`tests/selfapps_longpath_near.ps1`) therefore use folders of 199, 200 and 215 characters. The first is silent and the other two
print the warning. This is the `.at` run, the 200-character folder (a test setting skips the environment build, because the guard
comes before provider selection):

**Source:** REAL CI CAPTURE, run `48907863134`, job `150415346428` (`real` lane),
`tests/~longpath_near_at.boot.log` (first four lines):

```
Sat 12/12/2026  1:26:41.47 [INFO] REQ-015: Appending standard ignores to .gitignore.
Sat 12/12/2026  1:26:41.51 [INFO] REQ-015: Appending standard attributes to .gitattributes.
*** WARNING: Script path is 200 chars. Paths near 260 chars may cause cmd.exe failures.
Sat 12/12/2026  1:26:42.24 [WARN] Script path is 200 chars; paths near 260 chars may cause failures.
```

---

### Scenario 19: Concurrent-instance lock contention (REQ-024)

**What's tested:** `self.stub.lock_held_decline`/`self.stub.lock_stale_evict`
(`tests/selftest.ps1`, real lane, both real and passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

A user double-clicking the bootstrapper twice in quick succession (or genuinely running two
instances) hits an NTFS-atomic `mkdir`-based lock. If a second instance finds the lock genuinely
held by a live first instance:

```
***
*** Another instance of this setup appears to be running in this folder already.
*** If you are sure that is NOT the case (for example, a previous run crashed),
*** delete the "~bootstrap.lock" folder next to this script and run it again.
***
pid=<owning process id>
started=<owning process start time>
[WARN] REQ-024: setup already running (lock held, not stale); this instance is exiting.
```

exit code 1 -- the losing instance never touches the lock it doesn't own. If the lock directory
is instead STALE (left over from a crashed/killed prior run, older than the ~2 hour staleness
threshold), it's evicted automatically and the run proceeds normally with no user action needed:

```
[INFO] REQ-024: stale lock evicted (older than the staleness threshold); proceeding.
```

Staleness is deliberately age-based, not PID-liveness-based -- a dead process's PID can be
recycled by an unrelated program, so trusting PID liveness for automated eviction would be unsafe.

When the lock cannot be judged or cannot be taken, the run goes on without it and says so (source excerpt,
`[Extrapolated Branch]`):

```
[WARN] REQ-024: could not determine whether the existing lock is stale (indeterminate result); continuing without it.
[WARN] REQ-024: could not acquire lock after evicting stale lock; continuing without it.
```

---

## Part V: Remaining branches (dependency source precedence, write-back, and misc)

**Scope note:** this part collects everything from the plan's 5-pass checklist that didn't fit
naturally into Parts I-IV: dependency and Python-version source precedence, the two write-back
mechanisms (`runtime.txt`, PEP 723 headers), the optional execute-mode discovery flag, NI-VISA/
pandas per-package special-casing, the periodic conda maintenance timer, and the one REQ-014
branch (consent ACCEPT) that Part IV's Scenario 15 didn't cover (it only showed decline).

---

### Scenario 20: Git config merge (`.gitignore`/`.gitattributes`, REQ-015)

**What's tested:** `self.ux.gitignore.merge`/`.preserve`/`.idem`, `self.ux.gitattributes.merge`
(`tests/selfapps_ux_hardening.ps1`, `real` lane, all real and passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

On a fresh checkout with no `.gitignore`/`.gitattributes` at all, `:merge_git_config` (`run_setup.bat`)
idempotently appends a standard block to each, guarded by an `findstr` signature check
(`# Automated Python Bootstrapper Standard Ignores` / `...Attributes`) so a second run is a clean
no-op rather than a duplicate append:

```
[INFO] REQ-015: Appending standard ignores to .gitignore.
[INFO] REQ-015: Appending standard attributes to .gitattributes.
```

This is the first thing `run_setup.bat` prints to the console (`:merge_git_config` runs before the
environment-name/host-diagnostics block Scenario 2 covers, though several earlier steps -- the
UNC-path check among them -- are silent on an ordinary path; see Scenario 2 for the full list) --
the same real capture continues immediately with:

```
[INFO] Environment name: _envsmoke
[INFO] Host OS: Microsoft Windows [Version 10.0.26100.32995]
[INFO] Host PowerShell: 5.1.26100.32995
```

On the idempotent second run, BOTH `.gitignore`/`.gitattributes` lines above are absent entirely --
`findstr`'s signature check short-circuits straight past each `call :log` line
(`if not errorlevel 1 goto :mgc_gi_done` / `:mgc_ga_done`) before it can fire, so this step
contributes zero console output on a repeat run. `self.ux.gitignore.idem` confirms this by
counting the signature's occurrences in the file (`sigCount:1`, not by scanning for an absent log
line), which is why the idempotent case has no console excerpt of its own here.

The appended `.gitignore` block (verbatim from source):

```
# Automated Python Bootstrapper Standard Ignores
.*_env/
.venv/
.uv/
.cache/
.conda/
dist/
build/
*~
~*
```

and `.gitattributes`:

```
# Automated Python Bootstrapper Attributes
*.bat -text
*.cmd -text
*.exe binary
```

Real evidence confirms all three properties the tests assert: the signature is appended
(`self.ux.gitignore.merge`), any PRE-EXISTING content in the file (e.g. a user's own `node_modules/`
line) survives the merge untouched (`self.ux.gitignore.preserve`, `nodeModulesFound:true`), and
running the bootstrapper a second time does not duplicate the signature (`self.ux.gitignore.idem`,
`sigCount:1`). This runs unconditionally on every bootstrap invocation, independent of provider or
entry-file state -- it is one of the first things `run_setup.bat` does after the pre-flight guards.

An old `eol=crlf` rule in an existing `.gitattributes` is changed to `-text`; and a check that answers oddly is only
reported (source excerpt, `[Extrapolated Branch]`):

```
[INFO] REQ-015: Migrated stale *.bat/*.cmd eol=crlf rule to -text in .gitattributes.
[WARN] REQ-015: .gitattributes migration check produced an unexpected result (non-fatal, continuing).
```

---

### Scenario 21: Python-version precedence (REQ-004) and dependency-source precedence (`pyproject.toml`)

**What's tested:** `pyproject.precedence.detect`/`.writeback` (`tests/selfapps_pyproject_precedence.ps1`,
both real and passing) and `pyproject.dep.detect`/`.noproj` (same file). `pyproject.precedence.detect`
ran in the `conda-full` lane in this capture (the `real` lane's own copy of the row emits
`skip=true, reason=conda-not-installed-uv-first` since it happens to call `Get-CondaBatPath`, per
`docs/agent-interconnect.md`'s skip-pattern convention for this test file); `pyproject.dep.*` and
`.writeback` ran in `real`.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708094` (`conda-full`) for the version
tiers; run `50544885182`, job `155960747942` (`real`) for the dependency-source lines.

These are two genuinely SEPARATE precedence systems that happen to both read `pyproject.toml` and
are easy to conflate -- worth documenting distinctly.

**REQ-004 (Python VERSION precedence, three tiers)**: Tier 1 `runtime.txt` beats Tier 2
`pyproject.toml`'s `[project].requires-python` beats Tier 3 "let the selected provider pick latest,
then write `runtime.txt` back." These two NDJSON rows deliberately test two DIFFERENT things in two
DIFFERENT scratch directories with two DIFFERENT constraints, not one continuous flow -- worth
being precise about, since the test file's own comments explain why: `.detect` calls
`~detect_python.py` directly (no bootstrap, no environment ever created) against a tight
`requires-python = ">=3.10,<3.11"` (real source, `tests/selfapps_pyproject_precedence.ps1`):

```toml
[project]
requires-python = ">=3.10,<3.11"
```

to check Tier 2's parse/forward precision in isolation; `.writeback` runs the FULL bootstrapper
against a deliberately loose `requires-python = ">=3.9"` in a separate directory (real source, same
test file):

```toml
[project]
requires-python = ">=3.9"
```

("so conda picks a cached Python version and avoids a slow resolver round-trip for Python 3.10
packages," per the test's own comment) to check Tier 3's write-back end to end.

`.detect`'s real NDJSON output confirms Tier 2's parse/forward is exact: `output":"python>=3.10,<3.11"`.
`.writeback`'s real capture shows Tier 3 firing (since `runtime.txt` didn't pre-exist there either):

```
[INFO] runtime.txt written: python-3.14.6
```

(real capture; `pyproject.precedence.writeback`'s own NDJSON row confirms `runtimeVersion:
python-3.14.6` and `versionSatisfied:true` against ITS OWN, looser `>=3.9` constraint -- 3.14.6
satisfies `>=3.9` comfortably. It does NOT satisfy the OTHER test's `>=3.10,<3.11` constraint, but
that constraint was never used for this environment; the two tests are independent.) Malformed
`pyproject.toml` TOML degrades gracefully rather than aborting the whole precedence chain -- real
input source (`tests/selftest.ps1`, `self.pyproject.malformed`), a missing closing bracket on the
section header:

```toml
[project
name = "malformed-app"
```

produces this real capture:

```
*** [WARN] pyproject.toml could not be parsed as valid TOML; falling back to requirements.txt or pipreqs.
```

logged compactly too: `[WARN] pyproject.toml TOML parse error; falling back.` -- the bootstrap then
proceeds via Tier 3 (provider picks latest) exactly as if `pyproject.toml` had never existed.

**Dependency-SOURCE precedence (a different mechanism, REQ-005.1, unrelated to Python version)**: a
`pyproject.toml` with a real `[project].dependencies` array is one of the dependency lists the
bootstrapper reads, next to `requirements.txt` and a PEP 723 header. The lists are merged: on a first
run every package any of them names is installed, and the order PEP 723 header, then `pyproject.toml`,
then `requirements.txt` settles only a conflict, two lists giving one package different version specs
(`run_setup.bat`, `:dep_merge_inputs`; Scenario 48 shows the merge). This is decided independently of
the version-tier logic above and can fire even when `runtime.txt` already exists. Real input source of
the helper rows below (same test file):

```toml
[project]
name = "myapp"
dependencies = [
    "requests>=2.28",
    "colorama",
]
```

Real capture, from a folder whose `pyproject.toml` declares `dependencies = ["six"]`
(`tests/selfapps_runtime_modnotfound.ps1`):

```
*** [INFO] pyproject.toml [project].dependencies found
[INFO] pyproject.toml [project].dependencies detected
[INFO] DEP_SOURCE=pyproject
```

`~pyproj_deps.py` (`HP_PYPROJ_DEPS`) is the helper that extracts the array; real NDJSON detail from
`pyproject.dep.detect` shows it parsing a real two-line array (`"output":"requests>=2.28\r\ncolorama"`,
`exitCode:0`). When `pyproject.toml` has no `[project]` section at all, the helper exits 1 with no
output rather than a false match (`pyproject.dep.noproj`, `exitCode:1, outExists:false`) -- the
bootstrapper then falls through to `requirements.txt`/pipreqs as usual.

The dependency lists are merged now, so the `overrides requirements.txt` line in the capture above is from an older version.

**A `requirements.txt` saved by Windows PowerShell** (README REQ-005.17 to .22; CI rows `self.reqfile.*`,
`tests/selfapps_req_file.ps1`; the lines below are what the helper prints, not a CI capture). `pip freeze > requirements.txt`
in Windows PowerShell saves the file as UTF-16. Setup saves it again as UTF-8, before it reads any list:

```
[INFO] requirements.txt was saved as UTF-16, as Windows PowerShell does for: pip freeze > requirements.txt
[INFO] Setup saved it again as UTF-8, with the same lines, because its later steps cannot read UTF-16.
[INFO] To write it that way yourself: pip freeze | Out-File -Encoding ascii requirements.txt
```

**A `requirements.txt` saved as Windows ANSI** (README REQ-005.23 and .24; CI row `self.reqfile.ansi`). An editor that
saves in the Windows code page, with one letter outside plain English, writes a file the installer refuses:

```
[INFO] requirements.txt was saved in the Windows (ANSI) encoding, which the installer cannot read.
[INFO] Setup saved it again as UTF-8, with the same lines.
```

**Your file as it was is kept** (README REQ-005.25). Before setup changes `requirements.txt` in one of the ways in this
section, it saves a copy once, and never overwrites an earlier copy:

```
[INFO] Your file as it was is kept as requirements.original.txt.
```

A file that is neither UTF-8 nor text in the Windows encoding stays as it is:

```
[WARN] requirements.txt cannot be read: it is not text in UTF-8 or in the Windows encoding.
[WARN] Open it in Notepad, check the lines, and save it with File, Save As, Encoding: UTF-8.
```

When the file starts like UTF-16 and the rest is something else, it stays as it is:

```
[WARN] requirements.txt cannot be read: it starts like a UTF-16 file, but the rest is not UTF-16 text.
[WARN] Open it in Notepad, check the lines, and save it with File, Save As, Encoding: UTF-8.
```

**Python's own modules in `requirements.txt`**. With `pandas>=2.0`, `os` and `tkinter` in the file, one per line:

```
[INFO] These lines in requirements.txt name parts of Python itself, not packages: os (line 2), tkinter (line 3)
[INFO] There is nothing to install for them, and one such line can stop the install of all the other packages.
[INFO] Setup put a # in front of them, so they are skipped. You can delete these lines.
```

If the check itself cannot run, the file is used as it is:

```
[WARN] Could not check requirements.txt for a UTF-16 encoding and for names of Python's own modules, so it is used as it is.
```

**Two lines for one package** (README REQ-005.1.19 and .20; CI rows `self.depmerge.later.second_line` and
`.two_bounds`, `tests/selfapps_dep_merge_later.ps1`; the lines below are what the helper prints, not a CI capture). When one
list names a package twice, the lines are joined before anything reads them. With `requirements.txt` holding `six>=1.16.0`
and `six<1.17.0`:

```
[INFO] six has more than one line in requirements.txt; the file now holds one line: six>=1.16.0,<1.17.0
```

When one of the lines pins an exact version, the last such pin is used and the console says what is not used:

```
[WARN] six has more than one line in requirements.txt; the file now holds one line: six==1.16.0 (>=1.17.0 is not used, because an exact version is pinned)
```

A list in `pyproject.toml` or a PEP 723 header is not edited by this step, so the same line says `they are read as one line`.
A line continued with a backslash is read together with the lines it takes in, as pip reads it.

If the step itself fails, the run goes on and says so. A list joined before the failure stays joined and is named
above this line; the others are used as written:

```
[WARN] Could not join the repeated lines of a dependency list, so only one line of a package may be used.
```

**When a helper or a file cannot be written** the run goes on and says what it skipped (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`),
job `160250298498` (`conda-full` lane), `conda-full/tests/~selftest_softfail_evidence/`; a test made each helper fail):

```
Fri 12/25/2026 20:01:48.19 [WARN] Could not write ~detect_python.py; a Python version asked for in runtime.txt or pyproject.toml is not applied.
Fri 12/25/2026 20:02:48.18 [WARN] Could not write ~print_pyver.py; runtime.txt is not written for this run.
```

The environment record and name have the same kind of line (the first is from a real capture, job `160250298420`
(`real` lane), `real/tests/~pyvisa/~pyvisa_bootstrap.log`; the rest are source excerpts, `[Extrapolated Branch]`):

```
Fri 12/25/2026 20:24:08.84 [INFO] Env state written: ~env.state.json
```

```
[WARN] Env state write failed (rc=<code>).
[WARN] Env-state fast path: <python.exe> not found; falling back to full env rebuild.
[WARN] runtime.txt write failed (read-only filesystem?). Tier 3 remains active.
[WARN] Conda env name resolved to empty; defaulting to 'env'.
[WARN] REQ-004: env-name sanitization command produced no output; falling back to 'env' for safety.
```

---

### Scenario 22: PEP 723 dependency write-back (REQ-005.11) -- the fresh-install trigger

**What's tested:** `self.pep723.writeback.fresh`/`.skipflag` (`tests/selfapps_pep723_writeback.ps1`,
`real` lane, both real and passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

**Input, `app.py` (real source, `tests/selfapps_pep723_writeback.ps1`'s default `fresh` scenario --
no existing PEP 723 header, no `requirements.txt`):**

```python
import requests
print('hi')
```

After a genuinely fresh, fully-successful `HP_ENV_MODE=uv` dependency install (see Part I,
Scenario 3), `:pep723_writeback` promotes the resolved dependency set into the entry file's own
PEP 723 header via `uv add --script`, so the pin travels with the user's source file rather than
staying only in `requirements.txt`/the lock file. The three lines immediately before it are the
same real capture already shown in Scenario 3 (dependency install completing, the pip-freeze
snapshot, the environment-lock snapshot) -- `:pep723_writeback fresh` is called right at
`:lock_done`, immediately after the last of those three:

```
[INFO] UV_USED=1
[INFO] DEP_INSTALLED_CAPTURED=1
[INFO] Environment snapshot written: ~environment.lock.txt
[INFO] REQ-005.11: PEP 723 header write-back succeeded via uv add --script.
```

**Output, `app.py` (same file, now carrying the written-back header)** -- this test's own
assertions confirm the block markers, a `requires-python` line, and `requests` are all present, but
don't assert exact formatting beyond that; the precise shape shown is the same one Scenario 36
already establishes and cites in full (`docs/agent-lessons-learned.md`'s "`uv add --script` / PEP
723 empirical behavior" section) -- `[Extrapolated Branch]` for the exact layout:

```python
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "requests",
# ]
# ///

import requests
print('hi')
```

When there is nothing to write (a stdlib-only app, no third-party packages resolved), the
subroutine correctly no-ops rather than writing an empty/misleading header -- also a REAL capture:

```
[INFO] REQ-005.11: PEP 723 write-back skipped (no packages to write).
```

This is `HP_ENV_MODE=uv`-only (v1 scope, see `docs/agent-interconnect.md`) and best-effort -- it
does not block the run: any failure (malformed existing header not cleanly repairable, a file lock, non-UTF-8 source)
logs a `[WARN]` and the bootstrap continues unaffected; `HP_SKIP_PEP723_WRITEBACK=1` suppresses it
outright per REQ-019 (a genuine opt-OUT flag, not a gate). The warnfix-triggered SECOND write-back
call (after a successful repair round) is functionally identical and not separately captured here
-- same subroutine, same two possible outcomes, triggered from a different call site.

---

### Scenario 23: `HP_PVW_KNOWN_IDEMPOTENT` execute-mode discovery (REQ-005.13)

**What's tested:** `self.pvw_idempotent.discovery` (`tests/selfapps_pvw_idempotent.ps1`, `uv` lane,
real and passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708109` (`uv` lane).

This is an opt-in super-user flag (not part of the default happy path -- Part I never sets it):
when defined, `run_setup.bat` skips straight to actually RUNNING the entry file live via
`uvx autopep723 <entry>` for dependency discovery, before pipreqs or any static analysis even
starts. `:pvw_known_idempotent_run` is gated on an EARLY, silent entry-determination pass that
runs right after the Python provider is selected -- `run_setup.bat` determines the entry file
TWICE: once here, quietly, just to populate `HP_ENTRY` for this and a couple of other early-stage
checks, and once again much later, after the entire dependency-install phase, which is the pass
that actually announces itself on screen (the "Chosen entry: ..." moment Scenario 2 covers). So
this discovery run fires right after the provider line below, well BEFORE the entry is ever
announced on screen. Real capture, `self.pvw_idempotent.discovery`, including the entry script's
own live stdout passed straight through mid-run (real NDJSON detail confirms
`stdoutPassthroughFound:true, appRan:true` -- not captured or suppressed, the exact design point
`tools/pvw_known_idempotent.py` exists to preserve):

```
[BOOT] REQ-009: Selected Python provider: UV.
[INFO] REQ-005.13: HP_PVW_KNOWN_IDEMPOTENT set; running entry via uvx autopep723 for execute-mode discovery.
t2-idempotent-ok
[INFO] REQ-005.13: execute-mode discovery run succeeded (RAN:persisted).
```

(`t2-idempotent-ok` is this specific stub's own `print()` output -- see Scenario 36 for the exact
`app.py` source that produces it, and for the file-content side of this same real test.)

Whatever dependency the run needed (`requests`, in this real capture: `reqsHasRequests:true`) is
persisted back into the PEP 723 header via `uv add --script`, then re-extracted into
`requirements.txt` so the rest of the pipeline (pipreqs, Tier 1 autopep723 merge, the actual
install) sees it too. Deliberately ADDITIVE, not a replacement for pipreqs -- pipreqs and Tier 1's
own `autopep723 check` merge still run normally afterward to catch anything a single execution
path didn't happen to exercise. Only once that entire dependency-install phase finishes does the
bootstrapper reach the LATER, canonical entry announcement:

```
Chosen entry: app.py
[BOOT] REQ-002: Entry selected: app.py
```

---

### Scenario 24: NI-VISA detection and install outcome (REQ-008)

**What's tested:** `pyvisa.detect`/`.nivisa.branch`/`.nivisa.outcome`/`.nivisa.reason`/`.nivisa.disabled`
(`tests/selfapps_pyvisa.ps1`, `real`/`conda-full` lanes), the subfolder question (`self.nivisa.subfolder.*`,
`tests/selfapps_pyvisa_subfolder.ps1`) and a driver that is already installed (`self.nivisa.present.*`,
`tests/selfapps_visa_present.ps1`).

**Source:** REAL CI CAPTURE of the push run `51834370226` (commit `af8053b`, now part of `main`), job
`160250298420` (`real` lane), and source excerpts marked `[Extrapolated Branch]`.

When a `.py` file imports `pyvisa` or `visa`, the bootstrapper attempts a real NI-VISA driver install: it downloads NI's
online bootstrapper installer (NI-VISA 26.5) with curl, checks that it is a Windows program, and launches it under a time
limit (`real/tests/~pyvisa/~pyvisa_bootstrap.log`):

```
Fri 12/25/2026 20:23:47.89 [INFO] Detected pyvisa/visa import; NI-VISA install may be required.
Fri 12/25/2026 20:23:48.30 [VISA] download method: curl
Fri 12/25/2026 20:23:48.33 [VISA] installer file size: 9004840 bytes
Fri 12/25/2026 20:23:48.54 [VISA] installer PE check: PE_OK
Fri 12/25/2026 20:23:48.85 [INFO] Launching NI-VISA installer (timeout ceiling: 5400000 ms).
Fri 12/25/2026 20:23:58.24 [VISA] installer exit code: -125202
Fri 12/25/2026 20:23:58.28 [VISA] post-check waiting; retry 1/3 (installer_rc=-125202)
Fri 12/25/2026 20:24:03.39 [VISA] post-check waiting; retry 2/3 (installer_rc=-125202)
Fri 12/25/2026 20:24:08.47 [VISA] install_failed (post_check_timeout) installer_rc=-125202
Fri 12/25/2026 20:24:08.48 [WARN] The NI-VISA driver failed to install. The Python pyvisa package is installed anyway, but talking to real instruments needs the driver. The installer exit code is in ~setup.log. Setup continues.
```

An NI installer that cannot run unattended is a known result on a hosted runner. A failed NI-VISA install is never a
bootstrap failure: it is logged and shown, and the user's program still builds and runs.

Two more outcomes can follow the exit code line. NI's -125071 prints a `[WARN]` to restart Windows (and logs
`[VISA] install_pending_restart installer_rc=-125071` when the registry value is not there yet), and -126300 logs
`[VISA] install_failed (restart_then_rerun) installer_rc=-126300` with a `[WARN]` to restart Windows and run
`run_setup.bat` again. Console and setup log text of those two outcomes, as `run_setup.bat` writes it (source excerpt,
`[Extrapolated Branch]`; each `[WARN]` is one line on the console):

```
[WARN] The NI-VISA installer asks for a Windows restart before the driver is ready. Restart Windows before you talk to real instruments. Setup continues.
[WARN] The NI-VISA driver failed to install: only NI Package Manager was installed. Restart Windows, then run run_setup.bat again to finish the driver. The Python pyvisa package is installed anyway, but talking to real instruments needs the driver. Setup continues.
```

The other ways the step can end (source excerpt, `[Extrapolated Branch]`): the driver is already installed, the install
works, the installer cannot be downloaded, or the helper that looks for the imports cannot be written.

```
[VISA] present
[VISA] install_success
[VISA] install_failed (download)
[WARN] The NI-VISA driver could not be downloaded, so it was not installed. The Python pyvisa package is installed anyway, but talking to real instruments needs the driver. Setup continues.
[WARN] Could not write ~detect_visa.py; the NI-VISA check is skipped, so a program that needs NI-VISA may not find it.
[VISA] skipped (detector_unavailable)
```

**When only a file in a subfolder imports it** (for example an old tool nobody runs), the bootstrapper asks first and
waits 30 seconds, then takes no for an answer. The answer was no in this capture
(`real/tests/~selftest_pyvisa_sub_declined/~pyvisa_sub_declined.log`):

```
Fri 12/25/2026 20:25:04.40 [INFO] Detected pyvisa/visa import only in a subfolder; the NI-VISA install needs your OK.
*** The NI-VISA driver looks needed only by a file in a subfolder: archive\old_tool.py ***
*** Installing it can take 30 to 45 minutes, and the program you are setting up may not use it. ***
*** The Python pyvisa package is installed either way. ***
Fri 12/25/2026 20:25:04.45 [VISA] skipped (subfolder_only)
```

The question line itself (source excerpt, `[Extrapolated Branch]`, since a test answers it for the run):

```
Install the NI-VISA driver now? [Y/N, defaults to N after 30s]
```

A yes prints this line and goes on with the install above (REAL CI CAPTURE, `real` lane,
`real/tests/~selftest_pyvisa_sub_accepted/~pyvisa_sub_accepted.log`):

```
Fri 12/25/2026 20:27:08.58 [INFO] NI-VISA install for a subfolder-only import: accepted.
```

**When the install step is switched off** by a test setting, or no file imports `pyvisa` (REAL CI CAPTURE, job
`160250298420` (`real` lane), `real/tests/~selftest_pyvisa_sub_topfolder/~pyvisa_sub_topfolder.log`, and job
`160250298498` (`conda-full` lane), `conda-full/tests/~selftest_workdir_optbuild/~workdir_optbuild_a.log`):

```
Fri 12/25/2026 20:25:29.40 [VISA] skipped (disabled)
Fri 12/25/2026 19:47:11.84 [INFO] No pyvisa/visa imports detected.
Fri 12/25/2026 19:47:11.85 [VISA] skipped (not_required)
```

When the EXE check run of a program fails with `Could not locate a VISA implementation` (pyvisa is installed
but no VISA driver is), the repair step treats it as a missing NI-VISA driver and runs the driver step once,
unless it already ran in this run. The three outcomes, and the closing note, which follows only the first:

```
[VISA] repair: the program could not locate a VISA implementation, so the NI-VISA driver step runs now
[VISA] repair: the program could not locate a VISA implementation; the NI-VISA step already ran in this run, so it is not run again
[VISA] repair: the program could not locate a VISA implementation; the answer to the subfolder question stands
[INFO] The NI-VISA driver step ran because your program could not find a VISA implementation. Run run_setup.bat again to start your program with the driver.
```

A program that asks PyVISA for its simulator (README REQ-008.24 to REQ-008.27), for example
`pyvisa.ResourceManager("bench.yaml@sim")`, names the package `pyvisa-sim` only in that text. Before, the scan for imports missed it
and the check run of the EXE failed, so the program worked only after a yes to a question that counts no answer in 30 seconds as no:

```
ValueError: Wrapper not found: No package named pyvisa_sim
[WARN] Your program needed the module pyvisa_sim while it was running, and that module is not installed.
```

Now the package is installed with the others, and the first EXE holds it. The first two lines appear in the run that adds the package,
the third one whenever the EXE is built (`tests/selfapps_visa_sim.ps1`, uv lane):

```
[INFO] Your program asks for the PyVISA simulator (@sim), so setup adds pyvisa-sim to requirements.txt and installs it.
[INFO] To run your program with a Python of your own, install it there first: python -m pip install pyvisa pyvisa-sim
[INFO] The PyVISA simulator goes into the standalone EXE with these PyInstaller options: --hidden-import=pyvisa_sim --collect-data=pyvisa_sim
```

---

### Scenario 25: pandas/openpyxl heuristic dependency augmentation (REQ-005.8)

**What's tested:** `pandas_excel.translate`/`.conda.install`/`.conda.install.req006`/`.runtime`,
`self.pandas.openpyxl.install`/`.import` (`tests/selfapps_pandas_excel.ps1`, `conda-full` lane, all
real and passing) -- plus a genuinely SEPARATE test that happens to exercise the same heuristic in
a different scratch directory, `self.exe.warnfix.real` (`tests/selfapps_warnfix.ps1`'s `real`
scenario, `conda-full` lane, also real and passing, `desc: "Heuristic pre-installed openpyxl via
pandas heuristic; EXE succeeded"`).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708094` (`conda-full` lane).

**Input, `app.py` and `requirements.txt` (real source, `tests/selfapps_pandas_excel.ps1`):**

```python
import pandas as pd

df = pd.DataFrame({"a": [1, 2]})
df.to_excel("out.xlsx")
```

```
pandas
```

`~prep_requirements.py` (`HP_PREP_REQUIREMENTS`) applies a small set of heuristic rules that inject
a commonly-needed-but-undeclared package when its "parent" package is present -- pandas's
`pd.read_excel()`/`to_excel()` need `openpyxl`/`xlsxwriter`, but pipreqs' static analysis has no
way to see that a lazily-imported optional engine is actually required at runtime. Real capture
from `tests/~pandas_excel/`'s own scratch directory:

```
[HEURISTIC] pandas->xlsxwriter
```

The console line is deliberately a compact tag -- the two package names themselves are appended to
the conda install spec list, then genuinely resolved by conda's own solver a few lines later in the
same run. That solve output reaches `~setup.log` only, never the console (the `conda install` call
this heuristic feeds is redirected via `>> "%LOG%"`, matching this doc's "Console vs. `~setup.log`"
convention noted at the top):

```
openpyxl conda-forge/win-64::openpyxl-3.1.5-py314hccc76fc_3
xlsxwriter conda-forge/noarch::xlsxwriter-3.2.9-pyhd8ed1ab_0
```

Both package names are recorded in `~pandas_excel`'s own `requirements.txt`/`~reqs_conda.txt`/
`~reqs_pip.txt` (dependency-source files, not installation targets); conda is what actually
installs them into the selected environment, per the solver output quoted above. The claim that
`openpyxl` ends up genuinely bundled and importable in a frozen EXE is confirmed by the SIBLING
`self.exe.warnfix.real` test's OWN independent scratch directory (`tests/~selftest_warnfix_real/`,
a different app that also exercises the pandas heuristic, per its own NDJSON `desc` text quoted
above) rather than by `~pandas_excel`'s own PyInstaller warn-file -- its EXE's PyInstaller warn
file shows only expected, harmless optional-dependency lines for the bundled `openpyxl`: `missing
module named PIL - imported by openpyxl.drawing.image (optional)`, not a real gap. This is
`HP_ENV_MODE=conda`-lane-only coverage per this test file's own CI wiring (see
`docs/agent-interconnect.md`'s
"selfapps_pandas_excel.ps1" note) -- the SAME heuristic logic also runs for uv/venv/embed/system
providers via `requirements.txt` write-back (CLAUDE.md's own "Deep research pass" Closed Backlog
entry on this exact fix), just not captured here since this test is conda-only by design.

That claim is directly confirmed by `self.exe.warnfix.real`'s own real bootstrap console capture from
the SAME CI run (`tests/~selftest_warnfix_real/~warnfix_real_bootstrap.log`) -- a full `run_setup.bat`
run whose `requirements.txt` declares only `pandas` (triggering the identical heuristic rule shown
above), while the app's own source imports `openpyxl` directly and writes `out.xlsx` via
`openpyxl.Workbook()` rather than through pandas -- deliberately isolating the heuristic-provisioned
package as the only thing under test. This run reaches an actual build and EXE smoke test:

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] PyInstaller produced dist\_selftest_warnfix_real.exe
[INFO] EXE smokerun: testing dist\_selftest_warnfix_real.exe
wrote out.xlsx
[INFO] EXE smokerun: exited 0 (ok)
[STATUS] Run Status: SUCCESS (Exit Code: 0)
```

`wrote out.xlsx` is the app's own `print()` output, reached only after `openpyxl.Workbook().save()`
succeeds inside the frozen EXE -- direct, unambiguous proof the heuristic-installed `openpyxl` was
genuinely bundled and usable at runtime, not just resolved by conda's solver. This same real run
separately hit unrelated warnfix repair failures (`multiprocessing`, `pyimod02_importers`, `vms_lib`,
`java`, `win32pdh` -- none are real installable packages, a PyInstaller warn-scan false-positive class
distinct from this heuristic) and a declined REQ-009 cascade prompt; neither affected the pandas/
openpyxl outcome, since `openpyxl` was already correctly provisioned by the heuristic before the
build ever started.

---

### Scenario 26: Conda base periodic update

**What's tested:** `self.conda.base.update`, `.skip`, `.failed` and `.crashed`
(`tests/selfapps_conda_update.ps1`, `contract-uv` lane). The real update block and the real message printer are cut out
of `run_setup.bat` and run against a stub `conda.bat`, so the update is checked without changing a real conda
installation. The message text of the skipped-after-first-install line also appears in real CI runs.

**Source (skipped branch):** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane,
appears identically across every fresh scratch-dir bootstrap in the run).

`:conda_base_update` runs `conda update -n base` on a timer (30-day threshold, seeded from
`~conda.lastupdate` on first install) whenever `HP_ENV_MODE=conda`. On a genuinely first-ever
install (the common case in a fresh CI scratch dir, and for most real first-time users), it
correctly skips rather than updating a base that was just installed moments ago:

```
[INFO] Conda base update: skipped (first install).
```

The two other real-world branches print these lines. The far more common case for a REPEAT run within
the 30-day window -- most real projects, re-bootstrapped many times during ordinary development -- is a second kind of
skip, one that genuinely checks `~conda.lastupdate`'s timestamp rather than assuming a fresh install:

```
[INFO] Conda base update: skipped (last update less than 30 days ago).
```

Once that timestamp is more than 30 days old, or when there is no record at all (an installation from before the
record existed), `:cbu_run` fires for real:

```
[INFO] Conda base update: running (30 days or more since the last update, or no record).
[INFO] Conda base update complete.
```

Between those two lines, `conda update -n base --all --override-channels -c conda-forge -y` runs
with its output redirected straight to `~setup.log` (`>> "%LOG%" 2>&1`) -- conda's own real
update-solve output (package list, versions, download progress) never reaches the console, matching
this doc's "Console vs. `~setup.log`" convention. If the update itself fails (a nonzero exit from
that command, a crash included), the second line is this instead -- the bootstrap is never blocked by a failed base
update either way:

```
[WARN] Conda base update failed; continuing.
```

The update-firing branch only fires for a long-lived, repeatedly-reused project folder well past its
30-day mark.

---

### Scenario 27: REQ-014 system-Python consent -- ACCEPT

**What's tested:** `self.ux.system.gate.accept` (`tests/selfapps_ux_hardening.ps1`, `real` lane,
real and passing). Part IV's Scenario 15 already showed the DECLINE branch of this same gate (as
the terminal step of a full provider-cascade exhaustion); this scenario completes the pair.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

When every other REQ-009 provider tier has failed or been declined, the system-Python tier is
still reached by any default, no-flag run -- it is gated solely by the REQ-014 consent prompt,
never by an env-var the user would need to set. The prompt text itself (`:system_python_consent_gate`,
`run_setup.bat`) is echoed unconditionally, even on CI's auto-decline path, so it is exact, literal
source text, not a reconstruction:

```
*** WARNING: System Python Execution ***
*** Using global system Python may pollute shared packages. ***

Proceed with System Python? (Global pollution risk) [y/n]: y to accept, n to decline.
```

On ACCEPT, the bootstrapper proceeds to use whatever Python is already on the machine, unmanaged
and unisolated:

```
[INFO] REQ-014: System Python consent: user accepted.
[INFO] System fallback using C:\hostedtoolcache\windows\Python\3.12.10\x64\python.exe
[BOOT] REQ-009: Selected Python provider: System Python (degraded).
```

Pressing Enter with no answer declines (source excerpt of `:system_python_consent_gate`, row
`self.ux.system.gate.empty`):

```
[INFO] REQ-014: System Python consent: empty input; declining.
```

`~bootstrap.status.json` still reports `state` as the degraded-but-successful `degraded_env` value
(real NDJSON detail: `"state":"degraded_env","exitCode":0`) -- accepting this tier is a genuine,
if suboptimal, path to a working run, not a failure. This is the ONLY REQ-009 tier gated by an
explicit human consent prompt rather than an automatic fallback, precisely because it is the one
tier that touches the user's real, shared Python environment instead of a private/disposable one.

---

## Part VI: Additional branches found in a full-file sweep

**Scope note:** after the original 5-pass plan completed, a systematic label-by-label sweep of
every one of `run_setup.bat`'s 164 `:label`s (cross-checked against everything already written in
every other Part of this file) turned up four genuine, user-observable gaps -- three straightforward
missing scenarios, and one previously-undocumented, real bug in the bootstrapper's own error messaging,
found via real CI evidence and confirmed against source before being written up. Everything else
checked in the sweep (roughly 150 of the 164 labels) was either already covered, internal
control-flow plumbing with no independently observable behavior of its own (e.g. `:pfb_runapp`,
`:mgc_gi_done`), or a narrow edge case not worth a dedicated scenario (e.g. `:cascade_consent_no_
choice_exe`, reached only on a Windows image stripped of `choice.exe`).

- [Scenario 28: Interactive entry picker -- multiple `.py` files, no clear winner (REQ-002)](#scenario-28-interactive-entry-picker----multiple-py-files-no-clear-winner-req-002)
- [Scenario 29: Pre-flight syntax-error rejection (REQ-021), and a real bug it exposed](#scenario-29-pre-flight-syntax-error-rejection-req-021-and-a-real-bug-it-exposed)
- [Scenario 30: REQ-007 system-Python build consent, and the resulting no-EXE interpreter path](#scenario-30-req-007-system-python-build-consent-and-the-resulting-no-exe-interpreter-path)
- [Scenario 31: EXE smoke-run diagnostic hints (companion to Scenario 16)](#scenario-31-exe-smoke-run-diagnostic-hints-companion-to-scenario-16)

---

### Scenario 28: Interactive entry picker -- multiple `.py` files, no clear winner (REQ-002)

**What's tested:** `self.entry.picker` (`tests/selfapps_entry_picker.ps1`, `conda-full` lane, real,
passing).

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708094` (`conda-full` lane).

Part I's happy path covers the common single-`.py`-file case; this covers REQ-002's OTHER real
end-user scenario: a folder with several `.py` files where none is named `main.py`/`app.py`/
`run.py`/`cli.py` and none has a substantive `if __name__ == "__main__":` block (`:determine_entry`'s
own priority ladder, in `tools/find_entry.py`, exhausts every tier and falls back to
`find_entry.py`'s own `AMBIGUOUS_RC` (3) alphabetical pick). Only THEN does `:pick_entry_interactive`
show a real, timed menu:

```
Multiple Python files detected -- no clear entry point, so please choose one to run:
  [1] a_app.py
  [2] b_app.py

  Tip: to skip this question next time, do any one of these:
    1. Drag a .py file onto run_setup.bat -- drop it on the batch file icon to run
       that file directly. It must be in this same folder.
    2. Rename your main script to one of: main.py, app.py, run.py, or cli.py.
    3. Give exactly one script an  if __name__ == "__main__":  block.
  If you do nothing, the alphabetically-first file is used: a_app.py

Type a number 1-2, or wait 30s for the default [1]:
```

(the real capture's own timeout is shrunk to 2s via `HP_TEST_FORCE_PICKER`, the same CI-determinism
technique already used for the timed cascade prompt in Scenario 5/21 -- the default, real-user
window is 30 seconds, per `HP_PICK_T` in source, shown above as written). A real, non-interactive
CI run also can't feed `choice.exe` an actual keystroke, so the captured log shows one extra,
CI-only artifact line right after the prompt (`ERROR: The file is either empty or does not contain
the valid choices.`) before falling through to the timeout default -- a real interactive user typing
a number, or simply waiting, never sees that line.

The line before the prompt was reworded after that capture. It now reads (source excerpt):
`If you do nothing, the default file is used: a_app.py`. The default is chosen this way. A test module
(`test_X.py` or `X_test.py` that imports `unittest` or `pytest`) is passed over while another file remains.
If more than one of the files left has a `__main__` block, only those are candidates. Then a candidate that
a file outside the test modules imports is passed over as a helper, unless that leaves none. The default is the
alphabetically first one that remains (`self.entry.picker.helper`: the list shows
`[1] a_helper.py` and `[2] b_app.py`, and the line reads `If you do nothing, the default file is used: b_app.py`).
The list itself still shows the files that were passed over. Either way, the resolution is logged:

```
[INFO] REQ-002: Picker entry selected: a_app.py
```

If MORE than 9 candidate files exist, the picker's own numbered menu is skipped entirely (no menu
can address more than the `123456789` `choice /C` charset) and the alphabetical pick is kept, logged
as `[INFO] REQ-002: <N> candidates exceed picker limit; keeping <file> (alphabetical).`. The same
three-item Tip list shown above (drag-and-drop, a preferred filename, or a `__main__` block) still
prints right after that log line -- worded "to avoid the alphabetical fallback next time" here,
since no question was actually asked to skip -- because it's exactly the guidance a user who just
hit a >9-file folder needs most to avoid landing here again; this used to be silently skipped along
with the rest of the menu, fixed in the same pass that wrote this scenario. `[Extrapolated Branch]`
for the exact console text, cited from `:pick_entry_interactive` -- the branch itself is now
covered by `self.entry.picker.overflow` (`tests/selfapps_entry_picker.ps1`, `conda-full` lane,
registered in `docs/agent-ndjson.md`), which stages 10 candidate files and asserts the overflow log
line, the Tip guidance, and the alphabetical default all fire correctly; that test only dumps a
full console log to CI on failure, so the exact text below is still not an independently captured
console dump.

**The other ends of the entry choice.** More than nine candidates print the tip below instead of a menu (source excerpt,
`[Extrapolated Branch]`):

```
  Tip: to avoid the alphabetical fallback next time, do any one of these:
```

A folder with no start file (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298498` (`conda-full` lane),
`conda-full/tests/~selftest_die_emit_determine_entry/~die_emit_determine_entry_bootstrap.log`; a test made the helper
fail):

```
Fri 12/25/2026 20:00:06.35 [ERROR] Could not determine entry point
Fri 12/25/2026 20:00:06.46 [INFO] No entry script detected; skipping PyInstaller packaging.
```

Two rarer lines of the same step (source excerpt, `[Extrapolated Branch]`):

```
[ERROR] find_entry helper syntax error
[WARN] pushd skipped, chooser root missing: <folder>
```

---

### Scenario 29: Pre-flight syntax-error rejection (REQ-021), and a real bug it exposed

**What's tested:** `self.preflight.syntax` (`tests/selfapps_preflight.ps1`, `real` lane, real,
passing) for the ordinary case -- its `$pass` gate enforces the REQ-021 message firing, the real
`SyntaxError` detail appearing, `state: error`, and no PyInstaller-build-crash text; "no EXE was
produced" is separately computed and recorded (`noExe` in the row's own `details`, confirmed
`true` in the real capture below) but is NOT itself part of the pass/fail gate. A SEPARATE,
unrelated real capture (`self.embed.fallback.decline`, `tests/selfapps_ux_hardening.ps1`)
accidentally also reaches this code path under total provider exhaustion, which is what exposed
the bug documented below.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane).

**The ordinary case**: before ever attempting a doomed PyInstaller build, `:preflight_compile`
compiles the entry file in memory with the SAME parser the interpreter itself uses (the emitted
`~preflight_check.py`, zero false positives; before Item 83 this was `py_compile`, which wrote a
`.pyc`), reporting a genuine `SyntaxError` clearly and stopping before the build:

```
*** [ERROR] REQ-021: Your Python program has a syntax error and cannot run. ***
*** File: "app.py" ***
```

followed by the real Python compiler's own traceback (captured to `~preflight.err.txt`, echoed to
both console and log) and a closing `*** Fix the syntax error shown above, then run this batch
again. ***`. (Since the capture, Item 94a added one line right after the heading, from source and not
part of the capture: `*** The mistake is in your own program. It is not a problem with installing
dependencies or with building the EXE. ***`.) `~bootstrap.status.json` correctly reads `state: error`; the dependency install and
environment creation that ran BEFORE this check are left intact (nothing is torn down), so a fixed
file on the next run reuses them.

**Python 2 code** (README REQ-021.16, the lines `tools/syntax_age.py` prints for `print "hello"`). They follow the
`Fix the syntax error shown above` line; the panel above them is unchanged. Before, the panel was all the user saw:

```
*** Fix the syntax error shown above, then run this batch again. ***
*** HINT: this looks like Python 2 code, and run_setup.bat runs programs with Python 3. ***
*** Look for a version of the program for Python 3. ***
*** You can change a small program yourself: print "hello" is print("hello") in Python 3. ***
```

**Code for a newer Python than this run uses** (README REQ-021.15, for a `match` statement in a folder whose `runtime.txt`
says `python-3.9`). It stands in place of the whole panel, which used to say that the program has a syntax error:

```
*** [ERROR] REQ-021: Your program needs Python 3.10 or newer, and this run uses Python 3.9. ***
*** File: "app.py", line 2 has a match statement, which came with Python 3.10. ***
*** That is not a mistake in your program. This Python is too old to read it. ***
*** Put python-3.10 in the file runtime.txt in the folder of your program, as its only line, and run this batch again. ***
```

It comes before any package is installed (README REQ-021.17), and the run then asks the question shown in Scenario 31 under
"The question about another Python".

Two lines that beginners paste get a hint after Python's own words (README REQ-021.18 and REQ-021.19,
`tools/syntax_hint.py`), and the program is never changed for you. REAL CI CAPTURE, run `52178856663`,
`real` lane (the date and time in front of the one log line are left out):

```
*** [ERROR] REQ-021: Your Python program has a syntax error and cannot run. ***
*** The mistake is in your own program. It is not a problem with installing dependencies or with building the EXE. ***
*** File: "scores.py" ***
[ERROR] REQ-021: entry failed the syntax check: scores.py
  File "scores.py", line 1
    !pip install colorama
    ^
SyntaxError: invalid syntax

*** HINT: line 1 is a command for a notebook or a command window, not Python code. ***
*** It is not needed here: run_setup.bat installs the packages that your program imports. ***
*** Delete line 1, or change it to this: ***
# !pip install colorama
*** Do the same with any other line like it. If a package is missing after that, write its name ***
*** as it stands in that line into a file named requirements.txt, one name per line. ***

*** Fix the syntax error shown above, then run this batch again. ***
```

```
*** [ERROR] REQ-021: Your Python program has a syntax error and cannot run. ***
*** The mistake is in your own program. It is not a problem with installing dependencies or with building the EXE. ***
*** File: "scores.py" ***
[ERROR] REQ-021: entry failed the syntax check: scores.py
  File "scores.py", line 5
    folder = "C:\Users\Public"
             ^^^^^^^^^^^^^^^^^
SyntaxError: (unicode error) 'unicodeescape' codec can't decode bytes in position 2-3: truncated \UXXXXXXXX escape

*** HINT: the text in quotes at line 5 has a \ in it, as Windows paths do. Python reads a \ ***
*** there as the start of a special character, such as \n for a new line, and it cannot read this one. ***
*** Put the letter r in front of the opening quote. Line 5 is then: ***
folder = r"C:\Users\Public"
*** Do the same with any other line like it. ***

*** Fix the syntax error shown above, then run this batch again. ***
```

A `pip install` command that a `\` carries over more than one line is named as lines (from source, not a Windows capture):

```
*** HINT: lines 1 to 2 are a command for a notebook or a command window, not Python code. ***
*** It is not needed here: run_setup.bat installs the packages that your program imports. ***
*** Delete lines 1 to 2, or change them to this one line: ***
# !pip install pandas matplotlib
*** Do the same with any other line like it. If a package is missing after that, write its name ***
*** as it stands in that line into a file named requirements.txt, one name per line. ***
```

A command that is indented, or that stands where an `if` or `def` needs an indented line, is shown as `pass  # ...`, so
that the block is not left empty. A path line that is not plain ASCII, or that still fails with the `r`, is explained
with an example instead.

A file saved by Notepad as ANSI or Unicode is reported differently (README REQ-021.7, from source, not a Windows capture):

```
*** [ERROR] REQ-021: Your Python program file is not saved as UTF-8, so Python cannot read it. ***
*** File: "moyenne.py", line 2. Notepad often saves as ANSI or Unicode, which is not UTF-8. ***
*** The mistake is in how the file was saved, not in installing dependencies or building the EXE. ***
*** To fix it in Notepad: File, Save As, set Encoding to UTF-8, Save, then run this batch again. ***
```

**A real bug, found via this exact sweep, confirmed against a real, unrelated capture (not
fabricated for this scenario), and fixed.** The capture below is historical, from before the fix,
kept unedited as a real, timestamped log. `:preflight_compile` used to invoke `"%HP_PY%" -m
py_compile "%HP_ENTRY%"` with no check that `HP_PY` was actually a valid, non-empty interpreter
path first. On TOTAL REQ-009 provider-tier exhaustion (every tier fails or is declined),
`:after_env_mode_selection`'s own `HP_PY`-resolved guard
(`call :die "[ERROR] Active Python interpreter not resolved."`) does NOT actually halt the
pipeline -- per this repo's own long-documented `:die` semantics, `exit /b` inside `:die` only
returns from `:die`'s own call frame, so execution fell through and continued for another ~15 log
lines with an EMPTY `HP_PY`, all the way to `:preflight_compile`. There, `"" -m py_compile
"app.py"` was not a Python invocation at all -- it was cmd.exe trying to execute a program
literally named `""`, which produces a CMD.EXE ERROR, not a Python traceback. Because
`:preflight_compile` treated ANY nonzero exit as "syntax error," it reported this as if the user's
own code were broken. Real capture, from a test that deliberately force-fails uv (offline), conda,
the embed tier, and venv, and declines the REQ-014 system-Python prompt
(`tests/~selftest_embed_decline/`'s own sub-bootstrap):

```
[ERROR] Active Python interpreter not resolved.
Interpreter:
[WARN] Interpreter smoke test failed (continuing).
```

**`[Extrapolated Branch]`** for what happens between those lines and the misleading block below --
traced from source, not an independently preserved capture. `run_setup.bat` genuinely keeps
executing -- pipreqs's own install attempt, the dependency-install step, and the pyvisa detection
check are none of them gated on `HP_NO_INTERPRETER` (confirmed by reading each call site directly;
that flag was only ever checked by the fix's own new `:preflight_compile` guard), so each one
genuinely runs against the empty `HP_PY` before the entry is finally selected and preflight fires.
Their own exact console text from this specific historical run was not separately preserved
alongside the two blocks quoted here (only the excerpts a maintainer captured while diagnosing the
bug at the time
survived) -- each would have produced its own `cmd.exe`-level "not recognized" error or install
failure, the same general shape as the two blocks already shown, rather than silently vanishing.

```
*** [ERROR] REQ-021: Your Python program has a syntax error and cannot run. ***
*** File: "app.py" ***
'""' is not recognized as an internal or external command,
operable program or batch file.

*** Fix the syntax error shown above, then run this batch again. ***
```

That last block was genuinely misleading: `app.py` may have had no syntax problem whatsoever -- the
real cause, printed several screens earlier, was that no Python interpreter was ever found. A real
user was realistically reachable here for genuine (not test-only) reasons: README's own REQ-009
table already notes that falling through three-plus provider tiers in one run is "almost always one
shared root cause" (no internet, a full disk, or a locked-down managed image), and a user hitting
exactly that plus declining the REQ-014 system-Python consent prompt would reach this identical
path. The status FILE was never affected (`state: error` was always written correctly, since
`:die`'s own state-set already happened before the fall-through) -- only the human-readable console
narrative misdirected a user who read just the last error rather than scrolling back.

**Fixed**: `:after_env_mode_selection`'s guard now also sets `HP_NO_INTERPRETER=1` before calling
`:die` (the call-frame-only-return fall-through itself is left as-is -- a deeper refactor of that
mechanism was judged out of scope for this fix). `:preflight_compile` checks this flag first and,
if set, reports the real cause instead of running `py_compile` against an empty interpreter path:

```
*** [ERROR] No Python interpreter is available; your program was not run and no EXE was built. ***
*** This is not a syntax error -- the Python interpreter itself could not be used. ***
*** Either every automatic Python-acquisition method -- uv, conda, a fresh download, ***
*** or a local virtual environment -- failed, usually from no internet connection, a ***
*** full disk, or a locked-down managed machine image -- or a PVW_PYTHON_EXE override ***
*** points at a path that does not run. Scroll up in this window for the specific reason. ***
```

(The message text was later reworded during implementation to avoid a literal `(...)` pair split
across two `echo` lines inside the same parenthesized `if` block -- cmd.exe's block parser counts
parens in echo text too, so a `(` on one line and its `)` on the next silently mis-closed the
block and broke every CI lane reaching this branch in the same run. See
`docs/agent-lessons-learned.md`'s batch-syntax-quirks section for the full trace.)

This also skips the doomed PyInstaller build attempt entirely (`:run_entry_smoke`'s existing
`HP_PREFLIGHT_FAILED` check already short-circuits the build, unchanged by this fix), not just the
misleading message.

**Since CLAUDE.md Item 46 the run ends right there.** The fix above still let the run go on with an
empty interpreter (pipreqs, the dependency install, the entry choice), and a run with no interpreter
could ask for a key press three times before it ended. With no interpreter, the run now goes to one
stop: the explanation, then the error line, then one key press. Nothing else runs. `[Extrapolated
Branch]`, from source (the earlier errors on the way there are logged once each, without a pause):

```
*** [ERROR] No Python interpreter is available; your program was not run and no EXE was built. ***
*** This is not a syntax error -- the Python interpreter itself could not be used. ***
*** Either every automatic Python-acquisition method -- uv, conda, a fresh download, ***
*** or a local virtual environment -- failed, usually from no internet connection, a ***
*** full disk, or a locked-down managed machine image -- or a PVW_PYTHON_EXE override ***
*** points at a path that does not run. Scroll up in this window for the specific reason. ***
[ERROR] Active Python interpreter not resolved.
Press any key to continue . . .
```

The check itself can also fail to run or to decide; then the run goes on and says so. Its error line for a failing file
and the line for a run with no interpreter are (source excerpt, `[Extrapolated Branch]`):

```
[ERROR] REQ-021: entry failed the syntax check: <entry file>
[ERROR] REQ-021: preflight skipped, no Python interpreter resolved: <entry file>
[WARN] REQ-021: syntax pre-check helper could not be written; continuing without it.
[WARN] REQ-021: syntax pre-check could not decide, exit code <code>; continuing without it.
[WARN] REQ-021: the find_entry syntax check could not run, exit code <code>; continuing without it.
```

---

### Scenario 30: REQ-007 system-Python build consent, and the resulting no-EXE interpreter path

**What's tested:** `self.sysbuild.decline` (`tests/selfapps_sysbuild.ps1`, `real` lane, real,
passing) -- its `$pass` gate enforces that the REQ-007 prompt text appears, the decline is
logged, packaging is skipped with a logged reason, and no EXE exists afterward. The REQ-014
"use system Python at all" accept step that gets this test INTO system-Python mode in the first
place is the same mechanism Scenario 27's own `self.ux.system.gate.accept` test covers
independently, not re-asserted here. The interpreter-smoke success/status lines quoted below
(`Entry smoke exit=0`, `[STATUS] Run Status: SUCCESS`) are genuinely present in this same real
captured log but are NOT part of this test's own `$pass` gate -- shown here as observed fact from
the real capture, not as something this specific test independently verifies.

**Source:** REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane),
`tests/~selftest_sysbuild/`'s own sub-bootstrap -- ONE coherent, continuous real capture covering
the full journey below.

Scenario 27 showed REQ-014's "use system Python at all?" consent being accepted. That is not the
only consent gate on this tier: once system Python is actually selected as the provider, a SECOND,
independent consent gate (`:system_build_consent_gate`, REQ-007) asks separately about installing
PyInstaller into that same system Python to build a standalone EXE -- distinct from REQ-014, and
reachable only in `HP_ENV_MODE=system` mode (every other provider tier gets no such prompt, since
none of them touch a shared, uncontrolled Python installation):

```
*** The standalone EXE build installs PyInstaller into your system Python. ***
*** This is the same PyInstaller build used for every provider -- not a special path -- and ***
*** its footprint is small and self-contained (it does not pin common libraries), so it is ***
*** unlikely to conflict with your existing packages. ***
```

CI auto-declines (same CI-safe pattern as every other consent gate in this file: `HP_TEST_
SYSBUILD_ANSWER` override checked first, then `HP_CI_LANE` auto-decline, then (Item 135) the same decline
for `HP_NONINTERACTIVE`, then a real, unbounded
`set /p` for an interactive user). On decline, dependency install and environment setup are left
completely intact -- only the PyInstaller packaging step is skipped:

```
[INFO] REQ-007: system-Python EXE build consent: declined.
[INFO] REQ-007: system-Python EXE build not consented; skipping PyInstaller packaging. The environment and dependencies are installed; run the app directly via the prepared Python.
```

With no EXE ever attempted, `:verify_no_exe_interpreter` becomes the sole verification run (this is
also the general no-EXE path reached whenever `dist\<env>.exe` doesn't exist for any reason -- a
declined build here, or PyInstaller being entirely unavailable elsewhere -- not specific to this
consent gate):

```
[INFO] Running entry script smoke test via system interpreter.
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)
[INFO] REQ-018: post-execution checkpoint (interpreter): declined (run footprint stays at one execution).
```

The postflight briefing that follows is `:print_no_exe_briefing` (Part V/CLAUDE.md's REQ-027 P2
work already documents its honest-messaging design and its `HP_NOEXE_VERIFY_FAILED`-gated caveat
variant) rather than the EXE-focused `:print_postflight_briefing` -- distinct panels for a
genuinely distinct outcome (no packaged deliverable exists, but the app runs fine via the prepared
interpreter).

**When the answer is yes** (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298386` (`contract-uv` lane),
`contract-uv/tests/~sysbuild_accept_evidence.txt`):

```
Fri 12/25/2026 19:30:25.32 [INFO] REQ-007: system-Python EXE build consent: accepted.
```

On the no-EXE path the program is started with the prepared Python, and a system Python that cannot be used says why
(source excerpts, `[Extrapolated Branch]`):

```
[INFO] Launching your program now via the <provider> interpreter: <python.exe> <entry file>
[WARN] system fallback: interpreter not available.
[WARN] system fallback: resolved interpreter path missing.
```

---

### Scenario 31: EXE smoke-run diagnostic hints (companion to Scenario 16)

**What's tested:** the `[HINT]` mechanism fires as a byproduct of `selfapps_exedata_fail.ps1`
(`DATA_FILE` hint) and `selfapps_exedyn_fail.ps1`/`selfapps_hidden_import_exhaust.ps1`-family tests
(`HIDDEN_IMPORT` hint), both real/conda-full lanes, real, passing (the hint lines are a bonus
diagnostic these tests emit, not the tests' own primary assertion target). The closing `[HINT][RUNTIME_MISMATCH]` note is a
target of its own: `self.hint.runtime_mismatch` (`selfapps_hint_norerun.ps1`, `real` and `conda-full` lanes, README REQ-007.9)
requires exactly the two lines of the current wording shown below, in the console and in the setup log of a failed run.

**Source:** the two captures are REAL CI CAPTURE, run `30328748330`, job `90179708091` (`real` lane); the blocks
after them show the current wording and are source excerpts of `:exe_smokerun_hints`.

Scenario 16 covers `--hidden-import` auto-recovery reaching its 3-attempt cap without resolving. In
that same failure family -- any EXE that still fails at runtime AFTER hidden-import recovery has
been tried (or was never applicable, e.g. a genuinely missing DATA file, not a missing module) --
`:exe_smokerun_hints` pattern-matches the error text a run already printed and offers a targeted,
actionable hint (since Item 96 it never starts the EXE again; the two captures below were taken before that change,
when the hints read a brief re-run, and before the hints were reworded: the second line of each specific hint and the
closing note read differently there, and the current wording follows them).
Two real captures, from two different xfail scenarios:

**A missing bundled data file** (real capture, `FileNotFoundError`):

```
[HINT][DATA_FILE] Missing data file detected: C:\Users\RUNNER~1\AppData\Local\Temp\_MEI41642\mypkg\data\info.txt
[HINT][DATA_FILE] Consider adding: --add-data C:\Users\RUNNER~1\AppData\Local\Temp\_MEI41642\mypkg\data\info.txt;.
[HINT][RUNTIME_MISMATCH] Standalone EXE behavior differs from the Python runtime (possible PyInstaller packaging issue in the EXE, not your environment or dependencies)
```

**A missing module hidden-import recovery couldn't resolve** (real capture, `ModuleNotFoundError`):

```
[HINT][HIDDEN_IMPORT] Hidden import likely missing: absent_dynmod_xyz
[HINT][HIDDEN_IMPORT] Consider adding: --hidden-import=absent_dynmod_xyz
[HINT][RUNTIME_MISMATCH] Standalone EXE behavior differs from the Python runtime (possible PyInstaller packaging issue in the EXE, not your environment or dependencies)
```

Every hint is logged via `:log` (console AND `~setup.log`), so a real user hitting any of them sees it directly -- not
buried in a diagnostic-only file. The `RUNTIME_MISMATCH` note is a universal closing pair of lines, not specific to the
`DATA_FILE` branch -- both real captures above show its older one-line form: every path through `:exe_smokerun_hints`
(data-file match, module-not-found match, or neither) falls straight through to it with no `goto`/`exit` skipping it in
between, so it always fires alongside whichever more specific hint (if any) matched. It now says plainly that a standalone
EXE and the interpreter often behave differently, so that a failure does not by itself mean a problem with the
bootstrapper or with the user's own program. The current wording, as source excerpts for the three cases (the names are
taken from the captures above; `data.csv` is illustrative):

**A missing data file that the program reads from inside the EXE** (source excerpt):

```
[HINT][DATA_FILE] Missing data file detected: C:\Users\RUNNER~1\AppData\Local\Temp\_MEI41642\mypkg\data\info.txt
[HINT][DATA_FILE] The program reads 'C:\Users\RUNNER~1\AppData\Local\Temp\_MEI41642\mypkg\data\info.txt' from inside the EXE's temporary folder, usually because it finds its data through __file__, which points there in the EXE, and run_setup.bat does not bundle data files into the EXE.
[HINT][DATA_FILE] To run it yourself, a double-click on the .exe in the dist folder fails the same way until you keep a copy of the data in that dist folder, beside the .exe, and have the program find it through Path(sys.argv[0]).resolve().parent, which is the folder of the .py when you run it with Python and the folder of the .exe in the EXE. Or run your script with Python, as the summary at the end shows.
[HINT][RUNTIME_MISMATCH] A standalone EXE and the Python interpreter often behave differently, so this failure does not by itself mean a problem with the bootstrapper or with your program.
[HINT][RUNTIME_MISMATCH] Common causes are a data file or module that the EXE does not contain, or a dependency problem in the environment.
```

**A missing module** (source excerpt):

```
[HINT][HIDDEN_IMPORT] Hidden import likely missing: absent_dynmod_xyz
[HINT][HIDDEN_IMPORT] If your program needs absent_dynmod_xyz, add it to requirements.txt and run again. The bootstrapper installs it and rebuilds the EXE when requirements.txt changes.
[HINT][RUNTIME_MISMATCH] A standalone EXE and the Python interpreter often behave differently, so this failure does not by itself mean a problem with the bootstrapper or with your program.
[HINT][RUNTIME_MISMATCH] Common causes are a data file or module that the EXE does not contain, or a dependency problem in the environment.
```

**A missing module that is in a package with another name** (source excerpt; `telnetlib`, which Python 3.13 removed):

```
[HINT][HIDDEN_IMPORT] Hidden import likely missing: telnetlib
[HINT][HIDDEN_IMPORT] If your program needs telnetlib, add the package standard-telnetlib, which provides it, to requirements.txt and run again. The bootstrapper installs it and rebuilds the EXE when requirements.txt changes.
```

**A program made for an older Python** (the lines `tools/old_python.py` prints for `from collections import Mapping`, README
REQ-018.53). They stand in place of the `RUNTIME_MISMATCH` lines and are repeated at the end of the run. Before, the user saw
only the `RUNTIME_MISMATCH` lines:

```
*** HINT: your program was made for an older Python. ***
*** It uses collections.Mapping, which works only up to Python 3.9, and this run used Python 3.14. ***
*** Put python-3.9 in the file runtime.txt in the folder of your program, as its only line, and run this batch again. ***
*** Or change your program: use collections.abc.Mapping instead of collections.Mapping. ***
```

**The question about another Python** (README REQ-018.59 to REQ-018.65). It follows the hint at the very end of the run, after
the summary, and has no time limit. In its place, the question about Miniconda ("Your program stopped with an error") is left out, and the log says
`[INFO] Last chance: not offered (other_python).` Before, the run ended after the hint and both steps were the user's:

```
*** Running it again without a change would give the same error. ***

What it needs:
  1. Another Python version in C:\Users\you\old_tool\runtime.txt:
       now:  python-3.15.3  (setup wrote this line itself)
       new:  python-3.9
  2. Setup run again. It sets up Python 3.9 for your program, installs the packages again
     and builds the EXE again, so it needs the internet.

  [A] Do both steps for me, now.
  [S] Do step 1 only. I'll run setup again myself.
  [N] Do nothing. This is the default.
  None of these changes your program's own files.

  Your choice, A or S or N [N]:
```

After A the same window goes on with a new start, for the same file and arguments:

```
[INFO] Another Python: runtime.txt now says python-3.9, and setup starts again now.
```

After S, after N or a bare Enter, and in a run that takes no answers:

```
[INFO] Another Python: runtime.txt now says python-3.9. Run this batch again when you are ready.
```

```
[INFO] Another Python: nothing was changed. The steps are listed above.
```

```
[INFO] Another Python: automated run, no question asked; nothing was changed.
```

No question, because the answer could not help: setup already used that version since the user started it, or `runtime.txt`
already asks for it and no provider could supply it. The third line is for a `runtime.txt` that is read-only:

```
[INFO] Another Python: setup already used that version since you started it, so it does not offer it again.
```

```
[INFO] Another Python: runtime.txt already asks for that version, but this run could not use it. The warnings above say why.
```

```
[WARN] Another Python: runtime.txt could not be written, so nothing was changed. The steps above are yours to do.
```

**A package with no ready-made build for this Python** (README REQ-018.80 to REQ-018.83, from source, not a Windows capture). The
program imports pygame and the run used Python 3.15. The install line is as before; the question about Miniconda after it is left out:

```
*** Warning: Some requirements may have failed to install.
[INFO] REQ-009: a package is not available ready-made for this Python version. Miniconda would use the same version, so it is not offered. The run below shows whether your program needs the package.
```

The program then stops at `import pygame`. In place of "add pygame to requirements.txt" and the offer to install it, which could not
work, this stands under its error and once more at the end, followed by the question above with `python-3.13` as the new version:

```
*** HINT: setup could not install pygame: there is no ready-made pygame for Python 3.15. ***
*** The newest Python that has one is Python 3.13. ***
*** Put python-3.13 in the file runtime.txt in the folder of your program, as its only line, and run this batch again. ***
```

**A missing data file that the program opens from the current folder** (source excerpt):

```
[HINT][DATA_FILE] Missing data file detected: data.csv
[HINT][DATA_FILE] --add-data will not fix this: it bundles into a temp extraction folder, not the current directory. Place a copy of 'data.csv' next to the built .exe instead, or have the program find it through Path(sys.argv[0]).resolve().parent, which is the folder of the .py when you run it with Python and the folder of the .exe in the EXE. A path built from __file__ points into the EXE's temporary folder instead.
[HINT][RUNTIME_MISMATCH] A standalone EXE and the Python interpreter often behave differently, so this failure does not by itself mean a problem with the bootstrapper or with your program.
[HINT][RUNTIME_MISMATCH] Common causes are a data file or module that the EXE does not contain, or a dependency problem in the environment.
```

**A module that is installed under another package name** (source excerpt of `:report_runtime_missing_module` and
`:print_runtime_missing_reminder`, which read the program's error output after any run, EXE or interpreter, not only after
a failed EXE). Python 3.13 removed `cgi`, and a library such as aiohttp 3.7 still imports it; no PyPI package is named
`cgi`, so the advice names `legacy-cgi`, the package that provides it, from the scan's import-to-package table. A module
the table does not list keeps the older wording, "add X, or the package that provides it":

```
[WARN] Your program needed the module cgi while it was running, and that module is not installed.
[WARN] The program may have kept running anyway. To fix it, add the package legacy-cgi, which provides cgi, to requirements.txt and run this file again.
*** HEADS UP: while your program ran it asked for modules that are not installed: ***
***   cgi, from the package legacy-cgi
*** Add them, or the packages that provide them, to requirements.txt and run this file again. ***
```

**A script named like a module it imports** (source excerpt; `qrcode.py` doing `import qrcode` or `from qrcode import QRCode`, the real-world program
`qrcode_shadow` of PR #576 and its `from` form `qrcode_shadow_from`, where Python loads the script itself and stops with
`partially initialized module 'qrcode'`):

```
[HINT][NAME_CLASH] Your file qrcode.py has the same name as the module qrcode that it imports, so Python loads your file instead of the module. Rename qrcode.py, for example to my_qrcode.py, and run run_setup.bat again.
[HINT][RUNTIME_MISMATCH] A standalone EXE and the Python interpreter often behave differently, so this failure does not by itself mean a problem with the bootstrapper or with your program.
[HINT][RUNTIME_MISMATCH] Common causes are a data file or module that the EXE does not contain, or a dependency problem in the environment.
```

**A path of the computer the program was written on** (the lines `tools/run_advice.py` prints for the real-world program `csv_author_path`
of PR #612, README REQ-018.70). They stand in place of the `--add-data` and `RUNTIME_MISMATCH` lines, before the questions about the run,
and once more as the last lines in the window. Before, the advice was to put a copy of `c:\\PROJECT\\...` next to the EXE:

```
[HINT][DATA_FILE] Missing data file detected: c:\\PROJECT\\Drug_Recommendation_System\\drug_recommendation_system\\Drugs_Review_Datasets.csv

*** HINT: your program uses a folder that is not on this computer: ***
      c:\PROJECT\Drug_Recommendation_System\drug_recommendation_system
*** The path is in line 12 of reading_csv.py. It is probably from the computer of the person who wrote the program. ***
*** 1. Put your copy of Drugs_Review_Datasets.csv in the folder of your program. Skip this if the program makes it itself. ***
*** 2. In line 12 of reading_csv.py, put just "Drugs_Review_Datasets.csv" in place of the whole path, then run this batch again. ***
*** To start the .exe in the dist folder yourself, put a copy of Drugs_Review_Datasets.csv there too. ***
```

**A CSV that Excel saved, with accented names** (the same helper, the real-world program `csv_from_excel_ansi`, README REQ-018.72). Before, only
the `RUNTIME_MISMATCH` lines followed `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9`:

```
*** HINT: guests.csv is not saved as UTF-8, the encoding your program reads it in. ***
*** Excel saves a plain CSV that way, and so do some older Windows programs. The file is fine as it is. ***
*** Python 3.14 and older read such a file on Windows by themselves. This run used Python 3.15, which does not. ***
*** Change line 7 of make_name_tags.py, then run this batch again: ***
      now:  open("guests.csv")
      new:  open("guests.csv", encoding="cp1252")
```

**A Streamlit app** (the lines `tools/start_advice.py` prints, README REQ-018.75). The EXE of such an app stops with `No package metadata was
found for streamlit`, and before, nothing said how to start the app:

```
*** HINT: this is a Streamlit app, a web page that only Streamlit can start. ***
*** Neither the .exe nor a plain start with Python shows the page. To open it: ***
*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***
*** 2. Paste this line into the window that opens, and press Enter: ***
      ".uv_env\Scripts\python.exe" -m streamlit run "app.py"
*** 3. If it asks for an email address, just press Enter. The page then opens in your browser. ***
*** To stop the app, close that window. ***
*** Keep the folder .uv_env, because the line uses it. ***
```

The briefing before it no longer says to double-click the EXE or to start the file with Python (README REQ-018.76). With an EXE, and when none
could be built:

```
 RUNNING YOUR APP
   A double-click on dist\proj.exe does not start this program.
   The last lines in this window say how to start it.
```

```
 RUNNING YOUR APP (without an .exe)
   A plain start with Python does not start this program either.
   The last lines in this window say how to start it.
```

**A FastAPI app** (the same helper, the tutorial program `fastapi_first_api` of PR #617, README REQ-018.90 and REQ-018.93). Such a file only
makes the app; a web server has to run it. Before, the run ended with `SETUP COMPLETE` and `Your standalone application is ready`, and nothing was
served. Now these lines follow the run status, the questions about a second start and an optimized EXE are left out, the briefing opens
differently, and the same steps are the last lines of the window. A start of the reused EXE ends with them too (README REQ-018.94):

```
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** HINT: this is a FastAPI app, a web page or service, and its web server is not running yet. ***
*** The .exe and a plain start with Python only load it and end. To start it: ***
*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***
*** 2. Paste this line into the window that opens, and press Enter: ***
      ".uv_env\Scripts\python.exe" -m uvicorn "main:app"
*** 3. Leave that window open, and open this address in your browser: http://127.0.0.1:8000/docs ***
*** To stop the app, close that window. ***
*** Keep the folder .uv_env, because the line uses it. ***
[INFO] The check run of the EXE ended without an error, but this program needs the steps above to start. The optional questions are left out.

============================================================
 SETUP COMPLETE -- BUT YOUR PROGRAM IS NOT STARTED YET
============================================================
 Setup has done its part, but this kind of program does not start
 by itself, so setup has not seen it work.

 RUNNING YOUR APP
   A double-click on dist\proj.exe does not start this program.
   The last lines in this window say how to start it.
```

A Flask app without `app.run()` gets the same with `-m flask --app "app.py:app" run` and `http://127.0.0.1:5000`. When the web server itself is
not installed (`requirements.txt` says `fastapi` and no more):

```
*** HINT: this is a FastAPI app, a web page or service, and its web server is not running yet. ***
*** For that it needs one more package, uvicorn: ***
*** 1. Open requirements.txt in the folder of your program with Notepad and add a line with just this word: uvicorn ***
*** 2. Save it and run this batch again. The last lines then say how to start it. ***
```

**A file of pytest tests** (the tutorial program `pytest_first_test`, README REQ-018.91), with the same briefing. The last two lines appear when another
`.py` file is in the folder:

```
*** HINT: test_prices.py holds tests, and none of them has run yet. ***
*** Only pytest runs them, not the .exe and not a plain start with Python. To run them: ***
*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***
*** 2. Paste this line into the window that opens, and press Enter: ***
      ".uv_env\Scripts\python.exe" -m pytest "test_prices.py"
*** 3. The last line then says how many tests passed. ***
*** To set up your program instead of its tests, type its name after run_setup.bat there, for example: ***
      run_setup.bat "prices.py"
*** Keep the folder .uv_env, because the line uses it. ***
```

When no EXE could be built for such a program, the briefing opens with:

```
============================================================
 NO STANDALONE .EXE -- AND YOUR PROGRAM IS NOT STARTED YET
============================================================
 We could not package your app into a double-clickable .exe
 (see the ERROR message above for why). This program does not need
 one, and everything setup had to install for it is there.
```

**A Django site** (the tutorial program `django_first_site`, README REQ-018.92). Started with a double-click, `manage.py` lists its commands and ends, which
read as a success. With `runserver` it stopped in the EXE with `RuntimeError: Script runserver does not exist.`; then the second line reads
`It starts itself a second time, which an .exe cannot do. Python can:`:

```
*** HINT: this is a Django site, and its web server is not running yet. ***
*** Started without a command, manage.py only lists what it can do. To open the site: ***
*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***
*** 2. Paste this line into the window that opens, and press Enter: ***
      ".uv_env\Scripts\python.exe" "manage.py" runserver
*** 3. Leave that window open, and open this address in your browser: http://127.0.0.1:8000 ***
*** If it reports unapplied migrations, press Ctrl+C, use the same line once with migrate in place of runserver, then start it again. ***
*** To stop the site, close that window. ***
*** The .exe can show the site only with --noreload, and it can lose what the site saves: ***
      dist\proj.exe runserver --noreload
*** Keep the folder .uv_env, because the line uses it. ***
```

**A key that is not on this computer** (the lines `tools/need_advice.py` prints, the tutorial program `openai_first_request`, README REQ-018.95). Before,
only the package's own `Missing credentials` line and the `RUNTIME_MISMATCH` lines were shown. Setup never asks for the key:

```
*** HINT: your program needs a key that is not on this computer yet: OPENAI_API_KEY ***
*** It looks for it in an environment variable, a value that Windows keeps under a name. ***
*** The key comes from your own account at the service that the program uses. Setup never asks for it. ***
*** 1. Open the Start menu, type cmd and press Enter. ***
*** 2. Type this line with your own key in place of YOUR-KEY, and press Enter: ***
      setx OPENAI_API_KEY "YOUR-KEY"
*** 3. Close this window and start run_setup.bat again. Windows that were open before do not know the new value. ***
*** Treat the key like a password: do not write it into the program or send it to anyone. ***
```

After `setx`, a window that was open before still lacks the value. A start from there says so instead of asking for the key again:

```
*** HINT: Windows already keeps a value for OPENAI_API_KEY, but this window was opened before that. ***
*** Close this window and start run_setup.bat again. If it is the terminal of an editor such as VS Code, close the editor too. ***
```

For a program that calls `load_dotenv`, two lines follow step 2:

```
*** Your program also reads a file named .env. In place of step 2, this line in that file, next to your program, works too: ***
      OPENAI_API_KEY=YOUR-KEY
```

**Playwright without its browser** (the same helper, the tutorial program `playwright_first_page`, README REQ-018.97). Before, the window showed
Playwright's own box with `playwright install`, which is not a command there. Once the browser is installed, step 2 is left out:

```
*** HINT: Playwright needs a browser of its own, and it did not find one. ***
*** The .exe looks for it inside itself, so start this program with Python instead: ***
*** 1. Open the folder of your program in File Explorer, type cmd in the address bar and press Enter. ***
*** 2. Paste this line into the window that opens, and press Enter. It downloads the browser, which you need once: ***
      ".uv_env\Scripts\python.exe" -m playwright install chromium
*** 3. When that is done, paste this line. It starts your program: ***
      ".uv_env\Scripts\python.exe" "page_title.py"
*** Keep the folder .uv_env, because the lines use it. ***
```

**A file named like a module of Python** (REQ-007.22 to .24, REQ-016.30 to .32; source excerpt of `:std_names_check` and
`:pfb_std_names` for a practice folder with `dice_game.py`, which does `import random`, and an older exercise called `random.py`).
Before, pipreqs, PyInstaller and Nuitka each imported and ran the exercise, no EXE was built, and the run ended with a cut-off
error. Now setup says early on what it does about the file:

```
[INFO] REQ-007: random.py has the same name as a module that comes with Python. Setup starts its own tools with the option -P, so that they do not load your file.
```

If that check itself cannot finish, setup says so and builds as it did before:

```
[WARN] REQ-007: setup could not check whether a file here has the same name as a module that comes with Python. It goes on without that check.
```

With the check done, the EXE is built and works. Running the program with Python still fails, so the briefing says what to rename, under the command
that runs the program with Python:

```
 NOTE: rename random.py, for example to my_random.py.
   A file with the same name as a module that comes with Python hides that module.
   Your program needs the module, but Python looks in this folder first and finds
   your file, so the program stops with an error when you run it with Python.
   The .exe has the right module: setup built it with Python's option -P, which
   keeps the build tool from picking up your file.
```

When Nuitka built the EXE, which takes the file of the folder either way, the last two lines are:

```
   The .exe can have your file in it too. Run this bootstrapper again after the
   rename for a new .exe.
```

A program that uses the file as its own (`calendar.py` with a function that the program calls) gets no note, and the EXE holds that
file. When such a file stops the build, the no-EXE briefing says so:

```
 NOTE: random.py may be the reason there is no .exe.
   It has the same name as a module that comes with Python, and the tool that builds
   the .exe can load your file by mistake. Rename the file, for example with my_ in
   front, change the import lines that name it, and run this bootstrapper again.
```

**A Flask app** (source excerpt, before the build starts; REQ-007.25 to REQ-007.27). A one-file EXE holds only code, so
without this the server started and the browser showed "Internal Server Error" for every page (`jinja2.exceptions.TemplateNotFound`):

```
[INFO] Your Flask app shows pages from these folders, so setup puts a copy of them in the EXE: static templates
[INFO] After you change a file in them, run run_setup.bat again. It builds a new EXE with the change.
[INFO] To build the EXE yourself, add this to the PyInstaller command: --add-data static;static --add-data templates;templates
```

After a change in one of them, the next run says why it builds again:

```
[INFO] Fast path: not reusing dist\my_site.exe because your .py or requirements files changed since it was built, or no build record was found; it will be rebuilt.
[INFO] Fast path: a changed file in the page folders of your Flask app counts as such a change too.
```

A folder with a name like `my pages` stays out, and the console says so:

```
[WARN] A folder with pages of your Flask app has a space or a special character in its name, so it is not in the EXE. Rename it with plain letters, change the name in your code, and run run_setup.bat again.
```

A separate, optional machine-readable form exists too (`HINT_JSON=1`, an undocumented-in-README super-user flag that
additionally prints each hint as a compact JSON object via PowerShell) -- not independently captured in that run.

**An EXE that Windows will not start** (a damaged file, for instance) is removed, and the program is checked through
Python instead. REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_unlaunch_smoke/~unlaunch_boot.log` (a test had replaced the new EXE with a text file):

```
Fri 12/25/2026 19:58:24.70 [WARN] EXE smokerun: dist\_selftest_unlaunch_smoke.exe could not be started, so it is removed and your program is checked through Python instead.
    The reason Windows gave is:
The specified executable is not a valid application for this OS platform.
Fri 12/25/2026 19:58:24.74 [INFO] Running entry script smoke test via uv interpreter.
Fri 12/25/2026 19:58:24.81 [INFO] Entry smoke exit=0
Fri 12/25/2026 19:58:24.82 [STATUS] Run Status: SUCCESS (Exit Code: 0)
```

If the helper that starts the EXE cannot be written, the run is taken as failed (source excerpt, `[Extrapolated Branch]`):

```
[WARN] EXE smokerun: could not emit ~exe_smokerun.ps1; treating as a failed run.
```

**A missing Visual C++ runtime** is named after the failed check run (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job
`160250298420` (`real` lane), `real/tests/~selftest_vcruntime_exe/~vcruntime_exe_bootstrap.log`; a test made the two
DLLs look missing):

```
Fri 12/25/2026 20:14:30.74 [WARN] Windows could not load a DLL that your program needs, and the Microsoft Visual C++ runtime does not look installed here, missing from System32: msvcp140.dll and vcruntime140_1.dll. Some packages, PyMuPDF among them, will not load without it. Install the Visual C++ Redistributable for x64 from https://aka.ms/vc14/vc_redist.x64.exe and run again. Setup does not install it for you because that needs administrator rights.
```

---

## Part VII: Full startup-to-shutdown walkthroughs

**Scope note:** every scenario elsewhere in this file is deliberately narrow -- one feature area,
excerpted to the lines that illustrate it. This Part does the opposite: five composite panels that
show a run from its first console line to its last, so a reader can see the actual SHAPE of a
complete bootstrap without jumping between sections. None of these is sourced from one single,
continuous CI capture (no test in this repo is designed to produce that) -- each is assembled from
real fragments already individually cited elsewhere in this file, spliced into one continuous flow
and labeled where the splice itself (not any individual line) is `[Extrapolated Branch]`. Cross-
reference the originating scenario for that fragment's own detailed sourcing rather than re-deriving
it here.

### Scenario 32: Full walkthrough -- the ordinary happy path, start to shutdown

Splices Scenario 2's pre-flight/entry-detection evidence and Scenario 3's provider/dependency
evidence (both from the `colorama`-importing stub app) with Scenario 4's own single, fully
self-consistent, zero-staleness real capture (the `hello_stub.py` trivial app, chosen there
specifically because it already spans build through the final status panel with no gaps). All three
are real CI captures from the same run (`30328748330`, job `90179708091`, "real" lane) -- just two
different scratch apps within that run, since no single test in this repo builds one app all the
way from a cold uv download through a `hello_stub`-style trivial verification. The splice point
(where the `colorama` app's pre-build evidence hands off to the `hello_stub` app's build-onward
evidence) is `[Extrapolated Branch]` -- the two are structurally identical at that point (both are
first-ever runs, no cached state, uv-first), but were never the same process.

**Input, `app.py` (the `colorama` app -- real source, `tests/selfapps_envsmoke.ps1`, drives every
line below up through `[INFO] REQ-005.11: PEP 723 header write-back succeeded`):**

```python
import colorama  # Prime Directive: proves pipreqs scanned app.py, conda installed it
import os as _os
import sys as _sys

# Write token to a sidecar file. stdout-based approaches (print, os.write) are
# unreliable through cmd.exe redirects on some Windows Python distributions due
# to CRT file-descriptor/HANDLE mismatch (see history in selfapps_envsmoke.ps1).
# File I/O uses Win32 CreateFile/WriteFile directly - no stdout involved.
# Use sys.argv[0] so normal Python runs write next to app.py while PyInstaller
# --onefile runs write next to the EXE instead of the transient _MEI temp tree.
_here = _os.path.dirname(_os.path.abspath(_sys.argv[0]))
with open(_os.path.join(_here, '~smoke_token.txt'), 'w') as _f:
    _f.write('smoke-ok\n')
```

No `requirements.txt`, `runtime.txt`, or `pyproject.toml` -- just this file and `run_setup.bat`.
This app writes its proof-of-life to a sidecar file rather than stdout (the comment explains why:
a CRT file-descriptor quirk on some Windows Python distributions), which is why the build-onward
half of this walkthrough switches to a second, genuinely different real capture below instead of
continuing this same app's own evidence.

**Input, `hello_stub.py` (a second, different real app -- `tests/selftest.ps1` -- takes over as the
entry from `[INFO] Building standalone executable` onward; see the splice-honesty note above):**

```python
print("hello-from-stub")
```

```
[INFO] REQ-015: Appending standard ignores to .gitignore.
[INFO] REQ-015: Appending standard attributes to .gitattributes.
Chosen entry: app.py
[INFO] uv: UV_PYTHON_PREFERENCE=only-managed (orchestration uses managed Python).
[INFO] uv: downloading to ~uv_bin...
[INFO] Downloading uv from https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip...
[INFO] uv: acquired at ~uv_bin\uv.exe
[INFO] uv-first: Miniconda download skipped.
[INFO] uv: creating venv at .uv_env...
[INFO] uv: venv created at .uv_env
[INFO] HP_ENV_MODE=uv
[BOOT] REQ-009: Selected Python provider: UV.
[INFO] runtime.txt written: python-3.14.6
[INFO] pipreqs 0.4.13 installed successfully; using it for dependency discovery.
*** [WARN] Dependencies were auto-detected via pipreqs
*** [WARN] Auto-detection may be incomplete or incorrect
*** [INFO] Consider adding requirements.txt or PEP 723 metadata for reliability
[INFO] REQ-005.5: dependency source diff computed -- ~pipreqs.diff.txt
[INFO] REQ-005.12: autopep723 discovery merge complete.
[INFO] UV_USED=1
[INFO] DEP_INSTALLED_CAPTURED=1
[INFO] Environment snapshot written: ~environment.lock.txt
[INFO] REQ-005.11: PEP 723 header write-back succeeded via uv add --script.
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] Windows may print one or more lines next saying it cannot find the drive specified. Your program is not running yet, so they do not come from it, and the EXE build carries on. They are safe to ignore.
The system cannot find the drive specified.
The system cannot find the drive specified.
[INFO] PyInstaller produced dist\<env>.exe
[DEBUG] warnfix: warn file found
[INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically.
[INFO] PyInstaller build artifacts cleaned up.
[INFO] EXE smokerun: testing dist\<env>.exe
[INFO] Running entry script smoke test via packaged EXE.
[WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] Process ID 6076. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
hello-from-stub
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***
*** A second run repeats whatever your program does, such as changing files or sending messages, so say no if running it twice could cause harm. ***
  Run again via the interpreter now? [Y/N] _
```

(the checkpoint prompt line itself is `[Extrapolated Branch]`, same reasoning as Scenario 5 -- it
lives inside an unbounded `set /p`, never visible in a CI log; so are the two sentences naming the
risk of a second run, which Item 94a added after the captures, and so is the checkpoint's second line, which
was reworded after them to open with its reason). Declining it (real capture, back to
`hello_stub.py`'s own evidence, timestamps dropped for readability elsewhere in this panel but shown
here to make clear this reconnects to a real, timestamped log), then the optimized-build offer, then
the final panel:

```
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
*** Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm. ***
[INFO] Optimized build: declined.

============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\<env>.exe

 RUNNING YOUR APP
   Double-click dist\<env>.exe to run it.
   You can also run it directly via the interpreter at any time:
     ".uv_env\Scripts\python.exe" "hello_stub.py"

   STARTUP MAY BE SLOW: a one-file .exe unpacks itself each time it
   starts, so allow 10-15 seconds (longer for big libraries like
   numpy/scipy/matplotlib, or when extra packages were bundled to fix
   missing imports) before assuming it has hung.

   If the window flashes and closes instantly: that's normal if
   your program finished quickly or hit an error before printing
   anything. To see what happened, open Command Prompt, cd to
   this folder, and run:
     dist\<env>.exe
   This keeps the window open so you can read any messages.

   A progress indicator that updates in place may appear all at
   once instead of live when run as the .exe -- that is a stdout
   buffering difference between the .exe and the script, not an error.

   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "hello_stub.py" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\<env>.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
   build\            -- PyInstaller build cache
============================================================

[INFO] REQ-016: Post-flight briefing printed.
```

Real capture (`tests/~selftest_stub/~stub_bootstrap.log`, same run as Scenario 4, `_selftest_stub`/
`hello_stub.py` genericized to `<env>`/kept as `hello_stub.py` respectively, matching the real
capture's own entry filename in the launch-args example line). See Scenario 5 for what accepting
either elective prompt does instead of the decline path shown here.

**Output, `~bootstrap.status.json` (unchanged from Scenario 4's own real capture of the same run):**

```json
{"state":"ok","exitCode":0,"pyFiles":1}
```

### Scenario 33: Full walkthrough -- uv can't resolve a dependency, cascades to conda, which does

**Honesty note up front:** this exact narrow case -- uv fails specifically at DEPENDENCY
RESOLUTION (not environment creation), cascades exactly once, and conda succeeds -- has no single
real capture in this repo's CI history to point to. Scenario 15's own real capture (the fullest
cascade evidence this repo has) walks uv through every tier to full exhaustion in one run, which is
genuinely a harder case to hit than "cascades once and the next tier just works." The pieces below
are real, individually cited fragments; the SPLICE connecting "uv cascades to conda" into "conda
then succeeds and the run completes" is `[Extrapolated Branch]`, reusing this doc's own
already-verified building blocks (the provider-selection log line and the generic build/verify/
complete tail, both provider-agnostic in their wording) rather than inventing new text.

Real trigger (Scenario 15, same wording, same reasoning about why it says "uv to conda" not
"uv -> conda"):

```
[WARN] Repair failed: <package>
[WARN] One or more repair attempts failed
[REPAIR] rebuild complete after warnfix.
[INFO] Entry smoke exit=1
[STATUS] Run Status: FAILED (Exit Code: 1)
[INFO] REQ-009: cascade approved; skipping the post-verification offers for this build.
[INFO] REQ-009: cascading provider uv to conda; re-attempting dependencies.
*** [INFO] Trying the next Python provider (conda) to resolve dependencies...
```

**No real input `app.py` to show here, unlike Scenario 32/34/35/36** -- the narrow case this
scenario illustrates (a package genuinely resolvable via conda-forge but not uv/pip) has no real
test app of its own in this repo; Scenario 15's own real trigger app (`import fake_pkg_cascade_xyz`,
a package name that doesn't exist ANYWHERE) is deliberately unresolvable by every tier alike, which
drives that scenario's full-exhaustion case instead -- it cannot illustrate conda succeeding where
uv failed. **Scenario 44 now provides exactly that real evidence, and considerably more of it**:
`tests/selfapps_layered_e2e.ps1` (`cache` lane, non-gating) uses `pygrib` as its own cascade
trigger (a package with zero Windows wheels on PyPI, but a real conda-forge win-64 build), and its
real captured output shows uv failing, the cascade firing exactly once, and conda succeeding --
plus three further repair mechanisms (warnfix, `--hidden-import` recovery, and native-DLL
bundling) all handing off to each other in the same real run. PyInstaller not discovering
`pygrib`'s native `eccodes.dll` dependency on its own is a real, confirmed-fixed case too: a
dedicated repair loop (`:dll_bundle_recover`) reacts to PyInstaller's own build-time "Library not
found: could not resolve 'X.dll'" warning, confirms the named DLL actually exists under the conda
env's `Library\bin` before acting, and rebuilds with an explicit `--add-binary` flag bundling it
in -- see `docs/agent-interconnect.md`'s "Conda native-DLL bundling repair loop" section for the
full mechanism trace, and Scenario 44 for the real console output showing it fire. This scenario's
own uv-to-conda cascade illustration below remains useful on its own as the simplest possible
version of the mechanism, uncomplicated by the deeper gaps Scenario 44 goes on to expose.

`:cascade_acquire_conda` downloads and installs Miniconda on demand at this point if it wasn't
already on disk (uv-first runs skip Miniconda entirely until something actually needs it -- see
`docs/agent-interconnect.md`'s "uv-First Provider Architecture"), then re-enters the same
dependency-install machinery Scenario 3 already documents in full, just under
`HP_ENV_MODE=conda` this time (`[Extrapolated Branch]` for this specific re-entry's own console
text, though every individual line reused below is independently real elsewhere in this file --
including the "pipreqs (direct) command:" line's own display-only caveat, noted in full there):

```
[BOOT] REQ-009: Selected Python provider: Conda (Portable).
Creating Python environment '<env>' -- this may take several minutes...
[INFO] runtime.txt written: python-3.14.6
[INFO] pipreqs 0.4.13 installed successfully; using it for dependency discovery.
[INFO] pipreqs (direct) command: pipreqs . --force --mode compat --savepath "...\requirements.auto.txt" --ignore ".git,.github,.venv,venv,env,.uv_env,build,dist,__pycache__,tests"
[INFO] DEP_INSTALLED_CAPTURED=1
[INFO] Environment snapshot written: ~environment.lock.txt
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] PyInstaller produced dist\<env>.exe
[INFO] EXE smokerun: testing dist\<env>.exe
[WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***
*** A second run repeats whatever your program does, such as changing files or sending messages, so say no if running it twice could cause harm. ***
  Run again via the interpreter now? [Y/N] _
```

Declining (same provider-agnostic building blocks as Scenario 32's own ending, `[Extrapolated
Branch]` for this specific re-entry, not a separate real capture) reaches the same final panel:

```
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
*** Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm. ***
[INFO] Optimized build: declined.

============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\<env>.exe

 RUNNING YOUR APP
   Double-click dist\<env>.exe to run it.
   You can also run it directly via the interpreter at any time:
     "<python>" "<entry.py>"

   STARTUP MAY BE SLOW: a one-file .exe unpacks itself each time it
   starts, so allow 10-15 seconds (longer for big libraries like
   numpy/scipy/matplotlib, or when extra packages were bundled to fix
   missing imports) before assuming it has hung.

   If the window flashes and closes instantly: that's normal if
   your program finished quickly or hit an error before printing
   anything. To see what happened, open Command Prompt, cd to
   this folder, and run:
     dist\<env>.exe
   This keeps the window open so you can read any messages.

   A progress indicator that updates in place may appear all at
   once instead of live when run as the .exe -- that is a stdout
   buffering difference between the .exe and the script, not an error.

   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "<entry.py>" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\<env>.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
   build\            -- PyInstaller build cache
============================================================

[INFO] REQ-016: Post-flight briefing printed.
```

The mechanism-level reason conda has a genuine, above-average chance of resolving what uv couldn't
-- a real, different package index with pre-built native-extension wheels, not just a fresh attempt
at the same resolution -- is covered in `docs/agent-interconnect.md`'s "Cascade signal reliability"
section; that section is also why later cascade hops (embed/venv/system) carry comparatively less
of this same justification.

### Scenario 34: Full walkthrough -- warnfix repair and rebuild, start to finish

Splices Scenario 17's real repair-loop fragments with the generic build-start/verify/complete text
already verified real elsewhere in this file (Scenario 4). The connecting tissue (that these two
fragments belong to the same run) is `[Extrapolated Branch]`; every individual line is independently
a real capture cited in its own originating scenario.

**Input, `app.py` (real source, `tests/selfapps_warnfix.ps1`'s default `pass` scenario -- the exact
app that produces the repair-loop capture below):**

```python
import openpyxl
import os as _os
import sys as _sys

wb = openpyxl.Workbook()
wb.active['A1'] = 'warnfix-ok'
wb.save('out.xlsx')
_here = _os.path.dirname(_os.path.abspath(_sys.argv[0]))
with open(_os.path.join(_here, '~warnfix_token.txt'), 'w') as _f:
    _f.write('warnfix-ok\n')
print('wrote out.xlsx')
```

**Test-isolation note, same distinction Scenario 23/36 already make for a different mechanism:**
this specific test sets `HP_SKIP_PIPREQS=1` so `openpyxl` is guaranteed absent when PyInstaller
first runs, isolating warnfix as the sole repair path for this test's own assertions -- production
behavior (pipreqs enabled, no flags) would normally have pipreqs discover and pre-install
`openpyxl` from this same `import openpyxl` line, so warnfix would have nothing to do. Warnfix's
real, unflagged trigger case is a package pipreqs's static scan genuinely cannot see (e.g. a
`pandas.read_excel('legacy.xls')` call, which needs `xlrd` as an invisible runtime engine, never a
direct import pipreqs's AST scan would catch) -- not yet captured in this file with its own
dedicated real test; see `docs/agent-closed-backlog.md`'s Item 22.

**Two lines below (`[INFO] Attempting to install: openpyxl` / `[INFO] Installed: openpyxl`)
updated to reflect current source -- `docs/agent-closed-backlog.md`'s Item 21 added them to the
per-module warnfix repair loop after this capture was originally taken, so install attempts are no
longer silent on success. The checkpoint's reason line and the sentence naming the risk of a second run are newer
than the capture too and are source excerpts of the current wording, and the prompt line below them is
`[Extrapolated Branch]` (it lives inside an unbounded `set /p`, so no CI log shows it). Everything else in this
panel is the original, unmodified capture:**

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] PyInstaller produced dist\<env>.exe
[DEBUG] warnfix: warn file found
[INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically.
[REPAIR] missing modules detected; installing and rebuilding.
[INFO] Attempting to install: openpyxl
[INFO] Installed: openpyxl
[REPAIR] rebuild complete after warnfix.
[INFO] PyInstaller build artifacts cleaned up.
[INFO] EXE smokerun: testing dist\<env>.exe
[WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***
*** A second run repeats whatever your program does, such as changing files or sending messages, so say no if running it twice could cause harm. ***
  Run again via the interpreter now? [Y/N] _
```

Declining (same provider-agnostic building blocks as Scenario 32's own ending) reaches the same
final panel:

```
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
*** Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm. ***
[INFO] Optimized build: declined.

============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\<env>.exe

 RUNNING YOUR APP
   Double-click dist\<env>.exe to run it.
   You can also run it directly via the interpreter at any time:
     ".uv_env\Scripts\python.exe" "app.py"

   STARTUP MAY BE SLOW: a one-file .exe unpacks itself each time it
   starts, so allow 10-15 seconds (longer for big libraries like
   numpy/scipy/matplotlib, or when extra packages were bundled to fix
   missing imports) before assuming it has hung.

   If the window flashes and closes instantly: that's normal if
   your program finished quickly or hit an error before printing
   anything. To see what happened, open Command Prompt, cd to
   this folder, and run:
     dist\<env>.exe
   This keeps the window open so you can read any messages.

   A progress indicator that updates in place may appear all at
   once instead of live when run as the .exe -- that is a stdout
   buffering difference between the .exe and the script, not an error.

   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "app.py" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\<env>.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
   build\            -- PyInstaller build cache
============================================================

[INFO] REQ-016: Post-flight briefing printed.
```

Note what does NOT appear here: no second "[INFO] Building standalone executable" banner precedes
the repair rebuild -- `[REPAIR] rebuild complete after warnfix.` covers the whole re-invocation,
PyInstaller's own build noise from that second pass is not separately re-echoed. The failure
variant of this same loop (a module that genuinely can't be installed, e.g. `StringIO`) is already
documented in Scenario 17 -- that variant still reaches `[REPAIR] rebuild complete after warnfix.`
(bundling whatever DID install) and is what actually feeds the provider cascade Scenario 33 above
walks through.

**The lines around the warnfix step as they read today** (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298420` (`real`
lane), `real/tests/~pyvisa/~pyvisa_bootstrap.log` and `real/tests/~selftest_collect/~collect_bootstrap.log`, and job
`160250298498` (`conda-full` lane), `conda-full/tests/~selftest_workdir_optbuild/~workdir_optbuild_a.log`):

```
Fri 12/25/2026 20:24:21.01 [INFO] warnfix: some modules could not be automatically bundled into the EXE (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically; cStringIO and StringIO (Python-2-only compatibility shims some packages still reference) are filtered out automatically too.
Fri 12/25/2026 19:18:37.30 [INFO] Pre-build collect-submodules:--collect-submodules=plotly -- PyInstaller options for the standalone EXE
Fri 12/25/2026 19:47:12.94 [INFO] REQ-007: bundling conda libexpat DLL for pyexpat into the EXE: C:\Users\Public\Documents\Miniconda3\envs\_selftest_workdir_optbuild\Library\bin\libexpat.dll
Fri 12/25/2026 20:24:09.73 [INFO] Entry smoke breadcrumb exists: ~entry1_bootstrap.log
```

If the breadcrumb file is not there, the run says so (source excerpt, `[Extrapolated Branch]`):

```
[WARN] Entry smoke missing breadcrumb: <file>
```

### Scenario 35: Full walkthrough -- `--hidden-import` auto-recovery succeeds on the first rebuild

**Honesty note:** Scenario 16 documents this mechanism's EXHAUSTION path with a real captured line;
the one-shot SUCCESS path's exact rebuild line has never been independently console-dumped in this
file, only confirmed present via `self.exe.hidden_import`'s own passing NDJSON row (the same
"test passes, so no full log was dumped" situation Scenario 39 already documents for a different
mechanism) and via the exact line format quoted from source at Scenario 39 (a different context --
Tier A's hidden-import SKIP guard -- but quoting the identical `[REPAIR][HIDDEN_IMPORT]` line
PyInstaller's own recovery path would have printed). This whole console panel is therefore
`[Extrapolated Branch]`, built from source, not a stitch of independently-real fragments the way
Scenario 32/33/34 above are -- but the input files below ARE real, unflagged source (no test
isolation flag involved; pipreqs runs normally here).

**Input, `requirements.txt` and `app.py` (real source, `tests/selfapps_hidden_import.ps1` --
`colorama` is genuinely installed, but imported only via a runtime string, so PyInstaller's static
analysis cannot see the reference and never bundles it):**

```
colorama
```

```python
import importlib
import os as _os
import sys as _sys
_mod = importlib.import_module('colorama')
_here = _os.path.dirname(_os.path.abspath(_sys.argv[0]))
with open(_os.path.join(_here, '~hidden_token.txt'), 'w') as _f:
    _f.write('hidden-ok\n')
print('colorama via importlib ok:', _mod.__name__)
```

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] PyInstaller produced dist\<env>.exe
[INFO] PyInstaller build artifacts cleaned up.
[INFO] EXE smokerun: testing dist\<env>.exe
[WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[WARN] EXE smokerun: exited 1 (non-zero)

*** The check run of your program failed, exit code 1. ***
*** Its error says a package is missing from the EXE, and the build may be able to add it. ***
*** To try, the repair rebuilds the EXE and starts your program again after each rebuild to check it. ***
*** That is up to three more starts, and up to seven if a library file has to be added too. ***
*** Each start repeats whatever your program does, so say no if running it twice could cause harm. ***
  Start your program again to try the repair? [Y/N, defaults to N after 30s]
[INFO] Repair loop: accepted. Your program will be started again to check each rebuilt EXE.
[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=colorama --collect-submodules=colorama; rebuilding EXE (iter 1/3).
[INFO] PyInstaller produced dist\<env>.exe
[WARN] Verifying the built standalone EXE (PyInstaller) now: it is force-stopped after about 30 seconds even if running perfectly, so do not start real work in it yet or any unsaved work will be lost.
[INFO] EXE smokerun: testing dist\<env>.exe
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***
*** A second run repeats whatever your program does, such as changing files or sending messages, so say no if running it twice could cause harm. ***
  Run again via the interpreter now? [Y/N] _
```

Declining (same provider-agnostic building blocks as Scenario 32's own ending, still
`[Extrapolated Branch]` here since the whole panel is) reaches the same final panel:

```
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
*** It is a second standalone EXE, built with Nuitka, and it replaces your current EXE only if it builds and runs. ***
*** Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm. ***
[INFO] Optimized build: declined. No optimized EXE was built and your current EXE is unchanged.

============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\<env>.exe

 RUNNING YOUR APP
   Double-click dist\<env>.exe to run it.
   You can also run it directly via the interpreter at any time:
     ".uv_env\Scripts\python.exe" "app.py"

   STARTUP MAY BE SLOW: a one-file .exe unpacks itself each time it
   starts, so allow 10-15 seconds (longer for big libraries like
   numpy/scipy/matplotlib, or when extra packages were bundled to fix
   missing imports) before assuming it has hung.

   If the window flashes and closes instantly: that's normal if
   your program finished quickly or hit an error before printing
   anything. To see what happened, open Command Prompt, cd to
   this folder, and run:
     dist\<env>.exe
   This keeps the window open so you can read any messages.

   A progress indicator that updates in place may appear all at
   once instead of live when run as the .exe -- that is a stdout
   buffering difference between the .exe and the script, not an error.

   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "app.py" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\<env>.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
   build\            -- PyInstaller build cache
============================================================

[INFO] REQ-016: Post-flight briefing printed.
```

The gate that makes this rebuild worth attempting at all -- the failure must be a real
`ModuleNotFoundError` (not a bare `ImportError`) for a module that IS installed in the build
interpreter, and the EXE must have been built by PyInstaller, not Tier A's Nuitka fallback -- is
covered in full in `docs/agent-lessons-learned.md`'s "--hidden-import auto-recovery must stay
STRICT" entry; Scenario 16 covers the case where three rebuilds still don't resolve it.

Keys pressed while the program ran are discarded when this question is asked, so a stray `y` cannot start the
program again (README REQ-018.48).

**Saying no (Item 97, source excerpt, `[Extrapolated Branch]` like the rest of the panel):** the question above is asked once
per run, before the repair loop's first extra start, with the default No after 30 seconds. A no, a timeout, and a run
that is not interactive (`HP_NONINTERACTIVE` or `HP_CI_LANE` set) start nothing and rebuild nothing, so the
failed check run stays the only start of the program, and the usual hint for adding the package by hand follows:

```
  Start your program again to try the repair? [Y/N, defaults to N after 30s]
[INFO] Repair loop: declined. Your program was not started again and the EXE was not rebuilt.
[HINT][HIDDEN_IMPORT] Hidden import likely missing: colorama
[HINT][HIDDEN_IMPORT] Consider adding: --hidden-import=colorama
```

A non-interactive run prints the five heading lines and then only `[INFO] Repair loop: not asked in a non-interactive run, so
your program is not started again and the EXE is not rebuilt.`; with `HP_PVW_KNOWN_IDEMPOTENT` set (the user's own word that the
program is safe to run more than once) no question is asked and the repair goes ahead.

**When the error names no package the build can add (Item 97 follow-up (a), source excerpt, `[Extrapolated Branch]`):** the loop reads
the error the check run already printed (`~run.err.txt` and `~run.out.txt`), so it needs no start of the program to know what failed.
A program that exits with a code of its own, a `ModuleNotFoundError` for a package that is not installed (a typo), an `ImportError:
cannot import name` or no output at all gets no question, no further start and no rebuild; the one line below is all the loop adds
before the usual failure hint, and `starts = 1` holds for the whole run:

```
[WARN] EXE smokerun: exited 3 (non-zero)
[INFO] Repair loop: the error of the check run names no installed package, so your program is not started again and the EXE is not rebuilt.
```

The heading and the question appear only for an error that names an installed package, as above, and the starts that follow are one to
check each rebuild. After a DLL repair the EXE is rebuilt again, so its second call of the loop cannot read the old error and starts
the program once as before.

### Scenario 36: Full walkthrough -- `HP_PVW_KNOWN_IDEMPOTENT`, with the actual input and output files

Scenario 23 already covers this flag's console output; this walkthrough adds what that scenario
doesn't show: the actual file contents a user would see before and after. Source: the real,
deterministic stub app `tests/selfapps_pvw_idempotent.ps1` stages for `self.pvw_idempotent.discovery`
(`uv` lane, real, passing) -- quoted directly from the test's own source, not a CI console dump, but
these are the literal bytes that test writes and asserts against.

**Input, `app.py` (the user's only file, before running the bootstrapper at all):**

```python
import requests
print('t2-idempotent-ok')
```

No `requirements.txt`, no `pyproject.toml`, no PEP 723 header -- genuinely nothing else in the
folder besides `run_setup.bat` and this one file (the test isolates pipreqs via `HP_SKIP_PIPREQS=1`
specifically so this is the ONLY way `requests` can end up discovered -- see Scenario 23's own
production-vs-test-isolation note for why that flag is test-only, never how this feature runs for a
real user).

**Console output** (real, `self.pvw_idempotent.discovery`'s own capture, already fully quoted in
Scenario 23 -- repeated here only for continuity with the file changes below):

```
[BOOT] REQ-009: Selected Python provider: UV.
[INFO] REQ-005.13: HP_PVW_KNOWN_IDEMPOTENT set; running entry via uvx autopep723 for execute-mode discovery.
t2-idempotent-ok
[INFO] REQ-005.13: execute-mode discovery run succeeded (RAN:persisted).
```

(`t2-idempotent-ok` is the app's own live stdout, inherited straight through the discovery run --
real NDJSON detail confirms `stdoutPassthroughFound:true`, the exact design point
`tools/pvw_known_idempotent.py` exists to preserve; see `docs/agent-interconnect.md`.) See
Scenario 23 for why this discovery run fires right after provider selection, well before the
entry file is ever announced on screen -- not right after, despite the file changes shown below
happening in the same early pass. That later announcement, from the SAME real capture, comes only
after the entire dependency-install phase finishes:

```
Chosen entry: app.py
[BOOT] REQ-002: Entry selected: app.py
```

**Output, `app.py` (same file, now carrying a PEP 723 header `uv add --script` wrote in place):**
this is the STANDARD shape `uv add --script` is documented to produce (see
`docs/agent-lessons-learned.md`'s "`uv add --script` / PEP 723 empirical behavior" section) --
`[Extrapolated Branch]` for the exact formatting shown, since this specific test doesn't assert
byte-for-byte header content, only that the resulting `requirements.txt` (below) ends up containing
`requests`:

```python
# /// script
# dependencies = [
#     "requests",
# ]
# ///

import requests
print('t2-idempotent-ok')
```

**Output, `requirements.txt` (newly created -- did not exist before this run):** re-extracted from
the header above via the same `:extract_pep723_requirements` subroutine the pre-existing-header case
already uses (see `docs/agent-interconnect.md`'s "HP_PVW_KNOWN_IDEMPOTENT execute-mode discovery"
section for why re-extraction, not the header alone, is what feeds the rest of the pipeline). Real,
directly confirmed: the test's own assertion is `$reqsText -match 'requests'` against this exact
file:

```
requests
```

Production behavior (unlike this test's isolated setup) does NOT stop here -- pipreqs and the
Tier 1 `autopep723 check` merge (Scenario 3) both still run normally afterward, additively layering
on top of whatever this execute-mode pass already found, in case anything conditionally-imported
didn't execute during this one discovery run.

## Part VIII: AV-Safe Build Path (Nuitka fallback)

### Scenario 37: PyInstaller build fails, Tier A (Nuitka) fallback succeeds

**What's tested:** `self.exe.build.tiera` (`tests/selfapps_nuitka_tiera.ps1`, uv lane).
`HP_TEST_FORCE_PYINSTALLER_FAIL=1` forces the primary build to fail deterministically;
the Nuitka fallback (`:try_nuitka_tier_a`) then runs for real -- a genuine compile, not simulated.

**What appears on screen**, from the moment PyInstaller's build is attempted through to the final
summary -- a mix of real CI capture and lines updated to reflect current source, not a single
uniform capture. Real CI capture (run `29788624195`, job `88506013149`): the
"(fallback build system)" verification line and the drive-message reassurance line, exactly as
captured. Updated to reflect current source (`docs/plan-cli-interactive-verification.md`
requirement 3's activity-aware kill, REQ-026's argv passthrough, and `docs/agent-closed-backlog.md`'s
Item 20 postflight briefing change, all of which shipped after this specific run): the "Verifying the
built standalone EXE" line, the "You can also run it directly via the interpreter" line, and the
"Does your program need launch arguments" paragraph. Every other line below is real capture,
unmodified:

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] (A stray one-line Windows message about a missing drive may appear next -- that is a known side effect from an unrelated background process, unrelated to your app; safe to ignore.)
The system cannot find the drive specified.
The system cannot find the drive specified.
[INFO] Standard build did not complete; attempting a fallback build (this may take a minute or two).
[INFO] Fallback build succeeded: dist\<env>.exe was produced using the fallback build system.
[DEBUG] warnfix: warn file not found
[INFO] PyInstaller build artifacts cleaned up.
[INFO] EXE smokerun: testing dist\<env>.exe
[INFO] Running entry script smoke test via packaged EXE.
[WARN] Verifying the built standalone EXE (fallback build system) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** You can run your program again now via the interpreter as an extra diagnostic check. (Optional) ***
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).
```

**The real trigger of this capture was a CI test hook, not shown above** -- a genuine PyInstaller
build failure at that exact point is completely silent (its own error output goes only to the log
file, never the console); the "Standard build did not complete" line is the first thing a real user
would see, with nothing printed before it. Continuing:

```
============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\<env>.exe

 RUNNING YOUR APP
   Double-click dist\<env>.exe to run it.
   You can also run it directly via the interpreter at any time:
     "<python>" "<entry.py>"

   STARTUP MAY BE SLOW: a one-file .exe unpacks itself each time it
   starts, so allow 10-15 seconds (longer for big libraries like
   numpy/scipy/matplotlib, or when extra packages were bundled to fix
   missing imports) before assuming it has hung.

   If the window flashes and closes instantly: that's normal if
   your program finished quickly or hit an error before printing
   anything. To see what happened, open Command Prompt, cd to
   this folder, and run:
     dist\<env>.exe
   This keeps the window open so you can read any messages.

   A progress indicator that updates in place may appear all at
   once instead of live when run as the .exe -- that is a stdout
   buffering difference between the .exe and the script, not an error.

   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "<entry.py>" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\<env>.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
   build\            -- PyInstaller build cache
============================================================
```

The "Verifying the built standalone EXE" line now correctly says "(fallback build system)"
instead of a hardcoded "(PyInstaller)" when the EXE being verified was actually Nuitka-built
(`:warn_user_code_launch` branches on `HP_NUITKA_FALLBACK_USED`). The postflight briefing's
"PyInstaller build cache" line is left as-is -- Nuitka never creates a `build\<env>\` folder of
its own (its `--remove-output` flag cleans up its own intermediates), so that line stays literally
true regardless of which tool actually built the current EXE: if a `build\` folder exists, it's
PyInstaller's. See Scenario 42 for the argv-passthrough paragraph's own dedicated writeup.

---

### Scenario 38: PyInstaller build fails, Tier A fallback ALSO fails (tier exhaustion)

**What's tested:** `self.exe.build.xfail` (`tests/selfapps_pyinstaller_fail.ps1`, real/conda-full
lanes). Three sub-scenarios share one NDJSON row id: `execfail` (the PyInstaller build
command itself fails), `output_vanish` (PyInstaller succeeds, then the output EXE vanishes
immediately -- simulating AV-style post-creation removal), and `execfail_runtimefail` (packaging
fails AND the interpreter fallback that runs next ALSO exits non-zero -- see Scenario 43a for that
one's console text, since it's really a REQ-027 demo). The first two additionally force
`HP_TEST_FORCE_NUITKA_FAIL=1` so the fallback also fails, proving genuine tier exhaustion.

#### 38a. `execfail` -- the PyInstaller build command itself fails

Real CI capture, run `29788624195`, job `88506013028` ("real" lane), with the `[WARN]`-prefixed
message line (CLAUDE.md Active Backlog Item 46, Bucket B -- this call site now routes through
:warn_build_incomplete instead of :die, since every build tool has already failed but the run
itself is not doomed, real verification work still follows) spliced in verbatim from
`run_setup.bat`'s current literal source -- the rest of the block is unmodified real console
output. **This scenario is triggered by two CI test hooks (forcing both the PyInstaller build
and the Nuitka fallback to fail), but a real user hitting the same genuine failure sees nothing
at either trigger point** -- both PyInstaller's and Nuitka's own error output go only to the log
file, never the console:

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] Standard build did not complete; attempting a fallback build (this may take a minute or two).
[WARN] PyInstaller execution failed; will verify your code directly via Python instead. reason=test_forced_fail
[DEBUG] warnfix: warn file not found
[INFO] PyInstaller build artifacts cleaned up.
[WARN] EXE smokerun: dist\<env>.exe not found; skipping
[INFO] Running entry script smoke test via uv interpreter.
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

[INFO] REQ-018: post-execution checkpoint (interpreter): declined (run footprint stays at one execution).
```

The `reason=test_forced_fail` token (CLAUDE.md Item 33) reflects the actual trigger here -- this
scenario reaches `:warn_build_incomplete` via the `HP_TEST_FORCE_PYINSTALLER_FAIL` test hook,
never a genuine PyInstaller error. A real, unforced build failure would instead read
`reason=build_error` --
`[Extrapolated Branch]`, since no deterministic CI hook forces a genuine nonzero PyInstaller exit
(the same "real trigger, no CI hook" situation as Tier A's own Nuitka compiler-failure hint, Part
VIII above).

When BOTH the PyInstaller build and the Nuitka fallback fail outright but the interpreter
fallback's own run exits 0 (this trivial stub script does), the final line is
`[STATUS] Run Status: SUCCESS (Exit Code: 0)` and the postflight panel is the plain
"YOUR CODE RAN -- BUT NO STANDALONE .EXE WAS PRODUCED" variant -- see Scenario 43a for the
different, honest "we can't confirm" panel this same tier-exhaustion path shows instead when the
interpreter run ALSO fails.

#### 38b. `output_vanish` -- PyInstaller succeeds, then the EXE disappears immediately

Real CI capture, same run/job as 38a, with the same post-capture `reason=` splice described
there. **Unlike the test hooks elsewhere in this file, the
underlying trigger here stands in for a real external event, not a purely internal simulation** --
a real user could hit this exact same gap if antivirus software or a file indexer deletes the
freshly-built EXE in the instant right after PyInstaller creates it. Neither the deletion itself
nor the forced Nuitka failure prints anything on a real user's screen -- there's no bootstrapper
code path that announces either one, so both are omitted below (see 38a's note for the general
"a build-tool failure at this point is silent" rule):

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] Standard build did not complete; attempting a fallback build (this may take a minute or two).
[WARN] PyInstaller did not produce dist\<env>.exe; will verify your code directly via Python instead. reason=missing_output
[DEBUG] warnfix: warn file found
[INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically.
[INFO] PyInstaller build artifacts cleaned up.
[WARN] EXE smokerun: dist\<env>.exe not found; skipping
[INFO] Running entry script smoke test via uv interpreter.
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** You can run your program again now via the interpreter as an extra diagnostic check. (Optional) ***
[INFO] REQ-018: post-execution checkpoint (interpreter): declined (run footprint stays at one execution).
```

---

### Scenario 39: Tier A + hidden-import auto-recovery skip guard

**What's tested:** `self.exe.tiera.hidden_skip` (`tests/selfapps_nuitka_tiera_hidden_skip.ps1`, uv
lane). Forces Tier A to trigger and succeed for real, then has the stub app fabricate
a `ModuleNotFoundError: No module named 'nuitka'` on stderr and exit 1 -- the exact signature that
used to (before this fix) trigger an incorrect PyInstaller rebuild attempt against a Nuitka-built
EXE.

**Source:** confirmed in real CI run `29877805447`, uv lane, job `88792048278`:

```
{"details":{"appStdoutFound":true,"noRepairRebuild":true,"successLogged":true,"skipGuardLogged":true,"exeExists":true,"statusState":"ok","bootstrapExit":0,"smokerunNonzeroLogged":true,"attemptLogged":true,"log":"~nuitka_tiera_hidden_skip_bootstrap.log"},"req":"REQ-AV","pass":true,"desc":"AV-Safe Build Path Tier A: hidden-import auto-recovery correctly skips (never rebuilds via PyInstaller) against a Nuitka-built EXE","id":"self.exe.tiera.hidden_skip","lane":"uv"}
```

The test only dumps a full console log to CI when a scenario fails; since this one passes, the
exact console text below is reconstructed from `run_setup.bat`'s source rather than copied from a
console dump -- the NDJSON row's `skipGuardLogged`/`noRepairRebuild` fields are the test's own
regex-verified confirmation that these exact lines were present/absent in the real captured log:

```
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] Standard build did not complete; attempting a fallback build (this may take a minute or two).
[INFO] Fallback build succeeded: dist\<env>.exe was produced using the fallback build system.
[INFO] EXE smokerun: testing dist\<env>.exe
[WARN] EXE smokerun: exited 1 (non-zero)
[INFO][HIDDEN_IMPORT] Skipping --hidden-import auto-recovery: dist\<env>.exe was built via the fallback build system (Nuitka), which uses a different missing-import mechanism than PyInstaller's --hidden-import flag.
```

Without this guard, `run_setup.bat` would instead print
`[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=nuitka --collect-submodules=nuitka; rebuilding EXE (iter 1/3).`
here and attempt a PyInstaller rebuild against a Nuitka-built EXE.

---

### Scenario 40: Requirement 9 -- elective "want an optimized build too?" offer

**What's tested:** `self.optbuild.offer` (`tests/selfapps_optimized_build.ps1`, uv lane),
four scenarios sharing one row id.

**Source:** confirmed in real CI run `29877805447`, uv lane, job `88792048278`, all four scenarios
passing:

```
{"lane":"uv","details":{"log":"~optbuild_accept_bootstrap.log","statusState":"ok","scenario":"accept","successLogged":true,"promptShown":true,"tmpExeGone":true,"exeExists":true,"bootstrapExit":0,"acceptedLogged":true,"appStillRuns":true},"desc":"AV-Safe Build Path requirement 9 (accept): a real optimized build succeeds, verifies, and is swapped into place","req":"REQ-AV","id":"self.optbuild.offer","pass":true}
{"req":"REQ-AV","lane":"uv","desc":"AV-Safe Build Path requirement 9 (forcefail): a failed optimized build leaves the original PyInstaller EXE completely untouched","id":"self.optbuild.offer","details":{"originalStillRuns":true,"bootstrapExit":0,"log":"~optbuild_forcefail_bootstrap.log","tmpExeGone":true,"promptShown":true,"exeExists":true,"testHookFired":true,"scenario":"forcefail","statusState":"ok","noSuccessMsg":true},"pass":true}
{"req":"REQ-AV","id":"self.optbuild.offer","lane":"uv","pass":true,"details":{"bootstrapExit":0,"acceptedLogged":true,"originalStillRuns":true,"log":"~optbuild_swapfail_bootstrap.log","promptShown":true,"exeExists":true,"tmpExeGone":true,"scenario":"swapfail","statusState":"ok","noSuccessMsg":true,"swapFailLogged":true},"desc":"AV-Safe Build Path requirement 9 (swapfail): a verified optimized build whose final swap fails leaves the original PyInstaller EXE completely untouched and cleans up the leftover temp file"}
{"desc":"AV-Safe Build Path requirement 9 (decline): default/CI path shows the prompt but never attempts a build","lane":"uv","details":{"statusState":"ok","noBuildAttempt":true,"tmpExeGone":true,"scenario":"decline","log":"~optbuild_decline_bootstrap.log","bootstrapExit":0,"exeExists":true,"declinedLogged":true,"promptShown":true},"req":"REQ-AV","id":"self.optbuild.offer","pass":true}
```

#### 40a. `accept` -- a real optimized build succeeds and is swapped in

The question is the one 40d shows. Answering yes prints this line (source excerpt, `[Extrapolated Branch]`):

```
[INFO] Optimized build: accepted; building the optimized EXE now. This can take a long time, tens of minutes or more for a large app, and the screen stays quiet while it works. Progress is written to ~setup.log.
```

When the new EXE builds and runs, it takes the old one's place. REAL CI CAPTURE of that ending, run `51834370226`,
job `160250298498` (`conda-full` lane), `conda-full/tests/~selftest_workdir_optbuild/~workdir_optbuild_a.log`, in a run
with `PVW_BUILDER=both` (Scenario 8e), which skips the question and builds the same way:

```
Fri 12/25/2026 19:47:37.31 [INFO] Optimized build succeeded and verified: dist\_selftest_workdir_optbuild.exe now uses the fallback build system.
```

#### 40b. `forcefail` -- accepted, but the build fails; original EXE is left untouched

The test for this scenario forces the build to fail without running it, so its own log shows no failure line. A real
failed build is never silent: every failure branch in `:offer_optimized_build` (the tool could not be installed, the build
did not complete, it produced no output, the check run failed, the swap failed) prints its own `[WARN] ...; your app is
still ready to use as-is.` line before the post-flight briefing. REAL CI CAPTURE of a build that did not complete, run
`51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_pvw_builder_both_unsupported/~pvw_builder_both_unsupported_bootstrap.log` (`PVW_BUILDER=both`; a test
stand-in for Nuitka answered that it does not support the Python version):

```
Fri 12/25/2026 19:37:49.76 [WARN] Optimized build did not complete; your app is still ready to use as-is. Your current EXE is unchanged.
Fri 12/25/2026 19:37:49.82 [WARN] The fallback build system says it does not support this Python version yet, so it cannot build the EXE here until a newer release of it does. Installing Visual Studio would not change that.
```

Three other ways it can fail (source excerpts, `[Extrapolated Branch]`):

```
[WARN] Optimized build: could not install the build tool; your app is still ready to use as-is. Your current EXE is unchanged.
[WARN] Optimized build finished but did not produce output; your app is still ready to use as-is. Your current EXE is unchanged.
[WARN] Optimized build verification did not pass (exit <n>); your app is still ready to use as-is. Your current EXE is unchanged.
```

#### 40c. `swapfail` -- verified build, but the final swap step fails; original EXE is left untouched

Regression test for a real bug: the swap-verification check used to test the DESTINATION file
(which already exists before the move, success or failure alike) instead of the SOURCE (which
should be gone only on success) -- a genuinely failed swap would have been silently misreported
as success. Fixed; what the user sees (source excerpt, `[Extrapolated Branch]`, since no CI console capture of this
scenario is at hand):

```
[WARN] Optimized build verified successfully but could not be swapped into place; your app is still ready to use as-is. Your current EXE is unchanged.
```

#### 40d. `decline` -- the question is asked and the answer is no

REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_offers_control_rti/~offers_console.log`. The test closes standard input, so no answer is typed and
the next message follows the question on the same line:

```
*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
*** It is a second standalone EXE, built with Nuitka, and it replaces your current EXE only if it builds and runs. ***
*** Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm. ***
Build the optimized version now? [Y/N] Fri 12/25/2026 19:47:12.49 [INFO] Optimized build: declined. No optimized EXE was built and your current EXE is unchanged.
```

#### Reactive-only failure hint (both Tier A and requirement 9's real-build-failure paths)

Fires on either of two genuine failure conditions -- a real Nuitka compiler failure, or Nuitka
reporting success while never actually producing `dist\<env>.exe` -- and never on the
`forcefail`/`HP_TEST_FORCE_NUITKA_FAIL` test hooks, which bypass it entirely. Scenario 8e's `nuitka` failure shows the
first of them from a real run (a test stand-in for Nuitka failed there); the text below is from `run_setup.bat` -- both
call sites are this exact deterministic literal text, not an approximation.

**Tier A (`:try_nuitka_tier_a`)** -- the AV-Safe Build Path fallback that runs when the ORIGINAL
PyInstaller build has already failed. A genuine Nuitka failure here means every build tool tried
has now failed:

```
[WARN] Fallback build did not complete successfully. No fallback EXE was built.
[WARN] Hint: if you have Visual Studio 2022 (or newer) with the 'Desktop development with C++' workload installed, this fallback should use it automatically -- no extra setup needed. If not, installing the free Visual Studio Build Tools with that workload can help this fallback succeed.
```

A second, distinct trigger inside the same subroutine -- Nuitka reports success but never actually
produces `dist\<env>.exe` -- gets the identical hint after a different first line:

```
[WARN] Fallback build finished but did not produce dist\<env>.exe.
```

The tool itself can also fail to install, which needs no hint:

```
[WARN] Fallback build: could not install the fallback build tool; fallback unavailable. No fallback EXE was built.
```

**Requirement 9 (`:offer_optimized_build`)** -- a much lower-stakes case: PyInstaller already
succeeded and the user's app is already working; this only fires if the user explicitly opted into
building an OPTIONAL, faster/more-reliable Nuitka version on top of an already-working build:

```
[WARN] Optimized build did not complete; your app is still ready to use as-is. Your current EXE is unchanged.
[WARN] Hint: if you have Visual Studio 2022 (or newer) with the 'Desktop development with C++' workload installed, this should use it automatically -- no extra setup needed. If not, installing the free Visual Studio Build Tools with that workload can help.
```

---

## Part IX: CLI interactivity, argv passthrough & honest messaging

Covers `docs/plan-cli-interactive-verification.md` (P0/P1/P2, all shipped): the live-tee
verification redesign that lets an interactive `input()`-driven program's prompts actually reach
the console, the activity-aware 30-second kill, argv passthrough (REQ-026), and the honest
ambiguous-exit messaging panels (REQ-027).

### Scenario 41: Interactive verification -- live-tee, activity-aware kill, and the quit-prompt hint

**What changed, in one sentence:** before this plan, `:run_exe_smokerun`'s verification launch
force-killed at a hard 30 seconds regardless of output, and captured stdout/stderr only to a file
(never live to the console) -- so a program correctly waiting on its first `input()` prompt looked
identical to a genuinely hung one, and the user watching the window saw nothing until the process
either finished or got killed.

**What's tested (the plumbing):** `self.interactive.stdin.roundtrip`
(`tests/selfapps_interactive_stdin.ps1`, uv lane) builds a real PyInstaller EXE from a
multi-round `input()`-driven stub app and pipes a scripted answer sequence into `cmd.exe`'s own
stdin, exercising the full `cmd.exe -> :run_exe_smokerun -> ~exe_smokerun.ps1 -> the built EXE`
chain and asserting each answer lands in the right round via ordering checks on the captured log
-- it proves the plumbing doesn't drop or reorder stdin/stdout, not a live human's own typing
timing (which can't be automated).

**The WARN line a user sees right before the verification launch**, current shipped wording
(source: `run_setup.bat`, `:warn_user_code_launch` -- not a console capture, since CI answers
scripted stdin rather than a human watching the window; Scenario 40a above shows this exact line in
situ too, though there it is the one line explicitly edited into that capture to match current
source, not part of that scenario's own real-captured text; Scenario 37 shows the same line's
"(fallback build system)" variant instead of "(PyInstaller)"):

```
[WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
```

Three things this one line is doing:
1. **States the actual kill rule truthfully**: the 30-second cap is a classification checkpoint,
   not an unconditional deadline -- `Kill()` only fires if the process has stayed COMPLETELY
   silent that whole time. Any output (including a bare prompt with no trailing newline, the exact
   shape of Python's own `input("...")`) switches to an unbounded wait.
2. **Actively guides the user toward a clean result**: driving an interactive program to its own
   quit/exit option during this pass turns an otherwise-ambiguous exit into a genuine, confirmed
   `[STATUS] Run Status: SUCCESS` -- this directly reduces how often a real user ever sees either
   of Scenario 43's ambiguous-exit panels.
3. **Still warns it's a throwaway pass, not the user's real, saveable session** -- this verification
   EXE is never reused; only the file it's already tested is kept for later double-clicks.

**Two more real lines belong to the SAME live-tee mechanism** and are already confirmed as genuine,
working console output (not just source text) in an earlier real capture -- run `30328748330`, job
`90179708091` ("real" lane), `tests/~selftest_stub/~stub_bootstrap.log`:

```
[INFO] Process ID 6076. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
hello-from-stub
```

The PID line is `tools/exe_smokerun.ps1`'s own stuck-program recovery aid (see
`docs/agent-interconnect.md`'s "Process-ID display for stuck-program recovery" section), printed
right after the verification process starts. `hello-from-stub` is that real run's own stub
program's live stdout, teed through the SAME chunk-based `ReadAsync` reader landing exactly between
the PID line and the eventual `EXE smokerun: exited 0 (ok)` line -- precisely where a real user's
own program output appears, live, as it happens, not buffered until the process exits.

The `hidden_import` recovery loop's own separate, narrower verification check (see README.md's
"Verifying a fresh build is activity-aware and announced" bullet, which calls this exact exception
out directly) deliberately keeps the OLDER, unconditional 30-second wording -- it's a bounded
repair-verification check on an already-built EXE, not the user's primary run, so it never got the
interactive-friendly rewrite. Same subroutine (`:warn_user_code_launch`), same PyInstaller-vs-Nuitka
variant split, but a genuinely different, still-unconditional message (the `hidden_import`-site
branch's own literal source text):

```
[WARN] Verifying the built standalone EXE (fallback build system) now: it is force-stopped after about 30 seconds even if running perfectly, so do not start real work in it yet or any unsaved work will be lost.
[WARN] Verifying the built standalone EXE (PyInstaller) now: it is force-stopped after about 30 seconds even if running perfectly, so do not start real work in it yet or any unsaved work will be lost.
```

Note what's missing compared to the main-run wording above: no mention of output extending the
wait, no guidance toward the program's own quit/exit option -- a real interactive program hitting
this check during hidden-import recovery is still force-stopped at 30 seconds flat, output or not.

**A window program, or any program that prints nothing** is stopped after about 30 seconds, and the closing panel says
why that alone does not mean failure. REAL CI CAPTURE, run `51834370226`, job `160250298386` (`contract-uv` lane),
`contract-uv/tests/~selftest_launchcap_silent/~lc_console.log`:

```
Fri 12/25/2026 19:23:54.46 [INFO] EXE smokerun: testing dist\_selftest_launchcap_silent.exe
[INFO] Process ID 5680. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
Fri 12/25/2026 19:24:25.32 [WARN] EXE smokerun: exited -1 (non-zero)
Fri 12/25/2026 19:24:25.35 [STATUS] Run Status: TIMED OUT (hit the ~30s verification cap; the EXE was force-stopped, not necessarily broken)
```

```
============================================================
 SETUP COMPLETE -- WITH A CAVEAT
============================================================
 We packaged your app, but couldn't fully verify it runs as a
 standalone program. Your Python environment was set up and the
 packaging step completed without a fatal error.

 NOTE: this can happen for a GUI app, e.g. tkinter or PyQt, that opens its
 own window and prints nothing to the console -- that produces the exact
 same silence as a genuinely hung program, so we cannot tell them apart
 automatically. If a window appeared and worked normally, this caveat
 does not necessarily mean anything is wrong.
```

After the panel, the log line is:

```
Fri 12/25/2026 19:24:26.02 [WARN] REQ-016: Post-flight briefing printed; EXE unverified, advised direct run.
```

### Scenario 42: Argv passthrough (REQ-026) -- launch arguments through the bootstrapper

Extra arguments after the entry file on `run_setup.bat`'s own command line (up to 8) are forwarded
verbatim to the target program at every real launch site -- the cached-EXE fast path, the fresh EXE
verification, the no-EXE interpreter run, and the post-execution checkpoint's elective second run.
This is a documented, opt-in escape hatch (no detection or heuristics involved) for a program that
needs `--flag value`-style launch arguments to run correctly, on top of this bootstrapper's usual
zero-argument double-click flow.

**The postflight guidance a user sees after a successful EXE build** (Scenario 37's full panel
above shows this in context):

```
   Does your program need launch arguments (e.g. --input file.csv)? Run
   this bootstrapper again with them added after the entry file, e.g.
     run_setup.bat "<entry.py>" --input file.csv
   and they will be forwarded to your program during THIS setup run
   (up to 8 extra arguments). This does not change how a plain
   double-click of dist\<env>.exe launches it afterward -- for that,
   make a Windows shortcut to the .exe and add the arguments to its
   Target field, or launch it yourself from a Command Prompt.
```

**The equivalent guidance on the no-EXE path** (direct-interpreter-invocation form, part of
Scenario 43a's panel below):

```
   Need launch arguments? Add them directly after that command, e.g.
     "<python>" "<entry.py>" --input file.csv
```

Both are additive to the launch commands already shown in each panel, not a separate prompt --
matching this bootstrapper's general rule that env-var/CLI flags only ever add an opt-in path or
suppress an optional step, never gate a behavior the Prime Directive needs (see CLAUDE.md's
`[REQ-019]`).

The bootstrapper says that it forwards them (REAL CI CAPTURE, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298420` (`real` lane),
`real/tests/~selftest_launch_ledger_d/~ledger_d.log`):

```
Fri 12/25/2026 19:41:43.83 [INFO] REQ-026: extra launch argument(s) detected; they will be forwarded to your program at every launch.
```

### Scenario 43: Honest ambiguous-exit messaging (REQ-027)

Both panels below fire only when a verification run ends AMBIGUOUSLY -- the program exited with an
error, and no automatic repair (`--hidden-import` auto-recovery, the REQ-009 dependency-resolution
cascade) fixed it. Neither panel claims to know WHY: a bug in the program's own code, something
this bootstrapper missed, or an unresolved dependency are all indistinguishable from here, and both
panels say so plainly rather than guessing. This is messaging only -- `~bootstrap.status.json`
semantics, the process exit code, and consent-gate behavior are all unchanged.

Both are new enough (shipped, then refined once more for wording, entirely within this same
session) that no CI run has yet produced a console capture including the current wording -- both
quotes below are sourced directly from `run_setup.bat`, not a job log.

#### 43a. No-EXE path, interpreter also failed

Fires when BOTH PyInstaller and the Nuitka fallback fail to package the app outright, AND the
interpreter fallback that runs next (the only way left to run the program at all) also exits
non-zero -- the scenario Scenario 38a's own `execfail` sub-case would hit if its trivial stub script
didn't happen to exit cleanly. Source: `:print_no_exe_briefing`'s `:noexe_caveat` branch,
`run_setup.bat`:

```
============================================================
 NO STANDALONE .EXE -- AND WE CAN'T CONFIRM YOUR CODE RAN CLEANLY
============================================================
 We could not package your app into a double-clickable .exe
 (see the ERROR message above for why). We also just ran it
 directly via the prepared Python environment, and it exited
 with an error (see the [STATUS] line above) -- so we can't
 tell whether that's a bug in the Python code we tried to run
 or something this bootstrapper missed. Your environment and
 dependencies ARE still installed correctly; run it yourself
 below to see the full output.

 RUNNING YOUR APP (without an .exe) -- the most direct option
   "<python>" "<entry.py>"
   Need launch arguments? Add them directly after that command, e.g.
     "<python>" "<entry.py>" --input file.csv

 Want to try different arguments through the bootstrapper itself
 instead? Your already-installed environment is reused either
 way; it will just attempt the .exe build again too:
   run_setup.bat "<entry.py>" arg1 arg2

 KEEP these files with your project:
   requirements.txt  -- packages your app depends on
   runtime.txt       -- Python version pin

 SAFE TO DELETE to reclaim disk space:
   .*_env\ folders   -- environment directories
   ~* files          -- tilde-prefix work files (e.g. ~setup.log)
============================================================
```

The direct-run command stays the visually primary option (matches this panel's own established
preference for running the program directly over going back through the bootstrapper); the
bootstrapper-rerun mention is deliberately secondary and uses the real entry filename (`%HP_ENTRY%`
is reliably set by this point in the pipeline -- unlike Scenario 43b below).

When the interpreter run instead exits CLEANLY (the common case, and what Scenario 38a's own capture
shows), this panel's header and opening paragraph read differently -- plain "YOUR CODE RAN -- BUT
NO STANDALONE .EXE WAS PRODUCED", with no claim of an unconfirmed run -- but the rest of the panel
(launch commands, KEEP/SAFE TO DELETE lists) is identical either way.

REAL CI CAPTURE of the plain variant, run `51834370226` (commit `af8053b`, now part of `main`), job `160250298420`
(`real` lane), `real/tests/~selftest_pvw_builder_pyinstaller_nofallback/~pvw_builder_pyinstaller_nofallback_bootstrap.log` (a
test made PyInstaller fail and the fallback was switched off):

```
 YOUR CODE RAN -- BUT NO STANDALONE .EXE WAS PRODUCED
============================================================
 We could not package your app into a double-clickable .exe
 (see the ERROR message above for why), but your code ran
 successfully just now using the prepared Python environment.
 Your environment and dependencies ARE installed correctly.
```

```
Fri 12/25/2026 19:35:27.40 [WARN] REQ-016: Post-flight briefing printed; no EXE produced, advised direct interpreter run.
```

The caveat variant logs its own line instead (source excerpt, `[Extrapolated Branch]`):

```
[WARN] REQ-016: Post-flight briefing printed; no EXE produced, interpreter run also unverified.
```

#### 43b. Cached-EXE fast path, kept despite a non-zero exit

Fires when the fail-fast probe classifies a REUSED `dist\<env>.exe` (the top-of-file fast path,
before any provider/entry-file logic runs) as alive/healthy -- so it's kept, never
discarded-and-rebuilt -- and it later exits non-zero. Before this fix, this exact case had no
postflight signal at all beyond one `[WARN]` log line buried among other console output. Source:
`:print_fastpath_ambiguous_note`, `run_setup.bat`:

```
============================================================
 SETUP COMPLETE -- BUT WE CAN'T CONFIRM YOUR LAST RUN WORKED
============================================================
 Your existing standalone application was reused (dist\<env>.exe),
 and it exited with an error just now (see the [STATUS] line
 above) -- so we can't tell whether that's a bug in the Python
 code we tried to run, or something else. Your environment and
 dependencies ARE still installed correctly.

 RUNNING YOUR APP
   Double-click dist\<env>.exe to run it, or run it from a
   Command Prompt to see the full output.

 WANT TO TRY AGAIN? You do not have to start over from scratch --
   just run this bootstrapper again the same way you did before;
   your already-installed environment and built .exe are reused.

 WANT A FRESH BUILD instead (re-checks all dependencies from scratch)?
   Delete dist\<env>.exe and run this bootstrapper again.
============================================================
```

Its log line is (source excerpt, `[Extrapolated Branch]`):

```
[WARN] REQ-016: Post-flight note printed; cached EXE kept despite a non-zero exit after the fail-fast probe.
```

This panel is a PLAIN INFORMATIONAL PRINT, never a consent gate -- the cached-EXE fast path is
deliberately zero-friction for prompts (see README.md's "Fast path is the user's run
(frictionless)" bullet), and this doesn't violate that since it never asks a question.

**No entry filename appears anywhere in this panel, unlike 7a's rerun mention -- deliberately.**
`HP_ENTRY` is not set yet at the point the top-of-file fast path runs (it fires before
`:determine_entry` ever executes, since the cached EXE is self-contained and doesn't need the
original source filename to relaunch), so naming one here would show blank or stale text. The two
rerun options are worded to distinguish a genuinely different tradeoff instead: rerunning WITHOUT
deleting the EXE reuses it (via the same fast path that got the user here) with no promise about
whether it's actually faster overall, while deleting it first forces a full, slower, from-scratch
dependency check.

#### 43c. Argument hint after a failed check run (REQ-016.10 to REQ-016.13)

**What's tested:** `self.postflight.argshint` (`tests/selfapps_args_hint.ps1`, contract-uv lane) and `tests/test_args_hint.py`,
which replays the real lines of `:pfb_args_hint` on the stderr of real argparse and `input()` programs.

**Source:** REAL CI CAPTURE, run `50609759097`, job `156163217129` (`contract-uv` lane), files `tests/~selftest_argshint/~ah_args_console.log` and
`~ah_input_console.log` of the `test-logs` artifact. The first block is the hint of a bootstrap whose folder is named `args`, so
its EXE is `args.exe`; the two lines under `Your program printed:` are the program's own lines, read from its `~run.err.txt`.

The check run saves the program's output in `~run.out.txt` and `~run.err.txt`. The EXE check run also shows it on the console
while it runs, and so does the interactive interpreter run; the saved file lets the briefing repeat the lines that matter at
the place where the run is summed up, after many lines of setup output. When a line of `~run.err.txt` starts with `usage:`
(argparse, click, in any case) or with `EOFError`, both caveat briefings (`SETUP COMPLETE -- WITH A CAVEAT` and 43a's no-EXE
caveat) end their caveat text with one more note. It says first how to pass launch arguments through the bootstrapper
(Scenario 42), then quotes at most two of the program's own lines. It starts nothing and asks nothing, and with neither pattern
in the file nothing extra is printed. An argparse program with one required argument, started with none:

```
 NOTE: your program printed a usage message, so it may need launch arguments.
 To pass them, start this bootstrapper with them after your script:
   Usage: run_setup.bat "app.py" [arguments for your program]
 Your program printed:
   usage: args.exe [-h] infile
   args.exe: error: the following arguments are required: infile
 The rest of its error output is in ~run.err.txt.
```

A program that calls `input()`, which gets no keyboard in the check run of an automated start (the `EOFError` line is the
program's own, from its `~run.err.txt`):

```
 NOTE: your program waited for keyboard input and got none, so it stopped.
 If it can take its answers as launch arguments, start this bootstrapper with them after your script:
   Usage: run_setup.bat "app.py" [arguments for your program]
 Your program printed:
   EOFError: EOF when reading a line
 The rest of its error output is in ~run.err.txt.
```

Two more patterns (REQ-016.14 and REQ-016.15, from the `image_to_pdf_argv` and `excel_read_xlrd` real-world programs). These
two blocks are the replay of `tests/test_args_hint.py` on the real lines, not yet a Windows capture: a program that reads
`sys.argv[1]` and was started with nothing passed, and a program that opens an `.xlsx` with xlrd 2:

```
 NOTE: your program stopped on an IndexError of sys.argv, so it may need launch arguments, such as a file name.
 To pass them, start this bootstrapper with them after your script:
   Usage: run_setup.bat "app.py" [arguments for your program]
 If all it needs is a file, the EXE may already work: drop the file onto dist\argv.exe.
 Your program printed:
       filepath = sys.argv[1]
   IndexError: list index out of range
 The rest of its error output is in ~run.err.txt.
```

```
 NOTE: your program opens an .xlsx workbook with xlrd, and xlrd 2.0 and later read only .xls files.
 To read it, make xlrd==1.2.0 the only xlrd line in requirements.txt and run this bootstrapper again,
 or have the program read .xlsx with openpyxl or pandas, or save the workbook as .xls in Excel.
 xlrd 1.2.0 fails on Python 3.9 and later when the defusedxml package is installed; openpyxl and pandas do not.
 Your program printed:
   xlrd.biffh.XLRDError: Excel xlsx file; not supported
 The rest of its error output is in ~run.err.txt.
```

When an EXE was built, the usage note and the `sys.argv` note have one more line between the `Usage:` line and `Your program
printed:` (REQ-016.22, newer than the first capture above). Source excerpt, with `args` as the EXE's name:

```
 If all it needs is a file, the EXE may already work: drop the file onto dist\args.exe.
```

Dropping a file onto an EXE in Explorer starts it with that file as its only argument.

A program can also check for its file itself and print its usage line with `print()`, so to standard output, as the
`json_to_csv_drop` real-world program does (a downloaded `convert.py` that turns JSON into Excel). The hint then reads
`~run.out.txt` (REQ-016.21), but only when no pattern above matched and the program did not stop on a traceback. This block
is the replay of `tests/test_args_hint.py` with that program's line and names, not a Windows capture:

```
 NOTE: your program printed a usage message, so it may need launch arguments.
 To pass them, start this bootstrapper with them after your script:
   Usage: run_setup.bat "convert.py" [arguments for your program]
 If all it needs is a file, the EXE may already work: drop the file onto dist\json_to_csv_drop.exe.
 Your program printed:
   Usage: convert <input_file.json>
 The rest of its output is in ~run.out.txt.
```

The program's lines are printed from the file as they are, so a line with `&`, `|`, `<`, `>` or `%` in it shows as text. The
setup log gets `[INFO] REQ-016: argument hint printed after the failed check run (args).`, or `(input)`, `(argv)`, `(xlrd)`.

#### 43d. An EXE that loses what the program saves (REQ-016.25 to REQ-016.29)

**What's tested:** `self.saveddata.*` (`tests/selfapps_exe_saved_data.ps1`, contract-uv lane) and `tests/test_exe_saved_data.py`.

**Source:** source excerpt of `:pfb_saved_data_note`, filled in for a folder `C:\proj` that holds only `expense_tracker.py`. The
program is the expense tracker of the real-world programs: it keeps its data in `Path(__file__).parent / "expenses.json"`.

The person opens `dist\proj.exe`, adds an expense, reads that it was saved and closes the window. The next day the list is empty.
A one-file EXE unpacks itself into a temporary folder, `__file__` points there, and the folder is deleted when the program ends.

Before, the briefing was the one of a full success and nothing pointed at it:

```
============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\proj.exe

 RUNNING YOUR APP
   Double-click dist\proj.exe to run it.
```

Now it says so between the two:

```
============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\proj.exe

 NOTE: the .exe does not keep what your program saves.
   Line 25 of expense_tracker.py saves a file in the program's folder (from __file__, line 12 of expense_tracker.py).
   In the .exe that is a temporary folder, and it is deleted each time the program
   closes, so the file is gone the next time you open the .exe. To keep it, do one of these:
     - Run your program with Python instead of the .exe:
         "C:\proj\.uv_env\Scripts\python.exe" "expense_tracker.py"
     - Or change the program: put os.path.abspath(sys.argv[0]) in place of __file__ and
       import os, sys at the top, then run this bootstrapper again for a new .exe.
       The .exe then saves the file in the folder it is in.

 RUNNING YOUR APP
   Double-click dist\proj.exe to run it.
```

The same note is shown on every later start of `run_setup.bat` that reuses the EXE (Scenario 6), before the program starts and asks
for anything. A program that only reads files next to itself, one that saves to the folder it is started in, and one that already
looks for `sys.frozen` or `sys._MEIPASS` get no note. The program is read, not started, and not changed.

---

## Part X: Confirmed layered multi-mechanism recovery chain (real E2E evidence)

### Scenario 44: Full walkthrough -- cascade, warnfix, hidden-import recovery, and native-DLL bundling, all in one real run

**What's tested:** `self.layered_e2e.chain` (`tests/selfapps_layered_e2e.ps1`, `cache` lane,
non-gating). A single real app whose three declared dependencies (`pygrib`, `xlrd`, `colorama`)
happen to trigger four separate, independently-documented repair mechanisms (Scenarios 15, 17, 16,
and the native-DLL bundling loop covered in `docs/agent-interconnect.md`) back to back in one
continuous run, with no test-only failure injection anywhere in the chain -- every failure below is
a genuine consequence of what these three packages actually need on Windows.

**Source:** REAL CI CAPTURE, run `31264219121`, job `93119869344` (`cache` lane).

The run starts under uv (the default first provider), installs cleanly detected dependencies, then
hits its first real gap -- `pygrib` has no Windows wheel on PyPI:

```
[BOOT] REQ-009: Selected Python provider: UV.
[INFO] runtime.txt written: python-3.14.7
[INFO] pipreqs 0.4.13 installed successfully; using it for dependency discovery.
[WARN] uv pip install -r requirements.txt failed; some packages may be missing.
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] PyInstaller produced dist\_selftest_layered_e2e.exe
[INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically; cStringIO and StringIO (Python-2-only compatibility shims some packages still reference) are filtered out automatically too.
[REPAIR] missing modules detected; installing and rebuilding.
[INFO] Attempting to install: xlrd
[INFO] Installed: xlrd
[INFO] Attempting to install: pygrib
[WARN] Repair failed: pygrib
[WARN] One or more repair attempts failed
[INFO] Rebuilding standalone executable after warnfix -- this may take a minute or two...
[REPAIR] rebuild complete after warnfix.
```

When uv cannot unpack an old package archive (README REQ-005.7.1, PyPDF2 1.26.0 in the `merge_pdfs_pypdf2`
real-world program) and pip installs `requirements.txt` in its place, the window says so (REQ-005.7.5; text of
the lines, not a capture):

```
 NOTE: uv could not unpack an old package archive, so pip installed requirements.txt in its place.
 To install it again yourself: ".uv_env\Scripts\python.exe" -m pip install -r requirements.txt
```

When a uv setting keeps pip out (REQ-005.7.3), the window says why instead (REQ-005.7.6):

```
 NOTE: uv could not unpack an old package archive, and pip was not tried in its place because UV_OFFLINE configures uv.
 pip ignores uv's settings, so it could go online when uv works offline, or install a public package in place of a private one.
 To try it yourself, change the old pin in requirements.txt or run: ".uv_env\Scripts\python.exe" -m pip install -r requirements.txt
```

Warnfix (Scenario 17) genuinely fixed `xlrd` in the same round it genuinely failed on `pygrib` --
both outcomes are real, not staged. With one dependency still unresolved under uv, the cascade
(Scenario 15) offers, and is accepted -- but the CURRENT (still uv-built) EXE is verified once more
before the cascade actually switches providers, and it fails exactly as expected on the package
warnfix never resolved:

```
[WARN] REQ-009: warnfix left modules unresolved under provider uv.
[INFO] REQ-009: cascade candidate detected.

*** Some dependencies could not be installed under the current Python provider. ***

[INFO] REQ-009: cascade consent: accepted.
[INFO] REQ-009: cascade approved; will re-attempt under the next provider tier.
[INFO] EXE smokerun: testing dist\_selftest_layered_e2e.exe
ModuleNotFoundError: No module named 'pygrib'
[WARN] EXE smokerun: exited 1 (non-zero)
[HINT][HIDDEN_IMPORT] Hidden import likely missing: pygrib
[INFO] Entry smoke exit=1
[STATUS] Run Status: FAILED (Exit Code: 1)
[INFO] REQ-009: cascading provider uv to conda; re-attempting dependencies.
*** [INFO] Trying the next Python provider (conda) to resolve dependencies...
```

That `[HINT][HIDDEN_IMPORT]` line is the always-on diagnostic hint (`:exe_smokerun_hints`), not the
strict `--hidden-import` auto-recovery loop (Scenario 16) actually firing -- `pygrib` was never
successfully installed under uv (the warnfix repair attempt for it genuinely failed, above), and
that loop's own gate requires the target module to be genuinely installed in the build interpreter
before it will act (see "--hidden-import auto-recovery must stay STRICT" in
`docs/agent-lessons-learned.md`). It correctly declines here and lets the cascade handle it instead.

Conda-forge genuinely has a real Windows build of `pygrib` uv/PyPI don't -- the second dependency
install succeeds cleanly this time, and the bootstrapper rebuilds. But `pygrib`'s conda build
depends on a native library (`eccodes.dll`) that PyInstaller's own static analysis bundles the
compiled Python extension for, without ever discovering the separate DLL it links against -- the
native-DLL bundling loop reacts to PyInstaller's own build-time warning about this, catching it
BEFORE the rebuilt EXE is ever run for the first time under conda:

```
[BOOT] REQ-009: Selected Python provider: Conda (Portable).
[INFO] runtime.txt written: python-3.14.6
[INFO] pipreqs 0.4.13 installed successfully; using it for dependency discovery.
[INFO] Building standalone executable -- this may take a minute or two...
[INFO] PyInstaller produced dist\_selftest_layered_e2e.exe
[INFO] warnfix: some modules could not be automatically bundled (full list in ~warnfile.txt / ~setup.log); modules such as posix, fcntl, grp, pwd, resource, _scproxy, _posixsubprocess, collections.abc, and _frozen_importlib_external are expected on Windows and are filtered out automatically; cStringIO and StringIO (Python-2-only compatibility shims some packages still reference) are filtered out automatically too.
[REPAIR][DLL_BUNDLE] Bundling native DLL dependency: eccodes.dll (found at C:\Users\Public\Documents\Miniconda3\envs\_selftest_layered_e2e\Library\bin\eccodes.dll); rebuilding EXE (iter 1/3).
[REPAIR][DLL_BUNDLE] Native-DLL bundling complete (1 DLL(s) added); EXE will be re-verified next.
```

Bundling the DLL fixes `pygrib`'s own loading problem, but the FIRST time this rebuilt EXE actually
runs under conda, it exposes a SECOND, deeper gap: `pygrib`'s own compiled extension needs `numpy`,
invisible to PyInstaller's static scan the same way `pygrib` itself was under uv -- `--hidden-import`
auto-recovery (Scenario 16) reacts, and while fixing that, one of `pygrib`'s OWN submodules (pulled
in by the fix's own `--collect-submodules` pairing) turns out to need `pyproj`, which needs a SECOND
native DLL (`proj_9.dll`) never checked before this exact rebuild -- the bootstrapper's repair loops
hand off to each other across three more rounds, each a real, unstaged rebuild:

```
[INFO] EXE smokerun: testing dist\_selftest_layered_e2e.exe
ModuleNotFoundError: No module named 'numpy'
[WARN] EXE smokerun: exited 1 (non-zero)
[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=numpy --collect-submodules=numpy; rebuilding EXE (iter 1/3).
[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=pyproj --collect-submodules=pyproj; rebuilding EXE (iter 2/3).
[REPAIR][DLL_BUNDLE] Bundling native DLL dependency: proj_9.dll (found at C:\Users\Public\Documents\Miniconda3\envs\_selftest_layered_e2e\Library\bin\proj_9.dll); rebuilding EXE (iter 1/3).
[REPAIR][DLL_BUNDLE] Native-DLL bundling complete (1 DLL(s) added); EXE will be re-verified next.
[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=colorama --collect-submodules=colorama; rebuilding EXE (iter 1/3).
[REPAIR][HIDDEN_IMPORT] EXE verified after hidden-import recovery.
```

That last line -- `colorama` -- is the third declared dependency, imported only via
`importlib.import_module` in this app's own source, so it was never visible to PyInstaller's
static analysis until the `pyproj`/DLL fix let the app get far enough to actually hit that import.
With every gap now resolved, the EXE finally verifies clean and the run completes normally:

```
[INFO] EXE smokerun: exited 0 (ok)
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)

*** Verification finished -- see the Run Status above. ***
*** You can run your program again now via the interpreter as an extra diagnostic check. (Optional) ***
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your app is ready. ***
*** Want to build an optimized version too? It takes a bit longer to build right now, ***
*** but it starts up more reliably on Windows and runs faster once it is built. (Optional, safe to skip) ***
[INFO] Optimized build: declined.

============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\_selftest_layered_e2e.exe

 RUNNING YOUR APP
   Double-click dist\_selftest_layered_e2e.exe to run it.
   You can also run it directly via the interpreter at any time:
     "C:\Users\Public\Documents\Miniconda3\envs\_selftest_layered_e2e\python.exe" "app.py"
```

**When the DLL repair cannot finish.** A warning for a DLL that the conda environment does not hold is noted and
skipped. REAL CI CAPTURE, run `51834370226`, job `160250298498` (`conda-full` lane),
`conda-full/tests/~selftest_warnfix_real/~warnfix_real_bootstrap.log`:

```
Fri 12/25/2026 19:22:10.89 [INFO][DLL_BUNDLE] Detected native-DLL warning for 'impi.dll' but could not locate a matching file under the conda env's Library\bin; skipping.
```

The other ways it stops (source excerpt, `[Extrapolated Branch]`): no repair for a Nuitka-built EXE or for a provider
other than conda, a rebuild that fails or leaves no EXE, and the limit of three added DLLs:

```
[INFO][DLL_BUNDLE] Detected native-DLL warning for '<dll>'; skipping repair: dist\<env>.exe was built via the fallback build system (Nuitka), which has its own DLL discovery mechanism, not this PyInstaller-specific repair.
[INFO][DLL_BUNDLE] Detected native-DLL warning for '<dll>'; native-DLL bundling repair for the EXE requires the conda provider (current provider: <provider>); skipping.
[ERROR][DLL_BUNDLE] PyInstaller rebuild failed while bundling native DLL dependency: <dll>; the previous build may no longer be valid.
[ERROR][DLL_BUNDLE] PyInstaller did not produce dist\<env>.exe while bundling native DLL dependency: <dll>.
[WARN][DLL_BUNDLE] Native-DLL bundling reached its 3-attempt cap with another native-DLL dependency still detected (first seen: '<dll>'); <count> DLL(s) were bundled, but at least one more remains unbundled -- the EXE may still fail to load it.
```

If the EXE then fails its check run, the closing panel names the library (source excerpt, `[Extrapolated Branch]`; one of
the three, for a repair that did not run, one that ran and did not fix it, and one that fixed it):

```
 NOTE: a missing native library (<dll>) was detected while
 packaging your app as a standalone EXE, but no automatic repair for it ran
 during this build. This may or may not be related to the caveat above.

 NOTE: a missing native library (<dll>) was detected while
 packaging your app as a standalone EXE, and an automatic repair was attempted
 but did not fully resolve it. This may be related to the caveat above.

 NOTE: a missing native library (<dll>) was detected while
 packaging your app as a standalone EXE and was automatically repaired; it is
 likely not the cause of the caveat above.
```

**Why this run matters beyond any single mechanism**: every other scenario in this document proves
ONE repair mechanism works in isolation. This is the only real capture in this repo's CI history
showing all four -- provider cascade, warnfix, `--hidden-import` recovery, and native-DLL
bundling -- genuinely handing off to each other within a single bootstrap run, each one's own fix
exposing the next real gap underneath it, exactly the way a beginner's own unpredictable dependency
tree could in practice. A user hitting this exact chain would see roughly nine total rebuild
attempts across two Python providers over about ten minutes of unattended waiting, then a normal
"SETUP COMPLETE" panel with no indication anything unusual happened -- everything above the final
panel is diagnostic detail this document surfaces for review, not something a real user needs to
read or understand.

---

## Part XI: Questions after a failed run (last-chance offer and window question)

### Scenario 45: The last-chance offer after a failed run, and the window question

**What's tested:** the questions the bootstrapper asks when the check run of a new EXE ends with an error or
is stopped, and what each answer changes. `tests/selfapps_lastchance.ps1` holds the rows. On the `real` lane:
`self.lastchance.worked` (answer W keeps the build and starts nothing), `.errline` (an error line that holds
`< > & | % ^` is shown intact), `.enter` (a bare Enter at the real prompt means neither), `.risk` (README
REQ-018.25: the Miniconda choice says the program runs once more), `.choices` (README REQ-018.23: the eight
lines of the offer below appear exactly once, in order, directly one after the other), `.checkpoint_ok` and
`.exit0` (no offer when there is nothing left to ask). On the `uv` lane: `.timeout`, `.cascade`,
`.cascade_again`, `.conda_yes` and `.conda_enter` (the question after `[C]`, answered yes and with a bare
Enter) and the four `.window_*` rows (yes, a bare Enter, an automated run, a program that ends by
itself). The memory that a pass under Miniconda leaves behind is `self.provider.remember`
(`tests/selfapps_provider_memory.ps1`, `uv` lane, README REQ-009.9 and REQ-009.10), and the same pass after
both builds failed under uv is `self.provider.remember_after_error` (README REQ-009.26).

**Source:** source excerpts of `:last_chance_offer`, `:provider_cascade`, `:exe_smokerun_hints` and the
provider-memory subroutines in `run_setup.bat`, in the order the batch file prints them -- not job logs. Every
prompt line that waits for an answer, and every answer typed after one, is `[Extrapolated Branch]`. The error
line in the examples (`RuntimeError: the instrument is not connected`) is an illustration, and the program's
own traceback, which the check run prints live just above the first `[WARN]` line of the first block, is left
out.

A check run of the new EXE can end three ways that matter here: it exits 0 (nothing is asked), it ends with
an error, or it prints nothing and is stopped after about 30 seconds. The first block is the end of a run
that ended with an error, exit code 1, on the first Python provider (uv). The two `[HINT]` lines are the
closing note of Scenario 31, and the repair-loop line is what the loop says when the error names no package
that could be installed. The checkpoint comes first, as in Scenario 5:

**The end of the failed check run** (source excerpt, the prompt line is `[Extrapolated Branch]`):

```
[WARN] EXE smokerun: exited 1 (non-zero)
[INFO] Repair loop: the error of the check run names no installed package, so your program is not started again and the EXE is not rebuilt.
[HINT][RUNTIME_MISMATCH] A standalone EXE and the Python interpreter often behave differently, so this failure does not by itself mean a problem with the bootstrapper or with your program.
[HINT][RUNTIME_MISMATCH] Common causes are a data file or module that the EXE does not contain, or a dependency problem in the environment.
[INFO] Entry smoke exit=1
[STATUS] Run Status: FAILED (Exit Code: 1)

*** Verification finished -- see the Run Status above. ***
*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***
*** A second run repeats whatever your program does, such as changing files or sending messages, so say no if running it twice could cause harm. ***
  Run again via the interpreter now? [Y/N] _
```

Answering `n` prints the checkpoint's decline line, and then the last-chance offer follows, with the last line
of the program's error output in the middle of it:

**The offer** (source excerpt, the prompt line at the end is `[Extrapolated Branch]`):

```
[INFO] REQ-018: post-execution checkpoint (exe): declined (run footprint stays at one execution).

*** Your program stopped with an error, exit code 1. ***
*** The last line of its error output was: ***
  RuntimeError: the instrument is not connected
[INFO] Last chance: the last line of the error output follows.
*** It may still have worked, or it may need a different Python provider. ***
*** W and N only change the closing summary. Nothing is saved for later runs. ***
***   [W] It worked. ***
***   [R] Run your program once more with Python, then choose again. Skip it if running it twice could cause harm. ***
***   [C] Try again with Miniconda. This downloads it if needed and runs your program once more. ***
***       If it works there, later runs that set up the environment again start with Miniconda. ***
***       Do not choose it if running it twice could cause harm. ***
***   [N] It didn't work, or I'm not sure. This is the default. ***
  Your choice, W or R or C or N [N]: _
```

The `[INFO] Last chance: the last line of the error output follows.` line is printed after the error line it
announces. The error line is the last non-blank line of the program's own error output, cut at 200
characters, with every character that is not printable ASCII shown as `?` (README REQ-018.24); when the
program printed no error text, the offer is shown without the lines about it. The offer has no time limit:
it waits for an answer, and only the first letter of the answer is read. Keys pressed while the program ran
are discarded just before the question is read, so a stray Enter cannot answer it (README REQ-018.42).

**What each answer does** (README REQ-018.23, REQ-018.25, REQ-018.27, REQ-018.40 and REQ-018.41):

- `W` keeps this build and finishes the run normally: the closing panel is the plain `SETUP COMPLETE` one,
  with a note of the exit code and that you said it worked, instead of `SETUP COMPLETE -- WITH A CAVEAT`. No
  setting or file is written, so the next run asks again if the program fails again.
- `R` runs your program once more through the environment's Python, with no time limit, so you can watch
  it, then says how that run ended and asks the same question again. The first run's exit code stays the
  result of the check. Like the checkpoint, it repeats whatever your program does.
- `C` is the only answer that changes a later run. It runs your program once more, so it is not for a program
  that could do harm when it runs twice. The bootstrapper downloads and installs Miniconda if it is not
  installed yet, builds again under it, verifies the new build and asks the usual questions for it. If the
  new build passes there, a later run in this folder that sets up the environment
  again starts with Miniconda (the memory is described below); if it fails there too, the offer is not shown
  a second time, and the run asks the one question described at the end of this scenario.
- `N`, a bare Enter or any other answer keeps this build, ends with the `SETUP COMPLETE -- WITH A CAVEAT`
  panel and is the default.

**Answer W** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your choice, W or R or C or N [N]: w
[INFO] Last chance: you said it worked; keeping this build. Pass type: user_confirmed.
```

The run then ends with the plain panel, which carries the note (source excerpt; `myapp` stands for the
folder's name):

```
============================================================
 SETUP COMPLETE
============================================================
 Your standalone application is ready:
   dist\myapp.exe
   Note: the verification run exited with code 1, and you said it worked.
```

When the build made no EXE and the program was checked through Python instead, the plain no-EXE panel
(`YOUR CODE RAN -- BUT NO STANDALONE .EXE WAS PRODUCED`) carries the same note.

**Answer R, then N** (source excerpt, the typed answers are `[Extrapolated Branch]`; the program's own output
of the second run, printed live above the `Entry smoke exit=` line, is left out). The two lines in the middle are
the same run report as after the checkpoint's run (Scenario 5):

```
  Your choice, W or R or C or N [N]: r
[INFO] Last chance: running your program once more with Python, as you asked.
[INFO] Entry smoke exit=0
[STATUS] Run Status: SUCCESS (Exit Code: 0)
[INFO] Last chance: the run with Python exited with code 0.

*** Your program ran with Python and exited with code 0. Choose from the list above. ***
  Your choice, W or R or C or N [N]: n
[INFO] Last chance: neither; keeping this build.
```

A run with Python that ends cleanly after the EXE failed usually points at the packaging, for example a data
file the EXE does not contain, rather than at your program.

**Answer N** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your choice, W or R or C or N [N]: n
[INFO] Last chance: neither; keeping this build.
```

**Answer C** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your choice, W or R or C or N [N]: c
[INFO] Last chance: cascade approved; will re-attempt under the next provider tier, conda.
[INFO] REQ-009: cascading provider uv to conda; re-attempting dependencies.
*** [INFO] Trying the next Python provider (conda) to resolve dependencies...
[INFO] Installing Miniconda into "C:\Users\Public\Documents\Miniconda3"...
```

When Miniconda is already installed, the `Installing Miniconda` line is not printed and the new build starts
at once. When Miniconda cannot be installed, the run says so and keeps the build it already has:

**Miniconda could not be installed** (source excerpt):

```
[WARN] REQ-009: cascade to conda unavailable (Miniconda not installed); keeping current build.
```

An automated run has nobody to answer. README defines it as a run with `HP_NONINTERACTIVE` or
`HP_CI_LANE` set, and every CI run sets the last one. It still prints the checkpoint lines and the whole
offer, and then resolves the offer to neither without waiting:

**The end of the offer in an automated run** (source excerpt):

```
***       Do not choose it if running it twice could cause harm. ***
***   [N] It didn't work, or I'm not sure. This is the default. ***
[INFO] Last chance: automated run, no question asked; keeping this build.
```

A run started by hand with its console input closed is not an automated run, because none of those three
words is set: it prints the prompt, waits for an answer, reads none and takes the empty answer as `N`, which
is the `[INFO] Last chance: neither; keeping this build.` line shown above.

**When the offer is not shown.** A run that exits 0 asks nothing and leaves no line. A failed run that the
offer cannot help prints one line and asks nothing. The reason is one of `provider` (the run is not on the uv
provider, or Miniconda was already tried; a program that fails under Miniconda too is not shown the offer a
second time and gets the Miniconda question at the end of this scenario instead), `cascade_approved` (the early provider question already approved the cascade),
`runtime_install` (the missing-package question was already asked for this run) and `checkpoint_ok` (the
interpreter run you agreed to at the checkpoint passed, which points at the packaging and not at the
environment); README REQ-018.26.

**A failed run that the offer cannot help** (source excerpt):

```
[INFO] Last chance: not offered (checkpoint_ok).
```

**Remembering Miniconda.** When the new build passes under Miniconda after uv failed, a small file named
`~provider.state.json` is written in the program's folder and the run says so near its end (README REQ-009.9). A later run in this folder that sets up the environment again starts
with Miniconda and says so at its beginning (README REQ-009.10 and REQ-009.11), with the way back in both
lines: delete that file. A run that only reuses a still fresh cached EXE sets nothing up, so it neither
reads the file nor prints either line. An error that an earlier step under uv recorded, for example both
builds failing before the offer, does not stop the file: when the build under Miniconda passes, the file is
written and the run ends as a success, with one more line that says why (README REQ-009.26). An error on the
Miniconda attempt itself still leaves the file unwritten, and the run then ends with the error uv left.

**After a pass under Miniconda** (source excerpt):

```
[INFO] Provider memory: conda worked for this program after uv did not, so the next run will start with conda. To go back to the normal order, delete ~provider.state.json in this folder.
```

**After a pass under Miniconda in a run that had an error under uv** (source excerpt; the second line comes
just before the memory line above):

```
[INFO] This run had an error under uv, and your program works under Miniconda, so the run ends as a success. The uv error is in ~setup.log.
```

**The next run in that folder** (source excerpt):

```
[INFO] Provider memory: starting with conda, the provider that worked for this program last time. To go back to the normal order, delete ~provider.state.json in this folder.
```

Three rarer cases have one line each. A file the bootstrapper cannot read is ignored and kept:

**A file that cannot be read** (source excerpt):

```
[WARN] Provider memory: ~provider.state.json is not in a form this bootstrapper reads. Ignoring it and using the normal order. Delete the file to remove this message.
```

A remembered provider whose Miniconda has since been removed is forgotten:

**Miniconda was removed** (source excerpt):

```
[INFO] Provider memory: conda was remembered, but Miniconda is no longer installed. Cleared ~provider.state.json and using the normal order.
```

And a memory that cannot be written costs only the next run's head start:

**The file could not be written** (source excerpt):

```
[WARN] Provider memory: could not write ~provider.state.json; the next run will start with uv again.
```

**The window question.** A program that prints nothing is stopped by the check after about 30 seconds, and
a program with a window looks exactly like that. On the first provider (uv) the run only reports
`TIMED OUT` and asks nothing. After the offer above sent the run to Miniconda, the same silent stop raises
one question (README REQ-018.28, REQ-018.30 and REQ-018.31); a program that ended by itself, with exit code
-1 included, is not asked about, because nothing stopped it.

**The window question** (source excerpt, the prompt line at the end is `[Extrapolated Branch]`):

```
*** Your program printed nothing, so the check stopped it after about 30 seconds. ***
*** A program with a window prints nothing in this console, so that alone does not mean it failed. ***
*** Did it open and work? [y/N] ***
  Your answer, Y or N [N]: _
```

Keys pressed while the program ran are discarded just before the question is read, so a stray Enter cannot
answer it (README REQ-018.45).

Only an explicit yes counts (README REQ-018.29). A yes keeps the build and counts as a pass for the memory
above, so a later run in this folder that sets up the environment again starts with Miniconda. Anything
else, a bare Enter included, keeps the build, records nothing and is the default:

**Answer Y** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your answer, Y or N [N]: y
[INFO] Last chance: you said the window opened and worked; keeping this build. Pass type: user_confirmed.
```

**Answer N** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your answer, Y or N [N]: n
[INFO] Last chance: window not confirmed; keeping this build.
```

An automated run prints the three question lines, asks nothing and says so:

**The window question in an automated run** (source excerpt):

```
[INFO] Last chance: automated run, no window question asked.
```

**The question after `[C]`.** The new build under Miniconda can still end with an error. The offer is not
shown a second time, so the run asks one question instead (README REQ-018.49 to REQ-018.52): only when the
cascade from uv reached this build, it ended with an exit code other than 0 or -1, and no step of the Miniconda
attempt itself failed. A program that was stopped for printing nothing gets the window question above instead.
The rows are `self.lastchance.conda_yes` and `.conda_enter` (`uv` lane).

**The Miniconda question** (source excerpt, the prompt line at the end is `[Extrapolated Branch]`):

```
*** Your program stopped with an error under Miniconda, exit code 1. ***
*** Did it work anyway? If yes, later setups start with Miniconda. [y/N] ***
  Your answer, Y or N [N]: _
```

There is no time limit, the default is no, and keys pressed while the program ran are discarded just before the
answer is read. Only an explicit yes counts: it keeps the build, counts as a pass for the memory above (so the
memory line above is printed near the end of the run), and the run ends with the plain panel and the note of the
exit code, like `W`.

**Answer Y** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your answer, Y or N [N]: y
[INFO] Last chance: you said it worked under Miniconda. Pass type: user_confirmed.
```

**Answer N** (source excerpt, the typed answer is `[Extrapolated Branch]`):

```
  Your answer, Y or N [N]: n
[INFO] Last chance: not confirmed under Miniconda; nothing is changed.
```

An automated run prints the two question lines, asks nothing and says so:

**The Miniconda question in an automated run** (source excerpt):

```
[INFO] Last chance: automated run, no Miniconda question asked.
```

**Why the offer spells all this out**: the answers do not all change a later run. `W` ends this run with the
summary of a verified build and remembers nothing (README REQ-018.40), `R` runs the program once more and
asks again (REQ-018.41), `N` changes nothing, and only `C` changes what a later run starts with, and only
when the program then works under Miniconda, by the check or by your yes to the question after `[C]`. The offer says which, so that a reader who is unsure does not
have to guess that `W` stores something.

---

## Part XII: A project laid out as a package (change 6)

### Scenario 46: A `__main__.py` further down, and an entry file that belongs to a package

**What's tested:** `self.empty_repo.deep_main_hint`, `.deep_main_hint_neg`, `.deep_main_hint_pkg`,
`.deep_main_hint_pkg_nested`, `.deep_main_hint_pkg_scripts`, `.deep_main_hint_pkg_here`, `.deep_main_hint_pkg_two`
and `.deep_main_hint_pkg_badname` (`tests/selftest.ps1`), `self.preflight.package` and its `.launcher`, `.starter`,
`.above` and `.keep` rows (`tests/selfapps_preflight.ps1`), `tests/test_package_gate.py`, and the `PackageHint`
classes in `tests/test_preflight_check.py`.

**Source:** source excerpts of `:check_deep_main_hint` and `:package_gate`, with the text `tools/package_gate.py`
prints and the tests above pin. Not yet replaced by a real CI capture; swap in the capture once the rows have run
green.

**46a. No Python files at the top, a `__main__.py` further down.** A markitdown checkout keeps its entry
at `packages\markitdown\src\markitdown\__main__.py`. With `run_setup.bat` at the root there are no
top-level `.py` files, so the run still ends gracefully with `no_python_files` and exit code 0, and now
names the shallowest `__main__.py` up to five folders down. It skips `.git`, `dist`, `build`, folders that
start with `~` or `.`, `venv`, `env`, `node_modules`, `__pycache__` and any folder holding `pyvenv.cfg` or
`conda-meta`.

That folder holds `__init__.py`, so it is a Python package, and Python can only start a package from the folder
above it (its own imports fail from inside). The hint names that folder (REQ-002.35):

```
No Python files detected; skipping environment bootstrap.
[INFO] No Python files detected; skipping environment bootstrap.
Hint: found a Python package that can be run, at:
  packages\markitdown\src\markitdown\__main__.py
Copy run_setup.bat into this folder, then run it there:
  packages\markitdown\src
That is the folder ABOVE markitdown, not inside it.
[INFO] REQ-002: found a __main__.py up to five folders down and named it in the hint.
```

A run there makes `run_markitdown.py` and starts it (the third case below). That answer is given only where it
works: no `.py` file of its own in that folder, and this package the one folder in it that holds `__init__.py` and
`__main__.py`, directly below it. Otherwise the hint says setup cannot start the package by itself
(REQ-002.36), for example a `proj` folder that has its own `setup.py` next to the package `pkg`:

```
Hint: found a Python package that can be run, at:
  proj\pkg\__main__.py
Setup can't start this package by itself. Its README or website says how to start it.
To run it with setup, save a .py file that starts it, and a copy of run_setup.bat, in:
  proj
Then run there: run_setup.bat followed by that file's name.
```

and a package directly below this folder whose name setup's launcher does not take (`my-tool`: with a hyphen it is
not a Python identifier):

```
Hint: found a Python package that can be run, at:
  my-tool\__main__.py
Setup can't start this package by itself. Its README or website says how to start it.
To run it with setup, save a .py file that starts it in this folder, then run:
  run_setup.bat followed by that file's name
```

A `__main__.py` in a folder with no `__init__.py` is not a package and keeps the plain hint:

```
Hint: found a file named __main__.py further down, at: src\tool\__main__.py
A __main__.py file usually starts a program. Copy run_setup.bat into that file's folder, then run it again.
```

When an immediate subfolder holds `.py` files too, the one-folder hint (`Hint: found .py file(s) in a
subfolder, ...`) prints first and this one follows it. A subfolder that is itself a runnable package (it holds
both `__init__.py` and `__main__.py`) is not named by that first hint: moving `run_setup.bat` next to those
scripts could not start them.

**46a, second case: the command is named only in `pyproject.toml` (REQ-002.29).** A pyjokes checkout has no
`.py` file at the top and no `__main__.py` anywhere: its code is the `pyjokes` package, with dot imports, and
its command is declared in `pyproject.toml` as `pyjokes = "pyjokes.cli:main"` under `[project.scripts]`.
When that table names exactly one target and its package is a folder here with an `__init__.py`, the run
writes `run_pyjokes.py` (`import sys`, `from pyjokes.cli import main as _pvw_entry`, `sys.exit(_pvw_entry())`),
counts it, and goes on as it does for one dropped file, so none of the hints above prints (rows
`self.entry.pyproject_script` and its `.two`, `.comment` and `.quotes` controls in `tests/selfapps_entry.ps1`; source
excerpt of `:pyproject_launcher`):

```
[INFO] REQ-002.29: no .py file here, but pyproject.toml names one command for this package (pyjokes.cli:main), so run_pyjokes.py was made to start it; the EXE is built from that file.
[INFO] Python file count: 1
```

The file stays in the folder, so the next run uses it like any other `.py` file. With two different targets, a
command line in another spelling (single quotes, for example) or an inline table, nothing is written
and the run ends with the hints above.

**46a, a program in a `src` folder (REQ-002.41).** The Python Packaging User Guide puts the package into `src`, next to `pyproject.toml`. Before, the
window named the package folder itself (`src\greeter`) or a `tests` folder, and the program cannot start from either. When setup could start it from
`src`, these lines take the place of the hints above (rows `self.srchint.*` in `tests/selfapps_src_hint.ps1`; source excerpt of `:check_src_hint`). A
line about `requirements.txt` or `runtime.txt` shows only when that file is there, the one about other files only when `requirements.txt` names one:

```
No Python files detected; skipping environment bootstrap.
[INFO] No Python files detected; skipping environment bootstrap.
Hint: your program is in the folder src, and this script only starts a program in its own folder.
  1. Copy run_setup.bat into the folder src.
     Copy pyproject.toml there too. It lists what the program needs.
     Copy requirements.txt there too. It lists what the program needs.
     It points to other files, in lines with -r or -c. Copy those too, into the same subfolders of src.
     Copy runtime.txt there too. It names the Python version.
  2. Open the folder src and start run_setup.bat there.
[INFO] REQ-002: found a package in the folder src that this script can start from there.
```

**46a, third case: a package started with `python -m` (REQ-002.31).** Real Python's site checker (`site_checker_pkg`)
has no `.py` file at the top and no `pyproject.toml`: its program is the `rpchecker` package, whose `__main__.py`
imports `rpchecker.checker` by the package name. When exactly one folder here holds both `__init__.py` and
`__main__.py`, and its name can be imported, the run writes `run_rpchecker.py` (`import runpy`, a never-called
`_pvw_bundle` that imports `rpchecker.__main__` so PyInstaller bundles the package, and
`runpy.run_module("rpchecker", run_name="__main__", alter_sys=True)`), counts it, and goes on as for one dropped
file, so the `__main__.py` hint above does not print (rows `self.entry.package_main` and its `.two` control in
`tests/selfapps_entry.ps1`; source excerpt of `:package_main_launcher`):

```
[INFO] REQ-002.31: no .py file here, but the package folder rpchecker has a __main__.py, so run_rpchecker.py was made to run it as python -m rpchecker does; the EXE is built from that file.
[INFO] Python file count: 1
```

With two such packages, or one beside a package folder whose name is not an ASCII identifier or is a keyword,
nothing is written and the run ends with the hints above. A program that needs its options
to do anything, as `rpchecker` does (`-u` or `-f`), still gets them after the launcher's name on a later run
(Scenario 42): `run_setup.bat run_rpchecker.py -f sample-urls.txt`.

**46b. The entry file belongs to a package.** Run from inside the `markitdown` folder, the entry is
`__main__.py`, which has `from .__about__ import __version__` near the top. Python can never start such a file from
its own folder, so setup says so before it installs any of the program's packages, and asks (README REQ-021.8 to
REQ-021.14):

```
*** This program can't start from this folder. ***
*** If setup went on, it would be sure to fail. ***
  __main__.py is part of the "markitdown" package. Line 4 is:
      from .__about__ import __version__
  The dot means "from my own package", and Python can only follow it
  when the program is started from the folder ABOVE "markitdown".

What it needs:
  1. A small starter file, C:\Work\src\run_markitdown.py,
     with these lines:
         from markitdown.__main__ import main
         main()
  2. A copy of run_setup.bat next to it, in C:\Work\src
  3. Setup run from there: run_setup.bat run_markitdown.py

Why a starter file? "python -m markitdown" also works once the packages it
needs are installed, but you'd have to type it in the right folder each
time, and an EXE can't be built from it. The starter file stays for later
runs and for the EXE.

Good to know: setup in C:\Work\src puts its log, Python
environment and EXE there, writes or updates requirements.txt, and reads
the .py files in and under that folder to decide which packages to install.
  It also holds: old_project, test.py
  Setup may install packages for those too.
  It does not read C:\Work\pyproject.toml
  To use its list, copy it there before setup runs.

  [A] Do steps 1, 2 and 3 for me.
  [S] Do step 1 only. I'll do 2 and 3.
  [N] Do nothing. I'll do all three. This is the default.
  None of these changes your package's own files.

  Your choice, A or S or N [N]: _
```

The `It also holds` lines show only when the folder above has other `.py` files, or folders with some in them. The
`It does not read` lines show only when that folder has no `requirements.txt` and no `pyproject.toml`, and the package
folder or the folder one further up has one. When the entry file itself holds a PEP 723 package list, the new run would
not see that either, because it reads the starter file, so the screen adds:

```
  It does not read the # /// script list in __main__.py
  To use that list, copy it into run_markitdown.py before setup runs.
```

To do that, answer S, paste the block at the top of the starter file and do steps 2 and 3. `None of these changes your package's own files.` is about the choices:
by then setup has already put its own working files (`~setup.log`, `.uv_env`) in the package folder.

**Answer A** writes both files, ends this run and starts setup in the folder above, with the same program arguments.
What follows on the screen is that new run from its first line, and it ends with the note of 46c:

```
*** Ready in C:\Work\src: run_markitdown.py, run_setup.bat ***
[INFO] Package folder: setup starts again in the folder above, with run_markitdown.py. Its log and its result are in that folder.
```

**Answer S** writes the starter file and stops:

```
*** Ready in C:\Work\src: run_markitdown.py ***
[INFO] Package folder: step 1 is done. Steps 2 and 3 above are yours to do.
[INFO] REQ-021: stopped here. None of your program's packages were installed and no EXE was built.
```

**Answer N, a bare Enter, or anything else** changes nothing. The whole answer counts, so `Anything` is not A:

```
[INFO] Package folder: nothing was changed. The steps are listed above.
[INFO] REQ-021: stopped here. None of your program's packages were installed and no EXE was built.
```

An automated run shows the same screen, does not wait and does the same as N:

```
[INFO] Package folder: automated run, no question asked; nothing was changed.
[INFO] REQ-021: stopped here. None of your program's packages were installed and no EXE was built.
```

If the folder above cannot be written, setup leaves nothing behind there and says so. It says the same, with
`a different run_markitdown.py is there` in the brackets, when another file of that name turned up while the question was
open:

```
*** Could not write in C:\Work\src (Permission denied). Nothing was changed there. ***
[WARN] Package folder: setup could not do that. The steps above are yours to do.
[INFO] REQ-021: stopped here. None of your program's packages were installed and no EXE was built.
```

**When setup leaves choices out.** Nothing in the folder above is ever replaced. With a different `run_setup.bat` there,
step 2 adds `A different one is there. Replace it only if this one is newer.`, A is left out and the question is
`Your choice, S or N [N]:`. With a different `run_markitdown.py` there, step 1 adds `A different file of that name is
there, and setup does not replace it.` and there is no question. The same holds when a name has to change first
(`1. Rename the folder "my-app" to "my_app". A name that Python can import holds only letters, digits and underscores.`)
or when the folder above is the top folder of a drive (`1. Move the "markitdown" folder into a new folder.`):

```
*** Setup can't do these steps for you here, so they are yours to do. ***
[INFO] REQ-021: the entry file belongs to a package; showed the steps, no question asked.
[INFO] REQ-021: stopped here. None of your program's packages were installed and no EXE was built.
```

**Which starter lines.** `main()` is used only when the file has a top-level `main()` that takes no arguments, nothing
else in the file calls `main()` or tests `__name__`, and the file either has no startup block or ends with
exactly `if __name__ == "__main__":` followed by one `main()` call. Otherwise the starter file has three lines:
`import runpy`, `def _pvw_bundle(): import <package>.<module> as _pvw_main` (never called; it lets PyInstaller find the
package for the EXE) and `runpy.run_module("<package>.<module>", run_name="__main__", alter_sys=True)`, which runs the
file's own startup block. For a nested package (`outer\inner\cli.py` with `from ..shared import VALUE`) the starter
names the whole path, `outer.inner.cli`, and goes in the folder above `outer`. The `Line` row shows the import as Python
reads it, not the whole source line, so a comment on that line stays out of the log. The check looks only at top-level
statements: a dot import inside `try:`, an `if` block or a function shows no screen, and neither does a file that sets
its own `__package__`. If the check cannot finish, the run goes on:

```
[WARN] REQ-021: the check for a package's entry file could not finish; continuing without it.
```

If the check did find a package and only the screen fails, the run stops all the same, because going on is sure to fail:

```
*** This file belongs to a Python package, so it can't start from this folder. ***
*** Start it from the folder ABOVE the package, as its README or website says. ***
[WARN] REQ-021: the entry file belongs to a package, but setup could not list the steps that start it.
[INFO] REQ-021: stopped here. None of your program's packages were installed and no EXE was built.
```

**46c. The end of a run that used a starter file (README REQ-016.20).** When the entry is `run_<name>.py` with a folder
`<name>` next to it, whether you wrote it or setup did (46a or 46b), both briefings add this after the commands that run
the program:

```
 NOTE: your program is a package, and a package often needs to be told
 what to do. If it printed an error, or seemed to wait, that may be why.
   See its options:  run_setup.bat "run_markitdown.py" --help
   Then add yours:   run_setup.bat "run_markitdown.py" report.pdf
 Not every package has --help. Its README or website lists the options,
 and any other programs it needs.
```

---

## Part XIII: Packages a program asks for while it runs (the runtime install offer)

### Scenario 47: A program that names a missing module while it runs, and the one question that follows

**What's tested:** what the console says when a program that ends with exit code 0 still printed
`ModuleNotFoundError` while it ran, and what the one question that follows changes. README REQ-018.10 to
REQ-018.22 and REQ-018.37, with REQ-018.9 for an automated run. `tests/selfapps_runtime_modnotfound.ps1`
(`real` lane): `self.runtime.modnotfound` (REQ-018.10), `self.runtime.modnotfound.pyproject` (REQ-018.11: the
advice names the file the dependencies come from), `self.runtime.scan.skipped` and `self.runtime.scan.fastpath`
(REQ-018.13). `tests/selfapps_runtime_install.ps1` (`real` lane): `self.runtime.install.accept` (REQ-018.17 and
REQ-018.20), `.decline` (REQ-018.12 and REQ-018.15), `.pyproject` and `.pep723` (REQ-018.18), `.submodules`
(REQ-018.19), `.wording` (REQ-018.37) and `.risk`. `tests/selfapps_runtime_install_edges.ps1` (`contract-uv`
lane): `self.runtime.install.once` (REQ-018.14), `.notoffered` (REQ-018.16), `.listing` (REQ-018.22),
`.stillmissing` (REQ-018.20), `.failed` and `.rebuildfailed` (REQ-018.21).

**Source:** REAL CI CAPTURE of the push run `48989129906` of `main`. The blocks about an accepted offer and about an
automated run come from job `150679351970` (`real` lane). The blocks about packages that cannot be installed come
from job `150679352109` (`contract-uv` lane): the setup-log lines about the install that
`tests/~runtime_install_edges_evidence.txt` keeps, so the advice lines of the console are not in them, and the
lines of the offer itself, which that script gets by cutting the real offer out of `run_setup.bat` and running
it on its own with a stand-in for the console read. No captured run reaches the question line itself, because the
accepting run is answered by a test setting and the others are automated, so that line, and the two warnings
that no run provokes, are source excerpts marked `[Extrapolated Branch]`. One line that only forces the failure
of the rebuild in one scenario is left out of its block, and the text says so there.

A program can print `ModuleNotFoundError` and still end with exit code 0: a window toolkit catches an exception
that is raised inside a button's callback, prints its traceback and keeps running. The bootstrapper therefore
reads the error output of every run it makes, whatever the exit code (README REQ-018.10), and names a module
that is not installed right after the run and again at the end of the bootstrap. Reading starts nothing, edits
nothing and installs nothing (REQ-018.12). In the first block the check run of a new EXE ends with exit code 0:
the program's button handler asked for `xlsxwriter` by a name it builds while it runs, so no scan of the source
could have found the import. The program prints its own line, then the traceback, and the bootstrapper goes on
with what it read:

**The end of a check run that exited 0 but named a missing module** (REAL CI CAPTURE, run `48989129906`, job `150679351970` (`real` lane), `tests/~selftest_runtime_install_accept/~install_accept_bootstrap.log`; the question's own line is not in the capture, see below):

```
Sat 12/12/2026 15:15:40.71 [WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] Process ID 6028. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
runtime app ok
Traceback (most recent call last):
  File "app.py", line 10, in on_click
    importlib.import_module(name)
    ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "importlib\__init__.py", line 88, in import_module
  File "<frozen importlib._bootstrap>", line 1394, in _gcd_import
  File "<frozen importlib._bootstrap>", line 1358, in _find_and_load
  File "<frozen importlib._bootstrap>", line 1247, in _find_and_load_unlocked
ModuleNotFoundError: No module named 'xlsxwriter'. Site initialization is disabled, did you forget to add the site-packages directory to sys.path or to enable your virtual environment?
Sat 12/12/2026 15:15:42.08 [INFO] EXE smokerun: exited 0 (ok)
Sat 12/12/2026 15:15:42.08 [INFO] Entry smoke exit=0
Sat 12/12/2026 15:15:42.09 [STATUS] Run Status: SUCCESS (Exit Code: 0)
Sat 12/12/2026 15:15:42.67 [WARN] Your program needed the module xlsxwriter while it was running, and that module is not installed.
Sat 12/12/2026 15:15:42.68 [WARN] The program may have kept running anyway. To fix it, add xlsxwriter, or the package that provides it, to requirements.txt and run this file again.

*** Your program asked for packages that are not installed: ***
***   xlsxwriter
*** Install them now? That adds them to this program's own environment and to requirements.txt. ***
*** It rebuilds the EXE if there is one, and runs your program one more time to check. ***
*** That extra run repeats whatever your program does, so say no if running it twice could cause harm. ***
```

The two `[WARN]` lines under the run's own output are the report of README REQ-018.10 and REQ-018.11. The first
names the module. The second says what to do about it by hand, and it names the file the dependencies come from:
here `requirements.txt`, and for a folder whose dependencies come from `pyproject.toml` or from a PEP 723 header
it says that instead (the automated run further down). The five lines after the blank line are the offer
(REQ-018.14, REQ-018.22 and REQ-018.37). They list every package a yes would install, say where each one goes
(the program's own environment and `requirements.txt`), say that the EXE is rebuilt when there is one and that
the program runs one more time to check, and end with the risk sentence that every offer which starts the
program again carries: say no if running it twice could cause harm.

The question itself is one line. It is asked once per bootstrap and it waits at most 30 seconds (REQ-018.14):

**The question** (source excerpt of `:runtime_install_offer`, `[Extrapolated Branch]`):

```
  Install and check? [Y/N, defaults to N after 30s]
```

Keys pressed while the program ran are discarded when the question is asked, so a stray `y` cannot start the
install (README REQ-018.47).

Only an explicit yes starts anything. A bare Enter is ignored, because the prompt accepts only Y or N. N, Ctrl+C
and no answer within 30 seconds all end the offer with one log line: nothing is installed, no file is edited,
nothing is rebuilt and the module is only named, as before (REQ-018.15, `self.runtime.install.decline`). An
automated run reads no answer at all: a run with `HP_NONINTERACTIVE` or `HP_CI_LANE` set declines each elective
offer without waiting (REQ-018.9). The next block is such a run for a folder whose dependencies come from
`pyproject.toml`: the same report, the same five lines, the decline in the log, and the advice names
`pyproject.toml`:

**The offer in an automated run, for a folder whose dependencies come from pyproject.toml** (REAL CI CAPTURE, run `48989129906`, job `150679351970` (`real` lane), `tests/~selftest_runtime_modnotfound_pyproject/~modnotfound_pyproject_bootstrap.log`):

```
Sat 12/12/2026 15:14:48.47 [WARN] Your program needed the module xlsxwriter while it was running, and that module is not installed.
Sat 12/12/2026 15:14:48.48 [WARN] The program may have kept running anyway. To fix it, add xlsxwriter, or the package that provides it, to the dependencies in pyproject.toml and run this file again.

*** Your program asked for packages that are not installed: ***
***   xlsxwriter
*** Install them now? That adds them to this program's own environment and to requirements.txt. ***
*** It rebuilds the EXE if there is one, and runs your program one more time to check. ***
*** That extra run repeats whatever your program does, so say no if running it twice could cause harm. ***
Sat 12/12/2026 15:14:49.04 [INFO] Runtime install: declined. Nothing was changed.
```

Now a yes. The accepting run of the `real` lane is answered by a test setting, so its log shows the yes directly
under the offer and no typed answer. A yes does five things in this order (REQ-018.17 to REQ-018.20). It installs
each listed package into the program's own environment. It adds each one to `requirements.txt` unless the file
already lists it, whatever file the dependencies came from; the merge of the dependency lists (README REQ-005.1)
keeps that line on the next run, which `self.runtime.install.pyproject` and `.pep723` show by bootstrapping the
folder a second time. It rebuilds the EXE with `--hidden-import` and `--collect-submodules` for each module,
because a module that the program loads by a computed name is invisible to PyInstaller and installing the package
alone would leave it out of the EXE (`self.runtime.install.submodules` builds a control without the second flag to
show that it matters). It runs the program once more to check; the yes covers that run. And it says in the log
whether the output still names a missing module:

**A yes** (REAL CI CAPTURE, run `48989129906`, job `150679351970` (`real` lane), `tests/~selftest_runtime_install_accept/~install_accept_bootstrap.log`, directly after the first block):

```
Sat 12/12/2026 15:15:43.25 [INFO] Runtime install: accepted.
Sat 12/12/2026 15:15:43.26 [INFO] Runtime install: installing xlsxwriter into the uv environment.
Sat 12/12/2026 15:15:43.32 [INFO] Runtime install: installed xlsxwriter.
Sat 12/12/2026 15:15:43.39 [INFO] Runtime install: added xlsxwriter to requirements.txt.
Sat 12/12/2026 15:15:43.40 [INFO] Runtime install: rebuilding the standalone EXE with the new packages. This may take a minute or two...
Sat 12/12/2026 15:15:52.25 [REPAIR] rebuild complete after runtime install. The standalone EXE was rebuilt.
Sat 12/12/2026 15:15:52.26 [INFO] Runtime install: running your program once more to check.
Sat 12/12/2026 15:15:52.29 [INFO] EXE smokerun: testing dist\_selftest_runtime_install_accept.exe
Sat 12/12/2026 15:15:52.29 [INFO] Running entry script smoke test via packaged EXE.
Sat 12/12/2026 15:15:52.32 [WARN] Verifying the built standalone EXE (PyInstaller) now: if it stays completely silent for about 30 seconds it will be force-stopped, but any output (including a prompt waiting on your input) keeps it running as long as needed. If your program is interactive, try answering its prompts through to its own quit/exit option now so we can confirm it exits cleanly. Either way, do not start real work in it yet or any unsaved work will be lost.
[INFO] Process ID 8100. If it seems stuck: Task Manager > Details tab > find this PID > End Task (this window stays open).
runtime app ok
Sat 12/12/2026 15:15:53.83 [INFO] EXE smokerun: exited 0 (ok)
Sat 12/12/2026 15:15:53.83 [INFO] Entry smoke exit=0
Sat 12/12/2026 15:15:53.84 [STATUS] Run Status: SUCCESS (Exit Code: 0)
Sat 12/12/2026 15:15:54.43 [INFO] Runtime install: verified. The program no longer reports a missing module.
```

A package that cannot be installed does not hide the others. In the `stillmissing` run of the install-edge script the
program names two modules: `xlsxwriter`, which installs, and `pvw_still_missing_`, a made-up name that no package
index has. The first is installed, added to `requirements.txt` and built into the EXE, the check run still names
the second, and so the verdict is the last warning and not `verified` (REQ-018.20):

**Two missing modules, one of them cannot be installed** (REAL CI CAPTURE, run `48989129906`, job `150679352109` (`contract-uv` lane), `tests/~runtime_install_edges_evidence.txt`, section `stillmissing`; the file keeps only the setup-log lines about the install):

```
[Sat 12/12/2026 15:10:30.44] [WARN] Your program needed the module xlsxwriter while it was running, and that module is not installed.
[Sat 12/12/2026 15:10:30.79] [WARN] Your program needed the module pvw_still_missing_ while it was running, and that module is not installed.
[Sat 12/12/2026 15:10:31.50] [INFO] Runtime install: accepted.
[Sat 12/12/2026 15:10:31.51] [INFO] Runtime install: installing xlsxwriter into the uv environment.
[Sat 12/12/2026 15:10:31.97] [INFO] Runtime install: installed xlsxwriter.
[Sat 12/12/2026 15:10:31.98] [INFO] Runtime install: installing pvw_still_missing_ into the uv environment.
[Sat 12/12/2026 15:10:32.02] [WARN] Runtime install: could not install pvw_still_missing_.
[Sat 12/12/2026 15:10:32.09] [INFO] Runtime install: added xlsxwriter to requirements.txt.
[Sat 12/12/2026 15:10:32.11] [INFO] Runtime install: rebuilding the standalone EXE with the new packages. This may take a minute or two...
[Sat 12/12/2026 15:10:42.79] [REPAIR] rebuild complete after runtime install. The standalone EXE was rebuilt.
[Sat 12/12/2026 15:10:42.80] [INFO] Runtime install: running your program once more to check.
[Sat 12/12/2026 15:10:42.82] [INFO] EXE smokerun: testing dist\_selftest_rtiedge_stillmissing.exe
[Sat 12/12/2026 15:10:44.59] [INFO] EXE smokerun: exited 0 (ok)
[Sat 12/12/2026 15:10:44.60] [INFO] Entry smoke exit=0
[Sat 12/12/2026 15:10:44.61] [STATUS] Run Status: SUCCESS (Exit Code: 0)
[Sat 12/12/2026 15:10:45.24] [WARN] Your program needed the module pvw_still_missing_ while it was running, and that module is not installed.
[Sat 12/12/2026 15:10:45.54] [WARN] Runtime install: the program still reports a missing module after the install.
```

When no package can be installed (here the made-up name `pvw_ghost_pkg_` stands for a module that no package
index provides) the offer ends there: nothing is added to `requirements.txt`, nothing is rebuilt, the program is
not started again and no other Python provider is tried (REQ-018.21):

**Nothing could be installed** (REAL CI CAPTURE, run `48989129906`, job `150679352109` (`contract-uv` lane), `tests/~runtime_install_edges_evidence.txt`, section `failed`):

```
[Sat 12/12/2026 15:11:11.86] [WARN] Your program needed the module pvw_ghost_pkg_ while it was running, and that module is not installed.
[Sat 12/12/2026 15:11:12.52] [INFO] Runtime install: accepted.
[Sat 12/12/2026 15:11:12.53] [INFO] Runtime install: installing pvw_ghost_pkg_ into the uv environment.
[Sat 12/12/2026 15:11:12.56] [WARN] Runtime install: could not install pvw_ghost_pkg_.
[Sat 12/12/2026 15:11:12.57] [WARN] Runtime install: no package could be installed. Nothing else was changed.
```

When the install works and the rebuild of the EXE fails, the offer ends there too: the log says that the EXE may
not include the new packages, the run's status is `error`, and no cascade starts (REQ-018.21). The install-edge script
forces the failure with a test setting that gives PyInstaller an option it rejects, and the one line that announces that
setting is left out of the block:

**The install, then a rebuild that fails** (REAL CI CAPTURE, run `48989129906`, job `150679352109` (`contract-uv` lane), `tests/~runtime_install_edges_evidence.txt`, section `rebuildfailed`):

```
[Sat 12/12/2026 15:11:38.88] [WARN] Your program needed the module xlsxwriter while it was running, and that module is not installed.
[Sat 12/12/2026 15:11:39.53] [INFO] Runtime install: accepted.
[Sat 12/12/2026 15:11:39.54] [INFO] Runtime install: installing xlsxwriter into the uv environment.
[Sat 12/12/2026 15:11:39.60] [INFO] Runtime install: installed xlsxwriter.
[Sat 12/12/2026 15:11:39.68] [INFO] Runtime install: added xlsxwriter to requirements.txt.
[Sat 12/12/2026 15:11:39.70] [INFO] Runtime install: rebuilding the standalone EXE with the new packages. This may take a minute or two...
```

The failure is reported on the next line of the setup log:

```
[Sat 12/12/2026 15:11:40.03] [ERROR] Runtime install: the rebuild failed, so the standalone EXE may not include the new packages.
```

Two more warnings belong to the accepted path, and no capture provokes them. The first appears when
`requirements.txt` cannot be written: the packages stay installed in this environment and the log says that a
later run may ask again. The second appears when the check run after the rebuild did not happen. Then nothing
says `verified`, because the answer to "does the program still need a module" is unknown, and the names from the
first run are restored so that the closing reminder at the end of the run still lists them:

**The two warnings of the accepted path** (source excerpt of `:runtime_install_offer`, `[Extrapolated Branch]`):

```
[WARN] Runtime install: could not add the package to requirements.txt, so a later run may ask again.
[WARN] Runtime install: the check run did not happen, so the result is not verified.
```

The list in the offer names packages, not modules. A module is named by the package that provides it when the two
differ (`cv2` is `opencv-python`, or `opencv` when conda installs it; `PIL` is `pillow`), and any other module name is used as the package name
(REQ-018.22). The next block is the offer of the install-edge script for three missing modules, `cv2`, `PIL` and
a made-up one:

**The list in the offer** (REAL CI CAPTURE, run `48989129906`, job `150679352109` (`contract-uv` lane), `tests/~runtime_install_edges_evidence.txt`, section `gate listing`: the real offer cut out of `run_setup.bat` and run on its own, so only the offer's own lines are in it):

```
*** Your program asked for packages that are not installed: ***
***   opencv-python
***   pillow
***   pvw_listing_other_
*** Install them now? That adds them to this program's own environment and to requirements.txt. ***
*** It rebuilds the EXE if there is one, and runs your program one more time to check. ***
*** That extra run repeats whatever your program does, so say no if running it twice could cause harm. ***
```

The offer is not made at all when the selected interpreter is a system Python, when no interpreter was selected,
or when the EXE was built by the fallback build system (Nuitka). A system Python is shared with other programs,
and the rebuild of this offer passes PyInstaller's options, which a Nuitka-built EXE would get wrongly. The log
says that no offer was made and nothing is asked (REQ-018.16):

**No offer** (REAL CI CAPTURE, run `48989129906`, job `150679352109` (`contract-uv` lane), `tests/~runtime_install_edges_evidence.txt`, section `gate system_exe`):

```
[INFO] Runtime install: not offered for this build or provider.
```

The names are also repeated at the end of the bootstrap, in the closing reminder (README REQ-018.10 says "right
after the run and again at the end"). This is the end of the automated run of the `pyproject.toml` folder above:

**The reminder at the end of the run** (REAL CI CAPTURE, run `48989129906`, job `150679351970` (`real` lane), `tests/~selftest_runtime_modnotfound_pyproject/~modnotfound_pyproject_bootstrap.log`):

```
*** HEADS UP: while your program ran it asked for modules that are not installed: ***
***   xlsxwriter
*** Add them, or the packages that provide them, to the dependencies in pyproject.toml and run this file again. ***
```

Two kinds of module are never named: a module of the standard library (a missing `tkinter` in the embedded Python
is a different problem, and advice to add a package would be wrong) and a module that sits next to the script.
The check is also skipped on the cached-EXE fast path, which runs before any interpreter is selected (REQ-018.13,
`self.runtime.scan.skipped` and `self.runtime.scan.fastpath`).

**Why the offer asks before it does anything**: the run that follows a yes is a second run of the user's program,
and the bootstrapper cannot know whether the program is safe to run twice. So the offer says what it would change
and that it runs the program again, in the same lines that list the packages, asks once, and treats everything
except an explicit yes as no.

---

## Part XIV: Where the package list comes from (dependency lists, the dependency scan and the install)

### Scenario 48: Three dependency lists become one, and a change you make stays

**What's tested:** what the console says when a program declares its packages in more than one place, when
the person edits one of those places between runs, and when a list cannot be read or merged. README
REQ-005.1 and its parts. `tests/selfapps_dep_source_matrix.ps1` (`real` lane):
`self.depsource.conflict`, `.requirements_only`, `.all_three` and `.pep723_malformed`.
`tests/selfapps_dep_merge_later.ps1` (`real` lane): `self.depmerge.later.*`.
`tests/selfapps_dep_merge_edges.ps1` (`contract-uv` lane): `self.depmerge.failed.records`,
`.header.userwrote`, `.fallback.emit` and `.fallback.helper`. `tests/selfapps_realapp_pandas_excel.ps1`
(`real` lane): `self.realapp.edit_rerun`. `tests/selfapps_die_writefail.ps1` (`real` lane):
`self.softfail.depstage`. `tests/selftest.ps1`: `self.pep723.pyproject.merge` and `self.pyproject.malformed`.

**Source:** REAL CI CAPTURE of the push run `50544885182` of `main`, jobs `155960747942` (`real` lane) and `155960747954`
(`contract-uv` lane). The messages that no uploaded log prints are source excerpts marked
`[Extrapolated Branch]`. Where a test forces the condition, the text says so.

A program can list its packages in a `requirements.txt`, in the `[project]` table of a `pyproject.toml`, in a
PEP 723 header at the top of the entry file, or in any mix of the three. The bootstrapper merges the lists
(`run_setup.bat`, `:dep_merge_inputs`). A first run takes every package from every list, and when two lists
give one package different constraints the highest ranked one wins: the header, then `pyproject.toml`, then
`requirements.txt` (README REQ-005.1.1 and .2). In this run all three name `six`, each at a different version:

**Three lists name one package at three versions** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_depsrc_conflict/~depsrc_conflict.log`):

```
*** [INFO] Using requirements.txt for dependencies
*** [INFO] Dependency accuracy depends on file correctness
Sat 12/19/2026 22:25:53.05 [INFO] DEP_LAYER_REQUIREMENTS=1
Interpreter: D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_depsrc_conflict\.uv_env\Scripts\python.exe
Sat 12/19/2026 22:25:53.14 [INFO] Host Python: 3.15.3
*** Using drag-and-drop file: cell_app.py
*** [INFO] pyproject.toml [project].dependencies found
Sat 12/19/2026 22:25:53.39 [INFO] pyproject.toml [project].dependencies detected
Sat 12/19/2026 22:25:53.40 [INFO] DEP_SOURCE=pyproject
Sat 12/19/2026 22:25:53.41 [INFO] DEP_LAYER_PYPROJECT=1
*** PEP 723 metadata detected
[INFO] Dependency lists merged: the PEP 723 header 1, pyproject.toml 1, requirements.txt 1; 1 packages.
[WARN] Conflict for six: the PEP 723 header says "six==1.17.0", pyproject.toml says "six==1.16.0", requirements.txt says "six==1.15.0"; using six==1.17.0 from the PEP 723 header, which ranks highest. Edit it there to change it.
```

The `[WARN] Conflict for six` line is one line per conflicting package: what each list says, which one is used
and where to change it (README REQ-005.1.3). The merged list is installed, and the header is the source the
run records:

**The merged list is used as the header's list** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_depsrc_conflict/~depsrc_conflict.log`):

```
*** Using dependencies from PEP 723 metadata
*** [INFO] Using PEP 723 inline dependency metadata
*** [INFO] Dependency accuracy depends on script metadata correctness
Sat 12/19/2026 22:25:53.95 [INFO] Using PEP 723 inline dependency metadata
Sat 12/19/2026 22:25:53.96 [INFO] DEP_SOURCE=pep723
Sat 12/19/2026 22:25:53.97 [INFO] PEP723_USED=1
Sat 12/19/2026 22:25:53.98 [INFO] DEP_LAYER_PEP723=1
Sat 12/19/2026 22:25:54.00 [INFO] DEP_RESOLUTION_STRATEGY=layered
Sat 12/19/2026 22:25:54.01 [INFO] DEP_FINAL_COUNT=1
```

**And at the end of that run** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_depsrc_conflict/~depsrc_conflict.log`):

```
*** [INFO] Dependency source logged to ~dependency_source.txt
```

The merge is remembered. After a run in which every dependency installed, the bootstrapper records each list
as it stands (`~dep_base.*.txt`), and a difference from that record on a later run is the person's change, which
wins over the older entries (README REQ-005.1.6 to .10). The first run of a two-file pandas app that declared
nothing ends like this:

**The lists are recorded** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_realapp/~realapp_run1.log`):

```
Sat 12/19/2026 22:05:30.91 [INFO] Dependency lists recorded for the next run: later changes to them are treated as yours.
```

Before the third run of that folder, the person added `termcolor` to `requirements.txt`. The bootstrapper
notices the change and the header it wrote after run 1 gains the package (`self.realapp.edit_rerun`):

**A package added to requirements.txt since the last run** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_realapp/~realapp_run3.log`):

```
*** [INFO] Using requirements.txt for dependencies
*** [INFO] Dependency accuracy depends on file correctness
Sat 12/19/2026 22:05:39.59 [INFO] DEP_LAYER_REQUIREMENTS=1
Interpreter: D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_realapp\.uv_env\Scripts\python.exe
Sat 12/19/2026 22:05:39.68 [INFO] Host Python: 3.15.3
*** PEP 723 metadata detected
[INFO] Dependency lists merged: the PEP 723 header 3, requirements.txt 4; 4 packages.
```

**The header is the source the run records** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_realapp/~realapp_run3.log`):

```
*** Using dependencies from PEP 723 metadata
*** [INFO] Using PEP 723 inline dependency metadata
*** [INFO] Dependency accuracy depends on script metadata correctness
Sat 12/19/2026 22:05:40.71 [INFO] Using PEP 723 inline dependency metadata
Sat 12/19/2026 22:05:40.72 [INFO] DEP_SOURCE=pep723
Sat 12/19/2026 22:05:40.73 [INFO] PEP723_USED=1
Sat 12/19/2026 22:05:40.74 [INFO] DEP_LAYER_PEP723=1
```

When the merge rewrites `requirements.txt`, the person's comment lines stay, and the lines of the packages it keeps stay in
their order with their end-of-line comments; a removed package's line goes, with its end-of-line comment (README
REQ-005.1.21 and .22, `self.depmerge.later.comments`). A package that only another list names
goes at the end. The rewritten file is saved as UTF-8, which uv requires.

A removal is a change too (README REQ-005.1.8). In this run the person has deleted `termcolor` from
`requirements.txt` and added a pin for a version that does not exist. The header that the bootstrapper wrote
still lists `termcolor`, so the merge drops it from `requirements.txt` and the console says it is removed
everywhere. The header itself is rewritten only after an install that succeeds, so on this run it still names it:

**Removed from the merged list** (REAL CI CAPTURE, run `50544885182`, job `155960747954` (`contract-uv` lane), `contract-uv/tests/~selftest_dmedge_f/~dme_f2.log`):

```
*** PEP 723 metadata detected
[INFO] Dependency lists merged: the PEP 723 header 2, pyproject.toml 1, requirements.txt 2; 2 packages.
[INFO] Removed termcolor: you removed it from requirements.txt since the last run, so it is removed everywhere.
```

The install then fails on the version that does not exist:

**And then the install fails** (REAL CI CAPTURE, run `50544885182`, job `155960747954` (`contract-uv` lane), `contract-uv/tests/~selftest_dmedge_f/~dme_f2.log`):

```
Sat 12/19/2026 22:29:31.30 [INFO] Installing dependencies -- this may take a few minutes...
*** Warning: Some requirements may have failed to install.
Sat 12/19/2026 22:29:31.54 [WARN] uv pip install -r requirements.txt failed; some packages may be missing.
Sat 12/19/2026 22:29:31.56 [WARN] UV_FALLBACK reason=dep_install_failed
```

A run whose install failed records nothing, so the next run, with nothing changed since, still sees the removal
(README REQ-005.1.6, `self.depmerge.failed.records`):

**The next run sees the same change** (REAL CI CAPTURE, run `50544885182`, job `155960747954` (`contract-uv` lane), `contract-uv/tests/~selftest_dmedge_f/~dme_f3.log`):

```
*** PEP 723 metadata detected
[INFO] Dependency lists merged: the PEP 723 header 2, pyproject.toml 1, requirements.txt 2; 2 packages.
[INFO] Removed termcolor: you removed it from requirements.txt since the last run, so it is removed everywhere.
```

A list the person wrote is never removed from. Here the person wrote the header (the test writes it and switches
the write-back off on the first run, so the bootstrapper keeps no record of it), so the package it names stays
and the console says where to remove it
(README REQ-005.1.11, .12 and .18):

**A header the person wrote is only added to** (REAL CI CAPTURE, run `50544885182`, job `155960747954` (`contract-uv` lane), `contract-uv/tests/~selftest_dmedge_u/~dme_u2.log`):

```
*** Using drag-and-drop file: app.py
*** PEP 723 metadata detected
[INFO] Dependency lists merged: the PEP 723 header 1, requirements.txt 1; 2 packages.
[WARN] iniconfig was removed from requirements.txt but the PEP 723 header still lists it, so it stays. Remove it there too.
```

Because the list differs from its record, this run installs and does not skip the install step (README
REQ-005.1.10):

**A changed list is installed** (REAL CI CAPTURE, run `50544885182`, job `155960747954` (`contract-uv` lane), `contract-uv/tests/~selftest_dmedge_u/~dme_u2.log`):

```
Sat 12/19/2026 22:30:16.19 [INFO] REQ-005.5: dependency source diff computed -- ~pipreqs.diff.txt
Sat 12/19/2026 22:30:16.52 [INFO] Dep-check: the dependency lists changed since the last run; installing them instead of skipping.
Sat 12/19/2026 22:30:16.53 [INFO] DEP_RESOLVED_FILE written: ~dependency_resolved.txt
```

When a header that the bootstrapper wrote does lose a package, it is taken out of the header with `uv remove
--script`, one line per package. CI checks the first line (`self.depmerge.later.delete`), but that run's log is
not uploaded:

**Taking a removed package out of the header** (source excerpt of `:dep_merge_header_remove`, `[Extrapolated Branch]`):

```
[INFO] Removed <package> from the PEP 723 header.
[WARN] Could not remove <package> from the PEP 723 header. The header keeps it for now.
```

A list that cannot be read is left out, with a warning, and the others are used. A `pyproject.toml` that is not
valid TOML:

**A pyproject.toml that is not valid TOML** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_pyproj_malformed/~pyproj_mal_bootstrap.log`):

```
*** [WARN] pyproject.toml could not be parsed as valid TOML; falling back to requirements.txt or pipreqs.
Sat 12/19/2026 23:00:14.90 [WARN] pyproject.toml TOML parse error; falling back.
```

A PEP 723 header whose list is empty or broken (`self.depsource.pep723_malformed`):

**A header with no usable list** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_depsrc_pep723_malformed/~depsrc_pep723_malformed.log`):

```
*** PEP 723 metadata detected
*** [WARN] PEP 723 block found but dependency list is empty or malformed; falling back
Sat 12/19/2026 22:24:46.15 [WARN] PEP 723 block found but no valid dependencies extracted; pipreqs fallback.
```

If the header reader itself fails, which no run provokes:

**A reader error** (source excerpt of `:extract_pep723_requirements`, `[Extrapolated Branch]`):

```
[WARN] pep723_extract.py hit an unexpected internal error, exit 3.
```

If the merge itself cannot run, the highest ranked list is used alone and the run goes on (README REQ-005.1.13
and .14). The test forces the failure, and the line that does so is left out:

**The merge cannot run** (REAL CI CAPTURE, run `50544885182`, job `155960747954` (`contract-uv` lane), `contract-uv/tests/~selftest_dmedge_x/~dme_x1.log`):

```
*** [WARN] The dependency lists could not be merged, so only the highest ranked one is used: the PEP 723 header, then pyproject.toml, then requirements.txt.
Sat 12/19/2026 22:30:31.48 [WARN] The dependency lists could not be merged; using the highest ranked list only.
```

If that one list cannot be copied into `requirements.txt` either (here the test makes the file read-only), the
run says so, goes on and ends with status `error`, so a run whose list did not reach `requirements.txt` is
never reported as a success:

**The list cannot be copied** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_softfail_evidence/depstage_console.log`):

```
*** [WARN] The dependency lists could not be merged, so only the highest ranked one is used: the PEP 723 header, then pyproject.toml, then requirements.txt.
Sat 12/19/2026 22:21:38.66 [WARN] The dependency lists could not be merged; using the highest ranked list only.
Sat 12/19/2026 22:21:38.67 [ERROR] Could not copy the dependency list ~requirements.pyproject.txt to requirements.txt, so the packages it names may not be installed.
```

### Scenario 49: The dependency scan, and what it says when it cannot finish

**What's tested:** what the console says while the bootstrapper looks for the program's packages in its code,
and when that scan cannot finish. README REQ-005.4 to REQ-005.6, REQ-005.12 and REQ-005.13.
`tests/selfapps_pipreqs_output.ps1` (`real` lane): `self.pipreqs.output.readonly_replaced`,
`.temp_isolated`, `.locked_named`, `.locked_crash` and `.embed_folder`. `tests/selfapps_pipreqs_encoding.ps1` (`real` lane):
`self.pipreqs.encoding.curly_quote`, `.mixed_files` and `.never_no_imports`. `tests/selftest.ps1`:
`self.pipreqs.warn.gated` and `self.stub.pipreqs_version_fail`. `tests/selfapps_autopep_discovery.ps1` (`uv`
lane): `self.autopep_discovery.merge`. `tests/selfapps_pvw_idempotent.ps1` (`uv` lane):
`self.pvw_idempotent.discovery`.

**Source:** REAL CI CAPTURE of the push run `50544885182` of `main`, job `155960747942` (`real` lane). The messages that no
uploaded log prints are source excerpts marked `[Extrapolated Branch]`.

`pipreqs` reads the program's `.py` files and lists the packages they import (README REQ-005.4). Its result is
a hint: a list the person wrote is the authority, and a program with a PEP 723 header is not scanned at all. When
nothing is declared, the run prints the command and says that the list was detected and may be incomplete.
The command's `--ignore` list names the folders the scan leaves out: the program's environments, build output
and tests, and the `~embed_python` folders that the embedded Python tier makes inside the program folder. pipreqs
counts every folder and `.py` name it walks as a module of the program, so reading those would add the imports of
Python's own tools and drop a real import with the same name (`self.pipreqs.output.embed_folder`). The run below
is older than that change, so its list has no `~embed_python`:

**A folder that declares nothing** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_realapp/~realapp_run1.log`):

```
Pipreqs command (direct): pipreqs . --force --mode compat --savepath \"D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_realapp\requirements.auto.txt\" --encoding utf-8 --ignore \".git,.github,.venv,venv,env,.uv_env,build,dist,__pycache__,tests\"
*** [WARN] Dependencies were auto-detected via pipreqs
*** [WARN] Auto-detection may be incomplete or incorrect
*** [INFO] Consider adding requirements.txt or PEP 723 metadata for reliability
Sat 12/19/2026 22:05:02.21 [INFO] DEP_RESOLUTION_STRATEGY=layered
Sat 12/19/2026 22:05:02.22 [INFO] DEP_FINAL_COUNT=0
Sat 12/19/2026 22:05:02.25 [INFO] REQ-005.5: dependency source diff computed -- ~pipreqs.diff.txt
Sat 12/19/2026 22:05:02.65 [INFO] REQ-005.12: autopep723 discovery merge complete.
Sat 12/19/2026 22:05:02.90 [INFO] DEP_RESOLVED_FILE written: ~dependency_resolved.txt
Sat 12/19/2026 22:05:02.91 [INFO] DEP_RESOLVED_FROM=requirements.txt
Sat 12/19/2026 22:05:02.92 [INFO] DEP_INSTALL_SOURCE=requirements.txt
```

`DEP_FINAL_COUNT=0` counts `requirements.txt` as it stands before the detected list is copied into it, so a
folder that declared nothing shows 0 there. `autopep723`, a second detector, then runs under uv and adds what
the first one missed (README REQ-005.12).

pipreqs itself can fail to install. The run says so, and says what takes over:

**pipreqs cannot be installed** (source excerpt of `:after_env_mode_selection`, `[Extrapolated Branch]`; the line
now names the log instead of a cause, because a missing build tool can stop it too):

```
[WARN] pipreqs install failed; ~setup.log has the reason. Fallback: warnfix will detect and install missing imports at EXE build time. Consider adding requirements.txt or pyproject.toml [project].dependencies for explicit dependency specification.
```

pipreqs stops at the first file it cannot decode or parse, so a folder with such a file is scanned as a copy:
the file is left out of the copy, the person's files are not changed, and the console says which file was left
out. In this run an old `requirements.auto.txt` is also held open by another program (the test holds it), so the
result cannot be written, and an old list is never installed as if it were this run's:

**A file left out, and an old result that cannot be replaced** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_pipreqs_output_locked/~pipreqs_output_locked.log`):

```
[WARN] pipreqs pre-check: left out cp1252_nocookie.py (not valid UTF-8 and no readable coding declaration); its imports are not scanned and the detected requirements may be incomplete.
Sat 12/19/2026 22:36:26.28 [INFO] pipreqs pre-check: scanning a UTF-8 copy of the project. Your files are not changed.
Sat 12/19/2026 22:36:26.74 [WARN] requirements.auto.txt in this folder could not be updated by the dependency scan, so nothing from it is used. Another program may have it open, or it may be read-only. Close it and run this again.
Sat 12/19/2026 22:36:26.75 [INFO] DEP_RESOLUTION_STRATEGY=layered
Sat 12/19/2026 22:36:26.76 [INFO] DEP_FINAL_COUNT=0
Sat 12/19/2026 22:36:26.99 [WARN] pipreqs generation failed; continuing without auto-detected requirements.
Sat 12/19/2026 22:36:27.01 [INFO] REQ-005.5: dependency source diff computed -- ~pipreqs.diff.txt
Sat 12/19/2026 22:36:27.40 [INFO] REQ-005.12: autopep723 discovery merge complete.
```

When the first scan fails and an old result is still there, the bootstrapper copies the folder and scans the
copy, and prints the command it runs:

**The second attempt, on a copy** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_pipreqs_output_lockedcrash/~pipreqs_output_lockedcrash.log`):

```
Sat 12/19/2026 22:36:46.84 [INFO] pipreqs (staging) command: pipreqs . --force --mode compat --savepath ""D:\a\Python_vs_Windows\Python_vs_Windows\tests\~pipreqs_output_temp\pipreqs_stage_1128316451\requirements.auto.txt"" --encoding utf-8
Pipreqs command (staging): pipreqs . --force --mode compat --savepath "D:\a\Python_vs_Windows\Python_vs_Windows\tests\~pipreqs_output_temp\pipreqs_stage_1128316451\requirements.auto.txt" --encoding utf-8
```

The messages below come from failures that no uploaded log shows. A scan that crashes and leaves no result is
reported as a crash, never as a program with no imports, and its log is copied into `~setup.log`:

**A scan that crashed** (source excerpt of `:pipreqs_zero_requirements`, `[Extrapolated Branch]`):

```
[WARN] pipreqs crashed, so no requirements were detected. Its log is <scan log> in the app folder and is copied below.
```

If the detected list cannot be written into `requirements.txt`, the run goes on without it:

**The detected list cannot be saved** (source excerpt of `:after_pipreqs_run`, `[Extrapolated Branch]`):

```
*** Could not generate requirements.txt. Continuing without dependencies...
[WARN] Failed to copy requirements.auto.txt to requirements.txt; continuing without dependency installation.
[WARN] fc comparison of requirements.txt vs requirements.auto.txt reported an error; skipping diff display.
```

The second detector, the pre-check and the folder copy have their own messages when they fail:

**The second detector, the pre-check and the copy** (source excerpt of `:after_pipreqs_run`, `:pipreqs_precheck` and the staging step, `[Extrapolated Branch]`):

```
[WARN] REQ-005.12: autopep723 merge helper failed; continuing with pipreqs-only results.
[WARN] pipreqs pre-check did not run, so the project is scanned as it is. One unreadable file can stop that scan.
[WARN] pipreqs pre-check could not open its UTF-8 copy, so the project is scanned as it is.
[WARN] pushd skipped, stage root missing: <temp folder>
[WARN] pipreqs staging: popd failed; CWD may not be restored.
```

The `popd` line is printed only when the script could not return to the program's folder after scanning the
copy.

A person who sets `HP_PVW_KNOWN_IDEMPOTENT=1` also lets the bootstrapper run the program once to see what it
imports (README REQ-005.13; Scenario 23 shows the success lines). If that cannot be done, the usual
detection above goes on:

**The run-to-detect option fails** (source excerpt of `:pvw_known_idempotent_run`, `[Extrapolated Branch]`):

```
[WARN] REQ-005.13: could not write execute-mode discovery helper; falling back to Default Path.
[WARN] REQ-005.13: execute-mode discovery run failed (<result>); falling back to Default Path discovery.
[INFO] DEP_SOURCE=pvw_idempotent
```

The last line is what a successful discovery run records as the source.

### Scenario 50: Installing the packages, and what the console says when it does not work

**What's tested:** what the console says while the merged list is installed, and when a part of it cannot be
installed or recorded. README REQ-005.2, REQ-005.3, REQ-005.7, REQ-005.11 and REQ-022.
`tests/selftest.ps1`: `self.stub.pip_warn` and `self.stub.conda_retry`. `tests/selfapps_conda_transient.ps1`
(`real` and `justme-test` lanes): `self.conda.retry5xx.*`. `tests/selfapps_depcheck.ps1` (`real` and
`conda-full` lanes): `self.depcheck.skip`, `.install` and `.channels`. `tests/selfapps_pep723_writeback.ps1`
(`uv` lane) and `tests/selfapps_pep723_uverr.ps1` (`real` lane): `self.pep723.writeback.*`.
`tests/selfapps_die_writefail.ps1` (`real` lane): `self.softfail.prep`.

**Source:** REAL CI CAPTURE of the push run `50544885182` of `main`, jobs `155960747942` (`real` lane) and `155960747910`
(`conda-full` lane). The messages that no uploaded log prints are source excerpts marked
`[Extrapolated Branch]`. Where a test forces the condition, the text says so.

The merged list is installed into the program's own environment. Under uv, the run then records what is there
and writes the list back into the entry file's header:

**A successful install** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_realapp/~realapp_run1.log`):

```
Sat 12/19/2026 22:05:02.94 [INFO] Installing dependencies -- this may take a few minutes...
Sat 12/19/2026 22:05:03.89 [INFO] UV_USED=1
Sat 12/19/2026 22:05:03.92 [INFO] DEP_INSTALLED_CAPTURED=1
Sat 12/19/2026 22:05:03.94 [INFO] Environment snapshot written: ~environment.lock.txt
Sat 12/19/2026 22:05:04.23 [INFO] REQ-005.11: PEP 723 header write-back succeeded via uv add --script.
```

A person who turns the write-back off with `HP_SKIP_PEP723_WRITEBACK=1` sees the last line of this block:

**Write-back switched off** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_depsrc_conflict/~depsrc_conflict.log`):

```
Sat 12/19/2026 22:25:54.33 [INFO] Installing dependencies -- this may take a few minutes...
Sat 12/19/2026 22:25:54.51 [INFO] UV_USED=1
Sat 12/19/2026 22:25:54.54 [INFO] DEP_INSTALLED_CAPTURED=1
Sat 12/19/2026 22:25:54.55 [INFO] Environment snapshot written: ~environment.lock.txt
Sat 12/19/2026 22:25:54.57 [INFO] REQ-005.11: PEP 723 write-back skipped (HP_SKIP_PEP723_WRITEBACK set).
```

When a package cannot be installed, the run says so and goes on. In the next two runs, `requirements.txt` names
a package that does not exist. Under uv:

**A package that cannot be installed, under uv** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_pip_warn/~pip_warn_bootstrap.log`):

```
Sat 12/19/2026 22:57:11.76 [INFO] Installing dependencies -- this may take a few minutes...
*** Warning: Some requirements may have failed to install.
Sat 12/19/2026 22:57:11.86 [WARN] uv pip install -r requirements.txt failed; some packages may be missing.
Sat 12/19/2026 22:57:11.88 [WARN] UV_FALLBACK reason=dep_install_failed
Sat 12/19/2026 22:57:11.89 [INFO] UV_USED=1
Sat 12/19/2026 22:57:11.94 [INFO] DEP_INSTALLED_CAPTURED=1
Sat 12/19/2026 22:57:11.96 [INFO] Environment snapshot written: ~environment.lock.txt
Sat 12/19/2026 22:57:11.98 [INFO] REQ-005.11: PEP 723 write-back skipped (dependency install did not fully succeed).
```

Under Miniconda the same warning comes after the pip step:

**The same under Miniconda** (REAL CI CAPTURE, run `50544885182`, job `155960747910` (`conda-full` lane), `conda-full/tests/~selftest_pip_warn/~pip_warn_bootstrap.log`):

```
Sat 12/19/2026 23:04:13.70 [INFO] Installing dependencies -- this may take a few minutes...
*** Warning: Some requirements may have failed to install.
Sat 12/19/2026 23:04:20.52 [WARN] pip install -r requirements.txt failed; some packages may be missing.
Sat 12/19/2026 23:04:20.80 [INFO] DEP_INSTALLED_CAPTURED=1
Sat 12/19/2026 23:04:20.82 [INFO] Capturing environment snapshot...
Sat 12/19/2026 23:04:21.94 [INFO] Environment snapshot written: ~environment.lock.txt
```

uv and pip install `requirements.txt` as one unit, so one line that cannot be installed leaves every line out.
When that install fails, setup tries the lines one at a time, each with the lines that already installed, and names
every line it leaves out (README REQ-005.26 to .29, `self.reqfallback.*`, `contract-uv` lane). The index and
constraint lines of the file, such as `--index-url` and `-c`, go into every try. In this file, line 3 names a
package that does not exist:

**One bad line, the others installed** (`~req_one_by_one.py`, `[Extrapolated Branch]`):

```
*** Warning: Some requirements may have failed to install.
[WARN] uv pip install -r requirements.txt failed; some packages may be missing.
[WARN] UV_FALLBACK reason=dep_install_failed
[INFO] Installing requirements.txt failed, so setup tries its lines one at a time.
[WARN] Not installed: line 3 of requirements.txt: pvw-no-such-package-xq7==1.0
[WARN] The other lines of requirements.txt were installed. Fix or remove the lines left out and run setup again.
```

No environment snapshot is written after that, so the next setup installs the whole list again. The other things
setup can say there:

**Other results of the one-at-a-time install** (`[Extrapolated Branch]`):

```
[INFO] Every line of requirements.txt installed one at a time.
[WARN] None of the lines of requirements.txt could be installed one at a time.
[WARN] The package server could not be reached, so setup stopped trying the lines of requirements.txt.
[INFO] requirements.txt uses --hash checks, so setup does not try its lines one at a time.
[INFO] Offline mode: setup does not try the lines of requirements.txt one at a time.
```

A network problem on conda's side is retried once (README REQ-005.2 and REQ-022). Here the test makes the first
attempt fail, and the second one succeeds:

**A retry that works** (REAL CI CAPTURE, run `50544885182`, job `155960747910` (`conda-full` lane), `conda-full/tests/~selftest_conda_retry/~conda_retry_bootstrap.log`):

```
Sat 12/19/2026 23:14:57.07 [INFO] Installing dependencies -- this may take a few minutes...
Conda install failed -- possible network or repository issue. Retrying once...
Retrying package installation...
Sat 12/19/2026 23:15:01.66 [INFO] DEP_INSTALLED_CAPTURED=1
Sat 12/19/2026 23:15:01.67 [INFO] Capturing environment snapshot...
Sat 12/19/2026 23:15:02.78 [INFO] Environment snapshot written: ~environment.lock.txt
```

When the second attempt fails too, the run says where to look and goes on to the per-package fallback (README
REQ-005.3). CI runs this block against a stand-in conda that answers 502 (`self.conda.retry5xx.bounded`), which
records only the log line:

**The retry fails too** (source excerpt of `:conda_bulk_install`, `[Extrapolated Branch]`):

```
*** Package installation could not complete. This may be a temporary network issue.
*** See log file for details: ~setup.log
[WARN] conda bulk: retry after transient failure also failed.
```

A helper the run cannot write, or a record it cannot take, is a warning and not a stop. Here the test makes the
write of the helper that applies the dependency rules fail (`self.softfail.prep`):

**A helper that cannot be written** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_softfail_evidence/prep_console.log`):

```
Sat 12/19/2026 22:21:03.96 [WARN] Could not write ~prep_requirements.py; the dependency rules are skipped, so a package a library needs only at run time may be missing.
*** [INFO] Using requirements.txt for dependencies
*** [INFO] Dependency accuracy depends on file correctness
Sat 12/19/2026 22:21:03.98 [INFO] DEP_LAYER_REQUIREMENTS=1
```

In a run where the test made every provider fail, no interpreter was found, so neither the installed packages nor
the environment snapshot could be recorded:

**Nothing to record** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_sysgate_real/~sys_real_test.log`):

```
Sat 12/19/2026 22:50:54.97 [WARN] DEP_INSTALLED_CAPTURE_FAILED=1
Sat 12/19/2026 22:50:54.99 [INFO] Capturing environment snapshot...
Sat 12/19/2026 22:50:55.00 [WARN] Environment snapshot failed (conda list rc=1).
```

A header write-back that uv refuses says why (the failure is forced by the test):

**uv cannot write the header** (REAL CI CAPTURE, run `50544885182`, job `155960747942` (`real` lane), `real/tests/~selftest_pep723_uverr/~uverr_bootstrap.log`):

```
Sat 12/19/2026 22:38:53.17 [WARN] REQ-005.11: PEP 723 header write-back failed (ERROR:uv_rc_1); continuing.
```

The write-back also stays out of the way when it must: a `.py.lock` file beside the script, a file that is open in
another program or not UTF-8, or a repair that failed. CI checks the sidecar and the non-UTF-8 cases
(`self.pep723.writeback.existing_lockfile` and `.non_utf8`, `uv` lane), but their logs are not uploaded:

**Other reasons the header is left alone** (source excerpt of `:pep723_writeback`, `[Extrapolated Branch]`):

```
[INFO] REQ-005.11: PEP 723 write-back skipped (a .py.lock sidecar already exists).
[INFO] REQ-005.11: PEP 723 write-back skipped (entry file is locked).
[INFO] REQ-005.11: PEP 723 write-back skipped (entry file is not UTF-8).
[INFO] REQ-005.11: PEP 723 write-back skipped (one or more warnfix repairs failed).
[WARN] REQ-005.11: PEP 723 write-back helper produced no output; continuing.
[WARN] REQ-005.11: PEP 723 header write-back returned an unrecognized result; continuing.
```

Last, what the lower tiers and the other records say. Under system Python nothing is installed into the shared
interpreter; under uv a missing lock file is noted; and an environment snapshot that comes back empty is noted:

**Other notes of the install step** (source excerpt of `:after_env_mode_selection` and `:lock_done`, `[Extrapolated Branch]`):

```
[WARN] System fallback: skipping requirement installation.
[WARN] System fallback: skipping warnfix repair installation.
[WARN] UV_FALLBACK reason=lock_failed
[WARN] Environment snapshot: conda list succeeded but output is empty.
```

---

## Part XV: When the preferred Python provider cannot be used

The bootstrapper asks uv first. When uv cannot be had or cannot make the environment, it goes to Miniconda, then
to the embedded Python from python.org, then to a local virtual environment, and to the system Python last
(Scenario 27 shows the question it asks). These scenarios show what the console says on each of those paths.

### Scenario 51: uv cannot be used, or cannot make the environment

**What's tested:** README REQ-009 and REQ-013. `tests/selftest.ps1`: `self.corrupt.uv.*`. `tests/selfapps_net_resilience.ps1`
(`real` lane): `self.netres.uv.*`. `tests/selfapps_uv_venv_fail.ps1` (`contract-uv` lane): `self.uv.venvfail.conda`.

**Source:** REAL CI CAPTURE of the push run `51834370226` (the batch branch at commit `af8053b`, now part of
`main`), job `160250298579` (`uv-dl-fallback` lane), and
source excerpts of the uv step, marked `[Extrapolated Branch]`. The captured runs are forced by the tests.

**The first download address fails and the pinned second one works** (REAL CI CAPTURE, run `51834370226`, job
`160250298579` (`uv-dl-fallback` lane), `uv-dl-fallback/tests/~selftest_corrupt_uv/~corrupt_uv_bootstrap.log`):

```
Fri 12/25/2026 19:41:27.99 [INFO] Trying fallback uv URL: https://github.com/astral-sh/uv/releases/download/0.7.3/uv-x86_64-pc-windows-msvc.zip...
Fri 12/25/2026 19:41:28.17 [INFO] uv download succeeded from fallback URL.
Fri 12/25/2026 19:41:28.92 [INFO] uv: acquired at ~uv_bin\uv.exe
Fri 12/25/2026 19:41:29.33 [INFO] uv-first: Miniconda download skipped.
```

**Offline: uv and Miniconda are not downloaded** (REAL CI CAPTURE, run `51834370226`, job `160250298579`
(`uv-dl-fallback` lane), `uv-dl-fallback/tests/~selftest_venv_fallback/~venv_fallback.log`):

```
Fri 12/25/2026 19:26:18.77 [INFO] REQ-013: Offline mode: skipping uv download.
Fri 12/25/2026 19:26:18.80 [WARN] UV_FALLBACK reason=offline
[INFO] Installing Miniconda into "C:\Users\Public\Documents\Miniconda3"...
Fri 12/25/2026 19:26:18.85 [INFO] REQ-013: Offline mode: skipping Miniconda download.
```

**Other ways the uv step ends** (source excerpt of the uv step, `[Extrapolated Branch]`). A damaged or half
unpacked uv is thrown away and fetched again; when no uv can be had, Miniconda is next:

```
[WARN] Cached uv.exe failed health check; clearing and re-downloading.
[WARN] uv: an earlier unpack did not finish, so the uv files in ~uv_bin are not used as they are and the archive is unpacked again.
[WARN] uv: all download URLs failed.
[WARN] uv: zip too small (0 bytes); skipping extract.
[WARN] uv: the unpack did not end in success, so the uv files left in ~uv_bin are deleted.
[WARN] uv: acquisition failed; will use conda for env creation.
[INFO] uv: ~uv_bin holds the files listed next.
[WARN] UV_FALLBACK reason=acquire_failed
[WARN] uv-first: detect_python via uv run failed; will download Miniconda.
```

**uv cannot make the environment** (source excerpt of `:uv_venv_fail`, `[Extrapolated Branch]`). This happens, for
example, when `runtime.txt` asks for a Python that uv has no build of, such as 3.7 on Windows. uv is tried a second
time without reading the project files, and then Miniconda is used, installed first when the computer has none
(README "Provider fallback trigger"):

```
[WARN] uv: venv creation failed; retrying via uv run --no-project (malformed pyproject.toml guard).
[WARN] uv: uv run --no-project venv also failed; falling back to conda create.
[WARN] uv: venv creation failed; falling back to conda create.
[WARN] UV_FALLBACK reason=venv_create_failed
[INFO] Installing Miniconda into "C:\Users\Public\Documents\Miniconda3"...
```

When the second try works, the run stays with uv and says so: `[INFO] uv: venv created at .uv_env via uv run --no-project fallback`.

### Scenario 52: The embedded Python

**What's tested:** README REQ-009 and REQ-013.16 to REQ-013.18. `tests/selfapps_ux_hardening.ps1`:
`self.embed.fallback.real` and `.decline`, `self.embed.dl.retry`. `tests/selfapps_embed_version.ps1` (`real` lane):
`self.embed.version.*`. `tests/selfapps_net_resilience.ps1` (`real` lane): `self.netres.*`.

**Source:** REAL CI CAPTURE of the push run `51834370226` (the batch branch at commit `af8053b`, now part of
`main`), jobs `160250298579` (`uv-dl-fallback` lane) and
`160250298420` (`real` lane), and source excerpts marked `[Extrapolated Branch]`. The captured runs force the two
providers before this one to fail. After pip, the tier installs setuptools and wheel, which get-pip no longer brings
from Python 3.12 on, so that a package with no wheel can still be built.

**The download, checksum and pip** (REAL CI CAPTURE, run `51834370226`, job `160250298579` (`uv-dl-fallback`
lane), `uv-dl-fallback/tests/~selftest_embed_real/~embed_real.log`):

```
Fri 12/25/2026 19:27:35.44 [WARN] Attempting embedded Python download (REQ-009 Tier 5)...
Fri 12/25/2026 19:27:35.46 [INFO] Downloading embedded Python 3.15.1 from https://www.python.org/ftp/python/3.15.1/python-3.15.1-embed-amd64.zip...
Fri 12/25/2026 19:27:36.52 [INFO] embed fallback: 3.15.1 extracted and verified.
Fri 12/25/2026 19:27:37.36 [INFO] Downloading get-pip.py from https://bootstrap.pypa.io/get-pip.py...
Fri 12/25/2026 19:27:41.71 [INFO] embed fallback ready: D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_embed_real\~embed_python\python.exe
Fri 12/25/2026 19:27:41.73 [BOOT] REQ-009: Selected Python provider: Embedded Python (python.org).
```

**A version the folder asks for** (REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_embed_ver_range/~embver_boot.log`):

```
Fri 12/25/2026 20:34:54.92 [INFO] embed fallback: a Python version request was found in this folder.
Fri 12/25/2026 20:34:55.78 [INFO] embed fallback: swapped to requested Python 3.12.
```

**When a step of this tier fails** (source excerpt of `:try_embed_fallback` and `:download_get_pip`,
`[Extrapolated Branch]`). The download and the unpack are each tried once more; a failed tier hands over to the
local virtual environment:

```
[WARN] embed fallback: download failed (both curl and PowerShell).
[WARN] embed fallback: could not write ~embed_extract.ps1.
[WARN] embed fallback: checksum verification or extraction failed; retrying download once.
[WARN] embed fallback: checksum verification or extraction failed.
[WARN] embed fallback: swap move failed; interpreter may be missing.
[WARN] embed fallback: interpreter missing after version-check stage.
[INFO] embed fallback: swapped to Python 3.10.
[WARN] REQ-009: requested Python not in embed table; using 3.10 instead.
[INFO] REQ-013: Offline mode: skipping get-pip.py download.
[INFO] Trying fallback get-pip.py URL: https://raw.githubusercontent.com/pypa/get-pip/main/public/get-pip.py...
[INFO] get-pip.py download succeeded from fallback URL.
[WARN] get-pip.py: all download URLs failed.
[WARN] embed fallback: get-pip.py download failed.
[WARN] embed fallback: get-pip.py bootstrap failed.
[WARN] embed fallback: setuptools and wheel could not be installed, so a package with no wheel may not install.
[WARN] embed fallback: interpreter created but failed canary probe (import sys, pip).
```

### Scenario 53: A local virtual environment

**What's tested:** README REQ-023. `tests/selfapps_ux_hardening.ps1`: `self.venv.*`. `tests/selfapps_venv_probe.ps1`
(`real` lane): `self.venvprobe.*`.

**Source:** REAL CI CAPTURE of the push run `51834370226` (the batch branch at commit `af8053b`, now part of
`main`), job `160250298579` (`uv-dl-fallback` lane), and
source excerpts marked `[Extrapolated Branch]`. The captured runs force the tiers before this one, and the second
one also forces the first `python -m venv` to fail.

**The virtual environment of the Python already on the computer** (REAL CI CAPTURE, run `51834370226`, job
`160250298579` (`uv-dl-fallback` lane), `uv-dl-fallback/tests/~selftest_venv_fallback/~venv_fallback.log`):

```
Fri 12/25/2026 19:26:18.95 [WARN] Attempting venv fallback...
Fri 12/25/2026 19:26:23.30 [INFO] venv fallback ready: D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_venv_fallback\.venv\Scripts\python.exe
Fri 12/25/2026 19:26:23.32 [BOOT] REQ-009: Selected Python provider: Local venv (fallback).
```

**A Python without `ensurepip`** (REAL CI CAPTURE, same run and job,
`uv-dl-fallback/tests/~selftest_venv_nopip_retry/~venv_nopip.log`):

```
Fri 12/25/2026 19:26:59.78 [WARN] Attempting venv fallback...
Fri 12/25/2026 19:26:59.93 [WARN] venv fallback: python -m venv failed; retrying once with --without-pip.
Fri 12/25/2026 19:27:00.06 [INFO] Downloading get-pip.py from https://bootstrap.pypa.io/get-pip.py...
Fri 12/25/2026 19:27:05.25 [INFO] venv fallback: pip bootstrapped successfully via get-pip.py.
Fri 12/25/2026 19:27:05.31 [INFO] venv fallback ready: D:\a\Python_vs_Windows\Python_vs_Windows\tests\~selftest_venv_nopip_retry\.venv\Scripts\python.exe
Fri 12/25/2026 19:27:05.33 [BOOT] REQ-009: Selected Python provider: Local venv (fallback).
```

**When it cannot be made** (source excerpt of `:try_venv_fallback`, `[Extrapolated Branch]`). A venv whose
interpreter does not start, for example because a DLL is missing, is refused too:

```
[WARN] venv fallback: system Python not found.
[WARN] venv fallback: python -m venv --without-pip also failed.
[WARN] venv fallback: interpreter missing after --without-pip creation.
[WARN] venv fallback: get-pip.py download failed; venv has no pip.
[WARN] venv fallback: get-pip.py bootstrap failed.
[WARN] venv fallback: interpreter missing after creation.
[WARN] venv fallback: interpreter created but failed canary probe (import sys).
```

### Scenario 54: Miniconda, the PVW_PROVIDER switch and the memory of what worked

**What's tested:** README REQ-009, REQ-013, REQ-020 and REQ-022. `tests/selfapps_provider_memory.ps1`:
`self.provider.*`. `tests/selfapps_conda_evict.ps1` (`contract-uv` lane): `self.corrupt.conda.evict.*`.

**Source:** REAL CI CAPTURE of the push run `51834370226` (the batch branch at commit `af8053b`, now part of
`main`), jobs `160250298536` (`uv` lane) and
`160250298420` (`real` lane), and source excerpts marked `[Extrapolated Branch]`. The captured runs use temporary
folders in place of `%PUBLIC%`, and the failed environment is forced by the test.

**Asking for Miniconda with `PVW_PROVIDER=conda`** (REAL CI CAPTURE, run `51834370226`, job `160250298536` (`uv`
lane), `uv/tests/~selftest_provider_forced/~pv_forced2_bootstrap.log`):

```
Fri 12/25/2026 19:35:52.72 [INFO] PVW_PROVIDER=conda: using conda only for this run, no other provider will be tried. Remove PVW_PROVIDER to go back to the normal order.
Fri 12/25/2026 19:35:53.41 [INFO] Fast path: not reusing dist\_selftest_provider_forced.exe because your .py or requirements files changed since it was built, or no build record was found; it will be rebuilt.
Fri 12/25/2026 19:35:53.44 [INFO] uv: UV_PYTHON_PREFERENCE=only-managed (orchestration uses managed Python).
Fri 12/25/2026 19:35:53.46 [INFO] uv: skipped (PVW_PROVIDER=conda).
```

```
[INFO] Installing Miniconda into "C:\Users\runneradmin\AppData\Local\Temp\pvw_public_forced_e33c3ca4\Documents\Miniconda3"...
Fri 12/25/2026 19:35:54.18 [INFO] Downloading Miniconda from https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe...
Fri 12/25/2026 19:35:54.94 [INFO] Launching Miniconda AllUsers installer (timeout ceiling: 3600000 ms).
Fri 12/25/2026 19:36:44.93 [INFO] Miniconda installed successfully.
```

**Under the switch a failure stops here** (REAL CI CAPTURE, run `51834370226`, job `160250298536` (`uv` lane),
`uv/tests/~selftest_provider_forcedstop/~pv_stop_bootstrap.log`):

```
Fri 12/25/2026 19:40:18.14 [ERROR] conda env create failed.
Fri 12/25/2026 19:40:18.15 [INFO] Conda-only mode: skipping fallback attempts.
Fri 12/25/2026 19:40:18.17 [HINT] PVW_PROVIDER=conda is set, so no other provider was tried. Run again without PVW_PROVIDER to let the normal provider order try.
```

**Any other value of the switch** (REAL CI CAPTURE, run `51834370226`, job `160250298420` (`real` lane),
`real/tests/~selftest_provider_invalid1/~pv_invalid_bootstrap.log`):

```
Fri 12/25/2026 19:30:42.04 [ERROR] PVW_PROVIDER has a value this bootstrapper does not accept. The only accepted value is conda. Remove PVW_PROVIDER or set it to conda.
```

**A program that needed Miniconda last time starts there** (REAL CI CAPTURE, run `51834370226`, job
`160250298536` (`uv` lane), `uv/tests/~selftest_provider_remember/~pv_rem2_bootstrap.log`):

```
Fri 12/25/2026 19:38:45.03 [INFO] Provider memory: starting with conda, the provider that worked for this program last time. To go back to the normal order, delete ~provider.state.json in this folder.
Fri 12/25/2026 19:38:45.05 [INFO] uv: UV_PYTHON_PREFERENCE=only-managed (orchestration uses managed Python).
Fri 12/25/2026 19:38:45.07 [INFO] uv: skipped (provider memory: conda).
```

**What Miniconda itself can say** (source excerpt of the Miniconda steps, `[Extrapolated Branch]`). A failed
download is tried with a second address, a damaged install is offered for reinstall (Scenario 12 shows that
question), and when no environment can be made the run says so:

```
[INFO] Trying fallback Miniconda URL: https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe...
[INFO] Miniconda download succeeded from fallback URL.
[WARN] Miniconda: all download URLs failed.
[ERROR] Miniconda install failed (both AllUsers and JustMe).
[ERROR] conda.bat not found after bootstrap.
[ERROR] 'conda' not found on PATH after bootstrap.
*** Conda environment creation could not complete. This may be a temporary network issue.
[WARN] conda create: retry after transient failure also failed.
[ERROR] python.exe missing from conda environment.
[INFO] conda create: dropping the write-back-derived exact Python pin; conda will resolve its own latest compatible Python instead.
[INFO] conda create: dropping the write-back-derived exact Python pin; using the original pre-write-back Python constraint instead.
[INFO] runtime.txt holds the exact Python version an earlier run of this bootstrapper wrote. Ignoring it so conda can choose a version it has.
[WARN] Could not stage ~condarc; the environment gets no .condarc, and every conda command of this run names conda-forge itself.
[WARN] Could not write .condarc into the new environment; every conda command of this run names conda-forge itself.
[WARN] REQ-009: cascade target conda create failed; keeping current build.
[INFO] REQ-009: conda-only mode; cascade beyond conda suppressed; keeping current build.
```
