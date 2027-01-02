# NDJSON Surface -- Python_vs_Windows

**This file is NOT auto-loaded into every session's context** (unlike
`docs/agent-lessons-learned.md` and `docs/agent-interconnect.md`, which CLAUDE.md's own `@import`
lines pull in automatically -- moved out of auto-load 2026-08-30, ~17k tokens of pure registry
content with no forward-looking guidance most sessions need). Read it on demand: when adding,
renaming, or removing an NDJSON row, or debugging why a row is missing from a CI artifact.

It lists all known NDJSON rows by lane and test source.

The diagnostics site is the authoritative source of truth for live row counts:
https://mixmansoundude.github.io/Python_vs_Windows/

**AGENT DIRECTIVE: When new NDJSON rows are added (new selfapps files, new harness checks),
update this file in the same commit. Row IDs listed here act as a registry to catch
accidental removal or unexpected additions.**

**Removing or renaming a row also changes `tests/expected_rows/<lane>.txt` (Item 98).** Those lists name the
rows each lane must write before `run_tests.bat`; the aggregate gate fails when one is missing from the lane's
artifact. `python -m pytest tests/test_expected_rows.py` names the file and id to take out (it checks every listed
id against this registry). A new row needs no list change; add it to a list only after it has appeared in the
green runs of that lane (`python tools/check_expected_rows.py generate --results <run dirs> --baseline
tests/expected_rows` writes the ids present in every run it is given).
**The same holds for `tests/expected_rows_post/<lane>.txt` (Item 104)**: those lists name the rows each lane must have in
the file `run_tests.bat` leaves behind (the harness `batch.*` rows, `self.stub.*`, `entry.helper.ok` and the rows
`selftest.ps1` and `selftests.ps1` write), checked against the `post_harness_rows-selftest-*` artifact; the same unit test
checks them against this registry, and `generate --stage post` writes them.

**House rule: this file is the registry itself (row id -> emitting test/lane/mechanism), not a
narrative.** Keep annotations to what a row means and how it's gated. A row's own MECHANISM
(why the underlying feature works the way it does) belongs in `docs/agent-interconnect.md` or
`docs/agent-lessons-learned.md` -- point there instead of re-explaining it here. The "how this
row was found/fixed" bug-hunt detail belongs in `docs/agent-closed-backlog.md`.

---

## CI-artifacts NDJSON (selfapps tests, conda-full lane)

```
self.harness.started, self.bootstrap.state, self.empty_repo.msg,
self.empty_repo.no_spurious_warn,
self.env.smoke.conda, self.env.smoke.run, self.env.smoke.uv, self.env.smoke.minicondafolder, self.env.smoke.progress, envsmoke.run,
self.uv.managed.interpreter,
self.exe.build, self.exe.run, self.exe.build.xfail,
self.builder.override,
self.exe.smokerun.xfail, self.exe.smokerun.exedata.xfail, self.exe.smokerun.exedyn.xfail,
self.hint.hidden_import.wording,
self.exe.smokerun.cwd_consistency,
self.exe.fastpath.graceful, self.skiphooks.combined,
self.fastpath,
self.failfast.probe.fastfail, self.failfast.probe.alive, self.failfast.probe.seconds, self.failfast.probe,
self.honest.fastpath.note, self.honest.fastpath.outcome,
self.checkpoint.accept, self.checkpoint.decline,
self.checkpoint.risk (real and conda-full lanes -- selfapps_postexec_checkpoint.ps1; REQ-018.8, Item 94a, and the risk half of REQ-018.2, whose consent half is in the selfapps-repair-consent section:
one verdict over the accepted and the declined run, the prompt block from `Verification finished -- see the Run Status above.`
to the line that records the decision says `running it twice could cause harm`; an empty block fails the row),
self.checkpoint.reason (same script and lanes; REQ-018.8 and REQ-018.38: read from the accepted and the declined console, the three lines of the offer, the heading, the
line `As an extra diagnostic check, you can run your program again now via the interpreter.` and the risk sentence, each appear exactly once, in that order and
directly one after the other, so the reason for the second run comes before the question and the risk),
self.entry.entry1, self.entry.entryA, self.entry.entryB, self.entry.entryC, self.entry.entryD, self.entry.entryE,
self.entry.guard, self.entry.fallback, self.entry.fallback.guard, self.entry.ignored,
self.entry.helper.invoke.absent, self.entry.results, self.entry.spaced-path, self.entry.picker,
self.entry.picker.overflow, self.entry.picker.number, self.entry.picker.metafile, self.entry.picker.helper,
self.entry.testmodule.guard, self.entry.testmodule.library, self.entry.testmodule.script, self.entry.testmodule.only
(real, conda-full and every other lane -- selfapps_entry.ps1; REQ-002.27 and .28, Item 125: a test module is not taken as the entry while the folder holds a
program file; `.guard` and `.library` are the two that were red before the fix, `.script` is the control that a test_*.py file without a framework import stays
a candidate, `.only` is the control that a folder of nothing but test modules still runs one),
self.entry.pyproject_script, self.entry.pyproject_script.two, self.entry.pyproject_script.comment, self.entry.pyproject_script.quotes,
self.entry.pyproject_script.multiline
(real, conda-full and every other lane -- selfapps_entry.ps1; REQ-002.29 and .30: a folder with no top-level `.py` file whose pyproject.toml
names one command in `[project.scripts]` gets `run_<command>.py`, which is chosen as the entry and, run by the CI-skip path's system Python,
prints the target's output; `.two` is the control that two different targets make no file and the run still ends with no Python files and
the subfolder hint; `.comment` is a `#` comment holding cmd.exe operators after the target, which must run nothing and stay out of the
launcher; `.quotes` is a second target in single quotes, which the reader does not take, so nothing is made; `.multiline` is a
multi-line string shaped like a scripts table, which is not one, so nothing is made),
self.entry.package_main, self.entry.package_main.two, self.entry.package_main.unknown
(real, conda-full and every other lane -- selfapps_entry.ps1; REQ-002.31 and .32: a folder with no top-level `.py` file and no pyproject.toml
command whose one package folder holds `__init__.py` and `__main__.py` gets `run_<package>.py`, which is chosen as the entry and, run by the
CI-skip path's system Python, runs `__main__.py` as the main module, where both its imports, by package name and relative, work; a folder with only
`__main__.py` sits beside it and does not count; `.two` is the control that two such packages make no file and the run
still ends with no Python files; `.unknown` is a valid package beside one named `bad-name`, a name the reader does not take, so nothing is made),
self.entry.req011.crossdir, self.entry.req011.sameDir, self.entry.req011.case, self.isolation.req010.pythonpath,
entry.single.direct, entry.expected, helper.invoke,
self.envname.hyphen, self.envname.ampersand, self.envname.longname, self.envname.longtrim,
self.envname.dotted, self.envname.allsep, self.size.tripwire,
reqspec.translate.{gte,eq,compat,gt,neq,lte}, reqspec.conda.dryrun,
reqspec.conda.channelpin, reqspec.conda.dryrun.failcase,
reqspec.conda.channelpin.req006, reqspec.conda.dryrun.req006,
reqspec.gte.explicit,
reqspec.install.import, reqspec.ingest.translate,
reqspec.ingest.conda.dryrun, reqspec.ingest.install.import,
reqspec.retry.{once,bounded,nontransient,classify},
self.depcheck.install, self.depcheck.skip, self.depcheck.channels,
pipreqs.install, pipreqs.run,
self.parse_warn.table,
self.exe.warnfix.install, self.exe.warnfix.pass, self.exe.warnfix.xfail,
self.exe.warnfix.real, self.exe.warnfix.real_warnfix,
self.exe.warnfix.real_warnfix_delayed,
self.collect.submodules,
self.exe.hidden_import, self.exe.hidden_import.exhaust,
self.preflight.syntax,
self.preflight.attribution (real and conda-full lanes -- selfapps_preflight.ps1; REQ-021.3, Item 94a: the console text
between the syntax-error heading and `Fix the syntax error shown above` says the mistake is in the own program and rules out
dependencies and the EXE build; an empty block fails the row),
self.preflight.pycache.unwritable, self.preflight.pycache.litter, self.preflight.syntax.compiler (real lane only --
selfapps_preflight_pycache.ps1; REQ-021.4, REQ-021.5 and REQ-021.6, CLAUDE.md Item 83; the third row passes before
and after the fix on purpose: a `return` outside a function is accepted by ast.parse and rejected only by the
compiler, so it pins that the in-memory check stays as strict as py_compile was),
self.preflight.no_powershell, self.preflight.ps_check_fail, self.preflight.lf_only,
self.preflight.cwd_not_writable, self.preflight.ps_capability_fail,
self.preflight.package, self.preflight.package.launcher, self.preflight.package.starter, self.preflight.package.above,
self.preflight.package.keep (real and conda-full lanes -- selfapps_preflight.ps1; REQ-021.8 to REQ-021.14 and REQ-016.20:
an entry file with an unguarded module-level dot import belongs to a package. First row: an automated run shows the
steps before anything is installed, changes nothing above and stops with state error, exit 1; the cut-out gate also runs
with a screen helper that fails, which still stops, and with no check, which goes on. `.launcher` does the
printed steps by hand and needs the program's output, state ok and the note about options, which it also cuts out of
run_setup.bat and runs for an entry given with its full path. `.starter` answers S through
`HP_TEST_PACKAGE_ANSWER`: only the starter file, with the printed lines; and it runs the cut-out answer lines with nine
answers, where only a whole A or S counts. `.above` answers A from another folder, with
arguments, below `R&D files`: starter and copy written, that run ends ok, and its EXE prints the package's output.
`.keep` answers A with a different starter file already above: it is kept and no choice is offered),
self.preflight.encoding (real and conda-full lanes -- selfapps_preflight.ps1; REQ-021.7: an entry saved by Notepad
in the ANSI code page, cp1252 with no coding line, is reported as not saved as UTF-8, names line 2, says Save As, is in
the setup log, state error, no build, and the syntax-error heading is absent; from the real-world row notepad_ansi, PR #566),
self.preflight.syntax.pasted_pip, self.preflight.syntax.pasted_path, self.preflight.syntax.pasted_fixed (real and conda-full lanes --
selfapps_preflight.ps1; REQ-021.18 and .19: one program with a pasted `!pip install` line and a "C:\Users" string is
bootstrapped three times; the first two runs must stop with a hint that names the line and prints the changed line, on
the console and in the setup log, and the third, with only those two lines put in, must run and have the package),
self.preflight.syntax.hint_emit_fail (same lanes and script; REQ-021.2: with HP_TEST_FORCE_EMIT_FAIL=HP_SYNTAX_HINT the report
stays whole and has no hint; green before and after by design),
self.entrysmoke.no_interpreter_guard,
self.nointerp.onestop (conda-full lane -- selfapps_entrysmoke_no_interpreter.ps1; README REQ-016.8, Item 46: one stop, one key press),
self.cascade.detect, self.cascade.consent, self.cascade.timed, self.cascade.nonint,
self.cascade.exec (uv lane only -- selfapps_cascade.ps1; non-gating),
self.cascade.conda_create_fail (uv lane only -- selfapps_cascade_conda_create_fail.ps1; non-gating),
self.layered_e2e.chain (cache lane only -- selfapps_layered_e2e.ps1; non-gating),
self.gribapi_hook_probe.hidden_import (conda-full lane only -- selfapps_gribapi_hook_probe.ps1; non-gating),
self.conda.bothfail (uv lane only -- selfapps_conda_bothfail.ps1; non-gating),
self.console.tiering (uv lane only -- selfapps_console_tiering.ps1; non-gating),
self.exe.build.tiera (uv lane only -- selfapps_nuitka_tiera.ps1; non-gating),
self.exe.tiera.hidden_skip (uv lane only -- selfapps_nuitka_tiera_hidden_skip.ps1; non-gating),
self.nuitka.launchcache (uv lane only -- selfapps_nuitka_launchcache.ps1; non-gating),
self.nuitka.cachesafety (uv lane only -- selfapps_nuitka_cachesafety.ps1; non-gating),
self.optbuild.offer (uv lane only -- selfapps_optimized_build.ps1; non-gating),
self.parse_warn.table.v6, self.parse_warn.pytest,
self.heuristics.pytest,
self.pytest.unit,
self.runtime.writeback,
self.pandas.openpyxl.install, self.pandas.openpyxl.import,
pandas_excel.translate, pandas_excel.conda.install, pandas_excel.conda.install.req006,
pandas_excel.runtime,
pipgap.conda.miss, pipgap.pip.fill, pipgap.import,
pyvisa.detect, pyvisa.nivisa.branch, pyvisa.nivisa.outcome, pyvisa.nivisa.reason, pyvisa.nivisa.warn, pyvisa.nivisa.disabled,
pyproject.precedence.detect, pyproject.precedence.writeback,
pyproject.dep.detect, pyproject.dep.noproj,
self.prime.bootstrap, self.prime.run, self.prime.spaced-path,
self.prime.exe.build, self.prime.exe.run,
self.ux.connectivity.offline.n, self.ux.connectivity.prompt.shown,
self.ux.connectivity.offline.uv.skip, self.ux.connectivity.offline.conda.skip,
self.ux.connectivity.online, self.ux.connectivity.retry, self.ux.connectivity.override,
self.ux.connectivity.empty, self.ux.connectivity.nonint,
self.ux.system.gate.n, self.ux.system.gate.prompt, self.ux.system.gate.real, self.ux.system.gate.accept,
self.ux.system.gate.empty, self.ux.system.gate.ci, self.ux.system.gate.nonint,
self.ux.gitignore.merge, self.ux.gitignore.preserve, self.ux.gitignore.idem, self.ux.gitignore.create,
self.ux.gitattributes.merge, self.ux.gitattributes.idem, self.ux.gitattributes.migrate, self.ux.gitattributes.append,
self.ux.postflight,
self.venv.fallback, self.venv.canary_fail, self.venv.nopip_retry, self.entry.override,
self.embed.fallback.decline, self.embed.fallback.real, self.embed.dl.retry
```

## justme-test lane rows (flag-triggered)

```
conda.install.justme
```

## dl-fallback lane rows

### justme-test lane (HP_TEST_CONDA_DL_FALLBACK=1 + HP_TEST_FORCE_UV_FAIL=1)

`self.dl.conda.fallback` fires as a real test (Miniconda fallback URL exercised).
`self.dl.uv.fallback` passes with skip=true (HP_TEST_FORCE_UV_FAIL bypasses uv before download).

```
self.dl.conda.fallback, self.dl.uv.fallback
```

### uv-dl-fallback lane (HP_TEST_UV_DL_FALLBACK=1, non-gating)

`self.dl.uv.fallback` fires as a real test (primary uv URL replaced with invalid URL;
fallback URL is tried and uv is acquired). `self.dl.conda.fallback` passes with skip=true
(Miniconda DL fallback is not exercised in this lane).

```
self.dl.conda.fallback, self.dl.uv.fallback
```

## contract-uv lane rows: the periodic conda base update (`selfapps_conda_update.ps1`)

The real `:conda_base_update` and `:log` blocks of `run_setup.bat` run under cmd.exe against a stub `conda.bat`, so no
Miniconda and no network are involved and the lane's own conda is never updated (a real `conda update -n base` changes
conda for every row after it, which is why the earlier log-reading version of the script was wired into no lane).
`self.conda.base.update`: no record, and a record 31 days old, each update conda once and write the record; the
"running" message is on the console and in the log as one line and no stray file appears. `.skip`: a first install and
a one day old record do not call conda, and the skip message prints. `.failed`: conda ends with 1, warned, no record.
`.crashed`: conda ends with a negative code, the same as a failure (the Item 113 rule). The first version of the two
messages held `<` and `>=`, which `:log` hands to cmd.exe as redirects: the skip line failed with "The system cannot
find the file specified." and the running line was written into a file named `30` in the user's folder
(`tests/test_conda_update.py` now holds every message to no shell operator).

```
self.conda.base.update, self.conda.base.update.skip, self.conda.base.update.failed, self.conda.base.update.crashed
```

## contract-uv lane rows: a `uv venv` that fails reaches Miniconda (`selfapps_uv_venv_fail.ps1`, gating, Item 141)

README REQ-009 (an environment creation that fails cascades to the next provider tier) for the uv tier. One real
bootstrap of a folder whose `runtime.txt` names `python-3.7`: uv has no Python 3.7 for Windows, so `uv venv` fails.
The bootstrapper then has to install Miniconda, which the uv-first start had not downloaded, and run the program under
Python 3.7. The row requires the uv-first line, the `UV_FALLBACK reason=venv_create_failed` line, Miniconda installed
into the run's own empty `PUBLIC` (the launch file records it with `set PUBLIC>`), the conda provider line, the
interpreter under that Miniconda's environment, the program's `VENVFAIL_APP_RAN 3.7` line in `~run.out.txt`, state `ok`
with exit code 0 and `runtime.txt` unchanged. It is skipped (pass, `skip`) under `HP_FORCE_CONDA_ONLY` and off Windows.

```
self.uv.venvfail.conda
```

## contract-uv lane rows (flag-triggered)

```
self.contract.uv
self.contract.uv.pyver
self.contract.uv.pyver.range
self.contract.uv.pyver.exactpin
self.contract.uv.pyver.conflict
self.contract.uv.pyver.nopin
self.uv.first.miniconda.skip
```

## contract-uv-fail lane rows (HP_TEST_UV_FAIL=1, flag-triggered)

```
self.contract.uv.fail
```

## Dynamic-tests NDJSON (dynamic_tests.py, selftest artifact `dynamic/` subdirectory)

```
pr.to_conda (x many), pr.pandas.openpyxl, pr.pandas.xlsxwriter,
pr.requests.certifi, pr.sqlalchemy.pymysql, pr.matplotlib.tk,
pr.cryptography.cffi, pr.pycryptodome.cffi,
app.visa.detect, app.pyserial.detect,
dp.pep440 (x many), dp.detect.runtime, dp.detect.pyproject,
entry.select.single, entry.select.main_vs_app, entry.select.common_vs_generic,
helpers.run_setup, bootstrap.status,
helpers.decode.~detect_python.py, helpers.decode.~prep_requirements.py,
helpers.decode.~print_pyver.py, helpers.decode.~detect_visa.py,
helpers.decode.~find_entry.py
```

The `helpers.*`/`bootstrap.status` rows fire from `tests/dynamic_tests.py`'s own
`ensure_extracted()` payload-decode loop and `main()`'s status-file read: `helpers.run_setup`
only on the rare `run_setup.bat missing` guard; `bootstrap.status` once per run; the 5
`helpers.decode.*` rows once per embedded helper payload decoded out of `run_setup.bat`.

**These rows never appear in this repo's own lanes, by design.** The "Run dynamic tests (if present)" step runs
`tests/dynamic_tests.py` only when `~bootstrap.status.json` at the repo root reports `state=ok`; this repo has no
`.py` entry at its root, so the state is `no_python_files`, the step writes `SKIPPED: no_python_files`, removes
`~dynamic-results.ndjson` and returns. `tests/dynamic_tests.py` is a template that a consumer repo gets together
with `run_setup.bat` (`tests/README_TESTS.txt` says so); the same logic is covered here by the pytest files
`test_detect_python.py`, `test_find_entry.py`, `test_heuristics.py` and `test_pyproj_deps.py`. The registry check lists
the ids above under "never observed in this run's artifacts"; that is expected, not a gap.

## Test-logs NDJSON (harness/selftest, additional rows)

```
file.hash, bootstrap.state, bootstrap.exit, emit.extract (x many),
batch.delayed.off, batch.delayed.enable_absent, batch.bang.scan,
conda.channels, pipreqs.flags, pyi.onefile, tilde.naming,
visa.detect, emit.helpers, env.state.write, dep.check.parse_lock,
dp.compat, prep.multi.constraint, batch.paren.balance, env.foldername,
conda.path, conda.url, env.mode,
self.warnfix.platform_filter, self.exe.smokerun, helper.find_entry.syntax, entry.helper.ok,
self.cache.corrupted, self.cache.bootstrap.failed, self.cache.selfheal.fired,
meta.env.mode, workflow.lint,
version.metadata,
host.env.os, host.env.ps, host.env.python,
batch.req009.venv_unconditional, batch.req009.provider_logs, batch.req009.cascade_detect, batch.req009.cascade_consent, batch.req009.cascade_exec,
batch.req010.isolation, batch.req011.dircheck, batch.req012.skiphooks,
batch.entrysmoke.no_interpreter_guard,
batch.req002.findentry_cli, batch.req002.findentry_run, batch.req002.entry_log, batch.req002.findentry_payload,
batch.req002.picker,
batch.ux.pause.gated,
batch.dep.diff.trace,
batch.conda.warmup,
batch.req013.connectivity,
batch.req014.consent,
batch.wording.nuitka_duration, batch.wording.optbuild_rerun, batch.optbuild.noninteractive_default, batch.wording.interpreter_prompt_note,
batch.conda.probe.deferred,
uv.python.preference.configured,
batch.script_root.trailing_backslash,
batch.progress.conda_create, batch.progress.pyi_build, batch.progress.dep_install,
batch.fastpath.hash_write,
batch.warnfix.fresh_build_ok_clear,
batch.pyi.collect.precheck,
batch.pyi.hidden_import.recover,
batch.smoke.kill_warn,
batch.preflight.compile,
batch.req007.provider_build,
batch.smoke.telemetry,
batch.smoke.single_verify,
batch.failfast.probe,
batch.postexec.checkpoint,
batch.dll_bundle.ndjson,
batch.dll_bundle.pct_sanitizer,
batch.dll_bundle.second_pass,
batch.dll_bundle.caveat_hint,
self.dll_bundle.recover,
self.bootstrap.state, self.empty_repo.msg, self.empty_repo.no_spurious_warn,
self.empty_repo.pytxt_hint,
self.empty_repo.subfolder_hint, self.empty_repo.subfolder_hint_neg,
self.empty_repo.subfolder_hint_pct,
self.empty_repo.deep_main_hint, self.empty_repo.deep_main_hint_neg (selftest.ps1; REQ-002, change 6: with no .py at
the top level, a __main__.py up to five folders down is named, skipping dist, build, venv, env, node_modules, __pycache__,
~ and dot folders and any folder holding pyvenv.cfg or conda-meta; the _neg row pins the depth limit and the skips),
self.empty_repo.deep_main_hint_pkg, self.empty_repo.deep_main_hint_pkg_nested, self.empty_repo.deep_main_hint_pkg_scripts,
self.empty_repo.deep_main_hint_pkg_here, self.empty_repo.deep_main_hint_pkg_two, self.empty_repo.deep_main_hint_pkg_badname
(selftest.ps1; REQ-002.35 to .37, Item 150: a __main__.py in a package -- the hint names the folder above the top package
and never a folder inside a package, and says when setup cannot start the package by itself; _two is two runnable
packages in one folder and _badname a runnable package beside one whose name the launcher does not take; `details` holds
the hint lines the console showed, `consoleBlock` and `setupLogBlock` count the expected lines),
self.harness.started,
self.stub.fastpath, self.stub.rebuild, self.stub.state_skip,
self.stub.conda_retry, self.stub.conda_create_retry, self.stub.conda_perpkg, self.stub.pip_warn,
self.stub.conda_create_exhausted, self.stub.conda_create_nonretry,
self.stub.pipreqs_version_fail,
self.stub.lock_start, self.stub.lock_no_leak,
self.stub.lock_held_message, self.stub.lock_held_decline, self.stub.lock_held_kept, self.stub.lock_held_nostatus,
self.stub.lock_stale_evict, self.stub.lock_indeterminate, self.stub.lock_evict_blocked,
self.stub.low_disk_warn, self.stub.low_disk_continues, self.stub.low_disk_absent, self.stub.low_disk_unreadable,
self.pipreqs.warn.gated,
self.dep.diff.trace, self.litter.appfolder, self.elevation.logged, self.nivisa.not_required,
self.warn.onedrive, self.warn.path_negative, self.warn.sysdir,
self.guardrail.g1, self.guardrail.g2, self.guardrail.g3,
self.pep723.valid, self.pep723.uvformat, self.pep723.malformed, self.pep723.pyproject.merge,
self.pyproject.malformed,
self.corrupt.conda.detect,
self.corrupt.conda.heal.decline,
self.corrupt.conda.heal.accept,
self.corrupt.conda.override_exit,
self.corrupt.conda.real_detect, self.corrupt.conda.real_ci, self.corrupt.conda.real_ask,
self.corrupt.conda.real_decline, self.corrupt.conda.real_locked, self.corrupt.conda.real_override,
self.corrupt.conda.real_nonint,
self.corrupt.uv.detect, self.corrupt.uv.real_probe,
diag.conda.available, diag.conda.available.gate
```

`self.corrupt.conda.override_exit` covers the `PVW_CONDA_EXE` super-user-override's corrupt-conda
path (`:corrupt_override_exit`, distinct "fix manually, do not self-heal" messaging) -- unlike its
three `self.corrupt.conda.*` siblings, NOT gated on Miniconda already being on disk (setting
`PVW_CONDA_EXE` unconditionally sets `CONDA_BAT` before the install-if-missing block runs).

The `self.corrupt.conda.real_*` rows and `self.corrupt.uv.real_probe` (`tests/selftest.ps1`, every lane,
REQ-020.1 to .4, .6, .7 and .8) run the REAL health check: the hook-based rows above skip it and need Miniconda on
disk. They give the child run a private `PUBLIC` folder whose `Documents\Miniconda3\condabin\conda.bat` is a stub that
exits 1, with `HP_FORCE_CONDA_ONLY=1` and `HP_CI_TEST_CONDA_DL` cleared (no 150 MB probe download). `real_ask` pipes
`n` into a run without `HP_CI_LANE`; `real_locked` answers Y with a file of the stub installation held open, so the
deletion leaves the folder (exit 3); `real_override` names the stub in `PVW_CONDA_EXE` and requires that nothing is
deleted. `real_nonint` (Item 135, REQ-020.2 and .3) pipes the same `n` into a run without `HP_CI_LANE` that
sets only `HP_NONINTERACTIVE`: the run must stop with exit code 2 and the decline line, keep the installation and never
print the question, which only the read prints. `uv.real_probe` puts a text file in place of `~uv_bin\uv.exe` with `HP_OFFLINE_MODE=1` (skipped in the
conda-only lane): it requires the health-check warning, the removed file and the offline-download line.

```
self.corrupt.conda.evict.install, self.corrupt.conda.evict.installfail
```

The two `self.corrupt.conda.evict.*` rows (`tests/selfapps_conda_evict.ps1`, `contract-uv` lane, gating, Item 122) cover REQ-020.5
(`req` tag `REQ-020.5` on `.install`) and REQ-020.9 (`REQ-020.9` on `.installfail`), which the README used to call "shown by
inspection". The script cuts `:evict_and_rebuild` (up to `:conda_bulk_install`) and `:select_conda_bat` (up to
`:download_miniconda_exe`) out of `run_setup.bat` and runs them under cmd.exe against a driver of stubs (`:log`, `:die`,
`:download_miniconda_exe`, `:try_conda_install`) in three scenarios, each with a private `PUBLIC` folder that holds a damaged
installation (a `conda.bat` that exits 1, a marker file, a nested folder): `evict` (the answer Y, the stub install leaves a fresh
`condabin\conda.bat`: the damaged folder is gone, the download came after the deletion, the install had its installer, the run
goes on with `CONDA_BAT` set and `HP_CONDA_JUST_INSTALLED=1`, `HP_ENV_STATE_RESULT` is cleared, and `conda.bat info` of the fresh
installation answers 0), `control` (the test flag `HP_TEST_SKIP_EVICT` set: nothing is deleted, downloaded or installed, which is what
makes the `evict` scenario's deletion and install visible) and `nofresh` (the stub install leaves nothing: the failure is reported
once with exit code 4, and the run does not go on). `.install` needs `evict` and `control` clean; `.installfail` needs `nofresh`
clean and the real bootstrapper run once with the answer Y (`HP_TEST_HEAL_ANSWER`), `HP_OFFLINE_MODE=1`, a private `TEMP` and the
damaged installation, which must end with exit code 4 after exactly these four setup-log lines in order (the detection, the
eviction, the skipped download, the failure of the fresh install), with no line that says files may be locked or that the user
declined, and with the damaged folder, the stub and the installer file all gone. Not covered: the real Miniconda installer (the
`conda-full` lane installs it on every run), so the stub install is the stated limit of `.install`. Evidence files
(`tests/~conda_evict_evidence.txt`, `tests/~selftest_condaevict/*/~driver*`, the offline run's `~setup.log` and
`~bootstrap.status.json`) are in the `test-logs` artifact. Rules about the batch side are `tests/test_conda_evict.py`.

```
self.sysbuild.accept, self.sysbuild.wording
```

The two `self.sysbuild.*` rows of `tests/selfapps_sysbuild_accept.ps1` (`contract-uv` lane, gating, Item 123) cover REQ-007.17 (`req` tag
`REQ-007.17` on `.accept`) and REQ-007.20 (`REQ-007.20` on `.wording`), which the README listed under "Not checked" because no
scenario answered yes to the system-Python build question and no check read every message of the build step. One real bootstrap of
the folder `~selftest_sysbuild_accept` (so the EXE is `_selftest_sysbuild_accept.exe`) with a private virtual environment made from the
runner's python as the system Python (its `Scripts` folder first on `PATH`, so PyInstaller is installed into it and not into the runner's
own interpreter), every other provider failed by decree (`HP_OFFLINE_MODE=1`, `HP_TEST_FORCE_CONDA_FAIL=1`, `HP_TEST_FORCE_VENV_FAIL=1`),
the answers Y to both questions (`HP_TEST_SYSCON_ANSWER=Y` for REQ-014, `HP_TEST_SYSBUILD_ANSWER=Y` for REQ-007.16), `HP_CI_LANE` set so the
elective offers after the build decline without waiting, every `HP_`/`PVW_` variable of the runner cleared first and standard input
closed, and `PUBLIC` pointed at an empty folder of its own (`~selftest_sysbuild_accept_public`, made fresh before the run: the bootstrapper
puts the Miniconda folder under `PUBLIC` first on `PATH` whether or not it exists, so a Miniconda that an earlier scenario of the job left in
the runner's shared Public folder would be taken for the system Python, run `44708489835`); a watchdog (15 minutes, process tree) ends a hung
run, and a folder of an earlier run that cannot be cleared ends the run with a red row before anything is built. `.accept` first requires
that the `PUBLIC` the launch file recorded (`~accept_public.txt`, written with `set PUBLIC>`, details `publicRecord` and `publicWanted`) is
that folder (case blind), then reads the console: the system tier was tried, the REQ-014 consent
was accepted, the interpreter is the private one, the provider line says System Python, the REQ-007 build consent was accepted, the build
started, PyInstaller produced `dist\<exe>`, the check run went through the packaged EXE, exited 0 and reported success, each once and in
that order (the last two may repeat), none of the lines of the declined path (consent declined, not consented, the interpreter check in
place of the EXE check, `Run Status: FAILED`, the caveat panel); then the EXE exists and is named on the line under `Your standalone
application is ready:`, `~run.out.txt` holds the program's line, the status file says `degraded_env` with exit code 0, the run ended with
exit code 0, and the EXE started on its own exits 0 and prints the line. `.wording` hands the same console to `python tools/exe_wording.py
console --file` and takes its one JSON line: every timestamped line that talks about building, bundling, packaging or verifying names the
artifact or the tool (EXE, executable, standalone, PyInstaller, Nuitka) or matches an entry of `tests/exe_wording_exempt.txt`, and the judge
read enough of the run (at least 30 log lines, 6 about the build, 4 that name the EXE, 1 exempt line) that a console that never reached the
build cannot pass, and the console must be that of a completed build (the bootstrapper finished within its limit, and the console holds
`PyInstaller produced dist\<exe>`, `Run Status: SUCCESS (Exit Code: 0)` and `Your standalone application is ready:`), because a console cut
off before them has fewer lines to judge. The static half is `tests/test_exe_wording.py`: `tools/exe_wording.py check` finds every console message of
`run_setup.bat` (consecutive `echo` lines of one label, `call :log`, the prompts) and fails for one that talks about building or verifying
and names neither, unless `tests/exe_wording_exempt.txt` lists it with a category; a stale or unneeded entry fails too, and the list is capped.
Rules about the batch and script sides, run through a real `pwsh` on synthetic runs, are `tests/test_sysbuild_accept.py`. Stated limits: the
interpreter is a venv of the runner's python, so the row does not verify what is specific to a python.org installation (its folder layout,
its registry entries and the `py` launcher), and the messages of a failing build (the Nuitka
fallback, the repair loops) are held to the wording rule by the static test and by the rows that reach them, not by this run. Evidence
(`tests/~sysbuild_accept_evidence.txt`, the run's console log, `~setup.log`, `~bootstrap.status.json` and the judge's error output) is in the
`test-logs` artifact.

```
self.entry.picker.wait.control, self.entry.picker.wait
```

The two `self.entry.picker.wait*` rows of `tests/selfapps_picker_wait.ps1` (`contract-uv` lane, gating, Item 133) cover REQ-002.15 (`req` tag
`REQ-002.15` on `.control`, `REQ-002.15, REQ-002.22` on the row itself): the picker's question stays open for 30 seconds and then takes the
alphabetical default. Every other picker row sets `HP_TEST_FORCE_PICKER`, which shortens the wait to 2 seconds and is the only way past the CI
marker, so until this script the 30 seconds were read from the batch file by `tests/test_picker_gate.py` only. The script bootstraps a folder of two
programs (`a_app.py`, `b_app.py`, no guard in either, so the picker is offered) with every `HP_`/`PVW_` variable of the runner removed
from its own process and cleared again inside the launched shell (the listing the shell writes before and after is the verdict, details
`flagsSeen`), so the picker is reached with none of the three signals of REQ-018.9. Standard input is left open and silent, because a closed one
ends a timed `choice` at once: method `console` starts `cmd.exe` in a hidden console window of its own (the shape of a double-click), method `pipe`
starts it with standard input redirected to a pipe the harness holds open. Each method is first calibrated with a bare `choice /T 5 /D 1`, which must
still be waiting after 4 seconds and return the default 1 (details `calibrations`, one entry per method with `seconds` and `answer`); the first
that passes is used for both bootstraps, and when neither does both rows are red with the calibration sentences, never skipped. The clock starts
when the console log first holds `If you do nothing, the default file is used: a_app.py` (the line directly before the one that reads
the answer) and stops when `~setup.log` first holds `Picker entry selected: a_app.py` (the line directly after it), polled every 200 ms, so the
figure (`waitSec`) is the wait plus at most half a second; the program is then stopped with `taskkill /F /T` because the rest of the run is not the
claim. `.control` runs with the test setting and must measure 1 to 10 seconds and read `wait 2s` in the prompt, which shows the measurement follows
the batch file's own setting; the row itself runs with no setting, must read `wait 30s`, measure 29 to 38 seconds with nothing typed and select
`a_app.py`. Both also require the numbered list was printed, the environment listing was written and the flags seen were exactly the expected ones
(`HP_TEST_FORCE_PICKER` for the control, none for the row). A script that stops before it writes a row (an unexpected error in the main block) writes a failing row with the reason for each id it has not written, because the ids are listed in `tests/expected_rows/contract-uv.txt` only after two green runs. What the row does not show: the keyboard is never typed into, so a typed number is
`self.entry.picker.number`'s job; whether a hidden console and an open pipe behave like a person's console on a Windows desktop is what the calibration
shows for the runner and not more; the console tail (`consoleTail`) and the calibration figures are in the details of a red row. The wiring is
`tests/test_picker_wait.py` (the batch lines the clock reads in their order, the one `choice` line that holds the wait, the three signal lines the real
run leaves unset, the call site, the harness's launch settings and judges run through a real `pwsh` on synthetic runs, the step and its uploads
`tests/~selftest_picker_wait/*/~pw_console.log`, `~setup.log`, `~pw_env*.txt` and `~cal.*` in the `test-logs` artifact).

`self.dll_bundle.recover` (`:emit_dll_bundle_row`, all 7 outcome points inside
`:dll_bundle_recover`) is the machine-readable record of the conda native-DLL bundling repair
loop -- see `docs/agent-interconnect.md`'s "Conda native-DLL bundling repair loop" section for the
full mechanism. `details.state` is one of `skipped_nuitka`, `skipped_non_conda`, `repaired`,
`unlocatable`, `exhausted`, `failed_rebuild`, or `failed_missing_exe`; `pass` is `false` only for
the two `failed_*` states. Now wired for real observation and confirmed via real CI (CLAUDE.md
Item 37, PR #452): `selfapps_layered_e2e.ps1` explicitly sets `HP_NDJSON` for its own
sub-bootstrap (the opposite of most other isolated-sub-bootstrap tests, which deliberately unset
it; since 2026-10-11 it is a private `~layered_e2e_sub.ndjson` whose rows the test forwards to the
shared stream, see the layered section below) so this row fires for real, recorded as an informational (non-gating) detail on
`self.layered_e2e.chain`'s own row rather than folded into that test's pass/fail. The row itself
gates: it is in the `cache` lane's expected list, and the aggregate check fails on `pass:false`.

`batch.dll_bundle.ndjson`/`.pct_sanitizer`/`.second_pass`/`.caveat_hint` (`tests/harness.ps1`) are
four SEPARATE static wiring/fixture checks in the same family, none of which prove runtime
correctness by themselves: `.ndjson` verifies the label/row-id/all-7-call-sites exist;
`.pct_sanitizer` (gating) live-executes a real cmd.exe+PowerShell fixture proving the `%`/`^`
sanitization actually works (see `docs/agent-lessons-learned.md`'s "`:log` echoes UNQUOTED" entry
for the fixture's own history); `.second_pass` guards the second `:dll_bundle_recover` pass that
runs after `:hidden_import_recover` (see the interconnect doc's same DLL-bundling section); and
`.caveat_hint` guards the postflight caveat panel's DLL-specific hint wording. Runtime proof for
all of these is `self.layered_e2e.chain`'s own `chainPass`/`mech4Pass` (`cache` lane, non-gating),
confirmed `true` via real CI (PR #421).

## selfapps-ux-hardening NDJSON rows (selfapps_ux_hardening.ps1, non-conda-full lanes)

```
self.ux.gitignore.merge, self.ux.gitignore.preserve, self.ux.gitignore.idem, self.ux.gitignore.create,
self.ux.gitattributes.merge, self.ux.gitattributes.idem, self.ux.gitattributes.migrate, self.ux.gitattributes.append,
self.ux.postflight,
self.ux.connectivity.offline.n, self.ux.connectivity.prompt.shown,
self.ux.connectivity.offline.uv.skip, self.ux.connectivity.offline.conda.skip,
self.ux.connectivity.online, self.ux.connectivity.retry, self.ux.connectivity.override,
self.ux.connectivity.empty, self.ux.connectivity.nonint,
self.ux.system.gate.n, self.ux.system.gate.prompt, self.ux.system.gate.real, self.ux.system.gate.accept,
self.ux.system.gate.empty, self.ux.system.gate.ci, self.ux.system.gate.nonint,
self.sysbuild.decline, self.sysbuild.nuitka_prompt, self.sysbuild.ci_marker, self.sysbuild.nonint,
self.venv.fallback, self.venv.canary_fail, self.venv.nopip_retry, self.entry.override,
self.embed.fallback.decline, self.embed.fallback.real, self.embed.dl.retry
```

`self.ux.gitattributes.migrate` (CLAUDE.md Item 60) is a separate scratch-dir scenario from
`.merge`/`.idem` -- pre-seeds a `.gitattributes` already carrying the signature AND the disproven
`eol=crlf` rule (simulating a user re-running a newer bootstrapper copy), asserting the new
`HP_MIGRATE_GITATTRIBUTES` payload replaces only the exact stale lines in place.

`self.ux.connectivity.empty` and `.nonint` (README REQ-013.7, REQ-013.8) run the forced no-internet question two ways with standard input closed and
no program staged: `.empty` sets no signal (the question reads the keyboard, prints `Your choice [y/n]:` and logs the empty-answer line; `HP_CI_LANE` is set and
does not skip the read) and `.nonint` sets `HP_NONINTERACTIVE` (no read, so no `Your choice` prompt and the decline line). A launcher
`.cmd` clears the signal in the launched shell. Non-Windows hosts write a skip row for each.

`self.ux.system.gate.empty` and `.ci` (README REQ-014.3, REQ-014.4) run the bootstrapper with every earlier provider failed
and no answer given: `.empty` has standard input closed and no CI marker (the keyboard branch reads an empty answer and
declines), `.ci` sets only `HP_CI_LANE` (the automatic branch declines without reading). They are told apart by the log line
each branch writes. `.nonint` (Item 135, README REQ-014.4) sets only `HP_NONINTERACTIVE`: the gate
declines without reading, like `.ci`, so no `Your choice [y/n]:` prompt and no empty-answer line may appear. All three are skipped in the
conda-only lane, like the other system-gate rows. `self.ux.gitignore.create` and
`self.ux.gitattributes.append` (REQ-015.1 to .3) start from a folder with no `.gitignore` and from a `.gitattributes` that
already holds a user line.

## selfapps-pep723-writeback NDJSON rows (selfapps_pep723_writeback.ps1, uv-first lanes)

Eight scenarios (`PEP723_SCENARIO`); `fresh`/`idempotent`/`skipflag` are the simplest,
load-bearing cases, `malformed`/`trailing_ws_malformed`/`existing_lockfile`/`non_utf8`/`warnfix`
are adversarial-input scenarios (see `docs/plan-pep723-writeback.md`). Each row emits
`skip=true, reason=provider_not_uv` when `HP_ENV_MODE` did not resolve to uv.

```
self.pep723.writeback.fresh, self.pep723.writeback.idempotent, self.pep723.writeback.skipflag,
self.pep723.writeback.malformed, self.pep723.writeback.trailing_ws_malformed,
self.pep723.writeback.existing_lockfile, self.pep723.writeback.non_utf8,
self.pep723.writeback.warnfix, self.pep723.writeback.roundtrip
```

`idempotent` also emits `roundtrip` (Item 62): run 2 must accept, as the
dependency source, the header the REAL uv wrote on run 1 (not a hand-typed fixture), so a uv layout
change that the bootstrapper's extractor cannot read turns CI red. Same skip rules as the others.

## selfapps-pep723-uverr NDJSON rows (selfapps_pep723_uverr.ps1, real lane, gating)

Item 73: a failed PEP 723 header write-back must log uv's reason. One real bootstrap with the
test hook `HP_TEST_PEP723_UV_ERR` (the helper acts as if uv exited 1 with that text on stderr);
the row needs the `[WARN] REQ-005.11 ... (ERROR:uv_rc_1)` line, both injected reason lines in
`~setup.log`, the entry file byte-identical, and bootstrap state `ok`. If `HP_ENV_MODE` did not
resolve to uv the row fails with `reason=provider_not_uv` on the real lane (a run that never reached the
write-back proved nothing) and records `skip=true` only off the real lane.

```
self.pep723.writeback.uverr
```

## selfapps-vcruntime NDJSON rows (selfapps_vcruntime.ps1, real lane, gating)

Item 77: a run that prints `DLL load failed` on a machine without Microsoft's Visual C++ runtime
(`msvcp140.dll` or `vcruntime140_1.dll` missing from System32) must print a console `[WARN]` naming the
runtime and the download link, once. CI runners have the runtime, so the test hook
`HP_TEST_VCRT_MISSING=1` reports it as missing. Five scenarios, each its own scratch folder; the
fixture raises the exact message the field run printed. `interp` and `interp_probe` force the build to
fail so the interpreter runs the program (legacy branch, and the fail-fast probe a double-click user
gets); `exe` pays for a real EXE build; `runtime_present` has no simulation and expects the warning
exactly when this runner's System32 really lacks the files; `unrelated_error` has the simulation on and a
non-DLL failure and expects no warning. Every row also requires proof the program ran (its captured
stderr holds the fixture text).

```
self.vcruntime.warn.interp, self.vcruntime.warn.interp_probe, self.vcruntime.warn.exe,
self.vcruntime.warn.runtime_present, self.vcruntime.warn.unrelated_error
```

## selfapps-pvw-quickstart NDJSON rows (selfapps_pvw_quickstart.ps1, uv lane only)

Two scenarios (`QUICKSTART_SCENARIO`) -- a dry-run test for README's "PVW QuickStart" copy-paste
commands (standalone uv/autopep723 usage, no `run_setup.bat` involved), self-contained (own uv
acquisition line). Skips with `skip=true, reason=non-windows-host` on non-Windows.

```
self.pvw_quickstart.check, self.pvw_quickstart.run
```

## selfapps-toml-uvcorpus NDJSON rows (selfapps_toml_uvcorpus.ps1, uv lane only, non-gating)

Item 79 slice 1: a standalone canary (installs uv the README way, no `run_setup.bat`). Real
`uv add --script` writes four dependencies (lower bound, extra with `~=`, two markers) and
`tools/pep723_extract.py` must list exactly what `tests/toml_oracle_check.py` (PEP regex plus tomllib)
reads from the same block. The row also requires the marker and the extra to be present, so a header
that lost them cannot pass. Non-gating: it needs the network. Skips with `skip=true` on non-Windows.

```
self.toml.uvcorpus
```

## selfapps-autopep-discovery NDJSON rows (selfapps_autopep_discovery.ps1, uv lane only)

Single deterministic scenario (REQ-005.12, Tier 1): proves the bootstrapper-integrated
`autopep723 check`-and-merge block (`:after_pipreqs_run`) actually populates `requirements.txt`
and the app builds/runs from it alone. `HP_SKIP_PIPREQS=1` isolates Tier 1's own contribution from
pipreqs's overlapping discovery.

```
self.autopep_discovery.merge
```

## selfapps-pvw-idempotent NDJSON rows (selfapps_pvw_idempotent.ps1, uv lane only)

Single deterministic scenario (REQ-005.13, Tier 2): proves `HP_PVW_KNOWN_IDEMPOTENT` actually runs
the entry file live via `uvx autopep723 <entry>`, persists via `uv add --script`, and the app
builds/runs from it afterward. Also asserts the stub app's own `print()` output appears directly
in the bootstrap log, proving the execute-mode discovery run's stdout was genuinely inherited/
passed through live (see `docs/agent-interconnect.md`'s Tier 2 section for the stderr-marker
design this depends on).

```
self.pvw_idempotent.discovery
```

## selfapps-pvw-overrides NDJSON rows (selfapps_pvw_overrides.ps1, uv lane only, non-gating)

`PVW_PYTHON_EXE`/`PVW_WORKSPACE` had zero prior coverage of any kind, and all five `PVW_*`
overrides had zero coverage of their invalid-value behavior. Four scenarios: valid/invalid for
both variables. `self.pvw.python_exe.valid`/`self.pvw.workspace.valid` prove the override is
genuinely honored (log line fires, the app runs; `python_exe.valid` also requires that a
requirement is installed into the borrowed interpreter and not into the run's own `.uv_env`, that
an EXE is built and passes its check run, and that it prints the text of a module that only the
borrowed interpreter has, and
`workspace.valid` that the default path is never created). `self.pvw.python_exe.invalid` requires
the smoke-test warning, the no-interpreter message, no EXE and state `error`;
`self.pvw.workspace.invalid` requires a fall through the already-established
`:uv_venv_fail` -> conda-create chain. Tags: REQ-009.27 to REQ-009.30. All four skip with
`skip=true` in the conda-full lane (uv is never the provider there).

```
self.pvw.python_exe.valid, self.pvw.workspace.valid,
self.pvw.python_exe.invalid, self.pvw.workspace.invalid
```

## selfapps-cascade-timed NDJSON rows (selfapps_cascade_timed.ps1, conda-full lane only)

Proves `:cascade_consent_gate`'s real-interactive-user branch uses a TIMED `choice /T` prompt
(default 30s, `/D N` on timeout) rather than an unbounded `set /p` that would hang an unattended
run forever -- `HP_TEST_FORCE_INTERACTIVE_CASCADE=1` forces the branch under `HP_CI_LANE` with a
2s timeout. Also proves the companion "dependencies may be incomplete" note
(`HP_DEP_MAYBE_INCOMPLETE`) fires at both its injection points when a cascade candidate was
detected but not approved, and that the postexec-offers-skip behavior correctly does NOT fire here
(only cascade approval, not mere detection, skips those elective offers).

`self.cascade.nonint` (Item 135) runs the same app through a launch file that clears `HP_CI_LANE`, the force
flag and the user signal and then sets only `HP_NONINTERACTIVE`, with standard input closed and a ten-minute limit.
The question must decline without the timed prompt (no `Try the next Python provider` text and no `The handle is invalid` from
`choice`), with the decline line and an `ok` state, the way the CI marker declines it.

```
self.cascade.timed
self.cascade.nonint
```

## selfapps-layered-e2e NDJSON rows (selfapps_layered_e2e.ps1, cache lane only, non-gating)

The repo's flagship real, non-simulated end-to-end test: proves FOUR distinct mechanisms fire
together in ONE run, no `HP_TEST_FORCE_*`/`HP_SKIP_*` flags beyond the unavoidable
`HP_TEST_CASCADE_ANSWER=Y` -- the uv-to-conda provider cascade, warnfix repair (a genuine success
AND a genuine failure in the same repair round), `--hidden-import` auto-recovery, and the conda
native-DLL bundling repair loop. Every failure/repair is a genuine, unflagged consequence of three
real packages' actual availability on PyPI vs. conda-forge: `pygrib` (no Windows PyPI wheels, real
conda-forge win-64 builds exist), `xlrd` (a real PyPI wheel, installs fine under warnfix), and
`colorama` (imported only via `importlib.import_module`, invisible to PyInstaller's static
analysis, needs `--hidden-import` even after cascading to conda). See `docs/agent-interconnect.md`'s
DLL-bundling section for the full mechanism trace and why GDAL (the original candidate) was
rejected as the trigger package (see `docs/agent-closed-backlog.md`'s Item 22 for that research).

`$chainPass` requires all 4 mechanism sub-checks (`mech1Pass`-`mech4Pass`); confirmed `true` for
the first time via PR #421's merge (`cache`-lane run `31264219121`). Counts are checked against
`~setup.log` alone, not the stdout+log concatenation, to avoid double-counting every `:log`-emitted
line (which is written to both).

Lane: `cache` only (already caches Miniconda across runs, amortizing the one-time download this
test's own cascade triggers). Non-gating for its first landing -- promote once proven stable
across several real runs (CLAUDE.md's "CI lane gating maturity" periodic check).

**The sub-bootstrap's own rows reach the shared stream through the test, not directly** (CLAUDE.md
Item 35, 2026-10-11). The uv tier builds an EXE that cannot import `pygrib`, so its verification run exits
1 by design and `run_setup.bat` emits `self.exe.smokerun` `pass:false` before the cascade moves to conda
(run `38157663037` cache NDJSON: uv `env.mode`, `pass:false`/`exitCode:1`, conda `env.mode`, DLL rows,
`pass:true`/`exitCode:0`). That row was the `cache` lane's only red row. The test forwards every row of
`~layered_e2e_sub.ndjson` unchanged except an EARLIER `self.exe.smokerun` that matches the expected uv-tier
failure on every point: `pass:false` with `exitCode:1`, `uvInstallFailed`, the cascade approved with exactly
one uv to conda hop, and `[HINT][HIDDEN_IMPORT] Hidden import likely missing: pygrib` in the setup log before
that hop (`:hint_hidden_import` reads it out of the EXE's own output). Any other failing row, including an
unexpected uv-tier failure, is forwarded and stays red; the LAST `self.exe.smokerun` is always forwarded as
emitted. The chain row carries `smokerunExits` (every exit code in order, for example `1,0`),
`smokerunDropped`, `uvTierPygribHint`, `condaSmokePass` and `smokeSequencePass`, and `chainPass` requires
`smokeSequencePass` (exactly one dropped row and a passing last row).

```
self.layered_e2e.chain
```

## selfapps-gribapi-hook-probe NDJSON rows (selfapps_gribapi_hook_probe.ps1, conda-full lane only, non-gating)

A one-off empirical experiment (`docs/prd-conda-native-dll-bundling.md` Requirement 1) testing
whether forcing `--hidden-import=gribapi` on a `pygrib` PyInstaller build makes
`pyinstaller-hooks-contrib`'s existing hook bundle `eccodes.dll` for free -- expected negative
(pygrib and gribapi are architecturally independent bindings to the same C library) but run for
real evidence per owner instruction. Deliberately standalone (own scratch conda env, no
`run_setup.bat`/cascade involvement); builds `--onedir` not `--onefile` (a onefile build would make
the DLL-bundling scan structurally unable to observe a positive result, since bundled files only
ever land in a runtime-only `_MEIxxxxxx` temp dir). `pass` reflects whether the experiment ran to
completion, NOT whether the hidden-import "worked" -- the actual finding is
`details.hiddenImportHelped` (`true`/`false`/`null`), determined from a structural build-output
fact (`bundledDll`), not a runtime-behavior fact. Gated on `steps.conda_avail.outputs.available ==
'true'`, same as the other conda-full-only self-tests.

```
self.gribapi_hook_probe.hidden_import
```

## selfapps-conda-bothfail NDJSON rows (selfapps_conda_bothfail.ps1, uv lane only, non-gating)

Covers `:tci_both_failed` (both Miniconda AllUsers and JustMe install types fail), previously zero
CI coverage. `HP_TEST_FORCE_JUSTME_FAIL=1` + `HP_TEST_NOT_ELEVATED=1` deterministically reaches
`:tci_both_failed` without depending on a genuinely broken installer/ACL environment. Since Item 46 Batch 6 that
block only logs the failure; state `error` here comes from the next `:die`, `conda.bat not found after bootstrap`, which
runs because this scenario is conda-only.
**Placement is load-bearing**: wired immediately BEFORE the provider-cascade-exec step in the `uv`
lane, so Miniconda genuinely does not exist on the runner yet when this test's own install attempt
runs (Miniconda installs to a shared, machine-wide path -- an earlier step installing it first
would make this test's hooks never fire). Asserts `state=error` in `~bootstrap.status.json` (not
silently overwritten back to `ok`); does not assert process exit code (this repo's established
"graceful stop" contract).

```
self.conda.bothfail
```

## selfapps-conda-install-fail NDJSON rows (selfapps_conda_install_fail.ps1, real lane and contract-uv lane, gating)

Item 46 Batch 6 (README REQ-024 and REQ-009; the key press is the end-of-run pause of REQ-016.8): `:tci_both_failed` (Miniconda could not be installed) ended in
`call :die`, the END-of-run routine (state `error`, status file written, lock released, key press unless the CI marker is
set), although both callers go on: the main flow tries embedded Python, venv and system next, and the uv to conda cascade
keeps the build it has. Two scenarios (`CONDA_INSTALL_FAIL_SCENARIO`, default `fallback`):
- `fallback` (real lane): two default-order runs with every `HP_*` and `PVW_*` variable cleared by a wrapper
  (the CI marker too, because `:die` pauses only without it), standard input closed, `HP_OFFLINE_MODE=1`,
  `HP_TEST_FORCE_UV_FAIL=1`, and a private `TEMP` and `PUBLIC`. The failing run has a stub `miniconda.exe` in its `TEMP`
  (never started: `HP_TEST_NOT_ELEVATED=1` skips AllUsers and `HP_TEST_FORCE_JUSTME_FAIL=1` fails JustMe before it
  would be) and so reaches `:tci_both_failed` from the main flow; the control has no installer file and reaches the same
  provider chain through "conda.bat not found". The script polls `~setup.log` and, the moment `Attempting venv fallback` is
  written, looks at `~bootstrap.lock` once (the venv step takes seconds, and the line comes after everything `:die`
  did), then stops the run. `.control`: lock in place, no key press between "conda.bat not found after bootstrap" and the
  venv line, no failure message (so the observation can tell the difference). `.lock`: in the failing run the lock folder is
  still in place there (red before the fix: `:die` removed it). `.nopause`: no `Press any key` between the failure message
  and the venv line (red before the fix). Both need the precondition (the hook line, the failure message, the venv line
  after it) so a run that never reached the failure cannot pass.
- `cascade` (contract-uv lane): a program that exits 3 under uv, `HP_TEST_LASTCHANCE_ANSWER=C`, `HP_MINICONDA_URL` a
  `file:///` URL of a local stub, the same two hooks. `.cascade`: after "cascading provider uv to conda" and the failure
  message, the setup log says "cascade to conda unavailable (Miniconda not installed); keeping current build." and
  `~bootstrap.status.json` still reads `ok` (red before the fix: `:die` set `error` and `:after_cascade_decision` wrote it).
Limits: the elevated "both AllUsers and JustMe" wording is the other branch of the same `if` and needs an elevated
runner; the final state after the venv tier succeeds is not read (the fallback runs are stopped at the venv line).
Skips on non-Windows.

```
self.conda.installfail.control
self.conda.installfail.lock
self.conda.installfail.nopause
self.conda.installfail.cascade
```

## selfapps-die-writefail NDJSON rows (selfapps_die_writefail.ps1, real lane for `uv`, conda-full lane for `conda`, both gating)

Item 46 Batch 4 (README REQ-024 lock, REQ-016.8 key press, and the per-site requirement): seven `call :die` sites follow a file the
bootstrapper could not write in the middle of a run that goes on (`~detect_python.py`, `~print_pyver.py`, `~condarc`, the `.condarc` copy,
`~prep_requirements.py`, `~detect_visa.py`, the `:dm_copy_one` list copy). `:die` is the end-of-run routine (state `error`, status file
written, lock released, key press unless the CI marker is set), so a real user saw "Press any key" mid-run, a second double click could
start, and an optional step turned the whole run into state `error`. Two scenarios (`SOFTFAIL_SCENARIO`, default `uv`), each a set of
full default bootstraps: a wrapper clears every `HP_*` and `PVW_*` variable (the CI marker too) and standard input is closed. The
script polls `~setup.log` and, the moment "Building standalone executable" is written (after every failed step, before a build that
takes tens of seconds), looks once at `~bootstrap.lock`; the run then goes to its end and the console is read: "Press any key" before
that line is a key press mid-run, and the total must equal the control's. The judging functions (`Get-ControlProblems`,
`Get-SoftfailProblems`) take plain values and are run through real pwsh by `tests/test_die_writefail.py`.
- `uv` (real lane), a program with `requirements.txt` (`toolz`) so the dependency rules run. `.control.uv`: lock in place at the build
  line, no key press before it, exactly the end-of-run key press, state `ok`, no `[ERROR]` line. `.prep` (`HP_TEST_FORCE_EMIT_FAIL=
  HP_PREP_REQUIREMENTS`): a `[WARN]` line, the doomed helper call not made, lock kept, no key press, state as the control. `.visa`
  (`HP_DETECT_VISA`): the same, plus `[VISA] skipped (detector_unavailable)` and never "No pyvisa/visa imports detected." (the check did not
  run). `.depstage`: `requirements.txt` read-only next to a `pyproject.toml`, so the merge cannot replace it and the fallback copy fails; the
  run goes on with lock kept and no key press mid-run and ends with state `error` (the packages the list names may not be installed).
