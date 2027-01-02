# Agent Interconnectedness Map -- Python_vs_Windows

This file is loaded automatically by Claude Code via the `@docs/agent-interconnect.md`
import in CLAUDE.md. It documents the non-obvious cross-component dependencies that
future agents must understand to avoid re-introducing known failures.

Standalone hazards, rules, budgets, and procedures (batch/CMD quirks, the CMD `set` line
limit, the embedded-helper workflow, the ambient-Python lesson, etc.) live in
`docs/agent-lessons-learned.md`.

**Categorization principle:** interconnect = a dependency between two or more components
such that changing one requires understanding the other ("touch A, must understand B"). A
standalone discovered fact, hazard, budget, or procedure belongs in
`docs/agent-lessons-learned.md` instead.

**AGENT DIRECTIVE: When you discover a new interconnect or correct an existing one, update
this file immediately in the SAME commit (edit existing entries, do not only append). Keep
`docs/agent-lessons-learned.md` current too. The map must stay accurate.**

**This file is not human-facing prose -- it is loaded into every agent session via CLAUDE.md's
`@` import.** Every entry below is distilled to CURRENT-STATE facts: the rule, the mechanism, the
variable/subroutine relationship a future edit must respect. The "how we found this out" -- which
review round caught it, which fix attempt was wrong first, exact commit/run IDs -- lives in
`docs/agent-closed-backlog.md`'s "Interconnect Narrative Archive" section (read on demand). Do not
re-inflate an entry with discovery narrative when editing it; add the rule here and, if the
provenance is worth keeping, a compressed note there instead.

---

## `:define_helper_payloads` must be `call`ed before ANY subroutine using an `HP_*` payload

Every `HP_*` payload variable (~30 as of this writing) is `set` inside `:define_helper_payloads`'s
own body. `:emit_from_base64`, the shared decoder every payload consumer calls, reads the payload
via `Get-Item Env:$varName` -- if the caller's `set` line hasn't executed yet, this returns nothing
and `:emit_from_base64` silently `exit 1`s WITHOUT writing the target file, so the caller's own
`powershell -File "<target>.ps1"` fails with `The argument '<target>.ps1' ... does not exist.`

A subroutine's `:label` position in the file is IRRELEVANT -- only the RUNTIME ORDER of `call`
statements in the main flow matters. `call :define_helper_payloads` runs as one of the first two
things the main flow does (immediately before `call :merge_git_config`), specifically because
`:merge_git_config` is called earlier than almost everything else and now uses a payload
(`HP_MIGRATE_GITATTRIBUTES`, Item 60). **Before adding a new early `call` to the main flow, or
wiring a new payload into an already-early-called subroutine, verify `:define_helper_payloads` is
still called before it.** No automated test guards this ordering (`*.PayloadSync` tests only prove
byte-equality of the embedded base64, not reachability-in-time) -- a dedicated ordering guard is a
plausible future addition. (History: `docs/agent-closed-backlog.md`, CLAUDE.md Item 60 / PR #455.)

---

## Pre-flight syntax check (`:preflight_compile`, REQ-021) is a fail-open emitted helper

`:preflight_compile` emits `~preflight_check.py` (`HP_PREFLIGHT_CHECK`, `tools/preflight_check.py`) and runs
it on `%HP_ENTRY%` via `%HP_PY%`. **Exit 1 is the only code that reports a syntax error and sets
`HP_PREFLIGHT_FAILED`**; exit 0 continues; any other code, or a helper that could not be written
(`HP_TEST_FORCE_EMIT_FAIL=HP_PREFLIGHT_CHECK` simulates it), logs a `[WARN] REQ-021:` line and continues
(`:preflight_undecided`, `:preflight_no_helper`), so a broken check can never stop a program that may be valid
(REQ-021.4). The helper compiles in memory and writes nothing, which is what keeps `__pycache__` out of the
picture (REQ-021.5); do not go back to `py_compile`/`compileall`, which write a `.pyc` and exit 1 when they
cannot (Item 83). Coupled by exact strings: `Your Python program has a syntax error` and `REQ-021: entry failed`
(`self.preflight.syntax`, `self.preflight.pycache.*`), and the call site line `"%HP_PY%" "~preflight_check.py"
"%HP_ENTRY%"` plus the comment text `REQ-021: static pre-flight -- check the entry syntax` (`batch.preflight.compile`
in `tests/harness.ps1`, `BatchCallSite` in `tests/test_preflight_check.py`). The call to `:define_helper_payloads`
(see the first section) already precedes this subroutine.

**Exit 1 also runs `:syntax_hint`** (`tools/syntax_hint.py`, `HP_SYNTAX_HINT`, README REQ-021.18 and .19): it prints the
hint for a pasted `pip install` line or a `"C:\Users"` string between Python's message and `Fix the syntax error shown
above`, or nothing. It is a helper of its own because `preflight_check.py` has about 100 characters left before the
8191 limit. `selfapps_preflight.ps1` reads the changed line back from the console as the only hint line with no `***`.

**A second caller of the same helper: `:verify_find_entry_helper`** (checks the bootstrapper's own
`~find_entry.py` before entry selection) emits `~preflight_check.py` itself and runs it on the helper. It used to
run `py_compile` too, so an unwritable `__pycache__` failed it and the run stopped with `Could not determine entry
point` before `:preflight_compile` was ever reached (found by `self.preflight.pycache.unwritable`, whose row reports
`entryNotFound`/`helperCheckFailed`). Any new check of a file in the app folder must go through this helper, never
`py_compile`. Same fail-open rule as the entry check (REQ-021.4): exit 0 verifies the helper, exit 1 is a real syntax error
in it, and anything else (or a checker that could not be written) logs `[WARN] REQ-021: the find_entry syntax
check could not run` and goes on. The `helper.find_entry.syntax` row says which happened with `details.checked`
(`false` = not verified), so a pass never hides an unchecked helper. The exit code is copied to `HP_HELPER_RC`
at top level first (`if errorlevel N` is signed, so a negative code would read as 0).
The `HP_CI_SKIP_ENV` path still runs one `py_compile` on `~find_entry.py` and discards the result.

**A third caller: `:package_gate`** (README REQ-021.8 to REQ-021.14), right after `:determine_entry` on the main line and
before any package is installed. `~preflight_check.py --package` (exit 2) writes the facts to `~package_facts.json`,
`~package_gate.py` (`HP_PACKAGE_GATE`) prints the screen from them and does the writing for A and S. **It is the one
place where an entry file with valid syntax stops the run**, so what `--package` reports has to be a file that can never
start as a script: a new exception belongs in `package_facts` (as a file that sets `__package__` does), not in the
batch file. After exit 2 the run stops whatever happens next: a screen that fails goes to `:pg_no_screen`, not to
`:pg_undecided`. The answer order is `HP_TEST_PACKAGE_ANSWER`, `HP_TEST_FORCE_INTERACTIVE_PACKAGE`, `HP_CI_LANE` and
`HP_NONINTERACTIVE` (both: nothing), then `set /p`. The pending keys are discarded before the screen's first line, not
before the read (README REQ-021.20, the same reason as REQ-018.42's questions below). After A the main line runs
`endlocal`, a `cd` that starts at `%~dp0` (`endlocal` also puts back the caller's folder) and the copied `run_setup.bat`
**without `call`**, on one line: the new run must not inherit this run's `HP_*` values, and `call` would expand a percent
sign in a program argument a second time. That is why it is not inside a subroutine, and why the status file of the first
folder is written before it. The options note of REQ-016.20 (`:pfb_package_help`) goes by the entry's name and the folder
next to it, so it also shows for the starter files of REQ-002.29 and REQ-002.31.

---

## `run_tests.bat`, the "Run tests (run_tests.bat)" CI step and the two NDJSON snapshots (Item 84)

**Touch the order of the `batch-check.yml` steps around "Upload CI NDJSON" / "Run tests", `run_tests.bat`, or what
`harness.ps1`/`selftest.ps1` write, must understand all of it.** Two different NDJSON files are read by CI:
- **Pre-harness snapshot** (`ci_test_results-selftest-<lane>-...` artifact, "Verdict from NDJSON", "Enforce
  NDJSON failures for gated lanes", `lane_verdict.json`, the aggregate gate): everything the `selfapps_*.ps1` workflow
  steps and `selftests.ps1` wrote before `run_tests.bat`. `harness.ps1` deletes `tests\~test-results.ndjson` and rewrites
  it, which is why the verdict steps must stay above "Run tests".
- **Post-harness file** (`tests\~test-results.ndjson`, collected in the `test-logs-selftest-<lane>-...` artifact under
  `tests/`): the harness's `batch.*` rows plus whatever `selftest.ps1` and `selftests.ps1` append. It is read by "Gate on
  NDJSON results" (`core.setFailed` on any `pass:false`) and the iterate gate. The `batch.*` and `selftest.ps1` rows
  are NOT in the pre-harness artifact; to read one, open the `test-logs` artifact.
- **The aggregate gate is real (Item 35 criterion C6).** `selftest-gate`'s step "Enforce aggregate self-test verdict"
  has no `continue-on-error`: a `pass:false` row in the pre-harness snapshot of any of the eight lanes, or a missing,
  unexpected or duplicate lane, fails the "Aggregate self-test verdicts" check (a required check). `model-quick-fix` and
  `publish_diag` keep `if: ${{ always() }}`, so the iterate gate and the Pages publish still run when it fails
  (run `40123300274`, with a throwaway red row in `contract-uv-fail`: the aggregate job failed at that step and the
  Pages publish still succeeded). The lane verdict covers the pre-harness rows only. The post-harness `batch.*` and
  self-test rows are failed per lane by "Gate on NDJSON results", which `continue-on-error` hides on six lanes, so the
  aggregate step's `--stage post` check of `tools/check_expected_rows.py` fails on any `pass:false` row in that file too,
  listed or not (Item 35, PR #600). A row that records a
  finding writes `pass:true` plus a `details` flag, because `pass:false` is the row-level failure signal the verdict
  reads (a missing, unexpected or duplicate lane fails it separately).
  `tests/test_aggregate_gate.py` pins the step, the lane list (equal to the matrix) and the `always()` jobs; do not
  put `continue-on-error` back on the step, and re-prove with a throwaway red row if the job graph around it changes.
  **The NDJSON registry check gates through the same check** (Item 35 registry slice): `tests/test_check_ndjson_registry.py::
  test_repo_rows_and_registry_agree` runs `tools/check_ndjson_registry.py` over the real repository inside `self.pytest.unit`
  (pre-harness, every lane), so an emitted row with no `docs/agent-ndjson.md` entry, or an entry with no emission site,
  turns the aggregate check red; the `ndjson-registry-check` job has no `continue-on-error` either, but it is not a required
  status check, which is why the unit test exists. Add the registry line in the same commit as the row.
  A run cancelled by a newer push also ends with this check red on the superseded commit (its cancelled lanes wrote no
  verdict, so the aggregator fails closed); only the check on the current head counts.
- **A row exists only if its script ran, and an absent row cannot be red.** `run_tests.bat` therefore runs `selftest.ps1`
  and `selftests.ps1` even when the harness failed (it used to skip both, hiding every self-test row behind one red
  `batch.*` row), deletes their old summary files first, and counts a script that exits 0 without writing its summary
  (`tests\~selftest-summary.txt`, `tests\~selftests-summary.txt`) as a failure. A summary that cannot be deleted
  (another program holds it open) is a failure too, printed as `Could not remove the old ...`: an older file left in
  place would otherwise vouch for a run that wrote nothing. A new section added to `run_tests.bat` needs the same
  parts: always run, clear the old summary and check it is gone, fail when it is not rewritten.
- **The step's exit code is `run_tests.bat`'s.** The step used to exit 0 whenever the repo root status said
  `no_python_files` (true in every lane), which made the `exit` statements added to `selftest.ps1` and `harness.ps1`
  invisible to the job; only red rows were caught, by the Gate step. `tests/test_run_tests_step.py` pins `exit $rc`.
- Regression: `tests/selfapps_runtests_contract.ps1` runs a copy of the real `run_tests.bat` against stub scripts
  (`self.runtests.*`, every lane; the locked-summary row holds the old file open with `FileShare.Read`). The script
  must end with its own `exit 1` (a row is red) or `exit 0`: its last scenario runs a copy that exits 1 by design, and
  the pwsh step appends `exit $LASTEXITCODE`, so a script that just stops fails the step with every row green
  (`tests/test_run_tests_step.py::ContractScriptSetsItsOwnExitCode`). The red-lane behavior (the step "Run tests"
  fails, the uploads, the Gate step, the aggregate and the Pages publish still run, and the post-harness file still
  holds the self-test rows) was shown once with a deliberately red harness row on PR #496, run `38990735137`.

---

## `publish_diag` "Prep site directories" writes its outputs first (Item 100): about twenty steps read them

**Touch that step, add a step that reads `steps.prep.outputs.*`, or add an output, must understand the others.** The Pages publish
promises to survive any red lane (`publish_diag` runs under `if: ${{ always() }}`), and its step "Prep site directories"
(`id: prep`, `shell: pwsh`, `if: ${{ !cancelled() }}`) is what the rest of the job stands on: `SITE` (the `_site` folder),
`DIAG` (`_site/diag/<run>-<attempt>`), `ARTIFACTS` (`DIAG/_artifacts`) and `SHORTSHA`. All four are written to `$GITHUB_OUTPUT`
BEFORE the first `New-Item`/`Remove-Item`, because pwsh stops at the first error and an output written after a failing mkdir is
never written (an empty `ARTIFACTS` made `"${ARTIFACTS}/iterate"` read `/iterate`). A new output goes into that up-front block,
and its value must not depend on a folder existing. The consumers keep their own `if: always()`; the two `_site_prep_failed`
fallbacks ("Record iterate artifact status", "Fetch batch-check artifacts") are now a second line of defence only.
`tests/test_publish_diag_prep.py` pins the order, that every `steps.prep.outputs.NAME` the workflow reads is a name the step
writes (a renamed output or a typo fails locally), and runs the step text through `pwsh` with a run id that makes the per-run
folder name too long.

**The deploy retries have a time budget** (run `42384855330`): the job's `timeout-minutes: 40` must cover about 5 minutes of
setup, the three `actions/deploy-pages` attempts (`timeout: 300000`, `300000`, `600000`, each set in the step so the action's
10 minute default is never a term) and the two waits (`sleep 30`, `sleep 600`). A change to any of the five numbers or to the
job limit is a change to the sum; `tests/test_pages_deploy_budget.py` adds it up from the workflow text and fails with the total.

---

## The diagnostics snapshot leaves scratch folders out at every depth (`Build public diagnostics tree`, PR 557)

**Touch the step's copy block, its two exclusion lists, or what the scenarios leave in `tests/`, must understand the others.** Every matrix lane's
"Build public diagnostics tree" step copies the post-test repository into `<RUNNER_TEMP>/public/repo`, and the "Upload diagnostics bundle" step uploads it
as `diag-selftest-<lane>-<run>-<attempt>` (7 days). `publish_diag` then downloads EVERY artifact of the run into its own disk before it builds the Pages site, so
the size of these artifacts is also disk and time on the job that must never be blocked. The exclusion lists (`$diagExcludeExact`: `.git`, `site`, `dist`, `build`,
`.venv`, `.uv_env`, `~uv_bin`, `Miniconda3`; `$diagExcludePatterns`: `~embed_python*`, `*.zip`, `*.exe`) used to be applied to the top-level entries only and each kept
folder was then copied whole, so `tests/` went through with every scenario work folder's own `.uv_env`, `dist` and `build` inside it: 1.69 of 1.84 GB under `tests/`
in the contract-uv artifact of run `48799966570` (about 10 GB over the eight lanes; the logs and sources worth keeping are about 145 MB, and the nested `dist` and `build`
held three small text files). The block is now a recursive `Copy-DiagTree` that applies both lists at every depth and copies each file with `-LiteralPath` (a folder
named `[odd] dir` is a wildcard to `-Path`). Rules a change keeps:
- **The walk can never stop the step.** GitHub's `pwsh` runs with `$ErrorActionPreference = 'stop'`, and the Pages publish must not be blocked by a diagnostics copy:
  the top-level call sits in `try { Copy-DiagTree ... } catch { ... }`, each entry is copied inside its own `try`, and a file copy uses `-ErrorAction SilentlyContinue`.
- **An exclusion is a name, so a tracked file with that name would be left out of the snapshot too.** `git ls-files` shows none today; a new tracked file or folder named
  `dist`, `build` or `site` (at any depth) needs a decision, not a silent loss.
- **`tests/test_diag_snapshot_copy.py` runs the real block** (cut by its first line, `$diagExcludeExact = `, and the `# derived requirement: run 19211170783-1` comment, each exactly
  once) through `pwsh` over a scratch tree with every excluded name at the top and under three `tests/~selftest_*` folders and demands exactly the twelve wanted files; the old
  top-level-only copy is the control that must leak, and each name or pattern removed from the list must bring its folder or files back. A new exclusion goes into both the list
  and the test's `EXACT` or `PATTERN_FILES`.
- Not changed on purpose: the two lists themselves. `*.zip`, `*.exe` and `~embed_python*` now also leave out a zip, an EXE or an extracted embedded Python found below
  `tests/` (before, only the top level), no tracked file has such a name (`git ls-files`), the `index.md` "Repository snapshot" listing reads whatever arrived, and
  the Pages site is built from `logs/` and `sources/`, not from `repo/`.

---

## Expected-row baseline (Items 98, 103, 104): `tests/expected_rows/<lane>.txt`, `tests/expected_rows_post/<lane>.txt`, `tools/check_expected_rows.py` and the selftest-gate job

**Touch the lists, the tool, the "Download lane NDJSON", "Download post-harness rows" or "Aggregate verdicts" step of
`selftest-gate`, the name of either lane artifact, the "Upload post-harness rows" step, or remove/rename an NDJSON row, must
understand the others.** The aggregate gate fails on a row with
`pass:false`; a row that was never written cannot be red (Item 84: a skipped section; Item 95: a health check that never
ran). The lists close that: one file per selftest matrix lane, one row id per line, `#` comments, sorted, ASCII, LF.
- **Flow**: "Download lane NDJSON" fetches `ci_test_results-selftest-*-<run id>-<attempt>` (the pre-harness snapshot the
  "Upload CI NDJSON" step of each lane uploads; this attempt only, no `merge-multiple` because the folder name is the lane).
  "Aggregate verdicts" runs `python tools/check_expected_rows.py check --results <RUNNER_TEMP>/lane-ndjson --baseline
  tests/expected_rows --report ...` and ANDs its exit code into the same `has_failures` the enforce step reads. `$rowsRc` starts
  at 2 and `$LASTEXITCODE` is cleared first, so a missing or crashing python is a failure. Exit 0 = every listed row written,
  1 = a row or a lane's results missing, 2 = unusable input. The names of missing rows are in the step output,
  `$GITHUB_STEP_SUMMARY` ("Expected rows") and the `selftest-gate-report-*` artifact (`expected-rows.txt`/`.json`).
- **Not listed is fine, listed and absent is red.** A new row needs no list change. A PR that removes or renames a row (or
  stops a script writing it) must edit the matching list in the same change; `tests/test_expected_rows.py` checks every listed
  id against `docs/agent-ndjson.md` locally, so it says which file and id before a 2.5 hour run does.
- **Cache lane waiver**: if the lane wrote `self.cache.corrupted` or `self.cache.bootstrap.failed` it skipped its battery on
  purpose (the lane reports an infrastructure problem as such), so its list is waived for that run and the report says so. The
  waiver rows count only in the cache lane. A lane with no artifact at all is never waived.
- **Adding an id to a list**: only after it has appeared in the green runs of that lane. Regenerate with `python
  tools/check_expected_rows.py generate --results <dir of one run's artifacts> [<another run>] --baseline tests/expected_rows`
  (writes the ids present in EVERY given run, skips a waived cache run and the gate artifact, and refuses input where a run lacks a
  lane or a lane was waived in every run, writing nothing); get a run's artifacts from the
  Actions artifact download or `gh api repos/<owner>/<repo>/actions/runs/<id>/artifacts` (unzip each
  `ci_test_results-selftest-<lane>-<run>-<attempt>` into its own folder, the folder name is the lane). A conditional row
  (written only for some inputs) must not be listed.
- **Pins**: `tests/test_expected_rows.py` pins the tool, the lists (one per matrix lane, sorted, registered) and the workflow
  wiring (download before check, exit-code initialisation, `$value` ANDs all codes, report upload). It reads the workflow as text.
  The gate step itself is still pinned by `tests/test_aggregate_gate.py`.
- **A list nobody regenerates goes stale (Item 103)**: #517 added 10 rows (`self.checkpoint.risk`, `self.lastchance.risk`,
  `self.offers.*`, `self.preflight.attribution`, `self.runtime.install.risk`) to `real`, and two of them to `conda-full`,
  and no list named them, so a script that stopped writing them would have stayed green. A PR that adds rows a lane is
  meant to keep writing regenerates that lane's list (two green runs that contain the rows) or says why not in its body.
  The gate's own report counts the `unlisted` rows per lane; that count is what shows the drift. It happened again the next day
  (#522 added 13 ids to `real` and 4 to `conda-full` while Item 103 was open): the cheap check is to regenerate into a scratch
  copy of the baseline folder from the last two green runs and `diff -r` it against `tests/expected_rows`, which shows added ids
  only when nothing was removed. A third PR did it again (#523: 7 pre and 7 post ids in every lane): when one of the two runs
  predates a merged PR, the regenerated list lacks that PR's ids, so add only the new ids (`comm -13`) and keep the old ones. A fourth (#526: one pre id, not in `conda-full`, and one post id) was
  listed from a single green run of its PR, with this PR's own next run as the second observation: a listed id the run lacks turns the
  gate red with the id named. A fifth (#525: 6 `self.runtime.install.*` ids in `contract-uv`, 2 in `real`, 5 `self.workdir.*` in `conda-full`) merged while #524 was green and waiting, so the lists got the 13 ids in a merge-main commit (additions only, read from two green runs of #525's own branch, `42363117371` and `42384855330`). A sixth batch (2026-11-15: #527's 9 ids in every lane plus 3 more in `conda-full` and 1 in `real`, Item 112's 14 `self.netres.*` ids in `real`, #530's 13 ids in `contract-uv`, 103 additions in all) was listed from three green runs (`43663797289`, `43663135170`, `43637294967`): `generate` into a scratch copy of the baseline folder, then only the ids `comm -13` shows, because those runs do not all contain the `self.softfail.*` rows of #531 and the tool writes ids present in EVERY run (a plain `generate` into the real folder would have dropped them). After the change each lane's listed count equals its written count in the gate report (`expected-rows.txt`), so `not listed` is 0 for the pre lists. A seventh batch (#533 merged while #534 was in CI: 7 ids in `real`, 2 in `contract-uv`, `self.env.smoke.minicondafolder` in every lane, and `self.embed.version.isolated` of #534 itself in `real`, 18 additions) was read from the lane artifacts of the one green run each came from (`43686516159` for #533's ids, `43708161372` for the isolated row, every listed id true there) and listed in the merge-main commit, with the first run after that merge as the second observation: an id the run does not write turns the gate red with the id named, which is the check on a single-run listing. That second observation held: run `43763108492` (head `71f255a`) wrote all 18 ids and its gate report says `0 missing`. An eighth batch (2026-11-16, Item 122 of lane 2 merged while #534 was in CI: `self.corrupt.conda.evict.install`, `.evict.installfail` and `self.nivisa.present.noinstall`, `.subfolder`, `.control` in `contract-uv`, `self.nivisa.pyvisa.installed` in `real` and `conda-full`, 7 additions) was listed from two green runs that both contain the rows (`43734580455`, the push run of #535's merge, and `43763108492`): the gate report of the second run named exactly those seven ids as `not listed` (`conda-full 1, contract-uv 5, real 1`), which is how a batch is found. A run that predates the post-harness upload has the post file only in its `test-logs` artifact under `tests/`. A ninth batch (2026-11-21, 35 additions: Item 125's four `self.entry.testmodule.*` ids in every lane, Item 127's `self.netres.uv.acquire` and `.unpackfail` in `real`, Item 110's `self.optbuild.cap` in `contract-uv`) was read from the lane artifacts of two full runs for lane 3's ids (`44802327444`, `44843116242`, every listed id true in both) and of three runs for `self.optbuild.cap` (`44750686801`, `44799205275`, `44843116242`, true in each; only the last of the three had no red row anywhere, because the first two landed on the Windows image of Item 127); a local `check` of the new lists against the run `44843116242` artifacts says `0 missing, 0 not listed` in every lane before the push, and the PR's own first run is the next observation. A tenth batch (2026-12-04, Item 124 of lane 2, PR #544 merged while this lane's #546 and lane 3's #548 had just merged: `self.launch.cap.silent` and `.output` in `contract-uv`, five ids in `real`, `self.nivisa.scan.skips` and `.lookalike` in `conda-full`, 9 additions) was read from the lane artifacts of the two full green runs of that PR (`46158547337`, `46185139152`, every listed id true in both; `self.runtime.scan.skipped` had been red once, `45973055196`, and green since) and a local `check` of the three lists against the second run's artifacts says `0 missing, 0 not listed`; the gate report of each run named exactly those ids as not listed (`conda-full 2, contract-uv 2 after #549, real 5`), which is how the batch was found. An eleventh batch (2026-12-11, PR #552 of lane 2, the console wording of the checkpoint, the last-chance offer and the EXE-versus-interpreter hint: `self.checkpoint.reason`, `self.hint.runtime_mismatch` and `self.lastchance.choices` in `real`, the first two also in `conda-full`, 5 additions) was read from the lane artifacts of two full green runs of that PR (`47536468364`, `47563583927`, every listed id true in both, no `pass:false` row in the pre or the post file of either lane); the gate report of the second run named exactly those ids as not listed (`conda-full 2`, `real 3`), which is how the batch was found, and `self.lastchance.choices` is real-lane only (the conda-full scenarios do not write it), so it is not listed there. A twelfth batch (2026-12-19, the overnight PRs #562 and #564: `self.lastchance.rerun` in `real`, `self.preflight.package` and `self.preflight.package.launcher` in `real` and `conda-full`, and `self.empty_repo.deep_main_hint` and `self.empty_repo.deep_main_hint_neg` in the post list of every lane, 21 additions) was read from the lane artifacts of full green runs of two different heads (`50502693505` for #562, `50515179164` for #561 with #562 merged in, every listed id true in both; `self.lastchance.rerun` also in `50446664438` and `50474300546`); a local `check` of both stages against the second run's artifacts says `0 missing`, `0 not listed` for the pre lists and only `meta.env.mode` (never listed) not listed for the post lists. #563's seven `self.uvrecipe.*` ids were already listed in its own PR.

### The post-harness half (Item 104): a second artifact, a second list, a second exit code

`harness.ps1` (run by `run_tests.bat`) deletes `tests/~test-results.ndjson` and writes its `batch.*` rows into a new one;
`selftest.ps1` (`self.stub.*` and the other bootstrap self-tests) and `selftests.ps1` then append. None of that is in the
pre-harness snapshot, so the first lists could not see about 119 ids per lane (a harness section that stopped, the
`self.stub.*` battery of `selftest.ps1`, `entry.helper.ok`). The same two files exist for it:
- **Artifact**: the lane's "Upload post-harness rows" step (after "Append matrix mode meta row", `if: !cancelled()`) uploads
  `tests/~test-results.ndjson` as `post_harness_rows-<job>-<mode>-<run>-<attempt>`, 7 days. It is a separate artifact on purpose:
  the existing `test-logs-*` artifact is uploaded BEFORE the meta row and its `path:` list (about 55k characters) is the
  `INPUT_PATH` limit hazard CLAUDE.md's "Persisted CI run-page warnings" names; a reader of the gate should not depend on it.
  The meta row (`meta.env.mode`) is in the file but is not a test row, so it is not listed.
- **Gate**: "Download post-harness rows" (same shape as the first download, `continue-on-error`, `merge-multiple` absent) and a
  second call of the tool in "Aggregate verdicts": `--stage post --results <RUNNER_TEMP>/post-rows --baseline
  tests/expected_rows_post`. `$postRc` starts at 2 and `$LASTEXITCODE` is cleared before EACH check (a stale 0 from the first
  call must not answer for a second one that never started); `$value` ANDs `$rc`, `$rowsRc` and `$postRc`. The gate row
  `diag.selftest_gate.verdict` carries `post_rows_exit` next to `expected_rows_exit`; the step summary has "Expected
  post-harness rows" and the report artifact `expected-post-rows.txt`/`.json`. The console tag is `expected-post-rows:`.
- **Failed rows (this stage only)**: a row with `pass:false` in the post file fails the check (`expected-post-rows: FAILED
  ROW lane=... id=...`), listed or not and waiver or not. The first stage does not look at `pass`: the lane verdict does that.
- **Same rules as the first stage**: ids not counts, a conditional row is not listed, the cache lane's waiver rows
  (`self.cache.corrupted`, `self.cache.bootstrap.failed` are written to BOTH files, and "Run tests" is skipped then) waive that
  lane's post list too. Regenerate with `generate --stage post --results <one dir per run> ... --baseline
  tests/expected_rows_post`, where each run's folder holds `post_harness_rows-selftest-<lane>-<run>-<attempt>/` with the
  file inside (the file is also in the `test-logs-selftest-<lane>-...` artifact under `tests/`; copy it out and name the
  folder like the new artifact, which is how the first lists were made, from two green runs).
- **Two kinds of overlap**: `batch.*` ids are only ever post-harness (a pre list holding one could never be satisfied; a unit
  test refuses it). `selftests.ps1` runs twice per lane, once as its own workflow step and once inside `run_tests.bat`, so
  its four rows (`self.harness.started`, `self.empty_repo.msg`, `self.bootstrap.state`, `self.empty_repo.no_spurious_warn`)
  are in both lists on purpose: the post entry proves the run inside `run_tests.bat` wrote them (Item 84). The test reads the
  ids from `tests/selftests.ps1`, so a fifth row written twice is the one place to look.
- **Lane-specific rows**: `entry.helper.ok` is in the `cache` list only. `harness.ps1` writes it when the pre-harness file holds
  `helper.find_entry.syntax`, and only the `cache` pre list names that id (read from the lists, not from the code).
  It is derived from a listed row, so it is listed too; if the pre list ever drops `helper.find_entry.syntax`, drop this one.

---

## Conda transient-failure phrases (Item 93): two `findstr` lines, one harness that cuts the code out of the batch

**Touch either `findstr /i /c:"..."` line (`:conda_create_check_transient` for REQ-022.1, `:conda_bulk_install` for REQ-005.2),
the labels around them, or what the blocks read, must understand the others.** Each site searches its own temp file
(`~conda_create.tmp`, `~conda_bulk.tmp`) for `CondaHTTPError`, `Failed to fetch`, `timed out`, `ConnectionError` and, since Item 93,
`Server Error` (the `requests` wording for a 5xx that conda's sharded repodata path prints unwrapped; a 404 says `Client Error`
and is not retried). The two lists must stay equal; `tests/test_conda_transient_terms.py` fails when they drift and checks both
against real conda text with findstr's rules (case blind, literal, OR). A phrase added here is a retried failure, so it must
name a failure that waiting can fix.
- `tests/selfapps_conda_transient.ps1` (`self.conda.retry5xx.*`, real and justme-test lanes) tests the REAL code without
  Miniconda or a network: it cuts `:conda_bulk_install` (up to `:try_nuitka_tier_a`) and the create flow from
  `:conda_create_check_transient` (up to `:conda_create_failed`) out of `run_setup.bat`, wraps each in a driver, and runs it
  with cmd.exe against a stub `conda.bat` that prints a chosen text and counts its calls. Moving or renaming those four labels, or
  making a block use a variable or label the driver does not define (`EXTERNAL_LABELS` and `KNOWN_VARIABLES` in the unit test),
  fails the unit test with a message that names the script to update. The driver's `:log` only appends to a file, so a changed
  log wording is matched by the row (`transient failure detected; retrying after 15s`, `retry after transient failure also failed`).
- The test hooks `HP_TEST_FORCE_CONDA_NETWORK_FAIL` and `HP_TEST_FORCE_CONDA_CREATE_NETWORK_FAIL` still write the CondaHTTPError
  text themselves (`self.stub.conda_retry`, `self.stub.conda_create_retry` in `tests/selftest.ps1`); they prove the retry
  flow end to end, the harness above proves what the detection recognises.

---

## The REQ-013 download, check and swap code is cut out and run against a local server (Item 112)

**Touch `:download_get_pip`, `:download_miniconda_exe`, the embed download and extraction (from `set "HP_EMBED_DL_ATTEMPT=0"`), the embed folder
swap (from `set "HP_EMBED_SWAP_ATTEMPT=0"`), `:check_net_after_dl_fail`, any `curl --fail -L --retry 3` line, or a `call :log` text the script
matches, must understand `tests/selfapps_net_resilience.ps1` and `tests/test_net_resilience.py`.** The script (`self.netres.*`, real lane,
gating) cuts those five blocks out by exact trimmed lines (`Get-BatBlock -StartLine/-EndLine`), wraps each in a driver batch file (it defines
`LOG`, `TEMP`, `:log`, and for the embed block `:emit_from_base64` by copying `tools/embed_extract.ps1`, for the Miniconda block a
`:check_net_after_dl_fail` that makes one `curl` request to the server's `/checkpoint`) and runs it under cmd.exe:
- **The server**: `System.Net.HttpListener` on a free loopback port in its own runspace; one plan per path and client (`curl*` or
  `*WindowsPowerShell*` User-Agent), each plan a list of `<status>[:<body name>]` with the last item repeating, and an ordered request log
  (`<client>|<status>|<path>`). Row verdicts read that log: counts per role (`p1` primary URL, `p2` secondary) and client, and the whole order.
- **The stubs**: a C# program compiled with `csc` and copied as `ping.exe` and `curl.exe` into a scenario folder. cmd.exe searches the current
  folder before PATH, which is why the product's bare `ping`/`curl` calls reach them (the script scrubs `NoDefaultCurrentDirectoryInExePath`).
  The stub records its arguments before it does anything else and then answers from `<name>.plan` (`exit[:sleepms]`, the last item repeating).
- **Real, not stubbed**: curl and Windows PowerShell for every download, `tools/embed_extract.ps1` for checksum and extraction, `rd` and `move`
  for the folder swap (a `FileShare.Read` handle makes `rd /s /q` fail; the harness releases it when the stub ping, the pause between
  attempts, has been called once, and the stub then sleeps so the next attempt always sees the release).
- **Coupling**: the five blocks may reach only the labels and variables `tests/test_net_resilience.py` lists (the script's driver defines them);
  a new variable read in a block, a moved cut line or a reordered attempt fails that unit test with the block named. The expected counts follow
  from the batch: `--retry 3` means four curl requests, each probe of the check is tried twice, the swap has three attempts and so two pauses.
  A change of any of those numbers in `run_setup.bat` is a change to README REQ-013, the script and the unit test together.
- **Not covered by a row**: the uv download (inline in the main flow, URL not redirectable) is pinned as text only.
- **Item 116 adds three rows to the same script**, with three more cuts: the uv acquisition (`:pvw_uv_exe_skip` up to `:uv_acquire_done`, the driver puts a stub `uv.exe` under
  `~uv_bin` or leaves the folder empty), the Miniconda folder decision (the line that sets `MC` up to `:after_conda_bat_validation`, plus `:select_conda_bat`, with a scratch `PUBLIC` that
  holds a stub `condabin\conda.bat` or nothing) and the same get-pip.py block run with `PATH` set to the System32 folders (`where curl` and `where powershell` are recorded; the server
  keeps the first User-Agent per path and client kind, so the curl version in it is compared with `System32\curl.exe --version` and the PowerShell one must say `WindowsPowerShell/5.1`).
  REQ-013.12 holds when the installed binary is taken BEFORE the offline test (a gate placed in front of it makes an installed uv or Miniconda unusable offline) and Miniconda is
  installed only when `CONDA_BAT` is undefined; each has a control run with nothing installed that must show the offline skip line, so "no request" cannot pass for a missing
  gate. `tests/test_net_resilience.py` pins the order of those lines and which labels and variables the three new blocks reach (`CONDA_MAIN` and `CONDA_ALT` come from the folder block,
  which runs first in the same driver). REQ-003.1 is the weakest of the three: the bootstrapper has no version check of its own, so the row shows the runner's build at or above
  17763 and that the download code works with only the System32 programs, which is what "using the curl and PowerShell that Windows ships" can be tested as.
- **Item 127 adds two rows on the same uv cut (`self.netres.uv.acquire`, `.unpackfail`; README REQ-009.22 and .23), and the unpack line they judge is the one place in the file
  that is raw .NET on purpose.** The cut runs from `:pvw_uv_exe_skip` to `:uv_acquire_done`, so it covers the download, the `for %%S in ("%HP_UV_ZIP%")` size test, the unpack, the
  `del` of the archive, the verdict (`HP_UV_OK`, see the Item 128 paragraph below) and the fallback lines. The server serves a zip the script builds (a stub `uv.exe` and its two companions) or a
  file of the right size that is no archive. `acquire` requires `~uv_bin\uv.exe` with the zip's length, `uvx.exe` and `uvw.exe`, one curl request and the zip removed;
  `unpackfail` requires a non-empty `uv: unpack failed: <reason>` line, the failure and fallback lines, the `~uv_bin` listing and no `uv.exe`. The reason line is the command's own output
  (`>> "%LOG%" 2>&1`); it must never pass through `:log` (arbitrary text). The unpack is `Add-Type -AssemblyName System.IO.Compression.FileSystem`, `ZipFile.OpenRead` and
  `ZipFileExtensions.ExtractToFile` with each entry under its bare `Name` (a crafted entry name cannot leave `~uv_bin`), the archive and folder read from `$env:HP_UV_ZIP` and
  `$env:HP_UV_BIN`, and no percent sign but `%LOG%` in the line. **Do not go back to `Expand-Archive`**: from the pwsh to `cmd.exe` to `powershell.exe` chain (every test and every
  lane step) the 5.1 inherits PowerShell 7's `PSModulePath` and loads its `Microsoft.PowerShell.Archive` 1.2.7, which throws `Cannot find an overload for "ExtractToDirectory"
  and the argument count: "3"` on .NET Framework (Windows image 20261116.315.1, `docs/agent-lessons-learned.md`, Item 127). `uv_unpack_problems` in `tests/test_net_resilience.py`
  pins all of it and reports `Expand-Archive` by name. The block still shares the Item 116 driver pieces (stub `uv.exe` folder, scratch `HP_SCRIPT_ROOT`, offline switch), so a
  change to the label `:uv_acquire_done` or to the `for %%S` line is a change to the script and the unit test together.
- **Item 128 adds `self.netres.uv.partial` (README REQ-009.24): the unpack's exit code is the verdict, and a `uv.exe` that exists is not.** `uv.exe` is the first entry of the archive, so a `uvx.exe` or `uvw.exe`
  that a scanner or another program holds open stops `ExtractToFile` after `uv.exe` was written. The line prints its reason and exits 1, but the batch used to take only the file test, so the run
  used that `uv.exe` and a later run took it as the cached binary once `uv --version` answered; what silently went off was everything guarded by `if exist "%HP_UVX_EXE%"` (REQ-005.12 and
  REQ-005.13). The block now clears `HP_UV_UNPACK_BAD` once before the unpack, sets it on the two lines directly after the unpack line (`if errorlevel 1` and `if not errorlevel 0`: the second one is for a
  negative code, the Item 113 rule, and nothing may sit between the unpack and those lines, not even a `rem`), and on a failure deletes `uv.exe`, `uvx.exe` and `uvw.exe` before `HP_UV_OK` is decided (a file that stays because it is held
  open is dealt with by the marker below); `HP_UV_OK` is `uv.exe` exists and no failure was flagged, and the success branch tests `if defined HP_UV_OK`, never a bare `if exist`.
  The row holds `~uv_bin\uvx.exe` open with `FileShare.Read` (the technique of `selfapps_pipreqs_output.ps1`), runs the block, and requires `UV=;REASON=acquire_failed`, the `unpack failed` line, no
  `uv.exe` left and the held file untouched; it then runs the same driver again in the same folder with the lock released and requires the full unpack (all three files with the stub's length, one more
  curl request), which shows the first failure came from the lock. The block must stay free of new subroutine calls (the driver defines `:log`,
  `:check_net_after_dl_fail` and `:uv_acquire_done` only); `uv_unpack_problems` pins the clear, the two flag lines, the adjacency, the deletions and the verdict, and its mutation cases put the old
  `if exist` verdict back. **Not covered**: no `uv --version` check right after a successful unpack (a corrupt `uv.exe` that unpacks without an error is still accepted at this point).
- **Item 128 follow-up, `self.netres.uv.survivor` (README REQ-009.25): a deletion can fail, so the file test cannot be the only memory of a failed unpack** (CodeRabbit, PR #540). A `uv.exe` that the cleanup of a
  failed unpack could not delete (another program holds it open) is found by the next run's cached-binary test, and `uv --version` answers, so it was taken as the cached uv. The block therefore writes the file
  `~uv_bin\~unpack.incomplete` right before the unpack line and removes it only on the line after the two exit code tests (`if not defined HP_UV_UNPACK_BAD`, with `HP_UV_UNPACK_DONE` set beside it); the failure
  branch never removes it. The cached-binary branch tests the marker FIRST (a warning that says an earlier unpack did not finish, then `goto :uv_acquire_download`), and after the unpack stage a marker that is still
  there with no successful unpack this run (the download failed, the archive was too small, or an earlier run was cut short) sets `HP_UV_UNPACK_BAD` too, so a survivor is deleted or at least not used and the
  verdict stays `acquire_failed`. A marker whose own deletion failed after a good unpack is not a veto (`HP_UV_UNPACK_DONE`). The row cannot plant the survivor with a lock (the unpack writes `uv.exe` itself),
  so it runs the failed unpack of the `partial` row, copies the stub program over `~uv_bin\uv.exe` and runs the block again: the second run must unpack in full without ever starting the planted file (the stub
  records each start in `uv.calls`), a third run must then take the cached binary (the control: the marker is gone, one start, no request). `uv_unpack_problems` pins the marker's write, its single guarded
  removal, the clear of `HP_UV_UNPACK_DONE` before the unpack, the veto line and that the marker test comes before the cached-binary test; its mutation cases delete the test, put it after the cached-binary test
  and remove the guard. The driver gets no new subroutine call.


---

## The venv fallback's interpreter probe is cut out and run with a stub Python (Item 113)

**Touch `:try_venv_fallback`, its canary probe line, `:venv_canary_fail`/`:venv_canary_ok`, the `[WARN] venv fallback: ...` and `[INFO] venv fallback ready:`
log texts, or the labels `:resolve_system_python` and `:download_get_pip` it calls, must understand `tests/selfapps_venv_probe.ps1` and
`tests/test_venv_probe.py`.** README REQ-023.1 says the fallback runs a probe command in the new interpreter and declines the tier when it does not pass.
The older rows (`self.venv.canary_fail`) force the decline through `HP_TEST_FORCE_VENV_CANARY_FAIL`, which skips the probe command, so they cannot show
what the real command does for the exit codes a broken interpreter gives. `tests/selfapps_venv_probe.ps1` (`self.venvprobe.*`, real lane, gating):
- **The cut**: the block from the line `:try_venv_fallback` up to the line `:try_system_fallback` (each exactly once), in a driver that defines `LOG`,
  `:log`, `:resolve_system_python` (sets `HP_SYS_CMD` and `HP_SYS_ARGS` to the stub) and `:download_get_pip` (never reached: the stub always has pip).
- **The stub**: a C# program compiled with `csc` and used as the system Python. `-m venv .\.venv` builds `.venv\Scripts\python.exe` as a copy of the stub
  itself (`VP_VENV_MODE=nofile` builds the folder and no file); any other call, which is the probe `-c "import sys"` run by the copy, exits with
  `VP_PROBE_EXIT`. Every call is appended to the `VP_LEDGER` file, so a row reads which command ran, not only what the batch logged.
- **The rows**: `.command` (the probe is called as `-c|import sys` on the venv's own interpreter and a passing exit selects the venv), `.nofile` (no interpreter
  file, so no probe at all and the tier is declined), `.declines` (exit 1, 2 and 255 each decline), `.crash` (a negative exit code, which is how Windows
  reports a missing DLL or an access violation, declines too). The verdicts are pure functions (`Get-ProbeProblems`) that `tests/test_venv_probe.py`
  runs through real `pwsh` on synthetic ledgers, so a judge that could not go red is found locally.
- **The probe reads its exit code as text** (Item 113): the line after the probe copies `%ERRORLEVEL%` to `HP_CANARY_RC` and the next compares that copy
  with `0`. The first version of the block used `if errorlevel 1`, which is true only for 1 or more, so a negative code (a missing DLL is `0xC0000135`,
  an access violation `0xC0000005`) selected a venv whose interpreter cannot start; `self.venvprobe.crash` was the row that showed it. The embedded
  Python tier's canary (`:try_embed_fallback`, `"%HP_EMBED_PY%" -c "import sys, pip"`) had the same line and got the same fix; no row runs it with a
  failing code (the tier downloads Python), so `tests/test_venv_probe.py` pins its two lines as text (`result_problems`). The copy has to sit at the top
  level of the subroutine, never inside a parenthesized block.
- **Coupling**: exactly one unindented probe line `"%HP_PY%" -c "import sys" >nul 2>&1`, placed after `:venv_create_pip_ready`; a probe line inside a parenthesized
  block would read its errorlevel at parse time (the Provider-cascade entry in `docs/agent-lessons-learned.md`).
  The unit test names the script to update when a label, a variable read or a log text moves.

---

## `.github/dependabot.yml`, `tests/test_dependabot_config.py` and the `no-automerge` label (Item 90 follow-up)

**Touch the file, the test's name lists, or `pr-automerge.yml`'s label handling, must understand the others.** Dependabot
validates the file against a schema with no extra properties: one unknown option (the old `open-pull-request-limit`)
gets the whole file rejected, with an error only in a check run on a pull request that touches the file. The test reads
the file as text (no YAML library in the pytest step) and holds its keys to lists copied from Dependabot's options
reference; a new option the file needs goes into the lists in the same change. The file sets `labels: ["no-automerge"]`
because `pr-automerge.yml` arms auto-merge for every same-repo pull request without that label (a Dependabot-triggered
run has neither PAT secret, so its `GITHUB_TOKEN` step applies; unproven until a first pull request exists). Deleting the
label from the file is the switch that lets Dependabot's pull requests merge themselves; the maintainer decided
(2026-10-31) to keep the label while a session reads the runs of the first few Dependabot pull requests, then to delete it
(the repository is meant to run without an AI agent in the critical path, CLAUDE.md's GitHub Actions entry).

**The label has to disarm, not only refuse to arm (PR #568, after PR #560 merged itself).** The three enable steps skip a PR
that carries the label, which only stops a FUTURE arming. A `check_suite` or `status` run reads no 10 minute wait (only the
`opened` run does) and arms a PR within seconds of its first check starting; native auto-merge, once armed, survives the
label, a push and a re-added label, so #560 was armed at 02:19Z, labeled at 02:45Z and merged by GitHub at 07:52Z when its
checks went green. The workflow therefore runs on `labeled` and ends with one guard step (`Disarm auto-merge on a PR labeled
no-automerge`, after the enable steps and before the diagnostics, `if: ${{ always() }}`) that disarms an open, armed PR that
carries the label (letter case ignored, like the enable steps) and fails the step if it is still armed afterwards. It only
disarms: never an enable, never a merge (PR #447). A PR WITHOUT the label stays armed, which is the feature.
`tests/test_automerge_label_guard.py` reads the structure as text and runs the guard's script through real `node` against a
fake `github` object; its mutation cases use anchors that must occur exactly once inside the guard step (`core.setFailed`,
`if (!pr.auto_merge)`, and the others), so a comment in that step may not repeat them. Note: removing the label from an
already clean PR arms nothing (the actor cannot enable), so a merge after that is made by hand.
Two rules from the review of the PR itself. (1) The guard step uses the job's own token (`github-token: ${{ github.token }}`,
the workflow declares `pull-requests: write`), never a secret: the enable steps recover from a PAT that fails
authentication by falling back to the legacy one, so a guard that took the preferred PAT would fail at its first read on
exactly those runs. (2) A `status` or `check_suite` event can name several PRs, so each is handled inside its own
`try`/`catch`, every failure is collected and the step fails ONCE after the loop (the single `core.setFailed` is also the
mutation anchor); a throw on the first PR must not leave the second armed. Limits that are accepted and stated, not hidden:
the guard runs seconds after the label event, so a PR whose last check went green in that gap is merged by GitHub first
(a PR that is clean cannot be armed at all, so the gap is only for a PR armed while checks were pending); and if the
maintainer removes the label between the guard's read and its disable call, the PR is left unarmed (a `check_suite` or
`status` run arms it again, or the merge is made by hand). The guard never enables, so it cannot close that second gap.

---

## Requirement tags on rows: four readers must agree on the format

**Touch the `req` tag format, a README shall id, or any reader below, must understand the others.** A row's `req`
value is a literal in the test script (`req = 'REQ-009, REQ-018.27'`, a `-Tag @{ req = '...' }` hashtable, or a switch
entry's hashtable) and is written to the NDJSON row verbatim. It names one requirement (`REQ-018`, `REQ-018.27`,
`REQ-005.1.17`) or several separated by commas. The readers: `tests/test_req_trace.py` (each part must be a known
number or a sub-id the README contains, any depth), `tests/test_req_shall_trace.py` (each numbered README shall must be
named by some part, or listed in `UNTRACED_SHALLS`), `tools/req_trace_table.py` (the plan doc's status table; a row
counts under each part) and `tools/req_coverage.py` (`req_coverage.json`; each part gets the row's outcome). A new
reader must split on commas. The scan is static text: `req = $variable`, a `-Req` parameter or a map such as
`$reqOf` is invisible to all four, so the tag stays a literal at the row's call site (a helper that writes rows takes a
`[hashtable]$Tag` parameter, see `Write-DmRow` in `tests/selfapps_dep_merge_later.ps1`), and a comment must not
contain the `req = '...'` shape, which would count as a tag. The README ids themselves are not moved or reused (AGENTS.md).

---

## Concurrent-instance lock (REQ-024) touches every exit path

The lock (`:acquire_lock`/`:lock_is_stale`/`:release_lock`) is released only at `:die` and
`:success`, not at every one of the file's ~100 `exit /b` sites. **Correctness is age-based
staleness, not proven release-path coverage** -- CMD has no `finally`/`trap`, so depending on
proving every exit path releases the lock is the wrong shape (Ctrl+C, a kill, power loss all
bypass any release hook regardless). The `:die`/`:success` hooks are an optimization (avoid a
stale lock for up to ~2h after an ordinary run), not the guarantee. Both are confirmed universal
funnels for the normal flow: every `call`-based consent-gate decline returns up its call chain and
continues rather than terminating directly, and the EXE fast path's early-success shortcut also
funnels through `:success`. The few pre-label `exit /b 1` sites (workspace-path-invalid guards, near
top of file) execute before the lock is acquired, so need no release call.

**`tools/audit_batch_exit_paths.py`** (not wired into CI, run by hand) inventories every label/
call/exit site and whether each label is ever `call`ed -- deliberately not a full paren-aware CFG
proof (a `called=False` result is "a hint, not proof" per its own docstring; a true parenthesized-
`if`-block-aware CFG parser was assessed as disproportionate effort). Starting point for a future
exit-path audit, not a final answer.

**Rule for a new top-level (non-`call`ed) `exit /b` site**: if reachable with an empty call stack
AND is a routine exit a real user could hit often (not a crash), add `call :release_lock` before
it -- same as `:die`/`:success` -- so a repeated-decline pattern doesn't leave stale locks.

**The same sites need the pause (Item 130, README REQ-016.8): a top-level `exit /b` that a person can reach ends with
`if not defined HP_CI_LANE pause` directly in front of it.** `:die` and `:success` always had one (the block form
`if not defined HP_CI_LANE ( pause )`), the usage stop of Item 67 has the one-line form, and until Item 130 four ends of a run had none: the
system-folder guard, the REQ-011 pre-flight stop and both `Workspace path invalid` exits (the second is what a double-click on a script on a
network share reaches, because cmd.exe cannot make a UNC folder its current folder); a person saw the window close before the message
could be read. Every CI lane carries `HP_CI_LANE`, so no earlier row could tell: `tests/selfapps_stop_pause.ps1`
(`self.stoppause.*`, contract-uv lane, gating) removes the marker from a scrubbed environment, holds standard input open and waits for
`Press any key to continue`, and the seventh row (`.marker`) sets the marker and requires that no prompt appears and the run ends by itself.
- **A new stop gets the pause in the same change**, one line in front of the `exit /b`, after `call :release_lock` and the status
  write where the stop has them (the pause is the last thing a person waits for; a lock released first is never held by a window that waits).
  `tests/test_stop_pause.py` (`FIXED_SITES`, `CONTROL_SITES`) names each stop by a unique live line and the first `exit /b` after it, so a
  new stop needs an entry there and, for a stop a scenario can reach, a scenario of the script.
- **Which stops are reached by which scenario**: `success` = no `.py` file (`No Python files detected`), `die` = `PVW_PROVIDER=zzz` (a
  `:die` before any work), `usage` = a first argument that names no file, `req011` = a dragged file from another folder, `sysdir` = the
  script copied under `%WINDIR%\Temp`, `unc` = the script started through `\\localhost\<drive>$\...` (an admin share the runner has;
  skipped with a recorded reason when the probe cannot read a token file through it). The two `if errorlevel 11` returns after
  `:determine_entry` cannot be reached any more (the pre-flight stops first); they carry the pause for consistency and are pinned as text only.
- **`cmd.exe`'s `pause` with redirected input**: with standard input closed it prints the prompt and returns at once, with an open pipe it
  waits for a byte. The rows hold the input open, wait for the prompt, check the process is still alive five seconds later, send one
  line and require the run to end; a stop with no pause ends at once, which is the red case.

---

## `:emit_from_base64`'s test-injection hook covers every future payload automatically

`HP_TEST_FORCE_EMIT_FAIL=<VARNAME>` (checked first, before the real PowerShell write): if defined
and equal to the CALL's own `%VAR%` argument, logs `[TEST]` and `exit /b 1` immediately, simulating
a genuine disk-write/AV-lock failure for that ONE payload without touching any other payload
emitted in the same run. REQ-019-compliant (absence changes nothing). Any future new embedded
helper automatically inherits this same test-injection capability with zero extra wiring.

---

## AV-Safe Build Path Tier A (`:try_nuitka_tier_a`) and hidden-import auto-recovery

**Touch either subroutine, must understand the other.** `:try_nuitka_tier_a` (Nuitka fallback when
PyInstaller's build fails) sets `HP_NUITKA_FALLBACK_USED=1` on success, and `dist\<env>.exe`
becomes a Nuitka-produced binary. `:hidden_import_recover`'s repair action is PyInstaller-specific
(`--hidden-import=X`), which does not apply to a Nuitka-built EXE. **Rule: any subroutine that can
build `dist\<env>.exe` via something other than PyInstaller must set an analogous marker, and
`:hidden_import_recover` (plus any sibling repair loop) must check it and skip (not attempt-and-
fail) when set.** Both `:hidden_import_recover` and `:dll_bundle_recover` (below) carry this guard
today, right after their own early-return checks. The warnfix-triggered rebuild (a second
PyInstaller rebuild call site) clears `HP_NUITKA_FALLBACK_USED` on its own success, since it always
uses PyInstaller -- if the EXE it just replaced was Nuitka-built, the flag must reflect the new
reality or the guard above would wrongly keep skipping repair.

**`:hidden_import_recover` pairs `--collect-submodules=X` with every `--hidden-import=X` it adds**
(accumulator `HP_PYI_HID_COLLECT`, mirrors `HP_PYI_HIDDEN_IMPORTS`'s accumulate-then-inject shape).
A `--hidden-import=X` target alone only guarantees PyInstaller follows what `X`'s own `__init__.py`
statically imports -- not every real submodule under `X/`, which a compiled C extension elsewhere
in the app can still need. Broader than strictly necessary but structurally safe: `X` is already
`find_spec`-confirmed installed by `~hidden_import_scan.py`'s own strict gate (see
`docs/agent-lessons-learned.md`'s "--hidden-import auto-recovery must stay STRICT" entry -- this
change doesn't touch what triggers that gate, only what happens once it fires). The
`[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=X` log line now also appends
`--collect-submodules=X` -- every existing consumer matches it as a PREFIX/substring, so this is
non-breaking; re-verify that holds for any future change to this log line.

(History of the two "no guard existed at all" bugs that motivated this section, and the exact CI
runs that confirmed each fix: `docs/agent-closed-backlog.md`.)

---

## Conda native-DLL bundling repair loop (`:dll_bundle_recover`, CLAUDE.md Item 24) and its two siblings

**Touch any of the three PyInstaller repair loops (`:dll_bundle_recover`, `:hidden_import_recover`,
the warnfix per-module rebuild), must understand how they chain.** `:dll_bundle_recover` repairs a
DIFFERENT failure class than `:hidden_import_recover`: a conda-installed native extension's `.pyd`
depends on a shared DLL under the env's `Library\bin` (e.g. `eccodes.dll` for `pygrib`) that
PyInstaller bundles the `.pyd` for but never discovers the DLL dependency of -- a
missing-native-library failure, not a missing-Python-module one, so `:hidden_import_recover`'s
strict `ModuleNotFoundError`-only gate correctly never fires for it.

**Detects at BUILD time** (reacts to PyInstaller's own build-log warning, `WARNING: Library not
found: could not resolve 'X.dll'...`), called from `:run_entry_smoke` right before
`:run_exe_smokerun` -- one guaranteed-failing verification cycle earlier than a runtime-only design
could. `HP_LOG_SIZE_BEFORE` (a byte-offset snapshot taken right before the fresh-build attempt)
scopes the scan to THIS build's own log output, since `%LOG%` persists across runs in the same app
directory.

**Detection runs first and UNCONDITIONALLY, independent of provider/Nuitka.** `next_dll_target()`
(`tools/dll_bundle_scan.py`, `HP_DLL_BUNDLE_SCAN`) parses whatever DLL name PyInstaller's own
warning names via regex (general, not hardcoded to `eccodes.dll`) -- `locate_dll()` requires the
named DLL to actually exist under the conda env's `Library\bin` (searched recursively) before
emitting anything. The actual BUNDLING action (Requirement 3) is gated on `HP_ENV_MODE=conda` (no
`Library\bin` convention elsewhere) and on `HP_NUITKA_FALLBACK_USED` being unset (same reasoning as
the hidden-import guard above) -- but detection itself always runs and always logs, so the
caveat-panel "detected, repair skipped" state (see below) is honest in both non-actionable cases.

**Tried-list is a FILE** (`~dll_bundle_tried.txt`, appended via `type ... >>`), never inline argv --
a DLL basename can legally contain a space or a cmd.exe metacharacter, which would corrupt an
unquoted inline accumulator. `tools/dll_bundle_scan.py`'s `read_tried_file()` parses it back. `main()`
continues past a named-but-not-on-disk candidate to the next one in the same log, rather than
stalling the whole loop on one stale/irrelevant warning.

**Outcome bookkeeping, the load-bearing state variables:**
- `HP_DLL_FAILED` -- set only on a genuine rebuild failure (PyInstaller errorlevel, or a missing
  post-rebuild EXE); gates whether the "bundling complete" line/state can ever fire on a failure.
  Also sets `HP_BOOTSTRAP_STATE=error` (mirrors the warnfix-rebuild's own "conservative response to
  failure" precedent). The smoke run afterward still runs regardless (see "Single-verification
  smoke model" below).
- `HP_DLL_EXHAUSTED` -- set when a real, locatable candidate DLL is found AFTER the 3-iteration cap
  is already hit, so it is correctly reported as `exhausted` (a distinct, `pass:true` NDJSON state)
  rather than being silently discarded and misreported as a clean `repaired`.
- `HP_DLL_REPAIRED` -- reset at the very top of `:dll_bundle_recover` (before ANY early-return),
  set ONLY in the genuine "repaired" branch. This is the caller's own per-call signal for "did THIS
  call actually bundle something" -- deliberately NOT `HP_DLL_ITER` (which is reset partway through
  the subroutine and would read stale/nonzero on a second call that found nothing new).
- `HP_DLL_HINT_STATE` -- set by `:emit_dll_bundle_row` BEFORE its own `HP_NDJSON`-gated early
  return (so the postflight caveat hint works even with NDJSON disabled), survives past the
  subroutine returning (NOT cleared at `:dll_bundle_recover_exit`, unlike `HP_DLL_FAILED`/
  `HP_DLL_EXHAUSTED`), and drives `:pfb_dll_hint`'s 3-bucket wording dispatch (never-attempted /
  attempted-but-incomplete / repaired-but-something-else-still-wrong). Reset once per fresh build
  attempt, same as `HP_DEP_MAYBE_INCOMPLETE`/`HP_PYI_DLLBIND`, so a tier that never calls
  `:dll_bundle_recover` this run doesn't inherit a stale hint from an earlier cascaded-away tier.

**Cross-tier/cross-pass state-leak resets are consolidated in `:run_entry_smoke`'s init block, NOT
inside `:dll_bundle_recover`/`:hidden_import_recover` themselves.** `HP_PYI_DLLBIND` (the
accumulated `--add-binary` flags) and `HP_PYI_HIDDEN_IMPORTS`/`HP_PYI_HID_COLLECT` must each be
reset EXACTLY ONCE per fresh build attempt, not once per subroutine call -- since
`:dll_bundle_recover` now runs a SECOND time per build (see below), resetting inside the subroutine
itself would wipe an earlier pass's already-accumulated flags before a later rebuild could use
them. Every rebuild command in this build lifecycle (`:dll_bundle_recover`'s own, and
`:hidden_import_recover`'s own) must thread ALL of `%HP_PYI_EXPAT% %HP_PYI_COLLECT%
%HP_PYI_DLLBIND% %HP_PYI_HIDDEN_IMPORTS% %HP_PYI_HID_COLLECT%` -- any future repair loop added to
this lifecycle must thread its own accumulated flags through every later rebuild the same way, or
an earlier loop's fix is silently discarded by a later one's rebuild.

**`:dll_bundle_recover` runs a SECOND time per fresh build, after `:hidden_import_recover`'s own
loop finishes** (`:run_exe_smokerun`'s flow calls it again there) -- a `--collect-submodules=X`
hidden-import fix can pull a package's compiled extensions into the bundle for the FIRST time,
surfacing a native-DLL warning that never existed in any earlier build (confirmed via a real
`pyproj`/`proj_9.dll` case). If that second call actually bundles something (`HP_DLL_REPAIRED=1`),
`:hidden_import_recover` gets one more bounded pass too (gated on a matching `HP_HIDDEN_REPAIRED`
flag, same reset-at-entry-before-any-early-return shape as `HP_DLL_REPAIRED`).
`:hidden_import_recover`'s own rebuild also re-snapshots `HP_LOG_SIZE_BEFORE` immediately before
its call, narrowing each pass's own scan window to just the freshest rebuild's output. **Bounded to
exactly one extra round of each subroutine, never a further interleave** -- a case needing more
than this is its own future backlog item, not solved speculatively here. The caller's own early
`if "%HP_EXE_EXIT%"=="0" goto :smokerun_ok` (previously placed right after the FIRST
`:hidden_import_recover` call) was removed -- it could skip the entire second-pass block whenever
the first call's rebuild happened to already exit 0, defeating build-time DLL detection for exactly
the case this feature exists to catch (a smoke run passing today doesn't mean the build log has
nothing left to flag for a different code path later).

**`HP_PY_DIR` (`%~dpI`, always ends in exactly one trailing backslash) must be passed as
`HP_PY_DIR_ARG` (one extra backslash appended) when immediately followed by another quoted
argument** on `~dll_bundle_scan.py`'s own command line -- an odd trailing-backslash count before a
closing quote escapes the quote instead of closing it (see `docs/agent-lessons-learned.md`'s
"single trailing backslash" entry for the general Windows-argv rule this is one instance of).
Getting this wrong makes `locate_dll()` always report "could not locate" even when the DLL is
genuinely present, since the corrupted path fails `os.path.isdir()`.

**`HP_DLL_DETECTED`/`HP_NEXT_DLL`/`HP_NEXT_DLL_PATH` need SANITIZED copies for `:log`'s own
unquoted echo and the `call`-triggered second-expansion-pass hazard** (`_SAFE` variants, computed
by the real emitted file `tools/dll_pct_sanitize.ps1`, `HP_DLL_PCT_SANITIZE` -- NOT cmd.exe
`:search=replace` substitution, which cannot reliably strip a literal `%`/`^`; see
`docs/agent-lessons-learned.md`'s "`:log` echoes UNQUOTED" entry for the full mechanism and why
this needed three attempts to get right). Every FUNCTIONAL use of the raw value (the tried-file
byte-copy, the quoted `--add-binary` argument) is untouched -- only `:log` calls use the sanitized
copies, so tried-list dedup matching is unaffected.

Every outcome of this loop (`skipped_nuitka`/`skipped_non_conda`/`repaired`/`unlocatable`/
`exhausted`/`failed_rebuild`/`failed_missing_exe`) is emitted as NDJSON id `self.dll_bundle.recover`
via `:emit_dll_bundle_row` -- see `docs/agent-ndjson.md` for the full field schema. Any future
repair loop's outcome points need the same treatment: a `call`ed emitter subroutine plus a
registered NDJSON row.

**`self.layered_e2e.chain` (`tests/selfapps_layered_e2e.ps1`) is this loop's regression test**,
proving all 4 mechanisms (REQ-009 cascade, warnfix repair, hidden-import recovery, DLL bundling)
fire together for real via a genuine `pygrib`/`eccodes.dll`/`pyproj`/`proj_9.dll` chain --
`chainPass` confirmed `true` via real CI (PR #421, `cache`-lane run `31264219121`).

(Full bug-by-bug history -- 9+ distinct real bugs found via CodeRabbit review rounds and live CI,
each with its own wrong-first-attempt trace -- lives in `docs/agent-closed-backlog.md`'s
Interconnect Narrative Archive, filed under Items 24/25/28/29.)

---

## AV-Safe Build Path requirement 9 (`:offer_optimized_build`) -- a strictly safer sibling of Tier A

**Shares `:try_nuitka_tier_a`'s Nuitka invocation but NOT its "delete first, build second" safety
posture.** Tier A runs only after PyInstaller already failed, so deleting the old EXE first is
free. `:offer_optimized_build` (called from `:smokerun_ndjson` right after
`call :run_postexec_checkpoint exe`) runs in the OPPOSITE situation: the existing EXE already
passed verification. It builds to a distinct temp name (`%ENVNAME%.optimized_build.exe`), runs its
own internal 30s-capped verification launch against that temp file, and only on CONFIRMED
build-and-run success does `move /y` swap it over the original. Every failure branch
(`goto :optbuild_cleanup`) deletes only the temp file, leaving the original untouched.

**Post-swap verification checks whether the SOURCE (temp file) is gone, not whether the
destination exists** -- the destination (the already-working original) exists before the move
regardless of outcome, so checking it can never detect a failed swap. A same-volume FILE `move /y`
onto an existing destination is atomic (fully replaces or fully fails, source consumed only on
success) -- see `docs/agent-lessons-learned.md`'s "Windows `move` onto an existing destination"
entry for why this file-move reasoning does NOT transfer to a directory swap (the embed tier's own
`:embed_swap_retry` needed a different fix for exactly that reason).

**Gated on the SAME `HP_NUITKA_FALLBACK_USED` flag Tier A sets, for the opposite reason**: Tier A's
guard checks it to SKIP a PyInstaller-only repair against a Nuitka EXE; this subroutine checks it
to skip OFFERING THE PROMPT AT ALL when Tier A already ran (the user already has an optimized-ish
build). On its own success it also sets `HP_NUITKA_FALLBACK_USED=1`.

**Cascade re-entry can offer this prompt more than once per bootstrap** -- called from the same
site as `:run_postexec_checkpoint exe`, so each cascade tier's own verification pass re-offers both
prompts fresh (each tier is a genuinely different build).

**Nuitka auto-detects an installed Visual Studio via the registry** (confirmed against
Nuitka/Nuitka#3317) -- no Developer Command Prompt/`vcvarsall.bat` needed. The hint text
referencing Visual Studio Build Tools is REACTIVE ONLY (shown after a real Nuitka build failure),
never proactive fingerprinting.

Four test scenarios (`tests/selfapps_optimized_build.ps1`, uv lane, non-gating): `accept` (real
build+swap), `forcefail` (original untouched), `swapfail` (forced swap failure, original untouched,
temp cleaned up), `decline` (prompt shown, no build attempted).

---

## The Nuitka command lines deliberately carry no `--onefile-tempdir-spec` (Item 72 follow-up)

**Touch `:try_nuitka_tier_a` or `:offer_optimized_build`'s Nuitka command, must understand this.** A static unpack
folder makes later launches faster but breaks a launch that races another on a cold folder (see
`docs/agent-lessons-learned.md`), so both lines stay exactly `-m nuitka --onefile --assume-yes-for-downloads
--remove-output --output-dir=dist -o ...`. `tests/test_nuitka_cachesafety.py` pins that (no `onefile-tempdir-spec`,
no `:nuitka_cache_arg` anywhere in the batch) and also pins `tests/selfapps_nuitka_cachesafety.ps1`'s `$prodFlags`
to the same text, so the safety build stays the production build. `tests/selfapps_nuitka_launchcache.ps1` pins its
own `$prodFlags` the same way, so a change to the shared flag text is made in `run_setup.bat` and in both scripts
together. The test pins the whole command line (`-o "<name>" "%HP_ENTRY%" >> "%LOG%" 2>&1` after the flags), so an
option added after `--output-dir=dist` is caught too. The one exception is `%HP_WEB_NUITKA%`, the page folders of a Flask app
(README REQ-007.25), which is empty for every other program.

---

## Nuitka's "unsupported Python" answer is read from `~setup.log` between a mark and a check (Item 80)

**Touch either Nuitka command line (`:try_nuitka_tier_a`, `:offer_optimized_build`), the Visual Studio hint under it, or the
Item 80 scenarios in `tests/selfapps_pvw_builder.ps1`, must understand this.** When uv's newest CPython outran Nuitka (3.15.0
against Nuitka 4.2.2, one day in October 2026) the user saw "Fallback build did not complete successfully." followed by a hint
to install Visual Studio Build Tools, which cannot help. The two sites now say what Nuitka itself said:
- `call :nuitka_unsupported_mark` is the line directly before each command and stores, in `HP_NUI_BEFORE`, how many lines of
  `~setup.log` match `The Python version .* is not supported by Nuitka` (`:nuitka_unsupported_count`, a `for /f` over `findstr` that
  counts lines itself: no pipe, so no `^|` escaping). In the failure block `call :nuitka_unsupported_check` counts again; more
  lines than at the mark sets `HP_NUI_UNSUPPORTED=1` and logs one plain sentence, and the Visual Studio hint line is
  `if not defined HP_NUI_UNSUPPORTED call :log ...`. **The mark is the point**: `~setup.log` is appended to and only rotated past 10
  MB, so "does the log contain it" would take an earlier run's answer for this one (`nuitka_failother` seeds exactly that line).
  Without a mark nothing is claimed and the old hint shows.
- Nuitka's "only experimentally supported" warning for a brand-new Python is a different line and is not counted: that build works.
  The sentence must not repeat Nuitka's own wording, or the next run would count the bootstrapper's own line
  (`tests/test_nuitka_unsupported_hint.py` pins all of this, including that the three stub lines of the scenarios agree with the
  pattern).
- **Decided: no version table in the batch.** Pre-checking the Python against a list of what Nuitka supports would go stale the way
  the problem did (4.2.2 refused 3.15, 4.3 accepted it a day later); Nuitka answers in about a second and its answer is the source of truth.
- The scenarios put a stub `nuitka.py` next to `app.py`: `python -m nuitka` finds the current folder first, so the real command
  line runs and prints the line, with nothing compiled (the real package is still installed first). `app.py` wins entry selection
  (REQ-002), so the stub is never the program. Each of the three has its own gating step in `batch-check.yml` (real and conda-full) and
  its logs in the `test-logs` artifact; they started as child runs of the `nuitka_forcefail` step while the workflow was held, and
  `tests/test_nuitka_unsupported_hint.py` now fails if a step goes missing, stops gating or leaves the two lanes.

---

## `PVW_BUILDER` (Item 71): the build-tool choice touches four sites in two build paths

**Touch the build block, `:try_nuitka_tier_a`, `:offer_optimized_build` or `:try_fast_exe`, must understand
the others.** `PVW_BUILDER=auto|pyinstaller|nuitka|both` is a super-user override (README REQ-019: absent
or `auto` is today's behavior; nothing a Prime Directive run needs depends on it). It is parsed once near
the other `PVW_` overrides into `HP_BUILDER` (lowercase, default `auto`). The raw value is compared with
`set PVW_BUILDER| findstr /x /l /i /c:"PVW_BUILDER=<choice>"` (the `PVW_PROVIDER` pattern, plus `/i` so any case is
accepted), so cmd never parses it and **no line may expand `%PVW_BUILDER%`** (a unit test forbids it); only the
normalized `HP_BUILDER` is ever expanded. An unrecognized value is logged once as `PVW_BUILDER is not one of ...;
using auto.` and is NOT echoed (`:log` echoes unquoted and the text is whatever the user typed). Where each choice acts:
- `pyinstaller`: `:try_nuitka_tier_a` returns 1 at its top (before it installs Nuitka), so all three call
  sites report the PyInstaller failure exactly as they report a failed fallback, and
  `:offer_optimized_build` returns before its prompt, so the offer is never shown.
- **Stale EXE**: `:try_nuitka_tier_a` deletes `dist\<env>.exe` as its FIRST statement, before the pyinstaller guard,
  the forced-failure hook and the Nuitka install. Any earlier return would otherwise leave an EXE from an earlier run
  for `:run_exe_smokerun` to start as this build, while the log says the code is verified through Python (the
  `:verify_no_exe_interpreter` skip is keyed on the file existing). A new early return in that subroutine must come
  after the delete. Rows: `self.builder.override` scenarios `nuitka_stale` and `pyinstaller_nofallback` (both seed a
  copy of `hostname.exe` at the EXE path: a real program that exits 0, so a wrongly started stale EXE looks like a
  passing build; a first version seeded a text file and left the step running for over ten minutes, see Item 87).
- `nuitka`: the build block in `:run_entry_smoke` skips the `pip install pyinstaller` step (one `if` chain with
  the uv and pip variants; it logs `PyInstaller is not installed for this run`), takes a branch ahead of the
  forced-PyInstaller-failure hook, never runs PyInstaller, deletes a stale PyInstaller warn file (otherwise warnfix could rebuild over
  the Nuitka EXE with PyInstaller), calls `:try_nuitka_tier_a`, and on failure reports
  `reason=builder_nuitka` through `:warn_build_incomplete`. On success it sets
  `HP_NUITKA_FALLBACK_USED` and `HP_FRESH_BUILD_OK` like Tier A, so the Nuitka-only repair-loop guards apply.
  **The delete is not the guard**: it can fail (another program holds the file open) and `~parse_warn.py` reads
  `build\<env>\warn-<env>.txt` by path, so the warnfix repair, which ends in a PyInstaller rebuild, is switched off for the
  nuitka choice where its dispatch flag is decided: `if /I "%HP_BUILDER%"=="nuitka" set "HP_WARNFIX_NEEDED="` between the
  `for /f` scan of `~missing_modules.txt` and `if defined HP_WARNFIX_NEEDED (`, on its own line (a second `if` on the
  dispatch's else-if line would capture the later else branches), with an `[INFO] PVW_BUILDER=nuitka: the warnfix repair is
  skipped` line first. Row: `self.builder.override` scenario `nuitka_warnfile` (the test holds the warn file open with
  `FileShare.Read` and requires that log line, which is only written when the surviving file was read and named a module).
- `both`: PyInstaller builds and verifies as usual, then `:offer_optimized_build` skips the question
  (`goto :optbuild_both`; the override is the consent, same reasoning as `HP_PVW_KNOWN_IDEMPOTENT`, and the
  log line says the program starts once more for up to 30 seconds; README REQ-018.35 and REQ-018.36 state both, the
  maintainer's answer of 2026-10-24, so a change to either needs the README shalls changed with it) and continues into the unchanged
  build-to-temp, verify, swap-on-success path, so a verified EXE is never replaced by an unverified one. It is
  skipped, with a log line, when the verification run did not exit 0.
- System-Python consent: `:system_build_consent_gate` words its question by `HP_BUILDER` (`goto :sbcg_nuitka_text`
  for `nuitka`, which installs Nuitka and not PyInstaller). The default wording stays byte-identical because
  `self.sysbuild.decline` matches it; `self.sysbuild.nuitka_prompt` proves the nuitka wording and that
  PyInstaller is not named.
- Fast path: a fresh cached EXE is still reused whatever the choice; `:try_fast_exe` logs that no build ran
  and that deleting `dist\<env>.exe` builds again. No builder record is kept, so changing the choice does
  not by itself trigger a rebuild.
`tests/selfapps_pvw_builder.ps1` covers it (row `self.builder.override`); `tests/test_builder_override.py`
pins the order of the guards (the fallback guard before the Nuitka install, the offer guards before the
prompt). The default order (PyInstaller first, Nuitka as fallback or elective upgrade) is deliberately
unchanged until Tier B matures (`docs/prd-av-safe-build-path.md`).

---

## Every console message is quoted in the demo doc or listed on a frozen baseline (Item 132)

**Touch a console message of `run_setup.bat` (a `call :log` or tagged-call text, an `echo` run, a prompt), `docs/demo-bootstrapper-output.md`,
`tests/demo_doc_baseline.txt`, `tests/test_demo_doc_ratchet.py`, `tools/audit_console_messages.py` or `messages()` in `tools/exe_wording.py`, must understand the others.**
The demo doc is the one place where the console wording gets read by a person (the maintainer cannot test on Windows by hand), and
`python tools/audit_console_messages.py` found 388 console lines of the batch file (366 distinct texts) that it does not quote, with nothing
to keep that number from growing with every new message. The ratchet freezes that debt and refuses new debt. The first quoting slice (the
start-up guards, the elevation line, the usage stops, the rebuild notice and the system-directory, UNC and path-length stops, in Scenarios 2, 6, 7, 10
and 18) took it from 366 to 322 entries (344 console lines). **Those numbers are the first reader's.** It saw only an `echo` that starts a line
and the first `call :log` of a line, and cut a log text at an apostrophe, so it missed the inline echoes, the tagged calls and the prompts
(CodeRabbit, PR #559); the reader was widened in that pull request, before the baseline was merged, and the list that merged is the widened one:
345 entries (372 console lines of 898 records), 23 more than the first reader's 322 (the last bullet says why the fourth review took one entry off). That is why "the list only shrinks" has no exception: the
first merged list already held everything the widened reader sees. Every later slice only lowers `BASELINE_ENTRIES` further:
- **Three rules, read from the real files** (`tests/test_demo_doc_ratchet.py`, inside `self.pytest.unit`, so on every lane): a console message
  that the doc does not quote and the baseline does not list fails, with its `run_setup.bat` line numbers; a baseline entry that the doc quotes
  now, or that no console line reads any more, fails (the list only shrinks: delete the line); and `BASELINE_ENTRIES` in the test equals the
  number of entries, so a line cannot come or go without the number changing in the same diff. A scan that reads fewer than `MIN_RECORDS` (800)
  console lines, or fewer than `MIN_PROMPTS` (8) prompts, fails too, because an extraction that silently read nothing, or only the half that
  reads an `echo` that starts a line, would leave both sides empty or short and pass (the real file has 898 records, 13 of them prompts).
- **Touched means documented.** A new message is quoted in the demo doc, in the scenario that shows it, in the same commit. A reworded message
  that was on the baseline is a NEW message: quote the new wording, delete the old text's baseline line and lower `BASELINE_ENTRIES`. Never add a
  line to the baseline to get green; the file can only get shorter. To undo the whole policy, delete the test and the baseline (nothing else
  reads either of them).
- **What counts as a message and as quoted is the audit tool's rule, not the test's.** `extract_records` returns each console message as a
  `Record`, a `(line, text)` pair that unpacks, compares and hashes like the pair of the first version, plus `.kind` (`log`, `tagged`, `echo` or `prompt`; a tagged call such as `call :die "[ERROR] ..." 3` is `tagged`, because only a
  `call :log` keeps a tag off the console).
  Two readers make them: a line reader for an `echo text` or `echo.text` that starts a line (both spellings, the last bullet says why) and the first `call :log "..."` of a line (the text runs to the closing
  double quote, so an apostrophe is part of it), and `tools/exe_wording.py`'s `messages()`, loaded by its path next to the tool (so the tool works
  as a module, as a script and under `python -I`), for what the line reader cannot see: an inline `if ... echo` or `|| echo`, either branch of a
  one-line if/else, a second log call or a prompt on the same line, a tagged call (`call :die "[ERROR] ..." 3`, `:handle_conda_failure`,
  `:warn_build_incomplete`, which echo their text) and a log call whose standard error alone is redirected (`call :log "..." 2>> "%LOG%"`
  still prints). A message both readers see is one record, by kind and text: `call :log "[DEBUG] x" & echo [DEBUG] x` is two records, because
  the echo prints whatever `:log` does with the other (a text of the wrong kind was taken for a repeat and the echo was lost; CodeRabbit,
  second review of PR #559). `messages()` reports a log call and a tagged call both as `log`, so the audit pairs each such message with a
  `call :log` text of its source line (`_log_call_texts`, which uses the sibling module's own pattern, masking and redirect rules) and calls
  the rest `tagged`. **A caret escape is decoded once, by whoever reads the text last**: `messages()` has already decoded an echo and an
  unquoted prompt, so those go through `normalize(..., decode_carets=False)`; a quoted prompt keeps its caret, as cmd.exe does inside
  double quotes; the quoted text of a log or a tagged call arrives as written and `normalize` decodes it (a second decode turned `2^^3`,
  which prints `2^3`, into `23`). **`messages()` is now a second input of this ratchet**: a change to its rules for
  what reaches the console moves the records and can make the first rule fail, so it is changed together with `tests/test_exe_wording.py`
  and this entry. `normalize` turns each `%VAR%`, `%1`/`%~dp0`/`%*` and `%%X` into one placeholder (written `<V>` in the baseline),
  `is_covered` requires every literal segment of at least 6 characters to occur somewhere in the demo doc (a caret escape such as `^(` is
  dropped from the message, because the console prints the plain character, and the doc is read with every run of whitespace as one
  space, as a message is, so a quote may keep the console's own indentation or wrap over a line break; a message with no such segment, `ERROR`, `[OK]` or `done <V> of <V>`, is judged piece by piece instead: each piece that
  holds a letter or a digit has to be in the doc and a piece of decoration only, `***` or the brackets around a placeholder, is free, so a short
  message is not covered by being short), and `classify` puts what is not
  covered into one of three buckets (not found, test-only scaffolding, log-only). Log-only is a message of kind `log` that starts with `[DEBUG]`,
  `[TRACE]` or `[INSTALL]`: `:log` keeps those off the live console unless `HP_VERBOSE_CONSOLE=1`, so a user never sees them and the doc does
  not need them (`tools/exe_wording.py`'s `HIDDEN_TAG` makes the same call). **Only `:log` hides a tag**: a direct `echo [DEBUG] ...`, a prompt
  or a tagged call (`call :die "[DEBUG] ..." 3`: `:die` echoes its text with no tag test) that starts with one reaches the console and
  stays a message the doc has to quote (no such line exists today, so the bucket is the same 17 messages). A plain `(line, text)` pair counts as kind `log`. The match is a substring heuristic, so a short or generic message can be
  "quoted" by accident, and one can stop being quoted when the doc text around it is edited; then the first rule fails and the fix is to quote it
  again, never to list it. A change to the tool's functions is a change to CI now; its command line is still a by-hand report.
- **The baseline format is part of the contract**: `#` lines at the top are the header (a `#` line after the first entry is an entry), then one
  normalized text per line, ASCII, LF, sorted and unique, with no blank line; `test_the_baseline_file_is_clean` names each flaw. To shrink it,
  quote the message, run the test and delete the line it names; no generator is committed, because the file must not grow.
- **The doc's own header names the rule** (its "House rule -- every console message is quoted here" paragraph names the three files and
  `test_the_demo_doc_header_names_the_rule` holds it there), so a person who edits the doc sees what the test will ask for.
- **Not covered**: the output of the user's program, the lines the embedded helper scripts print themselves (the audit reads only the batch
  file), and whether a quote is the RIGHT wording; that is the review of the doc, which this rule makes happen. **What the line reader does with
  a redirect**: an `echo` that starts a line and holds an unescaped `>` is not read by the line reader; it goes to `messages()` on its own,
  one line at a time, because only that reader knows which stream is redirected (`echo text 2>nul`, `echo text 2>> log.txt` and
  `echo text >&2` still print and are records, `echo a & echo b > f.txt` prints the first echo, `echo {...}> "%HP_PREFLIGHT_STATUS%"` and
  `echo "%~1"| findstr ... >nul` print nothing). The line reader used to drop every such line, the ones that print too (CodeRabbit, second
  review of PR #559). In the real file the line-start echoes with a `>` are 16 lines, 12 that write to a file and 4 that are piped into
  `findstr`, so none is a message and the record set is the same as before. **The same goes for a command separator** (third review of
  PR #559): a line-start echo with an unescaped `&`, `&&`, `||` or `|` also goes to `messages()` one line at a time, so a chained line
  (`echo a & echo b`) is one record per echo, the command after the separator (`echo done & set X=1`) is no part of the text, and an echo
  piped into a command with no `>` anywhere (`echo x| findstr y`), which the first reader took for a message, is none. A separator behind
  a caret or between double quotes is text for cmd.exe, and `messages()` applies that rule, so such a line stays one record. The real file
  has no line-start echo with a separator and no redirect (every line with a separator already went to `messages()` for its redirect), so
  that change left the record set as it was (the real file reads 898 records, 372 console lines and 345 distinct texts now). What the change prevents is a new line of that
  shape: a test-only text chained in front of a message (`echo [TEST] x & echo [WARN] y`) used to be one record that `classify()` put
  in the test-only bucket, which hid the message after it.
- **The two readers own the same echo lines, and a short message is not covered by being short** (fourth review of PR #559). `tools/exe_wording.py` reads
  `echo.text` like `echo text` (its pattern is `^@?echo(?:\.|\s+)(.*)$`), so the line reader's `_ECHO_LINE_RE` takes both spellings too. With `echo text` alone,
  `echo [INFO] documented message` followed by `echo.[WARN] newly visible message` was one block of `messages()` named for its first line, which `_wider_records`
  dropped as line-reader-owned, and the line reader's own pass skipped the dotted line, so the second message was never a record and the ratchet could not ask for its
  quote. A blank `echo.`, `echo off` and `echo on` carry no text and are no message (the guard in `_line_records`); `echo(` and `echo:` are read by neither reader and
  the file has none (its 60 `echo.` lines are 59 blank ones and `echo.>>"~dll_bundle_tried.txt"`, which writes to a file).
  `test_the_line_reader_and_exe_wording_own_the_same_echo_lines` runs both patterns over every spelling and over every line of the real file and demands the same answer,
  so a change to either reader fails there. The other half is in `is_covered`: the first version called a message whose text, placeholders dropped, was shorter than 6
  characters covered (a new `echo ERROR` needed neither a quote nor a baseline line), and asked a longer message with no 6-character piece to occur in the doc as one string
  (`dist\<V>.exe` stayed on the baseline for want of the string `dist\.exe`, although the doc quotes `dist\` and `.exe` around a value); the piecewise rule above answers both.
  On the real file and the real doc the stricter rule flipped one message to covered (`dist\<V>.exe`, its baseline line deleted) and none to uncovered.

---

## Console messages about the build: the ratchet, the exempt list, the console judge and the accept scenario read the same text (Item 123)

**Touch a `call :log`, `echo` or prompt line of `run_setup.bat` that says build, rebuild, package, bundle, smoke or verify,
`tests/exe_wording_exempt.txt`, `tools/exe_wording.py`, `tests/selfapps_sysbuild_accept.ps1` or one of the two system-Python consent gates,
must understand the others.** README REQ-007.20: every message about the build, the check run of the EXE or its failure names the artifact and
the tool in plain words, so a reader can tell it is about the optional one-file program and not about the environment, which is installed.
- **One rule, two readers.** `python tools/exe_wording.py check` (run inside `self.pytest.unit`, so on every lane, by
  `tests/test_exe_wording.py` `RealFiles`) reads the batch file as text. One message is a `call :log "..."` text (a `call :sub "[TAG] ..."`
  too), a run of consecutive line-start `echo` lines of one label, a `set /p` or `choice /M` prompt, an inline `if ... echo` or either
  branch of a one-line if/else; `[DEBUG]`, `[TRACE]` and `[INSTALL]` lines are not messages, `:log` keeps them off the console. The reader
  follows cmd.exe's own rules for the parts that decide what reaches the console: the commands of a one-line group that a redirect of
  standard output or a pipe follows (`(echo a & echo b) > f.txt`, `> f.txt 2>&1`, `| findstr`, not `||`) all write there, so none is a
  message (`_mask_redirected_groups`); a redirect of standard error or input (`2>nul`, `2>&1`, `< f.txt`, `>&2`) leaves the text on the
  console, so the group, an echo or a log call with only those is still a message. The redirects of one command apply from left to right
  (`2>nul >&2` hides the text, `>&2 2>nul` does not), a digit is a handle only at the start of a word (`echo Step 2> f.txt` prints `Step`,
  `echo Step2> f.txt` and `echo %TIME%>>log` write their text to the file) and the `&` of `>&2` is part of the redirect and chains nothing
  (`_split_redirects`, `_hides_output`, `_chain_hides`, `_hidden_after`, `_statements`). A command ends at the parenthesis that closes its
  group (`_group_end`), the redirects after that parenthesis belong to the group, and the `else` after it is read whatever the first
  branch was (`if defined X (set A=1) else (echo Building it)` is a message);
  a parenthesis escaped by a caret (`^)`) is text and ends no group; the rest of a line after a log call or a prompt is read too
  (`call :log "..." & echo ...`), and an unquoted `set /p A=text` ends at the first `&`, `|`, `<`, `>` or unmatched `)` that no quote or
  caret protects (`_prompt_span`: `set /p A=Ready? & echo ...` is a prompt and an echo, `set /p A=<file` is no prompt). A group that spans several lines and is redirected on its closing line is a stated limit: each of its
  echo lines is read as a console message. A message
  with a trigger word (build, builds, building, built, rebuild, packaging, packaged, bundle, smoke, verification, or the verb `package` with
  what it packages after it: `package your app`, `package up`, not after a determiner, so the noun of `the package your program needs` and
  of `package installation` is quiet) needs a plain word (EXE,
  `.exe`, executable, PyInstaller, Nuitka, standalone, or `%HP_FAST_EXE_PATH%`), or its normalized text (whitespace flattened, each `%VAR%`
  kept as written) must be an entry of `tests/exe_wording_exempt.txt` under a category that says why. `console --file <log>` applies the
  same rules to the timestamped lines of a real run (`self.sysbuild.wording` uses it); there an exempt entry with a `%VAR%` is a template
  that matches the filled-in line.
- **Adding or rewording a message**: say EXE or the tool in it, and insert or append rather than rewrite, because tests pin prefixes and
  substrings (`Optimized build: declined` in three scripts and `tests/test_offers_noninteractive.py`, `Pre-build collect-submodules:`,
  `[REPAIR] rebuild complete after warnfix.`, `Repair loop: declined.`, `attempting a fallback build`, the `[STATUS] Run Status: TIMED OUT
  (hit the ~30s verification cap` regex, `Your app is ready.`). A message that is honestly about something else (usage, the environment, the
  interpreter, a provider, the embedded Python, an exit code, the user's own program, a diagnostic, a prompt) is listed in the exempt file
  instead, and that list may not grow past `MAX_EXEMPT_ENTRIES` (33 in `tests/test_exe_wording.py`) without the number changing in the same
  change with a reason. An entry no message reads, one a message no longer needs and a category nobody uses fail too, so moving or
  rewording a message that has an entry means editing the entry.
- **The accept scenario's sequence is live `call :log` text.** `tests/selfapps_sysbuild_accept.ps1` waits, each once and in order, for the
  log lines of the tried tier, the REQ-014 consent, the private interpreter, the provider, the REQ-007 consent, the start of the build,
  `PyInstaller produced dist\<exe>` and the check run, and for the ready line with the EXE under it. `STEPS`, `NEVER` (the declined-path lines
  that must not appear) and `BATCH_LOG_TEXTS` in `tests/test_sysbuild_accept.py` pin each text to exactly one live line of the batch file,
  so a reworded line fails locally and names the script to update. The two consent gates (`:system_python_consent_gate` for REQ-014,
  `:system_build_consent_gate` for REQ-007.16) must keep testing `HP_TEST_SYSCON_ANSWER` and `HP_TEST_SYSBUILD_ANSWER` before the CI marker:
  the scenario sets `HP_CI_LANE` as every lane does, so that the elective offers after the build decline without waiting, and a gate that
  read the marker first would take the scenario's Y for a no.
- **The system Python is a stand-in.** A venv made from the runner's python is first on `PATH` and the other tiers fail by decree
  (`HP_OFFLINE_MODE=1`, `HP_TEST_FORCE_CONDA_FAIL=1`, `HP_TEST_FORCE_VENV_FAIL=1`), so PyInstaller is installed into the venv and never into
  the runner's own interpreter. The row shows that the bootstrapper takes the first python it finds as the system Python (the console line
  `System fallback using` must hold the venv's whole path, not just the name of its folder), builds with it and runs the EXE; it does not
  verify what is specific to a python.org installation (its folder layout, its registry entries and the `py` launcher). `tests/selfapps_sysbuild.ps1`
  holds the rows of the other answers (decline, the Nuitka wording, the CI marker).
- **The run has a `PUBLIC` of its own.** `run_setup.bat` builds `MC=%PUBLIC%\Documents\Miniconda3` and puts that folder, its `condabin`,
  `Scripts` and `Library\bin` first on `PATH` before any provider is tried, whether or not the folder exists, and the system tier takes the
  first python that `where python` finds. A Miniconda that an earlier scenario of the same job left in the runner's shared Public folder (a
  uv acquisition that failed and fell back to conda installs one there) is therefore found first and taken for the system Python: run
  `44708489835` printed `C:\Users\Public\Documents\Miniconda3\python.exe` as the interpreter and the row was red for that alone. The
  launch file sets `PUBLIC` to an empty folder next to the program folder (`~selftest_sysbuild_accept_public`, cleared by `Reset-Folder` before
  every run: a folder of an earlier run that cannot be removed ends the run with a red row and exit 1 before anything is built, because
  `Remove-Item -ErrorAction SilentlyContinue` plus `New-Item -Force` would have used it with its old content), records the value the
  bootstrapper saw in `~accept_public.txt` with `set PUBLIC>` (an `echo PUBLIC=%PUBLIC%` is cut at an ampersand of the folder name, which
  cmd.exe takes for a command separator, and `set` prints the value as it is; nothing may sit between the name and the `>`), and
  `Get-IsolationProblems` requires it to be that folder, case blind, before the console is read (the rule `tests/selfapps_embed_version.ps1`
  follows since Item 120). `tests/test_sysbuild_accept.py` pins the folder's name, the `set` line, the order (set, record, call of the
  bootstrapper), the clearing and the judge's call, runs `Reset-Folder` against a real folder, and runs the judge on a recorded runner
  `PUBLIC`, the parent folder, a missing record and an empty value. A new scenario that starts the
  bootstrapper and depends on what the machine has installed (a Miniconda, uv, a python on `PATH`) takes the same three steps: its own
  `PUBLIC`, a record of what the bootstrapper saw, a judge that requires it.
- **Floors.** `self.sysbuild.wording` needs at least 30 timestamped lines, 6 about the build, 4 that name the EXE and 1 exempt (about two
  thirds of the first real run: 48, 9, 7 after the rewording, and 2), so a console that stopped before the build cannot pass. A change to
  the real console that moves those numbers is a change to the floors in the script and to `FLOORS` of the unit test together. The row
  also needs the console to be that of a completed build (`Get-CompletionProblems`: the bootstrapper finished within its limit, and the
  console holds `PyInstaller produced dist\<exe>`, `Run Status: SUCCESS (Exit Code: 0)` and `Your standalone application is ready:`): a
  console cut off before them has fewer lines to judge and every line it did print can follow the rule.

---

## An installed package the program never imports stays out of the EXE: `self.collect.unused` reads the EXE's own listing (Item 131)

**Touch `tools/collect_submodules.py` (`DYNAMIC_PKGS`, the used-and-installed gate), `:compute_collect_flags`, its `Pre-build
collect-submodules:` log line, the `echo Interpreter: %HP_PY%` console line, the environment-name derivation or one of the three skip hooks of
the row's launch table, must understand `tests/selfapps_unused_pkg.ps1` and `tests/test_unused_pkg_row.py`.** README REQ-007.12 says an
unused library does not enter the EXE. The unit test of the double gate (`tests/test_collect_submodules.py`, `GatingMatrix`) shows what the
helper prints, and `self.collect.submodules` (`tests/selfapps_collect.ps1`) shows the pre-build step firing for a program that DOES use the
package; neither looks into an EXE of a program that does not. The row (contract-uv lane, gating from its first run):
- **One default bootstrap of a program that uses the standard library only**, in `tests/~selftest_unused` (environment `_selftest_unused`:
  the derivation of the name from the folder is `&` to `and`, then `[^A-Za-z0-9_-]` to `_`, then a leading run of `-` to `_`, so the `~`
  becomes `_` and the EXE is `dist\_selftest_unused.exe`), whose `requirements.txt` names plotly. `HP_SKIP_PIPREQS`, `HP_SKIP_AUTOPEP_DISCOVERY`
  and `HP_SKIP_NIVISA` are set so that nothing but `requirements.txt` decides what is installed (a discovery step that also found a package
  would make the premise untestable); a new discovery step that adds packages of its own needs its own skip hook in that table or the
  premise of the row is the step's, not the file's. The program asks `importlib.util.find_spec` for `json` and for a name it joins at run
  time, so no static scan, PyInstaller's included, sees an import of the package.
- **The evidence is the EXE's own table of contents**: PyInstaller's archive viewer (`python -m PyInstaller.utils.cliutils.archive_viewer -l -r -b`)
  run with the interpreter the console names on its `Interpreter:` line (a plain `echo`, so the line is the interpreter path and nothing
  else; the row takes the last one), plus the setup log (no `Pre-build collect-submodules:` line with `--collect-submodules=plotly`) and the
  two lines the EXE prints when the row starts it. A listing with fewer than 40 entries or without a `json` entry is not a listing of an EXE,
  and a bootstrap that did not install plotly (the pip freeze of the run) leaves the row without a premise, both are red.
- **The control is the premise**: the same program built by hand with `--collect-submodules=plotly` in the same interpreter (`unusedctl.exe`)
  must list plotly at least 100 times and load it. With PyInstaller 6.22.3, hooks-contrib 2026.10 and plotly 7.2.0 the default build has 124
  entries and none names plotly, the control 1831 and 1522 do (probed on Linux with real builds before the row was written). When a later
  plotly or PyInstaller makes the default EXE hold the package or the control lack it, the row goes red with that sentence; the repair is
  another curated package or fixture, never a relaxed row. **No name the listing shows may contain the package name**: the header lines of the
  listing name the EXE, so the folder and the control's name are `_selftest_unused` and `unusedctl`.
- **Not shown**: the other curated packages (sklearn, matplotlib, scipy; the unit test only), a run with `HP_ENV_MODE=system` or the cached-EXE
  fast path (`:compute_collect_flags` returns before the helper), and the two repair loops, which add `--collect-submodules` only after a failed
  check run (`self.runtime.install.submodules` shows that one). A Nuitka-built EXE is not read.
- Pins: `tests/test_unused_pkg_row.py` runs the judges through real `pwsh` on synthetic runs shaped after the real listings and keeps the batch
  side honest (the interpreter line printed once, the log line live, the derivation, the skip hooks read, plotly on the curated list).

---

## Standalone Python-download tier (REQ-009 Tier 5 by naming; executed 3rd in provider order)

**Provider chain: `uv -> conda -> embed -> venv -> system`** (embed sits right after conda, not
last-resort) -- conda and embed both front-load acquisition of a fresh/pinned interpreter; venv/
system wrap whatever's ambient and stay the true last resort (system is absolute final, gated
solely by the REQ-014 consent prompt). Both dispatch mechanisms encode this order:
`:handle_conda_failure` (linear initial fallback) and `:provider_cascade` (goto-based re-entrant
post-warnfix cascade -- see below).

**Mental model: embed behaves like `venv`, not `system`.** Both venv and embed are fully isolated
and bootstrapper-installable (safe to `pip install` into freely); system is shared/minimally-
invasive (installs consent-gated). Wherever code branches system out to a restricted/no-op path,
embed should NOT be excluded the same way.

**Two-stage PowerShell/Python split, not a single script** -- this tier runs before the
bootstrapper has secured any interpreter of its own, so per-request version-table logic cannot live
in Python until SOME interpreter exists on disk (the one this tier itself is extracting).
1. **PowerShell stage** (`tools/embed_extract.ps1`, `HP_EMBED_EXTRACT`) -- checksum verification
   (`[System.Security.Cryptography.SHA256]`, not `Get-FileHash` -- see
   `docs/agent-lessons-learned.md`'s "prefer raw .NET types" entry for why Utility-module cmdlets
   are unsafe in this invocation shape), extraction, and the `._pth` patch (uncomment
   `#import site`, regex `(?m)^#import site\r?$` to survive CRLF). Zero per-request branching.
2. **Python stage** (`tools/embed_pyver_check.py`, `HP_EMBED_PYVER_CHECK`) -- runs under the
   freshly extracted interpreter, reuses the SAME `PYSPEC` value `~detect_python.py` computes.
   **`PYSPEC` can still be empty when the tier is reached**: the main flow computes it only after
   `conda.bat` exists, so a run with neither uv nor Miniconda (the case README REQ-009 gives for this
   tier) arrives here without it and used to ignore `runtime.txt`/`pyproject.toml` silently (found by
   `self.embed.version.*`, PR #507). `:try_embed_fallback` therefore runs `~detect_python.py` under the
   fresh interpreter right after the extraction line when `PYSPEC` is undefined (`PVW_TARGET_PY` wins
   first) and logs a content-free `a Python version request was found in this folder.` line; the value
   itself is never logged (it can hold `<` and `>`). **A range picks the newest table minor it allows**
   (`pick_minor`), not the first number in the spec: `>=3.10,<4.0` stays on the newest minor, `<3.13`
   gets 3.12, and a spec no table minor allows falls back to the floor or the newest minor with the WARN.
   `EMBED_PYTHON_TABLE` maps minor -> `(patch, sha256)` for 3.10-3.15 (6 entries,
   matching python.org's currently-supported non-EOL minors, refreshed quarterly -- see CLAUDE.md's
   "Embed version table" periodic check). The `LATEST_MINOR` entry's patch/sha256 (now `"3.15"`) MUST match the
   batch-side `HP_EMBED_LATEST_PATCH`/`HP_EMBED_LATEST_SHA256` exactly --
   `tests/test_embed_tier.py`'s `BatchPythonConsistency` test enforces this.
3. **Windows self-file-lock**: the Python stage runs FROM `HP_EMBED_DIR` itself, so a version-swap
   extraction happens into a SIBLING staging directory (`HP_EMBED_DIR` + `_swap`); the actual swap
   (`rd /s /q` old + `move /y` new-into-place) happens in the BATCH caller, only after the Python
   process has fully exited and released its locks.
4. **`:embed_swap_retry` gates `move` on `rd` having genuinely cleared the destination first**
   (`if exist "%HP_EMBED_DIR%" goto :embed_swap_rd_failed`, skip `move` entirely) -- a directory
   `move` onto a still-existing destination silently NESTS the source inside it rather than failing
   cleanly, so a post-hoc "does it exist now" check cannot detect a failed `rd`. Covered end to end by
   `tests/selfapps_embed_version.ps1` (`self.embed.version.swap`/`.floor`/`.ceiling`/`.range`, real lane,
   gating): the program must really run under the requested minor, with exactly one `python3NN.dll`, no
   `~embed_python_swap` left and nothing nested, because a failed swap is silent by design (helper exit 1,
   the batch keeps the interpreter it has).

**Version selection is a small pinned table, never a live python.org scrape** (same "deterministic
execution > dynamic resolution" principle as the pipreqs 0.4.13 pin). Integrity via embedded SHA256
computed once at pin-time, never fetched over the same network path as the download.

**get-pip.py is not enough for the embedded Python: `setuptools` and `wheel` go in too (Item 146).**
From Python 3.12 on get-pip.py installs pip alone, and pip builds a package that ships no wheel
(`docopt`, which pipreqs needs) in a temporary folder that it puts on `PYTHONPATH`; the embeddable
`._pth` file makes the interpreter ignore that, so the build sees only what the interpreter itself
holds (`error: backend-unavailable ... No module named 'setuptools'`). `:try_embed_fallback`
therefore installs both right after pip, and only warns when that fails. A new place that runs a fresh
embeddable Python has the same need. Row `self.embed.sdist.build` (`tests/selfapps_embed_sdist.ps1`,
real lane, gating; README REQ-009) builds `docopt==0.6.2` on the newest table entry; a failed
install of pipreqs must name `~setup.log`, not guess a cause.

**Offline-mode test-flag exception touches two call sites**: `HP_TEST_FORCE_EMBED_REAL=1` punches a
hole through `HP_OFFLINE_MODE=1` at both `:try_embed_fallback`'s own check AND
`:download_get_pip` (reused from REQ-023b) via an intermediate `HP_GETPIP_SKIP_OFFLINE` OR
variable. A future third test flag needing `:download_get_pip`'s real download must extend both.

**Call sites** (all four wired to `embed`): `:handle_conda_failure` (initial chain, right after
conda), `:provider_cascade`'s dispatch (`:cascade_from_conda` targets `:try_embed_fallback`,
`HP_CASCADE_TRIED_EMBED` guard; `:cascade_from_embed` targets `:try_venv_fallback`), the new
`:try_embed_fallback` subroutine itself (on success: `HP_ENV_MODE=embed`, `HP_PY=<extracted
pythonXY.exe>`, `HP_BOOTSTRAP_STATE=embed_env`, leaves `HP_SKIP_PIPREQS` UNSET like venv), and the
dependency-install dispatch in `:after_env_mode_selection` (an explicit `embed` branch was added
before the system-only catch-all, or embed would silently get zero installed deps).

**Warnfix's repair-install dispatch has explicit `venv`/`embed` branches** (each a plain
`"%HP_PY%" -m pip install %%M`) plus a `system`-mode catch-all that stays a no-op but now logs
`[WARN] System fallback: skipping warnfix repair installation.` -- previously venv/embed/system all
silently no-opped while still logging as if the repair succeeded (CLAUDE.md's former Item 36).
The conda test is decided once into `HP_REPAIR_CONDA` before the chain (`HP_ENV_MODE=conda` and
`CONDA_BAT` defined) and the chain tests that flag: a second `if` nested inside the else-if chain captures
every later `else`, so the venv, embed and system branches were silently skipped outside conda mode until
2026-10-11 (see `docs/agent-lessons-learned.md`). Regression:
`tests/selfapps_warnfix_venv_repair.ps1` (uv lane, non-gating) proves the venv branch genuinely installs,
not just that the EXE eventually builds, and `tests/selfapps_cascade.ps1` reports `repairWithoutAttempt`
(a `[REPAIR]` marker with no `Attempting to install:` line) for the embed tier.

---

## uv-First Provider Architecture

### Provider selection flow

```
HP_FORCE_CONDA_ONLY=1 -> always go through Miniconda; uv never tried as primary
HP_TEST_FORCE_UV_FAIL=1 -> fires before the cached-uv check; uv never used
HP_UV_PROVIDING_PYTHON=1 -> set when uv successfully detects Python; gates Miniconda skip
```

When `HP_UV_PROVIDING_PYTHON=1`: Miniconda is not downloaded/installed; `CONDA_BAT` is never set;
all conda-dependent paths (including the corruption check) are bypassed.

### Provider cascade execution re-enters env-create (REQ-009/REQ-005.10 slice 3)

`:provider_cascade` (reached via `if defined HP_CASCADE_APPROVED goto :provider_cascade`) reuses
the existing env-create paths rather than reimplementing them:
- `uv -> conda`: `HP_ENV_MODE=conda`, `ENV_PATH=%MINICONDA_ROOT%\envs\%ENVNAME%`,
  `goto :try_conda_create`. `:cascade_acquire_conda` downloads+installs Miniconda on demand if the
  uv-first run skipped it.
- `conda -> embed`, `embed -> venv`, `venv -> system`: each `call`s the matching `:try_*_fallback`
  then `goto :after_env_mode_selection`. System is reached in any run (only gate: the REQ-014
  consent prompt; CI auto-declines via `HP_CI_LANE` unless `HP_TEST_SYSCON_ANSWER=Y`). System has
  no cascade target of its own -- terminal.

**No-loop guarantee**: each tier is marked `HP_CASCADE_TRIED_<tier>` on first use as a cascade
source; `HP_ENV_MODE` only ever advances (uv->conda->embed->venv->system). A new provider or
reordering must add a matching guard and keep the order monotonic.

**`:after_env_mode_selection` must stay safe to re-enter** (recomputes REQ/DEP_SOURCE/entry/
pyproject state from scratch every time) -- the EXE fast path is NOT re-run on cascade, and
`:run_entry_smoke`'s rebuild-skip is gated on `HP_FASTPATH_USED` (unset on a fresh build), so the
next tier genuinely rebuilds. Any new first-run-only state added here must be made idempotent.

**`runtime.txt` write-back (REQ-004) can poison a cascade re-entry with an unsatisfiable exact
pin.** Write-back fires the moment ANY provider's env setup succeeds, writing the EXACT patch
version that provider reports and reassigning `PYSPEC` to match. Since `:after_env_mode_selection`
recomputes `PYSPEC` fresh on every cascade tier, a LATER provider's own env-create call can receive
an EARLIER provider's exact patch pin verbatim (e.g. uv's `python-3.14.7` forwarded to
`conda create ... python=3.14.7` when conda-forge's own release cadence never shipped that exact
patch) -- confirmed as the real cause of a cascade dead-end via real CI (CLAUDE.md Item 24).
**Fix**: `HP_PYSPEC_WRITEBACK` (set at all 3 write-back sites) signals "the in-memory `PYSPEC` is
now write-back-derived, do not forward it across a cascade." `HP_PYSPEC_ORIGINAL` (snapshotted
immediately before each write-back reassignment) preserves a genuine user-authored pyproject/PEP
723 range so it still reaches a cascade target's solver, rather than unconditionally dropping to
"no constraint." `:try_conda_create` computes `HP_CONDA_PYSPEC_USE` (`%PYSPEC%` normally,
`%HP_PYSPEC_ORIGINAL%` when `HP_PYSPEC_WRITEBACK` is defined) and MUST use it quoted
(`"%HP_CONDA_PYSPEC_USE%"`) at both `conda create` call sites -- a PEP 440 range containing live
`<`/`>` corrupts an unquoted cmd.exe command line. Base drop-to-unconstrained behavior confirmed
via real CI (`self.layered_e2e.chain`'s `pinDropped:true`); the `HP_PYSPEC_ORIGINAL`
range-preservation path itself remains unconfirmed by a real range-constrained cascade run.

**Embed's own PYSPEC-driven version lookup is NOT (yet) given the same treatment** -- its table
lookup already degrades gracefully (falls back to oldest/newest with a WARN) rather than hard-
failing on an unresolvable exact pin the way conda's solver does. Revisit only if a real run shows
this actually misbehaving for embed specifically.

### Genuine (non-cascade) conda-create exhaustion also falls through `:conda_create_done`

Distinct from the cascade re-entry above (`HP_CASCADE_SAVED_PY` undefined here): a GENUINE FIRST
ATTEMPT where `:handle_conda_failure`'s entire embed/venv/system chain has already been tried and
failed. `:conda_create_failed`'s `call :die` now `goto`s straight to `:after_env_mode_selection`
instead of falling through into `:conda_create_done`'s body (which used to unconditionally set
`HP_PY` to a never-created path, re-detect that, and call `:handle_conda_failure` A SECOND TIME --
replaying the embed/venv attempts and the REQ-014 consent prompt twice for one real user).

**There is one stop for "no interpreter" (Item 46, README REQ-016.8, row `self.nointerp.onestop`).**
The failures on the way there (both `conda env create failed` sites, `python.exe missing`) log their
`[ERROR]` line, set state `error` and go on to `:after_env_mode_selection`. There
`if not defined HP_PY goto :no_interpreter_stop` prints the explanation (`:say_no_interpreter`, shared
with `:preflight_compile`), calls `:die` once and ends the run. A new failure that can leave no
interpreter must reach that label with `HP_PY` undefined (clear it if it was set) and must not call
`:die` itself, or the user gets two key presses again.

### Batch 1 (Item 46 Bucket A): the conda-acquisition-probe chain collapses the same way

Sibling fix, one step earlier in the acquisition flow: 5 chained sites (`conda.bat not found after
bootstrap`, `where conda`/`where python`/`python -V` not-found, `Conda not found at:`) all shared
one root cause and could previously stack 4-5 back-to-back `[ERROR]`/pause pairs before finally
reaching `:try_conda_create` and dying there too. Each of the 5 sites sets state `error`, logs its
line with `call :log` and goes to `:after_env_mode_selection`, so the only key press is the one at
`:no_interpreter_stop` (see the section above).
`:try_conda_install`'s own two failure sites (`:tci_both_failed`, Batch 6) now `call :log` and
return (they were `call :die`, the END-of-run routine: state `error`, status file, lock released, key press), because both
callers go on: the main flow falls into this chain's own top as it resumes and then tries embedded Python, venv and system,
and the cascade keeps the uv build. The `:die` that sets state `error` under conda-only mode is now the chain's own first
site (`conda.bat not found after bootstrap`), which is what `tests/selfapps_conda_bothfail.ps1` reads. Rows
`self.conda.installfail.control|lock|nopause` (real) and `.cascade` (contract-uv) in `tests/selfapps_conda_install_fail.ps1`
read the lock folder at the venv provider's start, the console text between the failure and that provider, and the status
after a cascade that could not install Miniconda. A new `call :die` inside a subroutine whose caller continues is the
same defect. A
second, independent `:try_conda_install` call site (`:cascade_acquire_conda`, the REQ-009 cascade's
own on-demand Miniconda acquisition) does NOT re-enter this chain at all -- its own fall-through
proceeds fairly directly to a conda-create attempt that already `goto`s correctly.

### Batch 4 (Item 46): six failed optional writes are warnings, and each one has a place where the run reads what it skipped

**Touch the six emit/copy sites below, the hook, or `tests/selfapps_die_writefail.ps1`, must understand the others.** A helper file
or a copy that the run can do without used to end in `call :die`, which is the END-of-run routine (state `error`, status file, lock
released, key press), in the middle of a run that was going on. Each site now logs one `[WARN]` (the dependency-list copy keeps
`[ERROR]` and state `error`, because requirements.txt is then stale on purpose) and goes on; what the run reads afterwards is
named, so a later edit cannot make the skipped file look present:
- `~detect_python.py`: `:detect_python_unwritten` leaves `PYSPEC` empty (conda picks the version, as for a folder with no request).
- `~print_pyver.py`: `goto :print_pyver_done`, so `runtime.txt` is not written for this run (the uv and env-state paths already skipped
  this helper's failed emit silently).
- `~condarc` staging and the copy into the environment: `goto :condarc_done`; every conda command names `--override-channels -c
  conda-forge` itself, so only the file that keeps a later hand-typed command on conda-forge is missing.
- `~prep_requirements.py`: `HP_PREP_UNAVAILABLE`, set at the emit and read at two places in the install block. The helper writes
  `~reqs_conda.txt` and `~reqs_pip.txt`, so with it missing the heuristic rules are skipped, the conda bulk step has no list and is
  skipped (`if not defined HP_DEP_SKIP if not defined HP_PREP_UNAVAILABLE`), and the pip step installs everything from
  requirements.txt. Clear the flag at every new `call :emit_from_base64 "~prep_requirements.py"`.
- `~detect_visa.py`: `:visa_detector_unwritten` sets `NEED_VISA=0`, logs `[VISA] skipped (detector_unavailable)` and goes to
  `visa_done`. It never logs that no import was found, because nobody looked.
- `:dm_copy_one` (the `:dm_fallback` copy of the highest ranked list): `HP_BOOTSTRAP_STATE=error` plus one `[ERROR]`. It cannot use
  `HP_DM_INSTALL_FAILED` (reset about 360 lines later, after `:dep_merge_inputs` ran); `:dep_merge_snapshot` skips the record
  because the state is `error`, so the next run merges again.
- **The test hook** `HP_TEST_FORCE_CONDARC_WRITE_FAIL` points the `.condarc` copy at a folder that does not exist. It exists because
  `HP_TEST_FORCE_EMIT_FAIL` only reaches `:emit_from_base64`, not the copy; absence changes nothing (README REQ-019).
- **Rows** (`tests/selfapps_die_writefail.ps1`, real lane `SOFTFAIL_SCENARIO=uv`, conda-full `=conda`, gating): `self.softfail.control.uv`
  / `.control.conda` (a run with nothing forced: the lock exists at the build line, no key press, state ok), then `.prep`, `.visa`,
  `.depstage` (uv lane) and `.prep.conda` (a requirements.txt, so the conda branch of the install block runs: no helper call, no conda bulk
  step, the pip step still runs), `.pyspec`, `.pyver`, `.condarc.stage`, `.condarc.write` (conda lane), each comparing with its control: the
  lock folder is still held at the "Building standalone executable" line, the key-press count did not grow, the state is the control's
  (`error` only for `.depstage`), one line of the new wording and none of the old `[ERROR]`. `tests/test_die_writefail.py` pins the six
  shapes in the batch and a mutation case puts each old `:die` back. The old `condarc` scenario of `selfapps_die_emit_fallthrough.ps1`
  now expects the `[WARN]` and the provider line.

### A future `:die`-halts-the-process change must respect one specific existing test contract

Two INDEPENDENT "exit code" signals exist: the real OS-level process exit code (currently always 0
for nearly every `:die` site, since most fall through to `:success`'s unconditional `exit /b 0`)
and the self-reported `exitCode` JSON field in `~bootstrap.status.json` (from `:write_status`'s
`%RC%` argument, entirely independent of the first). A hypothetical future change making `:die`
itself halt the process (drop `/b`) would start reflecting `%RC%` in the real exit code for the
first time. A full sweep (2026-08-18) found exactly ONE currently-gating test that hard-asserts the
OLD always-0 behavior as its own pass condition:
`tests/selfapps_entrysmoke_no_interpreter.ps1:171`, `($statusState -eq 'error') -and ($runExit -eq
0)`. Every other similarly-shaped assertion pairs with a success/recovery scenario where `:die` is
never reached, so is unaffected. **Anyone implementing this change must update this one test's
contract deliberately** (or justify exempting it) rather than discover the breakage via a red CI
run -- and re-sweep for any NEW such assertion added since 2026-08-18. Note: `:die` already
`pause`s before its `exit /b`, so the commonly-cited risk ("closes the console before a real user
reads the message") does not actually apply to converting it to a bare `exit` -- the pause already
runs first on the real-interactive-user path.

### uv uses managed-only CPython (`UV_PYTHON_PREFERENCE=only-managed`)

Set at the top of the uv acquisition block; every uv command in the process inherits it, so uv
never selects an ambient/system/conda interpreter. A user `runtime.txt`/`pyproject.toml` constraint
is still forwarded via `uv venv --python X.Y`. See `docs/agent-lessons-learned.md`'s "Ambient
Python path leakage" entry for why this exists and the companion "target modern, degrade
gracefully" rule for embedded helpers.

### Lanes and their conda state

| Lane | HP_FORCE_CONDA_ONLY | uv used | Miniconda installed | CONDA_BAT set |
|------|---------------------|---------|---------------------|---------------|
| conda-full | 1 | no | yes | yes |
| real | not set | yes (uv-first) | no | no |
| cache | not set | yes (uv-first) | maybe (cached) | maybe |
| justme-test | not set | no (HP_TEST_FORCE_UV_FAIL=1) | via JustMe | yes |
| contract-uv | not set | yes (forced) | no | no |
| uv-dl-fallback | not set | yes (forces primary URL fail, fallback used) | no | no |

### Test files that assume conda is present -- `skip=true` pattern required

Only 3 files call `Get-CondaBatPath` directly and need the guard: `selfapps_reqspec.ps1`,
`selfapps_pyproject_precedence.ps1`, `selftest.ps1` (its `self.corrupt.conda.*` rows),
`selfapps_pandas_excel.ps1` (all 6 rows). All emit `skip=true` when `HP_FORCE_CONDA_ONLY != '1'`
and conda is absent, and real failures when `HP_FORCE_CONDA_ONLY == '1'`. Every other selfapps file
either runs the full bootstrapper (uv/conda split handled internally) or is restricted to
`conda-full` by CI wiring alone (`selfapps_skiphooks.ps1`, `selfapps_pandas_excel.ps1`) rather than
needing its own guard. Template:

```powershell
if ($env:HP_FORCE_CONDA_ONLY -ne '1') {
    $myPass = $true
    $myDetails.skip = $true
    $myDetails.reason = 'conda-not-installed-uv-first'
} else {
    $myDetails.reason = "conda python missing: $condaPython"
}
```

### EXE fast path vs env-state fast path vs uv venv reuse

| Fast path | Trigger | Log line | Lane |
|-----------|---------|----------|------|
| EXE fast path (`:try_fast_exe`) | `dist\<ENVNAME>.exe` exists AND hash check = "fresh" | `Fast path: reusing ...` (non-interactive) or the interactive launch line | All lanes |
| Env-state fast path (`:env_state_fast_path`) | `~env.state.json` valid, conda env python.exe present | `Env-state fast path: reusing conda env ...` | conda mode only |
| uv venv reuse | `.uv_env\Scripts\python.exe` exists AND `import pip` succeeds | `uv: reusing existing .uv_env` | uv mode only |

**Critical order**: EXE fast path runs at the top of the file, BEFORE provider selection -- if it
fires, uv/conda logic is never reached. The env-state check and uv venv reuse only matter on a
first run or when sources changed.

**`HP_FAST_CHECK`'s freshness signal is content-hash, not mtime** (CLAUDE.md's former Item 39):
`:try_fast_exe` compares a stored `~fast_check.hash.txt` against a composite SHA256 over the
non-infra `*.py` files plus `requirements.txt`/`pyproject.toml`/`runtime.txt`. The write side is
`:write_fast_hash` (a separate subroutine, called from `:success`), gated on `HP_FRESH_BUILD_OK`
-- NOT `HP_FASTPATH_USED` (a corrected bug: `HP_FASTPATH_USED` being unset only proves the fast
path wasn't taken, not that a build succeeded; a skipped/failed rebuild leaving a STALE EXE in
place would otherwise get paired with the CURRENT (changed) source hash, making the next run
wrongly trust the stale EXE). `HP_FRESH_BUILD_OK` is reset once per fresh build attempt and set
ONLY in the genuine build-success branches (PyInstaller clean, or Tier A after PyInstaller failed).
A later repair-loop rebuild (`:hidden_import_recover`/`:dll_bundle_recover`) failing does NOT need
to unset it -- those repair bundling issues, not source content, so the initial successful build in
the same run still genuinely reflects the current source. Both the read (`:try_fast_exe`) and write
(`:write_fast_hash`) call sites share one script (`tools/fast_check.ps1`, mode-dispatched), so a
change to file enumeration/hashing logic stays in sync automatically; only a change to the CALL
SITES themselves risks drift.

**The page folders of a Flask app have a record of their own, `~web_folders.txt`** (`:web_folder_flags`, `tools/web_folders.py`, README
REQ-007.25 to .28), written before the build, not at the end of the run. A server runs until the person ends it, and a page is
often edited meanwhile: the end-of-run hash would vouch for the edited page while the EXE holds the old one. So check mode compares
the record's file hashes with the files of today, and the record itself is part of the hashed set. The `--add-data` options join
`HP_PYI_COLLECT`, which every PyInstaller line already carries; the two Nuitka lines read `HP_WEB_NUITKA`. A new build line needs one of them.

### `~dependency_source.txt`: the dependency-source record (Item 76)

`:success` writes `dependency_source=<DEP_SOURCE>` to `~dependency_source.txt` (tilde: it is
bootstrapper-internal, and the standard ignores' `~*` keeps it out of the user's git history) unless
`DEP_SOURCE` is still the `unknown` sentinel. Three CI points collect it by exact name (the test-logs
upload, `publish_diag`'s file list, and its copy pair in `batch-check.yml`);
`tests/test_dependency_source_file.py` fails if the writer and any of those drift apart, and
`self.litter.appfolder` (`selftest.ps1`, every lane) fails on any other non-tilde file the
bootstrapper leaves in the app folder, and also requires the stub entry and the tilde record in the
listing so an empty or wrong listing cannot pass. A copy named `dependency_source.txt` left by an older version
stays where it is; nothing deletes it.

**The litter row found two more non-tilde writers on its first run, both fixed with it** (run `38984687670`,
`litter` lists them): the bootstrapper's own CI marker `.ci_bootstrap_marker` (written at the top of every run,
read by `tests/harness.ps1` and written by three `batch-check.yml` steps) is now `~ci_bootstrap_marker`, and the
uv lane's autopep723 raw output `requirements.autopep.txt` is now `~requirements.autopep.txt`
(`tests/selfapps_autopep_discovery.ps1` reads it; `tools/autopep_merge.py` takes the path as an argument, its
default name is only for direct testing). Any new top-level file the bootstrapper writes needs a tilde, or a name
the user is meant to keep in the row's allow-list.

**`:try_fast_exe` runs twice per stale-EXE run, so its "not reusing" notice lives at the first call
site only** (Item 68). The top-of-file call and the one in `:run_entry_smoke`'s build gate both get an
empty `HP_FASTPATH_TOKEN` for a stale EXE. The `[INFO] Fast path: not reusing ...` line is printed right
after the first call, keyed on `HP_FAST_EXE_PATH` defined (set only when `dist\<env>.exe` exists, so a
first build prints nothing) and `HP_FASTPATH_USED` unset; putting it inside `:try_fast_exe` would print
it twice. `self.wording.rebuild_notice` reads it.

**`DEP_SOURCE` is a sentinel, not an unset flag.** It is initialized to `unknown` at the top of the file
and later set to `requirements.txt`, `pyproject`, `pep723`, `pvw_idempotent` or `pipreqs`. Any gate must
test `"%DEP_SOURCE%"=="unknown"`; `if not defined DEP_SOURCE` is never true (it hid the pipreqs
auto-detect warning until Item 68). `:success` writes `~dependency_source.txt` only when the value is not
`unknown`, so a fast-path or no-source run leaves the previous run's file alone (Item 76).

### `~dependency_installed.txt`: pip freeze output and its consumers

Written after install via `pip freeze` (uv: `uv pip freeze --python "%HP_PY%"`; conda/venv:
`"%HP_PY%" -m pip freeze`). Consumed by `selfapps_pipgap.ps1` (opencv-python check) and copied to
`~environment.lock.txt` in uv mode (the dep-check cache key `~dep_check.py` reads).

### Warnfix install + uv mode

Warnfix's per-module repair loop uses `uv pip install --python "%HP_PY%" %%M` under
`HP_ENV_MODE=uv`, `conda install -y -n "%ENVNAME%"` under conda -- `selfapps_warnfix.ps1` needs no
guard, the bootstrapper handles the split internally.

### Import names in the two scans (REQ-005.15)

`:scan_package_names` corrects `requirements.auto.txt` before it is copied to `requirements.txt` and `~requirements.autopep.txt`
before the merge. Both calls are needed: with only the first, the merge would add the wrong `docx` back beside `python-docx`.
`tools/scan_package_names.py` reads the table `_PIP` out of the emitted `~runtime_module_scan.py`, so an entry added there
changes what the first install asks for, and renaming `_PIP` breaks it (`tests/test_scan_package_names.py` uses the real table).

### autopep723 discovery merge (REQ-005.12, Tier 1)

`:after_pipreqs_run` is inserted immediately after the REQ-005.5 diff-computation log line and
immediately before the dep-check fast-path reset -- re-verify this block still sits between those
two neighbors on any future edit (depends on `requirements.txt` already being finalized by pipreqs,
and must run before `HP_DEP_SKIP`/`HP_DEP_RESULT`/`HP_UV_INSTALL_OK` reset for the fast path).
v1-scoped to `HP_ENV_MODE=uv` only, silently a no-op elsewhere (`HP_UVX_EXE`, derived from
`HP_UV_EXE` not `HP_UV_BIN` -- matters under the `PVW_UV_EXE` override, which never populates
`HP_UV_BIN`). Writes to `requirements.txt` (not `requirements.auto.txt`), so the unconditional pip
gap-fill step picks up anything Tier 1 adds regardless of dep-check fast-path state. Purely
additive merge (`tools/autopep_merge.py`, never removes/reorders existing content) -- a failure
here is non-fatal, the pipreqs-derived `requirements.txt` from earlier in the flow is already
usable. **The merge skips the program's own module and package names** (Item 88): autopep723 lists a
sibling `.py` file or folder as a third-party import, and one name PyPI does not know makes the single
atomic `uv pip install -r requirements.txt` install nothing at all (pandas, openpyxl and the rest were
left out and the EXE verification run exited 1). `local_names()` walks the whole tree below the folder that holds
`requirements.txt` (nested names count, like pipreqs), normalizes like PEP 503 and skips the same folders pipreqs ignores; its `IGNORE_DIRS`
must stay equal to the names of `HP_PIPREQS_IGNORE` in `run_setup.bat` that do not start with `~` (it skips every `~` or dot folder by
their first character), pinned by `test_ignored_folders_equal_the_pipreqs_ignore_list`; `tools/pipreqs_precheck.py` gets that list as
its argument and adds pipreqs' own built-in names (`SKIP`). Skipped names go to the setup
log as `skipped local: a,b` (the helper's stdout is appended to `%LOG%`). Regression:
`self.realapp.local_modules` (`tests/selfapps_realapp_pandas_excel.ps1`, real lane, gating).

### `HP_PVW_KNOWN_IDEMPOTENT` execute-mode discovery (REQ-005.13, Tier 2) hooks in earlier than Tier 1

`:pvw_known_idempotent_run` is called right after `:determine_entry` returns, BEFORE the
pyproject.toml/PEP 723/pipreqs block even begins -- Tier 2's premise is "skip static discovery, use
execution instead." `HP_UVX_EXE` is recomputed independently here (Tier 2's gate is earlier in the
file than Tier 1's, so it can't reuse Tier 1's copy). `uv add --script` only updates the PEP 723
header, not `requirements.txt` -- `:extract_pep723_requirements` is reused to re-extract the
just-updated header afterward. That subroutine runs the embedded `~pep723_extract.py`
(`HP_PEP723_EXTRACT`, Item 62) via `%HP_PY%`, so it needs `HP_PY` and a prior
`:define_helper_payloads`; it must accept the exact layout `uv add --script` writes (indented
items, trailing commas, CRLF), because this feature's own write-back is what produces the header
the next run reads back. Deliberately does NOT set `HP_SKIP_PIPREQS` in production (additive
layering: Tier 2 anchors `requirements.txt`, pipreqs/Tier 1 still get their normal chance
afterward). `tools/pvw_known_idempotent.py`'s `run_script()` leaves the child's stdio fully
inherited (no `capture_output`) and prints its own `RAN:`/`ERROR:` marker to **stderr**, never
stdout, so the user's live script output is never swallowed -- and is bounded by a 120s timeout
(this is a genuine execution of the user's entry script, not a smoke test). Double-execution under
this flag (once here, once later during the real EXE build's verification) is intentional, not a
REQ-018 gap -- the flag's own name is the user's consent. Never gates the lane: any nonzero outcome
just logs `[WARN]` and returns 0.

### PEP 723 write-back (REQ-005.11)

`:pep723_writeback` is v1-scoped to `HP_ENV_MODE=uv` only, called from two sites: `:lock_done`
(fresh-install trigger, `call :pep723_writeback fresh`) and inside the warnfix repair block
(`call :pep723_writeback warnfix`, between the rebuild-complete log line and
`:warnfix_cascade_detect` -- safe from the parse-time-expansion trap because it passes a literal
argument and reads files via runtime `if exist` inside its own call frame). `HP_UV_INSTALL_OK` is
reset in `:after_env_mode_selection`'s existing reset block (same re-entrancy reasoning as
`HP_DEP_SKIP`) and set to 1 in exactly two places: genuine install success, and the
lock-already-satisfied short-circuit. Packages-file staging is a plain `copy` (not a re-derivation)
to `~pep723_pkgs.txt` -- "all-or-nothing per round," since neither trigger point can know which
subset of a failed bulk install actually succeeded. Does not touch venv/conda/embed/system modes at
all -- a future extension needs an `HP_UV_INSTALL_OK`-equivalent per provider plus a matching scope
relaxation in this subroutine's own first line.

**The helper's reason for a failure reaches the setup log through stderr** (Item 73). The batch call is
`"%HP_PY%" "~pep723_writeback.py" ... > "~pep723_result.txt" 2>> "%LOG%"`: stdout is the one result line
(`OK:`/`SKIP:`/`ERROR:`), stderr is appended to `~setup.log`. `tools/pep723_writeback.py` writes the last
five non-blank lines of a failed uv call's stderr there (each cut to 200 ASCII characters, prefixed `uv: `),
for the first call and the strip-and-retry call alike; a successful call logs nothing, because uv can warn
at exit 0 (astral-sh/uv#15956). Never route that text through `:log` (it can hold `<>|&%^`). The helper has
one test hook, `HP_TEST_PEP723_UV_ERR` (treated as uv exiting 1 with that stderr, no uv call), because no
public package installs but cannot be added to a header; `tests/selfapps_pep723_uverr.ps1` (real lane,
gating) is its only user. The payload line is far under the 8191 limit (about 800 characters of margin).

### Dep-check + uv mode lock file interconnection

`dep_check.py` runs for both `HP_ENV_MODE=conda` and `HP_ENV_MODE=uv` (skipped for venv/system --
no lock written, no skip check). `~environment.lock.txt` is the cache key either way (conda: `conda
list --export`; uv: copy of `~dependency_installed.txt`). `HP_DEP_SKIP` is honored in uv mode too.
**The dep-check compares NAMES only** (`requirements.auto.txt` against the lock), so an edited pin or a package added since
the last run can read "all satisfied". `:dep_merge_inputs` therefore sets `HP_DM_CHANGED` when any list, or an include or
option line of `requirements.txt` (`-r`, `-e`, `--index-url`, kept as written), differs from its record, and the dep-check
result `skip` is ignored then (log line `the dependency lists changed since the last run`). The content of a file that a
`-r` line names is not tracked, only the line. A new skip or cache keyed on names alone must honor the same flag.

### Dependency lists merged (`:dep_merge_inputs`, `tools/dep_merge.py`, Item 89)

**Touch the requirements.txt detection, the pyproject helper call, the PEP 723 extraction, the dep-check, the PEP 723
write-back, `:success` or the three list copies below, must understand this.** README REQ-005.1 (merged inputs, rank only
for a conflict). The old behavior was winner takes all (`copy /y` of the highest ranked list over `requirements.txt`).
- **Flow**: requirements.txt is detected as before; the pyproject helper writes `~requirements.pyproject.txt` and keeps
  `HP_PYPROJ_ACTIVE` set (it used to copy the list over `requirements.txt` and clear the flag); the PEP 723 extractor
  writes `%PEP723_REQ%` and `PEP723_ACTIVE`. `:dep_merge_inputs` (called once, right after the extraction and before the
  pipreqs block) counts the inputs. Two or more, or one with records from an earlier run, go to `~dep_merge.py`
  (`HP_DEP_MERGE`, run via `%HP_PY%`, which may be an old interpreter, so its grammar is 3.9-safe); the helper writes the merged
  `requirements.txt` (temp file plus `os.replace`), `~dep_merge.report.txt` (shown with `type`, never `:log`: specs
  hold `<>|&%^`), `~dep_merge.removed.txt` (names to remove from a header we wrote) and `~dep_merge.changed.txt` (a list
  differs from its record). One input and no records: nothing to merge, the old single-list copy (`:dm_single`). Any helper
  failure: `:dm_fallback` warns and uses the highest ranked list alone (exactly the old behavior), the run goes on.
- **`requirements.txt` is put right before that** (`:req_file_check`, `tools/req_file_check.py`, `HP_REQ_FILE_CHECK`; README
  REQ-005.17 to .25). A UTF-16 file, or an ANSI one with no zero byte, is saved as UTF-8, because `autopep_merge.py`,
  `prep_requirements.py` and `dep_join.py` read and append bytes and uv refuses cp1252, and a line that names one of Python's own
  modules gets a `#`. The untouched file is saved once as `requirements.original.txt` (no `~`, because the briefing calls `~`
  files safe to delete) before the change; if that copy cannot be written the file is not changed. A step that reads or adds to
  `requirements.txt` therefore belongs after this call. The rows `self.reqfile.*` and the demo doc hold its wording.
- **Two lines for one package in one list are joined first** (Item 138, `:dm_join_lines`, `tools/dep_join.py`, `HP_DEP_JOIN`;
  README REQ-005.1.19 and .20). It runs whenever at least one list exists, before the snapshots are read, so the records, the
  merge, the single-list copy and the header write-back all see one line per package. It must stay ahead of them: the merge's
  `parse` turns a package's lines into one entry, and `uv add --script` keeps only the last of two lines. A marker, URL or
  option line is left alone, and `dep_merge.py` keeps every such line of a package. A failure warns and goes on; what was
  already rewritten is printed first, so `:dm_join_lines` types `~dep_join.txt` before it reads the exit code. The records
  (`~dep_base.*.txt`) are joined by the same helper, silently: a record left unjoined reads as the user's edit and
  outranks an exact version in the header. A continued line is joined as pip joins it before it is matched.
- **Records**: `~dep_base.requirements.txt`, `~dep_base.pyproject.txt`, `~dep_base.pep723.txt`, written by
  `:dep_merge_snapshot` from `:success` (before `:release_lock`) only when the install fully succeeded
  (`HP_DM_INSTALL_FAILED` is set at every install failure site), the state is not `error`, the provider is not system, and
  the header, if we wrote it before, was brought up to date this run (`HP_DM_HAD_HDR_BASE` / `HP_DM_HDR_WRITTEN`). A header
  the user wrote has no record, so it is only ever added to. `pyproject.toml` is never rewritten, so its record only tells
  what the user removed from it. No record: a cold run (union). The records are tilde files, so the litter row ignores them.
- **Rank and "fresh"**: a list entry is fresh when it is new or its normalized spec differs from the record. For one package
  the fresh entries decide (the user's change beats an older pin), otherwise all entries compete by rank header > pyproject
  > requirements.txt, and a bare name never beats a constrained entry. A removal vote (name in a record, gone from a list)
  removes the package everywhere unless pyproject.toml or a fresh entry still lists it (then it stays, with a message).
  The snapshot of `requirements.txt` is taken as the merge wrote it, but `uv add --script` then adds a lower bound to a bare
  name in the header (`toolz` to `toolz>=1.2.0`, uv 0.11), so the first unchanged run after a bare entry was written finds
  nothing fresh, ranks the header's bounded entry above the bare one and rewrites `requirements.txt` once. A test that judges
  an unchanged run byte for byte (`self.depmerge.later.stable`) therefore runs one settling run first.
- **Header removal**: `uv add --script` cannot remove, so `:pep723_writeback` (trigger `fresh`, on `OK:` and on
  `SKIP:no_packages`) calls `:dep_merge_header_remove`, one `uv remove --script` per name; a failure keeps the old
  records so the next run retries. `SKIP:no_packages` is what the helper answers when the merged list names nothing to
  add, for example after the user removed the last package or left only a `-r other.txt` directive; it runs after the
  same `HP_UV_INSTALL_OK` gate as `OK:`, so a failed install still removes nothing (`self.depmerge.later.delete_last`).
  Every other `SKIP:`/`ERROR:` answer leaves the header and the old records alone.
- **Coupled strings**: the report lines `Dependency lists merged`, `Conflict for`, `Removed`, `was removed from ... still lists
  it, so it stays`, the INFO `Dependency lists recorded for the next run`, the WARN `could not be merged` are matched by
  `self.depsource.*`, `self.pep723.pyproject.merge` and `self.depmerge.later.*`; the old `found; overrides requirements.txt`
  wording is gone (`tests/test_dep_merge.py` pins it). Payload margin 4 characters.
- **The rewrite keeps the user's file (Item 145, README REQ-005.1.21)**: `layout()` walks the old `requirements.txt`
  and puts each merged line where the user's line for that package was, with its comment; comment and blank lines
  stay; a package no list keeps loses its line and its end-of-line comment; lines only another list had go last.
  `dep_join.py` moves the comments of joined lines to the one line that is left. A file that is not UTF-8 is read as
  cp1252 and written as UTF-8, because `uv pip install -r` refuses anything else (checked with uv 0.11.32).
  **So every other reader of `requirements.txt` sees comments**: `pep723_writeback.read_packages` strips them (`uv add`
  refuses them), `prep_requirements.split_marker` strips them before the conda list and the heuristic rules, and
  `dep_join.py` matches a line with `lstrip()` so the comment's last byte survives. A new reader strips ` #...` too.
- **Not changed on purpose**: the fast path (an unchanged folder never reaches the merge), REQ-004 version precedence, and the
  pipreqs fallback (only when nothing is declared). **Item 91**: the Item 65 runtime-install offer appends its package to
  `requirements.txt` for every dependency source; `:dep_merge_snapshot` records the file as it stands at `:success`, appended
  line included, so the next run's merge keeps it as an ordinary entry.
- **Edge rows (Item 106, README REQ-005.1.6, .12, .13, .14)**: `tests/selfapps_dep_merge_edges.ps1` (`self.depmerge.failed.records`,
  `.header.userwrote`, `.fallback.emit`, `.fallback.helper`; contract-uv lane, gating) bootstraps four folders for real with no user
  program started (the build still runs). It matches these texts in `Get-DmFacts`, so rewording one means rewording its pattern there: the
  report lines `Removed <name>: you removed it from ...` and `... still lists it, so it stays`, the `[INFO] Removed <name> from the
  PEP 723 header.` line, `uv pip install -r requirements.txt failed`, both `PEP 723 write-back skipped (...)` reasons, `PEP 723 header
  write-back succeeded via uv add --script`, `[WARN] The dependency lists could not be merged; using the highest ranked list only.`
  (console and setup log), the `[TEST] HP_TEST_FORCE_EMIT_FAIL=HP_DEP_MERGE` line and the helper's own `dep_merge: ...` error line
  (stderr, so it is in `~setup.log`). The `H` scenario holds `~requirements.merge.tmp` open with `FileShare.None` so the helper cannot
  write its result: that temp name is part of the contract between the helper and the script (`tests/test_dep_merge_edges.py` pins it).
  The `F` scenario's failed install is `six==999.0.0`, a pin no index has. A header record exists only for a header the bootstrapper
  wrote (`HP_DM_HDR_WRITTEN`), so `U` switches the write-back off (`HP_SKIP_PEP723_WRITEBACK`) in its first run to get a header with
  no record.

### `HP_TEST_FORCE_UV_FAIL` / `HP_TEST_CORRUPT_UV` interaction

`HP_TEST_FORCE_UV_FAIL=1` fires BEFORE the cached-uv check where `HP_TEST_CORRUPT_UV` fires -- if
both are set, FORCE_UV_FAIL wins. `tests/selftest.ps1`'s corrupt-uv sub-bootstrap
saves/clears/restores `HP_TEST_FORCE_UV_FAIL` so its own branch is reachable in all lanes.

### Malformed `pyproject.toml` + uv venv failure (uv-first lanes)

`uv venv` reads `pyproject.toml` for `requires-python` even without `--python`, so malformed TOML
makes it exit non-zero BEFORE `HP_PYPROJ_DEPS` (which reads the same file via regex, not a TOML
parser, and exits 0/empty on malformed TOML) ever gets a chance to detect and warn. Fix:
`:uv_venv_fail`, when `HP_UV_PROVIDING_PYTHON=1`, retries via `uv run --no-project python -m venv
.uv_env` (bypasses project discovery entirely -- `UV_NO_CONFIG=1` does NOT help, since
`[project]` metadata is still read regardless; only `--no-project` truly bypasses it). On success,
`HP_PYPROJ_DEPS` then naturally detects the malformed TOML on its own normal pass. Regex fallback:
`re.search(r'^\[project\s*$', txt, re.MULTILINE)` (must not assume `tomllib` -- see the embedded-
helper baseline in `docs/agent-lessons-learned.md`).

**The conda step after a failed `uv venv` needs Miniconda installed (Item 141).** A uv-first run skips the Miniconda
download, so when `uv venv` fails and the `--no-project` retry does not help (a `runtime.txt` that asks for a Python uv
has no build of, such as 3.7 on Windows), `:uv_venv_fail` calls `:cascade_acquire_conda` before `:try_conda_create`
(only when no `CONDA_BAT` is set, so `PVW_CONDA_EXE` stands) and clears `HP_UV_PROVIDING_PYTHON`. Without the call the
create ran `call "" create` and no conda was ever tried. Only that fall-through gets the two lines; the `goto
:try_conda_create` of a run with no uv and of `:cascade_from_uv` do not pass through them. Rows:
`self.uv.venvfail.conda` (`tests/selfapps_uv_venv_fail.ps1`, contract-uv). `self.pvw.workspace.invalid` gives its run a
`PUBLIC` of its own, because that path installs Miniconda now.

### Three TOML readers, one oracle (Item 79)

**Touch any of them, must understand the others and `tests/test_toml_oracle.py`.** `tools/pyproj_deps.py`
(`HP_PYPROJ_DEPS`, `[project].dependencies`: tomllib when the target interpreter has it, else a char walker),
`tools/pep723_extract.py` (`HP_PEP723_EXTRACT`, the header's `dependencies`, walker only) and
`tools/detect_python.py` (`HP_DETECT_PY`, `[project].requires-python`: tomllib, and the old pattern search only
when tomllib is missing or the file does not parse). The two walkers carry the same `unescape` text and the same
closed-array rule, so a change to one is a change to both; the unit tests compare each with tomllib (the PEP's
own regex in `tests/toml_oracle_check.py` for the header), and `self.toml.uvcorpus` (uv lane) feeds the extractor
what real `uv add --script` writes. An unclosed array is refused, never read as a shorter list: `pyproj_deps.py`
exit 2 (the batch's "could not be parsed as valid TOML" warning, then the usual fall-through), extractor exit 1.
`detect_python.py` runs under the orchestration interpreter (uv's managed CPython or Miniconda base, so tomllib
exists); the other two run under the TARGET interpreter, which a `runtime.txt` pin can make older than 3.11, so
keep their grammar 3.9-safe. Payload margins after Item 79: `HP_PYPROJ_DEPS` 2826 characters (the source was cut
to what a maintainer needs; the reasoning is in `docs/plan-toml-reading-hygiene.md`), `HP_DETECT_PY` 520.
Dependency source priority (REQ-005.1) and the requires-python precedence (REQ-004) are not part of this work.

### `HP_FORCE_CONDA_ONLY` as a test-override pattern

Tests that specifically test CONDA BEHAVIOR set `HP_FORCE_CONDA_ONLY=1` themselves (self-contained,
works in all lanes): `selfapps_pipgap.ps1` (conda bulk fail + pip gap-fill), `selftest.ps1`'s
conda_retry/conda_perpkg blocks. Contrast with tests that merely USE conda as a side effect while
testing something else (reqspec, pyproject_precedence, pandas_excel) -- those emit `skip=true`
instead of forcing a download.

### `HP_UV_BIN` locality

`HP_UV_BIN=%HP_SCRIPT_ROOT%~uv_bin` -- rooted at the bootstrapper's OWN directory, never a
user-global/TEMP path. A test copying `run_setup.bat` into a fresh scratch dir therefore always
gets an empty `~uv_bin`, so combined with `HP_OFFLINE_MODE=1` (blocks re-download), uv is ALWAYS
unavailable in that sub-bootstrap -- this is what makes `selfapps_ux_hardening.ps1`'s fallback-chain
tests (`self.venv.fallback`, `self.ux.system.gate.real`/`.accept`, `self.entry.override`) work
correctly even in uv-first lanes. **Never** change `HP_UV_BIN` to a user-global/TEMP-based path --
it would break this isolation and make sub-bootstrap tests depend on whether the parent job already
downloaded uv. `PVW_UV_EXE` (a super-user override) would also break it, but CI never sets it.

### Lane-specific selfapps notes

- `selfapps_isolation.ps1` (`HP_CI_SKIP_ENV=1`): jumps to `:ci_skip_entry`, uses system Python,
  bypasses provider selection entirely -- lane-agnostic, safe everywhere.
- `selfapps_skiphooks.ps1`: provider-independent by design (no `Get-CondaBatPath` call); restricted
  to `conda-full` only by CI wiring, not by the test's own content.
- `selfapps_pandas_excel.ps1`: wired to `conda-full` only in CI; its own `skip=true` guard is
  defensive dead code under current wiring.

### Example apps (`tests/fixtures/examples`, Item 74): files the scenarios read, not generate

**Touch an example file, `selfapps_example_apps.ps1`, `selfapps_pandas_excel.ps1` or `tests/test_example_fixtures.py`,
must understand the others.** The four example programs are plain files a person can copy next to `run_setup.bat`
(`README.txt` in the folder says how). Two scripts read them: `selfapps_example_apps.ps1` (real lane, gating) runs
`stdlib_single`, `multifile_sibling` and `gui_exits` through the whole default path and compares the verification run's
stdout (`~run.out.txt`) with the line each script passes as `-Expect`, so changing what a fixture prints means changing
that string in the same commit (the log line `Chosen entry: <file>` carries the bare file name, not a path, so the entry
check matches a name with an optional directory in front); `selfapps_pandas_excel.ps1` (conda-full) copies `pandas_excel`'s `app.py` and
`requirements.txt`. The unit test pins each folder's exact file list (a stray file changes the `Python file count` the
scenarios assert), ASCII, in-memory compile, imports limited to stdlib / sibling files / declared packages, and the
places that read the folder, so a scenario cannot drift back to an inline copy. A new example app needs an entry in
`APPS`, a mention in `README.txt` and a reader. Not yet moved to the folder: the inline apps of other scripts, because
most are stand-ins for a failure (`selfapps_gui_timeout_hint.ps1`'s `time.sleep(600)`), not examples, and
`selfapps_single.ps1`'s `solo.py`, which that script never reaches in CI (it skips unless the repo root reports exactly
one `.py`; `self.examples.stdlib_single` runs the same program for real). `selfapps_realapp_pandas_excel.ps1` (Item 75)
writes its app inline on purpose (module names no PyPI project uses and a token file as evidence make it a test
stand-in, not an example for a beginner; decided when Item 74 closed, `docs/agent-closed-backlog.md`).

### uv Coverage Status

Covered: `self.contract.uv`/`.pyver`/`.pyver.range`/`.pyver.exactpin` (contract-uv lane -- pyver
tests both an exact pin staying pinned and a loose range resolving to latest-satisfying, not the
floor, via `HP_UV_PY_REQ`/operator-free `HP_UV_PY_DISP`), `self.uv.first.miniconda.skip`,
`self.contract.uv.fail` (contract-uv-fail), `self.uv.managed.interpreter` (all uv-first lanes),
`uv.python.preference.configured` (static), `self.dl.uv.fallback` (justme-test, passes via skip).
Item 114 added `self.contract.uv.pyver.conflict` (runtime.txt `python-3.12` next to `requires-python >=3.13` gives 3.12.x; the same
pyproject.toml alone is the control and must give a newer minor) and `self.contract.uv.pyver.nopin` (neither file: the log line without a
version and the interpreter of a plain `uv venv --seed`). They read two `call :log` lines (`uv: creating venv at .uv_env with Python ...`
and `uv: creating venv at .uv_env...`) and the version-less `"%HP_UV_EXE%" venv --seed` call; `tests/test_pyver_rows.py` pins them. The
helper `Invoke-UvPyverScenario` writes `runtime.txt` and `pyproject.toml` each on its own condition (both, or neither, is a valid scenario).

**Gap**: the real uv DL-fallback URL path (`HP_TEST_UV_DL_FALLBACK=1`) has no lane exercising it
without also short-circuiting before download is reached.

---

## pipreqs pre-check and UTF-8 copy scan (`:pipreqs_precheck`, Item 63 in `docs/agent-closed-backlog.md`)

**Touch the pipreqs invocation, the pre-check, the result handling, or the `pipreqs.flags` gate, must
understand the others.** pipreqs 0.4.13 opens every `.py` with the locale encoding (cp1252 on Western
Windows before Python 3.15) and aborts the whole scan at the first file it cannot decode or parse, so
`:pipreqs_precheck` runs `~pipreqs_precheck.py` (`HP_PIPREQS_PRECHECK`) first. Contract:
- **Exit 0**: every `.py` is clean UTF-8, pipreqs scans in place (the direct invocation, which now
  carries `--encoding utf-8`). **Exit 10**: something needs a UTF-8 rewrite or must be left out, so the
  helper wrote a UTF-8 copy of the tree under `%HP_PIPREQS_STAGE_ROOT%` and the subroutine ran pipreqs
  there itself, leaving its exit code in `HP_PIPREQS_STAGED_RC`. The caller's
  `if defined HP_PIPREQS_STAGED_RC goto :pipreqs_staged_done` skips the direct invocation and rejoins at
  `:pipreqs_rc_known`. **Anything else (helper failed to emit, exit 3, stage dir unusable)** leaves
  `HP_PIPREQS_STAGED_RC` undefined, so the direct in-place scan runs and a crash is reported honestly.
  `HP_PIPREQS_STAGED_RC` is reset at the top of the subroutine, so cascade re-entry cannot inherit it.
- **Stub files keep module names local**: pipreqs counts every `.py` basename and folder basename in the
  scanned tree as a local module, so a file left out of the copy is replaced by an EMPTY `.py` of the same
  name, not omitted. The copy therefore also keeps empty folders. The helper's `SKIP` set equals pipreqs'
  built-in ignore list and the `--ignore` list is passed in from `HP_PIPREQS_IGNORE`, so the helper and the
  direct invocation prune the same folders; change one list, change the other.
- **A Python environment is known by what it holds, not by its name**: `site-packages` is on every scan's list
  (pipreqs, its robocopy copy, `autopep_merge.py`, `detect_visa.py`, `fast_check.ps1`), and `is_env()` in
  `pipreqs_precheck.py` (`pyvenv.cfg` or `conda-meta`, the two checks `:dmh_visit` makes in batch) makes the helper
  return 10, so that pipreqs scans the copy without the environment. `site-packages` alone is not enough: pipreqs reads
  the `.py` files elsewhere (pywin32 in `Scripts`, the standard library of a conda one) and takes every folder name for a
  module (`Include\site\python3.15\pygame` dropped a real `import pygame`). The folder that holds `run_setup.bat` is never
  taken for an environment as a whole (`python -m venv .`). Row: `self.pipreqs.output.named_env`.
- **The folders the bootstrapper makes inside the program folder are on that list** (`~embed_python` and
  `~embed_python_swap`; `~uv_bin` holds no `.py`). pipreqs counts every folder and `.py` name it walks as a
  local module and reports the imports of every `.py` it walks, so reading a tool folder that holds Python code
  adds junk requirements (`HTMLParser` from pip's own code made an install fail) and drops a real import whose
  name the folder holds (`requests`). The robocopy fallback's `/XD` list has to name every folder of the list,
  because its scan passes no `--ignore` (`tests/test_pipreqs_precheck.py`, `self.pipreqs.output.embed_folder`);
  `autopep_merge.local_names()` needs no entry, it skips every folder whose name starts with `~` or a dot.
- **Every pipreqs invocation passes `--encoding utf-8`** (direct, UTF-8 copy, and the older robocopy
  fallback), and the `pipreqs.flags` gate in `tests/harness.ps1` requires it on the first matching
  invocation line. The gate also needs that line to start `pipreqs.pipreqs . --force --mode compat
  --savepath`, so keep new flags AFTER `--savepath <target>`.
- **Crash vs. nothing found**: pipreqs exits nonzero and leaves no output both ways.
  `:pipreqs_zero_requirements` (shared by the direct and robocopy guards) treats a
  `Traceback (most recent call last)` line in `%HP_PIPREQS_LAST_LOG%` as a crash: phase `fail`, summary
  note `(pipreqs crashed, ...)`, and the log is appended to `%LOG%` as a FILE (a traceback line can hold
  `<`/`>`, so never through `:log`). Otherwise it is the old `(zero requirements: no imports found)`
  success. The UTF-8 copy run writes its log to the same `~pipreqs_direct.log` (absolute path, because
  the run starts in the copy's folder).
- **Console vs. log**: the report `~pipreqs_precheck.txt` goes to `%LOG%` in full via `type`; only its
  `[WARN]` lines are shown on the console via `findstr /b /l /c:"[WARN]"` (use `/l`: `[WARN]` is a regex
  character class otherwise). Every file name in the report passes through the helper's `safe()` (ASCII
  letters, digits and a few punctuation marks only), which is what makes echoing it safe.
- `:pipreqs_precheck` shares `HP_PIPREQS_STAGE_ROOT`/`HP_PIPREQS_STAGE_TARGET` with the older robocopy
  staging fallback, and `:after_pipreqs_run` removes the root, so the copy never outlives the pipreqs step.
  The root is named `pipreqs_stage_<token>` (`HP_PIPREQS_STAGE_TOKEN`, two `%RANDOM%` values, set once per
  run by whichever of the two sites runs first): the scan deletes its own root before and after, so a
  fixed name let two projects bootstrapping together delete each other's copy. Anything that cleans up or
  looks for the folder must use the variable, never the old fixed name.
- **`requirements.auto.txt` is this run's output or nothing** (PR #480). `:pipreqs_clear_old_output`
  (`del /f /q`, which also removes a read-only file) runs at the top of `:pipreqs_precheck`, so an older file
  can never be mistaken for the scan's result by the `rc 0 and file exists` test at `:pipreqs_rc_known`.
  A file another program holds open survives the delete. The staged path then fails the copy-back
  (`:pipreqs_precheck_copyback_fail`: sets `HP_PIPREQS_COPYBACK_FAILED`, which the caller turns into phase
  `fail` with note `(could not write requirements.auto.txt)` at `:pipreqs_copyback_failed`) and the older
  robocopy fallback's existing copy-back failure goes through the same `:pipreqs_output_blocked`. That
  subroutine prints one console `[WARN]` naming requirements.auto.txt and sets `HP_PIPREQS_AUTO_UNTRUSTED`;
  `:after_pipreqs_run` then refuses to promote the surviving file to `requirements.txt` (otherwise the old
  list would be installed). Any new code that reads `requirements.auto.txt` after the scan must honour
  `HP_PIPREQS_AUTO_UNTRUSTED`. This is not the Item 48 write preflight: that only proves the folder accepts
  a new file, not that one existing file can be replaced.
  **The flag is also set when the delete itself fails** (`:pipreqs_clear_old_output`), because a scan that
  then crashes in every attempt never reaches a copy-back, and the survivor would otherwise pass the
  promotion guard (PR #480 review). A scan that exits 0 clears it again (`:pipreqs_rc_known`'s success block
  and the older fallback's good copy-back), since that scan wrote the file. `:after_pipreqs_run` calls
  `:pipreqs_output_blocked` just before the promotion guard so the console names the file on that path too;
  the subroutine warns once per run (`HP_PIPREQS_BLOCKED_WARNED`, reset with the other pipreqs state).
  The older robocopy fallback's log, `HP_PIPREQS_STAGE_LOG`, is an ABSOLUTE path in the app folder (Item 81):
  that scan runs after `pushd` into the copy, which `:after_pipreqs_run` deletes, so a relative name put the
  log inside the copy and a failed staging scan ended with `<log tail unavailable>` in the summary and no
  traceback in the setup log. `self.pipreqs.output.locked_crash` requires the crash reason to be visible in the
  summary or setup log. Any new log written after a `pushd` must be absolute for the same reason. `LOG` itself is
  relative (`~setup.log`), so a `call :log` made between that `pushd` and `popd` writes into the copy's setup log:
  the staging command is logged before the `pushd`, and `popd` is checked by comparing `%CD%` with the folder saved
  before it, because `popd` leaves the scan's ERRORLEVEL as it was.
  **An absolute path is a user-chosen folder name, so `:write_pipreqs_summary` hands the summary and log paths to
  PowerShell through `$env:HP_SUMMARY_PATH`/`$env:HP_PIPREQS_FAILURE_LOG` and uses `-LiteralPath`**, never pasted into a
  single-quoted literal (a folder named `O'Brien` ends the literal early and the log tail is silently lost; a
  folder with `[` or `]` is a wildcard to `-Path`). `tests/test_pipreqs_precheck.py::SummaryWriterIsApostropheSafe`.
- Regression: `tests/selfapps_pipreqs_encoding.ps1` (`real` lane, gating, forces `PYTHONUTF8=0` because
  Python 3.15 defaults to UTF-8 mode and would hide the cp1252 read) and
  `tests/selfapps_pipreqs_output.ps1` (`real` lane, gating: read-only old output replaced, scan temp folder
  not shared, locked old output reported by name, locked old output never installed when every scan
  crashes; the lock is held with `FileShare.Read`, the crash is forced with `REQUESTS_CA_BUNDLE` pointing at
  a missing file); unit tests
  `tests/test_pipreqs_precheck.py`.

---

## One elevation test (`:detect_elevation`, Item 78) feeds the per-run log line and the Miniconda AllUsers branch

`:detect_elevation` (next to `:log`) sets `HP_ELEVATED=1` when `fsutil dirty query %systemdrive%` succeeds
and leaves it empty otherwise; `HP_TEST_NOT_ELEVATED=1` forces "not elevated" for CI. Two callers must stay in
step: the main flow logs `[INFO] Elevated: yes|no` exactly once per run (right after the Host PowerShell
line; `self.elevation.logged` counts it in the stub run's `~setup.log`), and `:try_conda_install`'s AllUsers
branch skips straight to JustMe when it is empty. Test with `if defined`/`if not defined`, never `%HP_ELEVATED%`
inside a parenthesized block. The NI-VISA failure `[WARN]` lines (`pyvisa.nivisa.warn`) are console
`call :log "[WARN] ..."` lines at the two `[VISA] install_failed` sites; the elevation line is what lets a
reader of a field log tell an elevated failure (the reported `-125202`) from a non-elevated one.

## NI-VISA scanner contract `0|1|2` and `:visa_subfolder_gate` (Item 78 slice 2)

**Touch `tools/detect_visa.py` (`HP_DETECT_VISA`), the VISA block in `:lock_done`'s tail, or the gate, must
understand the others.** The scanner prints `0` (no match), `1` (a match in the folder next to `run_setup.bat`)
or `2` (every match below a subfolder), logs up to three `[VISA] pyvisa/visa import found in: <path> (top
folder|subfolder)` lines on stderr (the batch appends stderr to `%LOG%`, so they never pass through `:log`), and
writes the first path to `~visa.where`. Every path is reduced to ASCII letters, digits and `. _ - space \`
before it is printed, because the batch echoes it unquoted in the prompt; a new output field must get the same
treatment. The batch lets both `1` and `2` through the first check, but the install step still requires
`NEED_VISA` to be exactly `1`: `:visa_subfolder_gate` is `call`ed for `2` after the `HP_SKIP_NIVISA` and
already-installed checks, sets `NEED_VISA=1` only on an explicit yes, and leaves it at `2` (logging
`[VISA] skipped (subfolder_only)`) otherwise. The gate follows the CI-safe pattern (prompt echoed first,
`HP_TEST_VISA_ANSWER`, then `HP_CI_LANE`/`HP_NONINTERACTIVE` decline, then a 30 second `choice` that
defaults to no; `HP_TEST_FORCE_INTERACTIVE_VISA` forces the real prompt at 2 seconds). It remembers its answer
in `HP_VISA_DECISION` so a cascade re-entry does not ask twice. That variable is cleared ONCE at the top of the
file (next to the `PVW_BUILDER` parse), never inside the VISA block, which a cascade re-entry runs again: an
`HP_VISA_DECISION` inherited from the calling terminal would otherwise be taken as the user's answer and the
question never asked (`self.nivisa.subfolder.declined` runs with a stale `Y` inherited; `tests/test_detect_visa.py`
pins the single clear before the scanner). The `accepted` scenario runs last in `tests/selfapps_pyvisa_subfolder.ps1`
because it may really install NI-VISA on the runner, after which every later scenario would see `[VISA] present`.
A top-folder match (`1`) never prompts and installs exactly as before. Regression: `tests/test_detect_visa.py` and `tests/selfapps_pyvisa_subfolder.ps1`.

**The same helper finds PyVISA's simulator (README REQ-008.24 to REQ-008.27).** `:visa_sim_add` (right after `:dep_check_done`) runs
`~visa_sim.py --sim-add requirements.txt` (the same payload under another name) and clears `HP_DEP_SKIP` when a package was added, because the dependency check has already
compared the list without it. `:visa_sim_flags` (the end of `:compute_collect_flags`) appends the `--sim-flags` output to `HP_PYI_COLLECT`,
which every PyInstaller command line of the file carries, rebuilds too. A system Python build goes there directly. Neither touches `NEED_VISA`. `HP_DETECT_VISA` has 74
characters left under the 8191 limit.

**What the scan reads and what it does not take for an import is two rows (Item 124, README REQ-008.5 and REQ-008.6).**
`tests/test_detect_visa.py` runs the scanner on files; nothing showed that the bootstrapper runs it, or reads its answer, on a folder with
skipped names and lookalikes (a scanner never run or an answer read wrongly would have shown nothing). `self.nivisa.scan.skips` and
`self.nivisa.scan.lookalike` (`tests/selfapps_pyvisa_subfolder.ps1`, real and conda-full lanes, gating) are two more real bootstraps with
`HP_SKIP_NIVISA=1` (the run stops at `[VISA] skipped (disabled)` for answers 1 and 2 and at `[VISA] skipped (not_required)` for 0, before any
driver download) and without starting the program (`HP_SKIP_ENTRY_SMOKE`, `HP_SKIP_EXE_SMOKERUN`), both before the `accepted` scenario because
that one may really install the driver. The evidence is two things the product writes and nothing the test adds: the scanner's `[VISA] ... found
in: <path> (<place>)` lines in `~setup.log` (stderr is appended by the batch call) and the batch file's own conclusion, one of three `[INFO]` lines of
the console log (`Detected pyvisa/visa import only in a subfolder; ...` for 2, `Detected pyvisa/visa import; ...` for 1, `No pyvisa/visa imports
detected.` for 0). **The scanner prints a `~` as an underscore** (`safe()` keeps ASCII letters, digits and `. _ - space \`, because a path is echoed
unquoted), so a taken `~scratch.py` is in the log as `_scratch.py`; `Get-ScanSkipsProblems` compares with that printed form and names the file as
it was planted (the first version compared the planted name, and only the real scanner on the script's own fixture showed that the sentence about a
taken skipped file never appeared). **The scanner stops after three matches**, so a broken scanner that takes several skipped files can hide the
wanted one; every case still ends red. The judges take plain values and `tests/test_visa_scan.py` runs them through real `pwsh` on synthetic runs,
builds the script's two fixture folders from its own text, runs the real `tools/detect_visa.py` on them and on copies with one rule broken at a time
(five breaks for the skips, one for the lookalikes). A change to a log text, a scanner line, a skipped name or the scan environment is a change to the
script, the unit test and README REQ-008.5/.6 together. A new skip rule of the scanner needs a fixture file that holds an import and a name in
`SKIP_PATHS`, or the unit test fails with a message that says the fixture does not hold what the shall needs.

---

## Visual C++ runtime warning (`:warn_runtime_dll`, Item 77) reads the captured run output at three call sites

`:warn_runtime_dll` scans `~run.err.txt` and `~run.out.txt` for `DLL load failed` and warns only when
System32 also lacks `msvcp140.dll` or `vcruntime140_1.dll` (`HP_TEST_VCRT_MISSING=1` reports both missing, since CI
runners have the runtime); it never installs the runtime. It is called where a failed verification run is
reported: `:smokerun_ndjson`'s FAILED branch (EXE path), `:verify_no_exe_interpreter`'s legacy else branch,
and the line after `:run_failfast_probe interpreter` (the path a double-click user takes). Any new
verification site that writes a failed run's output to `~run.*` should call it too. Not covered on purpose:
`:try_fast_exe` (a cached EXE that fails is discarded and rebuilt, so the rebuilt run reports it) and
`:hidden_import_recover`'s diagnostic re-run. A DLL failure with another cause stays silent. Regression:
`tests/selfapps_vcruntime.ps1` (`real` lane, gating).

---

## Single-verification smoke model (REQ-018 2b-A.2)

The bootstrapper runs the user's code for MANDATORY verification exactly ONCE per invocation (the
pre-build interpreter smoke and a second EXE smoke were merged into one; an accepted post-execution
checkpoint can still launch an OPTIONAL second run). Touching this flow requires understanding
`tests/selfapps_envsmoke.ps1`/`selfapps_skiphooks.ps1`, coupled by exact log strings:

- **EXE path = primary verification** (`:run_exe_smokerun`). Emits `[INFO] Running entry script
  smoke test via packaged EXE.` and `[INFO] Entry smoke exit=%HP_EXE_EXIT%`, matching the log
  vocabulary the (now-removed) pre-build interpreter smoke used to emit, and captures EXE
  stdout/stderr to `~run.out.txt`/`~run.err.txt` at the app root. **Runs from the app root now, not
  `dist\`** (CLAUDE.md Item 38, resolved) -- the same CWD `:try_fast_exe`/
  `:verify_no_exe_interpreter` and the interpreter's own run already use, so a CWD-relative-path
  app (e.g. `open("config.json")` next to the script) can no longer disagree between a fresh build
  and a fast-path reuse. **Every other start of the program uses the app root too** (README REQ-003.6, Item 101): the
  optimized build's verification run (`:offer_optimized_build`) and the `--hidden-import` repair loop's EXE runs
  (`:hidden_import_recover`) were the last two `pushd dist` sites. Their inline launch lines now take the EXE from an
  absolute path in an environment variable (`HP_OPTBUILD_EXE`, `HP_HIR_EXE`, each set on the line before from
  `%CD%\dist\...` and cleared right after), so nothing changes directory around them; the loop still writes its capture
  to `dist\~exe_out.txt`, the path the scan and the Item 96 hand-over read. A new launch of the user's program follows
  the same shape (absolute path in a variable, no `pushd`). `tests/test_workdir_start.py` pins the batch side and
  `tests/selfapps_workdir.ps1` (`self.workdir.*`, conda-full lane, gating) runs a program that opens a data file by a
  relative name through all five kinds of start.
  `sys.argv[0]`-relative files (not CWD-relative) still land in `dist\` for a frozen EXE regardless
  of this fix -- an inherent EXE-vs-script difference, not something to normalize.
  If any of this vocabulary/paths changes, `harness.ps1`'s `batch.smoke.single_verify` and
  `self.env.smoke.run`/`self.prime.run`/`self.prime.bootstrap` break.
- **`self.env.smoke.minicondafolder` (Item 115, README REQ-003.2) reads two more strings of the batch file:** the provider line
  `[BOOT] REQ-009: Selected Python provider: Conda (Portable).` (the row's only way to know conda was selected; a reworded line turns the row into a skip
  in every lane except `conda-full`, where it fails it) and `Interpreter: %HP_PY%` (the printed path is compared with `%PUBLIC%\Documents\Miniconda3\envs\<name>\`,
  because a runner image's own Miniconda `C:\Miniconda3` is a valid fallback for the script's `conda.bat` search and would otherwise pass). The Miniconda folder is set
  once (`set "MC=%PUBLIC%\Documents\Miniconda3"`, then `CONDA_MAIN`, `CONDA_ALT` and `MINICONDA_ROOT`) and `ENV_PATH` is built from `MINICONDA_ROOT`;
  `tests/test_miniconda_folder.py` pins those lines, so moving the folder is a change to README REQ-003.2, the script and the test together.
- **No-EXE path** runs the interpreter ONCE via `:verify_no_exe_interpreter`, UNTIMED on purpose
  (the interpreter run IS the user's real run there, not a throwaway) -- skipped when an EXE
  exists, the fast path ran it, or `HP_SKIP_ENTRY_SMOKE`.
- **skiphooks** (`HP_SKIP_ENTRY_SMOKE` + `HP_SKIP_EXE_SMOKERUN`): both exit before the vocab line,
  so no user code runs.
- The `~run.out.txt` capture reflects the PRE-recovery run (before hidden-import recovery); the
  fail-fast probe's own capture (below) is a separate, pre-truncated write of the same two files.

## Fail-fast probe (Slice 2b-C): shared state machine for the two untimed launch points

`:try_fast_exe` and `:verify_no_exe_interpreter` launch with no timeout in CI (unchanged). For a
real interactive user (`HP_INTERACTIVE_RUN`, or `HP_TEST_FORCE_INTERACTIVE_PROBE=1` for CI
coverage), both call `:run_failfast_probe` instead, via the emitted `~failfast_probe.ps1`
(`HP_FAILFAST_PROBE` -- an emitted file, not inline `-Command`, because the two-stage wait needs
interpolated strings). `WaitForExit(HP_FAILFAST_PROBE_MS)` (default 10000ms -- a classification
checkpoint, unrelated to the separate ~30s hard-kill cap used by `:run_exe_smokerun`/
`:hidden_import_recover`), then, if still running, a SECOND unbounded wait with no `Kill()`.

**Touch either call site, must understand the other, plus the top-of-file success gate:**
- `HP_PROBE_ARGS` is a complete, ready-to-use Arguments string (caller quotes each token;
  `~failfast_probe.ps1` assigns it VERBATIM to `ProcessStartInfo.Arguments`, no extra wrapping).
  CWD matches across all three call sites (`:try_fast_exe`, `:verify_no_exe_interpreter`,
  `:run_exe_smokerun` -- all app root, no `pushd dist`).
- `HP_SMOKE_RC` always ends up the true final exit code; `HP_PROBE_EXCEEDED=1` iff the probe window
  was crossed. `:try_fast_exe`'s discard-and-rebuild is gated on `not "0" AND not
  HP_PROBE_EXCEEDED` -- once classified alive/healthy, a LATER non-zero exit is presumed the user's
  own program outcome, never discarded.
- `HP_FASTPATH_RUN_FAILED` (true only when `HP_SMOKE_RC` is defined and non-"0") gates whether the
  top-of-file fast-path shortcut's `[STATUS]` line shows the true outcome before `goto :success` --
  `HP_BOOTSTRAP_STATE` stays `ok` regardless (a runtime bug in the user's own code isn't fixable by
  a rebuild), but the console must never silently claim success. Both `:try_fast_exe` call sites
  (top-of-file and inside `:run_entry_smoke`'s build gate) carry this guard.
- **cmd.exe parse-time-expansion hazard**: both dispatch sites use `if defined HP_INTERACTIVE_RUN
  goto :<label>_probe`, never a parenthesized if/else around a launch+`%ERRORLEVEL%`-capture
  sequence (see `docs/agent-lessons-learned.md`'s "Provider-cascade dispatch is goto-based on
  purpose" for why the parenthesized form silently freezes `%ERRORLEVEL%` to its pre-block value).
- NDJSON row `self.failfast.probe` carries `details.site` (`fastpath`/`interpreter`/`checkpoint`)
  -- not guaranteed at most once per stream, since the post-execution checkpoint can trigger it a
  second time.

### Live-echo mechanism (both `~failfast_probe.ps1` and `~exe_smokerun.ps1`)

Both helpers live-tee the child's stdout/stderr via chunk-based `StreamReader.ReadAsync(char[],
int, int)` polling (one read in flight per stream, enforcing ordering by construction),
`[Console]::Out.Write($chunk)`/`[Console]::Error.Write($chunk)` (no auto-newline -- chunks land at
arbitrary boundaries), EOF is a 0-length read. Chunk-based (not line-based `ReadLineAsync`)
specifically because Python's `input("prompt")` flushes its prompt WITHOUT a trailing newline; a
line-based reader would leave a live user staring at a blank screen until something else flushed a
line. (Full supersession history -- `Register-ObjectEvent`'s cross-thread reordering bug,
`ReadLineAsync`'s no-trailing-newline blind spot -- lives in `docs/agent-lessons-learned.md`.)

Each helper's own `"$exceeded|$exitcode"` result is written to a DEDICATED file
(`HP_PROBE_RESULT`/`HP_SMOKERUN_RESULT`), never printed as the script's own final stdout line --
capturing that via `for /f` backtick-substitution would swallow every live-teed line into the
result parse. The batch caller invokes each helper DIRECTLY (a plain top-level `powershell -File`
statement, not `for /f`-wrapped) so live output flows straight to the console, then reads the
result file via a separate `for /f` afterward.

`~exe_smokerun.ps1` (`HP_EXE_SMOKERUN`, `tools/exe_smokerun.ps1`) is NOT a reuse of
`~failfast_probe.ps1` -- it is the sole verification pass for a build never confirmed working, so
after `HP_SMOKERUN_KILL_MS` (default 30000, test-only override) it calls `$p.Kill()`, conditionally:

### Activity-aware EXE-smoke kill

`Kill()` fires ONLY if the process has produced ZERO output by the deadline -- any output (even
one chunk, even with no trailing newline) skips the kill for the rest of the run, unbounded,
mirroring the fail-fast probe's "classify once, then never kill" philosophy. "Any output" is the
proxy for "interactive input was likely received," since the parent cannot observe stdin directly
and `input(prompt)` is confirmed to flush before blocking. **Accepted trade-off**: a process that
prints once (a startup banner) and then genuinely deadlocks for an unrelated reason now hangs
indefinitely instead of being caught at 30s -- an explicit owner decision ("if interactive input
was received then extend or stop the timeout... don't change the timeout" otherwise).
`:warn_user_code_launch` takes a `main`/`hidden_import` parameter with different wording per
caller, since `:hidden_import_recover`'s own separate, still-unconditional 30s check is
deliberately NOT migrated to this activity-aware behavior. All four wordings keep the two halves that
`self.launch.warning.throwaway` (README REQ-018.5, `tests/selfapps_skiphooks_single.ps1`) counts on one console line,
`Verifying the built standalone EXE` and `do not start real work in it`; the row needs exactly one such line before the
program's own output for a fresh build and for a rebuild after a source change, and none for a cached-EXE repeat
(`tests/test_edge_rows.py` `warning_batch_problems` pins the four wordings and their two halves).
**The stop is a tree stop (PR 576's `turtle_star`).** A PyInstaller one-file EXE is a bootloader that starts the
program as a child, and the child inherits the stdout/stderr pipes. `$p.Kill()` alone stopped only the bootloader, the
child kept the pipes open, the read loop never saw end-of-file and the check (and the whole bootstrapper) hung. The kill
branch now runs `taskkill /T /F /PID` from `[Environment]::SystemDirectory` (not PATH: `tests/test_exe_smokerun.py`
runs the script with a bare PATH) before `Kill()`, writes `~smokerun_killed.txt` only when taskkill (exit 0) or `Kill()`
stopped it and it has exited (a program that ended by itself in that moment is not marked, CodeRabbit PR 577), and
stops waiting on the pipes 5 seconds after the stop with `[WARN] Part of the program may still be running...`, so a
process outside the tree can no longer hold the check. The payload line has 85 characters left under the CMD budget.
`KillWholeTree` in `tests/test_exe_smokerun.py` (Windows only) pins it with a silent parent and a silent child that share the pipes.

### Process-ID display for stuck-program recovery

Both `~exe_smokerun.ps1` and `~failfast_probe.ps1` print `[INFO] Process ID $($p.Id). ... Task
Manager > Details tab > find this PID > End Task ...` right after `Start()` -- `TerminateProcess`
(what End Task calls) targets a single PID directly, unlike `Ctrl+C`/`CTRL_C_EVENT` (rejected:
broadcasts to the WHOLE console process group, would also hit `cmd.exe`/`powershell.exe`). Uses
`Write-Host` deliberately (auto-newline, never captured into the output buffers, so it can't be
mistaken for the user's own program output).

### The 30 second cap is read from that Process ID line (`self.launch.cap.silent` and `.output`, Item 124)

**Touch the `[INFO] Process ID <n>.` line of `tools/exe_smokerun.ps1`, the default `$killMs = 30000`, the `HP_SMOKERUN_KILL_MS`
override, the `-not $sawOutput` condition of the `Kill()`, or the console lines of the verdict in `:run_exe_smokerun` and
`:smokerun_ndjson`, must understand `tests/selfapps_launch_cap.ps1`.** README REQ-018.6 says the verification run of a new build is
force-stopped only if the program has printed nothing 30 seconds after it started. `tests/test_exe_smokerun.py` proves both halves on the
runner alone with the wait cut to a fraction of a second; the two rows run the real wait, an EXE the bootstrapper built and the console
the user reads (contract-uv lane, gating, 15-minute limit per run, one default uv bootstrap each in `tests/~selftest_launchcap_<name>`).
- **What is measured, and why not the length of the bootstrap.** A PyInstaller onefile EXE is two processes. The length of a bootstrap
  says nothing exact about when the stop happened. The runner prints the id of the process it started; the
  script opens that process by id as soon as the line is on the console and takes the stop from the process's own start and end time
  (`lifetimeSource` says whether it had to fall back to the polled time). The row does not judge whether the program below the
  bootloader ends (`programSurvivedStop` is recorded only): no shall names it. Since PR #577 the runner stops the whole tree.
- **Silent**: a program that prints nothing for 75 seconds. The EXE must live 28 to 45 seconds, the console must say
  `[INFO] Entry smoke exit=-1` and `[STATUS] Run Status: TIMED OUT (hit the ~30s verification cap`.
- **Output**: a program that prints `Launch cap name? ` and waits. The script keeps the bootstrap's redirected standard input (started
  with `System.Diagnostics.Process`; a file redirect is at its end and answers at once, so it cannot be silent for 46 seconds) and
  writes one line 46 seconds after the program's own first ledger line. The prompt must be on the console within 30 seconds, the EXE
  must live at least 44 seconds, and the console must say `Entry smoke exit=0` and `Run Status: SUCCESS (Exit Code: 0)` and no TIMED OUT.
- **Coupled strings**: the Process ID line (`[INFO] Process ID <digits>.`, the wording after the point is free), the exit line, the two
  status lines, the program's prompt and reply text, and the 30000 default. Nothing in the job (`HP_CI_LANE` only), in the batch file or
  in the script sets `HP_SMOKERUN_KILL_MS` during these runs; the script removes it for the run and restores it, so a lane that set it
  could not make the rows prove nothing. A reworded status line fails the rows by design; `tests/test_launch_cap.py` builds its consoles
  from the real `call :log` lines of `run_setup.bat` and the real `Write-Host` line of the runner, so the wording is checked locally first.
- **Not covered**: the checkpoint and fast-path probes (`~failfast_probe.ps1`, which never kills), the repair loop's own 30 second cap
  (`self.repair.cap`, REQ-018.7), and the interactive case with a real console window.

### Argv passthrough (REQ-026, P1)

`HP_APP_ARGS` is captured ONCE at the very top of `run_setup.bat` from `%2`-`%9` (never via
`shift`, since `%~1` is read directly at several later call sites) -- caps the feature at 8 extra
arguments. **`HP_PROBE_ARGS`'s contract is "caller provides a fully-quoted, ready-to-use string,
used VERBATIM"** -- NOT wrapped in an extra pair of quotes by the receiving script (a pre-existing
single-quote-wrap was correct only for one token; wrapping multiple pre-quoted tokens collapses
them into one argv element). Every assignment site must quote/re-quote per this contract:
`:try_fast_exe_probe` (`%HP_APP_ARGS%` alone, EXE is self-contained), `:verify_no_exe_probe`/
`:run_postexec_checkpoint` (`"%HP_ENTRY%"%HP_APP_ARGS%`, entry path re-quoted first). The two
direct (non-probe) legacy branches append `%HP_APP_ARGS%` as ordinary additional quoted tokens.
`tools/exe_smokerun.ps1` needed a NEW variable (`HP_SMOKERUN_ARGS`, no prior `Arguments` handling
at all), same contract.

`:log` must never interpolate `%HP_APP_ARGS%`'s content -- a user argument can legally contain
`<`/`>`/`|`/`&`. The one new log line this feature adds is content-free ("extra launch argument(s)
detected").

The CI-only `HP_CI_SKIP_ENV=1` path deliberately does NOT receive `HP_APP_ARGS` (test infra with no
interactive terminal to benefit). `:offer_optimized_build`'s internal build-verify launch DOES need
it (it launches a brand-new, never-before-executed Nuitka binary) -- but reads `$env:HP_APP_ARGS`
directly in PowerShell rather than cmd.exe-substituting `%HP_APP_ARGS%` into `-Command` text, since
the value contains literal embedded double-quotes per token that would corrupt naive substitution.
**`:hidden_import_recover`'s EXE start gets them too since Item 129** (it was listed here as a
deliberate omission, "a diagnostic re-run of an already-verified build", which is wrong: the loop runs
after a FAILED check run, and its start after a rebuild is the run that decides whether the repair
worked). The loop's one start line (`:hidden_import_loop`, after `set "HP_HIR_EXE=..."`) carries the same clause as the
optimized build's line, `if($env:HP_APP_ARGS){$si.Arguments=$env:HP_APP_ARGS};` directly after
`$si.FileName=...;`, so the loop's every start, the one after the last rebuild included, runs with the
command line of the check run. Without it a program that needs its arguments (`--input "data file.csv"`)
failed after the rebuild for the missing argument and the repaired EXE was reported as not verified.
`tests/selfapps_repair_consent.ps1` scenario `args` (`self.repair.args`, README REQ-026.1 and REQ-018.2)
runs the real bootstrap with `app.py --input "data file.csv"` and a program that exits 2 unless argv is
exactly those two arguments, records argv at every start (a ledger at an absolute path), and needs each
start to have seen them and the repaired EXE to pass; `tests/test_repair_cap.py` pins the clause in the
line and runs the line's text through `pwsh` against a stand-in that prints its argv (with the arguments,
without, and the first version of the line as the control that drops them). The two lines share one
stop text AND one argument clause: a change to either is a change to both lines and both unit tests.

### The `__main__.py` hint mirrors the REQ-002.31 launcher test (Item 150, REQ-002.35 to .37)

**Touch `:package_main_launcher`, `:pml_candidate` or `:count_python`, must understand `:check_deep_main_hint`.** For a
package the hint names the folder above the top package and says to copy `run_setup.bat` there only where the launcher
would be written there: no `.py` file of its own (the `:count_python` rule, `~` names left out) and `:pml_candidate`
over that folder's subfolders finding exactly this package, one level down. A change to what the launcher accepts
changes what the hint promises, and the other way round. The hint runs `:pml_candidate` after a `pushd`, then clears
`HP_PML_*` in `:dmh_clear`. It does not read that folder's `pyproject.toml`: a command declared there (REQ-002.29) comes
before the REQ-002.31 launcher when setup runs.

### First-argument check (Item 67): runs before the fast path, hands `:determine_entry` a normalized name

**Touch the pre-flight order, the fast path, or either `:determine_entry` call site, must understand
the others.** The block after the REQ-011 check validates `%1` (empty is fine; a `*` or `?` is
rejected because `if exist` treats them as patterns; otherwise it must be an existing `.py` as typed,
or `%1.py` must exist, and neither may be a folder: `if exist` is true for a folder, so each test is paired
with `if not exist "<name>\"`, which is true only for a file) and stops with a usage message, status `error`, exit 1 and a released lock.
Order matters: REQ-011 (cross-folder) first, then this check, then `:compute_interactive_run`, then
`:try_fast_exe`. The forwarded program arguments still start at `%2` (`HP_APP_ARGS`), so a first
argument that was silently dropped used to shift every argument by one, which is what made the
cached EXE fail fast and get discarded.
- `HP_ENTRY_FILE_ARG` (not `HP_ENTRY_ARGS`, the py-launcher arguments) is the normalized name; both
  `call :determine_entry` sites (inside `:ci_skip_entry`'s caller and `:after_env_bootstrap`) pass
  it instead of `%~1`. Any new reader of the entry argument must use it, or a name typed without
  `.py` would be seen raw. The `HP_CI_SKIP_ENV` path never reads `%1` for entry selection, but the
  validation still runs there.
- Every early top-level stop that can happen after `:acquire_lock` must `call :release_lock` (the
  REQ-011 stop did not, so a rejected drag-and-drop blocked the next run in that folder for up to
  two hours; `self.entryarg.stops_release_lock`).
- Regression: `tests/selfapps_entryarg.ps1` (`real` lane, gating).

### The entry picker asks once per bootstrap because `:determine_entry` runs twice (Item 109, REQ-002.19)

**Touch `:pick_entry_interactive`, either `:determine_entry` call site (`:after_env_mode_selection`, `:after_env_bootstrap`) or the
provider cascade's re-entry, must understand this.** A normal bootstrap chooses the entry file twice (before the dependency phase and
again before the build; a cascade tier a third time). The subroutine's answer is therefore kept in `HP_PICKED_ENTRY`, set once after the
`Picker entry selected` log line and read as the first lines of the subroutine (copied into `HP_ENTRY`, then `exit /b 0`), BEFORE the
`HP_NONINTERACTIVE`/`HP_CI_LANE` gates. The variable is cleared ONCE near the top of the file next to `HP_HIC_ANSWER`, never
inside the subroutine: a value inherited from the calling terminal would otherwise be taken for the user's answer, and a clear inside it
would erase the answer on the second call. Before the fix the second call asked again with nothing typed, `choice` timed out and the
default replaced the file the user had chosen, so the program that ran was not the one picked (found by `self.entry.picker.number`,
which now counts the menus shown). Any new place that asks the user something inside a function `:determine_entry` or `:after_env_*`
calls must make the same once-per-bootstrap decision (compare `HP_RTI_OFFERED`, `HP_VISA_DECISION`, `HP_HIC_ANSWER`).
`tests/test_picker_gate.py` (`PickerAsksOnce`) pins the clear, the set and the read.
The list itself is built by one pipeline (`dir /b /a-d *.py`, then `findstr /v /b /c:"~"`, then `findstr /v /b /l /c:"._"`, then `sort`) whose two filters must
stay equal to what `find_entry.py` skips (README REQ-002.13); `PickerMenuFilter` pins both stages and `self.entry.picker.metafile` shows a `._` copy is not listed (Item 108).
**A test module is skipped by `find_entry.py`'s rules 3 and 4 only, never by the picker (Item 125, README REQ-002.27 and .28).** `is_test_module` in `tools/find_entry.py` takes a
file named `test_X.py` or `X_test.py` (any letter case) whose AST imports `unittest` or `pytest` (an import inside a function counts, a word in a string or comment does not, an unparseable file is not
one); `main()` removes those files from the pool of the guard rule and the alphabetical fallback and puts them back only when nothing else is left, so a folder of nothing but test modules
still runs one. The preferred names, a sole `.py` file and a named first argument are decided before that point and do not change; the picker still lists every `*.py` (a user may
mean the test file), and the exit code 3 of the fallback is unchanged, so `calc.py` (no guard) next to `test_calc.py` is `calc.py` with the picker offered, not a silent pick. The name alone is not
enough on purpose: a lab script called `test_scope.py` that drives an instrument is a program, and the audience (VISA users) writes those (`self.entry.testmodule.script`). The helper is Python 3.9
grammar and has 87 characters of payload margin; `self.entry.testmodule.guard`/`.library` are the rows that were red on the short lanes before the fix.
**`_parse` reads with `utf-8-sig`, not `utf-8`** (CodeRabbit, PR #536): a BOM stays in a text-mode string as U+FEFF and `ast.parse` refuses it, so a BOM-prefixed file was "unparseable", which hid its guard from rule 3 as well (a defect older than Item 125) and made a BOM test module look like a program. `errors="ignore"` stays, because parsing the raw bytes would drop the tolerance for a stray cp1252 byte (`test_bytes_that_are_not_utf8_are_still_read`). Pins: `test_a_byte_order_mark_does_not_hide_a_test_module` and `_a_guard` in `tests/test_find_entry.py`.

### Honest ambiguous-exit messaging (REQ-027, P2)

`:print_no_exe_briefing`'s header now dispatches on `HP_NOEXE_VERIFY_FAILED` (set in both branches
of `:verify_no_exe_interpreter` whenever `HP_SMOKE_RC` is nonzero) rather than unconditionally
claiming "your code ran successfully" -- mirrors the pre-existing `HP_EXE_VERIFY_FAILED` pattern
for the EXE path. A new `:print_fastpath_ambiguous_note` (called from
`else if defined HP_FASTPATH_RUN_FAILED`) closes the OTHER previously-silent gap: the "cached EXE
kept despite a later non-zero exit" case had NO postflight panel at all (the fast path's own
briefing dispatch is entirely skipped by design). Plain informational print, no consent gate --
points at the direct-run command and at deleting `dist\<env>.exe` for a fresh dependency check.
Neither panel asserts a root cause (real bug vs. unresolved dependency vs. something else stays
undistinguished, by design).

Rows and the exact strings they match (README REQ-027.1 to .3): `self.honest.noexe.caveat`
(`tests/selfapps_pyinstaller_fail.ps1`, `execfail_runtimefail`) matches the caveat heading, the "so we can't tell
whether that's a bug ... or something this bootstrapper missed." sentence, the absence of the success heading and
of "your code ran successfully just now", and the `[WARN] REQ-016: Post-flight briefing printed; no EXE produced,
interpreter run also unverified.` log line; `self.honest.fastpath.note` / `.outcome`
(`tests/selfapps_failfast_probe.ps1`, alive scenario) match the "SETUP COMPLETE -- BUT WE CAN'T CONFIRM" heading,
"Delete dist\<exe name> and run this bootstrapper again.", the `[WARN] REQ-016: Post-flight note printed; ...` line,
state `ok` and exit code 0. Both read the console text with whitespace flattened (the panels wrap sentences over
several `echo` lines), so a reworded or re-wrapped sentence only needs the test string updated, but a changed
heading or log line breaks the rows by design.

## Advice after a run that could not work (`:run_advice`, README REQ-018.70 to .76 and .90 to .97) is worked out twice and shown twice

**Touch `:exe_smokerun_hints`, `:run_advice`, `:pfb_streamlit`, `:noexe_streamlit`, `:pfb_not_started`, `:noexe_not_started`, `tools/run_advice.py`,
`tools/start_advice.py` or `tools/need_advice.py`, must understand these.**
- `:run_advice <error output>` sets `HP_ADVICE` and, when neither the EXE nor a plain start starts the program, `HP_ADVICE_APP`, and leaves the
  lines in `~run_advice.txt`. It asks `need_advice.py` (a key, Playwright's browser) first, then `start_advice.py` (a web app, a Django site, tests),
  then `run_advice.py`, because a web app that stops on a missing key needs the key. It runs after each run of the program and once more at `:success`, because the last run decides what is said at the end. `:run_advice_once` shows it once
  before the questions, `:run_advice_show` always, after the briefing.
- At `:exe_smokerun_hints` a hit skips the general hint and the `--add-data` line, but the line `Missing data file detected` stays: tests read it.
- After a failed run `:run_advice_last` keeps what is there: the repair loop and the second run have their own output files, not `~run.err.txt`.
- The three helpers write UTF-16 with its mark, because `type` shows that right in every console and turns it into the console's code page for
  the log. The saved error output is ASCII with `?` for other letters, so `low()` in `run_advice.py` compares paths with `?` for those.
- `findstr` looks for a few words before a helper is written, so a run with nothing to say costs nothing. A new kind of program or error needs its
  word there too (`tests/test_start_advice.py` holds the known errors and programs against those lines).
- `start_advice.py` reads `HP_SMOKE_RC` from the environment: argparse and `sys.exit('...')` fail without a traceback. A run of the EXE leaves it
  empty, and hands its error file over only when it failed. A run that ended well is handed over with a file name that does not exist, or with 0.
- With the environment in the program's folder the printed lines start with `.uv_env\...`, without that folder. A copied or moved folder can reuse
  its EXE and then shows `~start_steps.txt` again, so a full path would name the old place (`self.start.again` runs in such a copy).
- A check run that ends with 0 calls `:run_advice` too (`:smokerun_ok`), with a file name that does not exist. With `HP_ADVICE_APP` and exit code 0 the
  checkpoint and the optimized build are skipped, and the two briefings open with their `not_started` heading. `~bootstrap.status.json` stays ok.
- `~start_steps.txt` keeps the lines for `HP_ADVICE_APP`. The cached-EXE fast path has no interpreter, so `:run_advice_last` shows that file. A run that
  has an interpreter deletes it first, so it cannot outlive a change of the program.
- The line number is read from the file as it is now. The traceback of an EXE counts lines of the file before setup wrote its PEP 723
  header, and quotes the wrong line after it, so it is not used.
- `HP_RUN_ADVICE` has 15 characters left under the 8191 limit, `HP_START_ADVICE` 25, `HP_NEED_ADVICE` 18. The helpers print the lines, so the demo doc ratchet does not see
  them; `tests/test_run_advice.py` looks for the first line of each in demo doc Scenario 31.

---

## Four rows read the post-flight briefing's console text, and one cuts the NI-VISA gate out of the batch file (Item 111)

**Touch `:print_postflight_briefing` (a heading, the keep or delete list, the two lines `Your standalone application is ready:` and
`dist\%ENVNAME%.exe`, the interpreter command line, the two `REQ-016` log lines), the derivation of the environment name from the folder
name, or `:visa_subfolder_gate`, must understand these.**
- `self.tilde.keepfiles` and `.deletable` (`tests/selfapps_tilde_files.ps1`) read the console of a default run of a program in a folder
  named `~tilde_work`: the files under `KEEP these files with your project:` (the first word of each line with a ` -- ` after it, up to
  `SAFE TO DELETE`) and the EXE on the line directly under the ready line. Each named file must exist in that run, so a keep-list line for
  a file the bootstrapper does not write turns the row red with the file named (REQ-015.7). The folder name is chosen because the
  derivation `-replace '[^A-Za-z0-9_-]', '_'` turns `~tilde_work` into `_tilde_work`: the expected EXE is `_tilde_work.exe`, so a
  derivation that kept the `~` is a red row with both names. The deletion step removes every `~` entry of the program folder, `dist` and
  `build`, and the first run's own logs with it, so the script keeps the last lines of both in `tests/~tilde_files_evidence.txt`
  (written last, after every folder was listed, so it cannot be taken for something the bootstrapper created).
- `self.caveat.runline` and `.sentences` (`tests/selfapps_caveat_briefing.ps1`) read the caveat variant of the same block: the heading
  `SETUP COMPLETE -- WITH A CAVEAT`, the text up to `RUNNING YOUR APP` (flattened to one line: it must hold `Your Python environment was
  set up and the packaging step completed without a fatal error.` and no sentence that names dependencies or an install together with
  a verification word that is not negated: a negator stands at most two words in front of the word, or the word starts with un-, and a
  negator elsewhere in the sentence does not count, "verified, not just installed" is a claim; a console that also carries the success
  wording `Your standalone application is ready:` fails both rows), the first line that starts with a double quote under `directly via the interpreter at any
  time:` (two quoted paths, written to a `.cmd` file as printed and run from the program folder, which must print the program's line and
  leave its exit code), and the setup log's `[WARN] REQ-016: Post-flight briefing printed; EXE unverified, advised direct run.` (never
  the `[INFO]` line). Reword a sentence of the caveat and the row names the missing sentence; the unit tests replay the real echo lines of
  the block (`simulate()` in `tests/test_tilde_files.py` and `tests/test_caveat_briefing.py`) and hand the text to the scripts' own
  judging functions through real `pwsh`, so the wording is checked locally before a lane run.
- `self.nivisa.signals.*` (`tests/selfapps_visa_signals.ps1`) cut `:visa_subfolder_gate` up to `:dll_bundle_recover` out of the batch file
  and run it under cmd.exe, like `selfapps_choice_cancel.ps1` does for the Ctrl+C gates. The block must keep: the five labels of the
  gate, only variables the driver sets or clears (`KNOWN_VARIABLES` in `tests/test_visa_signals.py`), the four signal lines each once and
  live in the order test answer, `HP_CI_LANE`, `HP_NONINTERACTIVE`, then the timer line and exactly one live `choice` line,
  which the driver replaces with a recording stub that answers yes. The answer is the point: a gate that read the console in spite of the
  signal would take the yes and accept, so a signal row cannot pass by a stub that declines, and the control run (no signal) shows the stub
  is reachable. The control row is also the proof of README REQ-008.12 (the question waits 30 seconds and defaults to No), so its tag is
  `REQ-008.12, REQ-008.14` at both call sites and `tests/test_visa_signals.py` fails when the control stops naming the 30 second wait (Item 124).
- `tests/selfapps_pyvisa_subfolder.ps1` still runs the real bootstraps of the same gate and stays the proof that the main flow calls it; the
  new script proves the gate alone.

## The note about saved files (`:pfb_saved_data`, REQ-016.25 to .29) is written once and shown twice

**Touch `:pfb_saved_data`, `:pfb_saved_data_note`, `~exe_saved_data.txt`, the fast path's launch or `tools/exe_saved_data.py`, must understand the others.**
The briefing writes `~exe_saved_data.txt` and `:try_fast_exe` only types it, because the cached EXE starts before an interpreter is
chosen: `HP_PY` is empty there, so the finder cannot run and the command line in the note could not be printed. The file cannot go
stale on that path, since a changed `.py` rebuilds the EXE and the briefing of that run rewrites or deletes it. A run without
`HP_FRESH_BUILD_OK` must not delete it: after a typing error that is undone, the EXE in `dist` is the cached one again. The lines of the note go
to a file, so the demo doc ratchet does not see them; `tests/test_exe_saved_data.py` holds them to demo doc Scenario 43d instead.
The finder is static on purpose: the check run gets no keyboard, so a menu program never reaches its save, and the temporary folder
is gone when the run ends. Its payload line has about 190 characters left (some 140 bytes of source), so a larger rule needs an old one shortened.

---

## Two more blocks are cut out and run against stubs: the conda eviction and the NI-VISA install (Item 122)

**Touch `:evict_and_rebuild` (up to `:conda_bulk_install`), `:select_conda_bat` (up to `:download_miniconda_exe`), the NI-VISA block
(`:visa_wanted` up to `:visa_done`), a `[VISA]` or `Self-healing:` log text, the two `reg query` lines, the pip freeze lines before the block
or `tests/judge_support.py`, must understand these.** The technique is that of `selfapps_conda_transient.ps1`, `selfapps_choice_cancel.ps1` and
`selfapps_visa_signals.ps1`: the script cuts the real block by exact trimmed lines, wraps it in a driver batch file that defines everything
the block reaches and runs it under cmd.exe with closed standard input. One ledger file (`~driver_ledger.txt`) is written in order by the
driver, the stubs and the block's own `:log` lines, so the order of the calls is the evidence and a stub's record cannot vouch for a log
line. The driver is built from the real block, so a change to the block changes what runs; the unit test lists what the block may reach
and fails with the script to update.
- **Conda eviction** (`tests/selfapps_conda_evict.ps1`, `self.corrupt.conda.evict.install` and `.installfail`, REQ-020.5 and .9). The block
  deletes `%MINICONDA_ROOT%` inside `if not defined HP_TEST_SKIP_EVICT (`, calls `:download_miniconda_exe` and `:try_conda_install`, selects
  the fresh `conda.bat` with `:select_conda_bat` and goes on at `:after_conda_bat_validation`, or ends the run with `call :die "[ERROR] Fresh
  Miniconda install failed after self-healing eviction." 4` followed by `exit /b 4`. The driver's stubs record whether the damaged
  installation's folder is already gone when the download and the install start (that order is the claim of REQ-020.5), and the control
  scenario (`HP_TEST_SKIP_EVICT` set) shows the result is the block's and not the driver's. The one real bootstrap uses
  `HP_FORCE_CONDA_ONLY=1`, `HP_TEST_HEAL_ANSWER=Y`, `HP_OFFLINE_MODE=1` and a private `PUBLIC` and `TEMP`, so the Miniconda download is
  skipped and the run must end with exit code 4; it reads four log texts (`Corrupt conda binary detected at: `, `Self-healing: corrupt conda
  evicted from `, `Offline mode: skipping Miniconda download.`, `Fresh Miniconda install failed after self-healing eviction.`), each of which
  must stay in exactly one live `call :log` or `:die` line, and a reworded one fails `tests/test_conda_evict.py` first. The real Miniconda
  installer is not run: the conda-full lane runs `:try_conda_install` on every bootstrap.
- **NI-VISA** (`tests/selfapps_visa_present.ps1`, `self.nivisa.present.noinstall`, `.subfolder` and `.control`, REQ-008.2). The block reads the
  registry only through two lines that start with `reg query` (the look before the install and the poll after it); the driver replaces
  both, the two download lines (curl and the PowerShell second method), the installer call and `:visa_subfolder_gate` by recording stubs
  (`:stub_reg_query`, `:stub_curl`, `:stub_ps_download`, `:run_installer_timeout`, `:visa_subfolder_gate`). The order the block keeps is the
  shall: the look for a present driver comes before the question and before the download, so `[VISA] present` ends the block with nothing
  downloaded, installed or asked, for `NEED_VISA=2` too. The control (absent at the first look, present after the installer stub) must download
  once, install once and log `install_success`, which is what the other two are compared with. Four log texts are matched by the judges and
  stay in one live `call :log` line each (`[VISA] present`, `[VISA] download method: `, `[VISA] installer exit code: `,
  `[VISA] install_success`); a new `[VISA]` line that says a driver was downloaded, installed or skipped needs the judge's pattern
  (`SAID` in `tests/test_visa_present.py`) looked at on purpose. The control's installer file is a four byte `MZ` file because the block runs
  a real PowerShell check of the download before it starts the installer. **What the rows do not show**: the registry answer is the
  scenario's, so that the two lines look at `HKLM\SOFTWARE\National Instruments\NI-VISA` and the value `CurrentVersion` is pinned as text
  only, and a real NI-VISA install is not run (a hosted runner cannot install it, installer exit code -125202).
- **The pyvisa package** (`self.nivisa.pyvisa.installed`, `tests/selfapps_pyvisa_subfolder.ps1`, REQ-008.15) reads `~dependency_installed.txt`
  of the declined and of the accepted run. The freeze is written by the install step before the NI-VISA block, and the setup log's
  `DEP_INSTALLED_CAPTURED=1` line says that the file is this run's; a change that moves the freeze behind the block or drops that line turns
  the row red with the missing piece named (`flow_problems` pins the order). Both folders declare `pyvisa` in `requirements.txt`, so the row
  shows that the answer does not change which packages are installed, not that the import alone adds the package. Its two
  `~dependency_installed.txt` upload patterns are forward-slash only and sit far down the 56k-character `path:` list of the `test-logs`
  upload (CLAUDE.md, "Persisted CI run-page warnings"): if a late scenario's file goes missing from the artifact, suspect that list first.
- **`tests/judge_support.py`** is the one copy of the helpers these two tests share (`cut_block`, `live_bat`, `variables_in`, `mutate`, the
  ledger builders, `step_block`, the strict pwsh driver for judging functions). `mutate()` asserts that its anchor occurs exactly once,
  `step_block()` finds a workflow step by the script it runs and gives it no comment of the step above, and the driver runs each judging
  function alone in strict mode with `$__`-prefixed variables. A change to a helper is a change to every test that imports it, and
  `tests/test_judge_support.py` is where the helper's behavior is pinned. The older tests of this family (`test_visa_signals.py`,
  `test_choice_cancel.py`, `test_repair_consent.py`, `test_edge_rows.py` and others) still carry their own copies of the same helpers;
  moving them over is a separate change.

## Post-execution checkpoint (Slice 2b-C, second half)

`:run_postexec_checkpoint` is a **consent gate** (echo prompt unconditionally, then
`HP_TEST_CHECKPOINT_ANSWER` override, then `HP_CI_LANE` auto-decline, then interactive `set /p`) --
NOT the `HP_INTERACTIVE_RUN` silent-skip convention the fail-fast probe uses; do not conflate the
two. Called at the end of every FRESH verification run (`:smokerun_ndjson` and both branches of
`:verify_no_exe_interpreter`) -- never from `:try_fast_exe`'s reuse (would violate the fast path's
zero-friction rule even on auto-decline, since the prompt still echoes in CI). On accept, reuses
`:run_failfast_probe` (site `checkpoint`) with its OWN output files
(`~checkpoint_run.out.txt`/`.err.txt`) and explicitly saves/restores `HP_SMOKE_RC`/
`HP_PROBE_EXCEEDED` around the call so the caller's own downstream code still sees the FIRST run's
result. Cascade re-entry can offer this (and `:offer_optimized_build`'s prompt) more than once per
bootstrap -- each cascade tier is a genuinely different build.

**Every question that follows a run of the program first discards pending keys (README REQ-018.42, .44 to .48 and .52).** The checkpoint,
the optimized-build offer, the window question, the Miniconda question and the last-chance offer read with `set /p`, which takes what
is already typed, so each runs the same `[Console]::ReadKey($true)` line. Item 147: the line stands directly in front of the
question's first line on screen (and before the last-chance offer is asked again after `R`), not in front of the read, so an
answer typed once the question shows is kept. It runs only when neither `HP_CI_LANE` nor `HP_NONINTERACTIVE` is set, so an
automated run starts no extra process, and it reads nothing when standard input is redirected. The runtime-install and repair questions are timed
`choice` questions, and `choice.exe` discards the pending keys itself (run `51463600580`: `self.typedkeys.runtimeinstall` and
`.repair` passed on the unfixed batch file while `.optbuild` failed), so they carry no such line. A new question after a run gets the
line if it reads with `set /p`, and in both cases an entry in `tests/test_typed_keys.py` and a scenario in
`tests/selfapps_typed_keys.ps1`, which types into a hidden console with `WriteConsoleInputW`. The package-folder
question (`:package_gate`, README REQ-021.20) follows setup work and not a run, and has the same line, entry and
scenario. So does the question about another Python (`:python_switch_gate`, README REQ-018.66, row
`self.typedkeys.pyswitch`): it is asked at the very end, and its line stands before `~python_switch.py show`, the
first line of its screen.

**The reason leads the question's second line (field feedback 2026-12-03, README REQ-018.8).** A person reads the line right above
the prompt first, and the reason used to come at the end of the sentence (`You can run your program again now via the interpreter
as an extra diagnostic check.`), so the question read as a request to run the program for no stated purpose. The block is now the
heading, `*** As an extra diagnostic check, you can run your program again now via the interpreter. (Optional) ***` and the risk
sentence, unchanged. `tests/test_prompt_clarity.py` holds the three lines (`CKPT_HEADING`, `CKPT_REASON`, `CKPT_RISK`),
`self.checkpoint.reason` (`tests/selfapps_postexec_checkpoint.ps1`, real and conda-full lanes, gating) requires them once each,
in order and directly one after the other in the console of a real run, and `tests/test_rerun_prompts.py` still holds the risk
sentence inside the block. The prompt line itself has no forced-interactive hook (only `HP_TEST_CHECKPOINT_ANSWER`), so no CI
console ever shows it; the three lines above it are what the row can judge. A reword changes the constants, the three batch
lines, the judge and the demo doc together.

**The four elective offers (this checkpoint, `:offer_optimized_build`, `:runtime_install_offer`, `:last_chance_offer`)
decline without waiting when `HP_NONINTERACTIVE` or `HP_CI_LANE` is set (README REQ-018.9, Item 94b).** Each
gate has the same shape: the heading echo line, then two live `defined <SIGNAL>` lines, then the line that reads the
answer (`set /p` or `choice`), and a decline `call :log` line. `tests/selfapps_offers_noninteractive.ps1` (real lane,
gating, rows `self.offers.nonint`/`.cilane` plus the no-signal control `self.offers.control`) runs each
signal alone with closed standard input and reads the heading, the absence of the prompt text and the decline line from
the console log; `tests/test_offers_noninteractive.py` pins the shape in the batch and the regexes against the real log
lines. A new elective offer needs the same gate and an entry in the script's `$specs`, or the row for that offer does
not exist. A fifth question has the same gate shape (heading, three live `defined` lines, `choice /T 30 /D N`): the
`--hidden-import` repair loop's `:hidden_import_consent` (Item 97, next to the Item 96 section below). It is not in
`$specs`: it is only reached after a failed EXE check run and its decline ends a loop, so it has its own script
(`tests/selfapps_repair_consent.ps1`, rows `self.repair.*`). The other gates (cascade, system-build, corrupt-conda) still
read only `HP_CI_LANE` (open question 2).

**Cascade approval skips BOTH elective offers, but ONLY at the `exe` call site, ONLY when the
CURRENT tier's cascade was just approved** -- asking about a build the user just opted away from
wastes real time (the optimized-build offer alone can take a minute+). **The smoke run ITSELF is
never skipped**, even then: `HP_CASCADE_APPROVED` only means the next tier will be TRIED, not that
the cascade actually reaches one (every remaining tier could still be unavailable/declined,
falling back to keeping the CURRENT build) -- so `:run_exe_smokerun` always runs; only the two
elective follow-up calls inside `:smokerun_ndjson` are conditionally wrapped.

**`:cascade_consent_gate`'s real-interactive branch uses a TIMED `choice /T` prompt** (default 30s,
mirrors `:pick_entry_interactive`'s pattern; `/D N` on timeout) instead of an unbounded `set /p` --
several sibling gates still use unbounded `set /p` and share the same "hangs unattended" property,
fixing all of them was out of scope for this pass. A companion "dependencies may be incomplete"
note (`HP_DEP_MAYBE_INCOMPLETE`, set when a cascade candidate was detected but not approved) warns
at decision time and again right before the EXE launches -- a note, never a second gate.

**All four timed `choice` gates (`:cascade_consent_gate`, `:visa_subfolder_gate`, `:runtime_install_offer`, `:hidden_import_consent`)
send errorlevel 0 to the decline as well as 2 (Item 105).** `choice` leaves 0 for Ctrl+C or Ctrl+Break and 255 for an error, and
`if errorlevel 2` is true only for 2 or more, so each read is followed directly by `if errorlevel 2 goto <decline>` and
`if not errorlevel 1 goto <decline>` (nothing between the `choice` line and the first guard, not even a `rem`), and only a code of exactly 1
reaches the accept line. A new timed gate needs the same two lines, an entry in `$gates` of `tests/selfapps_choice_cancel.ps1` (the
driver that answers 1, 2, 0 and 255; rows `self.consent.cancel.*`, contract-uv lane, gating) and its decline label in `DECLINE_LABELS` of
`tests/test_choice_cancel.py`, which pins the two lines, their order, their target and that nothing sits between. The entry picker's
`choice /C 123456789` takes a digit and not a yes, so it is a different shape and is not covered.

## Runtime missing-module scan (`:scan_runtime_missing_module`, Item 65 slice 1)

**Touch how a run's stderr is captured, or add a new place that runs the user's program, must
understand this scan.** A program can print `ModuleNotFoundError: No module named X` and exit 0 (a GUI
toolkit catches an exception raised in a callback and keeps running), so the exit code never shows it.
`:scan_runtime_missing_module <site> <stderr-file>` runs `~runtime_module_scan.py`
(`HP_RUNTIME_MODULE_SCAN`, `tools/runtime_module_scan.py`) over the stderr of the run that just finished.
- **Call sites**: `:smokerun_ndjson` (EXE verification run, `~run.err.txt`), the legacy branch of
  `:verify_no_exe_interpreter` (`~run.err.txt`), and `:run_failfast_probe` just before its cleanup (covers
  the interactive interpreter run, the post-execution checkpoint's `~checkpoint_run.err.txt`, and the
  cached-EXE probe). A new launch point that captures stderr should call it too.
- **No interpreter, no scan**: it returns at once when `HP_PY` is undefined. The cached-EXE fast path runs
  before provider selection, so it is skipped by design (README REQ-018.13 says so). `HP_PY` is cleared at the top of the file and
  first given a value after the fast path's top-level `call :try_fast_exe`; `tests/test_scan_skip_rows.py`
  (`FastPathMechanism`) pins the first live line of the subroutine, that order, that `:try_fast_exe` never calls the scan and that
  `:run_failfast_probe` calls it once. The behavior is `self.runtime.scan.fastpath` (Item 124): a second bootstrap of the same folder with
  `HP_TEST_FORCE_INTERACTIVE_PROBE=1`, because the plain CI fast path redirects the program's output to files (no traceback on the
  console, so a scan that never ran and a scan that was skipped look the same). The forced probe live-tees the traceback to the console
  after the `Launching your program now via the cached standalone EXE` line; the row requires that line once, no discard-and-rebuild
  (a rebuilt EXE is verified through the scan) and the traceback after the launch, then no `[WARN]` naming a module, no closing
  reminder and no `self.runtime.module_missing` row.
- **What it reports**: a top-level name from `No module named 'X'` that `find_spec` cannot find, is not in
  `sys.stdlib_module_names`, and is a plain identifier. The helper runs from the app folder, so a module file
  next to the user's script is found and not reported. A stdlib name (the embeddable Python has no tkinter)
  is a different problem and pip advice would be wrong. Names are identifiers only because `:log` and the
  reminder echo them unquoted. `self.runtime.scan.skipped` (Item 124) shows all three rules in one bootstrap: a program prints a
  traceback for a package nobody installed (`xlsxwriter`), a standard library module Windows does not have (`fcntl`) and a module file
  next to the script (`rtmsibling.py`), and only `xlsxwriter` may be named, once, on the console, in the closing reminder and in the
  rows. The sibling is not importable by the frozen EXE (its folder is not on the EXE's path) but is found by the helper, whose
  `sys.path[0]` is the app folder; the standard library rule needs Python 3.10 or newer (`sys.stdlib_module_names`).
  **The scan reads one sentence, the classic `No module named 'X'`, and the interpreter does not always print it.** CPython 3.15 words a
  missing top-level standard library module differently: `Standard library module 'fcntl' was not found` on Windows (the frozen EXE of run
  `45973055196`) and `Unsupported platform for Windows-only standard library module 'msvcrt'` on Linux (a 3.15.0b4 probe, the same with
  site enabled and with `-S`); 3.12 and 3.13 print `No module named` for the same missing module. A package that is not installed and a
  module file next to the script keep the classic sentence on 3.15 too, with `. Site initialization is disabled, did you forget ...`
  appended when site is off, as it is in a frozen EXE (the scan's pattern stops at the closing quote, so it reads those lines as before).
  The scan never reads the 3.15 standard library sentence and that is right (pip advice for a standard library module would be wrong),
  but a row that needs the classic sentence for a standard library name cannot count on the interpreter to print it: the fixture of
  `skipped` raises `ModuleNotFoundError("No module named '" + stdlib + "'")` by hand next to the real import, and its precondition
  requires that line (run `45973055196`, the first run of the row, was red for the 3.15 wording alone). A new fixture that triggers an
  interpreter-worded error and then judges the scan's reaction to it takes the same two steps, or the half that is meant to be skipped
  passes vacuously.
- **State**: `HP_RTM_INIT` (set on the first scan of a bootstrap run, which empties
  `~runtime_missing_modules.txt`), the file itself (one name per line, so each module is reported once per
  run even if the checkpoint run repeats it), and `HP_RTM_FOUND`. `:success` prints
  `:print_runtime_missing_reminder` before `:release_lock`, which also deletes the file.
- **Which file the advice names**: `:rtm_where` sets `HP_RTM_WHERE` from `DEP_SOURCE` for both advice lines
  (the second `[WARN]` line and the closing reminder): `requirements.txt` by default, `the dependencies in
  pyproject.toml` for `pyproject`, the PEP 723 header for `pep723`. Those two outrank `requirements.txt`
  for a conflict about one package (Item 89; before it they were copied over `requirements.txt` on every run, so
  the advice would have been lost, CodeRabbit PR #487), so the advice still names the file the run reported.
  A new place that tells the user to edit a dependency file must use the same variable.
- **The scan itself is diagnostic only**: it installs nothing, edits no file and runs nothing. The install
  is slice 2, described next, and starts from this scan's state (`HP_RTM_FOUND`, the names file).
- **NDJSON**: the bootstrapper writes `self.runtime.module_missing` to `HP_NDJSON` when it is defined;
  `tests/selfapps_runtime_modnotfound.ps1` (`self.runtime.modnotfound`, real lane) points it at a private
  file and reads it back.

### Consented install of a runtime-missing package (`:runtime_install_offer`, Item 65 slice 2)

**Touch the scan's state, `:smokerun_ndjson`, either interpreter verification branch, or the PyInstaller
accumulators, must understand this.** After the scan, `:smokerun_ndjson` (site `exe`) and both branches of
`:verify_no_exe_interpreter` (site `interpreter`) call `:runtime_install_offer`. It runs at most once per
bootstrap (`HP_RTI_OFFERED`, so a cascade tier does not ask again) and never for system Python, a missing
interpreter, or a Nuitka-built EXE (`HP_NUITKA_FALLBACK_USED`, whose rebuild flags would be wrong): those log
one `[INFO] Runtime install: not offered` line and write state `not_offered`.
- **Prompt**: the CI-safe consent-gate pattern. The prompt text is echoed unconditionally, then
  `HP_TEST_RTM_ANSWER` (Y or N) wins, then `HP_CI_LANE`/`HP_NONINTERACTIVE` resolve to no, then a
  `choice /T 30 /D N`. A timeout and a missing `choice.exe` mean no; `choice` ignores a bare Enter.
- **Module to package**: `~runtime_module_scan.py --packages` prints `module package` per line. The table
  (`_PIP`, one conda difference `_CONDA`) is a subset of `tools/parse_warn.py`'s `TRANSLATIONS`; a unit test
  fails when they disagree, except `cv2` (warnfix says the conda-forge name `opencv`, PyPI says
  `opencv-python`). Any other name is installed as is, which is why the prompt lists every package first.
  `:scan_runtime_missing_module` also runs `--packages` over the modules it found (to `~runtime_module_scan.pkg.txt`,
  deleted at its end), so the REQ-018.11 warning and the end reminder name the package when it differs (`cgi` ->
  `legacy-cgi`). The modules that Python 3.12 and 3.13 removed stand in three tables, here, in `parse_warn.py` and in
  `autopep_merge.py` (autopep723 lists the module name, and one name that PyPI does not have fails the whole install);
  `tests/test_old_python.py` holds them equal. Touch the table, touch all three payloads: `HP_PARSE_WARN` is within about 40 characters of the CMD
  8191-character line limit, so a longer `TRANSLATIONS` needs the table shortened elsewhere first.
- **Install** (`:rti_install_one`): `uv pip install --python`, `conda install --override-channels -c
  conda-forge`, or `python -m pip install`, the same dispatch the warnfix repair uses. Successes are written
  to `~runtime_install_ok.txt`; none succeeding stops with state `install_failed`. `--append` then adds each
  package to `requirements.txt` unless already declared (keeps CRLF/LF, creates the file if absent), for EVERY
  dependency source (Item 91; the `HP_RTI_EDITS` flag and the second prompt wording are gone). Before Item 89 a
  `pyproject.toml` or PEP 723 list was copied over `requirements.txt` on every run, so the append would have vanished and the
  offer edited nothing for those sources; since Item 89 the merge keeps a list's change since the last run, and the line
  lasts. The offer edits no other file: `pyproject.toml` is never rewritten and the header is only brought up to date by the
  usual write-back of a later run. Do not hand-edit TOML from batch or this helper (Item 79 is about TOML reading hygiene already).
  Rows `self.runtime.install.pyproject` / `.pep723` bootstrap the folder a second time (EXE folder deleted, answer N) and require
  the line to survive it.
- **Rebuild** (`:rti_rebuild`, site `exe` only): `--hidden-import=X --collect-submodules=X` for each installed
  module, appended to `HP_PYI_HIDDEN_IMPORTS`/`HP_PYI_HID_COLLECT`, and the command threads all five
  accumulators like every other rebuild in the lifecycle. A failure sets `HP_BOOTSTRAP_STATE=error`, clears
  `HP_FRESH_BUILD_OK` and stops (no cascade). The `.spec` and `build\` are cleaned unless the user had a spec.
  **The second flag is shown by behavior, with a control build (Item 124, README REQ-018.19)**: `self.runtime.install.submodules`
  (`tests/selfapps_runtime_install.ps1`, a fifth bootstrap with a program of its own) loads `pytz` and `pytz.reference` by names it joins
  at run time. The scan cannot see a missing submodule (it reports a TOP-LEVEL name that is not installed, so `self.runtime.install`
  says `verified` whether or not the EXE holds `pytz.reference`); the only evidence is the check run's own output (`~run.out.txt`), which
  must print `loaded pytz`, `loaded pytz.reference` and `submodule app done`, with no `No module named` on `~run.err.txt`. The row then
  builds a CONTROL by hand in the same environment, `.uv_env\Scripts\python.exe -m PyInstaller -y --onefile --clean --log-level WARN
  --hidden-import=pytz`, which is the rebuild's command line minus `--collect-submodules`: that EXE must load `pytz`, must NOT load
  `pytz.reference` and must report it missing. With PyInstaller 6.22.3 and pyinstaller-hooks-contrib 2026.10 it does (probed with real
  builds; `xlsxwriter`, the package of the older rows, has no submodule nothing imports, so it cannot show the second flag). **The
  control is the premise, not an extra**: when a later PyInstaller or contrib hook brings the submodule with the first flag alone,
  the row goes red with "already holds pytz.reference" and does not pass without the second flag; the fix is another package whose
  submodule nothing imports, not a relaxed row. `tests/test_submodule_row.py` pins the control's shape and that `:rti_add_hidden` holds
  exactly the two flags, so a third flag added to the rebuild says there that the control is no longer "the rebuild minus the second flag".
- **Verification run**: the existing verification subroutine runs again with `HP_RTI_VERIFYING=1` set. While
  it is set, `:runtime_install_offer` returns at once, `:smokerun_ndjson` returns before the elective
  checkpoint and optimized-build offers and before clearing `HP_EXE_EXIT`, and the interpreter branches skip
  the checkpoint. The outer call then continues to those elective offers once, against the final build.
  `~runtime_missing_modules.txt` is moved to `.prev` first so the nested scan reports afresh; the result is
  state `verified` (nothing named), `still_missing`, or `not_verified` (`HP_RTM_SCAN_RAN` never became set,
  for example a skipped run, in which case the old names are restored for the reminder).
- **NDJSON**: `self.runtime.install` with `details.state` (`declined`, `not_offered`, `install_failed`,
  `rebuild_failed`, `verified`, `still_missing`, `not_verified`), `site`, `provider`, `depSource`, `packages`;
  `pass` is always true because a state is a finding. The verdicts live in `tests/selfapps_runtime_install.ps1`
  (`self.runtime.install.accept`/`.decline`/`.pyproject`/`.submodules`, real lane).
- **Edge rows (Item 99, README REQ-018.14, .16, .20, .21, .22)**: `tests/selfapps_runtime_install_edges.ps1` (six
  `self.runtime.install.*` rows, `contract-uv` lane, gating) cuts `:runtime_install_offer` out of `run_setup.bat`, from its label
  to `:rti_install_one`, and runs it under cmd.exe with a driver that defines `:log`, `:rti_row`, `:emit_from_base64` (copies the
  real `tools/runtime_module_scan.py`) and replaces the one `choice` line with a recorded stub answering errorlevel 2. **Touch
  the labels `:runtime_install_offer` / `:rti_install_one`, add a `call` or a `goto` that leaves the cut, or make the block read a
  new variable, and the driver no longer runs it**: `tests/test_edge_rows.py` (`offer_problems`) says which, locally, and names
  the script to update (`ALLOWED_CALLS`, `YES_ONLY_CALLS` and the driver's cleared variables). The block must keep: the
  once-per-bootstrap guard as its first line, `HP_RTI_OFFERED` set before the question and where the offer is not made, one
  gate order (test answer, `HP_CI_LANE`, `HP_NONINTERACTIVE`, then the console), exactly one live `choice /C YN /T 30
  /D N` line, only providers uv, conda, venv and embed, and a single `Y` test as the way into `:rti_accepted`. Three real
  bootstraps follow it: a program that catches its own `ImportError` (names joined at run time, so no static scan installs them),
  answered yes through `HP_TEST_RTM_ANSWER`. `HP_TEST_FORCE_RTI_REBUILD_FAIL` (read only inside `:rti_rebuild`, named by the edge
  script and its unit test as `tests/test_flag_inventory.py` requires) hands PyInstaller an option it rejects, so the rebuild
  fails without breaking any other build; absence changes nothing (README REQ-019). The driver never runs the real `choice`
  (`tests/selfapps_choice_cancel.ps1`, Item 105, answers 0 and 255 as well), and the status of a bootstrap after a failed rebuild
  is recorded in the row's details, not asserted.
- **Payload margin**: `HP_RUNTIME_MODULE_SCAN` has 10 characters left under the 8191 limit. Item 82's
  last-error-line extraction does not fit; give it its own payload or shrink this one first.
- **Not covered**: a native DLL a newly installed conda package needs is not bundled (`:dll_bundle_recover`
  does not run again), and with a `pyproject.toml` or PEP 723 dependency source the package stays installed
  in the environment and in the rebuilt EXE, but a later source change that triggers a rebuild goes back to
  building without the `--hidden-import` flags until the user adds the package to that file.

## Last-chance offer (`:last_chance_offer`, Item 82 slices 1 and 2)

**Touch how a verification run's exit code is kept, the checkpoint's result, or the cascade flag, must
understand this offer.** After a fresh uv build whose verification run ended with a real non-zero exit, ONE
untimed prompt offers W (it worked), R (run it once more), C (try again with Miniconda) or N (it did not work, or not sure; the
default).
`:run_entry_smoke` calls it right after `:verify_no_exe_interpreter`, BEFORE `HP_FASTPATH_USED` is cleared a few
lines later. C only sets `HP_CASCADE_APPROVED`; the main line already reads that after `:run_entry_smoke`
returns, so `:provider_cascade` needed no change, and the conda tier's own run is judged by its own inputs.
- **Inputs, all captured where they would otherwise be lost**: `HP_LC_EXIT` and `HP_LC_SITE` (`exe` from the
  end of `:smokerun_ndjson`, just before it clears `HP_EXE_EXIT`; `interpreter` from the end of both branches of
  `:verify_no_exe_interpreter`), and `HP_LC_CKPT_RC` (the accepted checkpoint's interpreter exit, taken in
  `:run_postexec_checkpoint` before it restores the first run's `HP_SMOKE_RC`). `:run_entry_smoke` clears all three
  at the start of every attempt, and `:lc_cleanup` clears them after every call, so a cascade tier never judges its
  run by an earlier tier's numbers. A run that is skipped (`HP_SKIP_ENTRY_SMOKE`) never sets `HP_LC_EXIT`.
- **Not offered** (log line `Last chance: not offered (<reason>).` and a row, only after a failing run): exit 0
  leaves nothing at all, exit `-1` goes to the window question below instead of this prompt, and a real non-zero exit on the
  conda tier the cascade reached goes to the Miniconda question below. Reasons: `provider` (not uv, or `HP_CASCADE_TRIED_UV`), `cascade_approved`
  (the early prompt already approved), `runtime_install` (`HP_RTI_OFFERED`, Item 65 slice 2 already asked about this
  run), `checkpoint_ok` (the accepted checkpoint ran the interpreter and it exited 0: a packaging problem, not the
  environment).
- **Gate order** (same CI-safe pattern as the other consent gates): the prompt text is echoed first, then
  `HP_TEST_LASTCHANCE_ANSWER` (W, C or N, checked first so a test can answer even under `HP_CI_LANE`), then
  `HP_TEST_FORCE_INTERACTIVE_LASTCHANCE` (forces the real read), then `HP_CI_LANE`, `HP_NONINTERACTIVE`
  (state `automated`, no wait), else `set /p`, untimed on purpose (the decision). Anything but W or C is N.
- **The window question (slice 2, `:lc_window`)**: exit `-1` is the smoke runner's force-stop of a silent program,
  which is what a window app looks like, and also what a failed launch or a program that exits by itself with `-1`
  reads as. The question "Did it open and work? [y/N]" is asked only on the conda tier the cascade reached
  (`HP_ENV_MODE=conda`, `HP_CASCADE_TRIED_UV`, no `HP_CASCADE_APPROVED`) AND only when `HP_EXE_KILLED_SILENT` is set.
  That flag comes from one place: `~exe_smokerun.ps1` writes `~smokerun_killed.txt` inside its `Kill()` branch (the
  only code that knows it stopped a process), and `:run_exe_smokerun` clears the file before the launch, reads it
  after (flag set, file deleted) and the flag is reset per fresh build next to `HP_EXE_TIMEDOUT_SILENT`. Never derive
  it from `HP_EXE_EXIT=-1`. Only an explicit Y records `user_confirmed` (state `window_confirmed`); a bare Enter and
  anything else is `window_declined`; an automated run asks nothing (`window_automated`, test
  override `HP_TEST_WINDOWOK_ANSWER`, forced read `HP_TEST_FORCE_INTERACTIVE_WINDOWOK`). It never starts a cascade.
  The three lines the user reads (`*** Your program printed nothing, so the check stopped it after about 30 seconds. ***`, `*** A program
  with a window prints nothing in this console, so that alone does not mean it failed. ***`, `*** Did it open and work? [y/N] ***`) are
  judged by `Get-WindowQuestionProblems` in `tests/selfapps_lastchance.ps1` on the console of `self.lastchance.window_yes` (each exactly
  once, in that order, README REQ-018.30, Item 124); a reworded line changes the batch file, the judge and `tests/test_window_confirm.py` together.
  `HP_EXE_SMOKERUN` has 1093 characters of margin left (Item 87 trimmed its header comment while adding the launch guard).
- **The Miniconda question (Item 144, README REQ-018.49 to .52, `:lc_conda`)**: the cascade's conda tier ran the program and it
  ended with a real non-zero exit, and there is no later tier, so ask once "Did it work anyway? If yes, later setups start with
  Miniconda." The route is one line, after the `-1` test: `HP_ENV_MODE=conda`, `HP_CASCADE_TRIED_UV`, no `HP_CASCADE_APPROVED`, no
  `HP_PYSW_TO` (the question about another Python follows at the end, and one question is enough; `:python_switch_target` sets it
  with the hint, before this offer runs) and `HP_BOOTSTRAP_STATE=ok`. The state matters: `:provider_memory_write` records nothing after an error, so a run whose conda tier
  failed on its own (build error) is never asked, and "later setups start with Miniconda" stays true. Only an explicit Y records
  `user_confirmed` (state `conda_confirmed`): it sets `HP_PM_PASS`, clears `HP_EXE_VERIFY_FAILED` and `HP_NOEXE_VERIFY_FAILED` and
  sets `HP_LC_WORKED_EXIT`, so the run ends with the plain panel and the note of the exit code, as `W` does (decided
  2026-12-26). Anything else is `conda_declined` and changes nothing; an automated run asks
  nothing (`conda_automated`), with `HP_TEST_CONDAOK_ANSWER` and `HP_TEST_FORCE_INTERACTIVE_CONDAOK` for tests. The same gate
  order and key discard as the window question. Rows: `self.lastchance.conda_yes` / `.conda_enter` / `.cascade_again` (uv lane)
  and `self.typedkeys.conda` (contract-uv); `tests/test_conda_confirm.py` pins the block.
- **The error line** comes from `~last_error_line.py` (`HP_LAST_ERROR_LINE`, `tools/last_error_line.py`), run via
  `%HP_PY%` on `~run.err.txt`, and is shown with `type` and appended to `%LOG%` with `type`, never through `:log`
  or an unquoted echo: it can hold `< > & | % ^`. If the helper cannot be emitted (`HP_TEST_FORCE_EMIT_FAIL=
  HP_LAST_ERROR_LINE`) or finds nothing, the prompt just omits the line (`hasLine` false in the row).
- **`~run.err.txt` after a runtime install** holds the CHECK run's stderr, which is the one to show.
- **Tests read console text AFTER the offer's heading only**: `~exe_smokerun.ps1` live-tees the EXE's stderr to the
  console before the offer, so the same words appear earlier and prove nothing (`Test-AfterOffer` in
  `tests/selfapps_lastchance.ps1`).
- **NDJSON**: `self.lastchance.offer` (`state` `worked`/`cascade`/`neither`/`automated`/`not_offered`/`window_confirmed`/
  `window_declined`/`window_automated`/`conda_confirmed`/`conda_declined`/`conda_automated`, `reason`,
  `site`, `provider`, `exitCode`, `passType`, `hasLine`), written only when `HP_NDJSON` is defined; verdicts live in
  `tests/selfapps_lastchance.ps1` (`self.lastchance.*`, real lane gating, `timeout`/`cascade`/`cascade_again` on the
  uv lane, non-gating). Item 66 reads the pass type to decide what to remember (see "Provider memory" below).
- **The eight lines of the offer are pinned line for line (field feedback 2026-12-03 and 2026-12-25, README REQ-018.23, .25 and
  .39).** The lead line, the line that says W and N only change the closing summary, `[W]`, `[R]`, `[C]` with its two continuation
  lines and `[N]` say what each answer does and what it leaves unchanged. The `LC_*` constants in
  `tests/test_prompt_clarity.py` are the one copy that the judge
  (`Get-LastChanceChoiceProblems`), the batch-side checks and the demo doc's Scenario 45 are compared with.
  `self.lastchance.choices` (`tests/selfapps_lastchance.ps1`, real lane, gating) judges the consoles of the `worked` scenario
  (test answer W) and the `errline` scenario (an automated run, with an error line that holds shell characters): the eight lines
  appear exactly once, in order, directly one after the other. The explanation lines print before the answer is resolved, so the
  automated branch shows them too and no extra bootstrap is needed; the prompt line itself prints only where the real read is
  reached (the `enter` and `window_enter` scenarios, forced interactive), so no row judges the lines of the offer through it.
  The `[C]` continuation promises only what the batch does: `If it works there, later runs that set up the environment again start
  with Miniconda`. `If it works there` is the state-ok guard of `:provider_memory_write` on the conda tier (README REQ-009.26: an
  earlier uv error no longer counts) and `set up the environment again` is the fact that the cached-EXE fast path returns before `:provider_memory_read`, so a run that only reuses
  a still fresh EXE neither reads nor prints anything about the record (see "Provider memory" below). `LC_C_LATER` holds the line, and
  `provider_memory_dispatch_problems` in the same test holds the dispatch it relies on: the three uv-skip lines once each and in order,
  the one `call :provider_memory_read` before the memory test, the skip label that sets no `HP_UV_EXE` and jumps past the acquisition.
- **`W` ends this run without the warning and changes no later run; `R` runs the program once more and asks again (decided
  2026-12-17, README REQ-018.40 and REQ-018.41).** `W` logs `Last chance: you said it worked; keeping this build. Pass type:
  user_confirmed.`, sets `HP_LC_STATE` and `HP_LC_PASS` for the NDJSON row, clears `HP_EXE_VERIFY_FAILED` and
  `HP_NOEXE_VERIFY_FAILED` so `:print_postflight_briefing` and `:print_no_exe_briefing` take their plain branch, and sets
  `HP_LC_WORKED_EXIT`, which only those two plain branches read (the note of the exit code); it never sets `HP_PM_PASS`, so it
  writes no `~provider.state.json`. `R` (`:lc_rerun`) runs the program through `:run_failfast_probe lastchance` the way the
  accepted checkpoint does, restores `HP_SMOKE_RC` and `HP_PROBE_EXCEEDED` so the first run stays the outcome, writes its output to
  `~lastchance_run.out.txt`/`.err.txt`, and goes back to `:lc_ask`; `HP_LC_ASK` counts the questions so the test answer
  `HP_TEST_LASTCHANCE_ANSWER` gives one letter per question. The console read first discards pending keys (REQ-018.42). `N`, a
  bare Enter or any other answer logs `Last chance: neither; keeping this build.` and keeps the caveat panel. Only `C` changes a later run (`HP_CASCADE_APPROVED`, then the cascade to Miniconda;
  a pass there in a run whose state is still `ok` is what the provider memory records). `tests/test_prompt_clarity.py` holds those claims against the batch file
  (W only logs and clears the warning, N only logs, R decides nothing, only C approves the cascade, only a pass under Miniconda
  gives `HP_PM_PASS` a value), so a change that makes `W` remember something (a record file, a rule for the next run) turns it red
  until `LC_W` and `LC_N`, README REQ-018.23 and REQ-018.40 and the demo doc change together.
- **The `[HINT][RUNTIME_MISMATCH]` note after a failed EXE run is two lines (`:hint_packaging`, README REQ-007.9)**: an EXE and the
  interpreter often behave differently, so the failure does not by itself mean a problem with the bootstrapper or with the
  program, and the usual causes (a data file or module the EXE does not contain, a dependency problem in the environment). It
  claims no cause for this run ("often" and "common"), because the offer that can follow suggests the environment (Item 82 had
  already removed an earlier "not your environment or dependencies"); the line before this change, `Standalone EXE behavior
  differs from the Python runtime (possible PyInstaller packaging issue ...)`, read as a diagnosis of one program and did not say
  that the difference is normal. `self.hint.runtime_mismatch`
  (`tests/selfapps_hint_norerun.ps1`, real and conda-full lanes, gating) requires exactly those two lines in the console and in
  the setup log.

## Launch failures (`~launch_failed.txt`, Item 87): two helpers, one marker, one reporter

**Touch `~exe_smokerun.ps1` (`HP_EXE_SMOKERUN`), `~failfast_probe.ps1` (`HP_FAILFAST_PROBE`), `:run_exe_smokerun`,
`:run_failfast_probe` or `:verify_no_exe_interpreter`, must understand this.** A file named `dist\<env>.exe` that Windows cannot start (a text file, a zero-byte file, a cut-off copy: an
interrupted build, an antivirus stub) makes `Process.Start()` throw. The old helpers did not catch it, the process
object had no process, `-not $p.HasExited` errored and read as true, and the poll loop never ended. Both helpers now
wrap `Start()` in `try/catch` (a third one, `~exe_hint_rerun.ps1`, did too until Item 96 removed it, see the next section).
Contract (`tests/test_unlaunchable_exe.py` drives each helper through real `pwsh` under a 25-second hard timeout, with a
text, empty, cut-off and missing file):
- The helper writes `~launch_failed.txt` (the inner exception message, printable ASCII only, one line, cut at 200
  characters), prints `[WARN] The program could not be started, so it was not run.`, writes empty output files and the
  result its caller already treats as a failed run (`-1` for the smoke runner, `0|-1` for the probe: not exceeded, exit
  -1, which `:try_fast_exe` discards and rebuilds on), and returns exit code 0. It never writes
  `~smokerun_killed.txt`: a failed launch is not a stop (Item 82 slice 2).
- **The marker holds arbitrary .NET text**, so the batch shows and logs it only with `type` in `:report_launch_failure`
  (`type "~launch_failed.txt"` to the console and `type ... >> "%LOG%"`), never through `:log`, and deletes it.
- `:run_exe_smokerun` deletes the old marker before the launch, sets `HP_EXE_LAUNCH_FAILED` when the file exists after
  it, and tests that flag BEFORE the exit-code judgement (`goto :smokerun_launch_failed`). That branch is neither a pass
  nor a timeout: it logs one `[WARN]`, calls the reporter, deletes the stub (`del /f /q`), sets `HP_EXE_UNUSABLE` and
  `HP_EXE_VERIFY_FAILED`, clears `HP_FRESH_BUILD_OK` (no source hash may vouch for an EXE that never ran) and returns,
  skipping the elective offers, which all need an EXE that ran.
- `:verify_no_exe_interpreter` runs the program through the interpreter when `dist\<env>.exe` is gone OR
  `HP_EXE_UNUSABLE` is set (the delete can fail when another program holds the file; then the post-flight caveat is the
  honest panel). `HP_EXE_UNUSABLE` is reset per fresh build next to `HP_EXE_TIMEDOUT_SILENT`.
- `:run_failfast_probe` deletes the marker before the helper and calls `:report_launch_failure` after it, so the
  cached-EXE path, the no-EXE interpreter path and the post-execution checkpoint all print the reason. The cached-EXE
  caller needs no change: `0|-1` is already "ran and failed fast".
- Test hook `HP_TEST_CORRUPT_BUILT_EXE=1` (inside `:run_exe_smokerun`, before the launch) turns the freshly built EXE into
  a text file; absence changes nothing (README REQ-019). It is the only way a bootstrapper run reaches the smoke runner
  with a stub, because the stale-EXE paths now delete the EXE first (Item 71).
- Rows: `self.unlaunchable.smoke_stub` and `self.unlaunchable.fastpath_stub` (`tests/selfapps_unlaunchable_exe.ps1`, real
  lane, gating, 15-minute watchdog per run so a regression is a red row and not a held job). Payload margins after the
  trim: `HP_EXE_SMOKERUN` 1093, `HP_FAILFAST_PROBE` 1635.

## The failure hints read text a run already printed, they never start the program (Item 96)

**Touch `:exe_smokerun_hints`, the hand-over in `:hidden_import_recover_done`, the pre-launch clear in `:run_exe_smokerun`
or `tests/selfapps_hint_norerun.ps1`, must understand this.** `:exe_smokerun_hints` used to start `dist\<env>.exe` once more
through `~exe_hint_rerun.ps1` (killed after ten seconds) only to read its error text. That start went beyond the single
automatic run (README REQ-018.1) and the consent rule for any further run (REQ-018.2): no line announced it and nobody had
agreed. The helper and its payload `HP_EXE_HINT_RERUN` are gone; the hints match against `~exe_out.txt` in the app root,
which is filled from text that a run already printed:
- **After a repair rebuild, the repair loop's last output.** `:hidden_import_recover_done` moves `dist\~exe_out.txt` to the
  app root only when this call rebuilt the EXE (`HP_HIDDEN_ITER` at least 1) and the rebuilt EXE still failed (`HP_EXE_EXIT`
  not 0 and not -1). It is the newest evidence, so the hint describes the repaired EXE's failure and does not repeat the
  hidden-import hint for a module the repair already added.
- **Otherwise the verification run's own capture.** With no hand-over, `:exe_smokerun_hints` builds `~exe_out.txt` from
  `~run.out.txt` and `~run.err.txt`. The loop's entry run is deliberately NOT used when nothing was rebuilt. It used to run
  from `dist\` (Item 38), where a program that reads a file relative to its working directory was blamed for a file that
  exists at the app root; Item 101 moved the loop's starts to the app root, so that reason is gone. What keeps the
  verification run's capture as the evidence was that the loop's start passed no program arguments, so a program that needs
  them could fail there for another reason; Item 129 removed that reason too (the loop's starts carry `HP_APP_ARGS`, see
  "Argv passthrough"). The evidence rule itself is unchanged: switching it is a behavior change of its own and no row asks for it.
- **Stale files**: `:run_exe_smokerun` deletes an older `~exe_out.txt` before the launch and `:hidden_import_recover_done`
  deletes it before deciding, because the subroutine can run twice per build.
- **Known limit**: the second `:hidden_import_recover` call (after a DLL repair) starts its iteration count at 0, so when only
  that call ends in a failure, the hint is explained from the verification run's capture, not from the DLL-repaired EXE.
- **The accounting rule the rows hold**: every start of the program is announced or follows a rebuild,
  `starts <= announced + rebuilds`, where `announced` counts the "Verifying the built standalone EXE" lines and `rebuilds` the
  "[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=" lines. A new place that starts the program must announce itself with
  that line (`:warn_user_code_launch`) or be counted as an unannounced start. Rows: `self.launch.count.failed_run`,
  `self.launch.count.repaired_run`, `self.hint.datafile.capture`, `self.hint.final_failure` (`tests/selfapps_hint_norerun.ps1`,
  real and conda-full lanes, gating); `tests/test_hint_norerun.py` pins the batch side.

## The hint about another Python (`:old_python_hint`, `:syntax_age`, `:uv_env_other_python`, README REQ-018.53, REQ-021.15, REQ-004.13)

**Touch the table of `tools/old_python.py`, the reuse of an environment, or a place that captures a run's stderr, must understand these.**
- `:old_python_hint <stderr-file>` runs at `:hint_check_mod` (a failed EXE run; a hit skips the general advice) and at the top of
  `:scan_runtime_missing_module` (every run). It prints once per bootstrap (`HP_OLDPY_SHOWN`); `HP_OLDPY_FOUND` follows the newest run and
  makes `:success` repeat `~old_python_hint.txt`, so a provider cascade that then works ends without the hint.
- **The advice is "change runtime.txt and run again", so an environment must not be reused with another minor version.** uv:
  `:uv_env_other_python`, before the reuse check. conda: `_other_python` in `tools/env_state.py`, which reads the version from
  `conda-meta`. Both delete `~environment.lock.txt`, or the dependency check would skip the install into the new environment.
- `_NO_PACKAGE` in `tools/runtime_module_scan.py` keeps names out of the missing-package advice that only `old_python.py`
  can explain; a name there without an entry in `old_python.py` would go silent (`tests/test_old_python.py`).
- `HP_OLD_PYTHON` has 7 characters left under the 8191 limit: a new entry needs an old one shortened.
- `pin()` stands in `tools/syntax_age.py` too, because each payload is one file; a test holds the two equal.
- **The question about it (`:python_switch_target`, `:python_switch_gate`, `tools/python_switch.py`, README REQ-018.59 to .65).** The version
  is read from the printed `pin()` line, so rewording that line needs the pattern in `python_switch.py` changed too (a test runs both).
  `HP_PYSW_TO` is set with the hint, because `:last_chance_offer` leaves out its question about Miniconda when this one follows. The gate runs at the
  very end, after `:write_fast_hash`, `:dep_merge_snapshot` and `:release_lock`: those record the run that ends, and the new start needs the lock.
- **Answer A starts the file again without `call`, after `endlocal`, on one line at top level** (`:python_switch_again`). In a subroutine
  `endlocal` would not drop the `HP_*` values of the run. What the new start must know is in `~python_switch.txt` (the versions used so
  far), read and deleted after `:acquire_lock`; a variable set after `endlocal` would stay in the user's window for good.
- **A package with no build for this Python (`:no_build_hint`, `tools/no_build.py`, README REQ-018.80 to .83).** Reads `~uv_install.txt`
  (written by the uv install, also read by `:uv_pip_tar_retry`), so a change of that file's name or of uv's words `Failed to build` and
  `only found wheels for` silences it (`tests/test_no_build.py` holds the texts of uv 0.11 and 0.14). It loads `~old_python.py` for `uses()` and
  `pin()`, writes `~old_python_hint.txt` and sets `HP_OLDPY_FOUND`, so the question follows as for that hint. `HP_NO_BUILD` makes
  `:scan_runtime_missing_module` return early, which leaves out the advice and the install offer: this scan adds no finding, one from an
  earlier run stays. Not in the check run after an install (`HP_RTI_VERIFYING`), because `:rti_verify` reads the result of that scan.
- **A failed EXE run is read twice**, by `:exe_smokerun_hints` (all output) and by `:scan_runtime_missing_module` (error output only).
  `HP_OLDPY_THIS_RUN` keeps a hint of the first look, and with it the question, from being cleared by the second; the scan takes it back.
- uv's exit code counts: 1 is "nothing fits", 2 is "could not find out", and then nothing is said. `LATER` in `tools/no_build.py` holds the modules
  Python got after 3.13, because `HP_OLD_PYTHON` is full: add those of a new Python there.
  `:no_build_cascade` runs the same check before the question about the next provider and clears `HP_CASCADE_CANDIDATE`.
- `:syntax_age_early` runs `~syntax_age.py` before anything is installed; `:preflight_compile` runs it again for the verdicts
  it passes on, and for every provider after a cascade.

## The `--hidden-import` repair loop asks before it starts the program again (`:hidden_import_consent`, Item 97)

**Touch `:hidden_import_recover`'s first lines, `:hidden_import_consent`, `HP_HIC_ANSWER`, `HP_TEST_REPAIR_ANSWER`, or any script
that makes the repair loop run, must understand this.** After a failed EXE check run the loop starts `dist\<env>.exe` once after
each repair rebuild (up to three rebuilds in a call, and `:run_exe_smokerun` can call the loop a second time after a DLL repair,
which starts once more to read the error of the rebuilt EXE), so up to three more starts, up to seven with the second call. Before
Item 97 follow-up (a) the first call also started the program once only to read its error (up to eight). README REQ-018.1 allows
one automatic start and REQ-018.2 any other only with the user's explicit consent in a prompt that names the risk. The loop
therefore asks ONE question before its first extra start (maintainer decision 2026-10-31, "first pass"):
- **Where**: `call :hidden_import_consent` followed by `if not defined HP_HIC_ALLOWED exit /b 0`, directly after the Nuitka
  skip (a Nuitka EXE never reaches the question) and before the first start. The block itself sits between
  `:warn_user_code_launch` and `:run_exe_smokerun`, NOT inside the span `tests/harness.ps1` reads between
  `:hidden_import_recover` and `:warn_user_code_launch`, which its static checks match by regular expression.
- **Gate order**: `HP_PVW_KNOWN_IDEMPOTENT` (the user's own word that the program is safe to run more than once, README
  REQ-005.13; allowed, nothing asked), then an answer already given in this bootstrap (`HP_HIC_ANSWER`, Y or N, kept for the
  second call of the loop and for cascade re-entry), then the heading and the risk sentence ("say no if running it twice could
  cause harm"), then `HP_TEST_REPAIR_ANSWER` (Y or N, wins over the signals like every elective offer's test answer), then
  `HP_CI_LANE`/`HP_NONINTERACTIVE` (declined without waiting, README REQ-018.9), else `choice /T 30 /D N`. Only an
  exact Y goes on; Ctrl+C (errorlevel 0), a `choice` that cannot read (255) and a missing `choice.exe` are all a no.
- **Verdict**: `HP_HIC_ALLOWED` (per call, set on exactly three lines, `:hic_accepted`, `:hic_idempotent` and
  `:hic_remembered`); `HP_HIC_ANSWER` is cleared ONCE near the top of the file next to `HP_VISA_DECISION`, never inside the
  block, because a cascade re-entry runs the block again and an inherited value would be taken as the user's answer. A no
  returns before anything starts or is rebuilt, so the failed check run stays the invocation's only start and the usual hint
  for adding the package by hand (Item 96: read from the text the check run already printed) is what the user sees.
- **Scripts that make the repair run answer yes**: `selfapps_hidden_import.ps1`, `selfapps_hidden_import_exhaust.ps1`,
  `selfapps_exedyn_fail.ps1`, `selfapps_layered_e2e.ps1` and the `repaired` scenario of `selfapps_hint_norerun.ps1` set
  `HP_TEST_REPAIR_ANSWER=Y` around the bootstrap call and restore it in `finally`. A new scenario that needs the repair must do
  the same, or its bootstrap declines (every CI lane is non-interactive) and the scenario reads the declined run as the result.
  The question and the declined path are rows of `tests/selfapps_repair_consent.ps1`.
- **Rows** (real lane, gating): `self.repair.gate.nonint|cilane|control|answers|idempotent|once` run the real block cut
  out of `run_setup.bat` under cmd.exe with closed standard input (the technique of `selfapps_conda_transient.ps1`; the cut
  needs `:hidden_import_consent` and `:run_exe_smokerun` to exist once, in that order, and the block to reach only `:log` and
  the variables the driver defines), and `self.repair.consent.declined|accepted` bootstrap a failing program twice with a start
  ledger (declined: exactly one start, no rebuild; accepted: the consent line comes before the loop's announcement).
  `tests/test_repair_consent.py` pins the block, the call site and the wiring; `tests/test_rerun_prompts.py` holds the
  question to the risk-sentence rule of the other prompts.
- **The pre-read (Item 97 follow-up (a)): the first call learns the error from the files the check run left, so it needs no
  start to ask or to find the package.** `:hidden_import_recover` joins `~run.out.txt` and `~run.err.txt` (ASCII, written by
  `tools/exe_smokerun.ps1` at the app root) into `dist\~exe_out.txt`, runs the loop's own scanner (`~hidden_import_scan.py`, strict:
  `ModuleNotFoundError` and installed in the build interpreter; no tried list yet) over it and deletes the evidence file. No
  output file, or an error that names no installed package: one `[INFO] Repair loop: the error of the check run names no
  installed package, so your program is not started again and the EXE is not rebuilt.` line and `exit /b 0` BEFORE the question, any
  start or any rebuild, so a failure that cannot be repaired never asks. A package: `HP_NEXT_HIDDEN` holds it, the question is
  asked, and a yes jumps to `:hidden_import_found` (the rebuild step, which also serves the loop's own scan), so the invocation's
  starts are the check run plus one to check each rebuild (`starts = 1 + rebuilds`; rows `self.repair.noread.plain` and
  `.starts`). Rules a change must keep (`tests/test_repair_preread.py` pins each, with mutation cases):
  - **The second call must not read.** After a DLL repair the EXE was rebuilt, so `~run.err.txt` describes an EXE that no longer
    exists. The caller sets `HP_HID_REREAD=1` around that one call (set, call, clear, all three live lines, nothing else sets
    it) and the block's second line, `if defined HP_HID_REREAD goto :hidden_import_ask`, keeps the old shape there: ask, then
    start once to read the current error.
  - **`HP_DLL_REPAIRED` is cleared on the line before the second-pass gate.** The pass in `:run_entry_smoke` before this
    verification run can set it, and when no rebuild happened above the gate the old value stood for a repair this call never
    made, so the second call ran and started the program for nothing (found while building the pre-read).
  - **The announcement of the throwaway check moved into the loop** (`if not defined HP_HID_WARNED call :warn_user_code_launch
    hidden_import`, then `set "HP_HID_WARNED=1"`): the first start of a call is no longer at the top, a call that holds a package
    from the pre-read rebuilds first, and the announcement must stand right in front of a start, once per call
    (`self.launch.count.*` counts `starts <= announced + rebuilds`). `HP_HID_WARNED` is cleared before the loop and at the end
    of the call.
  - **The question's heading says what the user agrees to now** (up to three more starts, seven with a library file), and
    keeps the word `again` and the risk sentence within six lines so `tests/test_rerun_prompts.py` still counts it.
  - Not read on purpose: output of the program's later runs. The pre-read is only ever the check run's own text, the one run the
    README allows without consent.
- **Shelved** (`docs/agent-cold-storage.md`, "Item 97 extras"): "do not ask again for N runs", the known-idempotent skip on the other
  four offers, and the maintainer's up-front consent question.
- **The cap on each of the loop's runs (Item 106, README REQ-018.7)**: the loop's start line (`:hidden_import_loop`, the inline
  PowerShell after `set "HP_HIR_EXE=..."`) starts both pipe reads, waits 30 seconds, ends the process TREE with `taskkill /F /T /PID`
  (started from `%SystemRoot%\System32`, waited for at most 5 seconds; `$p.Kill()` stays as the fallback when taskkill cannot be
  started), reads each pipe for at most 5 seconds and prints the exit code, or -1 for a run that did not finish, as its LAST line
  (`for /f` keeps the last line it reads). A run that did not finish ends the loop with the TIMED OUT status line. A PyInstaller
  onefile EXE is two processes, the bootloader that is started and the program it starts. The first version of the line called
  `Kill()` and then read both pipes without a limit: `Kill()` ends the bootloader only, the program kept the output pipes open, and
  the read waited until the program ended by itself (`self.repair.cap` on its first run, run `43532440009`: all 100 printed lines,
  100.1 s on the program's own clock, the loop's -1 and the TIMED OUT line only after that). The PowerShell text lives inside one
  `-Command "..."` of a `for /f` line, so it holds no `"`, `%`, `^`, `!`, `<`, `>` or `&` (a unit test names the character). The same
  Kill-only shape was in `:offer_optimized_build`'s verification line too; Item 110 slice (a) gave that line the same text (see the next
  paragraph). `tools/exe_smokerun.ps1` had the same shape and now stops the tree too
  (PR #577, see "The stop is a tree stop").
  `tests/selfapps_repair_cap.ps1` (`self.repair.cap`,
  contract-uv lane, gating) measures the program's own clock through a ledger at an absolute path (its first line to its last must span
  10 to 45 seconds and it must never reach `done`) and lists the processes still running from `dist` after the bootstrap returns;
  `tests/test_repair_cap.py` pins the line's pieces and their order (reads started before the wait, `WaitForExit(30000)`, the
  taskkill call with `/F /T /PID` and its 5 second wait, the fallback `Kill()`, both reads bounded, the result last, the default -1 before
  the test for 0), and on a POSIX host with pwsh runs the line's own text against stand-in programs with the waits shortened (a program
  whose child holds the pipes, one that only starts, one that exits by itself, a stand-in taskkill that records its arguments, and the
  first version of the line as the control that must show the defect). Any change to that one line is a change to the shall's only code.
- **The optimized build's verification run has the same line (Item 110 slice (a), README REQ-018.36 says "for how long at most").**
  `:offer_optimized_build` starts the new Nuitka onefile EXE (`%HP_OPTBUILD_EXE%`, absolute path, working folder the program folder) for
  up to 30 seconds. Its inline line had the repair loop's first version: `$p.Kill()` after `WaitForExit(30000)` and then `$so.Result|Out-Null`
  and `$se.Result|Out-Null`, unbounded, so a program that keeps printing was waited for until it ended by itself while the log had
  promised 30 seconds. It now carries the repair line's stop text exactly (`taskkill /F /T /PID`, waited for at most 5 seconds, `Kill()` as
  the fallback, both reads `Wait(5000)`) and still prints the exit code, or -1, last. **The two lines share one stop text, so a change to the
  stop is a change to both and to both unit tests**: `tests/test_repair_cap.py` selects the repair line with `in_the_repair_line` in its
  mutation cases because several anchors now occur twice, and `tests/test_optbuild_cap.py` pins the optimized build's line (the block is cut
  by `set "HP_OPTBUILD_VERIFY_EXIT=-1"` and `if not "%HP_OPTBUILD_VERIFY_EXIT%"=="0" (`, both once) and runs the same PowerShell text through
  pwsh against stand-in bootloaders with the first version as the control. `tests/selfapps_optbuild_cap.ps1` (`self.optbuild.cap`,
  contract-uv lane, gating) does not build with Nuitka (minutes, and the build itself is not the claim): it cuts that real block out of
  `run_setup.bat`, wraps it in a driver run under cmd.exe with closed standard input, and lets `%HP_OPTBUILD_EXE%` be a stand-in
  `dist\optcap_stand_in.cmd` that starts a holder program (the process-tree shape of a onefile EXE: the thing you start waits for the
  program below it, and the program below it holds the pipes). Scenario `cap` (the holder prints a flushed line a second for 100 seconds)
  reads a ledger at an absolute path (its first line to its last must span 15 to 50 seconds and it must never reach `done`), the driver's
  own clock and the exit code (-1), and requires that nothing of the holder runs from `dist` after the driver returns (read through CIM
  before a leftover is stopped). Scenario `exit` (a program that ends by itself) must give 0 with `done` and no kill, so the cap cannot pass
  by killing everything. The judging function `Get-OptCapProblems` takes plain values and is run through real `pwsh` in strict mode.
  **Where the contract stops (CodeRabbit, PR #539):** a program that ends by itself inside the 30 seconds is judged by its own exit code and
  nothing is ended. `taskkill /T` needs the started process alive to find what is below it, and a process the program left running on purpose
  (a launcher that starts the real program and exits) is not the bootstrapper's to end, so README REQ-018.36 is worded for the run that does
  not finish and the line does not look for survivors after a natural exit. The two `Wait(5000)` reads still bound the line then, so a
  survivor holding the pipes costs at most ten seconds and not the survivor's lifetime (`test_a_program_that_ends_by_itself_and_leaves_a_pipe_holder_running_gives_its_exit_code_and_ends_nothing`,
  which the first version of the line fails at 10.5 seconds). The `exit` scenario of `self.optbuild.cap` stays a program with nothing left running.

### Cascade signal reliability

`HP_CASCADE_CANDIDATE` requires BOTH: (A) PyInstaller's warn file still lists an unresolved import
after a repair-install-and-rebuild, and (B) at least one specific repair install command in that
same round returned nonzero. Requiring both together (not "any repair failure") is what makes a
genuine candidate uncommon. Neither signal is based on actually running the `.exe`. Investigated
whether the uv->conda hop specifically deserves a different default (conda-forge is a genuinely
different index with pre-built native-extension binaries pip on Windows often can't produce;
later hops -- embed/venv/system -- all still resolve via plain PyPI pip, so they mainly help only
for environment-specific root causes, not genuine package unavailability). **Outcome: kept
`:cascade_consent_gate` exactly as shipped** -- no code change (see
`docs/agent-closed-backlog.md`'s Known Findings for the full reasoning trace).

## Provider memory (`~provider.state.json`) and the `PVW_PROVIDER` switch (Item 66)

**Touch the uv acquisition block, `:success`, the last-chance offer's exit handling, the three `runtime.txt`
write-back sites, or `:handle_conda_failure`, must understand this.** Decided 2026-10-17 (Q11, option A). Two
features share one effect, "conda goes first and uv is not even acquired", and are placed in run order:
- **Switch validation** (`:pvw_provider_bad`/`:pvw_provider_done`) sits right after the `Python file count` log line:
  after the lock (so `:die` can release it), after `PYCOUNT` exists (so the status file is valid JSON), and BEFORE the
  cached-EXE fast path (so a bad value stops the run even when a cached EXE would have been reused; a good value is
  then ignored by the fast path, README must say so like REQ-026 does for `%1`). The value is compared with
  `set PVW_PROVIDER| findstr /x /l /c:"PVW_PROVIDER=conda"` (no space before the pipe, see lessons-learned), so cmd never parses it (quotes, `&`, `%` are harmless),
  only the exact lowercase `conda` passes, and **no line may ever expand `%PVW_PROVIDER%`** (a unit test forbids it).
  A good value sets `HP_PVW_PROVIDER_CONDA=1` and `HP_FORCE_CONDA_ONLY=1`, i.e. it reuses conda-only mode (no
  fallbacks, `:cascade_from_conda` stops, `:handle_conda_failure` returns without `HP_ENV_READY`, so the caller stops).
  It is set AFTER the CI flag's own log line so a user is not told about a "flag"; if CI already set
  `HP_FORCE_CONDA_ONLY` the switch only logs its `[DEBUG]` override line and leaves `HP_PVW_PROVIDER_CONDA` unset.
- **Memory read** (`:provider_memory_read`, one call, after the fast path and before the uv block) sets
  `HP_PM_START_CONDA=1` when `~provider.state.json` names conda and Miniconda is installed (the two `conda.bat`
  spots under `%PUBLIC%\Documents\Miniconda3`, or `PVW_CONDA_EXE`; the path is rebuilt here because the main flow
  derives it after the uv block). No interpreter exists yet, so the file is text: written with `echo`, found with
  `findstr /r /c:"provider.:.conda"` (a dot for each quote). Not read under the switch or CI conda-only mode. An
  unreadable file is ignored with a warning and KEPT; a file naming conda with no Miniconda is deleted in
  `:pm_conda_gone`, **the only place memory is cleared** (Q11: input edits and failed runs never clear it).
- **uv skips** (`:uv_skip_pvw_provider`, `:uv_skip_provider_memory`) are tested BEFORE the `PVW_UV_EXE` branch, or a
  `PVW_UV_EXE` override would bring uv back. With `HP_UV_EXE` empty the rest of the flow is the existing conda path;
  `.uv_env` is never reused (that reuse lives inside the `HP_UV_EXE` block).
- **Stale exact pin** (`:runtime_txt_writeback_release`, called when conda goes first, before `HP_RUNTIME_TXT_PREEXIST`
  is computed): each of the three write-back sites also writes `~runtime_writeback.txt` with the same `echo %PYVER%`.
  If `runtime.txt` is still byte-identical to it, nobody edited it, so it holds a provider's exact patch that conda may
  not have; both files are deleted and conda's own write-back writes a version it has. A user's `runtime.txt` never
  matches and is kept. A new `runtime.txt` write site must write the record too (a unit test counts the three).
- **Write** (`:provider_memory_write`, from `:success` before `:release_lock`) needs `HP_PM_PASS`, `HP_ENV_MODE=conda`,
  `HP_CASCADE_TRIED_UV` (conda was reached after uv was tried; a conda-first run never rewrites the file), state ok, and
  neither the switch nor CI conda-only mode. `HP_PM_PASS` is `exe_ok`/`interpreter_ok` from
  `:provider_memory_note_pass` (called by `:last_chance_offer` for a fresh exit 0, never the fast path) or
  `user_confirmed` from `:lc_window_yes` or `:lc_conda_yes`; it is reset next to `HP_LC_EXIT` at the start of every attempt and is NOT
  cleared by `:lc_cleanup` (it must live until `:success`). A plain uv pass, a failed run and a declined run write nothing.
  A write that fails is caught by `|| goto :pm_write_failed` on the write line itself, never by `if errorlevel` (Item 148).
  `self.provider.writefail` cuts the block from `:provider_memory_write` to `:runtime_txt_writeback_release`, so the new
  label stays inside that span and the block may reach only `:log` and the variables the row's driver sets.
- **Visible by design**: every run that starts from the file logs `Provider memory: starting with conda ... delete
  ~provider.state.json`, the write logs the same reset hint, and the failed forced solve logs `PVW_PROVIDER=conda is set,
  so no other provider was tried` (README REQ-009 should say a forced failure never cascades).
- **Known limits**: a memory-start run whose conda step fails follows the existing conda-failure chain (embed, venv,
  system), uv is not retried; the file is per program folder; nothing remembers `embed`/`venv`/`system`.
- **An earlier uv error no longer blocks the write (README REQ-009.9 and REQ-009.26, former field-feedback open question 2 answered B on
  2026-12-17; first found by CodeRabbit on PR #552).** `HP_BOOTSTRAP_STATE` is set to `ok` once near the top of the file and
  `:warn_build_incomplete` sets `error` when both the PyInstaller build and the Nuitka fallback failed under uv; the last-chance
  answer `C` can still follow. `:cascade_from_uv`, once Miniconda is there, carries a non-`ok` state aside in
  `HP_PM_CARRIED_STATE` (cleared next to the first `set "HP_BOOTSTRAP_STATE=ok"`), sets the state back to `ok` and clears
  `HP_PM_PASS`, so the conda tier is judged by its own result and a pass the uv attempt noted can never count for conda (a failed
  conda create sets the mode to conda first). `:after_cascade_decision` calls `:pm_carried_resolve` before the status write: state
  `ok`, `HP_PM_PASS` set and mode `conda` keep `ok` and log `This run had an error under uv, and your program works under
  Miniconda, so the run ends as a success`; anything else (a conda error, no verified pass, a cascade that went past conda) puts the
  carried state back. `:provider_memory_write` keeps its own state guard, so an error on the conda tier itself still records
  nothing. Side effect, by design: a recovered run is `ok` at `:dep_merge_snapshot` too, so it records the dependency lists like
  any other run that ended ok. The `[C]` continuation is now `If it works there, later runs that set up the environment again
  start with Miniconda`. The two build-failure hooks accept the value `uv` (`HP_TEST_FORCE_PYINSTALLER_FAIL=uv`,
  `HP_TEST_FORCE_NUITKA_FAIL=uv`): `:cascade_from_uv` clears them, so `self.provider.remember_after_error` fails both builds under
  uv and builds normally under conda.
- Rows: `tests/selfapps_provider_memory.ps1` (`self.provider.*`; `unset`, `invalid`, `miniconda_gone`, `unreadable`,
  `fastpath` gate on `real`; `forced`, `remember`, `forced_stop`, `remember_after_error` are uv-lane, non-gating because they download Miniconda,
  one into a fresh `PUBLIC`), `self.lastchance.window_*` (what is remembered after the window question), and
  `tests/test_provider_memory.py` (order and shape of the pieces).

---

## A file named like a module of Python: the option belongs to setup's tools, never to the program (`:std_names_check`, REQ-007.22)

**Touch a `"%HP_PY%" ... -m pip|pipreqs|PyInstaller|nuitka` line, `:std_names_check`, `:pfb_std_names` or `tools/std_names.py`, must understand the others.**
- A new `-m` line needs `%HP_STD_SAFE%`, or `%HP_STD_BUILD%` when the tool puts files into the EXE (`tests/test_std_names.py` holds every line to it).
- `PYTHONSAFEPATH=1` for the whole run was tried first (PR 612) and is wrong twice: a program with its own `calendar.py` got an EXE with
  Python's `calendar`, and every program started after it with the interpreter would lose its own other files. Python before 3.11 also
  ignores it, where `-I` works.
- PyInstaller looks in its own `sys.path` before the program's folder, so with the option a name of the standard library is always
  Python's. That is why `HP_STD_BUILD` stays empty when the finder says `OWN`, and why the finder says `HIDE` only when the
  program could not have worked with the user's file.
- PyInstaller runs its hooks in a second Python and hands it the program's folder in `PYTHONPATH` (`PyInstaller/isolated/_parent.py`),
  which no option of the first one stops. Of 48 module names tried on Linux with a file that ends Python, 31 stopped the build before,
  12 still did with `-P` alone (`re`, `enum`, `collections`, `types` and the like), none does with `HP_STD_PYI`, which replaces
  `_subprocess_env`. That is a private name of PyInstaller: when it goes, the code changes nothing and those 12 stop the build again.
- Setup's helpers (`~*.py`) lie in the program's folder and get a plain `-I`. Four of them count the program's own files as present
  through `sys.path[0]` (`~runtime_module_scan.py`, `~parse_warn.py`, `~collect_submodules.py`, `~hidden_import_scan.py`) and get
  `%HP_STD_LOOK%`: code that imports the modules they use, then adds the folder, then runs the helper. A helper that imports a further
  module of Python at its top needs that name in `HP_STD_LOOK` too. What a user's `re.py` printed had become a PyInstaller option.
- Nuitka takes the folder's file for an import of the program, option or not, so the briefing does not vouch for an EXE it built.