- `conda` (conda-full lane, `HP_FORCE_CONDA_ONLY=1`), a program with no dependencies and a real conda create per run. `.control.conda`: as
  the uv control. `.prep.conda` (`HP_PREP_REQUIREMENTS` with a requirements.txt, so the conda branch of the install block runs: the helper is
  not called, the conda bulk step is skipped, the pip step still runs), `.pyspec` (`HP_DETECT_PY`), `.pyver` (`HP_PRINT_PYVER`), `.condarc.stage` (`HP_CONDARC`, the provider line is still written)
  and `.condarc.write` (`HP_TEST_FORCE_CONDARC_WRITE_FAIL=1`, a new hook in `:conda_create_done`: the copy gets a destination whose folder
  does not exist): each a `[WARN]` line, lock kept, no key press mid-run, state as the control.
A failing-run row also needs a clean control (the control's problems are part of its verdict), so the observation cannot pass on a run that
never reached the build. The older `self.die_emit_fallthrough` scenario `condarc` reads the same change (warning, provider line, state `ok`).
Skips on non-Windows.

```
self.softfail.control.uv
self.softfail.prep
self.softfail.visa
self.softfail.depstage
self.softfail.control.conda
self.softfail.prep.conda
self.softfail.pyspec
self.softfail.pyver
self.softfail.condarc.stage
self.softfail.condarc.write
```

## selfapps-cascade-conda-create-fail NDJSON rows (selfapps_cascade_conda_create_fail.ps1, uv lane only, non-gating)

Covers a genuine (non-simulated) conda-create failure reached during a REQ-009 cascade re-entry,
which previously fell through `:die` into `:conda_create_done`'s success-path continuation instead
of routing through `:after_cascade_decision` like every other cascade-target failure -- see
`docs/agent-interconnect.md`'s "Provider cascade execution re-enters env-create" section for the
fix (`:cascade_conda_create_failed`). Two scenarios (`CASCADE_CCF_SCENARIO`): `create_fails`
(default, `HP_TEST_FORCE_CONDA_CREATE_BOTH_FAIL=1` forces a genuine create+retry failure, exercises
`:conda_create_failed`'s call site) and `missing_python` (`HP_TEST_FORCE_CONDA_MISSING_PYTHON=1`
lets a real `conda create` succeed then deletes the produced `python.exe`, exercising the sibling
`if not exist "%HP_PY%"` call site inside `:conda_create_done`). **Placement is load-bearing**:
both must run AFTER `selfapps_cascade.ps1` in the same job, so Miniconda is already
installed/cached (opposite ordering need from `self.conda.bothfail` above). Asserts the cascade
reached conda exactly once, the new `keeping current build` WARN fired, the scenario's own
hard-failure message appears exactly once (not twice -- a second occurrence would be the
fall-through regression signature), and `~bootstrap.status.json` reads `state=ok` (the key
behavioral proof the fix works).

```
self.cascade.conda_create_fail
```

## selfapps-console-tiering NDJSON rows (selfapps_console_tiering.ps1, uv lane only, non-gating)

Proves the `:log` console-output tiering mechanism (CLAUDE.md Item 42, lever 1 -- see
`docs/agent-lessons-learned.md`'s "`:log` echoes UNQUOTED" entry for the suppression mechanism)
behaves at runtime: `[DEBUG]`/`[TRACE]`/`[INSTALL]` are suppressed from the live console by default
(still written to `~setup.log`) and restorable via `HP_VERBOSE_CONSOLE=1`. Two scenarios
(`CONSOLE_TIER_SCENARIO`): `default` and `verbose`. Forces `HP_FORCE_CONDA_ONLY=1` (conda is the
only provider with a real `[INSTALL]`-tagged install call site) and leaves pipreqs running
normally so all three tags get a genuine, unflagged trigger in one run. **Placement is
load-bearing**: wired immediately after the conda-create-fail steps, reusing their already-cached
Miniconda.

```
self.console.tiering
```

## selfapps-pyinstaller-fail NDJSON rows (selfapps_pyinstaller_fail.ps1, real/conda-full lanes)

Three scenarios (`PYI_FAIL_SCENARIO`: `execfail`/`output_vanish`/`execfail_runtimefail`), XFAIL-
style, testing the PyInstaller BUILD step failing outright. `execfail_runtimefail` (REQ-027 P2)
additionally has the interpreter fallback ALSO exit non-zero, asserting the honest
`HP_NOEXE_VERIFY_FAILED`-gated caveat text appears instead of a false "your code ran successfully"
claim. Asserts `~bootstrap.status.json` genuinely reads `state=error` (the fix this test guards:
a genuine build failure used to fall through `:die` all the way to a `state=ok` overwrite); does
NOT assert process exit code. Also sets `HP_TEST_FORCE_NUITKA_FAIL=1` so Tier A's own fallback is
deterministically forced to fail too (otherwise a real Nuitka build could silently succeed here,
turning this "everything fails" test into a fallback-success case, covered separately by
`self.exe.build.tiera`). The `execfail_runtimefail` scenario also writes `self.honest.noexe.caveat` (README
REQ-027.1): the closing panel names the caveat heading and says it cannot tell whether the failure is the program's
or the bootstrapper's, the success heading and the "ran successfully" sentence are absent, the setup log carries the
matching `[WARN] REQ-016` line, and the `[STATUS]` line shows the interpreter's exit code (3 from the stub app).
The two cached-EXE rows of the same requirement, `self.honest.fastpath.note` (REQ-027.2: one note, names the EXE to
delete) and `self.honest.fastpath.outcome` (REQ-027.3: state `ok` and exit code 0), are written by
`selfapps_failfast_probe.ps1` from its alive scenario (real/conda-full lanes, gating).

```
self.exe.build.xfail
self.honest.noexe.caveat
```

## selfapps-nuitka-tiera NDJSON rows (selfapps_nuitka_tiera.ps1, uv lane only, non-gating)

Proves AV-Safe Build Path Tier A end to end: `HP_TEST_FORCE_PYINSTALLER_FAIL=1` forces the primary
build to fail, a REAL (unforced) Nuitka build runs in the same environment, and the fallback
succeeds with `state=ok`. Non-gating -- exercises genuine Nuitka CLI/MSVC availability that could
not be verified locally.

```
self.exe.build.tiera
```

## selfapps-nuitka-tiera-hidden-skip NDJSON rows (selfapps_nuitka_tiera_hidden_skip.ps1, uv lane only, non-gating)

Regression test: `:hidden_import_recover` used to unconditionally rebuild via PyInstaller even
when `dist\<env>.exe` was actually Nuitka-built (Tier A), risking reproducing the very failure Tier
A exists to route around. Same `HP_TEST_FORCE_PYINSTALLER_FAIL=1` technique as
`self.exe.build.tiera`, with a real Nuitka build; the stub app prints a fabricated exact-format
`ModuleNotFoundError: No module named 'nuitka'` (deterministically constructing the trigger
condition, since `nuitka` really is installed in Tier A's own build interpreter) and asserts the
new skip guard fires and the OLD PyInstaller-rebuild log line does not.

```
self.exe.tiera.hidden_skip
```

## selfapps-nuitka-launchcache NDJSON rows (selfapps_nuitka_launchcache.ps1, uv lane only, non-gating)

Item 72 (b) experiment. After a forced-PyInstaller-failure bootstrap leaves a uv venv with Nuitka,
the script builds a `--onefile` EXE with a 40 MB data file twice with the bootstrapper's own flags
(default unpacking, and `--onefile-tempdir-spec={CACHE_DIR}/pvw_launchcache_exp/<token>`), launches
each three times, then rebuilds the cached variant from changed source and launches it. `pass` is
the mechanism only (flags still match `run_setup.bat`, builds ran, every launch printed the expected
marker and payload size, default unpack folders were removed, the cache folder stayed and lies under
the spec); `details` holds the findings (`defaultLaunchMs`, `cachedLaunchMs`, `rebuildRanNewCode`,
`rebuildRanStaleCode`, `realtimeMonitoringDisabled`, `finding`). Non-gating: three real Nuitka
builds and a possible compiler download.

```
self.nuitka.launchcache
```

## selfapps-nuitka-cachesafety NDJSON rows (selfapps_nuitka_cachesafety.ps1, uv lane only, non-gating)

Item 72 follow-up (closed, the flag was NOT adopted; the numbers are in `docs/agent-closed-backlog.md`). With the
production Nuitka flag text plus `--onefile-tempdir-spec={CACHE_DIR}/PVW/safety-<token>` (a build independent of
`run_setup.bat`, whose Nuitka lines carry no such flag), the script launches a `--onefile` EXE that hashes a 100 MB
data file: baseline, three copies at once with the folder warm, three copies at once with the folder cold (three
rounds, a normal launch after each), a second and third copy while the first still runs, five launches killed
mid-unpack each followed by a normal launch, and a NEW build of the same spec started while the old build is still
running. `pass` means the experiment ran and every check the finding relies on held (build, baseline, warm
concurrent, overlap, kill recovery with at least one kill landing on a partly unpacked folder, a normal launch after
every cold round, and `coldUnexpectedFailures` 0, i.e. no cold launch failing for a reason other than
`failed to open ... for writing`). Nuitka missing from the venv or the safety build not completing is a provider
problem, not a result: the row is then `pass:true` with `details.inconclusive` true, because the aggregate self-test
gate (CLAUDE.md Item 35) turns every `pass:false` row in any lane into a red check. The cold rounds
(`coldConcurrentOk`, `coldFailedLaunches`, `coldConcurrentSample`) and the update scenario (`updateWhileRunningOk`,
`updateWhileRunningSample`, `updateOldStopConfirmed`, `updateAfterOldGoneOk`) are RECORDED, not asserted.
`details.adoptable` is true only when `safePass`, `coldConcurrentOk`, `updateWhileRunningTested` and
`updateWhileRunningOk` all hold; that is the revisit trigger in `docs/agent-cold-storage.md`. Non-gating: two real
Nuitka builds and a possible compiler download.

```
self.nuitka.cachesafety
```

## selfapps-optimized-build NDJSON rows (selfapps_optimized_build.ps1, uv lane only, non-gating)

Proves AV-Safe Build Path requirement 9 (`:offer_optimized_build`, see
`docs/agent-interconnect.md`'s dedicated section): after a normal, verified-successful PyInstaller
build, an elective Nuitka-optimized-build upsell builds to a temp file, verifies it, and only then
swaps it into place -- any failure leaves the original untouched. Four scenarios
(`OPTBUILD_SCENARIO`): `accept` (real build+swap succeeds), `forcefail` (forced build failure,
original untouched), `swapfail` (forced swap failure -- regression test for a real bug where the
old "did the swap succeed" check tested the DESTINATION, which exists before the move regardless
of outcome; fixed by checking the SOURCE is gone instead), `decline` (ambient CI auto-decline, no
build attempted).

```
self.optbuild.offer
```

## selfapps-pvw-builder NDJSON rows (selfapps_pvw_builder.ps1; five scenarios on real/conda-full, two on the uv lane)

Item 71: the `PVW_BUILDER=auto|pyinstaller|nuitka|both` super-user override (see
`docs/agent-interconnect.md`'s "PVW_BUILDER" entry). Absence of the variable is today's behavior, so
every scenario sets it and asserts a decision the default run would not make. Gating, deterministic
(`PVW_BUILDER_SCENARIO`): `invalid` (an unknown value full of cmd syntax warns once, is not echoed or acted on,
behaves as auto),
`pyinstaller_nofallback` (Nuitka fallback switched off, never reached, and an EXE left by an earlier run is removed), `pyinstaller` (a real build is
kept and the optimized-build offer is not shown), `nuitka_forcefail` (PyInstaller is neither installed nor run,
failure reported with `reason=builder_nuitka`), `nuitka_stale` (a `dist\<env>.exe` left by an earlier run is removed
by a failed Nuitka-only build, so the verification run goes through the interpreter as the log says), `nuitka_warnfile` (a PyInstaller warn file the bootstrapper cannot delete, held open by the test, never starts the warnfix repair, an install or a PyInstaller rebuild), `both_forcefail` (the optimized build starts without a prompt
and its failure leaves the verified EXE untouched), and the three Item 80 scenarios (each has its own gating step on real and conda-full): `nuitka_unsupported` (a stub `nuitka.py` printing Nuitka's "is not supported by Nuitka" line: the run says plainly that the fallback build system does not support this Python yet and does not send the user to Visual Studio), `nuitka_failother` (the negative control: any other failure keeps the Visual Studio hint, and an unsupported line left in `~setup.log` by an earlier run is not counted), `both_unsupported` (the same sentence from the optimized build, verified EXE untouched). Non-gating, uv lane only, because a real Nuitka
build needs a compiler download that can fail for network reasons (same precedent as
`self.exe.build.tiera`): `nuitka`, `both`.

```
self.builder.override
```

## selfapps-interactive-stdin NDJSON rows (selfapps_interactive_stdin.ps1, uv lane only, non-gating)

Proves the full real-Windows nesting a double-clicked `run_setup.bat` uses (`cmd.exe ->
:run_exe_smokerun -> ~exe_smokerun.ps1 -> the built EXE`) carries genuine interactive stdin all the
way through, not just that output is teed -- builds a real PyInstaller EXE from a multi-round
`input()`-driven stub app and pipes a scripted answer sequence into `cmd.exe`'s own stdin,
asserting ORDERING via `IndexOf`, not just presence. Provider-agnostic by construction, so one
passing lane represents all lanes. Does NOT prove a live human's own typing timing -- proves the
plumbing doesn't silently drop or reorder stdin/stdout (see `docs/agent-interconnect.md`'s
"Live-echo redesign" section). `self.interactive.stdin.depscan` (README REQ-018.43) runs the same program with
the dependency scan on (no `HP_SKIP_PIPREQS`), so pipreqs writes `requirements.auto.txt`, it becomes
`requirements.txt` and the two are compared with `fc`; it passes only when that path really ran (`depScanRan`).

```
self.interactive.stdin.depscan
self.interactive.stdin.roundtrip
```

## selfapps-gui-timeout-hint NDJSON rows (selfapps_gui_timeout_hint.ps1, uv lane only, non-gating)

Proves `:run_exe_smokerun`'s activity-aware kill correctly distinguishes "zero output by the
deadline" (which a correctly-behaving silent GUI app also produces) from a genuine hang, by
printing a GUI-specific hint instead of implying something is broken (see
`docs/agent-interconnect.md`'s "Activity-aware EXE-smoke kill" section). Uses a real
zero-output-forever EXE with `HP_SMOKERUN_KILL_MS` shortened to 12000ms (a pre-existing test-only
override) rather than a real GUI (no display on a headless CI runner). Asserts the TIMED OUT
status, the caveat header, the new GUI-hint text, and that `dist\` genuinely exists (proving a
real build, not the no-EXE briefing path).

```
self.exe.timeout_gui_hint
```

## selfapps-warnfix-venv-repair NDJSON rows (selfapps_warnfix_venv_repair.ps1, uv lane only, non-gating)

Closes CLAUDE.md's former Item 36: the warnfix repair-install dispatch used to have only
`uv`/`CONDA_BAT` branches, silently no-opping under venv/embed/system while still logging as if
the repair succeeded (see `docs/agent-interconnect.md`'s "Standalone Python-download tier"
section). Forces venv mode via the established `HP_OFFLINE_MODE=1` + `HP_TEST_FORCE_CONDA_FAIL=1`
technique in a fresh scratch dir, using the same `xlrd`-importing stub app as
`selfapps_warnfix.ps1`'s `real_warnfix` scenario. Asserts venv mode was genuinely selected AND
`[INFO] Installed: xlrd` actually appears -- the line NEVER emitted under venv mode before the fix,
even though the rebuild-complete marker fired unconditionally regardless. Skips on non-Windows and
in the conda-full lane.

Precondition (Item 35): the test writes a user `requirements.txt` naming only `six`. Under venv mode
`HP_SKIP_PIPREQS` is reset by `:venv_canary_ok`, so without a `requirements.txt` pipreqs would find
xlrd and promote it, and the main install would install xlrd up front. `details.preconditionOk` is
false if `requirements.txt` ever names xlrd. `details.attemptedXlrd` (the dispatch's
`Attempting to install: xlrd` line) and `details.systemSkipWarn` separate "the repair dispatch ran no
branch" (`warnInstallFired` true, both false) from "pip ran and failed" (`repairFailed` true).

```
self.exe.warnfix.venv_repair
```

## selfapps-launch-ledger NDJSON rows (selfapps_launch_ledger.ps1, real lane only, gating)

Gap T1 of `docs/plan-test-suite-gaps.md`. A stub program appends one JSON line per launch to
`~ledger.jsonl` in its working directory (argv, `sys.frozen`, `sys.prefix`, `sys.executable`,
`PYTHONHOME`, cwd), so the suite counts launches and compares argv instead of reading log lines. The
batch is invoked through a generated `~ledger_launch.cmd` so quoting (including the empty argument) is
exactly what a user types: `run_setup.bat ledger_app.py "a b" "" c d e f g h i`. Five bootstraps:
A fresh (EXE smoke run), B rerun in the same folder (cached-EXE fast path), C PyInstaller and Nuitka
forced to fail (interpreter verification) with a poisoned `PYTHONHOME` and a decoy `python.cmd` first
on `PATH`, D `HP_TEST_CHECKPOINT_ANSWER=Y` (the accepted checkpoint's second run), E a fresh build with no
program arguments (the EXE smoke run must record an empty argv). The expected argv is
`["a b","c","d","e","f","g","h"]`: positions 2 to 9 are forwarded, the empty one is dropped, the 10th is
ignored. An in-script comparator self-check (`comparatorOk`) fails the first row if the comparison could
not fail. Skips on non-Windows and in conda-full (`HP_FORCE_CONDA_ONLY=1`).

```
self.launch.argv.fresh
self.launch.argv.cap
self.launch.count.default
self.launch.argv.fastpath
self.launch.argv.interpreter
self.isolation.req010.pythonhome
self.isolation.req010.path_shadow
self.launch.count.checkpoint
self.launch.argv.checkpoint
self.launch.argv.none
```

## selfapps-skiphooks-single NDJSON rows (selfapps_skiphooks_single.ps1, real lane only, gating)

Gap T1 slice E of `docs/plan-test-suite-gaps.md` (README REQ-012). `selfapps_skiphooks.ps1` sets
`HP_SKIP_ENTRY_SMOKE` and `HP_SKIP_EXE_SMOKERUN` together; this script runs each ALONE, with the launch ledger
idea of `selfapps_launch_ledger.ps1` (a stub appends one JSON line per launch to `~ledger.jsonl`). Each scenario is
one fresh folder bootstrapped twice. `entry_only`: the interpreter smoke test is skipped but the EXE verification run
is not, so the build launches the program once (frozen) and the repeat, which reuses the cached EXE, once more (two
lines). `exe_only`: the EXE is built and not run, the interpreter verifies the build once (not frozen) because
skipping the EXE run must not leave the build unverified, and the repeat logs `reusing cached EXE without running it`
and launches nothing (the ledger stays at one line). Details also record whether the `entry_only` repeat reused the
cached EXE or rebuilt (informational, not asserted). Skips on non-Windows.

Item 99 added two rows to the same script. `self.launch.warning.throwaway` (README REQ-018.5) reads the console of the
`HP_SKIP_ENTRY_SMOKE` scenario three times: the fresh build, the repeat that reuses the cached EXE and, new, a rebuild after
a comment line is appended to the program (so the cached EXE is stale). A build or rebuild is verified by running the EXE once,
so the warning that this run is a throwaway check ("Verifying the built standalone EXE ... do not start real work in it") must
be printed exactly once in the first and the third log, before the program's own output (`ledger-ok`), and not at all in the
repeat; the ledger must grow by one line per verification (one, two, three lines) and the last line must be a frozen start.
`self.skiphooks.exe_only.panel` (README REQ-012.5) reads the `HP_SKIP_EXE_SMOKERUN` console with its whitespace flattened (the
panel wraps sentences over several echo lines): the plain `SETUP COMPLETE` heading and the note that the EXE verification was
skipped by request must be there, and neither the unverified caveat (`WITH A CAVEAT`, `couldn't fully verify it runs as a
standalone program`) nor `BUT WE CAN'T CONFIRM`; the plain heading is required so "no caveat" cannot pass when no panel was
printed.

```
self.skiphooks.entry_only
self.skiphooks.exe_only
self.skiphooks.exe_only.panel
self.launch.warning.throwaway
```

## selfapps-runtests-contract NDJSON rows (selfapps_runtests_contract.ps1, every lane, gating)

CLAUDE.md Item 84. Runs a copy of the real `run_tests.bat` against stub `harness.ps1` /
`selftest.ps1` / `selftests.ps1` scripts (each records a marker file and exits with a chosen code), so the
promises about the self-test section are checked in seconds without a provider. `all_green`: every
stub passes, exit 0. `harness_red`: a red harness still runs both self-test scripts and the exit stays
1 (before the fix the self-test rows simply vanished from a run with a red harness, and an absent row cannot
be red). `selftest_red`: a red selftest.ps1 keeps the exit at 1 and selftests.ps1 still runs.
`selftest_unreported` / `selftests_unreported`: a script that exits 0 but never wrote its summary file
did not complete, so the batch exits 1 and says "did not complete", even with an older summary file lying
there (run_tests.bat clears them first). `summary_locked`: the same stale summary held open by another
process, so it cannot be deleted; it must not vouch for the run, the batch exits 1 and says it could not remove
the file (details `lockHeld` and `staleSurvived` prove the precondition). Pairs with `tests/test_run_tests_step.py`, which pins the CI
step to `exit $rc`. Runs before "Upload CI NDJSON" like every selfapps step, so its rows are part of the
pre-harness verdict.

```
self.runtests.all_green
self.runtests.harness_red
self.runtests.selftest_red
self.runtests.selftest_unreported
self.runtests.selftests_unreported
self.runtests.summary_locked
```

## selfapps-unicode-path NDJSON rows (selfapps_unicode_path.ps1, real lane only, gating)

Gap T8 of `docs/plan-test-suite-gaps.md` (README REQ-001). The stub program is bootstrapped from
`<tests>\~selftest_unicode_path\Caf<U+00E9> Test\Jos<U+00E9>` (an accented e in two components, one with
a space; built at run time so repo files stay ASCII) through a generated `~unicode_launch.cmd`, so no
non-ASCII text is typed into a command line by the script. The row passes only if the bootstrap exits 0,
`~bootstrap.status.json` says `ok`, an EXE exists under `dist`, the log shows `Entry smoke exit=0` with no
path error, and the frozen program's own record (`~unicode_token.json`) names the same two folder
components (compared by code points, so a lossy `?` would not match) and carries the expected token. ASCII
copies of the logs go to `tests\~selftest_unicode_path_evidence`. First real run (CI run 39023711765): the
bootstrap succeeded and the program saw the exact folder names; the environment name (and so the EXE) loses the
accented letter, `Jos_.exe`, which the row records without asserting. The two `The system cannot find the drive
specified.` lines in `suspectLines` are the known stray message the batch announces before the PyInstaller build.
Skips on non-Windows.

```
self.prime.unicode-path
```

## selfapps-unc NDJSON rows (selfapps_unc.ps1, real lane only, gating)

Gap T9 of `docs/plan-test-suite-gaps.md` (README REQ-003 limitation: UNC paths are not supported for reliable
bootstrap). A copy of the bootstrapper is started through the runner's own admin share, `\\localhost\<drive>$\...`,
from a local working directory (a wrapper `~unc_launch.cmd` logs locally). `self.warn.unc.probe` writes a marker
file locally and reads it back through the share; it only records whether the share reaches the folder
(`reachable`) and is `pass:true` whenever the probe ran. `self.warn.unc` runs only when `reachable` is true and
passes only if the batch printed the UNC warning and `Workspace path invalid`, exited 1, left no `dist` folder and
finished inside 180 seconds. When the share is unavailable it reports `skip` with reason `unc-share-unavailable`,
which is a skip and not a pass of the behavior (a lane where that happens everywhere is a finding, plan criterion
C5). A copy of the launch log goes to `tests\~selftest_unc_evidence`. Skips on non-Windows.

```
self.warn.unc.probe
self.warn.unc
```

## selfapps-noflag-default NDJSON rows (selfapps_noflag_default.ps1, real lane only, gating)

Gap T12 of `docs/plan-test-suite-gaps.md` (README REQ-019, REQ-018). Every other scenario runs under
`HP_CI_LANE`, so the branches a double-click user takes (the elective prompts reaching `set /p`, the
end-of-run `pause`, the interactive fast-path probe) never ran in CI. This script removes every `HP_*`
and `PVW_*` variable from its own environment (restored afterwards; the lane tag is captured
first so rows keep it) and starts the bootstrapper with standard input closed (`< nul`, so `set /p` and
`pause` get end-of-file, which is the closest stand-in for nobody answering) and a hard time limit. A
stub program appends one line per launch to `~noflag_ledger.jsonl`. Scenario F is a fresh folder, G the
same folder again. `.run`: finished within the limit, exit code, state `ok`, both `[Y/N]` prompts and the
end-of-run `Press any key` line shown, and no flag in the environment the bootstrapper is started with. That last
check reads the launched shell's own listing (`set HP_`, `set PVW_`, prefixes only so no token is
dumped). Two real runs showed that `[Environment]::SetEnvironmentVariable($name, $null)` does NOT remove the job's own
variables on the runner (`HP_ALLOW_SYSTEM_FALLBACK`, `HP_ALLOW_VENV_FALLBACK`, `HP_CI_LANE`, `HP_CI_TEST_CONDA_DL`
stayed listed both in the script and in the launched shell), so the script removes them with the `Env:` drive, and
the wrapper clears every one again with `set "NAME="` before the verdict listing. The details keep all three views:
`flagsAtLaunch` (the shell's list before its own clear), `flagsSeenByRun` (after it, the verdict) and `parentStillSet`
(what the script's own removal left behind), so a removal that stops working shows up by name instead of as a bare red.
`.once`: the unanswered
prompts decline and the ledger holds exactly one launch (EXE). `.rerun`: the repeat run takes the
interactive probe branch ("Launching your program now via the cached standalone EXE", not "Fast path:
reusing") and starts the program once more. Limits: only the happy path through the provider chain is
exercised (REQ-019 asks the default run to reach every fallback tier that gets the code running). Skips on non-Windows.

```
self.noflag.default.run
self.noflag.default.once
self.noflag.default.rerun
```

## selfapps-offers-noninteractive NDJSON rows (selfapps_offers_noninteractive.ps1, real lane only, gating)

Item 94b (README REQ-018.9: in a non-interactive run the bootstrapper declines each elective offer, the post-execution
checkpoint, the optimized build, the missing-package install and the last-chance offer, without waiting for input; a
non-interactive run has `HP_NONINTERACTIVE` or `HP_CI_LANE` set). Every lane sets `HP_CI_LANE`, so a gate that
read only that one passed every other row, and gap T12 runs with neither. One row per scenario, each with
exactly ONE signal set (the control has none), and each scenario bootstraps two fresh folders, because no single program
makes all four offers: `rti` (catches an ImportError for a package named at run time, exits 0: the install, the
checkpoint and the optimized build) and `lc` (exits 3: the checkpoint and the last-chance offer). Flags are removed with
the `Env:` drive plus a `set "NAME="` in the wrapper, and the row's `flagsSeen` is the wrapper's own listing AFTER the
scenario's `set` line (see the T12 section for why two removals), so a row cannot pass with a different signal than it
names. Standard input is closed (`< nul`), so a read that happened would return at once; "without waiting" is therefore
judged on evidence: per offer, its heading reached, its interactive prompt text (`set /p` or `choice /M`, printed only
by the interactive branch) ABSENT after the heading, and its decline line present (the last-chance offer logs
`automated` when skipped and `neither` when asked). `rti` also needs exactly one launch in `~offers_ledger.jsonl` (the
EXE run) and neither program may have been started through the interpreter. The total for `lc` is recorded, not
asserted: the repair loop that follows a failed EXE run starts that program a second time from `dist\` (announced;
CLAUDE.md Item 97), and `selfapps_hint_norerun.ps1` counts starts against announcements. `.control`: with no
signal the checkpoint, optimized-build and last-chance prompts are printed (the last-chance offer logs that it was
asked); the missing-package prompt is a `choice` whose behavior with closed input is only recorded. Details carry, per
program, the flags seen, finished, seconds, exit code, status state, ledger counts, the facts per offer (`reached`,
`promptShown`, `declined`, `asked`) and, only when something is wrong, `problems` plus a log excerpt. Each run has a
600 second limit. Skips on non-Windows.

```
self.offers.nonint
self.offers.cilane
self.offers.control
```

## selfapps-hint-norerun NDJSON rows (selfapps_hint_norerun.ps1, real and conda-full lanes, gating)

Item 96 (README REQ-018: the program starts once per invocation and a further run is asked about; REQ-007: after a failed
EXE run the bootstrapper logs hints read from its error text). The two count rows carry the goal tag only: they show no
start is silent. The consent the repair loop's own announced starts need is shown by the `self.repair.*` rows of
`selfapps_repair_consent.ps1` (Item 97), which credit REQ-018.1 and REQ-018.2. After a failed EXE
verification run, `:exe_smokerun_hints` used to start `dist\<env>.exe` again (a helper killed after ten seconds) only to
read its error text. That start was beyond the single automatic run, no line announced it and nobody had agreed to it.
The hints now read text a run already printed: the repair loop's last output when that loop rebuilt the EXE (it is the
newest evidence), otherwise the verification run's own captured output.
Two programs, each in a fresh folder, append one JSON line per start to a ledger at an ABSOLUTE path (`HINT_LEDGER`: the
repair loop runs the EXE from `dist\`, so a ledger relative to the working directory would be split in two). Every start
must be accounted for by the setup log: `starts <= announced + rebuilds`, where `announced` counts the "Verifying the
built standalone EXE" lines (the verification run and the repair loop each announce before they start the program) and
`rebuilds` counts the "[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=" lines (the loop makes one run after each
rebuild, covered by its announcement). `plain` (opens a data file that does not exist, exit 1, nothing can be
repaired): `.failed_run` (every start accounted for; before the fix 3 starts against 2 announcements) and
`.datafile.capture` (the data-file hint names `hint_missing_data.json`, read from the captured text) and `.runtime_mismatch`
(README REQ-007.9 and REQ-007.21: the general hint that follows every failed EXE run is exactly two lines tagged `[HINT][RUNTIME_MISMATCH]` in the setup log and on the
console, the first saying that a standalone EXE and the Python interpreter often behave differently, so the failure alone points at neither the
bootstrapper nor the program, the second naming the common causes). `repaired`
(imports an installed package by a runtime string, so the first run fails with ModuleNotFoundError, the loop adds
`--hidden-import` and rebuilds, and the rebuilt EXE then fails on the missing data file): `.repaired_run` (before the
fix 4 starts against 2 + 1) and `.final_failure` (the hint describes the failure of the repaired EXE, the missing file,
and does not repeat the hidden-import hint for a module the repair had already added). Each row also needs its
precondition (the verification run failed, the program really ran, the repair fired where it should). Details carry
finished, seconds, exit code, the counts (starts, announced, rebuilds, allowed, unannounced), the starts that came from
`dist\` and through the interpreter, and, only when something is wrong, `problems` plus a log excerpt. Each run has a 15
minute limit. Skips on non-Windows.

```
self.launch.count.failed_run
self.hint.datafile.capture
self.hint.runtime_mismatch
self.launch.count.repaired_run
self.hint.final_failure
```

## selfapps-repair-consent NDJSON rows (selfapps_repair_consent.ps1, real lane only, gating)

Item 97 (README REQ-018.1: the program starts at most once per invocation, except a further run consented to under
REQ-018.2; REQ-018.2: that consent is asked in a prompt that names the risk; REQ-005.13: `HP_PVW_KNOWN_IDEMPOTENT` is
the user's declaration that the script is safe to run more than once). After a failed EXE verification run,
`:hidden_import_recover` used to start `dist\<env>.exe` again to read the error, then once more after each repair
rebuild (at most three), announcing each start with one warning line and asking nothing. It now calls
`:hidden_import_consent` first: one question (heading "The check run of your program failed, exit code N", the sentence
"running it twice could cause harm", `choice /T 30 /D N`), declined without reading the console in a non-interactive
run (`HP_NONINTERACTIVE` or `HP_CI_LANE`), allowed without a question when `HP_PVW_KNOWN_IDEMPOTENT` is set,
decided by `HP_TEST_REPAIR_ANSWER` (Y or N, checked first) in CI scenarios that exercise the repair itself, and asked
once per bootstrap (`HP_HIC_ANSWER`, kept for the second call the batch makes after a DLL repair). Six gate rows cut
`:hidden_import_consent` out of `run_setup.bat` (up to `:run_exe_smokerun`), wrap it in a driver batch file with a stub
`:log` and run it with cmd.exe and closed standard input: `.nonint` and `.cilane` (one signal each; the
question is made, no prompt text is printed, the log says it was not asked, the repair is not allowed), `.control` (no
signal: the interactive branch is taken, and an unanswered question is a no), `.answers` (Y allows, N declines, and the
answer beats all three signals), `.idempotent` (allowed, no heading, tagged REQ-005.13) and `.once` (a second call keeps
the first answer, yes or no). The driver clears the five variables the block reads and writes back what the block saw,
so a row cannot pass on an environment it did not intend. Two bootstraps of one program (it appends a ledger line, then
imports the installed `colorama` by a runtime name, so the first EXE run fails with ModuleNotFoundError): `.declined`
(no answer, a non-interactive run: the question is shown with the risk sentence, the log says it was not asked, nothing
is rebuilt and the ledger holds exactly one line, which also needs the Item 96 fix, because the failure hint used to
start the failed EXE a third time) and `.accepted` (the test answers yes: the log says accepted BEFORE the loop's
announcement and before the first `--hidden-import`, the EXE is rebuilt, verified after recovery, and every start is
accounted for by `announced + rebuilds`). Follow-up (a) of Item 97 adds two rows (README REQ-018.1 and REQ-018.2): the loop
started the program once only to read an error the check run had already printed into `~run.err.txt`, a start that README
REQ-018.1 does not allow without consent. `.noread.starts` reads the accepted run again and requires the ledger to hold
the check run plus one start per rebuild, not one more; `.noread.plain` bootstraps a program that writes its ledger line
and exits with 3 (no module named in its error, the test answers yes) and requires exactly one start, no question shown,
no rebuild, no `accepted` line and a log line saying the check run names no installed package. Item 129 adds `.args` (README
REQ-026.1 and REQ-018.2): `run_setup.bat app.py --input "data file.csv"` bootstraps a program that records its argv in the
ledger, exits 2 unless it got exactly those two arguments, and then imports `colorama` by a runtime name; the test answers
yes, and every start (the check run and the start after each rebuild) must have received both arguments, the second with its
space kept as one, and the repaired EXE must be verified (`details.argvPerStart` lists what each start saw). Details carry the facts read (counts, positions in the setup log, the starts
that came from `dist\`) and, only when something is wrong, `problems` and a log excerpt; the console, log and result file
of each gate scenario are in `tests/~repair_consent_evidence.txt`. Each bootstrap has a 15 minute limit and each gate
scenario three minutes. Skips on non-Windows.

```
self.repair.gate.nonint
self.repair.gate.cilane
self.repair.gate.control
self.repair.gate.answers
self.repair.gate.idempotent
self.repair.gate.once
self.repair.consent.declined
self.repair.consent.accepted
self.repair.noread.plain
self.repair.noread.starts
self.repair.args
```

## selfapps-workdir NDJSON rows (selfapps_workdir.ps1, conda-full lane only, gating)

Item 101 (README REQ-003.6: every run of the user's program starts with the folder that holds its entry file as the
working folder, so a program that opens a file by a relative name sees the same files in every run). Every launch in
`run_setup.bat` does now. Item 38 had moved the verification run, the cached-EXE run and the interpreter runs to the app
folder; Item 101 moved the last two, the verification run of the optimized build (`:offer_optimized_build`) and the runs of
the `--hidden-import` repair loop (`:hidden_import_recover`), which used to `pushd dist`. Both launch lines now name the EXE
by an absolute path in an environment variable (`HP_OPTBUILD_EXE`, `HP_HIR_EXE`), and the loop's capture file is still
`dist\~exe_out.txt`. A small program appends one JSON line per start to a ledger at an ABSOLUTE path (`WORKDIR_LEDGER`, a
relative one would be split over the folders under test) BEFORE anything can fail: the working folder, whether it is the
entry folder (`os.path.samefile`, so a short 8.3 name or letter case cannot fool it), whether the EXE or the interpreter
started it, and whether `workdir_data.txt` next to the `.py` file can be opened by its relative name. One fresh folder per
scenario. `.verify` (default bootstrap with the post-execution checkpoint accepted: the verification run of the fresh EXE
and the checkpoint run through the interpreter), `.fastpath` (the same folder again: the cached EXE is reused and started)
and `.interpreter` (PyInstaller and Nuitka forced to fail, so the interpreter runs the program) cover the launches Item 38
had already moved; `.repair` (the program reads the data file and then imports an installed package by a runtime string, so
the first EXE run fails with ModuleNotFoundError; the repair question is answered yes; every start of the loop must see the
data file, which is why the loop's first start, in `dist\`, used to fail on the missing file and the repair never
happened) and `.optbuild` (`PVW_BUILDER=both` with a stub `nuitka.py` next to the program that copies the EXE PyInstaller
built; the verification run of the optimized build is one more start, which must be in the entry folder) were the two
rows that read red before the fix. Each row also needs its preconditions from the setup log or console (the checkpoint
was accepted, the cached EXE was reused, the repair line, the swap line, the number of starts), so a bootstrap that
never reached the step cannot pass. Details carry finished, seconds, exit codes, the counts of starts (all, EXE,
interpreter, outside the entry folder, without the data file) and, only when something is wrong, `problems` plus a log
excerpt. Each bootstrap has a 15 minute limit. Skips on non-Windows.

```
self.workdir.verify
self.workdir.fastpath
self.workdir.interpreter
self.workdir.repair
self.workdir.optbuild
```

## selfapps-py37-entry NDJSON rows (selfapps_py37_entry.ps1, conda-full lane only, gating, Item 142)

README REQ-002.11 (a single substantive `__main__` guard decides), REQ-002.12 (the alphabetical fallback) and REQ-004.1
(`runtime.txt` picks the interpreter). `~find_entry.py` runs under the environment's own interpreter, so a `runtime.txt`
of `python-3.7` makes it run under 3.7, which uv has no Windows build of and conda provides. Two real bootstraps with
conda forced, each in its own folder: `.guard` holds a helper file that sorts before the program and a program whose
work sits under `if __name__ == "__main__":`, and the program must be chosen and run; `.unparseable` holds a plain script
and a file that does not parse (a Python 2 `print` statement), and the run must reach the alphabetical fallback log line
and run the script instead of stopping at "No entry script detected". Each row requires the console's `Interpreter:` line,
the `Chosen entry:` line, the program's marker in `~run.out.txt`, `python 3.7` from the program itself, state `ok` with
exit code 0 and `runtime.txt` unchanged. Details carry finished, seconds, exit code, state and, only when something is
wrong, `problems` and a console excerpt. Each bootstrap has a 30 minute limit. Skips on non-Windows.

```
self.entry.py37.guard
self.entry.py37.unparseable
```

## selfapps-embed-sdist NDJSON rows (selfapps_embed_sdist.ps1, real lane only, gating, Item 146)

One real bootstrap that reaches the embedded Python and installs `docopt==0.6.2`, which has no wheel. The run has a pip
cache of its own, and the row also needs the wheel docopt built in it, so a wheel left by another scenario cannot pass it.

```
self.embed.sdist.build
```

## selfapps-dep-source-matrix NDJSON rows (selfapps_dep_source_matrix.ps1, real lane only, gating)

Gap T2 of `docs/plan-test-suite-gaps.md` (README REQ-005.1, "Source Resolution (authoritative order)"; Item 89: the
lists a program declares are merged on a first run, the rank only settles a conflict about one package, and the recorded
source is the highest ranked list that contributed). One fresh folder and one bootstrap per row. Each folder holds a stdlib-only stub (or one importing `six` in the two
pipreqs cells) and one distinct tiny package per declared source: requirements.txt `termcolor`, pyproject.toml
`iniconfig`, PEP 723 header `toolz`. Both skip hooks are set (no user code runs; the build still does), and the
PEP 723 write-back and autopep723 merge are off so the declared lists stay as written. A row passes only if the
one-line source record the bootstrapper writes (`~dependency_source.txt`, Item 76; only that name is read, so a
return to the old non-tilde name leaves the cells without a record) names the expected source, exactly the expected watched packages are
in `~dependency_installed.txt` (so a losing source's package is absent) and the run exited 0. `.pep723_malformed`
also needs the documented `PEP 723 block found but dependency list is empty or malformed` warning. Details carry the
recorded source, the watched packages installed, and `sourceOk`/`watchedOk`/`ran`. Cells: `.pep723_only`,
`.requirements_only`, `.all_three` (all three packages installed and in requirements.txt, source `pep723`, the
`Dependency lists merged` line and no `overrides requirements.txt` claim), `.pep723_malformed` (falls to
requirements.txt), `.pyproject_nodeps` (falls to requirements.txt), `.requirements_empty` (an empty file is deleted, the
scan decides), `.nothing_declared` (the scan decides; the last two read `pipreqs` and so depend on Item 68's
`DEP_SOURCE` fix), `.requirements_pyproject` (source `pyproject`, both packages) and `.conflict` (`six` pinned 1.15.0,
1.16.0 and 1.17.0 in the three lists: installed at the header's 1.17.0, requirements.txt holds that pin, and the log
names the conflict and the winner). Limits: only the winner and the packages are asserted, not the console wording of every branch. Skips on
non-Windows.

```
self.depsource.pep723_only
self.depsource.requirements_only
self.depsource.all_three
self.depsource.pep723_malformed
self.depsource.pyproject_nodeps
self.depsource.requirements_empty
self.depsource.nothing_declared
self.depsource.requirements_pyproject
self.depsource.conflict
```

## selfapps-dep-merge-later NDJSON rows (selfapps_dep_merge_later.ps1, real lane only, gating)

Item 89, README REQ-005.1: what a LATER run does with the dependency lists (the cold first run is the matrix above).
After a run whose install fully succeeded, requirements.txt and the PEP 723 header hold the same list and each list is
recorded (`~dep_base.requirements.txt`, `~dep_base.pyproject.txt`, `~dep_base.pep723.txt`); the next run treats a
difference from those records as the user's change. Each folder holds a stdlib-only `app.py` (no user code runs: both
skip hooks are set, the build still does; the header write-back is NOT skipped, it is the point) and tiny PyPI packages.
Folder A: `.baseline` (first run of requirements.txt `termcolor` + `iniconfig`: both lists agree, both snapshots exist,
the `Dependency lists recorded for the next run` line), `.delete` (iniconfig deleted from requirements.txt: gone from
both lists, `Removed iniconfig: you removed it from requirements.txt` and `Removed iniconfig from the PEP 723 header`
logged), `.add` (toolz appended: in both lists and installed, no removal line), `.stable` (nothing changed, dist removed so
the dependency flow runs: requirements.txt byte-equal, header names equal, no removal, conflict, still-lists-it or
merge-failure line). Folder B `.pyproject_keeps`: pyproject.toml lists `iniconfig`, the user deletes it from
requirements.txt; it stays in both lists and the log says `iniconfig was removed from requirements.txt but pyproject.toml
still lists it, so it stays`. Folder C `.pin_edit`: requirements.txt `six==1.16.0` edited to `six==1.17.0`: installed at
1.17.0, both lists hold `six==1.17.0`, no `Conflict for six` line (an edit is not a conflict). Folder D `.header_add`:
`toolz` added to the header by hand: in requirements.txt too and installed. Folder E `.delete_last`: requirements.txt `termcolor`,
the only package, is moved into `deps.txt` and requirements.txt becomes `-r deps.txt` (a comment-only or empty file counts as
absent and casts no vote, so a directive-only file is how a list ends up naming no package): the merged list is empty, the
write-back helper answers `SKIP:no_packages`, and the header must still lose `termcolor` (`Removed termcolor from the PEP 723
header` logged, header names empty); the next run (dist removed so the flow runs) must not report the removal again, which it
would if the records were left as they were. Every later row also requires its folder's
first run to have agreed (`baselineOk`), so a broken first run cannot hide behind a later pass. Packages removed from a
list stay installed in the environment (documented, harmless), so the rows assert the lists and the log, not an absence
from `~dependency_installed.txt`. Skips on non-Windows. `.second_line` (REQ-005.1.20, Item 138) runs `requirements.txt` =
`six`, appends `six==1.16.0` below it and requires 1.16.0 installed and the pin still in the file and in the header. `.two_bounds` (REQ-005.1.19) starts with `six>=1.16.0` and `six<1.17.0` on two lines and
requires both bounds in `requirements.txt` and in the header after a second run that changes nothing. `.comments`
(REQ-005.1.21 and .22, Item 145) reads the same two runs: the comment line above the two lines and both end-of-line comments are
still in `requirements.txt` after the second run merged it with the header.

```
self.depmerge.later.baseline
self.depmerge.later.delete
self.depmerge.later.add
self.depmerge.later.stable
self.depmerge.later.pyproject_keeps
self.depmerge.later.pin_edit
self.depmerge.later.header_add
self.depmerge.later.delete_last
self.depmerge.later.second_line
self.depmerge.later.two_bounds
self.depmerge.later.comments
```

## selfapps-log-rotate NDJSON rows (selfapps_log_rotate.ps1, real lane only, gating)

Gap T7 of `docs/plan-test-suite-gaps.md` (README "Maintenance, Logging"; replaces the static harness row
`log.rotate`, which only looked for the text `Length -gt 10485760` in the batch). The script seeds real logs and
lets the real bootstrapper start through the short system-Python path (`HP_CI_SKIP_ENV=1`, the same as
`selfapps_isolation.ps1`; rotation happens before the environment is chosen, so a provider run would only add
minutes). `.over`: `~setup.log` holds 11 MiB starting with a marker line and an older `~setup.prev.log` exists; the
row passes only if the old log is now in `~setup.prev.log` (first line is the marker, at least the seed's size, the
older prev content is gone) and the new `~setup.log` is smaller than `newLogMaxBytes` and does not carry the marker.
`.under`: `~setup.log` holds 1 MiB; the row passes only if it is kept (first line is still the marker), grew with this
run's lines and no `~setup.prev.log` appeared (a rotation on every start would throw the history away). Details carry
the sizes and first lines. The seeded big logs are deleted at the end; only the boot logs and the new
`~setup.log` of the over-limit folder are uploaded. Skips on non-Windows. Limit: the bootstrapper is stopped after
the early system-Python path, so the row proves what the start does with the log, not that a later run in a long
session trims a log that grew past the limit midway.

```
self.log.rotate.over
self.log.rotate.under
```

## selfapps-longpath-near NDJSON rows (selfapps_longpath_near.ps1, real lane only, gating)

Gap T9 of `docs/plan-test-suite-gaps.md` (README REQ-003.5; replaces `self.warn.longpath`, which built a path over 260
characters that a default runner cannot enter and so reported skip in all 8 lanes). `run_setup.bat` measures its own
folder path with the closing backslash (`HP_SCRIPT_ROOT`) and warns at 200 characters or more (`*** WARNING: Script path
is N chars...` on the console, `[WARN] Script path is N chars; ...` in the setup log), then goes on. The script builds
scratch folders whose path including the closing backslash is exactly 199, 200 and 215 characters (a runner can enter
anything under 260), starts a copy of the bootstrapper in each through the short system-Python path (`HP_CI_SKIP_ENV=1`,
child only; the guard is before provider selection) with a one-line program that writes `~longpath_ran.txt`, and reads
the console and the setup log. `.below` (199): no warning anywhere, the program ran, exit 0. `.at` (200) and `.over` (215):
the warning is on the console and in the log, it names the same length the script built (so an off-by-one in either the
measurement or the threshold fails), the program ran, exit 0. Every row also requires `built` (the real length of the
scratch path equals the intended one). The scratch folders are long paths, so each run's two logs are copied to
`tests\~longpath_near_<tag>.boot.log` and `.setup.log` for the artifact upload and the folder is removed. Skips on
non-Windows.

```
self.longpath.near.below
self.longpath.near.at
self.longpath.near.over
```

## selfapps-example-apps NDJSON rows (selfapps_example_apps.ps1, real lane only, gating)

CLAUDE.md Item 74 (README REQ-001.1). `tests/fixtures/examples/` holds four small example programs a person can drop next
to `run_setup.bat`: `stdlib_single` (`solo.py`), `multifile_sibling` (`main.py` imports `helper.py`), `gui_exits` (a
tkinter window that closes itself after half a second) and `pandas_excel` (`app.py` plus `requirements.txt`, read by the
conda-full `selfapps_pandas_excel.ps1`). This script copies the first three, one at a time, into
`tests\~selftest_example_<name>` with a copy of the bootstrapper and starts it with no argument and no skip hook (only
the skip variables a leaked environment could carry are cleared, `HP_CI_LANE` stays so prompts resolve), so the whole
default path runs. A row passes only when every named detail holds: `fixtureFound` (the folder exists with the expected
number of `.py` files), `timedOut` false (a run is stopped after 25 minutes), bootstrapper exit 0, `statusState` `ok`, an
EXE in `dist`, `entrySmokeExit0` (the EXE's own verification run), `entryOk` (`Chosen entry:` names the expected file, so
`main.py` and not `helper.py` for the two-file app), `fileCountOk` (`Python file count: N`) and `outputOk` (the program's
own line is in `~run.out.txt`, the stdout of that verification run). `uvUsed`, `errorLines` and `runOutTail` are
information for a red row. A missing fixture folder fails the row with `error` naming it. The two-file row is the
realistic regression guard for Item 88 (a sibling module must not be installed as a dependency). Skips on non-Windows.

```
self.examples.stdlib_single
self.examples.multifile_sibling
self.examples.gui_exits
```

## selfapps-realworld-programs NDJSON rows (selfapps_realworld_programs.ps1, contract-uv lane only, gating)

CLAUDE.md Item 136 (README REQ-001.1). `tests/fixtures/realworld/` holds sixty-two programs run as a beginner would run them:
thirty copied from public repositories (BSD-3-Clause and MIT, pinned to a commit) and thirty-two written in forum, classroom and chat-assistant style;
`tests/fixtures/realworld/SOURCES.md` names each source, commit and license. The script copies one folder at a time into
`tests\~selftest_realworld_<name>` with a copy of the bootstrapper and starts it with no argument and no skip hook (the skip
variables a leaked environment could carry are cleared, `HP_CI_LANE` stays); `guessing_game_input` gets its answers from
`~answers.txt` on standard input, every other run a closed one. A row passes only when every named detail holds:
`fixtureFound`, `timedOut` false (15-minute limit), bootstrapper exit 0, `statusState` `ok`, an EXE in `dist`,
`entrySmokeExit0`, and where the program names them `entryOk` (`Chosen entry:`), `outputOk` (a pattern in `~run.out.txt`) and
`fileOk` (`xml_to_json` writes `output.json` instead of printing; `fileWhere` says whether it landed next to the program or in
`dist`). `chosenEntry`, `pythonFileCountLine`, `durationSec`, `uvUsed`, `errorLines`, `runOutTail`, `runErrTail` and
`bootTail` are information for a red row. A red row is a finding about the bootstrapper on real code, not fixed by changing
the program. Known issues (agreed 2026-12-18): a program the bootstrapper cannot run yet, or stops on purpose, is called
with `-KnownIssue @{ fix; state; fails; match }` and passes only while the run fails the recorded way: the full verdict
above is false, `statusState` is the recorded `state` (`knownIssueStateOk`) and the `match` regex is found in the boot log,
`~setup.log` or `~run.err.txt` (`knownIssueSeen`). `failedChecks` lists the checks of the verdict that failed, and must be
exactly the recorded `fails` (`knownIssueFailsOk`), so a known issue never hides a second failure. A run that succeeds is red with `knownIssueFixed` true, and one that
fails another way is red too. `knownIssue` names the fix PR; its fix PR flips the row by deleting the `-KnownIssue`
argument (and the name in `tests/test_realworld_fixtures.py`'s `KNOWN_ISSUES`). From the first batch `pyjokes_repo`
(a launcher written from `pyproject.toml`, REQ-002.29), `ascii_art_opencv` (the repair installs `opencv-python`) and
`guessing_game_input` (the typed answers reach the EXE, REQ-018.43) are must-pass rows now; `notepad_ansi` stays a known
issue on purpose: the run stops before the build and says the file is not saved as UTF-8 (state `error`, REQ-021.7).
Second batch (2026-12-20): eight more
programs, six copied from Real Python's tutorial code, Python-World and geekcomputers (MIT) and one written in beginner
style (`local_module_names`); `qrcode_shadow` also gets typed answers, and `qrcode_shadow_from` is the
same mistake written as `from qrcode import QRCode` (2026-12-23, review of PR 581; same known-issue line). `turtle_star` is a quiet GUI row (`-QuietGui`): a
window with no console output is force-stopped at the 30 second cap (REQ-018.6), so in place of `entrySmokeExit0` it needs
`quietStopSeen` (the log line `Run Status: TIMED OUT (hit the ~30s verification cap`) and an empty `~run.err.txt`
(`quietStopOk`). Known issues from the second batch's first run (50653453392): `site_checker_pkg` (state
`ok` now: the package launcher of REQ-002.31 builds rpchecker, and the EXE stops at its pinned aiohttp 3.7, which imports
`cgi`, a module Python 3.13 removed), `gradebook_pandas` (state `ok`: the one-file EXE
reads `data\roster.csv` from the temporary `_MEI` folder, `[HINT][DATA_FILE]`), `qrcode_shadow` (state `ok`: `qrcode.py`
imports itself) and `turtle_star` (state `timeout`: the 30 second stop kills only the one-file bootloader and the check never
returns). A `timeout` known issue needs `timedOut` and `smokerunKilledLeft` (`~smokerun_killed.txt` still in the scratch folder:
the silent stop fired and the check never returned) in place of a status state and runs with `-TimeoutSec 300`, so the hang
costs five minutes, not fifteen. After every run, processes still running from the scratch folder (a one-file EXE's child
outlives its stopped bootloader) are stopped and counted in `leftoverStopped`, and `leftoverRunning` counts what still runs two seconds later (0 = the
stop worked). Third batch (2026-12-21): eight Excel, data-processing and file-in, file-out programs, seven copied from Real
Python's tutorial code, Python-World and geekcomputers (MIT; three of them get a small sample file made for this repository,
see `SOURCES.md`) and one written in forum style (`csv_to_excel_snippet`); `image_to_pdf_argv` wants its file as an argument
and runs with none, the way a double-click starts it. Known issues from the third batch's first run (50915210202), all
state `ok`: `pandas_excel_tutorial` (the alphabetical fallback took the helper module `countries.py`; a must-pass row
since README REQ-002.33 skips a file another candidate imports), `merge_pdfs_pypdf2`
(uv cannot unpack the PyPDF2 1.26.0 source archive and the repair installed the newest PyPDF2, which removed
`PdfFileMerger`; a must-pass row since README REQ-005.7.1 installs `requirements.txt` with pip after uv's `Invalid tar file`),
`image_to_pdf_argv` (`IndexError` on `sys.argv[1]` with no argument) and `excel_read_xlrd` (xlrd 2 refuses `.xlsx`).
Fourth batch (2026-12-26): ten more, three copied (merkksgit/json-to-csv and Python-World, MIT) and seven written in the style
chat assistants use, two of them instrument scripts run against PyVISA-sim. A drag-and-drop program (`-DropFile`) is started a
second time after the bootstrap, the finished EXE with the full path of a data file as its only argument, the way Explorer
starts it: `dropOk` needs `dropExitCode` 0 and `dropFileOk` (the output next to the dropped file), and `dropStarted`,
`dropTimedOut` (two minutes), `dropOutTail` and `dropErrTail` are information. With `-NeedsFile` (the program stops with an error
code when it gets no file) the check run need not exit 0, but `-ExpectConsole` (`consoleOk`) then asks for a console line that
says why. Every row also needs `batKept`: `run_setup.bat` is still in the folder after the run. With `-SayYes` (no
row uses it now) the person answers yes to the repair and install questions a failed check run leads to
(`HP_TEST_REPAIR_ANSWER`, `HP_TEST_RTM_ANSWER`), and `repairVerified` (the repair's own check of its rebuilt EXE) counts like
`entrySmokeExit0`; `installVerified` is information. A folder with no status file after the run reads `statusState` `missing`.
Known issues from the fourth batch's first run (52018457605): `json_to_csv_drop` (state `ok`, the dropped file is converted, but
the usage line goes to standard output, which the argument hint does not read), `pdf_to_text_prompt` (state `ok`: the newest
PyPDF2 no longer has `PdfFileReader`), `sort_files_alphabetically` (state `missing`: the program moves `run_setup.bat` and the
run ends with `The batch file cannot be found.`), `mail_merge_letters` (state `ok`: `import docx` installs the package `docx`, not
`python-docx`), `expense_tracker_json` (state `ok` and a success on the console, but `expenses.json` is written to the EXE's
temporary folder and lost) and `chat_paste_fences` (state `error`, stopped on purpose at the syntax check).
Fifth batch (2026-12-27): thirteen more around classic beginner mistakes, seven copied (hastagAB/Awesome-Python-Scripts and
geekcomputers/Python, MIT) and six written in style. `-RunArgs` (`json_to_yaml_args`) starts `run_setup.bat` with the script and
its arguments. Every row also needs `reqsOk`: a `requirements.txt` that is there after the run still decodes to ASCII text.
Known issues from the fifth batch's first run (52106223009): `watermark_utf16_reqs` (state `ok`: the window opens, but ASCII lines
were appended to the UTF-16 `requirements.txt`), `csv_author_path` (state `ok`: the data file is on the author's drive),
`notebook_only` (state `no_python_files`: nothing is said about the `.ipynb`), `sales_report_stdlib_reqs` (state `ok`: `os` and
others in the list make uv refuse all of it), `csv_from_excel_ansi` (state `ok`: Python 3.15 reads the cp1252 file as UTF-8),
`practice_folder_random` (state `error`: pipreqs, PyInstaller and Nuitka import the folder's `random.py`), `colab_pip_line` and
`windows_path_escape` (state `error`, stopped on purpose at the syntax check) and `streamlit_dashboard` (state `ok`: the EXE lacks
Streamlit's package metadata, and nothing says how a Streamlit app is started).
Sixth batch (2026-12-27): fourteen small programs written for this repository that each follow the steps of a widely used
getting-started tutorial (SOURCES.md links them). A web server (`-PageUrl`) prints and never ends, so its check run would wait
for the person: the scenario opens the page during that run and then ends the server. `pageOk` needs `pageStatus` 200 and a page
that matches `-PageExpect`; `pageFromExe` (the process that listens on the port runs from `dist`) and `pagePortFree` (nothing
listens there once the server was ended) stand in for `entrySmokeExit0`. A port that is busy before the run is an error.
`-MakeVenv` makes a virtual environment in the program's folder before the run. With `-ReqsOnly`, `reqsOk` also needs
`requirements.txt` to list only the packages that pattern names; `reqsExtra` holds the others.
Known issues from the sixth batch's first run (52118413946), all state `ok` but the last: `pygame_ball` (pygame has no wheel for a
Python newer than 3.13), `pgzero_catch` (the names of Pygame Zero exist only under `pgzrun`), `flask_guestbook` (the EXE has no
`templates` folder, so its page is an error 500), `fastapi_first_api` and `pytest_first_test` (a success that serves or tests
nothing), `django_first_site` (`runserver` in an EXE needs `--noreload`), `openai_first_request` (a key in an environment
variable), `playwright_first_page` (a second install command), `venv_tutorial_env` (pipreqs reads the packages inside a virtual
environment with that name) and `src_layout_greeter` (state `no_python_files`: a package below `src` is not looked for).
Fixed since those runs, so these rows ask for full success now: `json_to_csv_drop` (PR #607), `mail_merge_letters` (PR #608), `expense_tracker_json` (PR #611), `watermark_utf16_reqs` (PR #615), `sales_report_stdlib_reqs` (PR #615), `practice_folder_random` (PR #616), `flask_guestbook` (PR #619), `venv_tutorial_env` (PR #618), `fastapi_first_api` (PR #622), `pytest_first_test` (PR #622). `expense_tracker_json` asks for the note that the EXE does not keep the file, and the two instrument rows no longer need `-SayYes` (PR #610). The message is there and only the program itself still fails: `streamlit_dashboard` (PR #614), `pygame_ball` (PR #620), `openai_first_request` (PR #622), `playwright_first_page` (PR #622). `pgzero_catch` still lacks its message (`consoleOk`) until PR #621 is on main; that change then sets its `fails` to `exeOk`.
Skips on non-Windows.

```
self.realworld.pyjokes_repo
self.realworld.xml_to_json
self.realworld.ascii_art_opencv
self.realworld.cli_todo_click
self.realworld.guessing_game_input
self.realworld.random_digit_spaces
self.realworld.progress_bar_unicode
self.realworld.notepad_ansi
self.realworld.web_scraper_bs4
self.realworld.site_checker_pkg
self.realworld.gradebook_pandas
self.realworld.png_to_ico_pillow
self.realworld.turtle_star
self.realworld.qrcode_shadow
self.realworld.qrcode_shadow_from
self.realworld.internet_check_compat
self.realworld.local_module_names
self.realworld.excel_reviews_openpyxl
self.realworld.pandas_excel_tutorial
self.realworld.csv_to_excel_snippet
self.realworld.merge_csv_pandas
self.realworld.merge_pdfs_pypdf2
self.realworld.image_to_pdf_argv
self.realworld.excel_read_xlrd
self.realworld.excel_write_xlwt
self.realworld.json_to_csv_drop
self.realworld.pdf_to_text_prompt
self.realworld.sort_files_alphabetically
self.realworld.heic_to_jpg_drop
self.realworld.pdf_tables_to_excel_drop
self.realworld.mail_merge_letters
self.realworld.expense_tracker_json
self.realworld.chat_paste_fences
self.realworld.daq970a_scan_sim
self.realworld.relay_34980a_sim
self.realworld.csv_to_json_prompt
self.realworld.json_to_yaml_args
self.realworld.merge_excel_prompt
self.realworld.image_compressor_dialog
self.realworld.watermark_utf16_reqs
self.realworld.csv_author_path
self.realworld.notebook_only
self.realworld.sales_report_stdlib_reqs
self.realworld.csv_from_excel_ansi
self.realworld.practice_folder_random
self.realworld.colab_pip_line
self.realworld.windows_path_escape
self.realworld.streamlit_dashboard
self.realworld.argparse_square
self.realworld.plot_rainfall_window
self.realworld.contacts_pyqt
self.realworld.discord_bot_dotenv
self.realworld.pygame_ball
self.realworld.pgzero_catch
self.realworld.flask_guestbook
self.realworld.fastapi_first_api
self.realworld.django_first_site
self.realworld.openai_first_request
self.realworld.playwright_first_page
self.realworld.pytest_first_test
self.realworld.venv_tutorial_env
self.realworld.src_layout_greeter
```

## selfapps-unlaunchable-exe NDJSON rows (selfapps_unlaunchable_exe.ps1, real lane only, gating)

CLAUDE.md Item 87 (README REQ-018.3 and REQ-018.5). A `dist\<env>.exe` that Windows cannot start (a text file, a
zero-byte file, a cut-off copy) used to hang the three bounded-launch helpers, because `Process.Start()` threw and the read
loop waited for a process that never ran. Each scenario is a real bootstrapper run of the `stdlib_single` fixture in
`tests\~selftest_unlaunch_<name>` under a 15-minute watchdog, so a hang is a red row (`timedOut`). `smoke_stub`: the hook
`HP_TEST_CORRUPT_BUILT_EXE=1` turns the freshly built EXE into a text file right before its verification run; the row
passes only when the run ends (exit 0, state `ok`), the hook fired, the console says the program `could not be started`
and gives a reason line, the stub is gone from `dist`, `~launch_failed.txt` is consumed, the program was then checked
through the interpreter (`Entry smoke exit=0`, `from-single` in `~run.out.txt`) and the log does not claim a timeout.
`fastpath_stub`: run 1 builds (EXE over 1 MB, source hash file written), the EXE is replaced with a text file, run 2 forces
the interactive fail-fast probe; the row passes only when the probe started the stub (`Launching your program now via the
cached standalone EXE`), said it could not be started with a reason, discarded and rebuilt it (a real EXE over 1 MB again,
`Entry smoke exit=0`) and never claimed the program was still running. A third helper (`~exe_hint_rerun.ps1`) existed
until Item 96 removed it, so no launch point is left without a scenario. Skips on non-Windows.

```
self.unlaunchable.smoke_stub
self.unlaunchable.fastpath_stub
```

## selfapps-embed-version NDJSON rows (selfapps_embed_version.ps1, real lane only, gating)

README REQ-009 Tier 5. The embed tier always downloads the table's newest minor first; when `runtime.txt` asks for another
minor, `~embed_pyver_check.py` downloads it into `~embed_python_swap` and the batch swaps it into `~embed_python` (`rd`,
then `move`, guarded because a directory `move` onto an existing folder nests). That swap was recorded as "NOT
CI-confirmed" in `docs/agent-interconnect.md` because the older embed rows never request a version, and a failed swap is
quiet by design (the helper exits 1, the batch keeps the interpreter it has), so each scenario judges by the version the
program really runs under. Each scenario is a real bootstrapper run (conda forced to fail, offline mode on, the embed
download let through) of `import sys; print("embed-version-ok %d.%d" % sys.version_info[:2])` under a 30-minute watchdog in
`tests\~selftest_embed_ver_<name>`. The expected minors are read from `tools/embed_pyver_check.py` (`LATEST_MINOR`,
`FLOOR_MINOR`, `EMBED_PYTHON_TABLE`), so a table refresh needs no change here; the rows fail (`tableOk` false) if 3.12 ever
leaves the table or becomes the newest or oldest minor, because the swap scenario would then prove nothing. `swap`
(`runtime.txt` asks for 3.12): the log says `swapped to requested Python`, no WARN, the line in `~run.out.txt` and the
interpreter in `~embed_python` (asked directly) both say 3.12, exactly one `python3NN.dll` (the requested one) is there, no
`~embed_python_swap` is left and nothing is nested inside `~embed_python`. `floor` (`python-3.9`, below the table): the WARN
`requested Python not in embed table` names the floor minor and the program runs under it. `ceiling` (`python-3.99`): the
WARN names the newest minor, no swap download happens and the program runs under the newest minor. `range` (`pyproject.toml`
with `requires-python = ">=3.11,<3.13"`, no `runtime.txt`): the newest minor the range allows (3.12) is swapped in, not the
range's lower bound. Every scenario also requires the log line `embed fallback: a Python version request was found in this
folder.`: the first run of these rows (PR #507, run `40074772192`) showed all of them red with the program under the newest
minor and no WARN, because a chain with neither uv nor Miniconda reaches the embed tier before `~detect_python.py` has run, so
the tier saw no request; it now runs that helper under its own fresh interpreter. Skips on non-Windows and under
`HP_FORCE_CONDA_ONLY=1`.

`floor` also requires (Item 152) that the swap line says `swapped to Python`, never `swapped to requested Python`.

`isolated` (Item 120, a `python-3.99` request like `ceiling`, run with a decoy Miniconda): every run of the script gets its own
`PUBLIC` (`<work>_public`, set inside `Invoke-Bootstrap`, so the product never sees the runner's real
`C:\Users\Public\Documents\Miniconda3`). The decoy scenario puts a Miniconda in the PROCESS `PUBLIC` the launched shell
inherits (a `conda.bat` that records each call in `~embver_decoy_calls.txt` and answers `python=3.12`, and a `python.cmd`):
the run must not reach it (`decoyCalls` 0) and must still print the request line, so the row is red for exactly the premise
break of run `43608572893` (an earlier scenario's fallback installed Miniconda into the shared folder and the main flow then
computed `PYSPEC` itself). The launch file records `PUBLIC=%PUBLIC%` (`~embver_public.txt`) so each of the five rows also
requires `publicIsolated`, which says the bootstrap really saw its own folder.

```
self.embed.version.swap
self.embed.version.floor
self.embed.version.ceiling
self.embed.version.range
self.embed.version.isolated
```

## selfapps-fastpath-hash NDJSON rows (selfapps_fastpath_hash.ps1, uv lane only, non-gating)

Closes CLAUDE.md's former Item 39: the EXE fast path's freshness check switched from mtime-only to
a content-hash comparison (see `docs/agent-interconnect.md`'s "EXE fast path vs env-state fast
path" section for the `HP_FRESH_BUILD_OK`-gated write side). This test backdates a rewritten entry
file's mtime below the built EXE's own mtime (the exact scenario mtime-only checking would miss)
and asserts run 2's captured EXE stdout shows the NEW token, not the old one -- direct evidence a
genuine rebuild happened. `tools/fast_check.ps1` itself is unit-tested directly in
`tests/test_fast_check.py`; this selfapps test proves the full cycle wires correctly end-to-end on
real Windows CI.

```
self.fastpath.hash.backdated_mtime
```

## selfapps-cache-selfheal NDJSON rows (test_ci_cache_selfheal.ps1, `real` lane only, GATING)

The cache-lane self-heal logic (`tools/ci_cache_selfheal.ps1`, see
`docs/agent-lessons-learned.md`'s cache-corruption entry) previously had no deterministic CI
coverage at all -- the ambient `cache` lane only reaches it when GitHub's cache happens to be
organically corrupted, and that lane is itself non-gating. This test exercises all 4 branches
directly against a scratch temp directory with fake `conda.bat` stand-ins, wired into `real` (a
GATING lane) so a regression actually fails CI. Windows-only (shells out to `conda.bat` via
`cmd.exe`; needs Windows file-locking semantics for one scenario) -- skips on non-Windows via the
bare row.

```
self.ci.cache_selfheal,
self.ci.cache_selfheal.healthy, self.ci.cache_selfheal.prefix_healed,
self.ci.cache_selfheal.exact_hit_corrupted, self.ci.cache_selfheal.prefix_heal_failed,
self.ci.cache_selfheal.no_binary
```

`self.cache.selfheal.fired` (inline `batch-check.yml`, `cache` lane) is the companion VISIBILITY
row -- fires only when the ambient `cache` lane's own restored cache is organically corrupted,
recording whether that real self-heal attempt succeeded. Always `pass:true` (informational).

---

## selfapps-aggregate-selftest-verdicts NDJSON rows (test_aggregate_selftest_verdicts.ps1, `real` lane only, GATING)

Proves the fail-closed fix to `selftest-gate`'s own verdict aggregation (CLAUDE.md Item 35's
"Precondition" -- see that item for the full mechanism: comparing the SET of expected lane IDs
against the SET observed, rather than only detecting a total absence of files). Extracted to
`tools/aggregate_selftest_verdicts.ps1`, exercised via 8 fixture scenarios mimicking
`actions/download-artifact`'s own output layout, no dependency on a real 8-lane matrix run.
Wired into `real` (GATING) so a regression in the aggregation logic itself fails CI on every run.

Scenarios: `healthy` (all 8 lanes present, including one whose record omits the `lane` field
entirely, proving the artifact-directory-name fallback), `lane_failed` (a genuine per-lane failure
still detected), `missing_lane` (7 of 8 present -- the actual gap this closes), `unexpected_lane`,
`duplicate_lane`, `empty_fallback` (proves the lane-set check fires independent of the fallback
result), `malformed_json`, `missing_field` (a parse failure or missing field must count as
`has_failures=true`, not silently pass). Pure PowerShell (no Windows-specific calls), verified
locally before reaching real CI.

```
self.ci.aggregate_selftest_verdicts.healthy, self.ci.aggregate_selftest_verdicts.lane_failed,
self.ci.aggregate_selftest_verdicts.missing_lane, self.ci.aggregate_selftest_verdicts.unexpected_lane,
self.ci.aggregate_selftest_verdicts.duplicate_lane, self.ci.aggregate_selftest_verdicts.empty_fallback,
self.ci.aggregate_selftest_verdicts.malformed_json, self.ci.aggregate_selftest_verdicts.missing_field,
diag.selftest_gate.verdict
```

`diag.selftest_gate.verdict` (inline `batch-check.yml`, `selftest-gate`'s own "Aggregate verdicts"
step) is the companion VISIBILITY row for the AMBIENT gate's real outcome each run -- fires once
per real CI run, recording whether the aggregation found `has_failures=true` against that run's
genuine 8-lane artifacts. Since Item 98 its `pass`/`has_failures` also cover the expected-row check
(`tools/check_expected_rows.py` against `tests/expected_rows/<lane>.txt`): `details.exit_code` is the
aggregator's exit code and `details.expected_rows_exit` the check's (0 = every listed row was written,
1 = a row or a whole lane is missing, 2 = the check could not run, which also fails the gate). The
names of the missing rows are in the step's console output and the `expected-rows.txt` /
`expected-rows.json` files of the `selftest-gate-report-*` artifact, not in this row. Since Item 104 a second check
(`--stage post`, `tests/expected_rows_post/<lane>.txt` against the `post_harness_rows-selftest-*` artifact, the rows of
`run_tests.bat`) is ANDed in the same way: `details.post_rows_exit` has the same three values, and its missing rows are in
`expected-post-rows.txt` / `expected-post-rows.json` next to the first pair.

---

## selfapps-lineending-check NDJSON rows (selfapps_lineending_check.ps1, real/conda-full lanes, GATING)

The line-ending self-check at the top of `run_setup.bat` (before any goto/call) had zero CI
coverage of its failure branches, since a normal checkout always normalizes to CRLF. Three
`HP_TEST_FORCE_*` hooks close this by redirecting `HP_SELF_PATH` at a synthetic sentinel rather
than corrupting the actually-running copy: `HP_TEST_FORCE_NO_POWERSHELL`, `HP_TEST_FORCE_LF_ONLY`,
`HP_TEST_FORCE_PS_CHECK_FAIL`. Gating from first landing -- a cheap, provider-agnostic, pure-batch
preflight check verified directly against a real PowerShell binary.

Extended for `self.preflight.cwd_not_writable` (the writable-CWD preflight right after these three
checks, before `:merge_git_config`'s first write) and `self.preflight.ps_capability_fail` (probes
`Convert.FromBase64String`/`WriteAllBytes`/`ProcessStartInfo` together, since bare PowerShell
presence doesn't prove a locked-down corporate image -- AppLocker, WDAC, Constrained Language Mode
-- allows the operations this bootstrapper actually needs).

```
self.preflight.no_powershell, self.preflight.ps_check_fail, self.preflight.lf_only,
self.preflight.cwd_not_writable, self.preflight.ps_capability_fail
```

---

## selfapps-entrysmoke-no-interpreter NDJSON rows (selfapps_entrysmoke_no_interpreter.ps1, conda-full lane only, GATING)

Covers a genuine, non-cascade, non-bypassed first-attempt total-tier-exhaustion path reaching
`:run_entry_smoke` with a nonexistent `HP_PY` -- see `docs/agent-interconnect.md`'s "Genuine
(non-cascade) conda-create exhaustion" section for the full trace. The fix is a direct guard at
the top of `:run_entry_smoke` (`if not exist "%HP_PY%" set "HP_NO_INTERPRETER=1"`), a backstop at
the actual point of use rather than relying solely on an earlier smoke test. `HP_FORCE_CONDA_ONLY=1`
makes embed/venv/system fallback attempts a no-op, and `HP_TEST_FORCE_CONDA_CREATE_BOTH_FAIL=1`
forces the REAL conda create/retry path to fail both attempts. Asserts the honest "No Python
interpreter is available" message, the absence of the old fabricated "syntax error" message, and
that no PyInstaller build is ever attempted.

Updated for Item 46 Bucket A slice 1: also asserts the old `:conda_create_done`-specific message
is genuinely absent (proving that block is skipped) and the new `:after_env_mode_selection` sink
message appears instead -- this fix relocates the second pause to an already-precedented site, it
does not eliminate it (see CLAUDE.md's Item 46 entry).

`self.nointerp.onestop` (Item 46, README REQ-016.8) is a second bootstrap of the same kind with `HP_CI_LANE` and
`HP_NONINTERACTIVE` removed and standard input `nul`, so every `pause` prints its prompt and returns: the run must explain
that no interpreter is available, end at `[ERROR] Active Python interpreter not resolved.` with nothing after it but the
prompt, show exactly one `Press any key to continue`, and leave state `error` with process exit code 0.

```
self.entrysmoke.no_interpreter_guard
self.nointerp.onestop
```

---

## selfapps-die-emit-fallthrough NDJSON rows (selfapps_die_emit_fallthrough.ps1, mixed lanes, GATING)

Covers Item 46 Bucket A Batches 2/3/4/5 (`docs/plan-die-fatal-remediation.md`'s "Batch Roadmap").
Four scenarios (`DIE_EMIT_SCENARIO`): `missing_python` (Batch 2, `:conda_create_done`'s own
non-cascade "python.exe missing" check), `condarc` (Batch 4, the same subroutine's `.condarc`-
staging failure), `ci_skip_entry` (Batch 5, `:ci_skip_entry`'s own staging failure),
`determine_entry` (Batch 3, the first of `:determine_entry`'s two per-run calls). All four emit
the SAME literal id with `details.scenario` as the discriminator (see
`docs/agent-lessons-learned.md`'s "NDJSON `id` must stay a literal string" entry for why).

New hook `HP_TEST_FORCE_EMIT_FAIL=<VARNAME>` (`:emit_from_base64`) fails one specific embedded-
helper write deterministically, used by `condarc`/`ci_skip_entry`/`determine_entry`;
`missing_python` reuses the existing `HP_TEST_FORCE_CONDA_MISSING_PYTHON` hook without any cascade
env vars set. `ci_skip_entry` also documents a known, unfixed, near-zero-exposure quirk:
`:after_env_skip` writes `state=ok` unconditionally regardless of an earlier `call :die` in the
same run (`HP_CI_SKIP_ENV` is test-infrastructure-only).

Lane: `conda-full` for `missing_python`/`condarc`/`determine_entry` (real conda create needed);
every lane for `ci_skip_entry` (no conda/uv dependency). Gating from first landing --
deterministic and self-contained.

```
self.die_emit_fallthrough
```

---

## selfapps-postflight-runline NDJSON rows (selfapps_postflight_runline.ps1, uv and justme-test lanes, non-gating)

CLAUDE.md Item 69 investigation (no product change): runs a real bootstrap, reads the "run it
yourself" line the post-flight briefing printed out of the console capture, and runs it as printed.
`verbatim` passes when cmd.exe (the line written to a `.cmd` file, so it parses like a pasted
Command Prompt line, not like `cmd /c "<line>"`) runs the app. `variants` is always `pass:true` and
only records, per variant, whether the app ran: quotes dropped, curly quotes, a space in the
interpreter path (junction) quoted and unquoted, and the line in Windows PowerShell with and
without a leading `&`. `interpreterKind` (`uv-venv`/`conda`) says which provider produced the line.
Not wired into `real`/`conda-full`, the only gated lanes.

```
self.postflight.runline.verbatim, self.postflight.runline.variants
```

## selfapps-pipreqs-encoding NDJSON rows (selfapps_pipreqs_encoding.ps1, real lane only, GATING)

Item 63 regression test (`docs/agent-closed-backlog.md`). One real bootstrap (skip hooks, so `main.py` never runs) over a
folder holding the maintainer's real file shape (valid UTF-8, no coding cookie, U+201C and U+201D
in raw-string regexes), an emoji file, a cp1252 file that declares its encoding, a cp1252 file with
no cookie, and an unparseable file. `PYTHONUTF8=0` is set for the sub-bootstrap because Python
3.15 (which the uv-first lanes now provision) defaults to UTF-8 mode and would hide the bug; the
`curly_quote` row's `pyEncoding` detail records what the env's interpreter really reports
(`<utf8_mode> <preferred encoding>`, `0 cp1252` expected); all three rows also require it (`encodingOk`),
so a lane that did not read with cp1252 fails loudly instead of passing without testing the bug. Each row is judged on its own concern:
`curly_quote` (the real file's import lands in `requirements.auto.txt`), `mixed_files` (emoji and
declared-cp1252 imports land, the two unreadable files are each named in a `[WARN]` line of
`~setup.log` AND of the console capture and neither module name becomes a requirement), `never_no_imports` (neither
`~pipreqs.summary.txt` nor `~setup.log` says "no imports found" for a folder that has imports).
Skips with `skip=true, reason=non-windows-host` off Windows. Expected red on the commit that adds
it (pipreqs 0.4.13 reads with the locale encoding and aborts on the first undecodable file) and
green once the pre-check and staged UTF-8 copy land.

```
self.pipreqs.encoding.curly_quote, self.pipreqs.encoding.mixed_files, self.pipreqs.encoding.never_no_imports
```

## selfapps-pipreqs-output NDJSON rows (selfapps_pipreqs_output.ps1, real lane only, GATING)

Item 63 follow-up regression test (PR #478 review; `docs/agent-closed-backlog.md`). Four real
bootstraps (skip hooks). Bootstraps 1 and 2 use a folder with `good.py` (imports colorama), a cp1252
file with no coding cookie (forces the UTF-8 copy scan) and `main.py`; their rows also require
proof that the copy was scanned (the summary says `scanned a UTF-8 copy`, or for a scan that failed
the setup log says `scanning a UTF-8 copy of the project`), so a run that scanned in place cannot
pass without testing anything.
Bootstrap 1 seeds a READ-ONLY old `requirements.auto.txt` listing `six` and a sentinel file in the
fixed temp folder name `%RUNNER_TEMP%\pipreqs_stage` (standing in for another project's scan):
`readonly_replaced` (the file now lists colorama and no longer lists six), `temp_isolated` (the
sentinel survives and the scan leaves no `pipreqs_stage_*` folder of its own behind). Bootstrap 2
holds the old file open from the test process (`FileShare.Read`, so it can be read but neither
deleted nor overwritten): `locked_named` (summary `Phase: failed`, a console `[WARN]` line names
`requirements.auto.txt`, nothing says "no imports found", the bootstrap carries on). Bootstrap 3
(clean UTF-8 folder, so the scan runs in place) holds the old file open the same way and sets
`REQUESTS_CA_BUNDLE` to a file that does not exist, which makes pipreqs crash on its PyPI lookup
in every scan (uv ignores the variable): `locked_crash` (`crashSeen` proves the crash happened, from the traceback in `~pipreqs_direct.log`,
then neither `~dependency_resolved.txt` nor `requirements.txt` lists the old `six`, the summary says
`Phase: failed`, and a console `[WARN]` names `requirements.auto.txt`; `stagingRan`, `commandLogged` and
`popdWarned`: the fallback scan ran (the console shows its command), `~setup.log` keeps that command (the
scan runs in the copy's folder and the log path is relative) and no `popd failed` line was printed, since
`popd` does not reset the errorlevel of the crashed scan). Skips with
`skip=true, reason=non-windows-host` off Windows. Expected red on the commit that adds it (the
copy-back failure was only a log line and the old file was accepted; the temp folder name was
fixed; a delete that failed was not remembered, so a crashed scan promoted the old file) and green
once the scan clears the old output first, fails loudly on a copy-back failure, uses a per-run temp
folder name and treats a surviving old file as untrusted.

Bootstrap 4 (clean UTF-8 folder) holds a `~embed_python\Lib\site-packages` folder, as the embedded Python tier
makes it inside the program folder, with `junk.py` (imports `yaml`) and a package named `colorama`:
`embed_folder` (the scan did not read that folder: the pre-check report names no file of it, `requirements.auto.txt`
lists `colorama`, and neither it nor `requirements.txt` lists `PyYAML`; `precheckRan` proves the report was
written). pipreqs counts every folder and `.py` name it walks as a module of the program, so reading that folder
added the imports of pip's own code and dropped a real import. Expected red on the commit that adds it (the
ignore list did not name the folder) and green once it does.

Bootstrap 5 (clean UTF-8 folder) holds two Python environments under names on no list: `tutorial-env` (a `pyvenv.cfg`,
a package named `colorama` in `site-packages`, and `Scripts\win_tool.py`, which imports `yaml` as pywin32's scripts
import their own) and `envs` (a `conda-meta` folder and `Lib\json_tool.py`, which imports `six`): `named_env`
(`requirements.auto.txt` lists `colorama`, and neither it nor `requirements.txt` lists `PyYAML` or `six`). Red on the
commit that adds it, green with the fix after it.

```
self.pipreqs.output.readonly_replaced, self.pipreqs.output.temp_isolated, self.pipreqs.output.locked_named, self.pipreqs.output.locked_crash, self.pipreqs.output.embed_folder, self.pipreqs.output.named_env
```

## selfapps-entryarg NDJSON rows (selfapps_entryarg.ps1, real lane only, GATING)

CLAUDE.md Item 67 regression test (`docs/plan-field-report-2026-10.md`; README REQ-002, REQ-026). One
real bootstrap builds a two-file app (`main.py` and `entry.py`, both exit 2 when they receive any
argument), then five quick runs drive the cached-EXE path with bad first arguments. Every run's
checks read only that run's output: the console capture, and the bytes the run appended to
`~setup.log` (which is not rotated per run). `noext` (run 1, `run_setup.bat entry`: `entry.py` is
chosen over `main.py`, the `.py` is appended and logged), `csv` (run 2, an existing `data.csv`:
non-zero exit, `Usage: run_setup.bat your_script.py` on the console, status `error`, EXE byte-for-byte
and timestamp unchanged, no `Fast path` or `discarding cached EXE` line), `missing` (run 3, `arg1
arg2`, the 2026-08-31 command: same checks, and the good EXE is never run with the wrong arguments or
discarded), `wildcard` (run 4, `*`: a wildcard matches every file so it must be rejected, same checks),
`directory` (a folder named `folder.py` exists for two runs: `folder.py` and `folder` must each be rejected with the usage line, status `error`, EXE untouched, because `if exist` is true for a folder), `stops_release_lock` (run 5 is a file from another folder, the REQ-011 stop; run 6 is `entry` again
and must see no REQ-024 lock message and reuse the EXE). Skips with `skip=true,
reason=non-windows-host` off Windows. Expected red on the commit that adds it (the old code takes a
missing first argument as no argument and an existing non-Python file as the entry, launches the
cached EXE with the wrong arguments, and leaves the lock behind after the REQ-011 stop) and green once
the first argument is validated before the fast path and every early stop releases the lock.

Runs 7 to 12 (the open question of PR #559, item 1, answered B on 2026-12-21: the named file decides
which program a cached EXE may stand for, README REQ-002.3): `noarg_reuses` (run 7, no argument after the
`entry` build: `Fast path: reusing`, EXE untouched, entry.py's output), `other_entry_rebuilds` (run 8,
`main`: no reuse, the line `Fast path: not reusing ... because it was built from entry.py, not main.py;
it will be rebuilt.` once, a new EXE, main.py's output), `same_entry_reuses` (runs 9 and 10, `main` and
then no argument: both reuse the EXE run 8 built), `no_record_rebuilds_once` (`~fast_check.entry.txt`
deleted, as after an older run_setup.bat: run 11 `main` rebuilds with the line naming `a file this
run_setup.bat has no record of` and writes the record again, run 12 `main` reuses). Expected red on the
commit that adds them (the old fast path never reads the argument, so runs 8 and 11 reuse the EXE).

```
self.entryarg.noext, self.entryarg.csv, self.entryarg.missing, self.entryarg.wildcard, self.entryarg.directory, self.entryarg.stops_release_lock
self.entryarg.noarg_reuses, self.entryarg.other_entry_rebuilds, self.entryarg.same_entry_reuses, self.entryarg.no_record_rebuilds_once
```

## selfapps-conda-transient NDJSON rows (selfapps_conda_transient.ps1, real and justme-test lanes, GATING)

Item 93 regression test (README REQ-005.2, REQ-022.1 to .3). No Miniconda and no network: the bulk-install subroutine
and the create flow's transient check are cut out of `run_setup.bat`, wrapped in a driver batch file and run by cmd.exe
against a stub `conda.bat` that prints a chosen text and counts its calls. `control` (the `CondaHTTPError` wording is
retried at both sites: bulk makes two stub calls and returns 0, create makes the one retry call and ends done; proves the
harness), `bulk` and `create` (the same sites on the 502 text conda printed in run 41074512594, `requests.exceptions.
HTTPError: 502 Server Error: Bad Gateway for url: ...msgpack.zst`), `bounded` (a 502 that stays: exactly two bulk calls
and one create retry, then the `retry after transient failure also failed` line and the failure), `nonretry` (a solver
answer and the client-error form `404 Client Error` are run once, no retry line). Skips with `skip=true,
reason=non-windows-host` off Windows. Expected red on the commit that adds it for `bulk`, `create` and `bounded` (the
detection does not know the phrase `Server Error`), green for `control` and `nonretry` throughout.

```
self.conda.retry5xx.control, self.conda.retry5xx.bulk, self.conda.retry5xx.create,
self.conda.retry5xx.bounded, self.conda.retry5xx.nonretry
```

## selfapps-net-resilience NDJSON rows (selfapps_net_resilience.ps1, real lane only, GATING)

Item 112 (README REQ-013.1, .3, .10, .11, .13, .14, .15, .17, .18). No provider and no outside network: five blocks of `run_setup.bat`
(`:download_get_pip`, `:download_miniconda_exe`, the embedded Python download and extraction, the folder replacement of the
embed tier, `:check_net_after_dl_fail`) are cut out, wrapped in a driver batch file and run by cmd.exe. Downloads go to a local
`HttpListener` server that answers from a plan per URL and per client (the User-Agent tells `curl` from Windows PowerShell), so
`curl` and `Invoke-WebRequest` are the real programs and the server's request log, in order, is the evidence. The reachability
probe and the pause between swap attempts call `ping.exe` and `curl.exe` by bare name, and cmd.exe searches the current folder
first, so a small compiled stub (`csc`) in the scenario folder answers from a plan and counts its calls. `getpip.retry`,
`miniconda.retry`, `embed.retry` (three 503 answers, then the fourth request delivers: curl's `--retry 3`; the other method is not
tried), `getpip.powershell`, `miniconda.powershell`, `embed.powershell` (curl gets a 404, so no retry, and Windows PowerShell
fetches the same URL and delivers; no connectivity check, no secondary URL), `getpip.fallback` (curl four requests and PowerShell
one on the primary URL, then curl on the secondary), `miniconda.checkorder` (request order `curl p1, ps p1, curl checkpoint,
curl p2`: the check runs between the primary URL's failure and the secondary URL), `getpip.offline` and `miniconda.offline` (offline
mode: zero requests and the skip line), `embed.checksum` (a zip with the wrong checksum, then the right one: two requests and the
retry line), `embed.extractfail` (a body that passes the checksum and is no zip: two requests, not three, the final line, the tier
fails), `check.repeat` (ICMP fails once then answers; both probes fail once then the HTTPS one answers; both fail twice and the
answer is offline: the stub counts two and two), `swap.retry` (the old folder holds a file open with `FileShare.Read`; released
after the first pause the second attempt delivers; never released, three attempts and two pauses, then the failure line). The uv
half of REQ-013.1 is pinned as text in `tests/test_net_resilience.py` (uv's URL cannot be redirected). Skips with `skip=true,
reason=non-windows-host` off Windows. Each row's details carry the request sequence, the counts, the driver's log lines and the
driver's exit state.

```
self.netres.getpip.retry, self.netres.getpip.powershell, self.netres.getpip.fallback, self.netres.getpip.offline,
self.netres.miniconda.retry, self.netres.miniconda.powershell, self.netres.miniconda.checkorder, self.netres.miniconda.offline,
self.netres.embed.retry, self.netres.embed.powershell, self.netres.embed.checksum, self.netres.embed.extractfail,
self.netres.check.repeat, self.netres.swap.retry,
self.netres.offline.uv, self.netres.offline.conda, self.netres.shipped.tools,
self.netres.uv.acquire, self.netres.uv.unpackfail, self.netres.uv.partial, self.netres.uv.survivor
```

Item 127 (README REQ-009.22 and .23) added two rows to the same script, with one more cut (the uv acquisition block, as for the Item 116
rows, with a stub `uv.exe`-sized program zipped by the script into a local archive): `uv.acquire` (the archive downloads in full, one curl
request, and `~uv_bin\uv.exe` exists afterwards with the run's `HP_UV_EXE` pointing at it, no fallback reason) and `uv.unpackfail` (the
body is a file of the right size that is no archive: the setup log holds a `uv: unpack failed: <reason>` line, the failure lines and the
listing of `~uv_bin`, `UV_FALLBACK_REASON` is `acquire_failed` and no `uv.exe` exists).

Item 128 (README REQ-009.24) added `uv.partial` on the same cut: the good archive is served while `~uv_bin\uvx.exe` exists and is held open
(read access, shared for reading only), so the unpack writes `uv.exe`, the first entry, and then cannot replace the second. The first run
must report the reason line, log `UV_FALLBACK reason=acquire_failed`, set no uv path, leave no `uv.exe` and no `acquired` line (the held
`uvx.exe` stays with the four bytes the scenario wrote); the second run in the same folder, lock released and the same archive,
must unpack all three files in full with one more request, which shows the first failure came from the lock. `details.firstRun` and
`details.secondRun` hold both runs.

Item 128 follow-up (README REQ-009.25) added `uv.survivor`, three runs in one folder (`details.firstRun`, `.secondRun`, `.thirdRun`, and a
flag for each of the three verdicts). The first run fails the unpack the way `uv.partial` does. Between the runs the script copies the stub
into `~uv_bin\uv.exe`, standing for a `uv.exe` that a failed deletion left (a lock cannot make that happen: the unpack writes `uv.exe` itself,
so nothing can hold it before the cleanup looks for it). The second run, lock released, must log that an earlier unpack did not finish, must
not log `cached binary found`, must not have started the survivor (the stub records every start in `~uv_bin\uv.calls`, which must not exist),
must make one request and leave all three files with the stub's length and an `acquired` line. The third run must take the unpacked `uv.exe`
as the cached binary (the line, one start for `uv --version`, no request, no warning), so the refusal of the second run is not permanent.

## selfapps-venv-probe NDJSON rows (selfapps_venv_probe.ps1, real lane only, GATING)

Item 113 (README REQ-023.1, .2, .3). No provider, no Python and no network: the block `:try_venv_fallback` of `run_setup.bat`
is cut out, wrapped in a driver batch file and run by cmd.exe. The "system Python" is a small compiled stub (`csc`) copied as
`python.exe` into the scenario folder: `-m venv .\.venv` builds `.venv\Scripts\python.exe` as a copy of the stub, and any other
call exits with the code the scenario chose (`VP_PROBE_EXIT`, negative values included). Every call is written to one ledger
with the full path of the program that ran, and the driver's `:log` writes into the same ledger, so the order of creation, probe
and the lines that select the venv is read from one file. `command` (healthy venv: created once, the interpreter inside it run
exactly once with `-c import sys`, before the "ready" and "selected" lines; the tier returns 0 and `HP_PY` and `HP_ENV_MODE` name
the venv), `nofile` (the creation leaves no interpreter file: the probe is not run, the missing-interpreter warning is logged, the
tier returns 1), `declines` (the probe exits 1, 2 or 255: the canary warning, no "ready" or "selected" line, the tier returns 1,
`HP_PY` cleared, `HP_ENV_MODE` unset), `crash` (the same for the exit codes of a crash that cmd.exe reports as negative: -1,
-1073741515 for a DLL that cannot be loaded and -1073741819 for an access violation; `if errorlevel 1` is false for them). The
script's judging is a set of pure functions that `tests/test_venv_probe.py` runs through a real pwsh on synthetic ledgers. Skips
with `skip=true, reason=non-windows-host` off Windows. Each row's details carry the ledger and the facts read from it. The
existing `self.venv.canary_fail` and `self.venv.fallback` rows (`selfapps_ux_hardening.ps1`) show the same tier inside a real
bootstrap; these rows run the real probe line, which that row's hook jumps past.

```
self.venvprobe.command, self.venvprobe.nofile, self.venvprobe.declines, self.venvprobe.crash
```

## selfapps-honest-wording NDJSON rows (selfapps_honest_wording.ps1, real lane only, GATING)

CLAUDE.md Item 68 regression test (`docs/plan-field-report-2026-10.md`; README REQ-005, REQ-005.5, REQ-007).
One tiny standard-library app, three real runs in one folder; each run's checks read only the bytes
that run appended to `~setup.log` plus its console capture. `dep_source_warn_shown` (run 1, no
`requirements.txt`, pipreqs on: the console carries `Dependencies were auto-detected via pipreqs` and
`~dependency_source.txt` reads `dependency_source=pipreqs`; before the fix the warning's gate tested a
variable that is initialized to `unknown`, so neither happened), `rebuild_notice` (runs 2 and 3 edit
`main.py`, so the cached EXE is stale and is rebuilt: the log must say `Fast path: not reusing`, the
EXE must really change and print the new output, and run 1, with no EXE yet, must not print the line),
`diff_placeholder` (run 2 has neither requirements file, run 3 has `requirements.txt` only, pipreqs
skipped in both: `~pipreqs.diff.txt` names the missing file instead of "requirements files not both
present"). Skips with `skip=true, reason=non-windows-host` off Windows. Expected red on the commit
that adds it. The other Item 68 fixes are covered elsewhere: `self.failfast.probe.seconds` (the probe
line states its window in seconds, in `selfapps_failfast_probe.ps1`), `batch.wording.nuitka_duration`
(static, `tests/harness.ps1`: the Nuitka fallback and optimized-build messages say the build can take a
long time and point at `~setup.log`), `batch.wording.optbuild_rerun` (static: the optimized-build prompt
says, in an echo line before the question, that accepting starts the program once more for up to 30
seconds; README REQ-018.2), `batch.optbuild.noninteractive_default` (static: under `HP_CI_LANE`
and `HP_NONINTERACTIVE` the answer resolves to no without reaching `set /p`; the prompt text is
still echoed by design, see the CI-safe gate pattern, but nothing is asked or run) and
`batch.wording.interpreter_prompt_note` (static: both panels that print the interpreter run command add
that a bare interpreter opens a Python prompt and that pip is run as `-m pip`). The decline scenario of
`selfapps_optimized_build.ps1` also counts launches: a fixture that appends to `~launches.txt` on every
start must have been started exactly once when the offer is declined.

```
self.wording.dep_source_warn_shown, self.wording.rebuild_notice, self.wording.diff_placeholder
```

## selfapps-warnfix-noise NDJSON rows (selfapps_warnfix_noise.ps1, real and conda-full lanes, GATING)

CLAUDE.md Item 64 (slice 1) regression test, README REQ-005.9. One real bootstrap (no skip hooks) of
a program with no third-party imports whose PyInstaller warn file still lists noise: `from
multiprocessing import Pool, freeze_support` gives `missing module named multiprocessing.Pool`,
`import pkgutil` gives PyInstaller's own `pyimod02_importers`, `import platform` gives `java` and
`vms_lib`. `self.warnfix.noise.stdlib` first proves its precondition (`warnHasMultiprocessing` and
`warnHasPyimod`: the copied `~warnfile.txt` really lists them, so a PyInstaller that stops printing
them cannot make the row pass vacuously), then requires no `Attempting to install:` line at all
(`attempted` lists every name tried), no `Repair failed:` line, no `[REPAIR] missing modules
detected` block, no `REQ-009: cascade candidate detected`, and an EXE that was built and ran
(`exeExit` 0, token file written). Skips with `skip=true, reason=non-windows-host` off Windows.
Expected red on the commit that adds it (`tools/parse_warn.py` forwards every top-level name to
warnfix, so multiprocessing, pyimod02_importers, java and vms_lib are all tried and the failed
repair raises the cascade prompt) and green once stdlib, PyInstaller-internal and other-interpreter
names are filtered.

```
self.warnfix.noise.stdlib
```

## selfapps-warnfix-library NDJSON rows (selfapps_warnfix_library.ps1, real lane only, GATING)

CLAUDE.md Item 64 slice 2 regression test, README REQ-005.9. One real bootstrap (no skip hooks) of a
program whose only third-party import is pandas, with no `requirements.txt`. PyInstaller's pandas hook
pulls the whole package in, so the warn file lists dozens of modules that pandas imports lazily or
under a guard (pyarrow, numba, numexpr, sqlalchemy, tables, matplotlib, scipy, the Excel readers,
qtpy and PyQt4 for the clipboard...). `self.warnfix.noise.library` first proves its precondition
(`warnHasPandasImports`: the copied `~warnfile.txt` really has `missing module named ... imported by
...pandas.` lines, so a PyInstaller that stops printing them cannot make the row pass vacuously;
`pandasWarnLineCount` is the number of such lines), then requires no `Attempting to install:` line at
all (`attempted` lists every name tried), no `Repair failed:` line, no `[REPAIR] missing modules
detected` block, no `REQ-009: cascade candidate detected`, and an EXE that was built and ran
(`exeExit` 0, token file written). Skips with `skip=true, reason=non-windows-host` off Windows.
Real lane only on purpose: the filter in `tools/parse_warn.py` is provider-independent, the stdlib row
above already covers both repair-install paths, and a pandas build under conda-forge would lengthen
the slowest lane. Expected red on the commit that adds it (the parser sends every name that no
`SKIP`/stdlib rule catches, library backends included, to warnfix) and green once a missing module
counts only when the user's own code imports it.

```
self.warnfix.noise.library
```

## selfapps-realapp-pandas-excel NDJSON rows (selfapps_realapp_pandas_excel.ps1, real lane only, GATING)

CLAUDE.md Item 75 (a) and (b). One folder, three bootstraps, no skip hook, so the whole default path runs (pipreqs
scan, pandas heuristics, autopep723 merge, uv install, PEP 723 write-back, PyInstaller build, EXE verification). The
app is `main.py` plus a sibling module and a sibling package whose names no PyPI project uses (`pvw_realapp_sheetio`,
`pvw_realapp_report`); it writes an `.xlsx` next to the EXE, reads it back with pandas and writes
`~realapp_token.txt` (`realapp-ok total=32 rows=3`). No `requirements.txt`, `pyproject.toml` or PEP 723 header exists
at the start. Run 1 is the first run, run 2 changes nothing (the token file is deleted first, so a pass proves the EXE
ran again), run 3 appends `termcolor` to `requirements.txt`. Every row records its sub-checks by name in `details`, so
a red row says which one failed. `.first_run`: exit 0, status `ok`, EXE built, the verification run exited 0 (the last
`Entry smoke exit=`), token text exact, `.xlsx` in `dist\`. `.deps_discovered`: pandas, openpyxl and xlsxwriter in
`~dependency_installed.txt`, `[HEURISTIC] pandas->openpyxl` logged, recorded source `pipreqs`, no `[REPAIR] missing
modules detected` block and no `Attempting to install:` line (discovery was complete). `.local_modules`: precondition
that autopep723 ran (`~requirements.autopep.txt` exists), listed both local names (`autopepReportedLocal`) and its merge
logged `skipped local:` (`skippedLocalLogged`), so a run where the filter never fired cannot pass; then neither local name in
`requirements.txt` nor in the installed set and no `uv pip install -r requirements.txt failed` line (one unresolvable
name fails the whole atomic install). `.fastpath_rerun`:
`Fast path: reusing` logged, no `Fast path: not reusing`, same EXE timestamp, token rewritten, no `UV_USED=1` (no
reinstall) and no pipreqs command. `.edit_rerun`: `Fast path: not reusing` logged, EXE newer than after run 2, token
rewritten, the run recorded a source, and `termcolor` is installed, still in `requirements.txt` and written into the PEP 723
header run 1 left in `main.py`. Skips with
`skip=true, reason=non-windows-host` off Windows. Real lane only on purpose: it needs PyPI like every real-lane
scenario and adds two pandas builds, so conda-full (slowest lane) is not given it.

```
self.realapp.first_run
self.realapp.deps_discovered
self.realapp.local_modules
self.realapp.fastpath_rerun
self.realapp.edit_rerun
```

## selfapps-old-python NDJSON rows (selfapps_old_python.ps1, real lane, one row in justme-test, GATING)

README REQ-004.13, REQ-018.53 to REQ-018.58, REQ-021.15 and REQ-021.16. Small programs that need another Python than the run
gives them, one or two real bootstraps each. `details.problems` lists what was missing on the console or in `~run.out.txt`.
`self.oldpy.followed` and `self.oldpy.followed.conda` bootstrap the folder a second time after `runtime.txt` was changed as the hint
says, so they fail when the advice does not work. `self.removed.module` needs `imghdr` and `chunk` from `standard-imghdr` and
`standard-chunk` (the PyPI package `chunk` is something else). The `self.oldpy.switch*` rows (README REQ-018.59 to REQ-018.65,
REQ-021.17) answer the question that follows the hint through `HP_TEST_PYSWITCH_ANSWER`: A (`self.oldpy.switch`, `.conda`) is one start
that ends with the program on the other Python, S (`.file`), N and a run without answers (`.declined`), and no question (`.once`). `self.oldpy.no_build`
(README REQ-018.80, .81) is the same start for pygame on Python 3.14, which has no ready-made build there, and a second program that only prints
that it needs pygame and gets the same question (answer S); it skips itself with
`reason=package-has-a-build` once PyPI has one. Skips with `skip=true, reason=non-windows-host` off Windows.

```
self.oldpy.python2
self.oldpy.too_old
self.oldpy.hint
self.oldpy.followed
self.oldpy.newer
self.oldpy.python2_name
self.removed.module
self.oldpy.followed.conda
self.oldpy.switch
self.oldpy.switch.file
self.oldpy.switch.declined
self.oldpy.switch.once
self.oldpy.switch.conda
self.oldpy.no_build
```

## selfapps-runtime-modnotfound NDJSON rows (selfapps_runtime_modnotfound.ps1, real lane only, GATING)

CLAUDE.md Item 65 slice 1 regression test, README REQ-018. One real bootstrap of a fixture that
stands in for a GUI callback: it catches the `ImportError` for `xlsxwriter` itself (module name joined
at run time, no `requirements.txt`, so nothing installs it), prints the traceback to stderr and exits 0.
`self.runtime.modnotfound` first proves its precondition (`symptomReproduced`: `Entry smoke exit=0`
in `~setup.log` AND `ModuleNotFoundError: No module named 'xlsxwriter'` in `~run.err.txt`), then
requires a console `[WARN]` line that names `xlsxwriter` as not installed (`consoleLine`,
`namedModules` must list only that module), the bootstrapper's own `self.runtime.module_missing` row in
the private `HP_NDJSON` file the test points the run at (`rowIds`, `rowModules`), and
`~bootstrap.status.json` state `ok`. Skips with `skip=true, reason=non-windows-host` off Windows.
Real lane only on purpose: the scan is provider-independent and the fixture needs no third-party
package. Expected red on the commit that adds it (nothing reads the stderr of a run that exits 0) and
green once the scan exists.

A second scenario in the same script (`self.runtime.modnotfound.pyproject`, CodeRabbit finding on PR #487)
bootstraps the same fixture with a `pyproject.toml` that lists one dependency, so `DEP_SOURCE=pyproject`.
Setup copies those dependencies over `requirements.txt` on every run, so advice to edit `requirements.txt`
would be lost on the next run. The row proves its precondition (`DEP_SOURCE=pyproject` in `~setup.log`, run
exits 0, traceback in `~run.err.txt`) and requires both advice lines (the second `[WARN]` line and the closing
reminder, `adviceLines`) to name `pyproject.toml` and neither to name `requirements.txt`. The first row now
requires exactly one report per module (console and row), not at least one. Expected red on the commit that
adds the pyproject scenario and green once the advice names the active source.

Two more rows of the same script (Item 124, README REQ-018.13) show the halves of "what the scan does not report".
`self.runtime.scan.skipped` bootstraps one program that prints tracebacks to stderr for three names and exits 0: a
package nobody installed (`xlsxwriter`), a standard library module Windows does not have (`fcntl`) and a module file
next to the script (`rtmsibling.py`, which the frozen EXE cannot import because the folder is not on its path); the
names are joined at run time. The program imports each name for real and also raises the classic sentence for the
standard library name by hand (`ModuleNotFoundError: No module named 'fcntl'`), because Python 3.15 in a frozen EXE
words the real failure `Standard library module 'fcntl' was not found`, which the scan never reads (run
`45973055196`, the first run of this row, was red for exactly that: the precondition did not find the classic line).
The pure judge `Get-ScanSkipProblems` requires the precondition (a `ModuleNotFoundError: No module named` line for each
of the three names in `~run.err.txt`), the console `[WARN]` line for `xlsxwriter` exactly once and for nothing else, the
closing reminder to list only `xlsxwriter` and the `self.runtime.module_missing` rows to name only it (`problems`,
`namedModules`, `listedModules`, `rowModules`, and `stdlibLines`, the classic lines the stderr held for `fcntl`).
Naming `xlsxwriter` is also what proves the scan ran, so a scan that was switched off cannot pass. `self.runtime.scan.fastpath` bootstraps the same folder a second time with
`HP_TEST_FORCE_INTERACTIVE_PROBE=1`, which makes the cached-EXE fast path launch the EXE through the probe, so the
program's traceback reaches the console live (the plain fast path redirects it to files). `Get-FastPathScanProblems`
requires the precondition (exactly one `Launching your program now via the cached standalone EXE` line, no
`discarding cached EXE and rebuilding`, the `xlsxwriter` traceback on the console after the launch line) and then no
`[WARN]` that names a module, no closing reminder and no row: no interpreter exists yet on that path
(`HP_PY` is cleared at the top of the file), so `:scan_runtime_missing_module` returns at once.
`tests/test_scan_skip_rows.py` runs both judges through a real pwsh on consoles built from the batch file's own
echo lines, one red case per comparison. Both rows skip with `skip=true, reason=non-windows-host` off Windows.

```
self.runtime.modnotfound
self.runtime.modnotfound.pyproject
self.runtime.scan.skipped
self.runtime.scan.fastpath
```

## selfapps-runtime-install NDJSON rows (selfapps_runtime_install.ps1, real lane only, GATING)

CLAUDE.md Item 65 slice 2 regression test, README REQ-018 (Item 91 changed the last two rows and split the wording check out into a fifth). The same fixture as
above, bootstrapped four times with `HP_TEST_RTM_ANSWER` set (the last two get a second bootstrap of the same folder
with the EXE folder deleted and the answer N); a fifth bootstrap with a program of its own is `self.runtime.install.submodules`
(Item 124), described after the others. `self.runtime.install.accept` (answer Y) requires the first run's report, the
echoed prompt, `Runtime install: installed xlsxwriter`, `xlsxwriter` importable from `.uv_env`, a
`xlsxwriter` line in `requirements.txt`, `[REPAIR] rebuild complete after runtime install`, a second
`Entry smoke exit=` line, a clean check run (`~run.err.txt` without `No module named`, `~run.out.txt` with
`runtime app ok`, which only happens when the rebuild passed `--hidden-import`), the bootstrapper's
`self.runtime.install` row with state `verified`, site `exe`, packages `xlsxwriter`, and status `ok`.
`self.runtime.install.decline` (answer N) requires the report and prompt, `Runtime install: declined`,
no `xlsxwriter` in the environment or in `requirements.txt`, exactly one `Entry smoke exit=` line, the
end-of-run reminder still printed, row state `declined`, and status `ok`.
`self.runtime.install.pyproject` (answer Y, a `pyproject.toml` with `dependencies = ["six"]`, README REQ-018.18)
requires `DEP_SOURCE=pyproject`, a prompt that says the package is added to `requirements.txt` (and not `but does not
edit`), the install, `Runtime install: added xlsxwriter to requirements.txt.`, `xlsxwriter` and `six` in
`requirements.txt`, `pyproject.toml` byte-identical afterwards, a verified clean check run and row `depSource`
`pyproject`; then the second bootstrap must exit 0 with status `ok`, read the dependency lists again (a
`DEP_SOURCE=` line in the bytes it appended to `~setup.log`), keep the `xlsxwriter` line, say no `Removed
xlsxwriter`, not ask the install question again and leave `pyproject.toml` byte-identical. Since Item 89 the merge keeps a list's change, which is
why the line lasts; before it requirements.txt was overwritten from pyproject on every run and the offer edited
nothing (CodeRabbit, PR #487). `self.runtime.install.pep723` is the same with a PEP 723 header (`six`) in
`app.py` as the source: `DEP_SOURCE=pep723`, the line in `requirements.txt`, the header still a header
(`# /// script` fence and `six`) after both runs; `secondHeaderHasPackage` records, without asserting, whether
the header received the package on the second run. The second-run program output is NOT asserted: a computed
import is missing again in any later rebuild (no `--hidden-import` flag is kept across runs). The second runs append to the first
run's `~install_<name>_bootstrap.log` and `~sub.ndjson`, the names the `test-logs` upload already lists (a new name would not
be uploaded). `self.runtime.install.wording` (README REQ-018.37) is one verdict over the accept, pyproject and pep723 runs: the
echoed prompt says `adds them to this program's own environment and to requirements.txt`, never `but does not edit`, and the
setup log has `Runtime install: added xlsxwriter to requirements.txt.`; each run's three values are in `details`.
`self.runtime.install.risk` (the risk half of README REQ-018.2, tagged with the goal only; the REQ-018.2 consent rows are `self.repair.*`, Item 97; Item 94a) is a second verdict over the accept and decline consoles: the prompt block
(from `Your program asked for packages that are not installed:` to the `Runtime install: accepted|declined` line) exists in both and
says `running it twice could cause harm`, because a yes also starts the program once more to check; the block text is in `details`.
`self.runtime.install.submodules` (Item 124, README REQ-018.19) is a fifth bootstrap with its own program and a control build: a
program that loads `pytz` and `pytz.reference` by names it joins at run time (so no static scan or earlier build sees either), answered
yes. The runtime scan reports only a TOP-LEVEL name that is not installed (`tools/runtime_module_scan.py`), so a submodule that is
missing from the rebuilt EXE of an installed package is invisible to it and the install row says `verified` either way; the only
evidence is the check run itself. The row requires the first run's report of `pytz`, the install and the rebuild lines, the package in
the program's own environment, the install row `verified` with status `ok`, and a check run that prints `loaded pytz`, `loaded
pytz.reference` and `submodule app done` with no `No module named` on its error output. The second half is a control: the script builds
the same program once by hand with `--hidden-import=pytz` alone (the first half of what `:rti_rebuild` passes) into `~control\`, and
that EXE must load `pytz`, must NOT load `pytz.reference` and must report it missing. With PyInstaller 6.22.3 and
pyinstaller-hooks-contrib 2026.10 the control does lack the submodule and a rebuild with `--collect-submodules=pytz` has it, so the row can
fail only when the second flag is dropped; if a later PyInstaller starts bringing the submodule with the first flag alone, the control row
goes red with the sentence that says so, and the fixture needs another package (the scenario proves its own premise instead of passing
vacuously). `tests/test_submodule_row.py` runs the judge (`Get-SubmoduleProblems`) through a real pwsh, one red case per comparison.
All seven skip with `skip=true, reason=non-windows-host` off Windows. Expected red for `pyproject` and `pep723` on the commit that adds
this wording (the offer edits no file for these sources) and green once `:runtime_install_offer` always edits
`requirements.txt`; `risk` is red on the commit that adds it (the prompt says only that the program runs again) and green once the
prompt names the risk.

```
self.runtime.install.accept
self.runtime.install.decline
self.runtime.install.pyproject
self.runtime.install.pep723
self.runtime.install.wording
self.runtime.install.risk
self.runtime.install.submodules
```

## selfapps-runtime-install-edges NDJSON rows (selfapps_runtime_install_edges.ps1, contract-uv lane only, GATING)

Item 99, README REQ-018.14, REQ-018.16, REQ-018.20, REQ-018.21 and REQ-018.22: the edges of the consented install of a
package a program asked for at run time (the main road, a yes that installs and a no that changes nothing, is
`selfapps_runtime_install.ps1` above). Two kinds of scenario. **Gate rows** cut the real `:runtime_install_offer` block out of
`run_setup.bat` (up to `:rti_install_one`), wrap it in a driver batch file with stubs for what it calls (`:log`, `:rti_row`,
`:emit_from_base64`, which copies the real helper `tools/runtime_module_scan.py`, and the console `choice` line, which is
recorded and answered with errorlevel 2, a no) and run it with `cmd.exe` and closed standard input, one scenario per decision;
`tests/test_edge_rows.py` pins what the cut needs (labels, calls, variable reads). **Run rows** are three real default
bootstraps of a program that catches its own `ImportError`, prints the traceback and exits 0 (module names joined at run time, so
no static scan installs them first), answered yes through `HP_TEST_RTM_ANSWER`.
`self.runtime.install.once` (REQ-018.14): in one bootstrap the question is printed once for two calls (sites `exe` and
`interpreter`), the console branch asks through a `choice` line bounded by `/T 30` that defaults to `N`, a real yes run prints the
question before the first `Runtime install: installing` line and nothing is changed before the answer.
`self.runtime.install.notoffered` (REQ-018.16): a system Python, no provider and an EXE built by the fallback build system are
not asked, the log says `Runtime install: not offered`, the state is `not_offered`; a control run with a uv provider IS asked, so a
driver that never offers cannot pass. `self.runtime.install.listing` (REQ-018.22): the prompt lists every package, `cv2` as
`opencv-python`, `PIL` as `pillow`, any other module under its own name. `self.runtime.install.stillmissing` (REQ-018.20): one name
installs and one cannot (a trailing underscore, which uv refuses before it asks an index), so the check run still names a module
and the log says it still reports a missing module, not `verified`. `self.runtime.install.failed` (REQ-018.21): the only package
cannot be installed, so nothing is added to `requirements.txt`, no rebuild and no check run follow. `self.runtime.install.rebuildfailed`
(REQ-018.21): the package installs and `HP_TEST_FORCE_RTI_REBUILD_FAIL` gives the rebuild an option PyInstaller refuses, so the
log reports the failed rebuild and the check run does not start. None of the three run rows starts a provider cascade; the
bootstrap's status after a failed rebuild is recorded, not asserted. The driver rows skip with `skip=true` off Windows.

```
self.runtime.install.once
self.runtime.install.notoffered
self.runtime.install.listing
self.runtime.install.stillmissing
self.runtime.install.failed
self.runtime.install.rebuildfailed
```

## selfapps-choice-cancel NDJSON rows (selfapps_choice_cancel.ps1, contract-uv lane only, GATING)

Item 105, README REQ-005.10, REQ-008.11, REQ-018.15 and REQ-018.2: only an explicit yes accepts a timed question. `choice.exe`
leaves errorlevel 1 for the first key it lists (Y), 2 for the second (N, and what the 30 second default gives), 0 for Ctrl+C or
Ctrl+Break and 255 for an error, and cmd.exe then asks "Terminate batch job (Y/N)?"; a person who answers N lets the batch go on
with errorlevel 0. `if errorlevel 2` is true for 2 and above, so it catches 255 and not 0, and three timed gates sent errorlevel 2
to the decline and every smaller number to the yes. One row per question; each cuts the real block out of `run_setup.bat`
(`:cascade_consent_gate` up to `:visa_subfolder_gate`, `:visa_subfolder_gate` up to `:dll_bundle_recover`, `:runtime_install_offer`
up to `:rti_install_one`, `:hidden_import_consent` up to `:run_exe_smokerun`), wraps it in a driver batch file with stubs for what it
calls, replaces the one console read (the line that starts with `choice`) by a stub that records its arguments and answers with the
errorlevel of the scenario, and runs it with `cmd.exe` and closed standard input once per answer: yes (1), no (2), Ctrl+C (0) and an
error (255), sixteen runs in all. A gate passes when only yes accepts and the other three decline, each decision logged exactly
once, the question printed once and read once with `/C YN`, `/T 30` and `/D N`, and no step beyond the question (the stubs of the
install, the rebuild and the check runs record a `REACHED` line, which is a problem). The yes run gives the others their meaning: it
shows the stub reaches the question and the block accepts, so a Ctrl+C run cannot pass because nothing was asked. A gate that sends
only errorlevel 2 to its decline fails its row: it needs the second line `if not errorlevel 1`, which `:hidden_import_consent` has
had since Item 97, and `self.consent.cancel.repair` is that control (it passes whatever the other three gates do).
`tests/test_choice_cancel.py` pins what the cut needs from `run_setup.bat` (labels once and in order, calls, variable reads, one
console read per block, the heading and decision lines) and runs the judging functions through real `pwsh` on synthetic runs. The
rows skip with `skip=true` off Windows. The `install` row needs a python on the runner for the helper that lists the packages.

```
self.consent.cancel.cascade
self.consent.cancel.visa
self.consent.cancel.install
self.consent.cancel.repair
```

## selfapps-typed-keys NDJSON rows (selfapps_typed_keys.ps1, contract-uv lane only, GATING)

README REQ-018.42, REQ-018.44 to REQ-018.48 and REQ-018.52: a key pressed while the program ran cannot answer a question that follows the
run. The script cuts `:run_postexec_checkpoint`, `:last_chance_offer`, `:offer_optimized_build`, `:runtime_install_offer` and
`:hidden_import_consent` out of `run_setup.bat`, runs each under cmd.exe in a hidden
console of its own and types into that console's input buffer (`WriteConsoleInputW`, which is what a keyboard does): a stray
answer from inside the driver before the question, and the real answer from outside once the question has waited six seconds.
A question row passes when the stray keys did not answer it, the later answer did, and a second run with standard input
redirected from a file took the answer in the file (the flush reads nothing there). `self.typedkeys.control` types into two bare
`set /p` lines with no flush, the first of which must take the stray keys; when it is red, every question row is red, so none can
pass because nothing was ever typed. `tests/test_typed_keys.py` pins the flush lines, what the cut needs and the judging function.
The rows skip with `skip=true` off Windows.

```
self.typedkeys.control
self.typedkeys.checkpoint
self.typedkeys.window
self.typedkeys.conda
self.typedkeys.lastchance
self.typedkeys.optbuild
self.typedkeys.runtimeinstall
self.typedkeys.repair
```

## selfapps-dep-merge-edges NDJSON rows (selfapps_dep_merge_edges.ps1, contract-uv lane only, GATING)

Item 106, README REQ-005.1.6, REQ-005.1.12, REQ-005.1.13 and REQ-005.1.14: the edges of the dependency-list merge that the
rows of `selfapps_dep_merge_later.ps1` (a later run that goes right, above) do not reach. Seven default bootstraps of small
folders (a stub `app.py`; the entry smoke test and the EXE verification run are switched off, so no program of the folder
starts; the build still runs; each wrapper sets or clears the seven variables that decide the flow, the skip hooks, the header
write-back switch and the forced emit failure, so the runner's own settings cannot decide; the run's slice of `~setup.log` is
what the row reads). `self.depmerge.failed.records` (REQ-005.1.6): requirements.txt `termcolor`
plus pyproject.toml `iniconfig`; run 1 installs both, writes the header and records the three lists (`~dep_base.requirements.txt`,
`.pyproject.txt`, `.pep723.txt`); then the user deletes termcolor and adds `six==999.0.0`, a pin no index can satisfy: run 2
reports `Removed termcolor`, the install fails, the header write-back is reported as skipped, and the three records are byte for
byte what run 1 left; run 3 (dist removed so the dependency flow runs, nothing edited) reports the same removal again, because
nothing was recorded. `self.depmerge.header.userwrote` (REQ-005.1.12): a hand-written multi-line PEP 723 header `iniconfig` plus
requirements.txt `termcolor` and `iniconfig`; run 1 has the header write-back switched off (`HP_SKIP_PEP723_WRITEBACK`), so the
header stays the user's text and has no record; then the user deletes iniconfig from requirements.txt and run 2 (write-back on)
must keep it in the header: the console says it stays because the header still lists it, no removal is reported, and the header
ends as iniconfig plus termcolor. `self.depmerge.fallback.emit` and `.fallback.helper` (both REQ-005.1.13 and REQ-005.1.14): the
same two lists (requirements.txt `termcolor`, pyproject.toml `iniconfig`) where the merge cannot run, once because the helper
cannot be written (`HP_TEST_FORCE_EMIT_FAIL=HP_DEP_MERGE`, the `[TEST]` line is the precondition) and once because the helper
fails while it works (the script holds `~requirements.merge.tmp` open without sharing for the whole run, so the helper cannot
write it, and its own `dep_merge: ... ~requirements.merge.tmp` error line in the setup log is the precondition). Both runs must
warn on the console and in the setup log, use the highest ranked list alone (requirements.txt holds `iniconfig`, `iniconfig` is
installed and `termcolor` is not), never say the lists were merged, and still end with state `ok` and exit code 0. Every sub-check
also needs its precondition (the removal was seen, the install failed, the write-back ran, the forced failure fired), so a
bootstrap that never reached the step cannot pass. One honest finding: README REQ-005.1.12 says "a PEP 723 header that it did
not write", but after one successful write-back the whole header, the user's own lines included, has a record, so a later removal
from requirements.txt would take such a line out of the header; the row therefore runs the first run with the write-back
switched off, and the wording is lane 3's to settle (it is in the pull request). `tests/test_dep_merge_edges.py` pins the batch
side (the merge flow, the snapshot guards, the fallback), the texts the facts look for as live lines of `run_setup.bat` and
`tools/dep_merge.py` (the real helper is run on the scenarios' inputs), and runs the judging functions through real `pwsh` on
synthetic runs. The rows skip with `skip=true` off Windows.

```
self.depmerge.failed.records
self.depmerge.header.userwrote
self.depmerge.fallback.emit
self.depmerge.fallback.helper
```

## selfapps-repair-cap NDJSON rows (selfapps_repair_cap.ps1, contract-uv lane only, GATING)

Item 106, README REQ-018.7: the re-verification run inside the `--hidden-import` repair loop ends after 30 seconds, whatever
output the program produces (the main verification run, REQ-018.6, is the one that lets any output keep the program alive).
`:hidden_import_loop` starts the EXE after each repair rebuild with an inline PowerShell that waits 30 seconds, stops the process
it started and reads what it printed; no row ever ran a program that keeps printing through it, and a PyInstaller onefile EXE is
two processes (the bootloader and the program it starts), so a stop of the first can leave the second holding the pipes. One
default bootstrap with `HP_TEST_REPAIR_ANSWER=Y` (the loop asks first, Item 97): requirements.txt `colorama`, and an `app.py` that
imports colorama by a runtime string (PyInstaller does not bundle it), so the EXE verification run fails with
`ModuleNotFoundError`, the loop reads that error from the files the check run left (it starts the program no extra time to learn it, Item 97
follow-up a), rebuilds with `--hidden-import=colorama`, and the run after the rebuild prints a line a second
for 100 seconds. Every start appends JSON lines to a ledger at an absolute path (`start`, `imported`, one `tick` a second, `done`).
`self.repair.cap` passes only when the setup log has the `[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=colorama` line and a
`[STATUS] Run Status: TIMED OUT (hit the ~30s verification cap` line after it, one start of the frozen EXE got past the import,
that start's own clock shows more than 10 and at most 45 seconds between its first and its last line and never reached `done`, and
no process whose image sits under the scenario's `dist` folder is still running when the bootstrapper has returned (read through
CIM; a leftover is stopped and reported). `tests/test_repair_cap.py` pins the batch side (the inline `WaitForExit(30000)` line,
the log texts) and runs the judging functions through real `pwsh` on synthetic runs. The row skips with `skip=true` off Windows.

```
self.repair.cap
```

## selfapps-optbuild-cap NDJSON rows (selfapps_optbuild_cap.ps1, contract-uv lane only, GATING)

Item 110, README REQ-018.36: the verification run of the optimized build (`:offer_optimized_build`) ends after 30 seconds and leaves no
process of the run behind. The block that starts the temporary EXE waited 30 seconds, called `Kill()` on the process it started and then
read both pipes without a limit; a Nuitka onefile EXE is two processes (the bootloader and the program it starts), `Kill()` ends the first
only, and the program below it kept the pipes open, so a program that keeps printing held the line until it ended by itself and was then
counted by its own result (the run's exit code, not the cap) and left running. Both scenarios cut the real block out of `run_setup.bat`
(from `set "HP_OPTBUILD_VERIFY_EXIT=-1"` up to the line that tests it) and run it under cmd.exe with closed standard input against a
stand-in `.cmd` file in `dist` that starts a PowerShell program (a child under the process that is started, the shape of the real EXE).
`cap`: the program prints a flushed line a second for 100 seconds; the block must give -1 within 75 seconds of the driver's own clock, the
program's ledger must hold 10 or more ticks over at most 50 seconds, never reach `done`, and no process whose command line names the
scenario's holder script may be running when the block has returned (read through CIM, a leftover is stopped and reported). `exit`: a
program that prints three lines and ends by itself; the block must give its own exit code (0) and the ledger must reach `done`. The row
skips with `skip=true` off Windows. `tests/test_optbuild_cap.py` pins the batch side (the one verification line, its pieces and their order)
and runs the judging function and the line's own text through real `pwsh` against stand-in programs.

```
self.optbuild.cap
```

## selfapps-launch-cap NDJSON rows (selfapps_launch_cap.ps1, contract-uv lane only, GATING)

Item 124, README REQ-018.6: the verification run of a new build is force-stopped only if the program has printed nothing 30 seconds after
it started, and any output, a prompt that waits for input included, keeps it going for as long as it needs. `tests/test_exe_smokerun.py`
proves both halves on the smoke runner alone (`tools/exe_smokerun.ps1`) with the wait cut to a fraction of a second through a test-only
override; no row ran the wait production uses (30000 ms, the batch file never sets the override), an EXE the bootstrapper built and the
console the user reads. Two default bootstraps of one-file programs, each in its own folder `tests/~selftest_launchcap_<name>` (only the
pipreqs scan, the autopep723 discovery and the NI-VISA step are off), started with a redirected standard input that the script keeps. A
PyInstaller onefile EXE is two processes and the runner's `Kill()` ends the bootloader only (Active Backlog Item 110 in CLAUDE.md), so
the length of the whole bootstrap says nothing about when the stop happened: the runner prints `[INFO] Process ID <n>.` right after it
starts the EXE, and the script opens that process by id as soon as the line appears and takes the stop from the process's own start and
end time (a polled fallback when the times cannot be read; the row says which one, `lifetimeSource`).
- `self.launch.cap.silent`: a program that prints nothing for 75 seconds. Passes when the program wrote its first ledger line from the
  frozen EXE, the console has the Process ID line, the process lived from 28 to 45 seconds, the console says `Entry smoke exit=-1` and
  the `[STATUS] Run Status: TIMED OUT (hit the ~30s verification cap` line. Whether the program below the bootloader ends is recorded
  (`programSurvivedStop`) and not judged: no shall names it.
- `self.launch.cap.output`: a program that prints `Launch cap name? ` with `input()` and waits. The script writes the answer to the
  bootstrap's standard input 46 seconds after the program's first ledger line, so the program has waited past the cap by its own clock.
  Passes when the prompt reached the console within the first 30 seconds, the program was answered at least 44 seconds after it started,
  the reply line is on the console, the EXE the runner started lived at least 44 seconds (it was not stopped at the cap), the console says
  `Entry smoke exit=0` and `Run Status: SUCCESS`, and carries no TIMED OUT line.
Each row also needs the precondition that makes it mean something (the bootstrap finished inside its 15 minute limit, the EXE started the
program, the answer was written). The judging lives in functions that take plain values (`Get-SilentCapProblems`,
`Get-OutputCapProblems`, `Get-LaunchCapLogFacts`, `Get-LaunchCapLedgerFacts`, `Get-LaunchCapProcessId`); `tests/test_launch_cap.py` runs
them through real `pwsh` on synthetic runs that must be red for each comparison, builds the consoles from the real `call :log` lines of
`run_setup.bat` and the real `Write-Host` line of the smoke runner, runs the two programs on a POSIX host, and pins the step and its
uploads. The rows skip with `skip=true` off Windows.

```
self.launch.cap.silent
self.launch.cap.output
```

## selfapps-tilde-files NDJSON rows (selfapps_tilde_files.ps1, contract-uv lane only, GATING)

Item 111, README REQ-003.3, REQ-015.7 and REQ-015.8: where the bootstrapper works, what it calls the files a person keeps and what
deleting its `~` files costs. `self.litter.appfolder` keeps a hand-written list of the files a run may leave, and no row deleted the
`~` files and ran again, so the README notes of REQ-015 said that no row named the last two shalls. One program (`app.py`, imports
`colorama`, prints `TILDE_APP_RAN`) in a folder named `~tilde_work`, so a name derived from the folder would carry the tilde (the EXE
is `_tilde_work.exe`, the tilde turned into `_`), bootstrapped twice by default (only the PEP 723 write-back and the autopep723
discovery are off, so the pipreqs scan writes `requirements.txt` in the first run). `self.tilde.workfolder` (REQ-003.3) passes when the
first run ended ok with `~setup.log`, `~bootstrap.status.json` and `dist\_tilde_work.exe` in the program folder, nothing beside the
program folder in the folder the script made for it, and no name created or changed in the folder of the test scripts or in the
repository root. `self.tilde.keepfiles` (REQ-015.7) reads the console of the first run: every file under "KEEP these files with your
project:" (`requirements.txt` and `runtime.txt` among them) exists and none starts with `~`, `.gitignore` and `.gitattributes` exist,
and the EXE named under "Your standalone application is ready:" exists, does not start with `~` and is `_tilde_work.exe`.
`self.tilde.deletable` (REQ-015.8) deletes every `~` entry of the program folder and of `dist` and `build`, as the briefing says is
safe, and runs the bootstrapper again: the second run must end ok with exit code 0, print the program's own line, rebuild the EXE, and
leave `app.py`, `requirements.txt`, `runtime.txt` and the two git files as the first run left them. The deletion removes the first
run's console and setup logs, so the script keeps their last lines in `tests/~tilde_files_evidence.txt`. Each row passes only on its
named sub-checks and each also needs the precondition that makes it mean something (the first run ended ok, the briefing printed a
keep list, at least three `~` entries including `~setup.log` existed and were really removed). `tests/test_tilde_files.py` replays the
real echo lines of `:print_postflight_briefing` through the script's own judging functions and runs those functions on synthetic runs
that must be red for each comparison. The rows skip with `skip=true` off Windows.

```
self.tilde.workfolder
self.tilde.keepfiles
self.tilde.deletable
```

## selfapps-caveat-briefing NDJSON rows (selfapps_caveat_briefing.ps1, contract-uv lane only, GATING)

Item 111, README REQ-016.6 and REQ-016.7: the post-flight briefing of a run whose EXE could not be verified, the one a person reads
when something went wrong. The success variant is read by `self.postflight.runline.verbatim` (REQ-016.5); the caveat variant was
reached only by rows about other things, which keep the number-level tag and never searched it for the command or for the sentences.
One default bootstrap (`HP_SKIP_PIPREQS`, `HP_SKIP_AUTOPEP_DISCOVERY` and `HP_SKIP_NIVISA` set, nothing else skipped) of a program
that prints `CAVEAT_APP_RAN` and exits with 3: the EXE is built, its verification run fails and the caveat briefing is printed.
`self.caveat.runline` (REQ-016.6) passes when the briefing under "directly via the interpreter at any time:" shows two quoted paths,
the first an interpreter that exists, and that command, written to a `.cmd` file exactly as printed and run from the program folder,
prints the program's line and leaves exit code 3 (the file's last line prints the errorlevel, so the code does not depend on how
`cmd /c` carries it). `self.caveat.sentences` (REQ-016.7) passes when the caveat says that the environment was set up and that the
packaging step completed without a fatal error, no sentence of it claims that the dependencies or their installation were verified
(a sentence that names dependencies or an install and says verified or confirmed must also say could not, not, never or no), and the
setup log has the `[WARN] REQ-016: Post-flight briefing printed; EXE unverified, advised direct run.` line and not the success line.
A row also needs the precondition: the heading `SETUP COMPLETE -- WITH A CAVEAT` was printed and the success wording was not, so a
run that never reached the briefing cannot pass. `tests/test_caveat_briefing.py` replays the real echo lines of
`:print_postflight_briefing` and runs the judging functions through real `pwsh` on synthetic runs. The rows skip with `skip=true` off
Windows.

```
self.caveat.runline
self.caveat.sentences
```

## selfapps-run-advice NDJSON rows (selfapps_run_advice.ps1, contract-uv lane only)

README REQ-018.70 to REQ-018.76 and REQ-002.40: advice for a program that could not run for a reason that can be named. Five folders under
`tests\~selftest_run_advice`. `.path` opens a file on a drive the runner does not have, `.encoding` reads a CSV in cp1252 with a plain
`open()`. For both the advice must come before the first question about the run and again after the briefing, with no general hint
next to it, and the `.followed` row does what the advice says, word for word, and bootstraps again: a full success with the right
output and no advice. `.streamlit` must end with the steps that start the app, the briefing must not name the EXE or a plain start, and
`.streamlit.command` runs the printed command (with `--server.headless` and a free port) and fetches the page. `.notebook` is a folder with
only `R&D report.ipynb`: six lines, the name not printed, state `no_python_files`. `.quiet` misses a file it names without a path
and keeps the older `[HINT]` lines. `details.problems` lists what is wrong, `details.advice` the lines shown. Evidence: `~adv_<case>_*`.
The path in `.path` has an accent. `.streamlit.command` asks for the page over the connection a browser opens, because Streamlit runs
`app.py` only then: the title that it sets must come back.
`tests/test_run_advice.py` runs `tools/run_advice.py` and `tools/start_advice.py` on many more shapes of program. All rows skip with
`skip=true` off Windows.

```
self.advice.path
self.advice.path.followed
self.advice.encoding
self.advice.encoding.followed
self.advice.streamlit
self.advice.streamlit.command
self.advice.notebook
self.advice.quiet
```

## selfapps-start-advice NDJSON rows (selfapps_start_advice.ps1, contract-uv lane only)

README REQ-018.73, .74, .76 and .90 to .97: programs that a plain start does not start, or that lack a key or a browser. Seven folders under
`tests\~selftest_start_advice`. `fastapi` is bootstrapped three times: without a web server in `requirements.txt` (`.missing`), with the
package the window named (`.fastapi`, `.fastapi.command` fetches the page), and as a copy in another place (`.again`, the reused EXE and the page again). `.flask`, `.django` and
`.django.exe` start the printed command and fetch the page at the printed address, `.tests` runs the printed command and wants two passed
tests, `.noexe` is the same program with both EXE builds forced to fail. No window may claim a success (`Test-NoSuccess` in the script lists the
texts). `self.need.key` uses the real openai package and a made-up value that the printed `setx` line stores; `.followed` also looks for that
value in every file of the folder. `self.need.browser.followed` downloads Playwright's Chromium with the printed command (three tries), so it needs
its server. `details.problems` lists what is wrong, `details.seen` the lines shown. Evidence: `~adv_<case>_*`. `tests/test_start_advice.py` runs
the two helpers on many more shapes of program. All rows skip with `skip=true` off Windows.
The folder of `.flask` has an accent in its name, and the printed command must do without that folder. Before the value of
`self.need.key.followed` reaches the program, a run without it has to say that Windows already keeps one. `self.need.browser` has a
`LOCALAPPDATA` of its own, so a browser of the computer is neither used nor added to.

```
self.start.missing
self.start.fastapi
self.start.fastapi.command
self.start.again
self.start.flask
self.start.tests
self.start.noexe
self.start.django
self.start.django.exe
self.need.key
self.need.key.followed
self.need.browser
self.need.browser.followed
```

## selfapps-std-names NDJSON rows (selfapps_std_names.ps1, contract-uv lane only)

README REQ-007.22 to .24 and REQ-016.30 to .32: a `.py` file of the program's folder that has the name of a module that comes with
Python. Five default bootstraps under `tests\~selftest_stdnames`, with the dependency scan on. `practice`: `app.py` needs Python's
`random` and an old exercise called `random.py` prints `PRACTICE_RAN`. The EXE must work, `PRACTICE_RAN` must be nowhere in the
console or the setup log, and the briefing must ask for the rename; the command of the briefing then fails with `random.py` there
(the premise) and works once it is renamed. `old` is the same folder with `python-3.10` in `runtime.txt`, which has no option `-P`.
`own`: the program calls a function of its own `calendar.py`, so the EXE must hold that file and no rename is asked for. This row
passed before the change too and guards against leaving the folder out for everybody. `blame`: the program calls a function of its
own `random.py`, the build tool cannot start, and the no-EXE briefing must name the file. `helpers`: a practice file called
`re.py`, which setup's own helpers imported, so that its output was taken for a Python version and uv could not make the environment;
now it must not run, uv must not fall back and the EXE must work (PyInstaller's second Python loaded the file too). `details.problems` lists what is wrong.
Evidence: `~sn_<case>_*.log`. `tests/test_std_names.py` runs the finder, `tools/std_names.py`, on many more shapes of program. All
five rows skip with `skip=true` off Windows.

```
self.stdnames.practice
self.stdnames.old
self.stdnames.own
self.stdnames.blame
self.stdnames.helpers
```

## selfapps-args-hint NDJSON rows (selfapps_args_hint.ps1, contract-uv lane only)

README REQ-016.10 to REQ-016.19, REQ-016.21 and .22: the argument hint after a failed check run. `:pfb_args_hint` reads the saved `~run.err.txt` (the
pattern of CLAUDE.md Item 97 follow-up (a)) and, in the caveat briefing and the no-EXE briefing, first shows
`Usage: run_setup.bat "<entry>" [arguments for your program]` (not for the xlrd note, REQ-016.18), then quotes at most two of the program's own lines. Seven default
bootstraps (`HP_SKIP_PIPREQS`, `HP_SKIP_AUTOPEP_DISCOVERY` and `HP_SKIP_NIVISA` set), each in its own folder under
`tests\~selftest_argshint`: argparse with a required argument and none given (the usage message NOTE, the reminder before the
program's lines, its `usage:` line and its `error: the following arguments are required: infile` line), input() with closed
standard input (the keyboard-input NOTE, the reminder, `EOFError: EOF when reading a line`), a program that exits with 3 (no hint
at all, REQ-016.13), and the argparse program with `HP_TEST_FORCE_PYINSTALLER_FAIL` and `HP_TEST_FORCE_NUITKA_FAIL` set, so no EXE
exists and the hint must stand in the no-EXE briefing (REQ-016.11), a program that reads `sys.argv[1]` with nothing passed
(REQ-016.14: the sys.argv NOTE, the reminder, its `sys.argv[1]` line and the `IndexError` line) and a program that opens an
`.xlsx` with xlrd 2 from its `requirements.txt` (REQ-016.15 to .19: the xlrd NOTE naming `xlrd==1.2.0` in `requirements.txt`, openpyxl and pandas, the defusedxml caveat, the `XLRDError`
line, no reminder), and `printed`, a program that checks `sys.argv` itself and prints its usage line to standard output (REQ-016.21: the
usage message NOTE read from `~run.out.txt`). The two argparse-style notes and the sys.argv note also say that a file can be dropped onto the EXE when there
is one (REQ-016.22), and for `printed` the finished EXE is started with a file and must write its output. Every case needs its briefing heading on the console, the hint
cases need the setup log line `[INFO] REQ-016: argument hint printed after the failed check run (<kind>).`, and every program
writes a line to `~ah_starts.txt` first, which must hold exactly one start (REQ-016.12). The row passes only when all seven cases
have no problem; `details.cases` holds each case's start count, problems and, when red, a console excerpt.
`tests/test_args_hint.py` replays the real lines of `:pfb_args_hint` on the stderr of the same programs. The row skips with
`skip=true` off Windows.

```
self.postflight.argshint
```

## selfapps-exe-saved-data NDJSON rows (selfapps_exe_saved_data.ps1, contract-uv lane only)

README REQ-016.25 to REQ-016.29: a program that saves a file next to `__file__` loses it when its one-file EXE closes, and the
briefing says so. Three default bootstraps under `tests\~selftest_saveddata` of standard library programs. `loses` counts its own
starts in `visits.json` next to `__file__`: the premise (the EXE says `VISIT 1` at every start, `visits.json` is nowhere) is part of
the row, then the note must stand in the briefing, name the line that saves and the line of `__file__`, name the change, and show the
interpreter command, which the row runs as printed twice (`VISIT 1`, `VISIT 2`). `.fastpath` is a later bootstrap of that folder, after
one that stopped at a typing error which was then undone: the note comes before the line that says the cached EXE is reused. `.fixed` is the program after the change the note names: `VISIT 2` at the
second start, `visits.json` in `dist`, no note. `.quiet` only reads next to `__file__` and saves to the working folder: no note.
`details.problems` lists what is wrong. Evidence: `~sd_<case>_*.log`. `tests/test_exe_saved_data.py` runs the finder,
`tools/exe_saved_data.py`, on many more shapes of program. All four rows skip with `skip=true` off Windows.

```
self.saveddata.note
self.saveddata.fastpath
self.saveddata.fixed
self.saveddata.quiet
```

## selfapps-visa-signals NDJSON rows (selfapps_visa_signals.ps1, contract-uv lane only, GATING)

Item 111, README REQ-008.14: with `HP_NONINTERACTIVE` set, the question of REQ-008.7 (install the NI-VISA driver
although every import of `pyvisa` or `visa` sits in a subfolder) is answered with no, without waiting. `:visa_subfolder_gate` tests three
signals before it reads the console (a test answer, `HP_CI_LANE`, `HP_NONINTERACTIVE`); `selfapps_pyvisa_subfolder.ps1`
runs real bootstraps and every one of them carries `HP_CI_LANE`, so only that signal was ever shown to skip the wait and the other one
could be deleted from the batch file with no row turning red. Two driver runs of the real block, cut out of `run_setup.bat` from
`:visa_subfolder_gate` to `:dll_bundle_recover`, under cmd.exe with closed standard input, every variable the block reads cleared
first and exactly one signal set. The one `choice` line is replaced by a stub that records its arguments and answers yes, so a block
that read the console in spite of the signal would accept and say so. `self.nivisa.signals.nonint` (`HP_NONINTERACTIVE` alone) passes when the block declines (`NEED_VISA` stays 2, the log line
`[VISA] skipped (subfolder_only)`) and the console was read zero times; `self.nivisa.signals.control` (no signal) passes when the
console was read exactly once, with `/T 30 /D N`, and the stub's yes was honored. The control is what stops the signal row from
passing because the block never asked in any case; it is also the row of README REQ-008.12 (the question waits 30 seconds and
defaults to No), so its tag reads `REQ-008.12, REQ-008.14` (Item 124). `tests/test_visa_signals.py` pins the cut (labels once and in order, only variables
the driver sets or clears) and runs the judging functions through real `pwsh` on synthetic runs. The rows skip with `skip=true` off
Windows.

```
self.nivisa.signals.nonint
self.nivisa.signals.control
```

## selfapps-src-hint NDJSON rows (selfapps_src_hint.ps1, contract-uv lane only)

README REQ-002.41 and REQ-002.42: `run_setup.bat` next to a `src` folder that holds the program as a package. `.scripts` has its command in
`pyproject.toml` and a decoy `tests` folder, `.followed` copies the files the window names into `src` and bootstraps there (`run_greet.py`, an EXE that
greets), `.main` has a `__main__.py` and a `requirements.txt`, `.quiet` has two commands, which setup could not start from `src` either, so only the
older hint shows. `details.hint` holds the lines. All rows skip with `skip=true` off Windows.

```
self.srchint.scripts
self.srchint.followed
self.srchint.main
self.srchint.quiet
```

## selfapps-stop-pause NDJSON rows (selfapps_stop_pause.ps1, contract-uv lane only, GATING)

Item 130, README REQ-016.8: the terminal window stays open at the end of a run, whether the run succeeded or failed, until the user
presses a key, except in a run that carries the CI marker `HP_CI_LANE` or (since Item 135) `HP_NONINTERACTIVE`. Every CI lane carries the marker, so no row ever reached a
`pause` and `tests/test_req_shall_trace.py` listed the shall as read from the code; reading the code found three stops that ended with
`exit /b 1` and no pause (the system-folder guard, the stop for a dragged file from another folder, REQ-011, and the second
`Workspace path invalid` exit, which a double-click on a script that sits on a network share reaches). Fourteen real runs of
`run_setup.bat`, each in a folder of its own, started by a launch file that records whether `HP_CI_LANE` was defined as the run saw it
(`~stop_lane.txt`) and redirects the console to `~stop_console.txt`; every `HP_` and `PVW_` variable of the runner is removed
from the child's environment first. Without the marker standard input is held open (a double-click window): the script polls the
console log for `Press any key to continue`, requires the run to still be running five seconds later, sends a key and requires the run
to end with the exit code of its stop. `self.stoppause.success` (an empty folder, the run ends through `:success`, exit 0),
`self.stoppause.die` (`PVW_PROVIDER=zzz`, the run ends through `:die`, exit 1), `self.stoppause.usage` (the first argument names no
file; this stop paused before Item 130, so it is the control that shows the technique sees a real pause), `self.stoppause.req011` (a
file from another folder is dragged on), `self.stoppause.sysdir` (the script sits under `%WINDIR%\Temp`) and `self.stoppause.unc` (the
script is started through the runner's own administrative share, `\\localhost\<drive>$\...`, the way a double-click on a network
share starts it) each need the stop's own message first and the prompt after it. `self.stoppause.marker` runs the same six folders
with `HP_CI_LANE` set and standard input closed: no prompt may appear and each run must end by itself with the same exit code, which is
what stops the six rows above from passing because a pause is printed whatever the marker says. `self.stoppause.nonint`
(Item 135) runs the same six folders without the marker and with standard input held open, but with
`HP_NONINTERACTIVE` set (the launch file records whether the run saw it, `~stop_signal.txt`): no prompt may appear and each run must end
by itself with the exit code of its stop; a run that prints the prompt is sent a key after five seconds, so a red row does not hang. The share is probed first (a marker
file written locally and read back through the UNC path); a runner without it records `skip=true` with `reason='unc-share-unavailable'`
on the `unc` row and the marker row, and the other rows are unaffected. Not covered by a row: the first `Workspace path invalid` exit
and the two exits that follow `errorlevel 11` (a vanished script folder and an unreachable branch cannot be made on a runner), pinned
as text by `tests/test_stop_pause.py`, which also runs the judging function through real `pwsh` on synthetic runs. The rows skip with
`skip=true` off Windows. Evidence (`tests/~stop_pause_evidence.txt`) is in the `test-logs` artifact.

```
self.stoppause.success
self.stoppause.die
self.stoppause.usage
self.stoppause.req011
self.stoppause.sysdir
self.stoppause.unc
self.stoppause.marker
self.stoppause.nonint
```

## selfapps-path-chars NDJSON rows (selfapps_path_chars.ps1, contract-uv lane only, GATING)

Items 139 and 140: the program folder or a dragged file name holds a `)` or an `&`. cmd.exe expands `%VAR%` and `%~1` into a line
before it parses it, so a `)` in a parenthesized block closes the block early and an `&` in an unquoted value splits the line. Real
runs of `run_setup.bat` with standard input closed, each in a folder of its own under `tests\~selftest_pathchars`:
`self.pathchars.folder` (a folder named `New folder (2)`: the first run sets up, builds `dist\New_folder__2_.exe` and runs the
program, and a second run does the same), `self.pathchars.drag` (a file named `app (1).py` is dragged on: it is the program that runs),
`self.pathchars.ampersand` (a folder named `Sales & Marketing`: the run sets up and builds, every line that names the folder or a
dragged file is printed whole, and no stray "is not recognized" or extra "cannot find the path" line appears),
`self.pathchars.semicolon` (a file named `;name.py` is given by its bare name: it is the program that runs, both lines that name
it are printed, and the accepted extra diagnostic run runs it) and
`self.pathchars.summary` (in a plain folder, with the dependency scan switched off so that the line carries a note in parentheses, `~pipreqs.summary.txt` holds exactly one whole `Phase:` line). The unit test
`tests/test_block_paren_paths.py` holds the same shapes in the batch file.
`self.pathchars.caret` cuts `:log` and `:die` out of `run_setup.bat` and calls them under cmd.exe with values that hold `^` and
`&`: each must be printed as it is, once, on the console and in the log file. The rows skip with `skip=true` off Windows. Evidence
(`tests/~path_chars_evidence.txt`) is in the `test-logs` artifact.

```
self.pathchars.folder
self.pathchars.drag
self.pathchars.ampersand
self.pathchars.semicolon
self.pathchars.summary
self.pathchars.caret
```

## selfapps-uv-recipe NDJSON rows (selfapps_uv_recipe.ps1, contract-uv lane only, GATING)

Item 134: `docs/lessons-uv-pyinstaller-recipe.md` is a human-readable page that shows how to take one usable chunk out of the bootstrapper:
a short Windows PowerShell recipe (at most five command lines, each marked `<!-- recipe: NAME -->` in the doc) that gets uv, makes a
throwaway environment and builds a PyInstaller `--onefile` EXE from a PEP 723 script, without the bootstrapper, without editing the user's
header and without running the user's program. The script reads each recipe out of the doc (so the doc cannot drift from what CI ran),
writes it to `~recipe.ps1` in a folder of its own and runs it under Windows PowerShell 5.1 (with the module path reset to the Windows folders,
Item 127) against a fixture program in the shape the bootstrapper's write-back produces (CRLF, `requires-python`, three pinned packages, no VISA
package). The program writes `RAN.sentinel` as its first action and prints one JSON line (Python minor, frozen flag, version of each package);
the sentinel must not exist after the build (nothing ran it), the EXE the recipe leaves in `dist` must then print the minor and the package
versions the recipe was supposed to install, the recipe must have ended with exit code 0 inside its time limit (the harness ends the recipe file
with `exit $LASTEXITCODE`, so that is the code of its last native command) and the EXE must exit 0, the user's own files must be byte-identical afterwards, and nothing but `build`, `dist` and
the spec file may be new. `self.uvrecipe.shape` runs on any host and holds every recipe to its shape (at most five command lines, a first line
that gets uv, no bootstrapper, no `uv add` or autopep723, no hard-coded Python version, `pyinstaller` and `--onefile` present). The six build
rows skip with `skip=true` off Windows. `self.uvrecipe.header` (recipe `header`: range `>=3.12,<3.14` in the header), `self.uvrecipe.pin`
(the same recipe text on a `==3.12` header and a `==3.13` header must give 3.12 and 3.13), `self.uvrecipe.reqtxt` (recipe `reqtxt`: a script with no
header and a requirements.txt), `self.uvrecipe.runtime` (recipe `runtime`: header `>=3.13` plus requirements.txt plus `runtime.txt` with
`python-3.12.4` must build under 3.12, README REQ-004.3), `self.uvrecipe.badruntime` (recipe `runtime` on a `runtime.txt` that names no version
(`latest`): the recipe must stop at its parse line, exit nonzero and say `runtime.txt names no Python version`, with no `.venv`, no `dist` or `build`,
no `RAN.sentinel` and the user's files unchanged; the message text is the contract, because an old recipe's PowerShell error echoes its own source line,
which names runtime.txt too), `self.uvrecipe.short` (recipe `short`: `uv run` in an ephemeral environment, no `.venv`
folder left). Logs (`~recipe.ps1`, `~recipe.log`) are in the `test-logs` artifact.

```
self.uvrecipe.shape
self.uvrecipe.header
self.uvrecipe.pin
self.uvrecipe.reqtxt
self.uvrecipe.runtime
self.uvrecipe.badruntime
self.uvrecipe.short
```

## selfapps-visa-present NDJSON rows (selfapps_visa_present.ps1, contract-uv lane only, GATING)

Item 122, README REQ-008.2: an NI-VISA driver that is already installed is neither downloaded nor installed again. `run_setup.bat`
looks for the driver in the registry (`HKLM\SOFTWARE\National Instruments\NI-VISA`, value `CurrentVersion`) before it does anything
else about the driver and logs `[VISA] present` when the value exists. No hosted runner has the driver (a real install attempt there
ends with installer exit code -125202) and writing the value needs a permanent change to HKLM, so no row ever took that branch and the
README called the shall untested. Three driver runs of the real block, cut out of `run_setup.bat` from `:visa_wanted` to `:visa_done`,
under cmd.exe with closed standard input, every variable the block reads cleared first. The two lines that start with `reg query`
become a call of a stub that answers from the scenario, the `curl` line and the PowerShell `Invoke-WebRequest` line become recording
stubs, `:run_installer_timeout` and `:visa_subfolder_gate` are recording stubs and `:log` writes one ledger line; the ledger is one file
that takes every stub call and every log line in order, so the order of the calls is the evidence. `self.nivisa.present.noinstall`
(`NEED_VISA=1`, the value there from the start) passes when the ledger shows one look at the registry, one `[VISA] present` line, no
download by either method, no installer start, no subfolder question, no `download method`, `installer`, `install_` or `skipped` log
line, `NEED_VISA` unchanged and the installer file `~ni-visa-runtime.exe` absent; `self.nivisa.present.subfolder` (`NEED_VISA=2`, the
import is only in a subfolder) passes under the same conditions, which includes the question of REQ-008.7 not being asked (the look at
the registry comes before the question); `self.nivisa.present.control` (`NEED_VISA=1`, the value absent at the first look and there
after the installer stub ran) passes when the calls are `REG CURL INSTALL REG` with one `download method: curl`, one `installer exit
code: 0` and one `install_success` line, logged after the second look, and no `install_failed` line. The control is what stops the two
rows above from passing because the block never installs anything. Stated limit: the registry answer is the scenario's and the
installer is a stub, so the rows prove what the block does after each answer; that the two lines look at the key and the value the
NI-VISA installer writes is pinned as text, and the main flow's call of the block is shown by the real bootstraps of
`selfapps_pyvisa_subfolder.ps1`. `tests/test_visa_present.py` pins the cut (labels once, the order of the block's lines, only
variables the driver sets or clears) and runs the judging functions through real `pwsh` on synthetic runs. The rows skip with
`skip=true` off Windows. Evidence (`tests/~visa_present_evidence.txt`, `tests/~selftest_visapresent/*/~driver*`) is in the `test-logs`
artifact.

```
self.nivisa.present.noinstall, self.nivisa.present.subfolder, self.nivisa.present.control
```

## selfapps-visa-sim NDJSON rows (selfapps_visa_sim.ps1, uv lane, GATING)

README REQ-008.24 to REQ-008.27. Four real bootstraps of small programs that use, or do not use, PyVISA's simulator, each with
`HP_SKIP_NIVISA=1` and nobody to answer a question. `details.problems` lists what was missing on the console, in `~run.out.txt` or in
`requirements.txt`. `self.visasim.undeclared` names the simulator only by the text `"@sim"`, `self.visasim.declared` has it in
`requirements.txt` and brings its own instrument file, `self.visasim.not_asked` has `@sim` in a comment and a docstring only, and
`self.visasim.switched` bootstraps that folder again after the code was changed to ask for the simulator. Expected red on the commit
that adds them, except `self.visasim.not_asked`, the control. Skips with `skip=true, reason=non-windows-host` off Windows.

```
self.visasim.undeclared
self.visasim.declared
self.visasim.not_asked
self.visasim.switched
```

## selfapps-pyvisa-subfolder NDJSON rows (selfapps_pyvisa_subfolder.ps1, real and conda-full lanes, GATING)

CLAUDE.md Item 78 slice 2 (README REQ-008). An `import visa` that sits only below a subfolder (an archived
older program) must not start a 30 to 45 minute NI-VISA driver install without asking, and the log always
names the file that triggered the install branch. Four real runs, each in its own folder (a second run in one
folder would take the cached-EXE fast path and never reach the VISA step); the gate sits after the
`HP_SKIP_NIVISA` and already-installed checks, so a runner without NI-VISA reaches it, and `accepted` really
enters the install branch like `selfapps_pyvisa.ps1` does (any ending counts). `declined` (CI lane auto-decline: the
`found in: archive\old_tool.py (subfolder)` line in `~setup.log`, the prompt echoed on the console with the file named in it,
`[VISA] skipped (subfolder_only)`, no download, no installer file; run with a stale `HP_VISA_DECISION=Y` inherited from the
caller, which must not stand in for the answer), `accepted` (`HP_TEST_VISA_ANSWER=Y`: the
accepted line, then a `[VISA]` install-branch line, no `subfolder_only`; runs LAST because it may really install
NI-VISA, after which a later scenario would see `[VISA] present`), `topfolder` (the import next to
`run_setup.bat` with `HP_SKIP_NIVISA=1`: logged as `(top folder)`, no prompt, `skipped (disabled)`), `timeout` (`HP_TEST_FORCE_INTERACTIVE_VISA=1`
reaches the timed `choice` prompt, shrunk to 2 seconds, nobody answers, default no). Skips with `skip=true,
reason=non-windows-host` off Windows. Expected red on the commit that adds it (the scanner printed only 0 or
1 and the batch never asked). The unit side is `tests/test_detect_visa.py` (the 0/1/2 contract, the three-path
cap, the character set of the logged path).

Item 122 (README REQ-008.15) added a fifth row that reads two of the four runs: `self.nivisa.pyvisa.installed` takes the
`~dependency_installed.txt` of `declined` and of `accepted` (the pip freeze the bootstrapper writes after the dependency install and
before the NI-VISA step, so the file is there whichever way the question was answered) and requires, for each run, that the answer is
on record (`[VISA] skipped (subfolder_only)` and the accepted line, with no `subfolder_only` skip), that `~setup.log` says
`DEP_INSTALLED_CAPTURED=1` (the list is this run's) and that the list holds a `pyvisa` line (`pyvisa==...`, or `PyVISA @ file:///...` as a
conda environment lists a package it installed; `pyvisa-py` is another package). Stated limit: both folders declare `pyvisa` in
`requirements.txt`, so the row shows that the answer does not change which packages are installed, not that the import alone would
add the package. `tests/test_visa_present.py` runs its two judging functions (`Get-PyvisaLine`, `Get-PyvisaFreezeProblems`) through real
`pwsh` on synthetic lists.

Item 124 (README REQ-008.5 and REQ-008.6) added two rows for the scan itself, each one more real bootstrap run before `accepted`, with
`HP_SKIP_NIVISA=1` (the run stops at `[VISA] skipped (disabled)` before any install step, so a wrong scan can never start a driver
install) and with `HP_SKIP_ENTRY_SMOKE=1` and `HP_SKIP_EXE_SMOKERUN=1` (the program is not started). `self.nivisa.scan.skips` bootstraps a
folder with a program that has no import, a `requirements.txt`, one `import visa` three folders down (`archive\2019\bench\old_tool.py`)
and one `import pyvisa` or `import visa` in each of `~scratch.py`, `~old\tool.py` and `.hidden\tool.py`. It passes when the setup log
names the deep file and no other (the scanner prints a `~` as an underscore because a path is echoed unquoted, so a taken `~scratch.py`
reads `_scratch.py` and the row names the file as planted), every fixture file is still in the folder after the run, and the console
shows the batch file's own conclusion `Detected pyvisa/visa import only in a subfolder` once and neither of the other two, with
`[VISA] skipped (disabled)` once. `self.nivisa.scan.lookalike` bootstraps a folder with `import pyvista`, `import vision`, `import
pyviscoelastic` and `from pyvista import Plotter` (one file next to `run_setup.bat`, one in a subfolder) and passes when the setup log
names no file, the console says `No pyvisa/visa imports detected.` once, no import was detected line, and `[VISA] skipped
(not_required)` once; it also needs the deep file of the first row to have been found, because a scan that never ran would pass it. The
judging functions (`Get-ScanSkipsProblems`, `Get-ScanLookalikeProblems`, with `Get-VisaFoundFiles` and `Get-VisaLineCount`) take plain
values; `tests/test_visa_scan.py` runs them through real `pwsh` in strict mode on synthetic runs (one problem sentence for each
comparison), builds the two fixture folders from the script's own text and runs the real `tools/detect_visa.py` on them, also with one rule
broken at a time (a scanner that takes a `~` file, a `~` folder, a dot folder, no subfolder at all, only one level, or any name that
begins like the package), which a judge must report with the file named. Evidence: `~pyvisa_sub_scanskips.log`,
`~pyvisa_sub_lookalike.log` and the two `~setup.log` files in the `test-logs` artifact. The rows skip with `skip=true` off Windows.

```
self.nivisa.subfolder.declined, self.nivisa.subfolder.accepted, self.nivisa.topfolder.noprompt, self.nivisa.subfolder.timeout
self.nivisa.pyvisa.installed
self.nivisa.scan.skips, self.nivisa.scan.lookalike
```

## selfapps-flask-pages NDJSON rows (selfapps_flask_pages.ps1, contract-uv lane only, GATING)

README REQ-007.25 to REQ-007.29 and REQ-007.32, found by PR 617: a Flask app in a one-file EXE started its server and answered every page with error
500. Three default bootstraps in `tests/~selftest_flaskpages` of an app with `templates`, `static`, a package whose Blueprint has a
`template_folder` of its own and a folder `private` that no page uses. While each EXE runs, the script fetches the home page, the
style sheet and the page of the package from it, then ends it through an address of the app that exits with 0.
`self.flask.pages`: all three come with status 200 from the process in `dist`, the three console notes are there, and the listing of
the EXE holds no file of `private`. `.edit`: `home.html` was changed while the first EXE was still running; the second run builds
again and shows the new text; it is started with the full path of `app.py`, as a dragged file is. `.reuse`: the third run starts the cached EXE. `details.problems` names each broken rule. Evidence:
`~fp_*` files. `tests/test_web_folders.py` runs the judge on synthetic runs, and the finder and the reuse check on more shapes of
app. All rows skip with `skip=true` off Windows. No row reads the pages of an EXE built by Nuitka.

```
self.flask.pages
self.flask.pages.edit
self.flask.pages.reuse
```

## selfapps-unused-pkg NDJSON rows (selfapps_unused_pkg.ps1, contract-uv lane only, GATING)

CLAUDE.md Item 131, README REQ-007.12 (a curated dynamic-import package is collected only when the program uses it and the
interpreter has it installed, so an unused library never enters the build). `self.collect.unused` is one default bootstrap of a
program that uses the standard library only, in `tests/~selftest_unused` (environment name `_selftest_unused`), whose
`requirements.txt` names `plotly`. It passes only when the bootstrap ends with state `ok` and exit code 0 and builds
`dist\_selftest_unused.exe`, the pip freeze of the run lists plotly, PyInstaller's archive viewer (`-l -r -b`) lists at least 40
entries and a `json` entry and no line that names plotly in any letter case, the setup log holds no `Pre-build collect-submodules:`
line with `--collect-submodules=plotly`, the EXE the row starts prints `UNUSED_APP_RAN frozen=True items=[1, 2]` and
`UNUSED_PROBE stdlib=True unused=False`, and the control (`unusedctl.exe`, the same program built by hand with
`--collect-submodules=plotly`) lists plotly at least 100 times and prints `unused=True`. Evidence: 14 files under
`tests/~selftest_unused/` in the `test-logs` artifact. The row skips with `skip=true` off Windows. The judging functions, the probe
program, the launch table and the mutation tests are described in `docs/agent-interconnect.md`, "An installed package the program
never imports stays out of the EXE: `self.collect.unused` reads the EXE's own listing (Item 131)".

```
self.collect.unused
```

## selfapps-req-file NDJSON rows (selfapps_req_file.ps1, contract-uv lane only, GATING)

README REQ-005.17 to .25, found by the real-world programs `watermark_utf16_reqs` and `sales_report_stdlib_reqs` (PR #612, run
52106223009). Five default bootstraps, each in a folder of its own (`tests/~selftest_reqfile_utf16`, `_ansi`, `_names`, `_nohelper`,
`_helperfails`). `self.reqfile.ansi` (Item 149): requirements.txt is cp1252 with accented comments, which uv refuses. A run that
changes the file must also keep it as it was in `requirements.original.txt`; a run that does not must write no such file.
`self.reqfile.utf16`: requirements.txt holds `six==1.16.0` in UTF-16, as Windows PowerShell writes `pip freeze > requirements.txt`,
and the program also imports colorama, which the scan adds. `self.reqfile.names`: requirements.txt lists `os`, `tkinter` and
`datetime` beside `six==1.16.0`. `self.reqfile.nohelper`: the check cannot be written (`HP_TEST_FORCE_EMIT_FAIL`), the window says so
and the run goes on. `self.reqfile.helperfails`: the same when the check stops with exit code 3 (a folder has the name of its
temporary file). Each passes only when the file is plain text with every line it had (the module names behind a
`#`), the window says what was changed and why, the first install succeeded, the warnfix repair installed nothing, the EXE's
verification run exited 0 with six 1.16.0, and the bootstrap ended with state `ok` and exit code 0. `details.problems` names each
broken rule, `details.requirements` is the final file. All skip with `skip=true` off Windows. The judge
(`Get-ReqFileProblems`) is run on synthetic runs by `tests/test_req_file_row.py`.

```
self.reqfile.utf16
self.reqfile.ansi
self.reqfile.names
self.reqfile.nohelper
self.reqfile.helperfails
```

## selfapps-warnfix-pypi-name NDJSON row (selfapps_warnfix_pypi_name.ps1, contract-uv lane only, GATING)

README REQ-005.9, found by the real-world program `ascii_art_opencv` (Item 136, run 50218579852): under uv the warnfix repair
asked PyPI for `opencv`, the conda-forge name, so cv2 was never installed. `run_setup.bat` `:warnfix_pypi_names` now swaps
`opencv` for `opencv-python` in `~missing_modules.txt` for every provider but conda, before the repair installs (in the batch, not
in `tools/parse_warn.py`, whose payload line has no room left under the 8191-character limit). `self.warnfix.pypi_name` is one
default bootstrap in `tests/~selftest_warnfix_pypi` of a program that imports cv2 and prints `WARNFIX_PYPI_OK` and its version,
with `opencv-python==4.3.0.36` in `requirements.txt` (no wheel for a current Python). It passes only when the pinned install
failed (the precondition: the repair is what had to supply cv2), the setup log shows `[INFO] Attempting to install: opencv-python`
and `[INFO] Installed: opencv-python` and never `Attempting to install: opencv`, the EXE's verification run exited 0, `~run.out.txt`
holds `WARNFIX_PYPI_OK`, and the bootstrap ended with state `ok` and exit code 0. `details.problems` names each broken rule and
`details.asked` lists every name the repair asked for. Evidence: 7 files under `tests/~selftest_warnfix_pypi/` in the `test-logs`
artifact. Skips with `skip=true` off Windows. The judge (`Get-WarnfixPypiProblems`) is run on synthetic runs by
`tests/test_warnfix_pypi_row.py`.

```
self.warnfix.pypi_name
```

## selfapps-scan-names NDJSON rows (selfapps_scan_names.ps1, contract-uv lane only, GATING)

README REQ-005.15 and .16, found by the real-world program `mail_merge_letters` (PR #604, run 52018457605): `import docx`
installed PyPI's `docx`, an old Python 2 package, and not `python-docx`. `self.scan.names` is one default bootstrap in
`tests/~selftest_scan_names` of a program that imports docx (listed by pipreqs and autopep723) and pptx (listed by autopep723
only; PyPI has no `pptx`, so that line failed the whole install). It passes only when `requirements.txt` lists `python-docx`
and `python-pptx` and neither import name, the first install succeeded, the warnfix repair installed nothing, the window names
both packages and their pip commands, the EXE's verification run exited 0 with `SCAN_NAMES_OK`, and the bootstrap ended with
state `ok` and exit code 0. `details.problems` names each broken rule, `details.requirements` is the final list. Skips with
`skip=true` off Windows. The judge (`Get-ScanNamesProblems`) is run on synthetic runs by `tests/test_scan_names_row.py`. `self.scan.names.nohelper` runs the same program twice more, each time with
one of the two helper payloads made unwritable (`HP_TEST_FORCE_EMIT_FAIL`): both scans stay as written, the window names no
package, and the bootstrap still ends with state `ok` and exit code 0 (judge `Get-NoHelperProblems`).

```
self.scan.names
self.scan.names.nohelper
```

## Runtime missing-module row (run_setup.bat, written only when HP_NDJSON is defined)

CLAUDE.md Item 65 slice 1. `:report_runtime_missing_module` writes `self.runtime.module_missing`
(`pass` always true, it is a finding not a verdict) once per module per bootstrap run, with
`details.module` (a plain identifier), `details.site` (`exe`, `interpreter`, `fastpath` or `checkpoint`)
and `details.provider`. No lane puts it in a shared artifact: `selfapps_runtime_modnotfound.ps1` points
`HP_NDJSON` at a private file and reports what it found in its own row `self.runtime.modnotfound`
(`rowIds`, `rowModules`).

```
self.runtime.module_missing
```

## Runtime install row (run_setup.bat, written only when HP_NDJSON is defined)

CLAUDE.md Item 65 slice 2. `:rti_row` writes `self.runtime.install` once per bootstrap run when the offer
reaches a state: `details.state` is `declined`, `not_offered`, `install_failed`, `rebuild_failed`,
`verified`, `still_missing` or `not_verified`; `details.site` is `exe` or `interpreter`; `details.provider`
is `HP_ENV_MODE`; `details.depSource` is `DEP_SOURCE` (recorded to say which source the run had; since Item 91 it no longer decides whether `requirements.txt` is edited);
`details.packages` lists what was installed (empty when nothing was). `pass` is always true. As with
`self.runtime.module_missing`, no lane puts it in a shared artifact: `selfapps_runtime_install.ps1` reads it
from a private file and judges it in its own rows.

```
self.runtime.install
```

## selfapps-lastchance NDJSON rows (selfapps_lastchance.ps1, real lane GATING, uv lane non-gating)

CLAUDE.md Item 82 slice 1 regression test, README REQ-018 and REQ-009. Each scenario is one real bootstrap of a
standard-library fixture, with the answer to the offer supplied by `HP_TEST_LASTCHANCE_ANSWER`, the automated-run
guards, or a real `set /p` read (`HP_TEST_FORCE_INTERACTIVE_LASTCHANCE`). Each row first proves its precondition
(`Entry smoke exit=3` and the fixture's own stderr), and every check on the prompt's text looks only at console text
after the heading, because the EXE verification run live-tees its own stderr to the console before the offer.
`LASTCHANCE_GROUP` picks the group (`real`, `uv`, unset runs both). Real lane (gating, nothing downloaded beyond a
normal uv bootstrap): `self.lastchance.worked` (answer W: the prompt, `Last chance: you said it worked`, no cascade,
EXE kept, row state `worked`, `passType` `user_confirmed`, site `exe`); `self.lastchance.errline` (no answer in an
automated run resolves to `automated` with no wait, and the error line `Error: a<b>c&d|e%PATH%^f "q" end` is shown
intact on the console and in the setup log, with the same non-tilde top-level names as the `worked` run and no
file named after the operators); `self.lastchance.risk` (README REQ-018.25 and the risk half of REQ-018.2, whose consent rows are `self.repair.*`, Item 97; Item 94a: read from the console of the
`worked` and `errline` runs, the text between `[C]` and `[N]` says the program runs `once more` and that `running it twice could
cause harm`, so the user is told before choosing; no extra bootstrap); `self.lastchance.choices` (README REQ-018.23 and REQ-018.39: read from the same two consoles, the eight
lines of the choice each appear exactly once, in order and directly one after the other: what may have happened, the note that `[W]` and `[N]` only change the
closing summary and nothing is saved for later runs (Item 143), `[W]` and `[N]` in plain words that do not speak of a warning not yet shown, `[R]`, and `[C]` saying
that Miniconda is downloaded if needed, the program runs once more, and a pass there makes a later run that sets up the environment again start with Miniconda; no
extra bootstrap); `self.lastchance.enter` (interpreter site via `HP_SKIP_EXE_SMOKERUN`, a bare Enter
at the real `set /p` means `neither`, and `HP_TEST_FORCE_EMIT_FAIL=HP_LAST_ERROR_LINE` only drops the last-line part:
row `hasLine` false); `self.lastchance.checkpoint_ok` (the accepted checkpoint ran the interpreter and it exited 0:
no prompt, row state `not_offered`, reason `checkpoint_ok`); `self.lastchance.exit0` (no prompt, no row).
Uv lane (non-gating because a force-stopped silent EXE and a mid-run Miniconda download can fail for transient
reasons): `self.lastchance.timeout` (exit `-1` is a window app, no prompt even with an answer supplied);
`self.lastchance.cascade` (answer C: `cascading provider uv to conda`, the program passes on conda, one prompt, one
row `cascade`, no Miniconda question); `self.lastchance.cascade_again` (the program fails on conda too: still one offer
prompt; CLAUDE.md Item 144: the conda tier asks `Did it work anyway?`, and in an automated run that question is echoed,
logs `Last chance: automated run, no Miniconda question asked`, writes the row `conda_automated` with no pass type and no
memory file). All skip with `skip=true, reason=non-windows-host` off
Windows. Expected red on the commit that adds them (no offer exists) and green once `:last_chance_offer` exists.

Item 144 (README REQ-009, uv lane) adds two more rows for that question, both on a program that exits 3 under uv and 4
under conda. `self.lastchance.conda_yes` (`HP_TEST_CONDAOK_ANSWER=Y`: the two question lines once each and directly one
after the other, judged by `Get-CondaQuestionProblems`; log `Last chance: you said it worked under Miniconda`; second offer
row `conda_confirmed` with `passType` `user_confirmed`, provider `conda`, `exitCode` `4`; `~provider.state.json` names conda
with that pass type; the plain `SETUP COMPLETE` panel and the note of the exit code once). `self.lastchance.conda_enter`
(a bare Enter at the real `set /p`, `HP_TEST_FORCE_INTERACTIVE_CONDAOK`: log `Last chance: not confirmed under Miniconda`,
row `conda_declined`, no pass type, no memory file, the caveat panel). `tests/test_conda_confirm.py` pins the batch side.
Expected red on the commit that adds them (no question exists).

Decided 2026-12-17 (README REQ-018.40 and REQ-018.41, real lane): the `worked` row also asks for the plain `SETUP COMPLETE`
panel with no caveat heading, the console line `Note: the verification run exited with code 3, and you said it worked.` once and
the plain `REQ-016: Post-flight briefing printed.` log line (details `ending`, `noteLines`, `plainPanelLog`); the `errline` row asks
for the caveat panel and no note (`ending`, `noteLines`); `self.lastchance.rerun` answers `RN` (one letter per question) on a program
that fails only as the EXE: the program runs once more through Python (`~lastchance_run.out.txt` holds `interpreter run ok` once,
the log says `Last chance: running your program once more with Python` once), the console says
`*** Your program ran with Python and exited with code 0. Choose from the list above. ***` after the offer, the second answer is
`neither`, offer rows `rerun,neither`, a `self.failfast.probe` row with site `lastchance`, the caveat panel, no cascade (details
`ranOnce`, `logged`, `saidCode`, `offerStates`, `probeSites`, `ending`).

Item 82 slice 2 adds four more uv-lane rows for the "Did it open and work?" question of a window app on the conda
tier reached through the cascade. Each scenario is one fixture that fails on uv (so the slice 1 prompt is raised and
answered `C` through `HP_TEST_LASTCHANCE_ANSWER`), then on conda stays silent until the runner force-stops it
(`HP_SMOKERUN_KILL_MS=6000`); the answer comes from `HP_TEST_WINDOWOK_ANSWER`, the automated-run guards, or a real
`set /p` (`HP_TEST_FORCE_INTERACTIVE_WINDOWOK`). `self.lastchance.window_yes` (answer Y: the question is shown once,
log `Last chance: you said the window opened and worked`, second offer row `window_confirmed` with `passType`
`user_confirmed`, provider `conda`, `exitCode` `-1`; Item 124, README REQ-018.30: the console must show the three question
lines exactly, each once and in this order, `*** Your program printed nothing, so the check stopped it after about 30 seconds. ***`,
`*** A program with a window prints nothing in this console, so that alone does not mean it failed. ***` and
`*** Did it open and work? [y/N] ***`, judged by `Get-WindowQuestionProblems`; details `questionText`, `questionProblems`);
`self.lastchance.window_enter` (a bare Enter at the real prompt:
`window_declined`, no pass type); `self.lastchance.window_auto` (no override in an automated run: the question text is
echoed, `window_automated`, no pass type, no wait); `self.lastchance.window_selfexit` (the conda-tier program exits by
itself with `-1`, the same code a force-stop produces, after the uv tier left a stale `~smokerun_killed.txt`: the
question is absent even with a Y supplied, only the slice 1 row exists, and the marker is gone). The existing
`timeout`, `cascade` and `cascade_again` rows also assert the question never shows (`windowPrompt` false). The
`selfexit` row is a negative control, so on the red run it passes for the wrong reason; its precondition fields
(`Entry smoke exit=-1` on conda, `stale marker written`) are what show the old `-1` gate could not tell the two cases
apart.

```
self.lastchance.worked
self.lastchance.errline
self.lastchance.risk
self.lastchance.choices
self.lastchance.enter
self.lastchance.rerun
self.lastchance.checkpoint_ok
self.lastchance.exit0
self.lastchance.timeout
self.lastchance.cascade
self.lastchance.cascade_again
self.lastchance.conda_yes
self.lastchance.conda_enter
self.lastchance.window_yes
self.lastchance.window_enter
self.lastchance.window_auto
self.lastchance.window_selfexit
```

## selfapps-provider-memory NDJSON rows (selfapps_provider_memory.ps1, real lane GATING, uv lane non-gating)

CLAUDE.md Item 66 regression test, README REQ-009; decided 2026-10-17 (Q11, option A). Each scenario is one real
bootstrap (or two, in the same folder) of a standard-library fixture; each row asserts the reason it passes (log
lines, files, status), not only the exit code. `PROVIDER_GROUP` picks the group (`real`, `uv`, unset runs both).
Real lane (gating, nothing downloaded beyond a normal uv bootstrap): `self.provider.unset` (no switch and no file:
the normal uv run, nothing about memory or the switch in any output, and a plain uv pass writes no file);
`self.provider.invalid` (`Conda`, `miniconda` and a hostile string stop the run with one `[ERROR]` before any uv work,
and the value is never echoed or turned into a file); `self.provider.miniconda_gone` (the file names conda but
`PUBLIC` points where no Miniconda is: cleared with a visible line, normal order); `self.provider.unreadable` (a
file the bootstrapper cannot read is ignored with a visible warning and kept); `self.provider.fastpath` (a valid
cached EXE is reused before provider selection, so `PVW_PROVIDER=conda` changes nothing for that run). Uv lane
(non-gating because they download Miniconda and solve a conda environment, which can fail for transient reasons):
`self.provider.forced` (switch with Miniconda not yet installed in a fresh `PUBLIC`, an existing `.uv_env` and an
exact pin the bootstrapper itself wrote earlier: Miniconda acquired, uv venv not reused, the stale pin ignored,
nothing written); `self.provider.remember` (run 1 reaches conda through the cascade and writes the file, run 2 after
editing `requirements.txt` and the program starts at conda, says so and how to reset, skips uv, keeps the file);
`self.provider.forced_stop` (a Python version conda cannot give: stops at conda with a hint, no other provider);
`self.provider.remember_after_error` (README REQ-009.9 and REQ-009.26: both builds fail under uv through the hooks
`HP_TEST_FORCE_PYINSTALLER_FAIL=uv` and `HP_TEST_FORCE_NUITKA_FAIL=uv`, which end at the cascade, the run is in state
error, the last-chance answer C reaches conda and the build passes there: the file is written, the console says the run
had an error under uv and the program works under Miniconda, and the status reads ok; red before open question 2 was
answered B, when the state guard recorded nothing and the status read error).
All skip with `skip=true, reason=non-windows-host` off Windows. `self.lastchance.window_yes`, `.window_enter` and
`.window_auto` also read the file: only an explicit yes on the conda tier records `user_confirmed`. Expected red on the
commit that adds them (no memory and no switch exist) and green once they do.

```
self.provider.unset
self.provider.invalid
self.provider.miniconda_gone
self.provider.unreadable
self.provider.fastpath
self.provider.forced
self.provider.remember
self.provider.forced_stop
self.provider.remember_after_error
```

## Last-chance offer row (run_setup.bat, written only when HP_NDJSON is defined)

CLAUDE.md Item 82 slice 1. `:lc_row` writes `self.lastchance.offer` once per call of `:last_chance_offer` that
reached a state, which is only after a non-zero verification exit on a fresh build, and an exit of `-1` counts only
when the runner really stopped a silent process on the conda tier (a program that exits by itself with `-1`
writes nothing): `details.state` is
`worked`, `cascade`, `neither`, `automated` (a guard answered) or `not_offered`; slice 2 adds `window_confirmed`,
`window_declined` and `window_automated` for the conda-tier window question (written only when the runner really
stopped a silent process, with `exitCode` `-1`); `details.reason` is set for
`not_offered` (`provider`, `cascade_approved`, `checkpoint_ok`, `runtime_install`); `details.site` is `exe` or
`interpreter`; `details.provider` is `HP_ENV_MODE`; `details.exitCode` is the failing exit; `details.passType` is
`user_confirmed` for `worked` (the Item 66 record will carry it); `details.hasLine` says whether an error line was
shown. `pass` is always true. No lane puts it in a shared artifact: `selfapps_lastchance.ps1` reads it from a private
file and judges it in its own rows.

```
self.lastchance.offer
```

## Key facts for debugging missing rows

- `self.exe.smokerun.cwd_consistency` (`tests/selfapps_exe_cwd_consistency.ps1`, real/conda-full
  lanes) is a POSITIVE proof (not an xfail) that split out of `selfapps_exedata_fail.ps1`'s former
  "plain" scenario once CLAUDE.md Item 38's CWD-mismatch fix landed -- see
  `docs/agent-interconnect.md`'s "Single-verification smoke model" section. Runs `run_setup.bat`
  TWICE against a stub app with a CWD-relative `config.json`: a fresh build and a fast-path reuse
  must BOTH succeed from the same CWD.
- `self.exe.hidden_import.exhaust` (`tests/selfapps_hidden_import_exhaust.ps1`, real/conda-full
  lanes) proves `--hidden-import` auto-recovery reaches its 3-attempt cap for real (unlike its
  one-shot-success sibling `self.exe.hidden_import`) -- the stub app rotates through 3 distinct,
  always-installed fabricated `ModuleNotFoundError`s via a state file surviving the recovery loop's
  own rebuilds (a REPEATED module name would be rejected by the tried-list exclusion instead).
- `diag.conda.available` (inline `batch-check.yml`, "Check Miniconda availability") is always
  `pass:true` (reports the observed fact only) and carries `details.available`. Present in every
  non-`HP_CACHE_CORRUPTED` lane run regardless of `matrix.mode`.
- `diag.conda.available.gate` ("Enforce Miniconda availability," the step right after) is the
  ENFORCED judgment gating 27+ `conda-full`-only self-test steps -- DOES fail the job on
  `pass:false`, `skip:true` in every other lane. Deliberately does not distinguish "Miniconda
  genuinely failed" from "a bug in this gating mechanism itself" -- both fail loud, per an
  explicit owner decision (see `docs/agent-closed-backlog.md`'s Active Backlog item 7 entry for the
  PR #390 incident this protects against).
- A row absent from the diag site means the test script either was not reached, threw before its
  `Write-NdjsonRow` call, or the lane skipped that selfapps file. Rows gated by `pyFileCount` (e.g.
  `entry.single.direct`) are absent whenever the bootstrapper repo itself is the test target.
  Check the CI step log for `[INFO] ... skipped:` messages before assuming a test regressed.
- `self.failfast.probe` (bare row, distinct from its `.fastfail`/`.alive` siblings) is emitted
  inline, gated on `HP_NDJSON` -- the current CI lane forcing the interactive branch doesn't
  populate `HP_NDJSON` for that sub-bootstrap, so this row does not currently appear in any real CI
  artifact. Registered here so its id isn't mistaken for an unexpected/typo'd addition.
- `pipreqs.install` is emitted inline right after the pipreqs package-install attempt (`pass`/
  `reason` reflecting `success`/`install_failed`/`pep723_active`/`skip_preexisting`). `pipreqs.run`
  is a PASSIVE detector (a `Check-PipreqsFailure` helper across 3 test files) that only fires and
  fails on an UNEXPECTED real pipreqs failure -- contrast with `self.stub.pipreqs_version_fail`,
  which deliberately forces the failure to prove warnfix recovers gracefully.
- `self.embed.fallback.decline`/`.real` (REQ-009 Tier 5, `selfapps_ux_hardening.ps1` -- see
  `docs/agent-interconnect.md`'s "Standalone Python-download tier" section) are reached directly
  after a forced conda failure, since embed sits right after conda in the provider order.
  `.decline` additionally forces venv/system failure so the run doesn't silently recover past
  embed's own forced failure, proving genuine tier EXHAUSTION reaches `:die` cleanly. `.real` sets
  `HP_TEST_FORCE_EMBED_REAL=1` (a narrow hole through `HP_OFFLINE_MODE`) and exercises the real
  download-verify-extract-patch-pip-canary-build-run path end-to-end. Both skip in the conda-full
  lane.
- `self.embed.dl.retry` closes the remaining gap: `:embed_dl_retry`'s genuine mid-download-
  failure-then-retry-once path (`HP_TEST_FORCE_EMBED_DL_FAIL_ONCE=1` fails only the first attempt,
  combined with `HP_TEST_FORCE_EMBED_REAL=1` so the second genuinely succeeds).

**NDJSON files and who owns them:**
- `tests/~test-results.ndjson` -- written by every `selfapps_*.ps1` test script during the CI run
  (APPENDED to). The CI "Verdict from NDJSON" step reads it immediately after upload. Later,
  `harness.ps1` DELETES it and REWRITES it with harness static check rows -- the final artifact
  content is harness rows only.
- `ci_test_results.ndjson` -- parallel aggregator written by selfapps scripts; used as fallback by
  the "Verdict from NDJSON" step if `tests/~test-results.ndjson` is empty/missing. `harness.ps1`
  does NOT read this file.
