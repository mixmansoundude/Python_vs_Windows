# Agent Closed Backlog -- Python_vs_Windows

**This file is NOT auto-loaded into every session's context** (unlike
`docs/agent-lessons-learned.md` and `docs/agent-interconnect.md`, which CLAUDE.md's own
`@import` lines pull in automatically; `docs/agent-ndjson.md` was removed from auto-load on
2026-08-30). Read it on demand when CLAUDE.md's own pointer sends you
here, when you need the full resolution history behind a specific PR/item cited by number, or
when investigating something that "feels like it was already done" and you want the receipt.

Moved out of `CLAUDE.md` directly (2026-07-31) specifically to reduce that file's per-session
context footprint -- CLAUDE.md is loaded in full every session, and this file alone was ~2600 of
CLAUDE.md's ~4200 lines (>60%) despite being pure historical record with no forward-looking
action attached to any entry. Nothing here needs re-reading by default; it exists so a specific
past decision or fix can be looked up when its details actually matter.

**A `docs/demo-bootstrapper-output.md` "Part N, Scenario N" citation below reflects that doc's
structure AT THE TIME the entry was written, not necessarily its current numbering** -- that file
went through a flow-only reorg pass (2026-08-02) that renumbered every Part and Scenario, and will
likely be reorganized again as it grows. Treat a Part/Scenario citation here as "roughly where to
look," not a precise current coordinate; this file is an append-only historical record, so its own
entries are not retroactively renumbered to track that doc's current structure.

**Five sections below.** "Closed Active Backlog Items" holds items that were promoted out of
`CLAUDE.md`'s own "Active Backlog" section once fully resolved (each keeps its original item
number for cross-reference stability -- other docs cite these by number). "Known Findings"
(moved here verbatim from `CLAUDE.md`, 2026-08-09, Active Backlog Item 34 Loop 2) holds
diagnosed-no-action-warranted investigations -- a question was raised, researched, and answered
with "no code change needed" or "considered and rejected, with reasoning" -- distinct from a
Closed Active Backlog item (resolved with a real change) or an open Active Backlog item (still
pending). "Dependency Strategy Rationale" (moved here 2026-08-09, Active Backlog Item 34 Loop 3)
holds the full multi-paragraph justification behind standing CLAUDE.md rules (the pipreqs version
pin, its invocation strategy, the warnfix `SKIP`-set) -- CLAUDE.md keeps only the load-bearing
rule plus a pointer here. "Closed Backlog" is `CLAUDE.md`'s own pre-existing changelog-style
record of completed feature/fix work, moved here verbatim. "Interconnect Narrative Archive"
(added 2026-08-30, the large-scale compaction pass on the three auto-loaded docs) holds the
"how we found this out" bug-hunt histories that were trimmed out of `docs/agent-interconnect.md`
and `docs/agent-lessons-learned.md` when those files were distilled to current-state-only rules --
those two files' own entries point back here by section title when the provenance matters.

---

## Closed Active Backlog Items

### Item 7 (closed 2026-07-27; moved here 2026-07-31)

- **CI job steps in `batch-check.yml` don't use `if: always()`, so one failing self-test step
   silently cascade-skips every subsequent step in the same job -- observed directly, not
   theorized.** While landing item 6's requirement-1 tests (PR #368), a bug in the new
   `selfapps_pyinstaller_fail.ps1` test itself (see Closed Backlog) caused its own step to fail
   in the `real` lane -- and the resulting `ci_test_results-selftest-real-*` artifact showed only
   ~59 rows total, ending abruptly right at the failing step, with ~40+ unrelated, pre-existing
   test rows expected afterward (the `self.stub.*`/`self.warn.*`/`self.guardrail.*`/
   `self.pep723.*` families and more) completely absent -- not failed, just never run. This is a
   pre-existing, repo-wide characteristic of the whole job (none of the ~50+ steps in the `real`/
   `conda-full` lane's step sequence use `if: always()`), not something introduced by that PR;
   it just happened to be the first time a step failure actually surfaced it. **Not fixed now,
   two reasons**: (a) `continue-on-error: true` is the wrong fix -- these are GATING lane steps
   specifically so a real regression blocks merges, and `continue-on-error` would silently defeat
   that; the real fix is `if: always()` on steps after the risk point (or all of them), which is
   a genuine, valuable hardening pass but touches ~50 existing step definitions across a job that
   already works today when nothing fails -- disproportionate to fold into an unrelated feature
   PR. (b) No user report or observed instance of this actually hiding a REAL regression yet
   (this instance was a test-bug false alarm, immediately visible via the job's own failure
   status) -- worth fixing deliberately, in its own reviewed pass, not as a rushed side effect.
   **Second real-world occurrence, 2026-07-21 (CI run 29829724937, uv lane, job 88632292427):**
   `self.optbuild.offer`'s `accept` scenario step (`tests/selfapps_optimized_build.ps1`) failed on
   a test-authoring bug (see the Closed Backlog entry for the AV-Safe Build Path requirement-9
   work), and because it was the first of three sequential `OPTBUILD_SCENARIO` steps in the same
   job with no `if: always()`, the `forcefail` and `decline` steps never ran at all -- same
   mechanism, same job, different test file.

   **Partially closed, 2026-07-22: the non-gating-lane half of this gap is now fixed; the
   gating-lane half remains open exactly as before.** Re-examined the actual workflow YAML rather
   than relying on memory of the original reasoning, and found `continue-on-error` is already set
   at the JOB level for six of eight matrix lanes (`cache`, `justme-test`, `uv`, `contract-uv`,
   `contract-uv-fail`, `uv-dl-fallback`) -- only `real`/`conda-full` are true gating lanes. This
   means the original "continue-on-error would silently defeat gating" reasoning above applies
   ONLY to steps that can run under `real`/`conda-full`; it never applied to steps restricted to
   the six already-non-gating lanes, since those never gated merges to begin with. Surveyed every
   step's `if:` condition and found 33 steps restricted to non-gating lanes only, of which the PEP
   723 write-back / PVW QuickStart / autopep723-discovery steps already carried per-step
   `continue-on-error: true` (established precedent, not invented for this pass) while 9 others
   (uv-contract assertions, JustMe/download-fallback self-tests, the provider-cascade-exec step,
   both Tier A steps, all 4 `self.optbuild.offer` scenarios) were missing it. Added it to those 9
   -- this is a narrower, safe subset of the originally-declined blanket fix: it changes nothing
   about merge gating (never gated anything) and only stops one failing self-test from hiding its
   siblings' results within the same non-gating-lane job run. The `real`/`conda-full` gating-lane
   half of this backlog item is untouched and remains deliberately deferred for the same two
   reasons as before -- do not extrapolate this fix onto the gating lanes without the same kind of
   deliberate, reviewed pass the original reasoning called for.

   **Two more missed instances found and fixed in a follow-up bug-hunt pass, same day.** A
   dedicated CI-YAML bug-hunt agent re-surveyed the file with fresh eyes and found the `cache`-lane
   `Restore Miniconda cache` step (`uses: actions/cache/restore@v5`) and its sibling `Validate
   restored conda binary` step both missing `continue-on-error: true` despite being restricted to
   the (non-gating) `cache` lane -- the same bug class, just missed in the original 9-step sweep.
   This instance is more severe than the previously-fixed ones: `actions/cache/restore@v5` is a
   real network/service call (GitHub's cache backend has known transient failures) sitting near the
   very START of the job, before roughly a dozen unconditional (non-`always()`) steps including the
   bootstrapper run itself -- a single transient cache-restore failure would silently skip the
   entire cache-lane self-test battery, not just a handful of sibling scenario steps. Fixed the
   same way (added `continue-on-error: true` to both steps); `cache` remains non-gating either way.

   **Re-examined 2026-07-25 per an owner request to raise confidence-to-implement wherever
   possible, gating-lane half only.** Found real, previously-uninvestigated information in both
   directions -- net effect: still not implemented, but for a more precise reason than before.
   - **Lower risk than originally feared, confirmed by actually reading the step definitions
     rather than assuming**: `steps.X.outputs` cross-references and `GITHUB_ENV` state-passing
     inside the `selftest` job are minimal and almost entirely early/self-contained (lane-config
     flags set before the main bootstrap step, plus the already-`always()`-guarded `cache`-lane
     corruption chain) -- confirming the established "every selfapps_*.ps1 test creates its own
     `~selftest_X` scratch directory, independent of sibling steps" convention genuinely holds at
     the CI-step level too, not just within a single test file. This means the originally-feared
     failure mode (step N's crash corrupting step N+1's inputs, producing confusing, misattributed
     secondary failures) is less likely than assumed -- most conda-dependent tests already have
     their own defensive "conda not found" handling (see "Test files that assume conda is present"
     above), which would produce an accurate, if repetitive, `pass=false` rather than a nonsensical
     crash.
   - **A genuinely NEW risk surfaced that the original reasoning never considered**: `if:
     always()` does not just control whether a step RUNS, it can change HOW LONG a job takes to
     FAIL. If the root cause is the top-level "Bootstrap environment" step itself (e.g. Miniconda
     failing to install), a blanket `if: always()` would mean dozens of downstream steps EACH
     attempt their own real sub-bootstrap (each potentially retrying its own slow Miniconda/
     conda-forge network operations) before finally completing, rather than failing fast as today.
     This directly compounds with item 1's own concern (below, now under Periodic Maintenance
     Checks) about CI wall-clock growth -- turning a fast single-step failure into a much longer
     one specifically in the failure case, which is exactly when a contributor is waiting on the
     signal most.
   - **Net assessment: medium, not high, confidence** -- the coupling risk is lower than
     originally assumed, but the newly-found duration-inflation risk is real and unquantified
     (verifying it would need deliberately breaking a real CI run and observing actual timing
     across ~40 downstream steps, not something to do casually). Still correctly deferred; the
     two original reasons for deferral (a wide, ~50-step blast radius; no observed instance of
     this class of gap hiding a real regression yet) both still hold, now with a clearer picture
     of what a future dedicated pass would actually need to verify before shipping.

   **Partially closed, 2026-07-26: the dedicated scoping pass this item asked for, owner-
   requested directly ("Item 7 scoping pass").** Catalogued all 123 steps in the `selftest` job
   by exact `if:` condition, not from memory: ~44 (steps ~84-123, plus the two harness-parse
   steps near the top) already carry `always()`/`failure()` -- the summary/verdict/upload/
   diagnostics tail of the job is already fully hardened. The real risk band is steps ~17-83
   (~67 steps, gated on `env.HP_CACHE_CORRUPTED != '1'` or a specific `matrix.mode` match, no
   `always()`), all downstream of the single "Bootstrap environment (run_setup.bat)" step.
   - **Traced every one of those ~67 steps to its underlying script and found exactly 5 that are
     provably zero-risk** -- they never execute `run_setup.bat` as a subprocess at all, so
     `always()` cannot trigger a redundant real bootstrap for them, only surface a result that
     was previously silently skipped: `selfapps_size.ps1` (a static byte-size tripwire, REQ-017),
     `selfapps_parse_warn_table.ps1` (decodes the embedded `HP_PARSE_WARN` base64 payload as
     static text, never runs the bootstrapper), and the three pure `python -m unittest`/`pytest`
     steps against this repo's own `tests/test_*.py` suite (`test_parse_warn.py`,
     `test_heuristics.py`, the cross-platform pytest step). **Shipped in this pass**: all 5
     converted to `if: always() && <existing lane condition>`, each with an inline comment
     recording why it's safe (verified via `yamllint`/`actionlint`, both clean). Real, if modest,
     immediate hardening at zero duration risk -- a bug in `tools/parse_warn.py` or
     `tools/prep_requirements.py` that coincides with an unrelated bootstrap failure is no longer
     silently invisible.
   - **The remaining ~62 steps all genuinely spin up their own scratch-dir `run_setup.bat`
     invocation** (confirmed via `grep` for each script's actual execution pattern, e.g.
     `cmd /c .\run_setup.bat`, not just a textual mention) -- this is the real, still-open blast
     radius the original backlog text worried about, essentially unchanged in size.
   - **The duration-inflation risk itself is now sharper, not just "lower," thanks to two
     concrete pieces of new evidence.** First, this repo's own already-documented fact (see the
     `:tci_both_failed` Closed Backlog entry) that Miniconda installs to a SHARED, machine-wide
     path (`%PUBLIC%\Documents\Miniconda3`), not a per-test-directory one -- meaning once the main
     bootstrap step gets far enough to install Miniconda successfully, every downstream
     conda-dependent selfapps step finds `conda.bat` already present and skips its own install
     block entirely, at zero extra cost. Second, this session's own owner-authorized CI
     fault-injection experiment (three throwaway-branch probes, see chat history) produced live
     confirmation of BOTH ends of this: a probe that broke `run_setup.bat` before Miniconda is
     ever touched (an unbalanced paren) failed in under a second via cmd.exe's own native parser,
     and a probe that broke it well after Miniconda/conda would already be installed (a corrupted
     PyInstaller flag) also failed fast and deterministically, not via a slow network timeout.
     **Net conclusion: the duration-inflation risk is not "any bootstrap failure," it is
     specifically scoped to the one case where Miniconda itself fails to install** (a real,
     if narrower, failure mode this repo has hit before -- see the REQ-013 connectivity-check
     retry-hardening entry's `conda.anaconda.org` 403 example) -- only THAT case would make every
     downstream conda-dependent step redundantly retry a slow install in lockstep.
   **Closed same day, follow-up slice: the remaining ~36 steps converted too, owner-directed
   ("if confidence is high then proceed to next slice and drive to completion").** Built the
   shared pre-check the paragraph above proposed -- a new `Check Miniconda availability` step
   (`id: conda_avail`, a dual-path `Test-Path` fallback against the shared
   `%PUBLIC%\Documents\Miniconda3\condabin\conda.bat` and its `Scripts\conda.bat` fallback --
   matching `run_setup.bat`'s own `:select_conda_bat` (`CONDA_MAIN`/`CONDA_ALT`) and the existing
   "Validate restored conda binary" step's dual-path check, caught by CodeRabbit on PR #390's
   first real-CI pass -- zero execution/network cost either way) placed right after the main
   bootstrap step -- then converted 36 of the remaining candidates, each gated
   through it with a LANE-AWARE condition, not a uniform one. **Shown here in their final,
   shipped form (`!cancelled()`, not the `always()` these were first written with -- see the
   "Two CodeRabbit findings" paragraph below for why the whole job was converted from one to the
   other in the same pass; this section is kept in sync with the actual condition strings rather
   than describing an intermediate state)**:
   - Steps restricted to `real || conda-full` (22 steps: warnfix family, hidden-import family,
     the PyInstaller-failure family, EXE-smokerun xfails, etc.): `!cancelled() && (matrix.mode ==
     'real' || (matrix.mode == 'conda-full' && steps.conda_avail.outputs.available == 'true'))`.
     The `real` lane is uv-first (see REQ-009 provider order), so it needs no conda gate at all --
     its own redundant-retry worst case is bounded by uv's existing `--retry`/`--max-time` budget
     (seconds to low minutes), not conda's. Only the `conda-full` half of the condition needs the
     pre-check, since that lane unconditionally forces conda for the whole job.
   - Steps restricted to `conda-full` only (5 steps: skiphooks, entry picker, cascade-timed,
     pandas/openpyxl, pip gap-fill): `!cancelled() && matrix.mode == 'conda-full' &&
     steps.conda_avail.outputs.available == 'true'`.
   - Steps that run on every non-corrupted lane (9 steps: empty-repo, single-entry, entry
     selection, isolation, env-name, real-env-smoke, reqspec, UX hardening, system-Python
     consent): `!cancelled() && env.HP_CACHE_CORRUPTED != '1' && (matrix.mode != 'conda-full' ||
     steps.conda_avail.outputs.available == 'true')` -- only conda-full among the lanes this
     condition reaches needs the extra guard.
   **Deliberately NOT converted, three distinct reasons, not oversight**: (1) the three
   pre-bootstrap/setup steps (`Enable Miniconda probe`, `Force conda-only bootstrap`, `Bootstrap
   environment (run_setup.bat)` itself) -- these must run in ORDER, before anything else; `always()`
   on the root step itself is a no-op at best; (2) `Run dynamic tests (if present)` and `Run tests
   (map empty repo to success)` -- confirmed via direct reading that `tests/harness.ps1` `throw`s
   on a missing `~bootstrap.status.json` (lines ~67/71), so `always()`-ing these without ALSO
   hardening that guard risks trading a clean skip for a confusing uncaught-exception failure;
   correctly left for its own small follow-up rather than risking it in this already-large diff;
   (3) `Validate Miniconda before cache save`/`Save Miniconda cache` -- restricted to the `cache`
   lane, which is non-gating (job-level `continue-on-error`), so out of this item's scope entirely.
   Verified via `yamllint`/`actionlint` (clean) and a scripted diff-scope check (exactly 36 `if:`
   lines changed, matching the 36 target steps, no stray edits) before committing -- the same
   "verify the diff touches exactly what's intended" discipline this file's own
   `docs/agent-lessons-learned.md` documents for `run_setup.bat` edits, applied here to YAML.
   Real-CI confirmation (does the `conda_avail` output actually read as `'true'`/`'false'`
   correctly, does a genuine conda-full run behave identically to before when conda IS available)
   is the one thing that can't be verified locally -- watch the next `conda-full` run closely.

   **Two CodeRabbit findings on PR #390's first real-CI pass, both verified independently before
   acting, not taken on faith.** (1) **Real bug, fixed**: the new `conda_avail` check only tested
   `condabin\conda.bat`, but `run_setup.bat`'s own `:select_conda_bat` (`CONDA_MAIN`/`CONDA_ALT`)
   and the pre-existing "Validate restored conda binary" step both already treat
   `Scripts\conda.bat` as an equally valid fallback -- confirmed by reading `:select_conda_bat`
   directly (lines ~1934-1938) before fixing; an install that only landed via the fallback path
   would have made `conda-full`'s own bootstrap succeed while `conda_avail` wrongly reported
   unavailable, silently skipping every newly-gated conda-full self-test. (2) **Real, separately-
   scoped finding, extended and shipped in the same pass**: `always()` keeps a step running even
   after the WORKFLOW ITSELF is cancelled (e.g. a newer push superseding an in-flight run via this
   file's own `cancel-in-progress: true` concurrency group) -- `!cancelled()` is GitHub's own
   documented idiom for "run regardless of prior step outcome, but still respect cancellation."
   This is a real, well-established GitHub Actions semantic distinction, not specific to CI-time
   cost (which this repo's owner has separately said isn't a constraint) -- it's about not letting
   an already-abandoned run's steps keep grinding for no reason. CodeRabbit's own finding was
   scoped to 3 example steps with a note to "apply to the other long-running self-tests in this
   job"; verified this cleanly generalizes to EVERY `always()` in the `selftest` job (84 total,
   none of which hold or release any cross-run resource the way `run_setup.bat`'s own `:acquire_
   lock`/`:release_lock` does -- these are all self-contained diagnostic/self-test steps) and
   applied it uniformly via a scripted replace, not just the 3 cited examples. **A second, real
   bug surfaced during this exact fix, caught by `actionlint` before it shipped**: a bare `if:
   always()` (no `${{ }}` wrapper) is safe YAML since it starts with a letter, but a bare `if:
   !cancelled()` is NOT -- a leading `!` is a YAML tag indicator, so unquoted `!cancelled()`
   fails to parse. 17 of the 84 replacements were bare and needed wrapping in `${{ !cancelled()
   }}`; the other 67 were already inside a `${{ ... }}` compound expression and needed no extra
   wrapping. Verified via `yamllint`/`actionlint` (clean) and an exact before/after occurrence
   count (84 `always()` removed, 84 `!cancelled()` added, 0 stray edits) before committing.
   Deliberately scoped to the `selftest` job only, matching the review's own scope -- the other
   4 jobs in this file (`selftest-gate`, `ndjson-registry-check`, `model-quick-fix`,
   `publish_diag`) have 25 more `always()` occurrences between them, not touched in this pass.
   The suggested dedicated regression test for `conda_avail`'s own dual-path logic (a third
   CodeRabbit comment) was NOT implemented -- disproportionate scope for a 4-line inline check
   with an already-untested precedent in the same file (the "Validate restored conda binary"
   step's own identical dual-path pattern has no dedicated test either).

   **STATUS: gating-lane half of this item is now fully closed, including the one residual noted
   above.** 41 of the ~67 candidate steps were converted in the pass documented above (5 zero-risk
   + 36 lane-aware); the remaining 2 (`Run dynamic tests (if present)`, `Run tests (map empty repo
   to success)`) are now also `!cancelled()`-gated, closing the loop. **Correction to the original
   residual note**: it named `tests/harness.ps1`'s own two `throw` sites (missing
   `.ci_bootstrap_marker` / `~bootstrap.status.json`) as the blocker -- re-reading the actual code
   before fixing it found this was imprecise. Those two `harness.ps1` throws are reached only via
   `Run tests (map empty repo to success)`'s `cmd /c run_tests.bat` call, a genuine subprocess
   boundary: `run_tests.bat` invokes `powershell -File tests\harness.ps1` as its own process, so an
   uncaught `throw` inside it just becomes that process's exit code (captured via `%ERRORLEVEL%`,
   then `$rc`), never an uncaught exception in the CALLING GH Actions step -- that step was already
   safe to `!cancelled()`-gate exactly as-is. The REAL risk was three separate, unrelated `throw`
   statements inline in `Run dynamic tests (if present)`'s own PowerShell block (not in
   `harness.ps1` at all, and not run via a subprocess) -- `~bootstrap.status.json not found`,
   a JSON-parse failure, and `Bootstrap state '{0}' blocks dynamic tests execution`, all reachable
   for the first time once this step could run even after an earlier "Bootstrap environment"
   failure. Fixed by converting those three specifically to `Write-Host "::error::..."` + `exit 1`
   -- same final outcome (the step still fails when the precondition genuinely isn't met), just
   without an uncaught-exception stack trace obscuring the real cause. Two later, unrelated
   `throw`s in the same step (`dynamic_tests.bat`/`.py failed with exit code N`) were deliberately
   left alone -- they only fire once dynamic tests actually ran, meaning the precondition race this
   fix targets never applies to them.

   **CORRECTION, 2026-07-27 (CodeRabbit-flagged on PR #391, verified before acting): the
   `conda_avail` mechanism this item introduced (see the "shared pre-check" paragraph above) was
   itself broken from the day it shipped -- do not treat it as a working part of this item's
   history.** Its premise ("the main bootstrap step installs Miniconda first, so this check only
   ever needs to catch a genuine install failure") is false for this repo's own CI shape: the main
   "Bootstrap environment (run_setup.bat)" step runs against this repo's own empty root (the
   `no_python_files` graceful-exit path), never touches conda, and every downstream selfapps step
   capable of performing the FIRST real install was ALSO gated behind this same check -- a
   circular self-skip that silently disabled ~27 `real/conda-full`-only self-tests on every run
   since this item closed, invisible because a skipped step doesn't fail the job. See Active
   Backlog item 15 for the full diagnosis and fix (PR #391): all 36 `conda_avail`-dependent `if:`
   clauses were reverted to their pre-item-7 unconditional form, keeping only the `!cancelled()`
   half of this item's own work (which IS correct and unaffected by this correction). The
   `conda_avail` step itself remains in the file, unused, pending the re-wiring item 15 defers.

*(Item 5 from the pre-existing "cosmetic log noise/path doubling" debrief note was checked
briefly per standing instruction not to over-invest: no `--distpath`/`--workpath` override or
other structural path-doubling exists in the PyInstaller build invocation. Most likely source is
the "Build public diagnostics tree" step's own `DIAG CWD`/`DIAG ROOT`/`DIAG TREE` debug print
lines, which naturally show GitHub Actions' inherent doubled checkout path
(`.../Python_vs_Windows/Python_vs_Windows/...`) -- a runner convention, not a bug. Not chased
further.)*

- **`conda_avail`'s own gating premise was wrong for this repo's actual CI shape (Active
  Backlog item 15), and it merged (PR #390) before this was caught -- found 2026-07-27 via a
  direct owner question ("are we sure we aren't shorting conda-full?") that prompted re-checking
  real step-level conclusions instead of trusting the job's overall green status.** Item 7's
  `conda_avail` check (`id: conda_avail`, a `Test-Path` against the shared
  `%PUBLIC%\Documents\Miniconda3\condabin\conda.bat`/`Scripts\conda.bat`) was designed on
  the assumption that the earlier "Bootstrap
  environment (run_setup.bat)" step performs the first real Miniconda install for the
  `conda-full` lane, so gating ~27 downstream `real/conda-full`-restricted self-test steps on
  "is conda already on disk" would only ever skip in the rare case that install genuinely
  failed. **That assumption is false**: the "Bootstrap environment" step runs against THIS
  repo's own root (no loose `.py` files there -- it's exercising the empty-repo/
  `no_python_files` graceful-exit path, not a real target app), so it never installs Miniconda
  at all. Worse, every downstream selfapps step capable of performing the FIRST real install
  was ALSO gated behind this same `conda_avail` check -- a circular self-skip with no way to
  ever break out of it. Confirmed directly via the GitHub Actions API against the CI runs for two
  real commits on PR #390 (`efd7a5c` and `fd7a046`): all ~27 `real/conda-full`-only steps showed
  `"conclusion":"skipped"` at the identical timestamp on the `conda-full` lane in BOTH runs
  (dep-check, all 5 warnfix scenarios, pre-build collect-submodules, both hidden-import
  auto-recovery scenarios, all EXE-smokerun/PyInstaller-failure xfails, py_compile preflight,
  fast-path graceful fallback, fail-fast probe, post-execution checkpoint, super-user skip
  hooks, REQ-002 timed picker, REQ-009 cascade timed prompt, pandas/openpyxl, pip gap-fill,
  runtime.txt write-back, pyvisa detection, pyproject precedence, UX hardening). The job still
  reported overall SUCCESS both times (a skipped step doesn't fail a job), so this silent,
  100%-reproducible coverage loss on a GATING lane produced no automated signal at all and
  merged via auto-merge before it was noticed -- exactly the failure mode the owner's question
  was worried about, and the CI-time-is-free/watch-for-skips instinct behind it was correct.
  **Fix, pushed as a follow-up commit on a fresh branch (the merged PR's branch can't be reused
  per this repo's own stacking rule)**: reverted all 36 `conda_avail`-dependent `if:` clauses
  to their pre-item-7 unconditional form (`matrix.mode == 'conda-full'`, no `conda_avail`
  dependency), while KEEPING the `!cancelled()` half of each condition (the part of item 7 that
  is actually correct and validated -- it still prevents one failing step from cascade-skipping
  every subsequent step in the job). The `conda_avail` step itself is left in place, unused,
  with a comment explaining why and pointing here -- removing it outright was judged riskier
  than leaving a harmless, informational `Write-Host` step for a fix meant to land fast.
  **Deliberately not attempted in this pass: correctly re-wiring `conda_avail` to fire at a
  point where a real install has actually had a chance to happen.** The redundant-retry risk it
  was meant to prevent ("dozens of steps each independently retrying a genuinely failed,
  up-to-90-minute Miniconda install") is real in principle, but finding the right insertion
  point requires identifying which selfapps step is genuinely first to trigger a real install
  for a non-empty app under `HP_FORCE_CONDA_ONLY=1` -- multiple candidates already inspected
  (`selfapps_single.ps1`, `selfapps_entry.ps1`, `selfapps_isolation.ps1`) turned out to run under
  `HP_CI_SKIP_ENV=1` themselves (system-Python bypass, never touches conda), so this needs a
  proper trace, not a guess, before being reintroduced. Revisit as its own dedicated, reviewed
  pass -- the same "disproportionate to fold into an unrelated fix" reasoning item 7's own
  history already applies elsewhere in this list.

  **The trace this needed was completed 2026-07-27, same day, per the standing 2-hour watchdog
  mandate re-checking Active Backlog once nothing else was in-flight.** Read `batch-check.yml`'s
  full `selftest` job step order from the top and checked each step's own env/script for an
  `HP_CI_SKIP_ENV` override or a static-only check (never invokes `run_setup.bat` at all):
  `selfapps_single.ps1`/`selfapps_entry.ps1`/`selfapps_isolation.ps1` all set
  `HP_CI_SKIP_ENV: '1'` at the STEP level in the YAML itself (confirming the prior note directly,
  not just citing it); `selfapps_envname.ps1` sets `HP_CI_SKIP_ENV=1` internally in its own script
  body (a fourth candidate not previously named); `tests\selftests.ps1` (the empty-repo step)
  replays a captured log rather than re-running the bootstrapper at all (see this file's own
  "selftest.ps1 vs selftests.ps1" note); `selfapps_size.ps1` is a static byte-size check with no
  bootstrap invocation. **The genuine first candidate is `selfapps_envsmoke.ps1`** ("Self-test:
  real env smoke (CI-only)," gated only on `env.HP_CACHE_CORRUPTED != '1'`, no lane restriction
  and no `HP_CI_SKIP_ENV` override) -- its own script comment says outright "FULL bootstrap here:
  do NOT set HP_CI_SKIP_ENV," and it does `cmd /c .\run_setup.bat` against a real scratch app
  directory, genuinely exercising conda-mode install under `HP_FORCE_CONDA_ONLY=1` inherited from
  the job env. It runs immediately after the (confirmed-safe) size tripwire and immediately
  before the first `real/conda-full only`-gated self-test block (`selfapps_depcheck.ps1`) --
  i.e., right where `conda_avail` would need to move to for its premise to actually hold this
  time, instead of checking too early (the original bug) or too late.
  **Decision: do not re-implement the gating a third time without explicit owner sign-off,
  despite having the answer this section asked for.** Two real, independently-discovered bugs
  have already come out of this exact mechanism in close succession (the original premature-gate
  bug this whole entry documents, plus a distinct CodeRabbit-caught wording slip on the very PR
  that reverted it) -- both subtle, both missed on first read, both only caught via careful
  after-the-fact scrutiny. A third attempt at gating steps in the two GATING lanes
  (`real`/`conda-full`, explicitly must-not-regress territory) on a new `conda_avail`-at-a-new-
  position mechanism carries real risk of a third, differently-subtle mistake in the same fragile
  spot, and the value it buys is a bounded-but-unobserved worst case: no genuine Miniconda
  install failure (as opposed to a transient blip already covered by REQ-022's own retry
  hardening) has actually been hit in this repo's real CI history despite extensive documented
  usage. Per this file's own standing instruction to escalate architecturally-significant,
  already-burned-twice decisions rather than re-attempt them silently a third time: this is left
  here, fully traced and ready to implement in a single well-scoped commit (move the existing,
  currently-unused `conda_avail` step to right after `selfapps_envsmoke.ps1`, re-point the same
  36 `if:` conditions at it), pending the owner's explicit go-ahead.

  **Owner explicitly authorized proceeding ("if confident then implement or register open
  question," same day) -- split into two staged PRs rather than one shot, since one shot is
  exactly the pattern that produced both prior bugs.** Step 1 (this commit): moved the existing
  `conda_avail` step from right after "Bootstrap environment" to right after "Self-test: real env
  smoke (CI-only)" (`selfapps_envsmoke.ps1`) -- **deliberately left completely unwired, zero `if:`
  conditions reference it yet.** A genuinely new wrinkle surfaced mid-implementation, worth
  recording since it wasn't visible from the trace alone: in the ORIGINAL (buggy) design,
  `selfapps_envsmoke.ps1` itself was one of the 9 "every non-corrupted lane" steps gated behind
  `conda_avail` -- but envsmoke is now the PRODUCER of the signal this step reads, not a consumer,
  so it must stay unconditional (`!cancelled() && env.HP_CACHE_CORRUPTED != '1'`, no `conda_avail`
  clause) or the exact same circularity would return in a new spot. The other 8 steps in that
  "every lane" category (empty-repo, single-entry, entry-selection, isolation, env-name, reqspec,
  UX-hardening, system-Python-consent) are likewise NOT candidates for the gate going forward --
  the real target is specifically the 27 steps already enumerated above as "silently skipped"
  (22 `real/conda-full` + 5 `conda-full`-only), which all sit after envsmoke in file order.
  Landing the corrected POSITION on its own first, with nothing depending on it, lets the very
  next `conda-full` CI run prove (via its own step log) that `available` now correctly flips to
  `'true'` once envsmoke's real install succeeds -- before any gating logic is re-added in a
  follow-up commit. Watch that first run closely before proceeding to step 2 (wiring the 27
  conditions).

  **First real `conda-full` run watched, 2026-07-27 (PR #395's merge run, run 30266482736):
  confirmed positive.** Downloaded the `ci_test_results-selftest-conda-full-30266482736-1`
  artifact directly (not just the console log) and read the `diag.conda.available` NDJSON row:
  `{"id":"diag.conda.available","pass":true,"desc":"Miniconda availability diagnostic
  (non-gating, unwired)","details":{"available":true}}` -- `available` flips to `true` exactly as
  predicted, confirming the relocated step's premise now genuinely holds in this repo's real CI
  shape. **This is read-only verification only, not authorization to proceed to step 2.** The
  owner's explicit go-ahead already covered (and was scoped to) step 1's move; step 2 (wiring the
  27 `if:` conditions) still needs its own separate, explicit go-ahead per the reasoning above --
  two independent bugs from this exact mechanism is reason enough to keep that a deliberate,
  owner-confirmed step rather than something a single green run alone unlocks.

  **Step 2 shipped, 2026-07-27, owner-directed with full rigor after a detailed risk-vs-benefit
  assessment posted in chat.** The owner's own framing: "yes default to fail CI if any problem
  for loud notification even if it isn't necessarily the fault of things we control." Two pieces
  shipped TOGETHER, deliberately never one without the other -- shipping the gate alone would
  reintroduce exactly the PR #390 risk (a wrong condition silently skips real tests while the job
  stays green):
  - The 27 `real/conda-full`/`conda-full`-only steps now gate their conda-full half on
    `steps.conda_avail.outputs.available == 'true'` (skip fast instead of each independently
    retrying a doomed sub-bootstrap).
  - A new paired step, "Enforce Miniconda availability" (`id: conda_avail_gate`), runs
    immediately after `conda_avail` in every non-cache-corrupted lane (skip=true outside
    conda-full; both steps are skipped, like everything else in the job, on the rare
    `HP_CACHE_CORRUPTED=1` path) and unconditionally FAILS the job (`Write-Host '::error::...'`
    + `exit 1`, no
    `continue-on-error`) whenever `available` is anything other than `'true'` in conda-full --
    deliberately without trying to distinguish "genuine Miniconda install failure" from "a bug in
    this gating mechanism itself." On failure it also prints the tail of
    `tests\~envsmoke\~envsmoke_bootstrap.log` inline for immediate root-cause visibility.
  - **A key fact that shaped the final design, found by re-reading `tests/selfapps_envsmoke.ps1`
    before implementing rather than assuming**: a GENUINE Miniconda install failure already
    independently fails the "Self-test: real env smoke (CI-only)" step's own `self.env.smoke.conda`
    NDJSON row TODAY, with no changes needed -- `$bootstrapPass` requires a clean interpreter,
    successful entry-run, PyInstaller output, AND the absence of any `[ERROR]` line in the
    bootstrap log, not just a zero process exit code (which the file's own `:die`-exit-code
    lessons-learned entry already warns is not by itself reliable evidence of success). This means
    the tripwire's genuinely NEW protection is narrower and more precise than "catch Miniconda
    failing" -- it specifically catches a bug in the gate/tripwire mechanism ITSELF (wrong lane,
    wrong step id, wrong output name, a GH Actions expression typo) that could cause the 27 steps
    to skip even when conda_avail's own check is working correctly. The genuine-failure case still
    gets caught too (belt-and-suspenders, via an independent signal -- `Test-Path` on disk vs.
    parsing bootstrap log text -- rather than relying on the log-parsing signal alone), exactly
    per the owner's "default to fail CI if any problem" direction.
  - **Recovery-mechanism exploration, per the owner's own ask ("if there is any more proactive
    recovery mechanism... to make the benefit more worth it").** Traced what already exists
    entirely inside `run_setup.bat`'s own single invocation (i.e. within ONE call to
    `selfapps_envsmoke.ps1`): AllUsers -> JustMe Miniconda install fallback (`:tci_justme`),
    REQ-022's transient-network detect-and-retry for `conda create`/bulk install, REQ-013's
    connectivity-aware retry (recently hardened, see this doc's own Closed Backlog entry), a
    secondary Miniconda download URL, and Active Backlog item 14's own bounded (60-minute)
    installer timeout so a hung installer can't hang forever. **Decision: did NOT add a
    CI-orchestration-level retry (e.g. wrapping the whole envsmoke step in a re-run-on-failure
    action).** Two reasons: (1) no genuine Miniconda install failure has ever been observed in
    this repo's real CI history despite extensive documented usage (the one related incident --
    a `conda.anaconda.org` 403 -- was already a transient network blip, already covered by REQ-022's
    own retry, not an install failure) -- the marginal benefit of a SECOND retry layer on top of an
    already-comprehensive one is small against a problem that has not actually materialized; (2) a
    CI-level auto-retry that silently succeeds on its second attempt would REDUCE signal quality by
    smoothing over a real transient issue instead of surfacing it, which cuts directly against the
    owner's own stated preference for loud, attributable failure even when "not our fault." The
    lower-risk, genuinely additive piece of "more proactive" WAS shipped instead: the tripwire's
    own diagnostic-log-tail printing (above), which makes whichever failure DOES occur maximally
    actionable without extra digging, at zero new control-flow risk (pure read-only enrichment).
  - **No genuinely blocking open question was found while implementing this** -- confirmed via a
    full manual trace of all 27 target `if:` conditions (diff-scope-verified: exactly 27 lines
    changed, matching the enumerated step names one-for-one) plus `yamllint`/`actionlint`, both
    clean. Nothing added to `docs/open-questions.md`.
  - **STATUS: item 7 is now fully closed, gating-lane half included.** Real-CI confirmation that
    the gate correctly reads `true` in a normal conda-full run, and correctly fails loud in a
    genuinely-broken one, is the one thing that could not be verified locally -- watch the next
    conda-full run closely, and specifically confirm the OLD-style circular-self-skip failure mode
    (PR #390) cannot recur even if some future edit accidentally reintroduces it, since it would
    now hard-fail instead of silently passing.
  - **The watch-closely follow-up landed clean, 2026-07-28 (PR #398's own merge-commit run,
    30324080455): `conda_avail` read `available: true`, `conda_avail_gate` passed, and all 15
    checks including `conda-full` (~1h34m, normal duration) completed with conclusion `success`
    -- no circular-self-skip regression, no unexpected step skips, no fallout from PR #398's own
    NDJSON-schema change (adding a top-level `lane` field to the two new rows).** This is the
    real-CI proof the item's own status note above was waiting on; nothing further is pending
    for item 7.

---

### Item 16 (closed 2026-07-31; moved here same pass; renumbered from 11)

**Renumbered from 11 to 16 when moving here** -- this finding was originally filed in CLAUDE.md's
Active Backlog as "item 11," but that number was already permanently retired by the older
"Hidden-import auto-recovery exhaustion coverage" entry in this file's own Closed Backlog section
below (closed 2026-07-25, still correctly cited as "item 11" by `docs/agent-ndjson.md`'s
`self.exe.hidden_import.exhaust` entry) -- a genuine number reuse that must have slipped in when
this finding was first logged. Renumbered to 16 and 17 respectively (see the sibling entry right
after this one) -- the next two numbers never used anywhere in this repo's docs -- rather than
leaving the collision in place; no other doc referenced this finding as "item 11" before this
move, so the renumber is clean. **This is one instance of a wider, unrelated bug** -- see the new
Active Backlog entry filed in the same pass for the full scope (items 8, 9, 10, 12, 13, 14, and 15
all appear to reuse numbers already retired the same way; only 9 and 11 were actually renumbered
here, since those were the two items this pass touched for unrelated reasons).

- **`:tci_justme`'s `[WARN] Miniconda AllUsers install failed; retrying with JustMe.` log line
   fired unconditionally, even when AllUsers was never actually attempted -- found 2026-07-29
   while documenting the Miniconda install chain for `docs/demo-bootstrapper-output.md`'s Part VI,
   flagged by a CodeRabbit review on PR #401 and verified against real CI evidence and the actual
   `run_setup.bat` source before acting.** `:try_conda_install` has three distinct paths into the
   shared `:tci_justme` label: (a) `HP_TEST_NOT_ELEVATED=1` (test-only, simulates a non-admin
   environment) skips straight to `:tci_justme` with no AllUsers attempt at all; (b) a real
   `fsutil dirty query %systemdrive%` failure (the genuine non-elevated-process detection) does
   the same; (c) a real, genuine AllUsers installer failure (`:run_installer_timeout` returning
   nonzero) also falls through to `:tci_justme`. All three paths logged the identical
   `[WARN] Miniconda AllUsers install failed; retrying with JustMe.` line at `:tci_justme` itself,
   regardless of which path got there -- so on the common non-elevated real-world machine (paths a
   or b), the WARN text was a misnomer: AllUsers was never launched, only skipped, yet the log
   claimed it "failed." Confirmed directly against real CI capture (run `30328748330`, `justme-test`
   and `uv` lanes): both the `[INFO] Not elevated; skipping AllUsers Miniconda install.` line and
   the `[WARN] ... AllUsers install failed ...` line appeared back-to-back for the identical
   non-elevated test run, with no genuine AllUsers attempt in between.
   **Fixed 2026-07-31.** `:try_conda_install` now sets `HP_CONDA_ALLUSERS_ATTEMPTED=1` (reset
   defensively at subroutine entry) immediately before the real AllUsers install attempt, and
   `:tci_justme` branches its log line on whether that flag is defined: the genuine-failure path
   keeps the original WARN wording (now also carrying the installer's own exit code and a reason
   token -- `exitCode=%HP_CONDA_ALLUSERS_RC%, reason=installer_failed`, captured immediately after
   `:run_installer_timeout` returns, per a CodeRabbit review comment on this same PR asking that
   external/environmental failures be made explicit in logs rather than left as a bare "failed"),
   while both skip paths now log
   `[INFO] Miniconda AllUsers install skipped (not elevated); trying JustMe install instead.`
   instead. The same review pass also caught that `:tci_both_failed`'s own terminal `:die` message
   had the identical problem one level up -- "Miniconda install failed (both AllUsers and JustMe)"
   still implied AllUsers was genuinely attempted-then-failed even when it was only ever skipped;
   fixed with the same `HP_CONDA_ALLUSERS_ATTEMPTED` branch, producing
   "Miniconda install failed (AllUsers skipped -- not elevated; JustMe also failed)" for the
   skip-path case and leaving the original wording for a genuine double-failure. Confirmed safe
   against all three existing tests that reach this code path (`tests/selfapps_justme.ps1`,
   `tests/selfapps_conda_bothfail.ps1`) -- updated `selfapps_conda_bothfail.ps1`'s own assertion
   to match the new terminal wording (it always sets `HP_TEST_NOT_ELEVATED=1`, so it exercises the
   skip-path terminal message specifically). Added a new regression assertion to
   `tests/selfapps_justme.ps1` (`skippedWordingCorrect`/`failedWordingAbsent`, checked against the
   envsmoke-scoped log rather than the combined root+envsmoke text a second CodeRabbit comment
   flagged as a staleness risk for a negative assertion) confirming the new INFO wording fires and
   the old WARN wording does NOT, in the non-elevated simulation this test already runs.
   **Follow-up fix, 2026-07-31 (same day, a later CodeRabbit review round on the follow-up PR):**
   the genuine-failure WARN's `exitCode=%HP_CONDA_ALLUSERS_RC%` was itself sometimes a fabrication
   -- `HP_CONDA_ALLUSERS_RC` is captured straight from `:run_installer_timeout`'s own return value,
   which that subroutine's own header comment documents as "the installer's real exit code (or 1
   on timeout)": on a genuine 60-minute installer timeout, `HP_CONDA_ALLUSERS_RC` reads `1` as a
   pure sentinel, not a real exit code, so the WARN was presenting a fabricated `exitCode=1` as if
   the installer itself had returned it. Fixed by no longer clearing `:run_installer_timeout`'s own
   `HP_INSTALLER_TIMEDOUT` flag before it returns (each call re-sets it fresh at entry regardless,
   so leaving it live across `exit /b` is safe -- no caller can read a stale value from an earlier,
   unrelated call), capturing it into a new `HP_CONDA_ALLUSERS_TIMEDOUT` variable right alongside
   `HP_CONDA_ALLUSERS_RC`, and branching `:tci_justme`'s genuine-failure WARN a second time on it:
   `reason=timeout` with no `exitCode` field on a real timeout, the existing
   `exitCode=..., reason=installer_failed` wording otherwise. `tests/selfapps_justme.ps1`'s own
   `failedWordingAbsent` negative assertion was separately found to have silently degraded into an
   assertion that could never fail: it matched the OLD, pre-exitCode-annotation exact sentence
   (`Miniconda AllUsers install failed; retrying with JustMe.`), which no longer appears anywhere
   verbatim now that the WARN always carries an `exitCode=.../reason=...` or `reason=timeout`
   suffix -- fixed to match the stable `Miniconda AllUsers install failed` prefix instead, so it
   once again actually catches a skip-path regression to any failure-wording variant. No CI hook
   can force a genuine timeout deterministically (would need a real 60-minute hang or a dedicated
   fake-timeout test hook, neither built here), so the timeout branch itself remains
   `[Extrapolated Branch]`-only in `docs/demo-bootstrapper-output.md`, same status as the
   genuine-failure branch it refines.

---

### Item 17 (closed 2026-07-31; moved here same pass; renumbered from 9)

**Renumbered from 9 to 17 when moving here** -- filed in CLAUDE.md's Active Backlog as "item 9,"
but that number was already permanently retired by the older "Cascade-vs-postexec fix" entry in
this file's own Closed Backlog section below (closed 2026-07-25, still correctly cited as
"item 9" by both `docs/agent-ndjson.md` and `docs/agent-interconnect.md` -- both auto-loaded into
every session). Nothing outside CLAUDE.md's own now-removed entry referenced this finding as
"item 9," so the renumber is clean (see the preceding item's own header for the wider collision
this belongs to).

- **README.md's `[REQ-018]` bullet describing the mandatory verification run as
   "force-stopped after a short interval even if running fine" was stale relative to the
   activity-aware-kill behavior actually shipped later -- found 2026-07-29 via a CodeRabbit review
   comment on PR #400 that (correctly) flagged a possible mismatch between README's REQ-018 prose
   and `docs/demo-bootstrapper-output.md`'s new Scenario 11.** Traced it down: the real, current
   WARN text (quoted verbatim in Scenario 10 from a real CI capture) said the opposite of what
   README claimed -- "if it stays completely silent for about 30 seconds it will be
   force-stopped, but any output (including a prompt waiting on your input) keeps it running as
   long as needed" -- matching this file's own "Activity-aware EXE-smoke kill
   (docs/plan-cli-interactive-verification.md P0, requirement 3) -- resolves Open Question 1"
   entry below. That feature shipped after README's REQ-018 section was last written and the
   corresponding bullet was never updated to match.
   **Fixed 2026-07-31**, in the same pass as the bottom-up console-message audit: the bullet now
   reads "Verifying a fresh build is activity-aware and announced," describes the actual
   silent-vs-any-output condition, and separately notes that the narrower re-verification inside
   the `--hidden-import` auto-recovery loop remains unconditionally time-boxed (unaffected by this
   fix, by design -- see this file's own entry on that loop for why). No behavior changed; this
   was a documentation-only correction.

### Item 8 (closed 2026-08-01)

- **`[WARN] UNC paths not supported` fired unconditionally in CI on an ordinary (non-UNC) local
   path -- found 2026-07-29 while gathering real console-output evidence for
   `docs/demo-bootstrapper-output.md`'s default-happy-path documentation pass, not investigated
   further at the time.** The unlabeled prologue in `run_setup.bat` did
   `echo %~dp0 | findstr /C:"\\\\" >nul` / `if not errorlevel 1 echo [WARN] UNC paths not
   supported` -- its exact internal parsing (how `findstr`'s own additional backslash-doubling
   behavior interacts with cmd.exe's own C-runtime backslash-before-quote argument parsing,
   documented in `docs/agent-lessons-learned.md`) was never independently verified; what WAS
   confirmed empirically is that it did not correctly gate on a UNC prefix (that's the separate,
   independent check two lines below, `if "%HP_SCRIPT_LAUNCH_DIR:~0,2%"=="\\"`, which prints the
   louder `*** WARNING: UNC/network paths detected...` banner). Confirmed firing as the very FIRST
   line of console output across 6
   lanes of a real clean CI run (`30328748330`) against an entirely ordinary checkout path
   (`D:\a\Python_vs_Windows\Python_vs_Windows\tests\~envsmoke\`) -- not a UNC path by any
   reasonable definition. No test anywhere referenced this string (confirmed via a repo-wide
   grep), so this had apparently been firing on every single CI run, unnoticed, indefinitely.
   **Root cause of the double-backslash was never identified** (the companion, correctly-targeted
   `HP_SCRIPT_LAUNCH_DIR:~0,2` check never fired in the same logs, ruling out "the whole checkout
   path is UNC" but not pinning down what actually produced it -- possibly something in how
   GitHub-hosted Windows runners provision the `D:\a\...` work directory). Whether this also fired
   for a genuine end-user double-click on an ordinary local folder was likewise never confirmed
   (no Windows machine available to test, no end-user report either way).
   **Fixed 2026-08-01, without needing the root cause.** The broken check was simply removed --
   the companion check two lines below it already does the real, correctly-targeted UNC-prefix
   detection, so the broken/redundant line added nothing worth repairing. Updated
   `docs/demo-bootstrapper-output.md`'s explanatory paragraph (which had documented this as an
   "unexplained anomaly") to note the fix and why root-causing the double-backslash became moot;
   left the real, timestamped console captures containing the old WARN line unedited, since they
   are historical record of a run that genuinely happened. No test needed updating (none
   referenced the removed line), and no other call site in `run_setup.bat` depends on it.

### Item 14 (closed 2026-08-01)

- **Total REQ-009 provider-tier exhaustion produced a MISLEADING "your program has a syntax
   error" final message instead of surfacing the real "no Python interpreter found" cause -- found
   2026-07-31 while sweeping `run_setup.bat` line-by-line for `docs/demo-bootstrapper-output.md`
   coverage gaps, confirmed against real CI evidence and the actual source, not just theorized.**
   `:after_env_mode_selection`'s own guard (`run_setup.bat`, right after
   `:conda_base_update`/`:emit_from_base64 "~prep_requirements.py"`) did
   `if not defined HP_PY ( call :die "[ERROR] Active Python interpreter not resolved." )` -- but
   per this file's own long-documented `:die` semantics (`exit /b` inside `:die` only returns from
   `:die`'s OWN call frame, never halts the calling code), execution fell straight through to the
   very next line regardless: `echo Interpreter: %HP_PY%` (printing a blank interpreter path),
   then an `"%HP_PY%" -c "print('py_ok')" ... || call :log "[WARN] Interpreter smoke test failed
   (continuing)."` that silently downgraded the failure to a WARN and continued. The bootstrap
   then proceeded through pipreqs, dependency install, the pyvisa check, and entry selection --
   all effectively no-ops against an empty interpreter path -- and finally reached
   `:preflight_compile` (REQ-021), whose `"%HP_PY%" -m py_compile "%HP_ENTRY%"` became a literal
   `"" -m py_compile "app.py"` with `HP_PY` empty. cmd.exe cannot execute an empty-quoted command
   name, producing `'""' is not recognized as an internal or external command, operable program or
   batch file.` -- a CMD.EXE ERROR, NOT A PYTHON TRACEBACK -- which `:preflight_compile`
   unconditionally reported as
   `*** [ERROR] REQ-021: Your Python program has a syntax error and cannot run. ***`.
   **Confirmed via real CI capture** (run `30328748330`, `real` lane, job `90179708091`,
   `tests/~selftest_embed_decline/`'s own sub-bootstrap -- a test that force-fails EVERY provider
   tier via `HP_TEST_FORCE_EMBED_FAIL`/`HP_TEST_FORCE_VENV_FAIL`/declined system-Python consent,
   deterministically reproducing total exhaustion). **This was a real, non-test-only reachable
   scenario**: README's own REQ-009 table already documents that falling through three-plus tiers
   in one run is "almost always one shared root cause" (no internet, full disk, or a locked-down
   managed image) -- a real user with no connectivity, no working ambient Python, and who declines
   the REQ-014 system-Python prompt hits this identical path for genuine, non-test reasons.
   `~bootstrap.status.json`'s machine-readable `state` field was never affected (`:die`'s own
   unconditional `HP_BOOTSTRAP_STATE=error` set already applied before the fall-through) -- only
   the human-readable console text was misleading.
   **Fixed 2026-08-01.** `:after_env_mode_selection`'s guard now also sets `HP_NO_INTERPRETER=1`
   before calling `:die` (deliberately did NOT attempt the deeper "make the guard a goto-based
   hard stop" refactor the original finding floated as the more robust alternative -- judged
   disproportionate risk for this fix, since it would require tracing every call-stack depth
   `:after_env_mode_selection` can be reached from, including REQ-009 cascade re-entry). Instead,
   `:preflight_compile` checks `HP_NO_INTERPRETER` first and, if set, reports the real cause
   (a self-contained "No Python interpreter is available; your program was not run or built...
   Either every automatic Python-acquisition method -- uv, conda, a fresh download, or a local
   virtual environment -- failed... or a PVW_PYTHON_EXE override points at a path that does not
   run" message) instead of running `py_compile` against an empty interpreter path, sets
   `HP_PREFLIGHT_FAILED=1`, and returns -- which also means `:run_entry_smoke`'s pre-existing
   `HP_PREFLIGHT_FAILED` check skips the doomed PyInstaller build attempt entirely, not just the
   misleading message. Verified: no test in the repo asserted on the old misleading text
   (confirmed via grep) -- the one test reaching this code path, `self.embed.fallback.decline`,
   gates on the embed-attempt/forced-failure log lines, their relative order, and `state: error`,
   none of which this fix touches; the genuine syntax-error path (`tests/selfapps_preflight.ps1`)
   is untouched since it never sets `HP_NO_INTERPRETER`. `tests/harness.ps1`'s
   `batch.preflight.compile` static check (subroutine + call site + `py_compile` + REQ-021
   message + `HP_PREFLIGHT_FAILED` guard, all presence-only) still passes unchanged.
   **A genuine batch-syntax regression shipped in the first version of this fix, caught by real CI
   before merge (same PR, commit `fd52a3f`), not caught by any local check first.** The first
   wording of the new echo block split one logical parenthetical across two `echo` lines --
   `(uv, conda, a fresh download, a` on one line, `local virtual environment) failed -- ...` on
   the next -- both lines sitting inside the enclosing `if defined HP_NO_INTERPRETER ( ... )`
   parenthesized block. cmd.exe's block parser counts every `(`/`)` character in a parenthesized
   block's text, including inside plain `echo` statements, regardless of intent -- it does not
   understand "this is prose, not block structure." The `)` on the second line was read as
   prematurely closing the `if` block, and the very next token, `failed`, was then parsed as a
   stray top-level command, producing `failed was unexpected at this time.` -- a real cmd.exe
   parse error, not a test flake. Because this fires the moment `HP_NO_INTERPRETER` is set
   (declined/exhausted-provider paths, and the companion canary-probe hardening below), it broke
   every CI lane whose own self-tests ever reach that state in the same run: `uv`,
   `contract-uv`, `contract-uv-fail`, `uv-dl-fallback`, `cache`, and `justme-test` all failed on
   the same commit. `python tools/check_delimiters.py run_setup.bat` did NOT catch this --
   confirmed a real gap: the checker's paren-balance logic does not currently walk `echo` text
   inside a block the same way cmd.exe's own parser does. Root-caused by downloading the real
   `uv`-lane job log via `mcp__github__get_job_logs` (pre-signed blob URL, `curl`'d directly to
   bypass tool-side truncation on a ~15K-line log) and tracing the exact byte offset where
   `failed was unexpected at this time.` appeared, immediately after the `[BOOT] REQ-002: Entry
   selected:` log line -- confirming it was `:preflight_compile`'s own new block, not something
   unrelated. **Fixed by rewording the message to avoid any `(`/`)` character entirely** (dashes
   instead of parenthetical asides) rather than escaping the parens with `^` -- simpler and more
   robust against a future re-wrap of the same prose reintroducing the same hazard. This is the
   same general hazard class `docs/agent-lessons-learned.md`'s batch-syntax-quirks section already
   warns about for other constructs (parse-time `%VAR%` expansion, `:log`'s unquoted echo) but had
   not yet been documented specifically for literal parens split across `echo` lines inside a
   block -- worth adding there if a future instance recurs.

### Item 19 (closed 2026-08-01)

- **The `cache` CI lane's corruption recovery was a one-way trap: once a restored cache was
   flagged corrupted, nothing in that lane ever produced a fresh, valid cache again -- found
   2026-07-31 while investigating a maintainer report that the lane "never works," always logging
   `Cache corrupted, skipping fast-path tests (HP_CACHE_CORRUPTED=1)`, confirmed against the
   `.github/workflows/batch-check.yml` source, not just the symptom report.** Traced the full
   mechanism: the cache key is `win-...-conda-${{ hashFiles('run_setup.bat') }}-<pipreqs_ver>`
   with `restore-keys: win-...-conda-` as a prefix fallback. `run_setup.bat` changes on nearly
   every PR in this repo, so the EXACT primary key rarely matched twice -- the restore step almost
   always fell through to the `restore-keys` PREFIX match instead, which returns whatever cache
   blob currently exists under that prefix (GitHub Actions cache entries are immutable once saved;
   a "stale" blob can only be replaced by a NEW save under a NEW key, never overwritten in place).
   The "Validate restored conda binary" step (`cache_health`) then ran `conda.bat info` against
   whatever got restored; on failure it set `HP_CACHE_CORRUPTED=1` unconditionally. The trap was
   downstream: the "Bootstrap environment (run_setup.bat)" step -- the ONLY step in this lane
   capable of performing a fresh Miniconda install -- was gated on `env.HP_CACHE_CORRUPTED != '1'`,
   so once corruption was flagged, bootstrap was SKIPPED ENTIRELY for that run; no fresh install
   was ever attempted. The save step (`actions/cache/save`) was gated on BOTH
   `steps.conda_cache_restore.outputs.cache-hit != 'true'` AND `env.HP_CACHE_CORRUPTED != '1'` --
   since a `restore-keys` prefix match reports `cache-hit: false`, the `cache-hit` half of the
   save gate was usually already satisfied when corruption was the actual blocker -- the
   `HP_CACHE_CORRUPTED` half is what stopped the save. Net effect: the SAME poisoned blob (saved
   once, likely before this health-check mechanism existed, or from a one-off flake) got restored
   via the prefix fallback on every subsequent run, was correctly detected as corrupted every
   time, but the detection itself prevented the one action (a fresh install this run, followed by
   a fresh save) that would ever replace it -- a permanent, self-perpetuating loop with no exit,
   fully consistent with "never works, always says corrupted." Confirmed this was real, not a
   one-off: every `if:` gate on the lane's ~25 self-test steps after "Bootstrap environment"
   already depended on `HP_CACHE_CORRUPTED != '1'`, so once corrupted, the entire lane
   short-circuited to placeholder `pass:true, skip`-style NDJSON rows (`self.cache.corrupted`) and
   reported overall green -- exactly why this had been invisible in CI.
   **Fixed 2026-08-01, on maintainer instruction not to hold this back for dedicated multi-cycle
   verification** -- since `cache` is one of the 8 matrix lanes that runs on every future PR
   regardless of subject, ordinary subsequent work already re-exercises it, so no dedicated
   verification loop is needed (the earlier "needs multiple real cache-lane CI cycles" concern in
   `docs/open-questions.md` overweighted the cost of a *dedicated* effort that isn't actually
   required). Implemented the fix already reasoned through when this item was filed: the
   "Validate restored conda binary" step now reads `steps.conda_cache_restore.outputs.cache-hit`
   (passed in via an env var, `HP_CACHE_EXACT_HIT`, to avoid GitHub Actions expression
   interpolation directly into the PowerShell script body) and branches on it. On an EXACT
   primary-key hit that's corrupted, behavior is unchanged (`HP_CACHE_CORRUPTED=1`, skip this run)
   -- that narrower case genuinely cannot be fixed without an explicit cache-deletion API call
   (`gh cache delete` / `DELETE /repos/{owner}/{repo}/actions/caches`), left as a smaller,
   not-yet-implemented follow-on. On a `restore-keys` PREFIX match that's corrupted (the common
   case), the stale `C:\Users\Public\Documents\Miniconda3` directory is now deleted and
   `HP_CACHE_CORRUPTED` is NOT set, letting the run fall through exactly like a genuine cache miss
   -- "Bootstrap environment" then runs a real fresh install, and the save step creates a
   genuinely fresh, valid cache entry under the current key afterward, breaking the loop. Guarded
   against the same AV/indexer file-lock hazard class already documented elsewhere in this repo
   for `:try_embed_fallback`'s own directory swap in `run_setup.bat`: if `Remove-Item` doesn't
   fully clear the directory, the fix falls back to the original safe `HP_CACHE_CORRUPTED=1`
   skip-this-run behavior rather than proceeding into an uncertain half-deleted state. Verified
   `python -m yamllint` and `actionlint -oneline` both clean on the modified workflow file before
   landing; the actual "does a fresh cache finally get saved" effect will be observed
   opportunistically across this and future PRs' own `cache`-lane runs, not via a dedicated
   verification loop.

   **Follow-on shipped 2026-08-02, prompted by the owner directly asking "is the fix holding" and
   then "make it go red so it actually helps something."** The "observed opportunistically" plan
   above turned out to have two real gaps, both found while answering the first question
   honestly rather than assuming: (1) verification meant manually pulling raw job logs each time
   -- nothing queryable recorded whether a run's self-heal had actually fired (a corrupted
   restore-keys-prefix-match cache with a successful heal never sets `HP_CACHE_CORRUPTED`, so no
   NDJSON row was ever emitted for it -- the only trace was a `::warning::` buried in the log);
   (2) even a hypothetical step-level failure inside the `cache` lane could never have surfaced as
   a real CI failure, because that whole lane is job-level `continue-on-error` (see the top of
   `batch-check.yml`) -- confirmed directly against the first real post-fix run (`30684739923`,
   job `91328449387`, commit `40e6187`/PR #409): the corrupted-prefix-match branch fired for real
   (`##[warning]Conda binary health check failed (exit=1) on a restore-keys prefix match; deleting
   stale cache directory and proceeding as a fresh install.` at 04:55:51Z, `Stale cache directory
   removed; fresh install will proceed normally.` at 04:56:21Z, `Cache saved with key:
   win-Windows-py311b-conda-...` at 05:16:43Z) -- genuine end-to-end proof the fix works, found
   only by pulling the raw log by hand, not by anything CI itself surfaced.
   - Extracted the inline health-check-and-heal PowerShell out of `batch-check.yml`'s "Validate
     restored conda binary" step into `tools/ci_cache_selfheal.ps1`, a small parameterized script
     (`-CondaDir`, `-ExactHit`) with 4 distinct exit codes (0=healthy/no-op, 1=exact-hit-corrupted
     [unchanged accepted gap], 2=prefix-corrupted-and-healed, 3=prefix-corrupted-heal-FAILED --
     the new case: the stale directory could not be fully cleared, meaning this fix has regressed
     back toward its own pre-fix trap).
   - Added `tests/test_ci_cache_selfheal.ps1`: a deterministic regression test exercising all 4
     exit codes against a scratch temp directory with fake `conda.bat` stand-ins (including a
     genuine locked-file reproduction of the heal-FAILED case via a held `FileStream` handle) --
     no dependency on GitHub's cache ever being organically corrupted. Wired into the `real`
     lane specifically (a GATING lane, not in the job-level `continue-on-error` list), so a future
     regression in this logic fails CI for real, unlike the ambient `cache` lane which cannot.
     Windows-only (shells out to `conda.bat` via `cmd.exe`; the lock scenario needs Windows
     file-locking semantics), matching this repo's usual `$IsWindows`-gated-skip convention.
   - Added `self.cache.selfheal.fired`: an always-`pass:true` visibility row emitted by the
     ambient `cache` lane itself whenever the self-heal branch is entered (success or failure),
     recording the real outcome in `details.healed` -- closes gap (1) above; an organic
     occurrence is now queryable on the diagnostics site instead of requiring a raw-log dig.
   - Added a loud `::error::` tripwire step (`Enforce cache self-heal success`) for the
     heal-FAILED sub-case specifically, mirroring `diag.conda.available.gate`'s established
     "default to a loud failure, not a silent one" pattern -- explicitly documented as *not* a
     substitute for the gating test above (still absorbed by the `cache` lane's own job-level
     `continue-on-error`), only a clearer annotation than the `::warning::` it replaces for that
     one case.
   - Deliberately did NOT flip the `cache` lane itself to gating, and did NOT touch the still-open
     exact-key-hit-corrupted gap (still needs the `gh cache delete`/cache-deletion-API follow-on
     noted above) -- both out of scope for this pass; the ask was specifically "make a regression
     in the self-heal mechanism visible and blocking," not "make ordinary organic cache flakiness
     block PRs."

### Item 15 (closed 2026-08-01)

- **`:exe_smokerun_hints`'s diagnostic re-run of a freshly-failed EXE had no timeout, unlike every
   other user-code launch point in `run_setup.bat` -- found 2026-07-31, flagged by a CodeRabbit
   review on PR #402, fixed 2026-08-01.** `:exe_smokerun_hints` did `pushd dist` then
   `"%ENVNAME%.exe" > "~exe_out.txt" 2>&1` with no `.NET Process`/`WaitForExit(ms)`/`Kill()`
   wrapper at all -- a plain, synchronous, unbounded invocation. Every other user-code/EXE launch
   point in the file (`:run_exe_smokerun`'s primary verification, `:run_failfast_probe`'s three
   call sites, `:hidden_import_recover`'s own repair-check re-run) is deliberately bounded, either
   by the ~30s hard-kill ceiling or by the fail-fast-probe's classify-then-never-kill design. The
   call site's own guard (`if not "%HP_EXE_EXIT%"=="-1" call :exe_smokerun_hints`) only confirms
   the FIRST launch (inside `:run_exe_smokerun`) exited with a real, non-hang code -- it says
   nothing about whether the SAME program behaves identically on this SECOND, separate launch a
   few lines later. Any non-determinism (a race, an env check that sometimes succeeds, anything
   that occasionally blocks on inherited stdin) could hang this second, untimed invocation and
   hang the whole bootstrap, even though the FIRST invocation legitimately classified as "fast,
   real, non-hang failure."
   **Fixed** with a new dedicated helper, `tools/exe_hint_rerun.ps1` (embedded as
   `HP_EXE_HINT_RERUN`, following the standard `sync_payload.py`/`emit_from_base64` embedded-helper
   convention) -- deliberately NOT a reuse of `~exe_smokerun.ps1`'s activity-aware kill philosophy
   (which skips the kill once any output has been observed, correct for a REAL verification run
   worth waiting on indefinitely). This re-run is diagnostic-only, never shown live to the user, so
   the new helper kills UNCONDITIONALLY at its deadline (`HP_HINT_RERUN_KILL_MS`, default 10000ms
   -- a diagnostic capture on an already-failed run does not need the full 30s primary-verification
   budget; test-only override, mirroring `HP_SMOKERUN_KILL_MS`'s established pattern). Output is
   written as ONE combined stdout+stderr file (`~exe_out.txt`, matching the original `2>&1` merge
   exactly), since the existing `findstr`-based hint-matching in `:exe_smokerun_hints` only checks
   for substring presence, never which stream a line came from. See
   `docs/agent-lessons-learned.md`'s "Fail-fast probe window vs. the ~30s hard-kill cap" entry for
   the full three-helper comparison (`~exe_smokerun.ps1` / `~failfast_probe.ps1` activity-aware vs.
   `~exe_hint_rerun.ps1` unconditional).
   **Test coverage**: `tests/test_exe_hint_rerun.py` (new, mirrors `tests/test_exe_smokerun.py`'s
   established harness -- `sys.executable` as the fake exe, logic fed via inherited stdin, real
   `pwsh` subprocess). `UnconditionalKill.test_hang_after_output_is_ALSO_killed_unlike_exe_smokerun`
   is the regression test that actually proves the defining behavioral difference from the other
   two helpers in this file family: a process that prints once and then hangs is still killed here
   (unlike `~exe_smokerun.ps1`, where the same shape would be left running unbounded). A
   `PayloadSync` test confirms the embedded base64 matches the canonical source byte-for-byte
   (CRLF/LF normalized, per the established `.ps1` PayloadSync convention). No existing test relied
   on the old unbounded behavior (confirmed via grep for `exe_smokerun_hints`/`exe_out.txt` across
   `tests/`), so nothing needed to change on the success path.
   **A genuine gap in the first version of this fix was caught by CodeRabbit review on PR #410
   before merge: `Process.Kill()` only terminates the immediate tracked process, not its
   descendants.** A PyInstaller onefile bootloader (or any program) that spawns a child inheriting
   the redirected stdout/stderr handles can leave that child running after the immediate process
   is killed -- the pipe then never reaches EOF, and the original unbounded
   `ReadToEndAsync().Result` read would hang forever, defeating the entire point of adding a
   bounded helper. Fixed two ways: (1) `taskkill /F /T /PID` (process-tree kill) instead of a bare
   `Kill()` -- Windows PowerShell 5.1 targets .NET Framework, which has no
   `Process.Kill(entireProcessTree)` overload (that's .NET 5+ only), so `taskkill /T` is the
   available mechanism; (2) a bounded final read (`Task.Wait($drainMs)`, hardcoded 5000ms) as an
   independent second safety net, so even a descendant `taskkill /T` somehow misses cannot hang
   the helper indefinitely -- it degrades to partial/empty output instead.
   `tests/test_exe_hint_rerun.py::ProcessTreeAndDrainTimeout` spawns a grandchild that inherits the
   pipe and outlives its own immediate parent (via `subprocess.Popen(..., stdout=sys.stdout)`),
   proving the helper still terminates within a bounded time instead of hanging -- when this test
   was first written, the sandbox this fix was built in had no `taskkill.exe`, so it only proved
   the drain-wait fallback; **now confirmed on real Windows CI too** (two lanes on PR #410 showed
   the same test's `returncode`/timing assertions passing, meaning the `taskkill /T` path itself
   was genuinely exercised there -- only the test's own `tempfile.TemporaryDirectory()` cleanup
   failed afterward, a separate, Windows-only bug in the TEST fixed below, not in the production
   helper). Also fixed a
   second, smaller CodeRabbit finding in the same review: `:exe_smokerun_hints` never explicitly
   set `HP_HINT_RERUN_OUT` before invoking the helper, relying on its default -- an inherited/leaked
   value for that env var from elsewhere would silently redirect the helper's output away from the
   file the hint-matching `findstr` checks actually read. Fixed by setting it explicitly
   (`~exe_out.txt`) at the call site, matching `HP_HINT_RERUN_EXE`'s own set/clear pattern.
   **A wall-clock timing assertion in the same test file proved genuinely unfixable by tuning the
   bound, and had to be redesigned instead.** `UnconditionalKill`'s two tests asserted elapsed
   time stayed under a fixed ceiling to prove `HP_HINT_RERUN_KILL_MS=500` was actually honored
   (not silently ignored in favor of the 10000ms default). The first bound (8s) failed on real CI
   at 9.235s; the revised bound (13s) then failed on THREE SEPARATE real-CI lanes on the very next
   push, at 13.468s, 14.578s, and 16.328s respectively -- a moving target across runs, not
   converging toward any stable value, most likely reflecting variable overhead from the new
   `taskkill.exe` process-tree-kill call (no other helper in this file family spawns it, so there
   was no prior timing data to draw from) compounded by ordinary load variance on a shared runner
   deep into a long sequential test suite. **Fixed by removing the dependency on wall-clock time
   entirely**: `tools/exe_hint_rerun.ps1` now writes its resolved `$killMs` directly to
   `HP_HINT_RERUN_KILLMS_OUT` (default `~exe_hint_killms.txt`), unconditionally, right after
   computing it -- production callers never read this file, so it costs nothing there. The tests
   now assert on that value DIRECTLY (proving the override was read and used, deterministically,
   immune to CI-runner noise) instead of inferring it from timing. A generous, untuned wall-clock
   ceiling (45s, well below the underlying test scripts' own 120s sleep) is kept only as a coarse
   sanity net against the kill mechanism being completely broken -- it is not expected to need
   future adjustment for ordinary CI variance, since it no longer needs to distinguish "honored a
   500ms override" from "silently fell back to 10000ms," only "did the kill fire at all."

### Item 12 (closed 2026-08-01)

- **`:embed_dl_retry`'s genuine mid-download-failure-then-retry-once path (REQ-009 Tier 5) had no
   CI test hook at all -- found 2026-07-29 while documenting the embed-tier download for
   `docs/demo-bootstrapper-output.md`'s Part VI, Scenario 20, fixed 2026-08-01.** Only two test
   hooks existed for this tier -- `HP_TEST_FORCE_EMBED_FAIL` (immediate decline, no download
   attempted) and `HP_TEST_FORCE_EMBED_REAL` (a full, real, successful download end-to-end).
   Neither exercised the retry branch: `:embed_dl_retry`'s own `[WARN] embed fallback: download
   failed; retrying once.` line (both curl and PowerShell failing on the FIRST try, succeeding on
   the second) was reachable in principle but never observed firing in any real CI run.
   **Fixed** with a new one-shot test hook, `HP_TEST_FORCE_EMBED_DL_FAIL_ONCE=1`, mirroring the
   existing `HP_TEST_FORCE_CONDA_CREATE_NETWORK_FAIL`-style one-shot-then-succeed pattern already
   used for REQ-022's conda-create retry -- deterministically fails ONLY the first download
   attempt (no network touched) and clears itself immediately, so the second attempt always goes
   through for real. `:embed_dl_retry` was restructured to share its "retry vs. give up" decision
   (`if %HP_EMBED_DL_ATTEMPT% LSS 2 (...)`) between the real-failure path and the test-hook path
   via a new shared `:embed_dl_attempt_failed` label, rather than duplicating that logic.
   **Test coverage**: `self.embed.dl.retry` (new, `tests/selfapps_ux_hardening.ps1`), combining
   the new one-shot-fail hook with the existing `HP_TEST_FORCE_EMBED_REAL=1` (same narrow
   `HP_OFFLINE_MODE` hole as the sibling `.real` scenario) so the SECOND, real attempt genuinely
   downloads/extracts/verifies/runs -- asserts both the `[TEST] HP_TEST_FORCE_EMBED_DL_FAIL_ONCE:`
   hook-fired line and the `[WARN] ... retrying once.` line appear, AND that the tier still
   succeeds end-to-end afterward (proving retry-then-succeed, not just retry-then-give-up). Skips
   with `skip=true` in the conda-full lane, same reasoning as `.decline`/`.real`. Registered in
   `docs/agent-ndjson.md`'s row registry per this file's own AGENT DIRECTIVE.

### Item 10 (closed 2026-08-01)

- **Two of the five `PVW_*` super-user override variables (`PVW_PYTHON_EXE`, `PVW_WORKSPACE`) had
   ZERO test coverage of any kind, and ALL FIVE had zero coverage of their invalid-value behavior
   -- found 2026-07-29 while documenting them for `docs/demo-bootstrapper-output.md`'s Part V,
   fixed 2026-08-01.** `PVW_UV_EXE` and `PVW_TARGET_PY` each had real, valid-value CI coverage
   incidental to another test's own purpose; `PVW_CONDA_EXE` had dedicated coverage
   (`self.corrupt.conda.override_exit`); `PVW_PYTHON_EXE`/`PVW_WORKSPACE` had none at all, and no
   test anywhere exercised an INVALID value for any of the five.
   **Fixed** with a new file, `tests/selfapps_pvw_overrides.ps1` (uv lane only, non-gating),
   covering the item's own suggested shape in full: both currently-zero-coverage variables'
   valid-value paths (the cheapest, highest-value gap), plus 2 representative invalid-value
   scenarios (not the full 5x2 combinatorial matrix, per the item's own "2-3 representative cases
   would likely cover the real risk" reasoning) --
   - `self.pvw.python_exe.valid` -- a two-stage test: stage 1 does an ordinary uv bootstrap purely
     to materialize a real, working interpreter; stage 2 is a genuinely fresh scratch directory
     (so the EXE-cache fast path cannot short-circuit past `:after_env_mode_selection`, where the
     override actually applies) running a different stub app with `PVW_PYTHON_EXE` pointed at
     stage 1's interpreter -- confirms the override log line fires and the app runs successfully
     via the borrowed interpreter.
   - `self.pvw.workspace.valid` -- a fresh bootstrap with `PVW_WORKSPACE` set to a custom
     directory -- confirms the debug override log line fires, `Scripts\python.exe` exists at the
     CUSTOM path (not the default `.uv_env`), the default env was never created, and the app
     still runs successfully from the relocated venv.
   - `self.pvw.python_exe.invalid` -- `PVW_PYTHON_EXE` set to a nonexistent path -- confirms the
     pre-existing interpreter smoke test right after the override
     (`"%HP_PY%" -c "print('py_ok')" ... || (... [WARN] Interpreter smoke test failed
     (continuing). ...)`) absorbs the broken value gracefully, exactly as the original static
     trace predicted -- no uncontrolled crash.
   - `self.pvw.workspace.invalid` -- `PVW_WORKSPACE` set to a path already occupied by a plain
     file (uv cannot create a venv "inside" a file) -- confirms the failure cascades to the SAME
     already-established `:uv_venv_fail` -> conda-create fallback every other uv-venv-creation
     failure in this file already goes through, rather than a raw, unhandled failure. Deliberately
     does NOT require the conda fallback to actually succeed, only that it's reached -- a real
     Miniconda download in this lane is an already-accepted cost (see `self.conda.bothfail`'s own
     precedent).
   All four skip with `skip=true` in the conda-full lane (uv is never the provider there).
   **Remaining invalid-value combinations for `PVW_UV_EXE`/`PVW_TARGET_PY` (and any beyond the
   `PVW_CONDA_EXE` case already covered by `self.corrupt.conda.override_exit`) are deliberately
   NOT built** -- the original finding's own reasoning (the failure-absorption mechanism is
   shared/generic across most of these, so a combinatorial 5x2 matrix would mostly duplicate the
   same proof) still applies; revisit only if a real-world trigger surfaces a gap the
   representative cases above don't actually cover.

### Item 20 (closed 2026-08-03)

- **Postflight briefing should always show the interpreter-run command, not only in the caveat
   branch.** `run_setup.bat`'s `:print_postflight_briefing` previously only printed
   `"%HP_PY%" "%HP_ENTRY%"` inside the caveat-only preamble (EXE verification uncertain/failed),
   never in the shared `:pfb_runapp` section both the clean-success and caveat branches jump to.
   Since `dist\%ENVNAME%.exe` existing at all proves `HP_PY` already worked (PyInstaller needs a
   working interpreter to run), showing the interpreter command is always accurate there, not just
   in the caveat case -- confirmed with the owner directly (2026-08-03 discussion). **Fixed**: the
   line moved out of the caveat-only text into the shared `:pfb_runapp` section so it prints
   unconditionally once, with the now-duplicate caveat mention removed. README.md's REQ-016
   section was updated to describe the new unconditional behavior (previously documented the
   caveat-only behavior as intentional). `docs/demo-bootstrapper-output.md`'s quoted postflight
   panels (Scenarios 4, 15, 32, 33, 34, 35, 37) were all updated to reflect the new line, each
   noting explicitly which lines were "updated to reflect current source" vs. preserved as
   unmodified real-capture evidence, per this repo's sourcing convention.

### Item 21 (closed 2026-08-03)

- **Surface the requirements diff and warnfix install-attempt names on screen.** Two small
   `run_setup.bat` product changes, confirmed as genuine gaps (not just doc-fidelity issues) by
   reading source directly: (1) the pipreqs-vs-`requirements.txt` diff (`fc` output,
   `~pipreqs.diff.txt`) was previously written to file only, never shown on screen; (2) warnfix
   repair installs were previously silent on attempt/success, only naming a package on failure
   (`[WARN] Repair failed: %%M`).
   **Fixed, deliberately simpler than the original sketch (which proposed a curated one-line
   summary of newly-detected packages):** re-derivation during implementation favored the lower-risk
   option -- `type` the existing `fc` output verbatim when a genuine difference exists (detected via
   `findstr /C:"FC: no differences encountered"` on the diff file, `if errorlevel 1` gating the
   `type`), rather than writing new, untested set-difference parsing logic for a curated summary.
   For warnfix, added `[INFO] Attempting to install: %%M` immediately before each per-module
   install call (both the `HP_ENV_MODE=uv` branch's `uv pip install` loop and the conda branch's
   `conda install` loop) and `[INFO] Installed: %%M` in a new `else` success branch alongside the
   existing `[WARN] Repair failed: %%M` failure branch -- same `%%M` for-loop variable, same
   `call :log` mechanism, same nesting depth as the pre-existing failure line, so no new variable
   or delayed-expansion exposure was introduced. `docs/demo-bootstrapper-output.md` was updated to
   show both new behaviors: the warnfix scenario's real capture gained the two new lines with a
   note identifying them as updated-to-reflect-current-source (rest of the panel preserved
   unmodified), and the pipreqs-diff scenario gained an `[Extrapolated Branch]`-labeled example of
   what the console diff looks like when one genuinely exists (the real capture's own
   `requirements.txt` was freshly copied from the auto-detected scan moments earlier, so `fc` finds
   no differences there and the new line never fires in that specific capture).

### Item 22 (closed 2026-08-03)

- **Real, non-simulated end-to-end layered-dependency-chain test.** New CI test
   (`tests/selfapps_layered_e2e.ps1`, `self.layered_e2e.chain`, `cache` lane only, non-gating for
   its first landing) proving the uv-fails-to-conda cascade, warnfix repair (both a genuine
   success AND a genuine failure in the same round), and hidden-import auto-recovery all fire for
   real (not simulated) in one run. Uses three real packages, no `HP_TEST_FORCE_*`/`HP_SKIP_*`/
   `HP_DISABLE_*` flags beyond the unavoidable `HP_TEST_CASCADE_ANSWER=Y`:
   - `pygrib` (the cascade trigger): confirmed via a direct PyPI JSON API query
     (`https://pypi.org/pypi/pygrib/json`) that it ships macOS/Linux wheels for every recent
     CPython but ZERO Windows wheels (deliberately excluded, not merely absent) -- its sdist needs
     the ecCodes/GRIB-API C library a bare CI runner does not have, so `uv pip install` genuinely
     fails to build it. Confirmed via the anaconda.org API
     (`https://api.anaconda.org/package/conda-forge/pygrib`) that conda-forge has real `win-64`
     builds (5 current per-Python-version builds for 2.1.8).
   - **GDAL was the original candidate, researched and REJECTED after further investigation -- a
     genuine near-miss worth recording so it is not re-attempted.** GDAL's Python bindings live
     under the `osgeo` namespace (`from osgeo import gdal`), and PyInstaller's warn file always
     records the top-level import name ("osgeo"), not the actual PyPI distribution name
     ("gdal"/"GDAL"). PyPI hosts a real, always-succeeding DUMMY package literally named `osgeo`
     (`https://pypi.org/pypi/osgeo/json` -- a deliberate typosquat-protection placeholder
     maintained specifically to catch people who mistakenly `pip install osgeo` instead of
     `pip install gdal`), so warnfix's own per-module repair attempt for GDAL would install that
     harmless dummy instead of genuinely failing -- silently defeating
     `:warnfix_cascade_detect`'s Signal B (a REAL recorded install failure, gated on
     `~warnfix_repair_failed.flag`, set only by a genuine per-module install failure). `pygrib`'s
     top-level import name IS its own correct PyPI/conda-forge package name (no namespace
     indirection, no decoy package), so this trap cannot occur. `pygraphviz`, `rasterio`, and
     `fiona` were also considered and ruled out -- all now ship real Windows wheels (confirmed via
     the same direct PyPI JSON API method), so none would reproduce a genuine install failure.
   - `xlrd` (the warnfix-success half of the same repair round): a real PyPI wheel, so once
     genuinely absent (caught up in the same failed bulk install as `pygrib`), warnfix's
     per-module retry installs it successfully -- no `HP_SKIP_PIPREQS` isolation needed (unlike
     `tests/selfapps_warnfix.ps1`'s `real_warnfix` scenario), since warnfix operates on whatever
     the warn file shows as genuinely unresolved regardless of how it got there.
   - `colorama` via `importlib.import_module()` (the hidden-import trigger): already a proven
     real trigger elsewhere (`tests/selfapps_hidden_import.ps1`) -- invisible to warnfix (dynamic
     import), installs fine once cascaded to conda (declared in requirements.txt), but the frozen
     EXE still needs `--hidden-import=colorama` to actually bundle it.
   Lane placement confirmed as researched: NOT `conda-full` (`HP_FORCE_CONDA_ONLY=1` skips uv
   entirely) and NOT `justme-test` (`HP_TEST_FORCE_UV_FAIL=1` fakes uv's absence, simulated).
   `cache` lane matches the original reasoning (uv-first, already carries Miniconda-caching infra
   to amortize the one-time conda install cost this test's own cascade triggers).
   **CORRECTION (superseding the "CONFIRMED by a real CI run" claim originally written here):**
   that claim was wrong, and was itself based on a real verification mistake -- not a fabrication,
   but a genuine failure to check the actual result before writing "confirmed." The GitHub Actions
   step for `self.layered_e2e.chain` (run `30779274430`, cache-lane job `91580880846`, step 61) has
   `continue-on-error: true` (this test is non-gating, see the lane-placement note above), which
   makes GitHub report the step's own `conclusion` as `success` REGARDLESS of the wrapped script's
   real exit code. A later re-check via `get_workflow_job` (during the second CodeRabbit review
   round) reported `conclusion: success` and was taken at face value as proof the test passed --
   without ever opening the step's own raw log to confirm. It did not pass. The real log (pulled
   directly via the workflow run's downloadable log archive, not the truncated `get_job_logs` tail)
   shows `mech1Pass=True mech2Pass=False mech3Pass=False exePass=False ... chainPass=False` and
   ends with `##[error]Process completed with exit code 1.` -- `chainPass` was in fact `False`, not
   `True` as this file previously, incorrectly, claimed. Lesson for future verification of any
   `continue-on-error: true` step in this repo: the step-level `conclusion` field is NOT evidence
   of the wrapped script's own result for such a step -- always read the actual log content.
   **Two hardening fixes applied post-landing, from CodeRabbit review on the same PR:** (1)
   `$mech2Pass`'s original `pygrib`/`xlrd` checks were plain "does this string appear anywhere in
   `$combined`" regexes -- true independently of each other, but not proof the two outcomes
   occurred in the SAME warnfix round the way the prose above already claimed; a future code
   change splitting them across two rounds could keep this test green without the claim actually
   holding. Fixed by scoping those two checks to the substring between the round's own start
   marker (`[REPAIR] missing modules detected; installing and rebuilding.`) and its end marker
   (`[REPAIR] rebuild complete after warnfix.`), plus a new `$warnfixRoundCount -eq 1` check
   proving exactly one round exists (so the slice cannot itself straddle two). (2) workspace setup
   (`Remove-Item`/`New-Item`/`Copy-Item` on `~selftest_layered_e2e\`) ran under the script's own
   `$ErrorActionPreference = 'Continue'` with no failure check -- a failed `Remove-Item` (e.g. an
   AV/indexer lock on a leftover `dist\<env>.exe` from a prior interrupted run) would silently let
   the run reuse stale artifacts and potentially pass for the wrong reason. Fixed with
   `-ErrorAction Stop` on all three calls plus an explicit re-check-and-throw after the removal.

   **Three more hardening fixes, from a SECOND CodeRabbit review round on the same PR -- one of
   which was a real regression introduced by fix (1) above, not caught by the real CI run that
   already passed before this round.** (3) Fix (1)'s own round-scoping matched against `$combined`
   (bootstrap log + `~setup.log` concatenated) -- but every `:log`-emitted line (including BOTH the
   round start/end markers) is written to BOTH streams by `run_setup.bat`'s own `:log` subroutine,
   so matching against their concatenation silently DOUBLE-COUNTED every occurrence. This meant
   `$warnfixRoundCount` would read 2 for a single genuine round, making the new `-eq 1` check
   FALSE on every normal run -- an unconditional regression that the already-passed real CI run
   (item above) never caught, since that run predates this fix. Fixed by matching against
   `$setupText` alone, the same single-source convention `$uvToConda` already used one line above
   it in the same file -- a precedent this fix should have followed the first time. (4) The round
   substring's fallback-to-EOF when no completion marker is found meant an INCOMPLETE round (the
   rebuild itself errored, or the log was truncated) could still count as valid same-round
   evidence if the rest of the log happened to contain both substrings. Fixed by requiring the
   completion marker explicitly -- no marker means no evidence, not "assume the rest of the log is
   the round." (5) Workspace-prep (`Remove-Item`/`New-Item`/`Copy-Item`, see fix (2)) now uses
   `-ErrorAction Stop`, but a genuine failure there would raise a terminating error with no
   `self.layered_e2e.chain` NDJSON row emitted at all, leaving CI with silence instead of an
   explicit failure record. Fixed by wrapping the block in `try`/`catch`, emitting a `pass=false`
   row with the error message before `exit 1` on any workspace-prep failure.

   **Root cause of the actual `chainPass=False` failure, found by reading the real log (see the
   CORRECTION above) instead of trusting the step's own `continue-on-error`-masked `conclusion`.**
   Two independent real runs (job `91580880846` on run `30779274430`, and the equivalent cache-lane
   job on commit `694f325`) both show the identical, fully deterministic sequence: after the
   uv-to-conda cascade (mechanism 1) fires correctly, a SECOND, unplanned warnfix round fires under
   conda and fails on a module named `cStringIO` -- not one of the test's own three declared
   packages -- triggering a SECOND, unplanned cascade (conda to embed) that the test's design never
   anticipated, so mechanism 3 (hidden-import recovery for `colorama`) never gets a chance to fire
   before the run ends in a caveat panel (`~bootstrap.status.json` reads `state=embed_env`, not
   `state=ok`). The exact warn-file line: `missing module named cStringIO - imported by
   xlrd.timemachine (conditional)` -- `xlrd`'s own source (`xlrd/timemachine.py`, its internal
   Python 2/3 compatibility shim) does `try: from cStringIO import StringIO except ImportError:
   from io import StringIO`, a dead code path under any Python 3 interpreter but still flagged by
   PyInstaller's static analysis regardless. `cStringIO` was pure Python 2 stdlib, removed entirely
   in Python 3, and was never a real PyPI/conda package -- warnfix's attempt to `conda install
   cStringIO` was always guaranteed to fail, for every single run, unconditionally. **Fixed** by
   adding `cStringIO` and its bare sibling `StringIO` (identical Python-2-only-stdlib-shim
   property) to `tools/parse_warn.py`'s `SKIP` frozenset -- the same mechanism already filtering
   Unix-only stdlib modules (`posix`, `fcntl`, `grp`, etc.) from the warn file, just a different
   axis (Python-version-only rather than platform-only) sharing the same "guaranteed to never be a
   real installable package" justification. `run_setup.bat`'s `[INFO] warnfix: some modules could
   not be automatically bundled...` log line was extended to mention this second filtered category
   with accurate wording (not folded into the existing "expected on Windows" phrasing, since this
   exclusion has nothing to do with platform). New regression test
   `test_cstringio_skipped_real_xlrd_warn_line` in `tests/test_parse_warn.py` uses the exact warn
   line captured from the real CI log verbatim. Embedded `HP_PARSE_WARN` payload re-synced via
   `tools/sync_payload.py`.

   **cStringIO fix CONFIRMED by a real CI run (run `30875520181`, cache-lane job `91886501141`,
   commit `a095fa9`) -- read directly from the real log, not the step's own masked `conclusion`,
   per the lesson two paragraphs up.** The cascade now fires exactly once and cleanly:
   `mech1Pass=True mech2Pass=True` -- `xlrd` installs on the first warnfix round, `pygrib`
   genuinely fails (still the only real failure, no more spurious `cStringIO` entry), the cascade
   triggers uv-to-conda exactly once (`warnfixRoundCount=1`, `warnfixRoundComplete=true`), and
   conda is selected. This closes the fix's own open question: it behaves exactly as predicted.

   **A SEPARATE, previously-unreached bug surfaced once mech1/mech2 started passing, keeping
   `chainPass=False` for a new reason.** Under conda, `pygrib` (with its real conda-forge win-64
   build, `pygrib-2.1.8-py314h7badd63_0`) installs successfully and PyInstaller's build itself
   succeeds, but the build log shows `WARNING: Library not found: could not resolve
   'eccodes.dll', dependency of '...\pygrib\_pygrib.cp314-win_amd64.pyd'` -- PyInstaller's static
   analysis bundles the Python extension module but not its native DLL dependency (`eccodes`, a C
   library `pygrib`'s compiled `_pygrib` extension links against, itself a separate conda-forge
   package that IS installed in the env but whose DLL PyInstaller never discovers/copies). The
   frozen EXE then fails at runtime with `ImportError: DLL load failed while importing _pygrib:
   The specified module could not be found.` -- a missing-native-library error, not a
   `ModuleNotFoundError` for an installed Python module, so `--hidden-import` auto-recovery
   correctly declines to attempt anything (see "--hidden-import auto-recovery must stay STRICT" in
   `docs/agent-lessons-learned.md` -- this is exactly the class of failure that mechanism is NOT
   supposed to touch). `mech3Pass=False` (`hiddenAdding=false, hiddenRecovered=false`) reflects
   this correctly -- colorama's own hidden-import recovery is never reached because the run fails
   before mechanism 3 gets a chance to matter, not because mechanism 3 itself is broken.
   **Not yet fixed or filed as a dedicated backlog item as of this entry** -- a real fix (e.g.
   `--collect-binaries=pygrib` or an explicit eccodes DLL copy step) needs its own scoped
   investigation, not a same-loop patch on top of the cStringIO fix; the test remains `pass:false`
   and non-gating (`cache` lane, `continue-on-error`) in the interim, so no CI lane that gates PR
   merges is affected.

### Item 23 (closed 2026-08-04)

- **A genuine (non-test) conda-create failure during a REQ-009 cascade re-entry did not restore
  the previous working build via `HP_CASCADE_SAVED_PY`, unlike every other cascade-target
  failure.** Found via a CodeRabbit review finding on PR #412, verified by reading the source
  directly. `:try_conda_create`'s own failure label (`:conda_create_failed`) does NOT hard-fail
  immediately -- it first calls `:handle_conda_failure`, the same linear embed/venv/system
  fallback chain the ORIGINAL (non-cascade) conda-create failure path already relies on; if any
  of those tiers succeeds, `HP_ENV_READY` is set and control correctly `goto
  :after_env_mode_selection`. Only when `:handle_conda_failure` ALSO exhausts every tier does
  `:conda_create_failed` fall through to `call :die`, and only then did the actual bug surface:
  `:die` returns via `exit /b` (subroutine return, not a process halt; see
  `docs/agent-lessons-learned.md`'s `:die` entry), so execution fell straight through past it
  into `:conda_create_done`, which sets `HP_PY=%CONDA_PREFIX%\python.exe` and checks `if not
  exist "%HP_PY%"` -- true in this case, so it retried the identical `:handle_conda_failure`
  chain a second time (redundant, since nothing changed) before a second `call :die`, after which
  execution again fell through, now carrying a genuinely broken `HP_PY` into whatever code
  followed. Neither fall-through ever routed through `:after_cascade_decision` (the label every
  OTHER cascade-target failure -- `:cascade_conda_unavailable`, `:cascade_embed_unavailable`,
  `:cascade_venv_unavailable`, `:cascade_system_unavailable` -- correctly uses, logging `[WARN]
  ... unavailable; keeping current build.` and restoring `HP_CASCADE_SAVED_PY` into `HP_PY` so
  the bootstrap gracefully continues on the PREVIOUS successful build, e.g. uv, if cascading
  uv-to-conda). `:try_conda_create`'s failure handling had no cascade-context-awareness at all --
  it behaved identically whether this was the very first creation attempt (where there is no
  earlier build to restore, so eventually hard-failing is correct) or a `:cascade_from_uv`
  re-entry (where `HP_CASCADE_SAVED_PY` holds a known-working uv build that never got restored).
  **Fixed** by inserting `if defined HP_CASCADE_SAVED_PY goto :cascade_conda_create_failed`
  immediately before both `call :die` fall-through sites (`:conda_create_failed`'s own line and
  the companion `python.exe`-missing check inside `:conda_create_done`), and adding a new
  `:cascade_conda_create_failed` label mirroring the existing sibling template exactly -- logs
  `[WARN] REQ-009: cascade target conda create failed; keeping current build.` and `goto
  :after_cascade_decision`, deliberately never calling `:die` (that label's own restore logic
  only works correctly when `HP_BOOTSTRAP_STATE` is left as whatever it already was -- the prior
  successful build's `ok` -- not overwritten to `error`). `HP_CASCADE_SAVED_PY`-definedness is a
  safe signal to distinguish "first attempt" (never defined) from "cascade re-entry" (always
  defined by `:provider_cascade` before dispatching to `:cascade_from_uv`, the only cascade
  source that can reach `:try_conda_create`).
  **New regression test, forcing a GENUINE (not `HP_TEST_FORCE_CONDA_FAIL`-style simulated)
  failure through the real create/retry code path** -- `tests/selfapps_cascade_conda_create_fail.
  ps1` (uv lane, non-gating, `self.cascade.conda_create_fail`; see `docs/agent-ndjson.md` for the
  full assertion list). New hook `HP_TEST_FORCE_CONDA_CREATE_BOTH_FAIL=1` (distinct from the
  existing `HP_TEST_FORCE_CONDA_CREATE_NETWORK_FAIL`, which only fails the first attempt then
  clears itself so the retry can genuinely succeed) persists through both the initial attempt and
  the retry, so `:conda_create_failed` is reached deterministically without depending on real
  network conditions. Combined with `HP_TEST_FORCE_EMBED_FAIL=1`/`HP_TEST_FORCE_VENV_FAIL=1`/
  `HP_TEST_SYSCON_ANSWER=N` to exhaust `:handle_conda_failure`'s own fallback chain so the fix's
  new check is actually reached. Placement is load-bearing: wired into `batch-check.yml`
  immediately AFTER `selfapps_cascade.ps1`'s own step so Miniconda is already cached from that
  step (mirrors `self.conda.bothfail`'s own placement note, opposite direction). `:hp_test_conda_
  fail` (the existing `HP_TEST_FORCE_CONDA_FAIL` test hook) has the identical fallthrough shape
  and reaches the same `:after_env_mode_selection` clear, but is scoped to the FIRST-attempt path
  only -- it was never evidence this gap was already covered by existing tests.
  **Follow-up, same PR (#413), from a CodeRabbit review finding**: the original regression test
  above only exercised `:conda_create_failed`'s own call site (create itself genuinely fails). The
  fix's OTHER call site -- the `if not exist "%HP_PY%"` check inside `:conda_create_done`, reached
  when conda create genuinely SUCCEEDS but the resulting environment is somehow missing
  `python.exe` -- had zero coverage. Closed by adding a `missing_python` scenario
  (`CASCADE_CCF_SCENARIO` env var) to the SAME test file, via a new hook
  `HP_TEST_FORCE_CONDA_MISSING_PYTHON=1` (`run_setup.bat`, `:conda_create_done`) that lets the real
  create succeed and then deletes the `python.exe` it just produced -- genuine success followed by
  a genuinely missing interpreter, not a simulated create failure. Wired as a second CI step
  (`CASCADE_CCF_SCENARIO: missing_python`) immediately after the original, same placement
  constraint (Miniconda already cached from `selfapps_cascade.ps1`). See `docs/agent-ndjson.md`'s
  updated `self.cascade.conda_create_fail` entry for the full two-scenario assertion list,
  including the message-occurrence-COUNT technique used to distinguish "handle_conda_failure
  logged the failure once, as expected" from "the old :die fall-through regression is back"
  (both scenarios' own failure messages are logged once by `:handle_conda_failure` regardless of
  outcome; a second occurrence would come only from `:die`'s own separate echo).

### Item 13 (closed 2026-08-01)

- **`self.warn.longpath`'s own real CI run showed an INCONCLUSIVE result (`ranBootstrap:false`),
   yet the test still reported an overall pass -- found 2026-07-29 while documenting the
   path-length pre-flight guard for `docs/demo-bootstrapper-output.md`'s Part VI, Scenario 24,
   root-caused and fixed 2026-08-01.** The original finding's NDJSON row (run `30328748330`,
   `real` lane) read `warnFound: false, ranBootstrap: false, pathLen: 312`. **Root cause
   (`tests/selftest.ps1`'s long-path scenario)**: `$lpRanBootstrap` is only set `$true` right
   after the `cmd /c "call run_setup.bat ..."` line executes without PowerShell itself throwing;
   the surrounding `try { Push-Location $longDir; ... } catch { $lpRanBootstrap = $false }` means
   a `Push-Location` failure (thrown BEFORE `cmd /c` is ever reached) lands in the catch block
   with `$lpRanBootstrap` still at its initial `$false`. `Push-Location` throws here because
   default GitHub-hosted Windows runners do not have `LongPathsEnabled` turned on, so
   PowerShell's own CWD-navigation cannot enter a >260-char directory at all -- `run_setup.bat`'s
   own long-path guard is never reached, genuinely never confirming the WARN fires.
   **Confirmed PERSISTENT, not a one-off**: a second real CI run on PR #410 (months after the
   original finding) showed the byte-identical signature (`ranBootstrap:false, warnFound:false,
   pathLen:312, pass:true`) -- same runner limitation, same scratch-path length, same outcome.
   **Fixed**: `$lpPass`/the NDJSON row now distinguish three outcomes instead of two --
   bootstrap ran and the WARN fired (real pass/fail on `$lpWarnFound`/`$lpExit`), bootstrap could
   not even be attempted but the scratch path was verified long enough (now reported as
   `skip=true, reason='runner-cannot-navigate-long-path'` rather than a plain, overstated pass --
   mirrors this repo's established skip pattern for "infra could not reach the code path under
   test," e.g. the conda-not-installed-uv-first pattern in `docs/agent-interconnect.md`), or the
   scratch path itself was not built long enough (a genuine test-setup bug, still a hard FAIL).
   `docs/demo-bootstrapper-output.md`'s Scenario 24 was already correctly labeling the WARN text
   `[Extrapolated Branch]` for this exact reason -- no change needed there, since this fix only
   makes the NDJSON row's own `pass`/`skip` fields honestly reflect what the earlier investigation
   had already concluded from source.

### Item 27 (closed 2026-08-07)

- **`tools/exe_hint_rerun.ps1`'s `taskkill /F /T /PID` process-tree kill showed real, correlated
   slowness across THREE independent CI runner VMs in one real Windows run, 2026-08-07 -- escalated
   to a GATING lane, so fixed the same day rather than deferred further.**
   `tests/test_exe_hint_rerun.py::UnconditionalKill::test_hang_after_output_is_ALSO_killed_unlike_
   exe_smokerun` failed on 3 of 8 lanes (`uv`, `contract-uv` non-gating; `real` **gating**) on a
   commit that touched neither the test nor the helper script (confirmed via `git log`/`git diff
   origin/main`) -- the other 5 lanes, including `conda-full` (the other gating lane), passed the
   identical suite on the identical commit. All three showed the same direction of failure:
   `contract-uv` hit a hard `subprocess.TimeoutExpired` after the test's outer 60s budget (kill
   never completed in time); `uv` hit `AssertionError: 50.641... not less than 45`; `real` hit the
   identical signature, `AssertionError: 48.437... not less than 45` -- kill eventually completes,
   just 40-60s later than a 500ms test deadline. Once a gating lane was hit, the item's own former
   "do not speculatively rewrite on a single run's evidence" caveat no longer applied (three
   correlated occurrences, one of them merge-blocking) -- **fixed same day**: both previously-
   unbounded waits in the post-kill sequence (`& taskkill.exe ...` itself, launched via the
   blocking `&` operator with no way to bound it; and the trailing `$p.WaitForExit()` with no
   argument right after) are now bounded to 5000ms each, via `taskkill.exe` running through its own
   `System.Diagnostics.Process` object instead of `&`. See `docs/agent-lessons-learned.md`'s "A
   third bounded-launch helper exists" entry for the full mechanism trace and the fix detail. The
   root cause (taskkill.exe itself vs. the trailing `WaitForExit()` vs. both) was never isolated on
   a real Windows host, since none was available; the fix bounds both defensively rather than
   pinpointing one. **Confirmed on both gating lanes post-fix** (commit `f106f78`, run
   `31196980168`): `real` (job `92928320716`) and `conda-full` (job `92928320698`) both came back
   `conclusion: success`, full pytest suite included -- the same runner-contention class did not
   recur on either gating lane's re-run, closing this item.

### Item 24 (closed 2026-08-07)

- **PyInstaller does not bundle `pygrib`'s native `eccodes.dll` dependency under the
  conda provider, so the frozen EXE fails at runtime even though the build itself succeeds.**
  Found via `self.layered_e2e.chain`'s real CI evidence (run `30875520181`, cache-lane job
  `91886501141`) once Item 22's cStringIO fix let the test reach this far for the first time --
  see that item's own closed-backlog entry for the full mechanism trace. `pygrib`'s conda-forge
  build (`pygrib-2.1.8-py314h7badd63_0`) links its compiled `_pygrib.cp314-win_amd64.pyd`
  extension against `eccodes.dll`, a separate native C library shipped by its own conda-forge
  package (`eccodes-2.48.0-h3bec8ca_0`, present in the env) -- PyInstaller's static analysis
  bundles the Python extension module itself but never discovers or copies that DLL dependency,
  so the build succeeds (with only a `WARNING: Library not found: could not resolve
  'eccodes.dll'...` note) and the frozen EXE then fails immediately at runtime with `ImportError:
  DLL load failed while importing _pygrib: The specified module could not be found.` This is a
  missing-native-library failure, not a missing-Python-module one -- `--hidden-import`
  auto-recovery correctly never attempts anything here (see "--hidden-import auto-recovery must
  stay STRICT" in `docs/agent-lessons-learned.md`), since that mechanism is deliberately scoped to
  `ModuleNotFoundError` only and this is a different failure class entirely.
  **Practical impact:** keeps `self.layered_e2e.chain` at `pass:false` (`chainPass=False`) even
  though the two mechanisms it was originally designed to test (REQ-009 cascade, warnfix
  success/failure) now both genuinely pass. The test is `cache`-lane-only and non-gating
  (`continue-on-error`), so this does not block any lane that gates PR merges.
  **Full PRD at `docs/prd-conda-native-dll-bundling.md`.** Requirement 1's own CI-only experiment
  (`tests/selfapps_gribapi_hook_probe.ps1`, PR #415, merged 2026-08-04) empirically confirmed the
  "does an existing upstream hook already solve this for free" question negative: forcing
  `--hidden-import=gribapi` did NOT make `hook-gribapi.py` bundle `eccodes.dll` for a pygrib-only
  build (`self.gribapi_hook_probe.hidden_import`, `details.conclusive=true`,
  `details.hiddenImportHelped=false` -- both the control and forced-hidden-import builds showed
  identical `bundledDll=false`/`exeExit=1`/`dllLoadFailed=true`), matching the PRD's own updated
  Finding 1 expectation (`pygrib`/`gribapi` are architecturally independent bindings to the same C
  library). **Requirements 2-6 now implemented** (this session, same day): `:dll_bundle_recover` in
  `run_setup.bat` (new subroutine, called from `:run_entry_smoke` right before `:run_exe_smokerun`)
  reacts to PyInstaller's own build-time `WARNING: Library not found: could not resolve 'X.dll'`
  line (Requirement 2's chosen design -- build-time, not runtime, to skip a guaranteed-failing
  smoke-test cycle), mirrors `:hidden_import_recover`'s bounded-iteration/tried-list shape
  (Requirement 3, 3-iteration cap), is gated to `HP_ENV_MODE=conda` for the actual
  `--add-binary`/`Library\bin` glob action (Requirement 3), carries the identical
  `HP_NUITKA_FALLBACK_USED` early-exit guard `:hidden_import_recover` already has (Requirement 6),
  and is built GENERAL rather than `eccodes`-hardcoded (see `docs/open-questions.md`'s former item
  1, now resolved below) -- the new `tools/dll_bundle_scan.py` (`HP_DLL_BUNDLE_SCAN` payload)
  parses whatever DLL name PyInstaller's own warning names via regex, not a fixed string, and
  double-gates on the DLL actually existing under the conda env's `Library\bin` (recursively, since
  `hook-gribapi.py` itself nests `eccodes.dll` under a package-named subfolder there on Windows).
  `tests/test_dll_bundle_scan.py` (34 tests at this point, growing to 37 once finding (13)'s
  `HpPyDirArgvQuoting` class is added below) covers the warning parse, the tried-list guard, the
  double-gate, the byte-offset log-tail read (so a stale warning from an earlier run in the same
  persistent `~setup.log` is never re-detected), the `--detect` mode, and the embedded-payload sync.
  **A CodeRabbit review pass caught 4 genuine bugs in the first-shipped version, all fixed same
  day**: (1) detection itself was gated on `HP_ENV_MODE=conda`, silently defeating the PRD's own
  "provider-agnostic detection" design -- fixed by moving detection (a `--detect` CLI mode) before
  both the conda and Nuitka gates; (2) the tried-list was accumulated via an unquoted batch
  variable expanded on the scan command line, which a DLL basename containing a space or `&` would
  corrupt or split -- fixed by routing it through a file (`~dll_bundle_tried.txt`, appended via
  `type ... >>`, never through `%VAR%`-expanded command text); (3) `main()` stopped at the first
  candidate that failed the `Library\bin` lookup instead of trying the next one -- fixed with a
  loop that skips unresolvable candidates; (4) the "Native-DLL bundling complete" log line could
  fire even after a genuine rebuild failure, since `HP_DLL_ITER GEQ 1` is true on both the success
  and failure paths -- fixed with an explicit `HP_DLL_FAILED` flag (mirroring the exact bug class
  already fixed once before for the warnfix-triggered rebuild, see
  `docs/agent-interconnect.md`'s "AV-Safe Build Path Tier A" section). Separately, the FIRST real
  CI run of this implementation failed all 8 lanes on a genuine bug in the test file itself, not
  the batch logic: `tests/test_dll_bundle_scan.py` wrote fixture files via `Path.write_text()`,
  which performs platform newline translation (`\n` -> `\r\n`) on Windows but not Linux -- the
  exact-string-equality assertions in the `ReadTail` test class passed locally (Linux sandbox) and
  failed on the real Windows runner. Fixed by switching every fixture write in that file to
  `Path.write_bytes(text.encode("utf-8"))`, which never translates.
  **A second CodeRabbit review pass caught 2 more genuine findings, both fixed same day**:
  (5) `HP_DLL_DETECTED`/`HP_NEXT_DLL`/`HP_NEXT_DLL_PATH` (all derived from PyInstaller's own
  warning text, which can legally contain `&`/`|`/`<`/`>`) reached `:log`'s UNQUOTED echo -- an
  already-documented hazard class in this repo (see `docs/agent-lessons-learned.md`'s ":log
  echoes UNQUOTED" entry) this loop had not yet been checked against; fixed with display-only
  `_SAFE` sanitized variables used only in `:log` calls, leaving every functional use of the raw
  value (tried-file byte-copy, quoted `--add-binary` argument) untouched; (6) the loop's
  detected/skipped/repaired/unlocatable/failed outcomes reached only `:log`'s console text, with
  no machine-readable record -- fixed with a new `:emit_dll_bundle_row` subroutine emitting NDJSON
  id `self.dll_bundle.recover` from all 6 outcome points, pulling the DLL name/provider/iteration
  via `[Environment]::GetEnvironmentVariable(...)` inside PowerShell rather than `%VAR%` cmd.exe
  substitution (protecting cmd.exe's own command-line parsing, where `&`/`|` are metacharacters
  even inside a quoted argument). See `docs/agent-interconnect.md`'s DLL-bundling section and
  `docs/agent-ndjson.md` for full detail, including why this row is not yet observed in
  `self.layered_e2e.chain`'s own artifact (that test's isolated sub-bootstrap leaves `HP_NDJSON`
  unset, matching established convention) and relies instead on `tests/harness.ps1`'s new
  `batch.dll_bundle.ndjson` static wiring check.
  **A third CodeRabbit review pass on that same fix caught a 7th genuine bug**: the `_SAFE`
  sanitization from finding (5) stripped `&`/`|`/`<`/`>` but missed that `call :log "..."` triggers
  cmd.exe's OWN second expansion pass on its own command line -- a well-established (if not
  officially documented) `call` behavior -- so a raw `%` or `^` surviving into a `_SAFE` variable
  could still expand an unrelated environment variable (e.g. a crafted `%SOME_SECRET%.dll` warning
  text from an adversarial native extension) into the log, or alter escaping, on that second pass.
  Fixed by extending all three `_SAFE` chains (`HP_DLL_DETECTED_SAFE`/`HP_NEXT_DLL_SAFE`/
  `HP_NEXT_DLL_PATH_SAFE`) with two more substitutions each: `%` (doubled to `%%` in the search
  text, believed at the time to be a standard cmd.exe idiom for matching a literal percent sign in
  a `:search=replace` substitution -- **this belief was wrong, see finding (10) below**) and `^`
  (no doubling needed there). See `docs/agent-lessons-learned.md`'s ":log echoes UNQUOTED" entry
  (new subsection) and `docs/agent-interconnect.md`'s DLL-bundling section for the full mechanism
  trace.
  **Requirement 4 (regression test) extended `tests/selfapps_layered_e2e.ps1`** with a 4th
  mechanism (`mech4Pass`, requiring `dllWarningSeen`/`dllBundling`/`dllBundleComplete`) alongside
  the three it already proved -- this is the acceptance criterion that should finally flip
  `chainPass` to `True` for the first time.
  **A FOURTH CodeRabbit review pass caught 2 more findings, both triaged**: (8) Blinter (a static
  linter, not a real cmd.exe) flagged the `%VAR:%%=_%` doubled-percent idiom from finding (7) as a
  possible "malformed string operation" (rule E021) -- assumed at the time to be a Blinter false
  positive (its pattern matcher not modeling the doubled-`%%` escape), but rather than trust either
  static tool's verdict or this repo's own reasoning about undocumented cmd.exe parsing a fourth
  time, `tests/harness.ps1` gained a NEW gating check (`batch.dll_bundle.pct_sanitizer`) that runs
  the EXACT idiom against a real `cmd.exe` via a live fixture and asserts the observed output --
  settling it empirically rather than by further static reasoning. **Blinter turned out to be
  RIGHT, not a false positive -- see finding (10).** (9) A genuine, still-open correctness gap,
  DEFERRED to Item 25 (below/closed-backlog) rather than fixed in this already-large change: when
  a 4th locatable DLL candidate is found after `HP_DLL_ITER` already hit its 3-iteration cap, the
  loop currently reports `repaired` + "bundling complete" even though that 4th DLL was never
  bundled -- needs a distinct `exhausted` outcome state, mirroring `:hidden_import_recover`'s own
  `self.exe.hidden_import.exhaust` pattern.
  **Real CI evidence, first observed 2026-08-07**: `self.layered_e2e.chain` came back
  `chainPass:false`, but the failure is EARLIER than the DLL-bundling mechanism entirely --
  `mech1Pass:false`, `condaSelected:false`, `statusState:"venv_env"`. Root cause (confirmed via the
  real `~setup.log`/`~layered_e2e_bootstrap.log` artifacts): a genuine, PRE-EXISTING bug unrelated
  to the DLL-bundling loop itself. The `runtime.txt` write-back feature (REQ-004) writes the EXACT
  patch version uv resolved (e.g. `python-3.14.7`) the moment uv's own venv succeeds; when the
  REQ-009 cascade later re-enters targeting conda (because pygrib still fails to build under uv),
  `:after_env_mode_selection`'s re-derivation of `PYSPEC` reads that freshly-written `runtime.txt`
  and forwards `python=3.14.7` verbatim to `conda create` -- but conda-forge's own `python` package
  release cadence is entirely separate from CPython's/uv's, and did not have that exact patch,
  producing `PackagesNotFoundInChannelsError: python=3.14.7` and a hard `conda env create failed.`
  The chain then fell through embed -> venv, never reaching a real conda environment, so pygrib
  was never built and `dllWarningSeen` never fired -- the DLL-bundling loop was never exercised at
  all in this run, regardless of its own correctness. **Fixed**: a new `HP_PYSPEC_WRITEBACK` flag,
  set at all 3 sites where write-back reassigns `PYSPEC` (the `:write_runtime_txt` subroutine plus
  its two inline duplicates), marks a `PYSPEC` value as "self-authored by whichever provider ran
  first," not a genuine user requirement (distinct from `HP_RUNTIME_TXT_PREEXIST`, which only
  tracks the FILE's pre-existence, not whether write-back overwrote it this run). `:try_conda_create`
  now drops the version pin (falls back to its own existing unconstrained `"%PYSPEC%"==""` branch)
  whenever `HP_PYSPEC_WRITEBACK` is set, at both the initial attempt and the transient-retry --
  a REAL pre-existing user pin (`HP_RUNTIME_TXT_PREEXIST` defined) is left untouched.
  **(10) The very first real CI run of `batch.dll_bundle.pct_sanitizer` (finding 8's own live-cmd.exe
  fixture) proved the `%VAR:%%=_%` doubled-percent idiom from finding (7) FALSE, not the Blinter
  flag it was built to double-check.** `details.output` came back `"ECHO is off."` with
  `exitCode:0` -- the substitution silently produced an EMPTY value instead of the expected
  sanitized text, an undocumented cmd.exe parsing quirk this repo's own reasoning got wrong (this
  broke `HP_DLL_DETECTED_SAFE`/`HP_NEXT_DLL_SAFE`/`HP_NEXT_DLL_PATH_SAFE` across essentially every
  CI lane). **Fixed by moving `%`/`^` stripping into PowerShell** (`-replace '%','_' -replace
  '\^','_'` against `[Environment]::GetEnvironmentVariable(...)`, written to a temp file and read
  back via a plain, non-`call` `for /f "usebackq delims=" %%X in (...) do set` -- never a
  delayed-expansion multi-line parse, which this repo bans repo-wide) instead of cmd.exe
  substitution; `&`/`|`/`<`/`>` stripping is unchanged (that part was never wrong). The
  `batch.dll_bundle.pct_sanitizer` fixture itself was rewritten to validate the REPLACEMENT
  mechanism (still a real cmd.exe + PowerShell child-process execution) and additionally proves the
  actual security property end-to-end via a real `call`-based second-expansion-pass check. See
  `docs/agent-interconnect.md`'s DLL-bundling section and `docs/agent-lessons-learned.md`'s ":log
  echoes UNQUOTED" entry for the full corrected trace.
  **(11) Refined further the same day, before any real CI confirmation of finding (10) had even
  landed, in response to a maintainer question plus an independently-converging CodeRabbit
  finding**: a new `HP_PYSPEC_ORIGINAL` snapshot (captured immediately before each of the 3
  write-back sites reassigns `PYSPEC`) now lets `:try_conda_create` preserve a genuine
  user-authored `pyproject.toml`/PEP 723 `requires-python` range across cascade instead of always
  dropping to "no constraint" -- CodeRabbit's own finding. Investigating the maintainer's separate
  "would loosening write-back also help subsequent runs" question turned up that it already does,
  via PRE-EXISTING code unrelated to this fix (`tools/detect_python.py`'s `read_runtime_spec()`
  already truncates any version to major.minor on every fresh read of `runtime.txt`) -- no
  write-side change was needed for that half. Also fixed a genuine, independent, pre-existing bug
  found while making this change: `%PYSPEC%` was used UNQUOTED on both `conda create` command
  lines, so a PEP 440 range containing `<`/`>` would already have corrupted the command even
  before today's session (unrelated to write-back specifically). See
  `docs/agent-interconnect.md`'s write-back/cascade section for the full trace.
  **(12) The PowerShell fix from finding (10) ALSO shipped broken -- caught by the same
  `batch.dll_bundle.pct_sanitizer` fixture's own very next real CI run, `details.output` again
  `"ECHO is off."`.** The replacement text (`-replace '%','_'`) put a lone, unpaired `%` on the
  SAME cmd.exe logical line as the legitimate `%LOG%`/`%TEMP%` reference; cmd.exe pairs `%`
  characters via a left-to-right scan of the whole line regardless of quoting, so the lone `%`
  paired with `%LOG%`'s own opening `%` and everything between them (the entire real replace
  logic) was parsed as one bogus, undefined variable name -- silently deleted, since an undefined
  `%VAR%` collapses to empty text inside a batch file. A sibling block with an EVEN total `%` count
  failed the same way for a related reason: its two lone `%`'s (one per `-replace` call) paired
  with EACH OTHER instead of each pairing with `%LOG%`, deleting an entire intervening
  `Set-Content` call -- proving even parity alone does not establish correct pairing. **Fixed by
  removing every literal `%` from the `-Command` text entirely**: `$pct = [char]37` builds the
  percent character inside PowerShell itself, leaving only the one legitimate, correctly-paired
  `%LOG%`/`%TEMP%` reference on each cmd.exe line -- verified by literally counting `%` occurrences
  per fully-joined logical line after the fix (exactly 2 in every case). The
  `batch.dll_bundle.pct_sanitizer` fixture in `tests/harness.ps1` was updated with the identical
  `[char]37` technique. Static reasoning about cmd.exe's own `%`-pairing/substitution semantics has
  now been wrong THREE separate times in this one code path; the live-cmd.exe fixture is what
  caught the second and third rounds, exactly as it was built to do. See
  `docs/agent-interconnect.md`'s DLL-bundling section and `docs/agent-lessons-learned.md`'s ":log
  echoes UNQUOTED" entry for the full corrected trace.
  **(13) The first REAL `cache`-lane run of the whole feature (2026-08-07) came back
  `chainPass:false` again -- `mech1Pass:true`/`mech2Pass:true` (cascade + warnfix both confirmed
  working for real), but `mech3Pass:false` and `mech4Pass:false`.** `mech4`'s own detail fields
  (`dllWarningSeen:true, dllBundling:false, dllBundleComplete:false`) showed the loop correctly
  DETECTED the `eccodes.dll` warning but never actually bundled it, logging "could not locate a
  matching file under the conda env's Library\bin" -- despite `eccodes=2.48.0=h3bec8ca_0` being
  genuinely installed (confirmed via the run's own `~environment.lock.txt`). **Root cause: an
  EIGHTH bug, a real, deterministic argv-corruption issue, NOT a locate_dll() logic bug.**
  `HP_PY_DIR` (from `%~dpI`) always ends in exactly one trailing backslash; quoted as
  `"%HP_PY_DIR%"` immediately before another quoted argument (the tried-file path) at the
  `~dll_bundle_scan.py` call site, that trailing backslash escapes the closing quote instead of
  closing it (the same general hazard already documented for `findstr.exe` in
  `docs/agent-lessons-learned.md`'s "A single trailing backslash before a closing quote" entry --
  confirmed here as a genuinely general rule, not findstr-specific, since this hit `python.exe`'s
  own argv parser instead) -- silently merging `conda_env_dir` with the tried-file argument into
  garbage, so `os.path.isdir()` fails regardless of whether the real DLL exists. Confirmed by
  downloading the real `eccodes-2.48.0-h3bec8ca_0` conda-forge win-64 package directly and
  inspecting its contents: `eccodes.dll` genuinely ships at exactly `Library\bin\eccodes.dll`,
  precisely where an uncorrupted search would have found it. Deterministic (not flaky) --
  `HP_PY_DIR` always ends in one backslash by construction, so this fired on every single
  conda-provider run since the loop shipped, meaning `chainPass` could never have been observed
  `true` before this fix regardless of anything else being correct. **Also plausibly explains
  `mech3Pass:false` in the same run**: the EXE never got past the corrupted-DLL pygrib import to
  reach colorama's own separate hidden-import gap, so `:hidden_import_recover`'s strict
  `ModuleNotFoundError`-only gate never had a chance to fire (an `ImportError: DLL load failed` is
  a different signature it correctly declines) -- fixing this one bug may unblock both mechanisms
  on the next run, not just `mech4`. **Fixed same day**: `HP_PY_DIR_ARG` (`%HP_PY_DIR%` plus one
  appended backslash, giving an even count before the closing quote) replaces the raw `HP_PY_DIR`
  at this one call site. Verified via a faithful Python simulation of the documented Windows
  `CommandLineToArgvW` algorithm (`tests/test_dll_bundle_scan.py`'s new `HpPyDirArgvQuoting`
  class) rather than a real Windows subprocess repro -- this hazard is Windows-argv-specific and
  cannot be reproduced via a real subprocess on a Linux sandbox at all (`execve` passes argv as a
  real array, no command-line re-tokenizing step to catch a regression in). See
  `docs/agent-interconnect.md`'s DLL-bundling section and `docs/agent-lessons-learned.md`'s
  trailing-backslash entry for the full trace.
  **(14) CONFIRMED FIXED via real CI evidence (commit `45ec269`, `cache`-lane run `31208498606`),
  closing this item.** The fresh `~layered_e2e_bootstrap.log` shows the loop genuinely working for
  the first time: `[REPAIR][DLL_BUNDLE] Bundling native DLL dependency: eccodes.dll (found at
  C:\Users\Public\Documents\Miniconda3\envs\_selftest_layered_e2e\Library\bin\eccodes.dll);
  rebuilding EXE (iter 1/3).` followed by `[REPAIR][DLL_BUNDLE] Native-DLL bundling complete (1
  DLL(s) added); EXE will be re-verified next.` -- `mech4Pass` (`dllWarningSeen`/`dllBundling`/
  `dllBundleComplete`, all matched via `tests/selfapps_layered_e2e.ps1`'s own exact log-text
  assertions) is confirmed `true`. **This closes Item 24's own scope** -- the native-DLL bundling
  gap this item exists to track is genuinely fixed and evidenced. `chainPass` itself is STILL
  `false` on this same run, but for a reason entirely OUTSIDE this item's scope: `mech3Pass`
  (`--hidden-import=colorama` specifically) doesn't fire, because now that the DLL bundling gap no
  longer blocks progress, the EXE gets further and hits a DIFFERENT, deeper gap first -- `pygrib`'s
  own compiled extension needs `numpy` and `packaging` as hidden imports before colorama's own gap
  is ever reached, exceeding what the test's colorama-specific assertion anticipated. This is a
  genuinely new, separately-scoped finding, not a continuation of the DLL-bundling work -- filed as
  its own Active Backlog item rather than reopening this one. See that item for the full trace.

### Item 25 (closed 2026-08-08)

- **`:dll_bundle_recover` reported `repaired` instead of a distinct `exhausted` outcome when a
  locatable DLL candidate was found after the 3-iteration cap was already hit.** Found via a
  CodeRabbit review round on PR #414 (Item 24's own PR), same day as Item 24's real CI diagnosis.
  `:dll_bundle_loop` found the next candidate (`HP_NEXT_DLL`) BEFORE checking
  `if %HP_DLL_ITER% GEQ 3` -- so when a 4th locatable DLL existed, that information was silently
  discarded (the loop just `goto :dll_bundle_recover_done`), and at `:dll_bundle_recover_done`, the
  `if %HP_DLL_ITER% GEQ 1` check read TRUE (3 DLLs were already genuinely bundled), so it emitted
  `[REPAIR][DLL_BUNDLE] Native-DLL bundling complete` and the `repaired` NDJSON state, even though
  a real candidate was left unbundled.
  **Fixed**, in its own dedicated follow-up loop as originally planned (deliberately not folded
  into Item 24's already-large PR): a new `HP_DLL_EXHAUSTED` flag is set in `:dll_bundle_loop`'s
  cap-check branch -- reaching that branch at all already means a real candidate was found (the
  earlier `if not defined HP_NEXT_DLL` early-return rules out the empty case), so setting the flag
  there needs no extra detection logic. `:dll_bundle_recover_done` now checks `HP_DLL_EXHAUSTED`
  BEFORE the `HP_DLL_ITER GEQ 1` "repaired" branch: logs a new
  `[WARN][DLL_BUNDLE] Native-DLL bundling reached its 3-attempt cap with another native-DLL
  dependency still detected...` line (reusing the already-sanitized `HP_DLL_DETECTED_SAFE` from
  `:dll_bundle_recover`'s own entry, so no new sanitize pass is needed) and emits the new
  `exhausted` NDJSON state instead of `repaired`. `exhausted` is `pass:true` under
  `:emit_dll_bundle_row`'s existing `$pass = -not ($state -like 'failed_*')` formula, the same
  treatment as `unlocatable` -- both are informational (the bootstrap itself did not fail, only the
  repair was incomplete); the EXE smoke run afterward remains the actual arbiter of whether the
  still-missing DLL matters at runtime. `HP_DLL_EXHAUSTED` is reset at `:dll_bundle_recover`'s own
  top-of-loop reset block (alongside `HP_DLL_FAILED`) and cleared again at
  `:dll_bundle_recover_exit`, mirroring `HP_DLL_FAILED`'s own cascade-re-entry-safe reset pattern
  so a stale `exhausted` outcome from an earlier `:dll_bundle_recover` call cannot leak into a
  later call's outcome during a REQ-009 provider cascade re-entry.
  `docs/agent-ndjson.md` and `docs/agent-interconnect.md` updated with the 7th state and the full
  mechanism trace; `tests/harness.ps1`'s `batch.dll_bundle.ndjson` extended with the new state
  token and 7th call site (the same "static wiring guard, not runtime execution" coverage already
  accepted for 4 of this subroutine's other states, per that same low real-world trigger rate --
  needs 4+ conda-forge packages under ONE PyInstaller build to each separately need
  `--add-binary`, not yet observed for any real package in this repo's testing -- that made a live
  CI trigger disproportionate effort to build for this specific gap).

### Item 26 (closed 2026-08-08)

- **`ENVNAME` sanitization collapsed `&` (and every other non-word/non-hyphen character) to a
  bare underscore in the built EXE's filename, losing readability -- owner-suggested refinement,
  not a defect.** `ENVNAME` (derived from the project folder name near the top of
  `run_setup.bat`, right after `:define_helper_payloads`) is sanitized via a PowerShell regex
  (`-replace '[^A-Za-z0-9_-]', '_'`) before it becomes both the conda env name and the actual
  built artifact filename, `dist\%ENVNAME%.exe` -- exactly the kind of file a user might rename
  and email to someone. No live bug: `&` was never in the allowed character set, so it already
  collapsed to `_`, never reaching the filename raw -- many tools mishandle a raw `&` in a
  filename (confuses it for URL query-string syntax), and Outlook specifically renders
  `&`-containing filenames oddly in email, but the blanket substitution alone already avoided
  that failure mode categorically, just at the cost of readability (a folder named
  `Sales & Marketing` became `Sales___Marketing.exe`, not `Sales_and_Marketing.exe`).
  **Fixed**: `&` is now special-cased to the bare word `and` immediately BEFORE the blanket
  substitution runs (`run_setup.bat`, the `ENVNAME_SANITIZED` PowerShell one-liner) -- deliberately
  a bare word with no surrounding underscores of its own, since the existing spaces on either
  side of `&` are still converted to `_` by the blanket rule right after, so
  `"Sales & Marketing"` -> `"Sales and Marketing"` -> `"Sales_and_Marketing"` without this
  substitution needing to supply its own separators; matches the backlog's own illustrative
  example exactly. Every other stripped character's behavior is unchanged.
  **Test coverage**: `tests/selfapps_envname.ps1` gained a second scenario
  (`ENVNAME_SCENARIO=ampersand`, `self.envname.ampersand`) alongside its existing leading-hyphen
  case (`self.envname.hyphen`) -- both are real, live CI tests (not simulated), each creating a
  real folder with the hazard character, running `run_setup.bat` with `HP_CI_SKIP_ENV=1` (no
  conda needed, cheap), and asserting the logged `Environment name: ...` line matches the
  expected sanitized form with no leading trace of the original hazard character. Wired as a
  second CI step in `batch-check.yml` immediately after the existing hyphen step, same
  `!cancelled()` gating (any lane, cheap, skip-env). `docs/agent-ndjson.md` updated with the new
  row id.
  **CodeRabbit review round on PR #417 caught 3 real follow-on gaps in this fix, all closed in the
  same PR before merge:**
  1. `&`->`and` is the sanitizer's first 1-to-3-char expansion (every other substitution is
     1-to-1), so an ampersand-heavy folder name could make the sanitized result LONGER than the
     original -- fixed with a 64-char post-substitution truncation
     (`$san.Substring(0, 64).TrimEnd('_', '-')`), ample for a real project folder and well clear
     of Windows/conda length limits for what this value later becomes (`ENV_PATH`,
     `dist\<name>.exe`). Third scenario added (`ENVNAME_SCENARIO=longname`,
     `self.envname.longname`) with an ampersand-heavy folder name that expands past 64 chars
     pre-truncation, asserting both the exact truncated value AND (decoupled from the exact-match
     assertion) the logged name's length is `<=64` -- proving the truncation branch actually ran,
     not just that some 64-char value happened to match by chance.
  2. The empty-after-truncation fallback check, `$san.Trim('_').Length -eq 0`, only trimmed
     underscores -- a separator-only result like `_-` would pass the check (non-zero length after
     trimming just underscores) and reach `conda create -n _-`, a name conda would likely also
     reject. Fixed: `$san.Trim('_', '-').Length -eq 0`.
  3. If the PowerShell sanitization command itself failed to run (missing `powershell.exe`,
     execution-policy lockdown) or emitted no output, `ENVNAME_SANITIZED` stayed undefined and the
     caller silently fell through to the RAW, unsanitized folder name -- defeating the whole guard
     for exactly the failure mode most likely to coincide with a hostile/malformed name in the
     first place. Fixed: fail closed -- `if defined ENVNAME_SANITIZED (...) else (call :log
     "[WARN] ...falling back to 'env'..." & set "ENVNAME=env")`, mirroring the existing
     empty-name-guard fallback used later in the file (`:env_state_check_done`'s
     `if "%ENVNAME%"=="" (...) set "ENVNAME=env"`).

### Item 28 (closed 2026-08-08)

- **`:hidden_import_recover` pairing `--collect-submodules=X` with each `--hidden-import=X` it
  adds (CLAUDE.md's own prior root-cause finding: `pygrib`'s compiled extension needing
  `packaging.version`, a submodule invisible to a bare `--hidden-import=packaging`).**
  Implemented in PR #419 (`:hidden_import_recover` builds a second flag accumulator,
  `HP_PYI_HID_COLLECT`, alongside `HP_PYI_HIDDEN_IMPORTS` -- each loop iteration appends both
  `--hidden-import=X` and `--collect-submodules=X` for the same target, both reaching the same
  PyInstaller rebuild call) and merged same day. See PR #419's own description for the full
  mechanism trace and the log-line-format-change compatibility audit (every existing
  test/doc consumer of `[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=X` matches it as a prefix
  substring, so none needed code changes).
  **CONFIRMED via real CI evidence (merge commit `bd5d4df3`, `cache`-lane run `31256064576`,
  `~selftest_layered_e2e/~layered_e2e_bootstrap.log` and `~setup.log`), closing this item.** The
  paired-flag mechanism fired for real, twice, in the first post-merge run:
  `[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=numpy --collect-submodules=numpy; rebuilding EXE
  (iter 1/3).` then, after a genuine `ModuleNotFoundError: No module named 'pyproj'` on the next
  smoke run, `Adding --hidden-import=pyproj --collect-submodules=pyproj; rebuilding EXE (iter
  2/3).` -- confirming the fix works for a real target (`pyproj`) never previously observed in
  this chain, not just the originally-investigated `packaging` case (which this particular run
  did not hit at all, plausibly due to a package-version difference in the conda solve changing
  pygrib's own import order -- not independently confirmed, and immaterial to the fix's own
  correctness: what matters is that the strict gate fired and the paired flags were both applied
  whenever it did).
  **`chainPass` itself is STILL `false` on this same run, but for a reason entirely OUTSIDE this
  item's own scope**: now that `--collect-submodules=pyproj` bundles `pyproj`'s own compiled
  extensions for the first time, those extensions (`list`, `database`, `_version`,
  `_transformer`, `_sync`, `_network`, `_geod`, `_crs`, `_context` -- all 9 confirmed via the
  rebuild's own PyInstaller build-log warnings) surface a NEW native-DLL dependency
  (`proj_9.dll`) that could not have been detected any earlier than this exact rebuild, and the
  existing `:dll_bundle_recover` mechanism (Item 24) only ever runs once, before the very first
  smoke attempt -- it never gets a chance to react to a DLL warning introduced by a LATER
  `:hidden_import_recover` rebuild. This is a genuinely new, one-level-deeper gap, not a
  continuation of this item's own scope -- filed as its own Active Backlog item (Item 29) rather
  than reopening this one, mirroring the exact same "each fix reveals the next layer" pattern
  that originally produced this item out of Item 24's own closure.

### Item 29 (closed 2026-08-08)

- **`:dll_bundle_recover` never re-scanned for native-DLL warnings surfaced by a LATER
  `:hidden_import_recover` rebuild -- only the very first build, before any hidden-import
  iteration, was ever checked.** Found via the first real CI confirmation of Item 28's own fix
  (merge commit `bd5d4df3`, `cache`-lane run `31256064576`,
  `~selftest_layered_e2e/~layered_e2e_bootstrap.log` and `~setup.log`). Item 28's fix was confirmed
  working exactly as designed: that run's hidden-import loop correctly added
  `--hidden-import=numpy --collect-submodules=numpy` (iter 1/3), then, after the next smoke run
  failed with a genuine `ModuleNotFoundError: No module named 'pyproj'`, correctly added
  `--hidden-import=pyproj --collect-submodules=pyproj` (iter 2/3) -- the paired-flag mechanism
  fired for real, for a target (`pyproj`) never previously observed in this chain.
  **The NEW blocker that run hit**: the iteration-2 rebuild's own PyInstaller build log showed 9
  fresh `WARNING: Library not found: could not resolve 'proj_9.dll'` lines, one for each of
  `pyproj`'s compiled extensions (`list`, `database`, `_version`, `_transformer`, `_sync`,
  `_network`, `_geod`, `_crs`, `_context`) -- these `.pyd` files were never part of the bundle
  before `--collect-submodules=pyproj` (Item 28's own fix) pulled them in for the first time, so
  this native-DLL gap could not have been detected any earlier than that exact rebuild. The final
  EXE's own captured stderr confirmed the runtime consequence:
  `ImportError: DLL load failed while importing _context: The specified module could not be
  found.` -- `mech3Pass` (`hiddenAdding`/`hiddenRecovered`, scoped specifically to `colorama`'s own
  hidden-import gap) stayed `false` because the chain never reached colorama at all; `chainPass`
  stayed `false` for the same reason. `mech4Pass` (the `eccodes.dll` bundling Item 24 fixed) was
  unaffected and still passed -- confirming this was a genuinely NEW, one-level-deeper gap, not a
  regression of anything already fixed.
  **Root cause**: `:dll_bundle_recover` was called exactly once, from `:run_entry_smoke` right
  before the FIRST `:run_exe_smokerun` call (see `docs/agent-interconnect.md`'s "Conda native-DLL
  bundling repair loop" section) -- a deliberate design choice at the time (react to a build-time
  warning instead of waiting for a runtime failure, see that section's "Detects at BUILD time, not
  runtime" note), but it did not anticipate a LATER rebuild -- one triggered by
  `:hidden_import_recover`'s own loop, itself reacting to a runtime `ModuleNotFoundError` -- ever
  introducing a NEW native-DLL warning of its own. `proj_9.dll` was never checked because the
  single `:dll_bundle_recover` call had already run and exited (having found and bundled
  `eccodes.dll`) long before `pyproj` was ever added to the build.
  **Implemented 2026-08-08, option (a)**: `:run_exe_smokerun`'s flow now calls
  `:dll_bundle_recover` a SECOND time immediately after `:hidden_import_recover`'s first call
  returns, and, if that second call actually bundled something (a new `HP_DLL_REPAIRED` flag,
  reset at `:dll_bundle_recover`'s own entry and set only in its genuine "repaired" branch),
  gives `:hidden_import_recover` one more bounded pass too -- needed because a DLL fix can unblock
  a package whose OWN hidden-import gap was previously unreachable (exactly
  `self.layered_e2e.chain`'s own shape: colorama's gap is only reached once `pyproj`'s DLL is
  fixed). Deliberately not chained further than this one extra round each: a third pass risks an
  unbounded repair cascade for a pathological dependency tree, and a case ever found needing more
  is its own future backlog item, not solved speculatively here.
  **Two real, cross-call state-leak bugs were found and fixed while implementing this** -- both
  are the same class of bug this subsystem has hit before (a fix silently dropped by a LATER
  rebuild that doesn't carry it forward), just now occurring ACROSS two calls to the SAME
  subroutine rather than between two DIFFERENT ones: (1) `:dll_bundle_recover` unconditionally
  reset `HP_PYI_DLLBIND=` at the top of its own per-call bundling section, which would have
  silently wiped an EARLIER call's own accumulated `--add-binary` flags before a second call's
  rebuild ever ran; fixed by moving the reset to `:run_entry_smoke`'s own once-per-fresh-build-
  attempt initialization. (2) `:hidden_import_recover` had the IDENTICAL bug for
  `HP_PYI_HIDDEN_IMPORTS`/`HP_PYI_HID_COLLECT`, at both its entry and its own exit trailer; fixed
  the same way. Also threaded `%HP_PYI_HIDDEN_IMPORTS% %HP_PYI_HID_COLLECT%` into
  `:dll_bundle_recover`'s OWN rebuild command (the mirror-image of the fix Item 28 already applied
  in the other direction). Static regression guard added: `tests/harness.ps1`'s
  `batch.dll_bundle.second_pass` check.
  **Refined the same day per a CodeRabbit review round on PR #421** (three findings, all
  addressed): (1) the second `:dll_bundle_recover` call is gated on a new `HP_HIDDEN_REPAIRED`
  flag (same reset-at-entry/set-only-on-genuine-rebuild shape as `HP_DLL_REPAIRED`), skipping a
  pointless re-scan when the first `:hidden_import_recover` call did no rebuild at all; (2)
  `:hidden_import_recover`'s own loop now advances `HP_LOG_SIZE_BEFORE` right before EACH of its
  own rebuilds, mirroring `:dll_bundle_loop`'s identical pattern, narrowing the second pass's scan
  window to just the LAST hidden-import rebuild's output; (3) a genuine functional bug -- the
  caller had `if "%HP_EXE_EXIT%"=="0" goto :smokerun_ok` immediately after the first
  `call :hidden_import_recover`, which skipped the entire second-pass block whenever that call's
  own rebuild happened to make the EXE exit 0, defeating the whole premise of build-time DLL
  detection for exactly the scenario this item exists to catch. Fixed by removing that early
  goto entirely (the block below is already correctly self-gated on `HP_HIDDEN_REPAIRED`, and the
  genuine final success check is unchanged right after the whole block). A companion Minor
  finding fixed `tests/harness.ps1`'s own `$hiLogSizeAdvance` check, which was a whole-file
  `-match` that stayed `true` even if the new line inside `:hidden_import_recover` were deleted
  (the identical text already exists elsewhere in the file) -- scoped to a regex-extracted
  `:hidden_import_recover` body instead.
  **CONFIRMED via real CI evidence (PR #421 merge commit `dcfce1d`, `cache`-lane run
  `31264219121`, `~selftest_layered_e2e/~layered_e2e_bootstrap.log`), closing this item.** The
  exact designed sequence fired for real, in order, all in the same run: the first
  `:hidden_import_recover` call added `--hidden-import=numpy --collect-submodules=numpy`
  (iter 1/3) then `--hidden-import=pyproj --collect-submodules=pyproj` (iter 2/3); the SECOND
  `:dll_bundle_recover` pass (this item's own new call site) then located and bundled
  `proj_9.dll` (`Bundling native DLL dependency: proj_9.dll (found at ...\Library\bin\proj_9.dll)`);
  with `HP_DLL_REPAIRED` set, the SECOND `:hidden_import_recover` pass then reached and fixed
  colorama's own hidden-import gap (`Adding --hidden-import=colorama --collect-submodules=colorama`);
  the EXE finally verified clean (`EXE verified after hidden-import recovery`, `EXE smokerun:
  exited 0 (ok)`, `[STATUS] Run Status: SUCCESS (Exit Code: 0)`). `self.layered_e2e.chain`'s
  `chainPass` read `true` for the first time (`mech1Pass`/`mech2Pass`/`mech3Pass`/`mech4Pass` all
  `true`), closing the acceptance criterion this item was filed against -- the full uv-to-conda
  cascade, warnfix repair, hidden-import recovery, and native-DLL bundling chain all fired for
  real in one run, each mechanism handing off to the next exactly as designed across three
  successive items (24, 28, 29).

### Item 30 (closed 2026-08-09)

- **Second dedicated compression pass on `docs/agent-interconnect.md` and
  `docs/agent-lessons-learned.md`** (both auto-loaded every session via CLAUDE.md's `@import`
  lines; both already compressed once before, per an earlier pass this item's own filing
  referenced). Read both files in full, then edited paragraph-by-paragraph to tighten verbose
  transitional phrasing, collapse restated setup context, and remove redundant clauses --
  without cutting any fact, code snippet, name, number, or citation. Measured before/after via
  `wc -l -w`:
  - `docs/agent-lessons-learned.md`: 1369 -> 1343 lines, 14261 -> 13804 words (~3.2% word
    reduction). This file had the more compressible content -- several multi-entry "sagas"
    (the async-output-capture rewrite history, the DLL-bundling `%`-sanitizer saga, the
    `exe_hint_rerun.ps1` unbounded-wait investigation) carried real, cuttable scene-setting and
    restated context between entries.
  - `docs/agent-interconnect.md`: 1984 -> 1981 lines, 21039 -> 20991 words (~0.2% word
    reduction). Read in full and edited at the same paragraph-by-paragraph granularity, but
    yielded far less removable text than expected going in: this file is almost entirely a
    dense, one-fact-per-sentence incident/postmortem log (each sentence documents a distinct
    bug, root cause, fix, or CI confirmation), already following its own top-of-file directive
    to "prefer terse, dense phrasing... fragments... where the meaning survives" from the prior
    compression pass. Cutting further would mean removing genuine facts (a specific bug number,
    a commit hash, a test name, a root-cause explanation), which CLAUDE.md's own instruction for
    this item explicitly forbids ("the goal is removing WORDS, not INFORMATION").
  - **Finding worth recording for the next pass**: if `docs/agent-interconnect.md` needs to
    shrink further in the future, word-level tightening (what this pass did) is close to
    exhausted -- the next lever would be structural (e.g. collapsing the DLL-bundling repair
    loop's 9-numbered-bugs narrative into a table of {bug #, symptom, root cause, fix}, or
    splitting the file by feature area so a single session only loads the sections relevant to
    what it's touching), not further sentence-level trimming. Not attempted in this pass --
    flagged here rather than done speculatively, since a structural change to a file this
    heavily cross-referenced (by `docs/agent-ndjson.md`, by inline code comments citing specific
    section names) needs its own dedicated verification that no cross-reference breaks.
  - Verified with the full `tools/run_sanity_sweep.sh` sweep (compileall, pyflakes,
    delimiters, yamllint, actionlint, ASCII sweep extended to cover both edited files, PS parse
    sweep, pytest) before committing -- both files are prose-only edits with no code/test
    changes, so the sweep's role here is confirming no accidental non-doc diff and no stray
    non-ASCII character introduced by an edit.

### Item 31 (closed 2026-08-09)

- **`docs/demo-bootstrapper-output.md` had 7 scenarios below the doc's own 5-quote house-rule
  minimum** (2026-08-08 audit, filed the same day the house rule itself was added -- PR #423).
  Closed across three follow-up PRs, each adding genuine (real-capture or source-derived,
  `[Extrapolated Branch]`-labeled where not independently confirmed) console-output quotes, never
  fabricated ones:
  - **Scenario 40d** (fixed same-day as the audit, in PR #423 itself) -- was 1 line short; added
    the real `[INFO] REQ-016: Post-flight briefing printed.` closing line already used elsewhere
    in Part VIII.
  - **Scenario 25** (pandas/openpyxl heuristic augmentation, PR #424, the worst shortfall at only
    1 real quote) -- added a real bootstrap-console capture from `self.exe.warnfix.real`'s own
    scratch directory in the SAME CI run/job as the scenario's existing evidence, showing the
    heuristic-installed `openpyxl` genuinely bundled and usable in a frozen EXE (`wrote out.xlsx`
    and all) -- 6 new real quotes. Also fixed a pre-existing factual error found while sourcing
    this: `self.exe.warnfix.real` is emitted by `tests/selfapps_warnfix.ps1`, not
    `tests/selftest.ps1` as the doc previously said.
  - **Scenario 23 / Scenario 36** (`HP_PVW_KNOWN_IDEMPOTENT` execute-mode discovery, PR #425) --
    while sourcing more real quotes from the same job log, found and fixed a genuine ordering bug
    in both: the prose claimed the discovery run fires "right after entry selection returns," but
    `run_setup.bat` actually calls `:determine_entry` TWICE (an early, silent pass right after
    provider selection that `:pvw_known_idempotent_run`'s own gate depends on, and a later one,
    after the entire dependency-install phase, that's the one that actually echoes "Chosen
    entry: ..."); the real captured log confirmed discovery fires right after `[BOOT] REQ-009:
    Selected Python provider: UV.`, well before any entry announcement. Both scenarios now quote
    the provider-selection line before and the real "Chosen entry"/"Entry selected" pair after --
    6 quotes each, both now factually correct about the ordering.
  - **"Reactive-only failure hint"** (Part VIII, PR #425) -- its own section title promised
    coverage of "both Tier A and requirement 9's real-build-failure paths" but only ever quoted
    ONE of the two (`:offer_optimized_build`'s failure message). Added the genuinely distinct
    Tier A (`:try_nuitka_tier_a`) failure messages from source (`[Extrapolated Branch]`, since no
    CI run has exercised a real Nuitka compiler failure) -- both call sites' exact literal text,
    including the second, rarer trigger (Nuitka reports success but never produces the EXE) --
    bringing the section to 5 quotes and making it actually cover what its own title claimed.
  - **Scenario 26** (Conda base periodic update, PR #425) -- added the genuinely common "last
    update < 30 days ago" skip branch (a real, deterministic literal string from source, not
    previously documented at all -- more common in practice than the "first install" skip already
    shown, since it's what fires on every ordinary repeat bootstrap within the 30-day window) and
    the update-failure branch's own line (previously only described in prose, not quoted) --
    5 quotes total.
  - **Scenario 41** (Interactive verification: live-tee, activity-aware kill, PR #425) -- added
    the PID-display line and the live-teed program's own real stdout (`hello-from-stub`),
    cross-cited from an EARLIER real capture in the same doc (run `30328748330`, job
    `90179708091`) that already confirmed both as genuine, working console output belonging to
    this exact mechanism -- 5 quotes total.
  A handful of scenarios sitting right at the 5-6 quote line (Scenarios 2, 7, 10, 14, 16, 20, 21,
  22, 27, 39, 40c) were flagged as worth a second pass for margin but were never violations and
  were not part of this item's own closure criteria.

### Item 32 (closed 2026-08-09)

- **Zero-`.py`-files hint for a `.py.txt` (hidden-extension) candidate, REQ-002's empty-repo
  path.** Windows hides known file extensions by default, so a beginner who saves `script.py`
  from a text editor or downloads one from an email attachment can end up with `script.py.txt`
  without realizing it -- the bootstrapper's REQ-002 zero-file path previously printed only the
  generic `Python file count: 0` / `No Python files detected; skipping environment bootstrap.`
  with no hint toward this specific, common cause. Fixed with a new `:check_hidden_ext_hint`
  subroutine, called right after that existing message fires (`PYCOUNT=="0"` branch): a cheap
  `dir /b /a-d *.py.txt >nul 2>&1` existence probe (errorlevel only, no capture) gates two extra
  console/log lines pointing at File Explorer's View tab "File name extensions" setting. Purely
  additive -- never changes `~bootstrap.status.json`'s `state`/`exitCode`.
  - **Deliberately does not echo the matched filename.** A legal Windows filename can contain
    `&`, a live cmd.exe operator once substituted into an unquoted `echo`/`:log` line (see
    `docs/agent-lessons-learned.md`'s ":log echoes UNQUOTED" entry) -- an errorlevel-only
    existence check sidesteps the whole hazard class instead of sanitizing a captured name.
  - Regression test: `tests/selftest.ps1`'s new `self.empty_repo.pytxt_hint` scenario -- a fresh
    scratch dir with only a `hidden_ext.py.txt` file (no real `.py` file), asserting `state ==
    no_python_files`, `pyFiles == 0`, `exitCode == 0` (identical to the plain empty-folder case)
    AND the hint text appears in the bootstrap log. Registered in `docs/agent-ndjson.md`.

### Item 33 (closed 2026-08-09)

- **`reason=` tokens for the PyInstaller/Nuitka Tier A build-exhaustion `:die` call sites**
  (`:run_entry_after_smoke`), a CodeRabbit finding on PR #423 not implemented there since it
  needed its own design pass. Design finding: the three call sites correspond to three genuinely
  distinguishable, non-overlapping trigger conditions (no probing of PyInstaller's own stderr
  needed -- distinguishable purely from which code branch reached `:die`), so each got its own
  token, mirroring the existing `UV_FALLBACK reason=<token>` convention exactly (which already
  has a `reason=test_forced_fail` precedent for the identical "this is a CI test hook, not a real
  failure" distinction):
  - `reason=test_forced_fail` -- `HP_TEST_FORCE_PYINSTALLER_FAIL` simulated the failure; no real
    PyInstaller invocation ever ran.
  - `reason=build_error` -- a genuine PyInstaller invocation returned a nonzero exit code. Real
    code, but not exercised by any deterministic CI hook (same "extrapolated, not tested" status
    as a real Nuitka compiler failure elsewhere in this repo -- see the "Reactive-only failure
    hint" section, Part VIII).
  - `reason=missing_output` -- the build reported success (exit 0) but `dist\<env>.exe` never
    appeared (`HP_TEST_FORCE_OUTPUT_VANISH` in CI; a real AV/indexer deletion in production --
    same underlying condition either way, so the same token covers both).
  - `self.exe.smokerun`'s own NDJSON row turned out not to need a matching change: `:run_exe_
    smokerun` exits immediately (`exit /b 0`, no row emitted) whenever `dist\<env>.exe` is
    missing, so that row is never emitted at all for a total build failure -- there was no row to
    add a `reason` field to. The two `:die` messages' own `reason=` tokens (now in `%LOG%`) are
    the actual legibility improvement.
  - No `tests/harness.ps1` static guard referenced either message string (confirmed via grep), so
    no harness change was needed, contrary to Item 33's own speculation.
  - Updated `tests/selfapps_pyinstaller_fail.ps1`'s `self.exe.build.xfail` scenario to assert the
    expected `reason=` token per sub-scenario (`execfail`/`execfail_runtimefail` ->
    `test_forced_fail`, `output_vanish` -> `missing_output`) in addition to its existing message
    check.
  - Updated `docs/demo-bootstrapper-output.md`'s Scenario 38a/38b real-CI-capture quotes to
    include the new token (spliced from current `run_setup.bat` source, labeled honestly as a
    post-capture splice rather than a fresh capture) so they stay accurate to current source.
  - AGENTS.md's own `reason=` guideline is scoped to CI-lane self-test legibility (avoiding a
    flaky external failure being mistaken for a repo/test regression) -- this change extends the
    same pattern to `run_setup.bat`'s real-user-facing build-failure messages too, since the two
    genuinely differ in actionability (`missing_output` suggests an AV/indexer conflict a user
    could investigate; `build_error`/`test_forced_fail` do not) and the token costs nothing to add.

### Item 34 (closed 2026-08-09)

- **Restructure the three auto-loaded knowledge docs (`docs/agent-interconnect.md`,
  `docs/agent-lessons-learned.md`, `docs/agent-ndjson.md`) around a "distill to the load-bearing
  rule" house rule, moving narrative/provenance out to this file.** Follow-up to the Item 30
  compression pass, which found that further sentence-level trimming was a saturated lever on
  `agent-interconnect.md` specifically (~0.2% word reduction) -- the file's bulk was chronological
  incident-log narrative ("bug found via review, first fix was wrong, second fix was wrong, third
  fix confirmed via CI run N") wearing reference-doc clothes, not restated prose. Shipped as three
  separate loops:
  - **Loop 1 (PR #429):** added the house-rule line to the top of all three auto-loaded docs
    codifying "distill to the load-bearing rule; move the narrative/provenance to this file" as
    the ongoing editing principle, and deduped the two confirmed cross-file duplications: the
    cmd.exe `%`-pairing sanitizer saga told at length in both `agent-interconnect.md`'s
    DLL-bundling section and `agent-lessons-learned.md`'s ":log echoes UNQUOTED" entry (canonical
    home: lessons-learned.md); and the `self.dll_bundle.recover` NDJSON row's mechanism explained
    at length in both `agent-interconnect.md` and `agent-ndjson.md` (canonical home:
    agent-ndjson.md). Zero information loss -- each fact still lives at its one canonical home,
    with a one-line pointer left everywhere else. Net: `agent-interconnect.md` 1981 -> 1918 lines
    (20991 -> 20224 words, ~3.7% reduction).
  - **Loop 2 (PR #430):** moved CLAUDE.md's own "Known Findings" section here verbatim (this
    file's "Known Findings" section, below) -- it was explicitly "diagnosed, no action warranted,"
    verbatim this file's own stated scope, so it didn't belong in the always-loaded file. Also
    fixed every stale "CLAUDE.md's Known Findings" cross-reference across the repo
    (`docs/agent-interconnect.md` x2, `docs/plan-pvw-quickstart.md`, `docs/prd-av-safe-build-path.md`
    x2), plus two genuinely pre-existing stale pointers caught by the same sweep (CLAUDE.md's own
    "Next-pin probe" note wrongly cited "Known Findings" for REQ-AV Tier B's rationale, which
    actually lives in `docs/agent-cold-storage.md`; `tests/selfapps_ux_hardening.ps1`'s `:die`
    comment wrongly cited "Known Findings" for a fact that has always lived in
    `docs/agent-lessons-learned.md`'s ":die" entry). Net: CLAUDE.md 916 -> 775 lines (8186 -> 6496
    words, ~20.6% reduction) -- the largest single cut in the series, since this section was pure
    historical record with zero forward-looking action attached to any entry.
  - **Loop 3 (this pass):** distilled CLAUDE.md's dependency-strategy essay (pipreqs pin
    rationale, pipreqs invocation rationale, the warnfix `SKIP`-set walkthrough) down to the
    load-bearing rule per topic, moving the full multi-paragraph justification to this file's
    "Dependency Strategy Rationale" section (below) -- zero information loss, same pointer
    pattern as Loops 1-2. Trimmed the 6 Bootstrap Architecture Principles in place (no separate
    narrative to move; the compression there was wording-only, cutting redundant clauses while
    keeping all 6 principles and their concrete examples). Table-ified the "run_setup.bat Rules"
    section's 7-payload paragraph list into a 4-column table (payload / decodes-to / purpose /
    canonical source).
  **Deliberately kept "Periodic Maintenance Checks" in CLAUDE.md, NOT moved out** -- owner
  decision: the quarterly Claude Code Remote trigger's own reliability wasn't confirmed at the
  time, so that section staying always-loaded was an intentional fallback until the trigger has
  enough of a track record to be trusted as the sole delivery mechanism. Revisit whether it can
  move out once that track record exists.

### Item 44 (closed 2026-08-14)

- **The Prime-Directive download path serves `run_setup.bat` with broken (LF-only) line endings,
  and cmd.exe's goto/call silently misbehaves on the result.** Confirmed directly: a raw download
  (GitHub's "Raw" button, or a `raw.githubusercontent.com` link) is 447,375 bytes with zero CRLF
  pairs; the same file via a real `git clone` checkout is 452,917 bytes with 5,542 CRLF pairs --
  a delta of exactly one byte per line, matching `.gitattributes`'s own model exactly: `* text=auto
  eol=lf` normalizes the STORED blob to LF regardless of the `*.bat text eol=crlf` override, and
  that override only affects checkout-time conversion, never the blob GitHub serves raw. Every
  natural "just get me the file" path a beginner would take (the Raw button, a
  raw.githubusercontent.com link found via search) hands them a corrupted copy; only `git clone`
  (or any path that performs a real checkout) gets it right.

  **Consequence, confirmed against a real symptom triad from a Windows Sandbox debugging
  session**: cmd.exe resolves `goto`/`call` by relocating to a byte offset associated with the
  target label; an LF-only copy of a ~4700-line file with 129 labels drifts that offset by one
  byte per line crossed, compounding with each jump. This produced exactly what was observed: a
  `goto`/`call` landing on the wrong spot ("the system cannot find the batch label specified" for
  a label that genuinely exists), a `%HP_PY%`-dependent line executing before `HP_PY` was ever
  assigned because an earlier gating block was skipped by the drift (`'""' is not recognized as an
  internal or external command`), and a run that partially completes -- early, purely-sequential
  code runs fine, everything past the first mis-resolved jump does not. No CI lane could catch
  this: every CI checkout goes through `actions/checkout`, which always applies `.gitattributes`'s
  `eol=crlf` conversion, so the broken artifact only ever existed in what a real user downloaded,
  never in what CI tested -- exactly the gap the fix below (and its own regression test) closes.

  **Fix: `run_setup.bat` runs its "LINE-ENDING SELF-CHECK" block before any `goto`/`call`**
  (so the check itself stays reliable even on a
  corrupted copy -- see the file's own "LINE-ENDING SELF-CHECK" header banner; this block
  deliberately predates every `:label` in the file, so no subroutine name exists to cite instead),
  and fails fast
  with a clear, actionable message instead of a silent, partial, undiagnosable run. This does not
  fix the distribution channel itself -- a user can still land on a raw link and get the broken
  file, they just now get told clearly instead of hitting the multi-hour debugging session that
  surfaced this item. See `docs/open-questions.md`'s open item 2 for the maintainer decision on
  whether/how to fix distribution itself (pro/con on the `.gitattributes` options -- a genuinely
  separate, still-open question, not a precondition for this item's own closure), and README.md's
  TL;DR bullet recommending `git clone` in the meantime.

  **CI coverage for the self-check's own three failure branches, closed in the same overall item
  (a second loop, after the mitigation above had already shipped and soaked one review round).**
  Flagged by external review (Codex, citing AGENTS.md's rule that every branch added to
  `run_setup.bat` must have a CI test) as a real gap: a normal Actions checkout only ever exercises
  the CRLF happy path, so a future quoting/errorlevel regression in any of the check's three
  branches -- PowerShell absent from PATH entirely, PowerShell present but the check's own
  invocation fails (`errorlevel 2`), or a genuine LF-only copy of the file -- could have silently
  broken or removed the check with nothing in CI to notice. Closed via three new `HP_TEST_FORCE_*`
  hooks plus `tests/selfapps_lineending_check.ps1` (wired gating into `real`/`conda-full`,
  matching `self.preflight.syntax`'s own precedent for a cheap, provider-agnostic, pure-batch
  preflight test -- see `docs/agent-ndjson.md`'s own section for the row ids and mechanism).
  `HP_TEST_FORCE_NO_POWERSHELL` forces a synthetic nonzero errorlevel right after the real `where
  powershell` call, with no PATH tampering (spawning and hiding a real `powershell.exe` from PATH
  on a shared CI runner was considered and rejected as needlessly risky for zero extra coverage
  value). `HP_TEST_FORCE_LF_ONLY` and `HP_TEST_FORCE_PS_CHECK_FAIL` both redirect `HP_SELF_PATH`
  at something other than the running copy of `run_setup.bat` itself (a synthetic pure-LF sentinel
  file, or a path that does not exist) rather than corrupting the file actually executing -- the
  running copy must stay healthy CRLF to reliably reach and execute the hook logic at all. Pointing
  at a nonexistent path makes the real, unmodified PowerShell command genuinely throw
  (`FileNotFoundException`) and hit its own `catch{exit 2}` branch, exercising the real failure
  path rather than a simulated one. All three hooks and the underlying PowerShell command's exact
  behavior for each case were verified directly against a real PowerShell 7 binary before being
  wired in, not just reasoned about -- this also caught a genuine bug in the test script itself
  before it ever reached CI: an initial draft used PowerShell's `-like "*...*"` for substring
  assertions, which silently mis-evaluates any expected string containing `[`/`]` (its wildcard
  syntax treats brackets as a character class, not literal text) -- exactly the shape of the
  `[ERROR]`-prefixed messages this check emits. Fixed to a plain `.Contains()` before landing.

  **A raw-download-from-the-PR's-own-branch test (fetching the real corrupted bytes via
  `raw.githubusercontent.com` instead of synthesizing them locally) was considered and rejected**
  for the CI-gating test specifically: it would add a real network dependency and fork-branch-
  resolution complexity for no additional coverage on the axis this test actually covers -- the
  DETECTION logic (does the check's own PowerShell command correctly classify pure-LF content as
  invalid), which a locally-synthesized pure-LF file exercises identically to a genuine raw
  download, since what matters to that algorithm is the byte content, not the transport that
  produced it. **This test does not itself execute an LF-only copy of `run_setup.bat` or observe
  real cmd.exe goto/call byte-offset-drift misbehavior** -- the running copy stays healthy CRLF
  throughout every scenario, only `HP_SELF_PATH` (what the check reads) is redirected; that
  separate hazard was established independently, via the original sandbox debugging session's own
  symptom triad (see above), not by this test. This also keeps the new test deterministic and
  gating-lane-appropriate,
  matching this repo's general preference (`self.dl.uv.fallback`/`self.dl.conda.fallback` are the
  only tests in this repo that deliberately hit real external download endpoints, and both are
  non-gating specifically because of that). **Superseded by the distribution-channel fix below**:
  the underlying premise ("`raw.githubusercontent.com` serves LF-only content") was the actual bug,
  not an accepted permanent fact -- see the "Raw-download CRLF distribution fix" entry immediately
  below, which closes `docs/open-questions.md`'s former item 2 and makes this premise false going
  forward. This self-check remains valuable as defense-in-depth regardless (an old cached download,
  a re-saved copy from a non-CRLF-preserving editor, or a future regression could still produce a
  corrupted copy), just no longer the ONLY protection against the distribution channel itself.

### Raw-download CRLF distribution fix (`docs/open-questions.md` former item 2, shipped 2026-08-15)

Closes the maintainer decision Item 44 (above) deliberately left open: `raw.githubusercontent.com`
served `run_setup.bat` with LF-only line endings because `.gitattributes`' `text=auto` normalizes
the STORED BLOB to LF regardless of any `eol=` override -- `eol=crlf` only affects what a real
`git checkout` writes to a working tree, a step raw/blob serving never performs. Confirmed live
before the fix: the git blob had 0 CRLF pairs, 5,626 bare LF.

**Fix, combining former options B and C from the open question's own table (not either alone) --
the maintainer's explicit call, given a real enforcement plan closes option B's stated risk
("shifts ongoing burden onto every future commit... reopens noisy diffs"):**
1. `.gitattributes`: `*.bat`/`*.cmd` changed to `-text` (no git line-ending conversion at all, in
   either direction) -- see `docs/agent-lessons-learned.md`'s new ".bat files: -text, not
   eol=crlf" entry for the full mechanism and the byte-uniformity-enforced-by-tooling tradeoff.
2. `tools/check_crlf.py` (check + `--fix`) is the new enforcement mechanism that replaces git's
   own normalization for these files -- wired into `tools/run_sanity_sweep.sh` and a dedicated,
   independent, immediate (`needs: []`) gating CI job (`crlf-check` in `batch-check.yml`).
3. A contributor-facing warning banner added to the top of all three tracked `.bat` files
   (`run_setup.bat`, `run_tests.bat`, `tests/dynamic_tests.bat`): do not edit via the GitHub web
   editor or a Mac/Linux tool, since that silently strips the CR half of the required CRLF ending.
4. A second, independent distribution point: `batch-check.yml`'s `publish_diag` job now also
   copies (and independently re-verifies via `tools/check_crlf.py`) `run_setup.bat` to the GitHub
   Pages site root on every push to `main`, giving
   `https://mixmansoundude.github.io/Python_vs_Windows/run_setup.bat` as a raw-URL-independent
   fallback -- option C from the open question's table, implemented as defense-in-depth alongside
   option B rather than instead of it.
5. README.md's top-of-file "Just want the file?" callout (new) and its TL;DR bullet (revised) now
   point at the raw link as the primary, expected-to-work path, with the Pages mirror documented
   as the fallback.

**One-time renormalization cost, accepted deliberately**: `git add --renormalize` on the three
affected files changed every line's STORED representation at once (a mechanical, full-file diff,
zero real content change) -- unavoidable exactly once when moving a file that was previously
LF-normalized in storage to `-text`. The actual working-tree bytes were already genuine CRLF the
whole time (the OLD `eol=crlf` checkout-time conversion had already been writing CRLF to disk on
every checkout) -- only the stored blob itself was wrong, confirmed directly before committing:
`git show HEAD:run_setup.bat` (0 CRLF, 5,626 bare LF) versus the working-tree file on disk (5,626
CRLF, 0 bare LF) were already divergent before this fix, for the identical reason Item 44 itself
diagnosed.

**Not pursued**: a GitHub Release with a zip asset (the third option raised alongside B and C) --
explicitly declined per the maintainer's own stated preference for a single-file, non-zip
distribution path; Pages (option C) already gives the same "not subject to `.gitattributes`"
robustness without introducing a zip.

### DLL-specific postflight caveat hint (`docs/open-questions.md` former item 1, shipped 2026-08-15)

Closes the maintainer decision `docs/open-questions.md`'s item 1 left open once
`self.layered_e2e.chain` (`chainPass:true`, PR #421) confirmed the DLL-bundling repair loop for
real: the post-flight caveat panel (`:pfb_caveat`) now surfaces a DLL-specific hint instead of
staying purely generic, using a real, already-computed fact from `:dll_bundle_recover` (CLAUDE.md
Item 24/25/28/29) rather than a guess. See `docs/agent-interconnect.md`'s DLL-bundling section for
the full mechanism (`HP_DLL_HINT_STATE`'s reset/capture contract, the `:pfb_dll_hint` subroutine's
3-bucket dispatch). Regression coverage: `tests/harness.ps1`'s new `batch.dll_bundle.caveat_hint`
static check (verified locally against the real `run_setup.bat` content via a standalone `pwsh`
run of the same regex logic before landing, not just reasoned about).

### Item 51 (closed 2026-08-15)

- **`HP_PIPREQS_RC`'s errorlevel capture in the direct (non-staging) pipreqs path had an
  intervening `set` command between the pipreqs invocation and the `%errorlevel%` read, unlike
  the sibling staging-path capture a few dozen lines below (no intervening command there).**
  Filed as "PLAUSIBLE, NOT CONFIRMED, needs a live-cmd.exe check" -- a high-confidence external
  review settled the underlying cmd.exe semantics question without needing a live Windows
  fixture: a successful plain `set "VAR=literal"` does NOT itself modify `%errorlevel%` in real
  cmd.exe (only a FAILED `set`/`set /a`/`set /p` does), so `HP_PIPREQS_RC` almost certainly was
  already capturing pipreqs's real exit code correctly -- this was very likely never a live bug.
  **Fixed anyway, exactly as the item's own "low-risk regardless of the exact mechanism" note
  recommended**: reordered the two `set` lines at `:pipreqs_direct_done` so `HP_PIPREQS_RC` is
  captured immediately after the pipreqs invocation, before `HP_PIPREQS_LAST_LOG`, matching the
  staging path's own pattern. Zero-risk, closes the cross-call-site inconsistency that made this
  worth filing in the first place, regardless of which side of the semantics question is right.

### Item 45 (closed 2026-08-17)

- **Gate the build/warnfix/repair block on `HP_PY` actually existing, so a failed env-create
  cannot cascade into a doomed PyInstaller build against no real interpreter.** Filed as a real,
  reasoned-from-source concern: `:die` returns via `exit /b`, not a process halt, so a genuine
  env-create failure can fall through into `:run_entry_smoke` with `HP_PY` pointing at a
  python.exe that was never produced.

  **Deep tracing before implementing found the concern was already substantially mitigated by
  prior work, not a live open hole.** `:after_env_mode_selection`'s own interpreter smoke test
  (`"%HP_PY%" -c "print('py_ok')" ... || set "HP_NO_INTERPRETER=1"`, added for CLAUDE.md's former
  Active Backlog item 14) already catches every traced instance of a broken/nonexistent `HP_PY`
  reaching that point -- both the "HP_PY completely undefined" case AND the "HP_PY defined but
  the file does not exist" case (a plain, nonexistent-executable invocation fails with a nonzero
  errorlevel either way) -- and `:preflight_compile` already bails out on `HP_NO_INTERPRETER`
  before `:run_entry_smoke` ever reaches the PyInstaller build call. Traced every reachable path
  into `:run_entry_smoke` (the sole call site, reached only via `:after_env_bootstrap`, itself
  reached only via natural fall-through after `:after_env_mode_selection` for every real,
  non-`HP_CI_SKIP_ENV` user run) and confirmed none of them bypass this smoke test.

  **Genuine gap found: no direct, self-contained regression test existed for the specific call
  path that reaches `:conda_create_done` with a nonexistent `HP_PY`.** `:conda_create_failed`
  can fall through `:die` into `:conda_create_done`, which unconditionally sets
  `HP_PY=%CONDA_PREFIX%\python.exe` even though conda create just failed -- the exact "points at
  a python.exe that does not exist" scenario the item describes. Item 14's own regression test
  (`self.embed.fallback.decline`) uses the `HP_TEST_FORCE_CONDA_FAIL` bypass, which routes
  straight to `:handle_conda_failure` and never touches `:conda_create_done`'s `HP_PY`-setting
  line at all; `self.cascade.conda_create_fail`'s two scenarios are both REQ-009 cascade
  RE-ENTRIES (`HP_CASCADE_SAVED_PY` defined), which route through `:cascade_conda_create_failed`
  instead, also never reaching that line. No existing test reached it via a genuine, first-attempt
  (non-cascade), non-bypassed conda-create failure.

  **Fix shipped**: a direct, explicit guard at the very top of `:run_entry_smoke`
  (`if not exist "%HP_PY%" set "HP_NO_INTERPRETER=1"`, before `:preflight_compile` is even
  called) -- a backstop at the actual point of use, not a fix for a previously-unmitigated hole.
  Value beyond pure redundancy: it also fixes a latent message-framing bug -- without it, a
  broken `HP_PY` that somehow bypassed the upstream smoke test would instead fail
  `:preflight_compile`'s own `py_compile` call and get misreported as a syntax error in the
  user's own code, rather than the honest "no Python interpreter is available" message.

  **New regression test**: `tests/selfapps_entrysmoke_no_interpreter.ps1` (`conda-full` lane,
  gated on `steps.conda_avail.outputs.available == 'true'`, GATING from first landing --
  deterministic and self-contained via `HP_FORCE_CONDA_ONLY=1` + `HP_TEST_FORCE_CONDA_CREATE_
  BOTH_FAIL=1`, no real network dependency for the failure itself, matching
  `selfapps_pipgap.ps1`'s own established self-contained-conda-only pattern). Exercises the exact
  previously-untested path: reaches `:conda_create_done` with a nonexistent `HP_PY`, asserts no
  PyInstaller build is ever attempted, the honest no-interpreter message appears, the old
  fabricated syntax-error message does not, and `~bootstrap.status.json` reads `state=error` with
  a graceful `exit 0`. New static check `batch.entrysmoke.no_interpreter_guard`
  (`tests/harness.ps1`) confirms the guard line exists between the `:run_entry_smoke` label and
  its first `call :preflight_compile`, verified via a standalone `pwsh` probe (including a
  negative control) before landing. See `docs/agent-ndjson.md`'s own entry for the full row
  schema and reasoning.

### Item 40 (closed 2026-08-18)

- **Dead comparison in the `HP_SCRIPT_ROOT` trailing-backslash guard always evaluated true, so
  every derived path carried a doubled separator.** CONFIRMED directly against source and against
  a real CI log line before fixing.

  **Mechanism**: the guard, immediately after `set "HP_SCRIPT_ROOT=%~dp0"`, read `if not
  "%HP_SCRIPT_ROOT:~-1%"=="\\" set "HP_SCRIPT_ROOT=%HP_SCRIPT_ROOT%\"`. The left side is a
  ONE-character substring (`:~-1`); the right side, `"\\"`, is a TWO-character literal (cmd.exe's
  `if` does no backslash-escaping, so `\\` really is two backslashes, not an escaped one). A
  one-character string can never equal a two-character string, so the condition was always true,
  and the backslash was always appended -- including when `%~dp0` already ended in one (which it
  always does, by Windows convention). The sibling `HP_CRUMB_FILE` guard elsewhere in the file
  already used the correct one-character `"\"` form, strong evidence this was a typo, not intent.

  **Confirmed reaching console output** in a real CI log (run 31323118721, real lane):
  `Interpreter: D:\a\...\tests\~envsmoke\\.uv_env\Scripts\python.exe` -- note the doubled
  backslash before `.uv_env`.

  **Severity: low/cosmetic** -- Windows collapses repeated separators in most path-consuming
  APIs, and the same CI run confirmed `HP_UV_BIN`/`HP_UV_ENV_PATH`/`HP_LOCK_DIR`/`HP_EMBED_DIR` all
  still resolved correctly despite this. But it was dead code with no test catching it, and it did
  visibly surface as `\\` in console output a beginner reads.

  **Fix shipped**: changed the right-hand literal from `"\\"` to `"\"`, matching the sibling
  guard's already-correct form -- a one-character diff. New static check
  `batch.script_root.trailing_backslash` (`tests/harness.ps1`) asserts the fixed one-backslash
  comparison text is present AND the buggy two-backslash comparison text is absent, so a future
  edit cannot silently reintroduce the always-true condition; verified via a standalone `pwsh`
  probe (both the fixed-text and buggy-text cases) before landing, matching this repo's own
  established verification discipline for new static harness checks.

### Item 50 (closed 2026-08-18)

- **`:cndf_prompt_loop` (the REQ-013 connectivity-check retry prompt) lacked the CI-safe
  auto-decline pattern every sibling consent gate in this file already uses.** CONFIRMED directly
  against source: a bare `set /p HP_CONN_CHOICE=...` with no test override and no auto-decline
  branch at all, unlike every other consent gate. A genuinely closed/EOF stdin (a fully detached
  CI job) already defaulted to offline gracefully via the pre-existing empty-input handling, but a
  real, open, interactive console with nobody present to answer would have blocked on `set /p`
  indefinitely.

  **Fix shipped, deviating from the literal template on one point, verified necessary before
  implementing.** Added `HP_TEST_CNDF_ANSWER` (deterministic override) and `NOINPUT`/
  `HP_NONINTERACTIVE` auto-decline (both defaulting to offline, matching the existing empty-input
  default two lines below) -- but deliberately did NOT add the bare `HP_CI_LANE` auto-decline the
  standard template calls for. Found before implementing: three existing regression tests in
  `tests/selfapps_ux_hardening.ps1` (`self.ux.connectivity.offline.n`/`.prompt.shown`/`.retry`)
  already run this exact gate under `HP_CI_LANE=test` while piping real Y/N answers via stdin,
  specifically to exercise the interactive Y-then-N retry loop -- a bare `HP_CI_LANE` auto-decline
  would have silently bypassed `set /p` before it ever read the piped input, breaking all three.
  `NOINPUT`/`HP_NONINTERACTIVE` were confirmed safe to add (neither test sets those two vars for
  this gate). See `docs/agent-lessons-learned.md`'s "CI-safe interactive gates" entry for the full
  mechanism and reasoning.

  **New regression test**: `self.ux.connectivity.override` proves the new override resolves via
  the explicit-decline log line specifically, not the pre-existing empty-input fallback (both lead
  to the same final offline outcome, so asserting the decline line alone would not distinguish "the
  override worked" from "it was silently ignored") -- run with closed stdin (`< nul`) so a broken
  override is still forced down a real, observable code path rather than the test itself hanging.
  A harder-to-test scenario (deterministically proving the Y-retry loop via the new override, the
  way `self.ux.connectivity.retry` already proves it via piped stdin) was considered and not
  pursued: a single static env var cannot answer "Y" once then "N" on a second pass through the
  same prompt subroutine without either infinite-looping or needing real, non-deterministic network
  conditions -- matches this repo's own established test-depth precedent for comparable gates (e.g.
  `HP_TEST_SYSCON_ANSWER` is likewise only tested via its deterministic override, not by separately
  proving the `HP_CI_LANE` branch resolves without hanging).

### Item 48 (closed 2026-08-18)

- **No writable-CWD preflight; `:merge_git_config` and other early writes could fail silently
  before any guard confirmed the app folder was actually writable.** CONFIRMED directly against
  source: `type nul > "%HP_CI_MARKER%" 2>nul` and `if not exist "%LOG%" (type nul > "%LOG%")`
  both wrote to the app folder with no errorlevel check, ahead of `:merge_git_config`'s own first
  write -- none of them would have surfaced a clear message for a genuinely unwritable folder
  (a read-only network share, a permissions-locked directory), just a cascade of confusing
  downstream failures.

  **Fix shipped**: a new writable-CWD preflight right after the `cd /d "%~dp0"` block (before
  `HP_SCRIPT_ROOT` is even set, ahead of every other write in the file) attempts `type nul >
  "~wtest.tmp" 2>nul` and checks `if not exist` -- on failure, a named `[ERROR]` message points at
  `%CD%` and tells the user to move the script to a writable folder, writes
  `HP_PREFLIGHT_STATUS` (the same early-preflight status file the line-ending checks already use,
  since `:write_status`'s own machinery does not exist yet at this point), pauses for a real
  interactive user, and exits 1. On success the probe file is deleted immediately.
  `HP_TEST_FORCE_CWD_NOT_WRITABLE` forces the branch deterministically in CI by skipping the real
  write attempt entirely (so `~wtest.tmp` is never created) rather than revoking filesystem
  permissions on a shared runner -- same forcing technique as `HP_TEST_FORCE_NO_POWERSHELL`.

  **Regression coverage folded into the existing line-ending preflight test file** rather than a
  new one: `tests/selfapps_lineending_check.ps1`'s `Test-PreflightScenario` helper already covers
  the identical shape (env-flag-forced branch, exit code, status.json state/exitCode, expected
  log substrings), so a fourth scenario (`self.preflight.cwd_not_writable`) reuses it directly,
  with a new `-Req` parameter so its NDJSON row correctly cites `CLAUDE.md-Item-48` instead of the
  file's original `CLAUDE.md-Item-44`. The CI step name and file header comment were both updated
  to describe the file as covering "early preflight branches" generally, not line-endings alone.

  **Refined via CodeRabbit's review on PR #442, three real findings fixed same-day.** (1) The
  probe never cleared a pre-existing `~wtest.tmp` before attempting the write -- a crash between
  an earlier successful probe and its own cleanup (or any other leftover at that exact path)
  would make a genuinely unwritable folder read as writable, since `if not exist` after a no-op
  forced branch would find the STALE file still present. Fixed by unconditionally `del /f /q
  "~wtest.tmp" >nul 2>&1` immediately before the probe attempt, so the existence check afterward
  is always meaningful regardless of prior-run leftovers. (2) `%CD%` was echoed unquoted in the
  `[ERROR]` message -- the same `:log`-echoes-UNQUOTED hazard class documented in
  `docs/agent-lessons-learned.md` (a folder path containing `&`/`|`/`<`/`>`, all legal in a
  Windows folder name, would have been misparsed as a shell metacharacter instead of literal
  text). Fixed by wrapping it in quotes at the echo site (`"%CD%"`), the same fix pattern already
  established for the `findstr`-piped `HP_SCRIPT_ROOT` case. (3) The NDJSON `req`/`desc` fields on
  the non-Windows-skip and missing-`run_setup.bat` early-exit branches still hardcoded
  `CLAUDE.md-Item-44`/"Line-ending self-check..." for ALL FOUR row ids, including the new
  `cwd_not_writable` row (Item 48) -- those two branches predate the fourth scenario and never
  got updated when it was added. Fixed by replacing the flat `$rowIds` array with an ordered
  `$rowIdReqs` map (id -> its own correct `req`), consumed by both branches so every row cites
  its real backlog item even on paths that never reach `Test-PreflightScenario`'s own `-Req`
  parameter. Also added the scenario's own work-directory name to `ExpectedSubstrings`, so a
  regression that drops or corrupts `%CD%` from the error message is actually caught (previously
  only the fixed prefix/remediation text was asserted). Deliberately NOT implemented: CodeRabbit's
  suggestion to treat the FINAL cleanup `del`'s own failure as a hard error -- disproportionate
  for a gitignored scratch probe file with no established precedent elsewhere in this file (every
  other tilde-prefixed scratch file in `run_setup.bat` uses the same best-effort `>nul 2>&1`
  cleanup convention); a `~wtest.tmp` a delete could conceivably strand is harmless clutter, not a
  reason to fail the whole bootstrap. Also deliberately NOT adding a `%RANDOM%`/timestamp suffix
  to the probe filename (a Blinter SEC017 finding, not a CodeRabbit one): the race/hijack threat
  model that rule targets is a SHARED multi-user temp directory (e.g. `/tmp`), not a folder the
  calling user already fully owns, which is what `~wtest.tmp` always is here -- matches every
  other bare tilde-prefixed scratch filename already used throughout this file.

  **A fourth finding on the same thread, caught by CodeRabbit re-inspecting the fix itself
  (not the original review pass): `del /f /q` only removes a FILE, never a directory.** If
  `~wtest.tmp` happened to already exist as a DIRECTORY (not a file) at the exact probe path,
  the pre-probe `del` would be a silent no-op against it, the real `type nul > "~wtest.tmp"`
  write attempt would then fail (can't create a file where a directory of the same name already
  exists), but `if not exist "~wtest.tmp"` would still find the surviving directory and read the
  preflight as SUCCESSFUL -- the exact false-writable outcome the stale-file fix above was meant
  to close, just for the other filesystem-entry type. Fixed by adding `if exist "~wtest.tmp" rd
  /s /q "~wtest.tmp" >nul 2>&1` right after the existing `del`, so whichever of the two survives
  the first attempt is cleared by the second -- `rd` is a no-op against a plain file (by design,
  it only removes directories), so ordering `del` then a conditional `rd` handles both shapes of
  stale leftover without needing to first detect which one is present. Deliberately NOT adding a
  dedicated regression scenario for this exact case: reproducing it needs a directory literally
  named `~wtest.tmp` to already exist in a completely fresh app folder before that folder's very
  first bootstrap run ever executes -- and proving it would require extending
  `Test-PreflightScenario`'s own shape to a new "pre-seed an anomaly, then expect the OVERALL run
  to still succeed" mode, distinct from every existing scenario in that file (all four assert a
  forced FAILURE), for a real-world trigger rate low enough that the underlying source fix (cheap,
  two extra lines) was judged sufficient on its own.

### Item 49 (closed 2026-08-18)

- **`:lock_is_stale`'s indeterminate PowerShell result was silently treated as "fresh" (lock held
  by a live instance), producing a false "another instance of this setup appears to be running"
  block instead of a graceful continue.** CONFIRMED directly against source before the fix: the
  subroutine's own contract comment documented only two outcomes (`exit/b 0 = stale`, `exit/b 1 =
  fresh`), but the only branch that explicitly set `HP_LOCK_STALE_RESULT` to a recognized value
  was the `'stale'` case -- an empty/unexpected PowerShell result (a transient hiccup, unrelated
  to the lock itself) fell through to the same catch-all as a genuine `'fresh'` match, sending a
  real user to the hard "delete ~bootstrap.lock and run again" message for a condition that had
  nothing to do with a concurrent run.

  **Fix shipped**: `:lock_is_stale` now returns THREE distinct outcomes instead of two --
  `exit /b 0` (stale, evict), `exit /b 1` (genuinely fresh, matched via an explicit `"fresh"`
  string comparison, not a catch-all), `exit /b 2` (indeterminate -- neither string matched).
  `:acquire_lock`'s dispatch gained a new `if errorlevel 2 goto :lock_indeterminate` branch
  (checked before the existing hard-block path, via `errorlevel`-based dispatch so the check is
  safe inside the surrounding goto-based flow -- see `docs/agent-lessons-learned.md`'s
  "Provider-cascade dispatch is goto-based on purpose" for why this repo prefers `goto`/`errorlevel`
  dispatch over a parenthesized if/else here). The new `:lock_indeterminate` label logs
  `[WARN] REQ-024: could not determine whether the existing lock is stale (indeterminate result);
  continuing without it.` and `exit /b 0`s WITHOUT setting `HP_LOCK_OWNED` and WITHOUT touching the
  pre-existing lock directory -- deliberately distinct from BOTH siblings: unlike the stale case,
  it must not evict a lock that might genuinely still be held by a live instance; unlike the fresh
  case, it must not hard-block for a condition that has nothing to do with a real concurrent run.
  A new `HP_TEST_FORCE_LOCK_INDETERMINATE` hook (checked alongside the existing
  `HP_TEST_FORCE_LOCK_STALE`, same pattern) forces this branch deterministically in CI.

  **Regression coverage**: a new Part D in `tests/selftest.ps1`'s existing REQ-024 lock-test block
  (`self.stub.lock_indeterminate`), mirroring Part C's (`self.stub.lock_stale_evict`) structure --
  same pre-seeded lock directory with a fake `owner.txt`, same `HP_CI_LANE` pinning so the
  post-execution checkpoint auto-declines. Asserts three things together: the new WARN log line
  fires, the bootstrap completes successfully (`state=ok`, `exitCode=0`, proving no hard block
  occurred), and -- the assertion that actually distinguishes this from Part C's eviction case --
  the pre-existing lock directory is still present afterward (not evicted). `docs/agent-ndjson.md`
  updated to register the new row alongside its three siblings.

  **Refined via CodeRabbit's review on PR #443, two real findings fixed same-day.** (1) Major: the
  PowerShell probe's own `catch { 'stale' }` (inside `:lock_is_stale`'s `Get-Item`/`LastWriteTime`
  check, pre-existing text this PR's diff hunk happened to include unchanged) mapped a genuine
  probe EXCEPTION -- not "the directory doesn't exist," which the surrounding `else { 'stale' }`
  already handles correctly and separately -- to the same `'stale'` string a successfully-aged
  lock produces, so `:acquire_lock` would still evict a lock it was never actually able to check,
  defeating half the point of this item's own fix (a transient `Get-Item` failure, e.g. a
  permissions hiccup or a race against the OTHER instance's own release, could delete a lock
  potentially still held by a live instance). Fixed by changing that one catch branch's literal
  to `'indeterminate'` -- the existing batch-side dispatch (`if "..."=="stale" exit /b 0`, `if
  "..."=="fresh" exit /b 1`, `exit /b 2` catch-all) already routes any non-`stale`/non-`fresh`
  string, including this new one, to the indeterminate path with no further change needed. (2)
  Minor: the new test's own pass condition did not include the real process exit code
  (`$lockIndeterminateExit -eq 0`) alongside the `~bootstrap.status.json`-derived
  `$lockIndeterminateBootstrapOk` check -- added defensively (Part C's sibling test has the
  identical omission, unflagged and left as-is here since fixing it is out of this PR's own
  scope, but the two-independent-signals distinction this doc's own "Two independently-tracked
  exit code concepts" entry describes makes checking both cheap and strictly safer).

### Item 43 (closed 2026-08-18)

- **"No Python files detected" fired (accurately, per the documented top-level-only contract) for
  a subfolder-only project layout, with no actionable next step -- the message reads as "there are
  no Python files here," which a user can visually disprove by looking one folder down.** Distinct
  from the already-shipped Item 32 fix (`.py.txt` hidden-extension hint), which solves a DIFFERENT
  cause of the same message. Both the Python-file COUNT (`:count_python`, `dir /b /a-d *.py`) and
  the entry SELECTOR (`find_entry.py`, `os.listdir(".")`) are top-level-only by design -- matches
  the documented "drop `run_setup.bat` alongside your `.py` files" contract, so this was never a
  contract violation, just a missing diagnostic for one specific, common cause of it (a user
  unzipping a `src/main.py`-style project layout with `run_setup.bat` dropped at the root).

  **Fix shipped**: a new `:check_subfolder_hint` subroutine, mirroring `:check_hidden_ext_hint`'s
  existing shape exactly (called right alongside it, from the same `PYCOUNT==0` branch, purely
  additive -- never changes exit code or `state`). Does a genuinely depth-1-only scan: a `for /d
  %%D in (*) do` loop over immediate subdirectories checking each one for `.py` files directly
  inside it (`dir /b "%%D\*.py"`, no `/s` -- `dir /s` is fully recursive across every descendant
  directory, which would falsely match a `.py` file buried many folders down and needed explicit
  exclusion). Skips bootstrapper-owned folders (`dist`, `build`, and any `~`/`.`-prefixed
  directory such as `.uv_env`, `.git`, `~uv_bin`, `~embed_python`) so a leftover build/venv
  artifact from an earlier run in the same folder can never produce a false positive -- a real,
  if narrow, correctness concern given this hint only fires when the top-level count is zero,
  which a repeat run after deleting the top-level `.py` file (with `dist\`/`.uv_env\` still on
  disk from an earlier successful run) could otherwise trigger. Deliberately does NOT echo the
  matched subfolder name in either the hint text or the log line, for the identical `&`-as-live-
  cmd.exe-operator hazard `:check_hidden_ext_hint`'s own header comment documents (see
  `docs/agent-lessons-learned.md`'s ":log echoes UNQUOTED" entry) -- a plain existence check via
  `errorlevel` sidesteps it entirely, matching the sibling hint's own established pattern.

  **Regression coverage**: a new scenario in `tests/selftest.ps1` (`self.empty_repo.subfolder_hint`),
  mirroring the existing `self.empty_repo.pytxt_hint` test's structure exactly -- a subfolder named
  `AT&T src` (the same live-operator-character stress case the sibling test uses for its own
  candidate filename) containing one `.py` file, asserting the hint fires, `state`/`exitCode`/
  `pyFiles` stay identical to the plain empty-folder case, and the subfolder name is never leaked
  into either the console log or `~setup.log`. `docs/agent-ndjson.md` updated to register the new
  row alongside its `pytxt_hint` sibling.

  **Refined via CodeRabbit's review on PR #444, two real findings fixed same-day.** (1) Major: the
  inner scan (`dir /b "%%D\*.py"`) lacked `/a-d`, so it matched a SUBDIRECTORY whose name happens
  to end in `.py` (e.g. a package folder literally named `helpers.py`) as if it were a real Python
  file -- the exact distinction `:count_python`'s own top-level scan already makes correctly via
  its own `dir /b /a-d *.py`. Fixed by adding `/a-d` to the inner scan too. (2) The review also
  asked for negative regression coverage the original test never exercised: a new
  `self.empty_repo.subfolder_hint_neg` scenario (one bootstrap run covering five cases at once)
  seeds `dist`/`build`/`~scratch`/`.hidden` subfolders each holding a genuine `.py` file (all
  excluded by name/prefix, never reached by the scan) plus a `pkg` subfolder containing only a
  DIRECTORY named `nested.py` with no real `.py` file anywhere inside it -- proving the `/a-d` fix
  actually works, not just that the exclusion list does. `docs/agent-ndjson.md` updated to
  register the new row.

  **A real CI regression found immediately after landing (all 8 lanes' shared "Gate on NDJSON
  results" step, a universal per-lane check independent of the two gating lanes' own enforcement),
  root-caused and fixed same-day.** `self.empty_repo.subfolder_hint_neg` genuinely failed on real
  Windows CI: the hint fired even though all five seeded subfolders should have been excluded.
  Confirmed via a downloaded diagnostics-bundle artifact that the hint text genuinely appeared in
  the real bootstrap log (not a test-script assertion bug), and confirmed via a local PowerShell
  run that the test's own `-Prepare` block correctly creates all five fixtures (`dist`, `build`,
  `~scratch`, `.hidden`, `pkg\nested.py`) -- ruling out the test fixture itself. Root cause
  narrowed to `:check_subfolder_hint`'s own exclusion logic: a single line chaining FOUR `if`
  conditions (`if /i not "%%D"=="dist" if /i not "%%D"=="build" if not "%%D:~0,1%"=="~" if not
  "%%D:~0,1%"=="." ( ... )`) inside the `for /d` loop body -- untested depth in this codebase
  (only a 2-deep chain precedent existed elsewhere, at `:preflight_compile`'s REQ-011 check).
  Exact mechanism unconfirmed (no Windows environment available to isolate which specific
  condition misbehaved), but fixed regardless by replacing the chain with this repo's own
  established, more robust pattern: a `call`ed subroutine (`:subfolder_hint_check_one`) using
  single-condition `if` statements and `errorlevel`-based dispatch back to the caller, matching
  `docs/agent-lessons-learned.md`'s "Provider-cascade dispatch is goto-based on purpose" -- this
  repo's own documented preference for call/goto dispatch over deep if-chaining for exactly this
  reliability reason. Also closed a debugging gap hit while investigating: neither
  `~selftest_subfolder_hint` nor `~selftest_subfolder_hint_neg` (nor the pre-existing
  `~selftest_pytxt_hint`, a prior, still-open gap left untouched as out of this fix's scope) had
  their bootstrap logs wired into `batch-check.yml`'s "Upload test logs" step, so a real CI
  failure for either produced no artifact showing the actual log content -- fixed by adding both
  new scratch dirs' paths, mirroring the pattern the CWD-not-writable scenario (Item 48) already
  established.

  **A second CodeRabbit review round on the same fix (PR #444) caught a genuinely new hazard the
  fix itself introduced: passing the candidate directory name through `call`'s own argument
  line.** `call :subfolder_hint_check_one "%%D"` is subject to `call`'s own documented second
  `%`-expansion pass (see `docs/agent-lessons-learned.md`'s "call triggers cmd.exe's own second
  expansion pass" entry -- the identical hazard class already found and fixed once before for the
  conda native-DLL bundling loop, CLAUDE.md Item 24). A subfolder literally named with a
  `%`-shaped substring (e.g. containing `%PATH%`, a real, always-defined Windows environment
  variable) would have that text re-expanded into PATH's real value during `call`'s dispatch,
  corrupting the scan target. Fixed by staging the name into `HP_SFC` via a plain `set` BEFORE the
  `call` (never as a `call` argument) and calling `:subfolder_hint_check_one` bare, with the
  subroutine reading `%HP_SFC%` directly -- the bare call line itself has zero `%` characters, so
  nothing for the second pass to misinterpret. New regression test
  `self.empty_repo.subfolder_hint_pct` (a subfolder literally named `has%PATH%in-name`,
  containing a real `.py` file) proves the fix: if the corruption regressed, the scan would target
  the expanded (wrong) path instead of the real subfolder and the hint would never fire.
  `docs/agent-ndjson.md` and `batch-check.yml`'s "Upload test logs" step updated to match.

### Item 52 (closed 2026-08-18)

- **`tools/pyproj_deps.py`'s exit code 1 was overloaded between its intentional "no
  `[project].dependencies` found" contract and a catch-all for any genuinely unexpected
  exception, making a real bug in that script indistinguishable from the normal case.** The
  documented contract (exit 0/1/2 = ok/not-found/malformed-TOML) was correct and intentional --
  `run_setup.bat`'s silent no-op on exit 1 was already correct for the "not-found" case. The real
  gap: the script's own top-level `except Exception: sys.exit(1)` catch-all meant a genuinely
  unexpected exception (a bug, an unusual I/O failure) also exited 1, so `run_setup.bat`'s `if
  errorlevel 1 ( if errorlevel 2 (...) )` structure -- which only logs a WARN for errorlevel >= 2
  -- silently treated a real crash exactly like the benign "nothing to do here" case.

  **Fix shipped**: the catch-all now exits 3 instead of 1, and `run_setup.bat`'s consuming block
  (the pyproject.toml dependency-extraction block right after `:emit_from_base64 "~pyproj_deps.py"
  HP_PYPROJ_DEPS`) gained a new `if errorlevel 3` branch, checked BEFORE `if errorlevel 2` (since
  `if errorlevel N` is a `>=N` test, checking the higher threshold first is required or errorlevel
  3 would also satisfy the errorlevel-2 check and get mislabeled as a TOML parse error) -- logs an
  unconditional, log-file-only line (`>> "%LOG%" echo ...`, not `call :log`, so it does not also
  echo to console -- per the item's own "without changing user-facing behavior" scope) so the fact
  is at least visible in `~setup.log` for a future debugging session.

  **A real bug found and fixed while implementing this, caught by the existing test suite, not
  found in review.** The first version of the fix broke `test_no_pyproject_toml_exits_1` --
  a MISSING `pyproject.toml` (the common, documented "not found" case, and also the case any
  bare invocation of this script outside `run_setup.bat`'s own `if exist "pyproject.toml"` guard
  would hit) raises `FileNotFoundError` at the same `read_text()` call site as the genuinely
  unexpected cases (a directory named `pyproject.toml`, a permission failure) -- both fell into
  the SAME outer `except Exception:` block, so simply changing that block's exit code broke the
  documented exit-1 contract for the primary, most common case.

  **A second real bug found via CodeRabbit's review on PR #445, in the FIRST fix for the bug
  above.** That fix checked `pathlib.Path('pyproject.toml').exists()` explicitly before
  `read_text()`, exiting 1 immediately if absent. CodeRabbit (backed by a real web search against
  CPython's own pathlib changelog, not just static reasoning) found that Python 3.14+ changed
  `Path.exists()` (and `is_dir`/`is_file`/etc.) to swallow ANY `OSError` -- including
  `PermissionError` -- and return `False` instead of raising, specifically to make these query
  methods consistent with `os.path.exists()`. Since this bootstrapper's own embedded-helper
  Python baseline explicitly targets always-latest conda-forge Python (3.14 is already the
  current stable, already in the REQ-009 Tier 5 embed version table's own `LATEST_MINOR`), a
  genuinely permission-denied `pyproject.toml` on 3.14+ would make `exists()` return `False` --
  silently misclassified as "not found" (1) instead of the intended "real error" (3), the exact
  ambiguity this whole fix exists to close. Fixed by removing the `exists()` check entirely and
  instead catching `FileNotFoundError` specifically around the `read_text()` call itself -- any
  OTHER exception (a directory, a permission failure, or anything else) is not caught by this
  narrower handler and falls through to the outer `except Exception:` (exit 3), while a genuinely
  missing file still exits 1 via the specific `FileNotFoundError` catch.

  **Regression coverage**: `tests/test_pyproj_deps.py::TomllibPath::test_unexpected_exception_exits_3_not_1`
  creates `pyproject.toml` as a DIRECTORY (not a file) -- cross-platform (raises
  `IsADirectoryError` on POSIX, `PermissionError` on Windows; either way uncaught by the narrower
  `FileNotFoundError` handler) -- and asserts exit code 3, not 1. The pre-existing
  `test_no_pyproject_toml_exits_1` (genuinely missing file) continues to assert exit code 1, now
  exercising the new `FileNotFoundError`-specific catch instead of incidentally sharing the same
  catch-all as the directory case. `HP_PYPROJ_DEPS` payload re-synced via `tools/sync_payload.py`
  after each fix.

  **A third real bug found the same day, this one a genuine CI-breaking regression across ALL 8
  lanes (`real`, `uv`, `contract-uv`, `contract-uv-fail`, `uv-dl-fallback`, `justme-test`, `cache`
  all failed identically) -- confirmed via real CI logs, not caught locally by any tool in this
  repo's own sanity sweep.** The `run_setup.bat` consuming block's own `rem` comment (explaining
  "check the highest threshold first" for the new `if errorlevel 3`/`if errorlevel 2` dispatch)
  split a parenthetical remark's `(`/`)` across THREE separate `rem` lines, nested three levels
  deep inside real `if (...)` blocks. This is the identical hazard class already documented and
  fixed once before for `echo` text (`docs/agent-lessons-learned.md`'s "A literal `(`/`)` inside
  `echo` text..." entry, PR #408) -- cmd.exe's block-closing parser counts `(`/`)` characters in
  `rem` comment text exactly the same way it does in `echo` text, with no concept of "this is just
  a comment." `check_delimiters.py` did NOT catch it: unlike its `echo`-line handling (which scans
  characters and tracks cross-line-opened parens), its `.bat`/`.cmd` path treats `rem` lines as
  fully opaque and skips them from paren-scanning entirely -- a genuine, previously-undiscovered
  blind spot in the checker itself, not just a one-off authoring mistake. Every CI lane doing a
  real bootstrap failed with zero console output a few seconds in, since cmd.exe must determine
  where the corrupted block's raw text ends BEFORE it can decide whether to execute or skip it --
  the corruption happens at parse time, independent of whether `pyproject.toml` itself exists on
  disk for any given test fixture. Fixed by rewording the comment to avoid the literal `(`/`)`
  characters entirely (` -- ` in place of the parenthetical), per the identical rule the `echo`
  case already established. **The general checker gap (extending `check_delimiters.py`'s existing
  `echo`-line cross-line-paren tracking to also cover `rem` lines) is filed separately as CLAUDE.md
  Active Backlog Item 61** -- not implemented as part of this fix, which only needed to unblock the
  one broken instance, not audit or re-armor every pre-existing `rem` block already in the file.

  **A FOURTH real bug, in the SAME commit as the third: the rem-comment fix alone did not resolve
  the regression -- CI still failed identically after it was pushed, confirmed via a second round
  of live CI evidence.** The new `>> "%LOG%" echo ... (exit 3); falling back to requirements.txt or
  pipreqs.` line (added alongside the rem comment, in the SAME original commit) has its own literal
  `(`/`)` pair -- `(exit 3)` -- that opens AND closes on the SAME line, inside echo text. Per the
  established rule and `check_delimiters.py`'s own code, a same-line self-contained pair is
  supposed to be harmless (the checker deliberately never flags one) -- but a downloaded diagnostics
  artifact's real `~envsmoke_bootstrap.log` showed the IDENTICAL corruption signature as the
  original PR #408 incident: `falling was unexpected at this time.`, with "falling" being the exact
  next word after `(exit 3)` in this line. This same-line pair sits nested FOUR levels deep inside
  real `if (...)` blocks -- one level deeper than any previously-confirmed safe case -- and is a
  `>> file echo ...` REDIRECTED form, not a plain top-level `echo` statement; which factor (depth,
  or the redirection prefix) actually matters was not isolated, since the live evidence made the
  fix (remove the parens) unambiguous without needing to. Fixed by rewording `(exit 3)` to `, exit
  3` -- no literal parens at all. **Revises the established rule**: "same-line, self-contained,
  balanced" is not a blanket safe-harbor for text nested inside a real open block -- it is only
  confirmed-safe for a genuinely top-level statement with no enclosing bracket (the
  `:print_fastpath_ambiguous_note` precedent). See `docs/agent-lessons-learned.md`'s corresponding
  entry for the full trace. Both this bug and the rem-comment bug shipped in the same original
  commit and had to be found and fixed in two SEPARATE rounds, each confirmed only by live Windows
  CI evidence pulled from a downloaded diagnostics artifact -- local tooling caught neither one.

### Item 47 (closed 2026-08-18)

- **No PowerShell capability preflight beyond bare presence.** The line-ending self-check (Item
  44's mitigation) added a `where powershell` presence guard as its own precondition, but that
  only proves PowerShell exists on PATH, not that it can actually do what this bootstrapper
  needs -- `:emit_from_base64` (used to write every embedded `~*.py`/`~*.ps1` helper to disk)
  needs `[Convert]::FromBase64String` + `[IO.File]::WriteAllBytes`, and
  `~failfast_probe.ps1`/`~exe_smokerun.ps1` need `New-Object System.Diagnostics.ProcessStartInfo`
  -- all of which a locked-down corporate image (AppLocker/WDAC/Constrained Language Mode) can
  block even with PowerShell itself present and on PATH. This was the leading hypothesis in the
  original Item 44 sandbox debugging session before the real root cause was confirmed there
  (ruled out for that specific sandbox via direct probing) but was flagged as not a dead concern
  in general, since a genuinely CLM-restricted machine would still hit it with no clear
  diagnostic today.

  **Fix shipped**: a new preflight block in `run_setup.bat`, placed right after the CWD-writable
  check (Item 48) -- deliberately AFTER it, not before, so a real folder-permission failure is
  diagnosed by that check first rather than misattributed to this one -- probes all three
  capabilities in one PowerShell command: decode a small base64 literal via
  `[Convert]::FromBase64String`, write the decoded bytes to a probe file via
  `[IO.File]::WriteAllBytes`, verify the file exists, delete it, then construct (not launch) a
  `System.Diagnostics.ProcessStartInfo`. Any exception anywhere in that sequence is caught and
  exits 1; the caller's `if errorlevel 1` branch then fails with one clear, named diagnostic
  naming Constrained Language Mode/AppLocker/WDAC specifically, instead of letting the failure
  surface piecemeal as five-plus separate opaque "Could not write ~x" messages later in the run.
  Mirrors the line-ending check's own established `$env:VARNAME` indirection (never `%VAR%`
  substituted directly into the PowerShell `-Command` text) to avoid the whole class of
  cmd.exe/-Command interaction hazard documented in `docs/agent-lessons-learned.md`'s `:log`
  entry -- the probe's target file path is passed via `set "HP_PS_PROBE_FILE=..."` (a plain
  cmd.exe environment variable, inherited by the spawned `powershell.exe` child) and read inside
  the PowerShell command as `$env:HP_PS_PROBE_FILE`, never interpolated as literal text.

  **Test hook**: `HP_TEST_FORCE_PS_CAPABILITY_FAIL` redirects the probe's write target at a
  nonexistent directory (`~nonexistent_dir_xyz\`) so the real `WriteAllBytes` call genuinely
  throws and hits its own `catch{exit 1}` branch -- the same "exercise the real failure path
  instead of faking an exit code externally" technique `HP_TEST_FORCE_PS_CHECK_FAIL` already
  established for the line-ending check's own PowerShell-throws branch, rather than a purely
  synthetic bypass. Both the success and forced-failure paths were verified directly against a
  real PowerShell binary before being wired into `run_setup.bat`, not just reasoned about.

  **Regression coverage**: `tests/selfapps_lineending_check.ps1` gained a fifth
  `Test-PreflightScenario` call, `self.preflight.ps_capability_fail`, reusing the same
  scratch-copy-of-run_setup.bat/env-flag/exit-code/status-json/log-substring assertion shape as
  the file's other four scenarios. `real`/`conda-full` lanes, gating from first landing -- same
  reasoning as `self.preflight.cwd_not_writable`'s own precedent (a cheap, provider-agnostic,
  pure-batch preflight check with no environment/dependency work reached in any scenario, unlike
  the Nuitka/MSVC-dependent tests elsewhere in this registry that start non-gating because they
  could not be verified locally).

  **Two real bugs found via CodeRabbit's review on PR #446, both fixed in the same PR, both
  reproduced directly (not just reasoned about) before and after the fix.** (1) The probe's
  fixed filename (`~ps_capability_probe.tmp`) had no protection against two genuinely concurrent
  `run_setup.bat` instances in the same folder -- this preflight runs BEFORE `:acquire_lock`
  (REQ-024's own concurrent-instance lock, acquired much later in the file), so a second process
  could delete or overwrite the first's probe file mid-check and produce a false capability
  failure. Fixed by suffixing the filename with two `%RANDOM%` draws
  (`~ps_capability_probe.%RANDOM%%RANDOM%.tmp`, computed once into `HP_PS_PROBE_NAME` before the
  `HP_TEST_FORCE_PS_CAPABILITY_FAIL` override, so both the real and forced-failure paths share the
  same unique suffix) -- not a full mutex, just enough entropy that a same-folder collision within
  one preflight's brief lifetime is negligible. (2) The original PowerShell command used
  `Test-Path`/`Remove-Item` against the probe path -- both cmdlets treat `[`/`]` as wildcard
  syntax by default, so an app folder whose path happens to contain literal brackets (e.g. a
  folder named `Test[1]`) made `Test-Path` report a genuinely-written file as NOT FOUND,
  misclassifying a perfectly capable PowerShell as CLM-restricted. Reproduced directly via a real
  `pwsh` run against a `Test[1]` directory before fixing: `[IO.File]::WriteAllBytes` wrote the
  file successfully, but `Test-Path` on the same literal path returned `$false` while
  `Test-Path -LiteralPath` correctly returned `$true`. Fixed by switching the whole probe to
  `[IO.File]::Exists`/`[IO.File]::Delete` instead of `Test-Path`/`Remove-Item -LiteralPath` --
  these two .NET methods never glob-expand at all (not even an opt-in wildcard mode to avoid),
  consistent with the probe's existing `[IO.File]::WriteAllBytes` call, so the app folder's own
  path can contain any legal Windows filename character without affecting the probe's outcome.
  Also added the same file-or-directory stale-artifact pre-clear `~wtest.tmp` already uses
  (`del /f /q` then `if exist ( rd /s /q )`) at all three cleanup sites (pre-probe, on-failure,
  on-success), defense-in-depth against a leftover directory at the probe's path even though the
  new per-process uniqueness makes a genuine collision with an earlier run's leftover file
  extremely unlikely on its own.

### Item 41 (closed 2026-08-18)

- **A working GUI app is force-killed at the 30s build-verification deadline and reported with a
  caveat, with no messaging calibrated for that specific, correctly-behaving case.** The
  activity-aware kill (`~exe_smokerun.ps1`, its own `$sawOutput` gate -- see
  `docs/agent-interconnect.md`'s "Activity-aware EXE-smoke kill" section for the full design
  history) only force-stops a process that has produced ZERO bytes of stdout/stderr within ~30
  seconds -- exactly the intended behavior for a genuinely hung process, but ALSO exactly the
  shape a correctly-behaving tkinter/PyQt app with a `mainloop()` and no console output produces.
  It gets killed, `HP_EXE_EXIT=-1`, `[STATUS] Run Status: TIMED OUT`, and the postflight panel
  reads "SETUP COMPLETE -- WITH A CAVEAT" with nothing anywhere explaining that this specific
  shape is expected and does not mean something is broken.

  **Fix shipped**: no new runtime signal was needed -- `~exe_smokerun.ps1`'s own `$killed` only
  ever becomes true when `$sawOutput` was still false at the kill decision, so
  `HP_EXE_EXIT=="-1"` at the point `run_setup.bat` already checks it ALREADY implies zero output
  was observed before the kill. A new `HP_EXE_TIMEDOUT_SILENT` flag is set at that exact point
  (right alongside the existing `HP_EXE_VERIFY_FAILED=1`), reset once per fresh build attempt
  (alongside `HP_DLL_HINT_STATE`'s own reset, for the identical cascaded-away-provider-must-not-
  leak-a-stale-hint reason) so a REQ-009 cascade re-entry to a different provider tier does not
  inherit a stale hint from an earlier tier's own timed-out verification. `:print_postflight_
  briefing`'s `:pfb_caveat` branch now calls a new `:pfb_gui_hint` subroutine when the flag is
  defined, mirroring `:pfb_dll_hint`'s existing dispatch shape -- prints a note distinguishing
  "this can happen for a GUI app that opens its own window and prints nothing to the console" from
  a genuine crash/hang, right in the caveat panel text itself, not just the pre-launch warning
  `:warn_user_code_launch` already gives (which discloses the ~30s kill beforehand but is worded
  for a console-program mental model, same as the caveat panel was before this fix).

  **Regression coverage**: `tests/selfapps_gui_timeout_hint.ps1` (new file, `uv` lane,
  non-gating) does not launch a real GUI (no display on a headless Windows CI runner) -- it
  reproduces the exact SIGNAL the mechanism reacts to instead: a real PyInstaller-built EXE
  (`import time; time.sleep(600)`, zero output of any kind) verified with `HP_SMOKERUN_KILL_MS`
  shortened to 12000ms. This is a PRE-EXISTING test-only override -- `~exe_smokerun.ps1` already
  reads `$env:HP_SMOKERUN_KILL_MS` directly from its own inherited process environment (see
  `tests/test_exe_smokerun.py` for the identical technique at the Python-unit-test level) -- so no
  `run_setup.bat` code change was needed to support overriding it from a full-bootstrap selfapps
  test for the first time. 12000ms was chosen with margin above typical PyInstaller onefile
  cold-start extraction time (documented as commonly 1-3+ seconds even on an idle machine, see
  `docs/agent-lessons-learned.md`'s "widened to 10000ms" entry for the sibling fail-fast-probe
  window) so a slow-but-genuinely-silent extraction cannot be misclassified, while staying far
  below the real 30000ms production default to keep the test fast. Non-gating for its first
  landing, matching this repo's established graduation pattern -- this exercises
  `HP_SMOKERUN_KILL_MS` against a real PyInstaller-frozen EXE's own cold-start behavior for the
  first time, which could not be verified against real Windows locally.

### Item 36 (closed 2026-08-22)

- **Warnfix repair install was a silent no-op under venv/embed/system, and reported false
  success.** Confirmed via direct source read and matched an already-flagged-but-never-filed gap
  in `docs/agent-interconnect.md` ("Standalone Python-download tier" section): *"the warnfix
  REPAIR-install branch only has two cases -- `if "%HP_ENV_MODE%"=="uv"` and `else if defined
  CONDA_BAT` -- with NO plain-pip fallback for any other mode... Worth a dedicated future fix...
  its own backlog item."* That backlog item sat fully diagnosed and un-tracked for weeks before
  finally being filed and closed in the same pass.

  **Mechanism**: the warnfix repair-install dispatch inside `:run_entry_smoke`'s
  `HP_WARNFIX_NEEDED` block had exactly two branches and no catch-all. Under venv, embed, or
  system mode, `HP_ENV_MODE` isn't `uv` and `CONDA_BAT` is undefined, so neither branch matched --
  yet the loop still logged `[REPAIR] missing modules detected; installing and rebuilding.`,
  installed nothing, rebuilt an unchanged EXE, and logged `[REPAIR] rebuild complete after
  warnfix.` as if it worked. Worse: since no module install was even attempted,
  `~warnfix_repair_failed.flag` was never created, so `:warnfix_cascade_detect`'s own recovery gate
  (`if exist flag AND unresolved`) never fired either -- the ONE mechanism designed to recover
  from exactly this situation (cascading to the next provider tier) was silently defeated by the
  same gap.

  **Realistic scenario this closes**: a locked-down corporate machine reaches the embed tier (uv
  venv fails, conda download fails, cascades to embed). The user's script needs `openpyxl` via
  `pandas.read_excel` -- precisely the runtime-only import pipreqs can't see and warnfix exists to
  catch. Before this fix, warnfix "installed" nothing, claimed success, the EXE built, the smoke
  run failed with `ModuleNotFoundError: openpyxl`, and the user saw "SETUP COMPLETE -- WITH A
  CAVEAT" with no hint that a repair step silently did nothing.

  **Fix shipped**: added `venv` and `embed` branches to the repair-install dispatch (each a plain
  `"%HP_PY%" -m pip install %%M` per missing module, mirroring the SAME three-mode pip pathway
  `venv`/`embed`/`system` already use in the main, non-repair dependency-install dispatch a few
  hundred lines earlier) plus a final `system`-mode catch-all that deliberately stays a no-op
  (system is a shared, uncontrolled interpreter; REQ-009 avoids installing into it) but now ALSO
  logs `[WARN] System fallback: skipping warnfix repair installation.` -- in addition to, not
  instead of, the surrounding `[REPAIR] missing modules detected; installing and rebuilding.` /
  `[REPAIR] rebuild complete after warnfix.` markers, which still fire unconditionally regardless
  of mode (the rebuild always runs after the install dispatch, whether or not anything was
  actually installed); the new line stops the install step itself from being silent about doing
  nothing. Both new branches set `~warnfix_repair_failed.flag` on a genuine per-module install
  failure, identical to the pre-existing uv/conda branches, so the cascade-recovery gate is
  reachable for this failure class too. Verified via `tools/check_delimiters.py run_setup.bat`
  (count unchanged at the pre-existing 26-finding baseline -- see CLAUDE.md Item 61's own follow-up
  scope for that unrelated, already-tracked number) and `tools/check_crlf.py` (clean).

  **Coverage gap closed in the same slice**: all five `selfapps_warnfix.ps1` scenarios run on
  `real`/`conda-full`, both of which land in the `uv` or `CONDA_BAT` branch -- the broken branch
  was unreachable from every existing warnfix test. New file `tests/selfapps_warnfix_venv_repair.ps1`
  (`uv` lane, non-gating for its first landing, matching this repo's established graduation
  pattern) forces venv mode via `HP_OFFLINE_MODE=1` + `HP_TEST_FORCE_CONDA_FAIL=1` in a fresh
  scratch directory -- the same established technique `self.venv.fallback`
  (`tests/selfapps_ux_hardening.ps1`) already uses, per `docs/agent-interconnect.md`'s "HP_UV_BIN
  locality" section: a fresh directory has no cached `~uv_bin` so uv is unavailable,
  `HP_OFFLINE_MODE` blocks a fresh uv download, and `HP_TEST_FORCE_CONDA_FAIL` forces conda to
  fail too, so the provider chain falls through uv -> conda -> embed -> venv and lands on venv
  (embed is not forced, so it's never reachable here). Uses the same `xlrd`-importing stub app as
  `selfapps_warnfix.ps1`'s own `real_warnfix` scenario (xlrd is not covered by any heuristic, so
  warnfix is the only repair path), with the same `HP_SKIP_PIPREQS=1` +
  `HP_SKIP_AUTOPEP_DISCOVERY=1` isolation flags to keep warnfix the sole install mechanism.
  Asserts the `[BOOT] REQ-009: Selected Python provider: Local venv (fallback).` line (proving
  venv mode was genuinely selected, not conda/embed unexpectedly succeeding instead), both warnfix
  phase-marker lines, and -- the actual Item 36 assertion -- `[INFO] Installed: xlrd` (the line
  that was NEVER emitted under venv mode before this fix, even though the "rebuild complete" line
  fired unconditionally regardless), plus the absence of `[WARN] Repair failed:` and a clean EXE
  run with its token file written. Wired into `batch-check.yml` immediately after
  `selfapps_warnfix.ps1`'s 5 existing scenario steps, with its own `continue-on-error: true` (per
  this repo's own established rule: job-level `continue-on-error` alone does not protect sibling
  steps in the same job from an earlier step's failure skipping everything after it -- confirmed
  via a real CI run, see the PEP 723 write-back block's own header comment a few steps below this
  one in `batch-check.yml`).

### Item 60 (closed 2026-08-22)

- **`:merge_git_config` (REQ-015) does not migrate an EXISTING `.gitattributes` that
  already has the old `*.bat eol=crlf`/`*.cmd eol=crlf` rules to `-text`.** Found by CodeRabbit's
  first manually-triggered review on this repo (PR #436, rated "Major, Heavy lift" -- item 59's
  own motivating request), the same day item 59 fixed the FORWARD-facing half of this same gap
  (what a fresh run writes). The idempotency guard (`findstr /C:"%HP_GA_SIG%" ".gitattributes"`,
  gating on the SIGNATURE comment line, unchanged by item 59's fix) means a user who already ran
  an OLDER `run_setup.bat` has that signature present, so re-running a NEWER copy skips the whole
  append block and never upgrades their file -- their `.gitattributes` stays on the disproven
  `eol=crlf` rule indefinitely, with no path to the fix. Narrow real-world exposure (only affects
  OTHER users' own unrelated projects that already ran an old copy, have `.bat`/`.cmd` files, and
  publish to GitHub), but real and permanent without a fix -- there is currently no self-healing
  mechanism.

  **Deliberately not attempted as a quick fix at first**: a correct migration needs a genuine
  read-modify-write against a user's own, arbitrary `.gitattributes` content (not just an append),
  which raised real design questions: detect the OLD lines specifically (not just the presence of
  the shared signature) and REPLACE them in place, versus appending new superseding lines below
  the old ones and relying on git's own last-match-wins attribute resolution (messier file, no
  cleanup). Resolved in favor of REPLACE, but scoped narrowly enough to keep the "avoid rewriting
  content this bootstrapper didn't write" concern satisfied: only a line that EXACTLY matches
  `*.bat eol=crlf` or `*.cmd eol=crlf` (byte-for-byte, no partial/fuzzy match) is ever touched --
  every other line, including any user hand-edit elsewhere in the file, or a line that merely
  CONTAINS that text with something else appended, passes through byte-identical. An exact-match
  line either was written by an older copy of this bootstrapper, or is functionally identical
  user-authored content the same corrected rule applies to either way -- there is no case where
  touching it is wrong.

  New payload `HP_MIGRATE_GITATTRIBUTES` (`tools/migrate_gitattributes.ps1`, see the
  embedded-payload table in CLAUDE.md) replaces only the two exact stale lines when present, and
  is a no-op (no write at all) otherwise. Called unconditionally from `:merge_git_config`'s
  `:mgc_ga_done` label -- reached both when the signature was already found (skip branch) AND
  right after a fresh append, so `.gitattributes` always exists at that point regardless of which
  branch was taken; this is what closes item 59's own original gap (the signature-gated skip
  previously bypassed migration entirely). New end-to-end regression scenario
  `self.ux.gitattributes.migrate` (`tests/selfapps_ux_hardening.ps1`, its own separate scratch dir
  pre-seeded with the OLD signature-plus-stale-rule content an older bootstrapper would have
  written) asserts both `-text` lines are now present, both `eol=crlf` lines are gone, and
  unrelated pre-existing content survives untouched. A best-effort, non-gating `[WARN]` (mirroring
  this repo's own "never gates the lane" convention for similarly non-critical helpers, e.g.
  `autopep_merge.py` -- see `docs/agent-interconnect.md`) fires if the script ever produces
  something outside its own 3-value contract (`MIGRATED`/`NOOP:no-stale-lines`/`NOOP:missing`),
  so a genuine anomaly is not entirely silent even though it's never treated as fatal.

  **Real bug found by CodeRabbit's PR-level risk assessment (before any inline finding even
  landed) and fixed same-day: the first implementation used
  `[System.IO.File]::ReadAllLines`/`WriteAllLines`, which would have silently converted an
  LF-only `.gitattributes`' ENTIRE content to CRLF on real Windows.** `ReadAllLines` strips every
  line's own terminator; `WriteAllLines` reimposes a single uniform one via
  `Environment.NewLine` -- CRLF on real Windows (where this script actually runs), but LF on the
  Linux sandbox this repo's own local `pwsh` verification runs on, so the bug was invisible to
  local testing by construction, not by an oversight in the testing itself. This directly
  contradicts the item's own core safety property ("avoid ever rewriting content that might not
  be exactly what this bootstrapper wrote"). Fixed by abandoning the lines-array round-trip
  entirely: the script now reads the raw text via a `StreamReader` (capturing the file's own
  detected encoding, including whether a BOM was present, via `detectEncodingFromByteOrderMarks`)
  and does a scoped `[regex]::Replace` using lookaround (`(?<=\A|\r\n|\n)...(?=\r\n|\n|\z)`) to
  recognize a genuine whole-line match without ever consuming or normalizing the terminators
  around it, then writes back via `WriteAllText` using the SAME captured encoding. Verified
  directly (not just reasoned about) against 7 shapes covering exactly this class of hazard:
  LF-only stays LF, CRLF-only stays CRLF, mixed CRLF/LF within one file has each terminator
  preserved independently, a stale line with no trailing newline, a stale line with no preceding
  terminator (first line in the file), a UTF8 BOM is preserved, and no BOM is added where none
  existed.

  **First real CI run (PR #455, `real` lane) confirmed the migration genuinely failed on real
  Windows PowerShell 5.1, with no diagnosable cause at first.** `self.ux.gitattributes.migrate`
  failed with `batStaleFound:true` (the file was never rewritten) and the bootstrap log showed
  only the generic `[WARN] REQ-015: .gitattributes migration check produced an unexpected
  result` line -- the actual PowerShell output/error text that produced that verdict was written
  only to `~ga_migrate_result.txt`, which the caller deleted before anything captured its content
  anywhere. Two compounding gaps, both fixed defensively as diagnostic hardening (neither was a
  confirmed root cause at the time -- only Linux `pwsh` 7 was available for local verification,
  and the failure was specific to real Windows PowerShell 5.1, a runtime that sandbox could not
  run): (1) `:merge_git_config`'s own result-capture loop
  (`for /f ... do set "HP_GA_MIGRATE_RESULT=%%X"`) kept only the LAST line of the result file,
  the wrong end for a multi-line failure dump -- fixed to keep the FIRST non-blank line via an
  `if not defined` guard; (2) the script's entire body was wrapped in `try`/`catch`, emitting
  a single-line `ERROR:<exception type>: <message>` marker (embedded newlines collapsed to
  spaces) instead of letting a raw, possibly multi-line terminating error reach the caller
  unexplained. The caller also `type`s the raw result file to both console and `%LOG%` on
  the WARN branch -- a plain byte copy, never through `%VAR%` substitution, since an
  unanticipated failure message could legally contain shell metacharacters (see
  `docs/agent-lessons-learned.md`'s ":log echoes UNQUOTED" entry). New regression test
  `test_directory_instead_of_file_produces_error_marker_not_crash` (opens a directory where a
  file is expected -- the one failure shape reproducible on both Windows and Linux) proves the
  `try`/`catch` engages and the script still exits 0 with a single-line `ERROR:` marker.

  **Real, valid finding from CodeRabbit's review of the diagnostic-hardening commit: the
  lookbehind's `\uFEFF` alternative was a genuine false-positive hazard, not just harmless
  defense in depth as originally described.** `(?<=\A|\r\n|\n|\uFEFF)` is not itself anchored to
  the start of the file -- a line with its own prefix text followed by a literal embedded BOM
  character immediately before the stale text (e.g. `user <BOM>*.bat eol=crlf`) would wrongly
  satisfy the lookbehind and get rewritten, even though that is not an exact whole-line match at
  all. Removed the alternative entirely: `\A` alone already covers the genuine leading-BOM case,
  since `StreamReader`'s own BOM-stripping-on-read consumes a real leading BOM as encoding
  metadata before `$text` is ever set, so `$text` never actually starts with U+FEFF in practice
  -- confirmed directly, not just reasoned about, by re-running the full local test suite
  (including `test_bom_immediately_precedes_stale_rule_as_first_line` and
  `test_utf8_bom_preserved`) after removing the alternative, all still passing. New regression
  test `test_bom_embedded_mid_line_not_treated_as_line_boundary` (BOM bytes placed mid-file,
  after some prefix text, so `StreamReader` does not treat them as a real leading BOM and they
  decode as a literal embedded U+FEFF character instead) proves the fix: `NOOP:no-stale-lines`,
  file untouched.

  **Root cause of the real Windows PowerShell 5.1 failure finally found via the diagnostic
  hardening above -- NOT a PowerShell-version quirk at all, a plain execution-order bug that
  would have failed identically on ANY PowerShell version, including 7.** The diagnostic dump
  surfaced the actual PowerShell error for the first time: `The argument
  '~migrate_gitattributes.ps1' to the -File parameter does not exist.` -- meaning
  `:emit_from_base64 "~migrate_gitattributes.ps1" HP_MIGRATE_GITATTRIBUTES` never wrote the file
  at all. Traced to `:merge_git_config` being `call`ed at the top of the main flow, BEFORE
  `:define_helper_payloads` was ever called -- every `HP_*` payload variable, including
  `HP_MIGRATE_GITATTRIBUTES`, is `set` inside `:define_helper_payloads`'s own body, so it
  genuinely did not exist yet when `:merge_git_config` (called earlier in execution order,
  regardless of where its own body sits in the file) reached its `:emit_from_base64` call.
  Confirmed as the sole cause by checking every other `call :emit_from_base64` site in the file
  (28 others) -- every one of them is reached only AFTER `:define_helper_payloads`'s own call
  site in execution order, so none had ever exercised this ordering gap before;
  `:merge_git_config` was the first (and only) early-called subroutine to ever need a payload. This is why it reproduced 100% deterministically on EVERY bootstrap run in
  the `real` lane regardless of test scenario, and why no local `pwsh` testing of the script or
  the payload-sync check could ever have caught it -- both exercise the script's own
  content/logic, never `run_setup.bat`'s own call-graph ordering. Fixed by moving
  `call :define_helper_payloads` to run immediately before `call :merge_git_config` (removing the
  now-redundant original call site) -- `:define_helper_payloads`'s entire body is side-effect-free
  literal `set "HP_X=<base64>"` assignments with no dependency on anything set between the two
  original call sites, confirmed by inspecting its full body before moving it, so this was safe
  with no other behavioral change. The general hazard (any future payload used from a subroutine
  called before `:define_helper_payloads`'s own call site reintroduces this exact bug) is
  documented in `docs/agent-interconnect.md`'s "`:define_helper_payloads` must be `call`ed
  before ANY subroutine using an `HP_*` payload" entry.

  **Closed via PR #455** (merge commit `4ab6551`): full 8-lane matrix confirmed green, with
  `self.ux.gitattributes.migrate` reporting `pass:true` on the `real` lane
  (`batTextFound:true, cmdTextFound:true, batStaleFound:false, cmdStaleFound:false,
  otherPreserved:true`) and zero other failures anywhere in that lane's log.

  **One more real gap found by CodeRabbit's review of this archival PR (#456), fixed in the
  same PR before the item was actually closed: the byte-identical guarantee had a genuine hole
  for non-UTF8, no-BOM content.** `New-Object System.Text.UTF8Encoding($false)` -- the encoding
  `StreamReader` falls back to when no BOM is detected -- does not throw on invalid byte
  sequences by default; a `.gitattributes` file with a legacy-encoded (e.g. Windows-1252)
  comment and no BOM would decode SILENTLY, substituting a U+FFFD replacement character for
  every invalid byte (confirmed directly: no exception, `$text` simply contains replacement
  characters), and `WriteAllText` would then re-encode that already-corrupted text as valid
  UTF8 -- permanently mangling content outside the two target lines, the exact thing this
  script's own header comment promises never to do. Fixed with a two-argument constructor
  change, `New-Object System.Text.UTF8Encoding($false, $true)` (the second argument is
  `throwOnInvalidBytes`) -- confirmed directly via a real invalid-byte fixture that this now
  throws a genuine decoder exception instead of silently substituting, which the script's
  existing `try`/`catch` (added for the Windows PowerShell 5.1 diagnostic-hardening pass above)
  already turns into a safe, single-line `ERROR:` marker with the file left completely
  untouched -- the try/catch was already built for exactly this failure class, it just wasn't
  reachable for this particular one before this fix. New regression test
  `test_non_utf8_no_bom_file_produces_error_marker_not_corruption` (a file with a genuinely
  invalid UTF-8 byte and no BOM) proves the fix: `ERROR:` marker, file byte-identical to the
  original. All 18 tests in the suite pass, full local sanity sweep clean.

### Item 39 (closed 2026-08-23; archived here 2026-08-24)

- **The EXE fast path's freshness check was mtime-only, so timestamp-preserving delivery (a ZIP,
  an xcopy) could silently run stale code with no signal to the user.** Confirmed
  reasoned-from-source.

  **Mechanism**: `:try_fast_exe`'s freshness test (`HP_FAST_CHECK` payload, `~fast_check.ps1`) was
  `if ($exeTime -ge $latest) { 'fresh' }` over `*.py` mtimes only. A `fresh` verdict short-circuits
  the ENTIRE run straight to `:success` -- no dependency resolution, no rebuild, no
  re-verification. Two exposures: (a) ZIP extraction, `xcopy`, and `robocopy` all commonly
  preserve the archive's original mtime, so an updated script whose authored timestamp predates
  the last build is classified `fresh` and the OLD EXE runs; (b) non-`.py` inputs aren't consulted
  at all -- `requirements.txt`, `pyproject.toml`, `runtime.txt` are outside the scan, so a
  dependency or Python-version change with no `.py` edit is invisible to the freshness check.

  **Realistic scenario**: a colleague emails a fixed `analysis.py` inside a ZIP built last
  Tuesday. The user extracts it over the existing folder (mtime = last Tuesday), double-clicks,
  sees "Fast path: skipping PyInstaller rebuild", and the program runs with the OLD logic --
  nothing in the console indicates a stale artifact was preferred over their new file. README
  documents the mechanism accurately but not this failure mode; the "delete `dist\<env>.exe`"
  escape hatch only appears in the ambiguous-note panel, not the normal success panel.

  **Implemented: freshness is now a content-hash comparison, closing both exposures at once.**
  `HP_FAST_CHECK` (canonical source `tools/fast_check.ps1`, previously inline-only with no
  `tools/` file) now hashes the SAME `*.py` file set already scanned (unchanged filter), extended
  to include `requirements.txt`/`pyproject.toml`/`runtime.txt` when present -- a combined SHA256
  over each file's own `relpath|filehash` line, sorted by path for determinism. This structurally
  cannot be fooled by a preserved/backdated mtime (exposure a) and now sees dependency-file
  changes regardless of mtime (exposure b), closing both suggested fix directions at once rather
  than picking one. Two modes via a second positional arg: `check` (default, called from
  `:try_fast_exe`, unchanged call site) prints `fresh` iff a stored `~fast_check.hash.txt` exists
  and matches; a missing stored hash (first run under this fix, or an EXE built by an older
  `run_setup.bat`) is a safe, one-time-cost "not fresh" default, never a false "fresh." `write`
  (new subroutine `:write_fast_hash`, called from `:success`) unconditionally (re)writes the
  hash after a genuine fresh build attempt. Uses `[System.Security.Cryptography.SHA256]`
  directly, not `Get-FileHash`, per this repo's own "Prefer raw .NET types over Utility-module
  cmdlets" lesson (Utility-module auto-load is not guaranteed in the `-File` invocation shape
  embedded helpers run under on real Windows PowerShell 5.1, invisible to local `pwsh`/Linux
  testing).

  **A real bug in the first-shipped `write` gate, found by CodeRabbit's review of this same
  PR (#460) before landing.** The original gate was `if not defined HP_FASTPATH_USED call
  :write_fast_hash` -- but `HP_FASTPATH_USED` being unset does not prove a build actually
  SUCCEEDED this run; a skipped or FAILED rebuild also leaves it unset, and if a stale
  `dist\<env>.exe` from an EARLIER successful run was still sitting there untouched, this gate
  would write the CURRENT (changed) sources' hash paired against that OLD binary -- the next
  run would then wrongly trust the stale EXE as "fresh," silently reintroducing the exact class
  of bug this item exists to fix, just relocated one layer down. Fixed with a new, more precise
  flag, `HP_FRESH_BUILD_OK` -- reset once per fresh build attempt (alongside
  `HP_NUITKA_FALLBACK_USED` in `:run_entry_smoke`'s own init block) and set ONLY in the 4
  genuine build-success branches (PyInstaller producing `dist\%ENVNAME%.exe` cleanly, or Tier
  A/Nuitka succeeding after PyInstaller didn't, across all 3 of its own failure sub-branches) --
  never on any `:warn_build_incomplete` path. `HP_FRESH_BUILD_OK` being set already implies the
  fast path was not taken (a build can only be attempted after the fast path declines to fire),
  so this is a strictly more precise REPLACEMENT for the old `HP_FASTPATH_USED` check, not an
  additional condition alongside it -- `:success` now gates on `if defined HP_FRESH_BUILD_OK`
  alone. A later repair-loop rebuild (`:hidden_import_recover`/`:dll_bundle_recover`) failing
  after the initial build already succeeded does NOT unset the flag -- reasoned as correct,
  since those loops fix BUNDLING issues, not SOURCE CONTENT, so the already-built EXE from the
  same run still genuinely reflects the current sources even if a later repair attempt fails;
  `:write_fast_hash`'s own pre-existing `if not exist "dist\%ENVNAME%.exe" exit /b 0` guard
  remains the correct backstop for the rarer case where a repair-loop failure actually removes
  the file.

  **Coverage gap closed**: `tests/selfapps_fastpath_hash.ps1` (uv lane, non-gating for first
  landing) is the literal scenario this item asked for -- run 1 builds the EXE printing a V1
  token, and asserts `~fast_check.hash.txt` was genuinely written before proceeding (a
  CodeRabbit-review addition: without this, a completely broken write side would be
  indistinguishable from a working one, since a missing hash file also safely forces a rebuild);
  entry.py is rewritten to print V2 and its mtime backdated to 2001-09-09 (well before the EXE's
  own mtime) before run 2; asserts run 2's captured EXE stdout shows V2 (not V1) and the "Fast
  path: reusing" line is absent, proving a genuine rebuild happened rather than the old
  mtime-only check wrongly reusing the stale EXE. `tests/test_fast_check.py` unit-tests the
  isolated script directly via real `pwsh` (6 scenarios: no stored hash, write-then-fresh,
  backdated-mtime content change, dependency-file-only change, rewrite-after-change, missing
  EXE) plus a `PayloadSync` byte-equality check against `tools/fast_check.ps1`.
  `tests/harness.ps1`'s `batch.fastpath.hash_write` statically guards the `:write_fast_hash`
  wiring -- label exists, called from `:success` with the `HP_FRESH_BUILD_OK` gate, invokes the
  payload in `write` mode -- via SCOPED body extraction (bounded by each subroutine's own next
  label, another CodeRabbit-review fix: the original check used whole-file `-match`, which could
  pass even if the call or the write invocation were removed, as long as matching text happened
  to exist anywhere else in the file). See `docs/agent-ndjson.md` for the full row registry entry.

  **A second CodeRabbit review round on the same PR caught four more findings, all fixed before
  landing.** (1) A defensive `set "HP_FRESH_BUILD_OK="` was added at the very top of the file
  (alongside the pre-existing `HP_FASTPATH_USED=` reset, before the first `:try_fast_exe` call of
  the whole run) -- `:run_entry_smoke`'s own per-build-attempt reset sits past a preflight-failure
  early-return (`HP_PREFLIGHT_FAILED`), so a provider-cascade re-entry hitting that early return
  would skip the in-subroutine reset; no concrete exploit was confirmed against the current
  single-invocation call graph (every write site pairs a genuinely fresh build with unchanged
  sources even across this path), but the fix is a zero-cost, unconditional close of the whole
  class of risk regardless. (2) `:write_fast_hash` now captures the PowerShell write call's own
  exit code and logs `[WARN] Fast-path hash write failed; the next run will rebuild.` on a nonzero
  result, instead of silently deleting the helper and returning success either way -- matches this
  repo's own "Bootstrap must fail fast and explicitly -- no silent fallbacks unless explicitly
  logged" principle; still safe either way (a failed write leaves no stored hash, forcing exactly
  one more rebuild), just no longer silent. (3) `tests/selfapps_fastpath_hash.ps1`'s
  `hashWrittenAfterRun1` check was `Test-Path`-only (existence, not content) -- a truncated or
  malformed write would pass the same way a working one would, since a broken file is just as
  "not fresh" as a missing one to the read side. Now reads the file and validates it matches
  `tools/fast_check.ps1`'s own canonical format (a 64-char lowercase hex SHA256 digest, no
  trailing newline) via `hashContentValid`, folded into `$pass`. (4) The same test never confirmed
  its own core precondition -- that `entry.py`'s backdated mtime assignment actually took, and is
  genuinely older than the built EXE's own mtime -- before trusting run 2's outcome as evidence the
  NEW hash-based path (not the OLD mtime-only path, coincidentally rebuilding for an unrelated
  reason) did the detecting. Added `mtimePreconditionHolds` (compares `entry.py`'s and the built
  EXE's `LastWriteTimeUtc`), also folded into `$pass`. `.github/workflows/batch-check.yml`'s
  "Upload test logs" step gained both path-style variants for `~fast_check.hash.txt` under
  `tests/~selftest_fastpath_hash/` (a new observable artifact this PR introduced, per this repo's
  own coding guideline that every new artifact needs both slash-style upload paths) -- previously
  only the run logs/`~setup.log`/`~run.out.txt` were wired.

  **Closed, nothing left to implement** -- was left in CLAUDE.md's Active Backlog past its actual
  completion date; archived here as pure housekeeping (no new information), per this repo's own
  house rule that an item with nothing left to implement does not belong in the always-loaded
  file. Non-gating status for `tests/selfapps_fastpath_hash.ps1`'s first landing is a standing,
  repo-wide convention (see "CI lane gating maturity" periodic check), not open work specific to
  this item.

### Item 59 (closed 2026-08-23)

- **CodeRabbit's automated review did not run on PR #435, and needed a manual trigger --
  owner-requested standing process fix, not a code change.** This repo (fewer than 10 stars,
  Organization UI config) does not auto-review a PR; it posts a "Review available on request"
  gate comment instead, and that comment was left unanswered on PR #435. The owner explicitly
  wanted CodeRabbit's review going forward -- it likely would have caught at least one of the two
  stale-message findings below (a high-confidence external review caught them instead, working
  from the repo alone with no CI-log visibility).

  **Two concrete findings this pass caught, both fixed same-day (2026-08-15), that motivated
  filing this item**: (1) `run_setup.bat`'s own line-ending self-check panel (Item 44 above) still
  told a user to "re-download using git clone, not the Raw button" -- true before Item 44's own
  CRLF distribution fix, false and actively bad advice after it (steers a confused, git-less Prime
  Directive user toward a tool they do not have, instead of just re-downloading via the now-fixed
  Raw link). Fixed: the panel and its header comment now describe the check as defense-in-depth
  against a stale/re-saved copy, not a workaround for a still-broken distribution channel;
  `tests/selfapps_lineending_check.ps1`'s matching assertion updated in lockstep. (2)
  `:merge_git_config` (REQ-015) was still writing `*.bat eol=crlf`/`*.cmd eol=crlf` into every
  bootstrapped user's OWN `.gitattributes` -- the exact pattern this repo had just spent the whole
  CRLF distribution fix proving insufficient for itself, propagated into every user's own project
  that happens to contain `.bat` files and gets published to GitHub. Fixed to `*.bat -text`/`*.cmd
  -text`, matching this repo's own `.gitattributes`; `tests/selfapps_ux_hardening.ps1`'s
  `self.ux.gitattributes.merge` assertion and the REQ-015 spec in README.md updated in lockstep.
  Both fixes verified via the full sanity sweep before landing. (Item 60 above found and closed
  the FORWARD-facing gap this item's fix left behind -- an existing user's already-written
  `.gitattributes` from an older bootstrapper copy was never migrated, only a fresh write was
  corrected.)

  **Closed, not left open, once the standing procedure it established proved itself out**: the
  "reply `@coderabbitai review` after every PR open and fix-commit push" procedure has now run
  cleanly across several PRs in this session (including catching and resolving real findings each
  time) -- nothing further to implement, so there is no future work left for an Active Backlog
  entry to track. The procedure itself is documented as a standing rule in
  `docs/agent-lessons-learned.md`'s "CodeRabbit review requires a manual trigger on every PR"
  entry, not left implied only by this now-closed item.

### Item 61 (closed 2026-08-23)

- **The remaining Item 52/61 "Revised item scope" question -- is a SAME-LINE, self-contained
  `(`/`)` pair nested inside a real `if`/`for` block safe, the same way a top-level one is --
  is answered: NO, at any nesting depth, with or without a `>>` redirection prefix.** Confirmed
  via real `cmd.exe`, not reasoning alone, closing the item's own long-standing caveat that static
  reasoning about this exact hazard class had already been wrong three times before.

  **How the answer was obtained.** The maintainer approved building a dedicated,
  `workflow_dispatch`-only probe workflow (`.github/workflows/batch-paren-hazard-probe.yml` +
  `tools/probe_paren_hazard.ps1`, PR #461) rather than burning the full 8-lane matrix on a narrow
  parsing question. The probe generates a same-line fixture matrix (nesting depth 1-4, with/
  without a `>>` redirection prefix) plus a positive control reproducing the already-confirmed
  cross-line PR #408/#445 corruption, and reports which fixtures "survive" (print their own
  trailing marker) on a real Windows runner. Dispatching it hit a second, narrower blocker: the
  acting session's own GitHub integration returned `403 Resource not accessible by integration`
  on the `workflow_dispatch` API (confirmed against both repo-name casings) -- so the maintainer
  ran it manually from the Actions UI and pasted the result back.

  **Result: every same-line fixture corrupted, including the shallowest case tested** --
  `depth1_plain` (one level of `if 1==1 (...)` nesting, no redirection, the simplest possible
  same-line pair) failed identically to `depth2`-`depth4` and to both `_redir` variants, all with
  the same `"marker_after was unexpected at this time."` signature as the known-broken positive
  control. The control itself failed too (as expected), which per the harness's own built-in
  self-check confirms the tool was measuring real cmd.exe behavior, not an artifact. Nesting depth
  and the `>>` redirection prefix -- the two candidate distinguishing factors this item's own text
  left unresolved -- both turned out to be irrelevant: the only thing that matters is whether the
  pair is nested inside a real open bracket AT ALL. This subsumes and generalizes the earlier
  PR #445 finding (which only tested depth 4 with redirection).

  **Fix**: `check_delimiters.py`'s `pop()` no longer exempts a same-line close
  (`line == last.line`) from the prose-paren hazard check -- ANY `(` opened on an echo/rem line
  already nested inside a real open bracket is now flagged, whether it closes on the same line or
  a later one. A second, related gap found while verifying the fix against a real regression
  fixture: the echo-line detector (`is_bat_echo_line`) only matched a bare `echo` at the start of
  the line, so a redirected form like `>> "%LOG%" echo ...` -- the EXACT shape that broke in
  PR #445 -- was never recognized as an echo line at all, and its own paren pair went untracked
  regardless of the same-line fix. New `ECHO_LINE_RE` matches an optional leading redirection
  clause (`>`/`>>`, an optional file-descriptor digit, a quoted or bare target) before `echo`,
  closing that gap too. Both fixes are covered by updated/new tests in
  `tests/test_check_delimiters_import.py`: the old `test_paren_pair_on_same_echo_line_is_not_
  flagged` and `test_paren_pair_on_redirected_echo_line_deeply_nested_is_a_known_false_negative`
  (the latter explicitly said "if this assertion ever starts failing, it means Item 61's checker
  extension has landed -- update accordingly") are now `test_paren_pair_on_same_echo_line_nested_
  is_flagged` and `test_paren_pair_on_redirected_echo_line_deeply_nested_is_flagged`, both flipped
  to assert flagging; a new `test_paren_pair_on_same_echo_line_at_top_level_is_not_flagged`
  preserves the one shape that remains genuinely safe -- a plain top-level echo/rem with no
  enclosing block at all, where cmd.exe never needs to search for a block terminator at all.

  **Running the fixed checker against the real `run_setup.bat` surfaced 63 genuine, previously-
  invisible findings** -- more than double the earlier 26-cross-line audit, confirming the
  same-line gap was real and not just a theoretical corner case. All 63 were individually read in
  context and reworded to remove the literal parens (` -- ` or `,` in their place, matching the
  established template from the cross-line audit), in batches within one session, following this
  repo's "EXTREME CAUTION, one slice at a time" convention for a change touching this many call
  sites. `git diff` confirms every changed line across all 63 fixes is a `rem` or `echo` line --
  no executable code or functional log-message content changed (one user-facing echo line,
  "Dependencies were auto-detected (pipreqs)", was reworded to "...auto-detected via pipreqs";
  everything else was internal comment prose). `python tools/check_delimiters.py run_setup.bat`
  now reports zero findings; full `tools/run_sanity_sweep.sh` clean, 561 tests passing.

  **Closed, nothing left to implement.** `docs/open-questions.md` item 5 removed -- the question
  it registered (how to get real cmd.exe verification cheaply, and what the answer would be) is
  now fully answered and acted on. `docs/agent-lessons-learned.md`'s "A literal `(`/`)` inside
  `echo` text..." entry updated with the confirmed, final rule, replacing its own earlier
  "revised rule" language (which was the correct prediction, now evidence-backed rather than
  reasoned).

  **Follow-up fix, same PR: a real false-positive bug in the checker itself, found by a second
  CodeRabbit review round.** The "already nested" test that gates whether an echo/rem paren gets
  flagged was `bool(self.stack)` -- true the instant ANY bracket is already open, including a
  PRIOR prose paren from the SAME echo/rem line's own text, not just a genuine enclosing if/for
  block. Reproduced directly: `echo outer (inner (detail))` at genuine top level (no enclosing
  block anywhere) wrongly flagged its own second `(`, since the first `(` from the same line was
  already sitting on the stack by the time the second one was reached. Fixed by giving each
  `StackItem` a new `is_prose: bool` field (a pure per-line fact -- was this bracket opened on an
  echo/rem line at all, independent of stack state) and basing the hazard verdict on whether a
  genuine STRUCTURAL (non-prose) bracket is already open (`any(not item.is_prose for item in
  self.stack)`), not on stack non-emptiness. Verified against all three shapes: the reported false
  positive (now clean), the two already-established true positives (same-line and cross-line pairs
  genuinely nested inside a real `if(...)` block -- both still correctly flagged). New regression
  test `test_paren_pair_nested_inside_another_prose_paren_at_top_level_is_not_flagged`. No real
  instance of this shape existed in `run_setup.bat` itself (confirmed clean before and after the
  fix), so this closes a latent false-positive risk for future edits, not a live bug in the
  shipped file.

### Item 38 (closed 2026-08-30; PR #470 merged)

The same EXE was verified from two different working directories across run 1 (`:run_exe_
smokerun`, `pushd dist`) vs. every later run (`:try_fast_exe`/`:verify_no_exe_interpreter`, app
root) -- a CWD-relative-path app (e.g. `open("config.json")` next to the script, the way a
beginner naturally organizes adjacent data files) could flip its verdict between two consecutive
double-clicks with zero code change. Owner-approved decision (2026-08-29): unify both verification
points to the app root, not `dist\`, since the bootstrapper's job is "make it run" for how a
beginner's code is actually structured (adjacent data files at the app root), not an artifact of
PyInstaller's own output layout.

**Hint-honesty half closed first, independently (2026-08-23)**: `:exe_smokerun_hints` used to
unconditionally suggest `--add-data` for a missing-file failure regardless of whether the file was
genuinely bundled-but-missing (where `--add-data` helps) or CWD-relative (where it does nothing,
since `--add-data` places files under `_MEIPASS`, not the CWD). Fixed by branching on whether the
captured missing-file path is already under a genuine `_MEIxxxxxx` extraction folder. Went through
two real bugs found by CodeRabbit before landing: a naive `findstr /i "_MEI"` substring match had
false positives (a coincidental filename like `config_MEI.json`) -- fixed by anchoring to the real
path-component shape (`_MEI[^\\/]+` bounded by real path separators) via PowerShell instead of
`findstr`; and the extraction suffix is not always decimal digits (`_MEI00001a4c2`, hex letters
observed on the new `mei_genuine` test's own first real run) -- the regex was widened from
`_MEI[0-9]+` to `_MEI[^\\/]+` after this was caught.

**CWD unification implemented 2026-08-29**: `:run_exe_smokerun`'s `pushd dist`/`popd` removed;
`HP_SMOKERUN_EXE` is now a full `dist\%ENVNAME%.exe` path (not a bare filename needing `dist\` as
CWD); `~run.out.txt`/`~run.err.txt` default to plain CWD-relative names since the caller's CWD is
the app root now. `:exe_smokerun_hints` got identical treatment (must reproduce the exact launch
conditions of the run it explains). `selfapps_exedata_fail.ps1`'s former "plain" scenario (an
EXPECTED failure that depended on the old `dist\` CWD) became `tests/selfapps_exe_cwd_
consistency.ps1`, a POSITIVE two-run proof that a fresh build and a fast-path reuse agree on the
same CWD-relative app; the remaining `mei_substring`/`mei_genuine` XFAIL scenarios were unaffected
by the CWD change (their missing files are absent or `_MEIPASS`-rooted regardless of CWD).

**Deliberately deferred, unchanged**: two narrower-blast-radius `pushd dist\` sites --
`:offer_optimized_build`'s internal Nuitka-build verification, and `:hidden_import_recover`'s own
diagnostic re-run. Neither has a test asserting its specific CWD either way, so leaving them as-is
does not reintroduce the inconsistency this item closed for the primary, widely-hit path -- each
carries its own `run_setup.bat` comment naming the deferral, to be re-derived the next time either
subroutine is touched.

Confirmed via PR #470's own green CI run and merge -- `self.exe.smokerun.cwd_consistency` and the
updated `self.exe.smokerun.exedata.xfail` scenarios both pass for real.

### Item 42 (lever 1 closed 2026-08-24; lever 2 closed 2026-08-30; moved here 2026-08-30)

- **Console verbosity (lever 1) and the two fresh-build Y/N prompts' wording (lever 2) are both
  CLOSED.** Two independent, separately-implementable levers, deliberately not conflated: (1) tier
  `:log`'s console output so a beginner isn't shown `[DEBUG]`/`[TRACE]` noise alongside genuinely
  actionable `[WARN]`/`[ERROR]` text; (2) reduce/reword the two elective Y/N prompts every
  successful fresh interactive build shows (the post-execution checkpoint, and the optimized-build
  upsell whose failure hint references "Visual Studio Build Tools" -- meaningless to the target
  audience).

  **Lever 1, shipped**: `:log` now suppresses `[DEBUG]`/`[TRACE]`/`[INSTALL]` from the LIVE console
  by default (a substring-slice check inside `:log` itself, not `findstr`/piping -- message text
  can legally contain `&`); `[INFO]`/`[BOOT]`/`[WARN]`/`[ERROR]`/`[STATUS]`/`[REPAIR]`/`[HINT]`
  stay visible (`[STATUS]` is the "did my code work" readout; `[REPAIR]` explains why a build is
  taking longer without looking stuck; `[HINT]` is the most actionable post-failure text in the
  file). `~setup.log` is untouched -- suppression is console-only. New opt-in `HP_VERBOSE_CONSOLE=1`
  restores all three suppressed tags (REQ-019-compliant additive opt-in), documented in README.md.
  A companion `[INFO] Installing dependencies -- this may take a few minutes...` progress line was
  added for what was previously the single longest silent stretch in a fresh build (no prior
  `[INFO]`-tier line existed for the dependency-install phase at all).
  Four test dependencies on the OLD console-redirected-capture behavior were found and fixed in the
  same change (`tests/selfapps_pvw_overrides.ps1`'s two `PVW_WORKSPACE` scenarios,
  `tests/selftest.ps1`'s `self.stub.conda_perpkg`/`self.stub.conda_retry`) -- the last one caught
  only by a real CI failure after an initial grep-for-brackets sweep missed it, since its own
  assertion matches a bracket-free phrase. A follow-up exhaustive sweep (every real `[DEBUG]`/
  `[TRACE]`/`[INSTALL]` message body grepped bracket-free against the full `tests/` tree) confirmed
  no fifth dependency remains -- the correct methodology for this class of check going forward is
  searching by message body, not by tag string. New regression coverage:
  `tests/selfapps_console_tiering.ps1` (`self.console.tiering`, `uv` lane, non-gating).

  **Lever 2, shipped (maintainer decision 2026-08-30)**: keep the two prompts SEPARATE (matching
  each prompt's own distinct consent-gate mechanism and existing test coverage --
  `self.checkpoint.accept`/`.decline`, `self.optbuild.offer`'s 4 scenarios) rather than combine
  them into one ask, resolving both of `docs/open-questions.md`'s former sub-questions (entry now
  removed -- answered, not just re-scoped). The fix was exactly as small as the "is the remaining
  ask as small as adding an explicit (optional) cue" sub-question floated: `:run_postexec_
  checkpoint`'s existing one-line rationale now ends "...as an extra diagnostic check. (Optional)";
  `:offer_optimized_build`'s now ends "...runs faster once it is built. (Optional, safe to skip)".
  Neither prompt's own Y/N line changed (`Run again via the interpreter now? [Y/N]` /
  `Build the optimized version now? [Y/N]` were already exactly this wording). `:run_postexec_
  checkpoint`'s header comment also gained an explanation of WHY this diagnostic is worth offering
  even after a reported SUCCESS: the first run's exit code 0 is not 100% confirmation the app
  actually worked correctly -- a frozen EXE can differ from source in bundled resources, DLL
  binding, etc. (see "Honest ambiguous-exit messaging" in `docs/agent-interconnect.md`) -- so the
  interpreter path is generally the more reliable one to catch a real problem the EXE's own exit
  code alone would not surface. No test depended on the exact old wording (only substring matches
  on `Verification finished...`/`Want to build an optimized version too?`, both untouched by this
  change); `docs/demo-bootstrapper-output.md`'s transcript excerpts were updated to match.

### Item 62 (closed 2026-10-09; PR #475)

- **The PEP 723 reader now accepts the header the bootstrapper itself writes.** Symptom: after
  REQ-005.11 write-back (`uv add --script`) put a header in the user's file, the next run printed
  `PEP 723 block found but dependency list is empty or malformed; falling back` and the recorded
  dependencies were ignored. Cause: `:extract_pep723_requirements` was an inline `-Command` that
  accepted only `# "pkg"` (one space, no comma); uv writes `#     "pkg>=x",` (four spaces, trailing
  comma, CRLF on Windows). Fix: the extraction moved to an embedded Python helper,
  `tools/pep723_extract.py` (`HP_PEP723_EXTRACT`, run via `%HP_PY%`), that accepts CRLF, any `#`
  spacing, either quote style, trailing commas, comments after an item, one-line or multi-line
  arrays and trailing whitespace on the fences, and prints a one-line reason to the setup log when it
  finds nothing (`pep723_extract: N dependencies` otherwise).
- **Test-first, as required.** The regression test landed alone and was red in blocking CI (run
  `37925174074`: `self.pep723.uvformat` failed in all 8 lanes, plus the real-uv round-trip row in the `uv` lane, nothing else new). After the fix
  (run `37938844739`) `self.pep723.uvformat` is green in all 8 lanes, and the `uv` lane's real-uv
  `self.pep723.writeback.roundtrip` (run 1 writes, run 2 reads back) and `...idempotent`
  (byte-equal second run) rows are green. Unit coverage: `tests/test_pep723_extract.py` (payload
  sync, Python 3.9 grammar guard, the layout `uv add --script` writes in LF and CRLF).
- **One test had to change with the fix.** `self.pep723.writeback.trailing_ws_malformed` seeded
  `dependencies = ["click"]` and asserted click was gone after the broken header was replaced; that
  held only while the old reader could not see one-line arrays. Now click is read, installed and
  correctly kept in the rewritten header. The fixture seeds a `[tool.pvw_stale_marker]` table
  instead, which the reader ignores and uv keeps in a valid header, so it survives only if the block
  was not replaced. Rule for similar tests: a "stale content must be removed" marker must be
  something the fix does not legitimately start reading.
- **Not caused by this item**: the other red rows in run `37938844739` were already open before it:
  `self.exe.warnfix.venv_repair` and `self.cascade.exec` (`uv` lane) and `self.exe.smokerun`
  (`cache` lane); see Active Backlog Item 35.

### Item 69 (closed 2026-10-10; no code change)

- **The quoted run line the post-flight briefing prints is correct as printed.** Field note (late
  Aug): "The post-flight debriefing stated "C:\...\miniconda3\...\python.exe" "main.py" but it
  seems like the quotes are offending when I try to run it with both wrapped in quotes like that
  manually." The line is `"%HP_PY%" "%HP_ENTRY%"` at two print sites (`:pfb_runapp`,
  `:noexe_runapp`), identical in the conda, uv and cascade lanes; only `HP_PY` differs.
- **CI result** (`tests/selfapps_postflight_runline.ps1`, `uv` and `justme-test` lanes, non-gating,
  run `37996430244`, rows `self.postflight.runline.verbatim` and `.variants` read from the job logs):
  the line runs the app exactly as printed in Command Prompt with the uv venv python and with the
  conda env python. Curly quotes fail with "The filename, directory name, or volume label syntax is
  incorrect" (cmd rc 123), the field note's symptom, so a paste that turned straight quotes into
  curly ones is the only reproduction (still a hypothesis for the maintainer's machine, who later
  found the pasted line worked). With a space in the path the quotes around `python.exe` are
  required: quoted works, unquoted fails with cmd rc 9009. Windows PowerShell 5.1 rejects the line
  as printed (a parse error at the second quoted string) and accepts it with a leading `& `; the
  maintainer pastes into Command Prompt, so no hint was added (decision card, 2026-10-10: "Close,
  no change").
- **Keep the quotes.** The check stays in CI as a regression guard against anyone changing the
  printed line (the `verbatim` row fails the script if it stops working in cmd).

### Item 63 (closed 2026-10-10; PR #478)

- **One unreadable `.py` no longer hides every import.** Symptom (Aug, confirmed again 2026-10-09 on
  the maintainer's own folder): pipreqs 0.4.13 stopped the whole scan and the bootstrapper summarized
  that as "zero requirements: no imports found". Cause: pipreqs opens each file with the locale
  encoding (cp1252 on Western Windows before Python 3.15) outside its try block, so one valid UTF-8
  file with no coding cookie holding U+201D (bytes `E2 80 9D`, 0x9D undefined in cp1252) raised a
  bare `UnicodeDecodeError` that names no file. Fix: `tools/pipreqs_precheck.py`
  (`HP_PIPREQS_PRECHECK`, run via `%HP_PY%` from `:pipreqs_precheck`) reads every `.py` first
  (declared or detected encoding, then `ast.parse`); when something needs rewriting or must be left
  out it writes a UTF-8 copy of the tree (re-encoded files, empty stubs for the unreadable ones so
  their names stay local modules) and pipreqs scans that. Every pipreqs invocation now passes
  `--encoding utf-8`, each file left out is named in a `[WARN]` line on the console and in
  `~setup.log` (first 25, then a count), and a pipreqs `Traceback` is reported as a crash with its
  log in `~setup.log` instead of "no imports found".
- **Test-first, as required.** The scenario `tests/selfapps_pipreqs_encoding.ps1` (`real` lane,
  gating; rows `self.pipreqs.encoding.curly_quote`, `.mixed_files`, `.never_no_imports`) landed alone
  and was red in blocking CI (run `38016490842`, head `10893bd`): on `real` exactly those three rows
  failed with `pyEncoding` `0 cp1252` and the real `UnicodeDecodeError ... byte 0x9d`; every other
  lane was green and the diagnostics site published. After the fix (run `38024966657`, head
  `4edb7ed`) the three rows are green on `real` (`encodingOk:true`; `mixed_files` names both left-out
  files in the setup log and on the console, `warnCount` 4 = two files in each place), `real`,
  `conda-full`, `cache` and `justme-test` have no failing rows, and the `uv` lane shows only its five
  already-open rows (Item 35: `self.cascade.exec`, `self.exe.warnfix.venv_repair`; Item 80:
  `self.exe.build.tiera`, `self.exe.tiera.hidden_skip`, `self.optbuild.offer`). The pre-check also
  ran on every other bootstrap in the run and left nothing out (`0 left out` lines), so no existing
  scenario changed. Unit coverage: `tests/test_pipreqs_precheck.py` (payload sync, exit codes, report
  caps, SyntaxWarning suppression).
- **Rule that came out of it.** A scenario about locale-encoding behavior must force
  `PYTHONUTF8=0` and fail unless the interpreter reports `0 cp1252` (Python 3.15 defaults to UTF-8
  mode, and uv now provisions 3.15), otherwise it passes without exercising the bug. See
  `docs/agent-lessons-learned.md`'s pipreqs entry.
- **Follow-up (PR #480): the two CodeRabbit Major findings were first judged rare, then fixed at the
  maintainer's request.** (a) The staging directory `%TEMP%\pipreqs_stage` was shared between project
  folders, and each scan deletes it, so two projects bootstrapping together could delete each other's
  copy. (b) If copying the staged output back to `requirements.auto.txt` failed (an older file that is
  read-only or open in another program), the older file was accepted as this run's result: `rc 0 and the
  file exists` held, the summary said the scan worked, and the stale list could be promoted to
  `requirements.txt` and installed. An earlier version of this entry said the older robocopy fallback
  behaved the same way; that was wrong, the fallback already failed the scan on a failed copy-back. The
  fix keeps the empty-stub design (dropping unreadable files would turn their imports into false
  requirements): the old `requirements.auto.txt` is deleted before the scan, a failed write is a failed
  scan that names the file on the console, the old file is never promoted, and the temp folder is named
  per run. The maintainer's question whether the Item 48 write check could head this off: it cannot, it
  only proves the folder accepts a new file, not that one existing file can be replaced.
- **Follow-up test-first evidence.** `tests/selfapps_pipreqs_output.ps1` (rows
  `self.pipreqs.output.readonly_replaced`, `.temp_isolated`, `.locked_named`) landed alone on PR #480 and
  was red in blocking CI (run `38040595110`, head `6de7263`): on `real` exactly those three rows failed,
  for the expected reasons (`oldSixStillIn:true` with no `colorama`; `sentinelSurvived:false`;
  `summaryPhaseFailed:false` and `consoleNamesFile:false` while the old file stayed locked), the
  `encoding` rows stayed green, and no other lane showed a new failing row.
- **Follow-up, third review finding (same PR): a delete that failed was not remembered.** CodeRabbit
  pointed out that when the old `requirements.auto.txt` is held open, the delete before the scan fails,
  and if every scan then crashes no copy-back ever runs, so `HP_PIPREQS_AUTO_UNTRUSTED` stayed unset and
  the old list was promoted to `requirements.txt` and installed. Fixed: the flag is also set when the
  delete leaves the file in place, a scan that exits 0 clears it (that scan wrote the file),
  `:after_pipreqs_run` calls `:pipreqs_output_blocked` just before the promotion guard so the console names
  the file on this path too, and the console warning is printed once per run with wording that no longer
  claims the scan finished.
- **Third-finding test-first evidence.** Row `self.pipreqs.output.locked_crash` (clean folder, old file
  `six==1.16.0` held with `FileShare.Read`, `REQUESTS_CA_BUNDLE` pointing at a missing file so every
  pipreqs scan dies in its PyPI lookup) was red alone on `real` in two blocking runs. `38055499009` (head
  `322eede`): `resolvedHasOldDep:true`, `requirementsHasOldDep:true`, `consoleNamesFile:false`, summary
  `Phase: failed (staging pipreqs failed`, but `crashSeen:false`, because the test read `~setup.log` and on
  this path the traceback stays in `~pipreqs_direct.log` (the old file is still populated, so the run falls
  through to the staging scan). That made the row red for a reason the test had not proved, so the test was
  corrected and re-run: `38064363171` (head `8ce95cd`) showed the same product symptoms with
  `crashSeen:true` and `scannedInPlace:true`, and the other three output rows and the three `encoding` rows
  green. Green on the fix: `38073463840` (head `cb7aa4c`), all 143 rows of the `real` snapshot pass and
  `locked_crash` reads `crashSeen:true`, `resolvedHasOldDep:false`, `requirementsHasOldDep:false`,
  `consoleNamesFile:true`, `Phase: failed (staging pipreqs failed`; `conda-full`, `justme-test`,
  `contract-uv`, `contract-uv-fail` and `uv-dl-fallback` have no failing rows, `cache` shows only
  `self.exe.smokerun` and `uv` only `self.cascade.exec` and `self.exe.warnfix.venv_repair` (both already
  tracked, Item 35). Two smaller test fixes came from the same work: `locked_named` first went red on the
  FIXED code (run `38049036330`, head `3c1859d`) only because its guard looked for "scanned a UTF-8 copy" in
  the scan summary and a failed scan now ends with a failure summary, so the guard also accepts the setup
  log line that announces the copy (`Test-UsedCopy`); and the first `locked_crash` version read the wrong
  log for `crashSeen`.
- **Found while fixing it, not fixed (filed as Item 81 in `CLAUDE.md`).** The older robocopy fallback
  writes `~pipreqs_stage.log` by a relative path after `pushd` into the copy, so the log is deleted with the
  copy: a failed staging scan leaves `<log tail unavailable>` in `~pipreqs.summary.txt` (visible in the green
  run's `locked_crash` summary) and no traceback in the setup log.

### Item 64 (closed 2026-10-11; PRs #482 and #485)

- **Noise no longer reaches warnfix.** Symptom (Aug-Sep field report): a program that imports pandas, or only
  `multiprocessing`, sent dozens of names to warnfix (`multiprocessing`, `tkinter`, `pyimod02_importers`,
  `AppKit`, and pandas' own optional backends). It tried to install all of them: a run of more than 30
  minutes, the cascade prompt, and a build failure from PyQt5 and PyQt6 installed together. This violated
  README REQ-005.9 as written. The mechanisms (stdlib list, PyInstaller's own modules, installed `X.attr`,
  `SKIP` growth, pywin32 translations, then the importer rule) are recorded in this file's "Dependency
  Strategy Rationale" section under the `parse_warn.py` entries for slice 1 and slice 2; they are not
  repeated here.
- **Slice 1 (PR #482).** Scenario `tests/selfapps_warnfix_noise.ps1` (`self.warnfix.noise.stdlib`, `real` and
  `conda-full`) was red alone in run `38089448746`, green after the fix in run `38098172664`.
- **Slice 2 (PR #485).** Scenario `tests/selfapps_warnfix_library.ps1` (`self.warnfix.noise.library`, `real`
  lane): red alone in run `38110474824` (60 install attempts, a cascade candidate, six new unit tests
  failing), green in run `38118825368`. CodeRabbit then found two real ways the importer rule could swallow
  the user's own import (a folder named like `my-packages`; a user module named like a stdlib module);
  the five unit tests that pin the user's own code were red alone in run `38122977139`, green after the
  fix in run `38136798354`. The merge-head run `38141042628` (head `0dd945e`, merged 2026-10-11 14:08Z)
  was read from its own artifacts: `real` and `conda-full` had zero failing rows, `self.warnfix.noise.library`
  passed with `attemptedCount` 0, `repairFailed` 0, no cascade candidate, 55 pandas warn lines present and
  the EXE exit 0, and `self.parse_warn.pytest` and `self.pytest.unit` passed (702 passed, 2 skipped).
- **Payload budget.** `HP_PARSE_WARN` is 8096 characters, 95 under the 8191 limit (an earlier note in
  `CLAUDE.md` said 503, before the review fixes). The next change to it must shrink or split the payload first.
- **Left open on purpose.** A library's hard dependency that is genuinely missing is no longer repaired from
  the warn file; it surfaces at run time, which is Item 65's job. Item 80's Nuitka version still needs
  confirming in a `uv`-lane setup log before that item closes.

### Item 67 (closed 2026-10-11; PR #488)

- **A first argument that is not an existing `.py` file in the folder now stops the run with a usage
  message.** Symptom (2026-08-31 field note): `run_setup.bat arg1 arg2`, typed with no entry file, took
  `arg1` as the entry if any file of that name existed, or ignored it otherwise; with the cached EXE
  present the fast path launched it with `arg2` as its only argument, the EXE exited non-zero, the
  bootstrapper discarded a working EXE and rebuilt it. Cause: nothing validated `%1` before `:try_fast_exe`
  or either `:determine_entry` call. Fix: a block after the REQ-011 check (empty is fine; `*` or `?` is
  rejected because `if exist` treats them as patterns; otherwise `%1` must be an existing `.py` as typed, or
  `%1.py` must exist, which is logged as the resolved name) that stops with a usage message, status
  `error`, exit 1 and a released REQ-024 lock. `HP_ENTRY_FILE_ARG` carries the normalized name to both
  `:determine_entry` call sites. Program arguments (`%2` onward) stay optional and are forwarded as before.
  README REQ-002 item 0, REQ-011 and REQ-026 describe it; the interconnect map has a "First-argument check"
  entry.
- **Found while testing, fixed in the same change.** The REQ-011 stop (a dragged file from another folder)
  did not release the REQ-024 lock, so the next double-click in that folder met "setup already running" for
  up to two hours. Row `self.entryarg.stops_release_lock` covers it.
- **Test-first, as required.** `tests/selfapps_entryarg.ps1` (`real` lane, gating; rows
  `self.entryarg.noext`, `.csv`, `.missing`, `.wildcard`, `.directory`, `.stops_release_lock`) landed
  alone (the first five; `.directory`, a folder named like a script, came from a CodeRabbit finding) and was
  red in blocking CI (run `38147523685`, head `d1402bc`): on `real` exactly those five rows failed and no
  other row did. For the expected reasons: `noext` built from `main.py` (`helloEntry:false`, `resolvedMsg:false`);
  `csv`, `missing` and `wildcard` exited 0 with no usage line and `Fast path: reusing` in the log; `missing`
  discarded and rebuilt the good EXE (`exeUntouched:false`, the original symptom, and the run's log ends in
  a full SETUP COMPLETE banner), which is also why `wildcard` read a changed EXE after it; the run after
  `stops_release_lock`'s early stop met `REQ-024: setup already running (lock held, not stale)`. Fix run:
  recorded in the PR #488 description.
- **Two things the test taught.** `~setup.log` is rotated only past 10 MB, so a per-run absence check has to
  read only the bytes the run appended; and `if exist "%~1.py"` with `%1` = `*` matches any `.py`, so a
  wildcard argument needed its own rejection and row. See `docs/agent-lessons-learned.md`.
- **The new check turned two older rows red, which was the test script's bug.** `tests/selftests.ps1` ran
  `cmd.exe /c "run_setup.bat *> log"`; cmd has no `*>` operator, so the bootstrapper received a literal `*` as
  its first argument and only stdout was redirected. The wildcard check rejected it and `self.bootstrap.state`
  and `self.empty_repo.msg` went red on every lane (run `38158635455`). Fixed in the script with
  `> log 2>&1` (run `38178385508` was green on all lanes).
- **Fix runs.** All six `self.entryarg.*` rows were green on `real` in run `38178385508` and again in run
  `38879165683` (head `1398257`, after the rejected-run rows were tightened to exit code exactly 1: the
  rows record exit 1 and a usage line, not just a nonzero code). The latter run had zero failing rows on
  all eight lanes. A fresh run after each later merge of `main` (Item 65 slice 1, then Item 83) is read before this merges.

### Item 83 (closed 2026-10-16; PR #492)

- **The pre-flight syntax check no longer aborts a valid program or leaves a `.pyc`.** Symptom (found by the
  test-suite gap map, README REQ-021): `:preflight_compile` ran `python -m py_compile` on the entry file.
  py_compile writes `__pycache__\<entry>.cpython-*.pyc`, so when it could not (a read-only folder, a locked-down
  machine, a plain file named `__pycache__`) it exited 1 for a valid program and the bootstrapper said "Your
  Python program has a syntax error" and stopped with status `error`; when it could write, it left the `.pyc` in
  the user's folder. Fix: an emitted helper (`~preflight_check.py`, `HP_PREFLIGHT_CHECK`, source
  `tools/preflight_check.py`) compiles in memory with the interpreter's own `compile()` (not `ast.parse`, which
  misses a `return` outside a function), so nothing is written and nothing depends on the folder's state.
- **Test first.** `tests/selfapps_preflight_pycache.ps1` (real lane, gating) went in alone: red run `38878806184`,
  read from the `real` artifacts, 148 rows with exactly the two expected failures,
  `self.preflight.pycache.unwritable` (REQ-021.4) and `self.preflight.pycache.litter` (REQ-021.5); the guard row
  `self.preflight.syntax.compiler` (REQ-021.6) passed before and after by design.
- **A second call site.** The `unwritable` row's real cause was one step earlier than the entry check:
  `:verify_find_entry_helper` also ran `py_compile`, on the bootstrapper's own `~find_entry.py`, and the run
  stopped with `Could not determine entry point`. It now uses the same helper and fails open the same way (only
  exit 1 is a syntax error; any other result logs a `[WARN]` and continues), and the
  `helper.find_entry.syntax` row reports `details.checked` (`false` = not verified). The row also reports
  `entryNotFound` and `helperCheckFailed`, so a stop at either stage names itself.
- **Green evidence.** Fix run `38887405702` (head `ac3228f`) and the merged-head run `38913598089` (head
  `bed8f72`, main with PR #487 merged in) were each read from their own artifacts on all eight lanes: zero
  failing rows everywhere; on `real` the `unwritable` row passed with `statusState` `ok`, `programRan` true,
  `entryNotFound` false and `helperCheckFailed` false, the `litter` row with no `.pyc` left, and the compiler
  guard with `reachedBuild` false.
- **Also shipped in the same PR.** `tools/check_delimiters.py` flags a second `if` on an `else if` line (the cmd
  dangling-else shape from PR #491), `tests/test_req_trace.py` requires a shall under every goal and a
  criticality tag on every numbered shall, README REQ-021 became a goal plus shalls with a Terms section, and
  AGENTS.md gained "Writing README requirements".

### Item 84 (closed 2026-10-17, PR #496; filed 2026-10-16 from lane 2's reading of PR #488's CI run)

- **A red harness hid every self-test row, and the CI step swallowed `run_tests.bat`'s exit code.**
  `run_tests.bat` ran `tests\selftest.ps1` and `tests\selftests.ps1` only when `tests\harness.ps1` exited 0, so one
  red `batch.*` row removed every `selftest.ps1` row from all eight lanes (run `38962853577`: "Static test exit
  code: 1", no "Running bootstrap self-tests"). An absent row cannot be red, so a red-first self-test row could not
  be shown red while the harness was red, and a real regression there stayed hidden until the harness was green. A
  second, narrower hole sat beside it: the CI step "Run tests (map empty repo to success)" exited 0 whenever the
  repo root status said `no_python_files`, which is true in every lane, so `run_tests.bat`'s exit code never reached
  the job. Red rows were still caught by "Gate on NDJSON results"; a script that crashed after writing some green rows
  kept the lane green. No gating reason for either was found in the repo (no comment, doc or history); the harness
  gate saved about 10 to 19 minutes per lane when it was red.
- **What shipped.** `tests/selfapps_runtests_contract.ps1` (every lane, gating from its first run) runs a copy of the
  real `run_tests.bat` against stub scripts: `self.runtests.all_green`, `.harness_red`, `.selftest_red`,
  `.selftest_unreported`, `.selftests_unreported`, `.summary_locked`. `run_tests.bat` always runs both self-test
  scripts, deletes each old summary file first (and fails when it cannot), and fails when a script exits 0 without
  writing its summary. The CI step is renamed "Run tests (run_tests.bat)", the mapping is gone and it ends in
  `exit $rc`. `tests/test_run_tests_step.py` pins the step and the contract script's own exit lines.
- **CI evidence, each read from the lane's own artifacts.** Red run `38985767294` (head `b7822fe`, seven lanes read):
  exactly four red rows on each, `harness_red`, `selftest_unreported`, `selftests_unreported` and `self.pytest.unit`
  (only `test_workflow_step`); `all_green` and `selftest_red` green. Canary run `38990735137` (a deliberately red
  `batch.canary.deliberate_red` harness row, reverted afterwards): on all eight lanes the "Run tests" step failed with
  the harness at exit 1, the post-harness file held the canary and 40 `self.*` rows, the pre-harness rows stayed
  green, the artifacts uploaded, "Gate on NDJSON results" failed the lane and the Pages publish still ran; the
  registry check was red only for the canary id. Red run `39005111056` (head `2c1b7e2`) for the two defects the
  canary run turned up, below.
- **Two defects found in the first version of the fix, both by reading a run.** (1) The contract STEP failed on all
  eight lanes with every row green (`Process completed with exit code 1.`): a `pwsh` `run:` step appends
  `exit $LASTEXITCODE`, and the script's last native command was the stub-driven `run_tests.bat` copy, which exits
  nonzero by design. The fix is an explicit `if (<any row red>) { exit 1 }` then `exit 0` at the end of the script;
  `ContractScriptSetsItsOwnExitCode` pins it. `selfapps_pvw_overrides.ps1` has the same latent shape and is not
  touched here. (2) A summary file that cannot be deleted (held open with `FileShare.Read`) let a script that exits 0
  without writing pass on the stale file; `.summary_locked` reproduces it and the batch now reports and fails.

### Item 75 (closed 2026-10-23, PR #503; umbrella from the Aug-Sep 2026 field report)

- **What the umbrella asked for.** Real-app end-to-end scenarios modelled on the maintainer's own runs, each asserting
  on intermediate files and log lines and not only the exit code: (a) a multi-file pandas + Excel app with no
  `requirements.txt`, (b) the same app run twice with a `requirements.txt` edit in between, (c) `%1` misuse. (c) already
  shipped as Item 67 (`tests/selfapps_entryarg.ps1`); (a) and (b) are `tests/selfapps_realapp_pandas_excel.ps1`.
- **What shipped.** One folder, three bootstraps, no skip hook, `real` lane only, gating from its first run (a new test
  gates; the soak rule is for promoting an existing row). The app is `main.py`, a sibling module and a sibling package
  (names no PyPI project uses); it writes an `.xlsx` next to the EXE, reads it back with pandas and writes a token file.
  Rows `self.realapp.first_run`, `.deps_discovered`, `.local_modules`, `.fastpath_rerun`, `.edit_rerun`
  (`docs/agent-ndjson.md`). Each row records its sub-checks by name, so a red row says which one failed. Three README
  requirements were corrected from what the rows showed: REQ-007's freshness test is a content hash, not an EXE
  timestamp, and the one-line "Fast path: not reusing" notice is now a shall; REQ-008 gained the elevation record and
  the NI-VISA failure notice (Item 78 slice 1); REQ-005.12 gained the local-name rule below.
- **Found on the first run: Item 88 (below).** The red-test run (`39972748549`, head `e66b22b`, planted wrong values)
  turned up a real default-path failure, not only the planted reds. The red proof for the planted values is the same run:
  each row's `details` shows the planted expectation next to what was read.

### Item 88 (closed 2026-10-23, PR #503; filed 2026-10-23 from the Item 75 real-app run)

- **A sibling module of the program was installed as a dependency, and one unknown name sank the whole install.**
  `uvx autopep723 check main.py` listed the app's own sibling module and package (`pvw-realapp-sheetio`,
  `pvw-realapp-report`) among the third-party imports, `tools/autopep_merge.py` appended them to `requirements.txt`, and
  the single atomic `uv pip install -r requirements.txt` then failed on the first name PyPI does not have
  (`uv pip install -r requirements.txt failed; some packages may be missing.`). Nothing in the list was installed,
  including pandas, openpyxl and xlsxwriter that pipreqs and the heuristics had found correctly. Run 1 of the scenario
  read: installed set without pandas, warnfix installing `pandas` alone, the EXE built without openpyxl and
  `ModuleNotFoundError: No module named 'openpyxl'` from the verification run (exit 1, no token). pipreqs itself is not
  at fault: it counts every `.py` basename and folder basename in the tree as local. The uv lane only; conda and the
  other providers never run the autopep723 merge.
- **Evidence (red run `39972748549`, `real` lane, pre-harness rows).** `self.realapp.local_modules`:
  `autopepReportedLocal` and `localInRequirements` both `["pvw-realapp-sheetio","pvw-realapp-report"]`,
  `localInstalled: []`, `installFailedWarn: true`; `self.realapp.deps_discovered`: pandas, openpyxl and xlsxwriter all
  not installed, `repairBlockRan: true`, `attempted: ["pandas","pandas"]`; `first_run`: `smokeExit: 1`, empty token.
- **Fix.** `tools/autopep_merge.py` collects the program's own names (every `.py` stem and folder name below the
  requirements.txt folder, PEP 503 normalized, skipping the folders pipreqs ignores, hidden folders and tilde files) and
  skips a discovered dependency whose name is in that set, writing `skipped local: a,b` to the setup log. Payload
  `HP_AUTOPEP_MERGE` re-synced (line 6207 characters, margin 1984). README REQ-005.12 states the rule as a shall. Unit
  tests `LocalNames` and `MainSkipsLocalModules` in `tests/test_autopep_merge.py` failed first (6 failures), the CI row
  `self.realapp.local_modules` was read red for its real reason before the fix was pushed (early-push rule).
- **Known and not fixed.** A program whose sibling module shares a name with a real PyPI package it also needs (a local
  `requests.py` next to code that imports the real `requests`) loses that dependency; that program is already shadowed
  at run time, so skipping the name matches what Python would import. The conda lane has no equivalent step.
- **Decided, kept: the walk covers the whole tree below the `requirements.txt` folder, not only its top level** (CodeRabbit,
  PR #503). A name that exists only in a nested folder (`utils/sheetio.py`) is skipped too. A missed skip can sink the
  whole atomic install, while a wrong skip drops one dependency that the warnfix repair is expected to recover, and it
  matches pipreqs, which also counts every nested file and folder name as local. Narrowing it is a new decision, not a fix.

### Item 73 (closed 2026-10-17; PR #488)

- **A failed PEP 723 write-back now logs the reason uv gave.** Symptom (2026-08 field report): `~setup.log`
  showed only `ERROR:uv_rc_1`, so nobody could say why the `# /// script` header was not written. Cause:
  `tools/pep723_writeback.py` threw uv's stderr away. Fix: the last five non-blank lines of a failed uv call
  (each cut to 200 ASCII characters) go to stderr, which the batch already appends to `~setup.log`, for the first
  call and for the strip-and-retry call. A successful call logs nothing. `HP_TEST_PEP723_UV_ERR` makes the helper
  act as if uv had failed, so the real-lane scenario needs no network.
- **Test first.** `tests/selfapps_pep723_uverr.ps1` (`real` lane, gating, row `self.pep723.writeback.uverr`) plus six
  unit tests in `tests/test_pep723_writeback.py` landed alone: red in run `38962853577` (head `7da1dcb`), where the
  log said `PEP 723 header write-back succeeded via uv add --script` because the hook did not exist yet and the
  app file had been rewritten (`appUnchanged:false`). Green with the fix in run `38984687670` (`reasonOne`,
  `reasonTwo` and `appUnchanged` all true) and again in `39004972181`.

### Item 70 (closed 2026-10-17; PR #488)

- **The data-file and hidden-import hints name actions the user can take.** The genuine `_MEI` data-file hint said
  `Consider adding: --add-data ...` and the hidden-import hint said `Consider adding: --hidden-import=X`, both
  PyInstaller flags a double-click user has no way to pass. The first now says the bootstrapper does not bundle
  data files and to keep the file next to the built `.exe`; the second says to add the module to `requirements.txt`,
  which the bootstrapper installs and rebuilds from. A `PVW_` passthrough was not built (it would touch every
  rebuild line); `docs/plan-field-report-2026-10.md` records why.
- **Test first.** `self.hint.hidden_import.wording` (`selfapps_exedyn_fail.ps1`) and the `mei_genuine` expectation
  (`selfapps_exedata_fail.ps1`) were red in run `38962853577` (`hintMentionsRequirements:false`; `hintCorrect:false`
  with a genuine `_MEI` path seen) and green in `38984687670` and `39004972181`.

### Item 76 (closed 2026-10-17; PR #488)

- **Every file the bootstrapper writes at the top of the app folder now takes a tilde, so the standard ignores keep
  it out of the user's git history (README REQ-015).** `dependency_source.txt` became `~dependency_source.txt`
  (the `:success` writer, its console line and the three CI collection points), and the new litter row found two
  more writers nobody had listed: `.ci_bootstrap_marker` (written empty at the top of every run, now
  `~ci_bootstrap_marker`, with the harness check and the three workflow steps that touch it) and
  `requirements.autopep.txt` (autopep723's raw output on the uv-first lanes, now `~requirements.autopep.txt`).
- **Test first.** `self.litter.appfolder` (`tests/selftest.ps1`, enforced on every lane; a top-level entry passes if
  it is tilde-prefixed or in the row's short allow-list, and the record `~dependency_source.txt` must exist) plus
  `tests/test_dependency_source_file.py`. The litter row could not be read red in the first run, because a red
  harness row stops `run_tests.bat` before `selftest.ps1` (see Item 84 and `docs/agent-lessons-learned.md`); it was
  read red in run `38984687670`: `listed:true`, `record:false`, litter `dependency_source.txt` on every lane plus
  `.ci_bootstrap_marker` everywhere and `requirements.autopep.txt` on the uv-first lanes. Green on all eight lanes in
  `39004972181` (`litter:[]`, `record:true`).

### Item 78 slice 1 (closed 2026-10-17; PR #488; slice 2 is the next entry)

- **The log says whether the run was elevated, and a failed NI-VISA install is no longer silent.** One
  `:detect_elevation` subroutine (`fsutil dirty query`, `HP_TEST_NOT_ELEVATED=1` to simulate a non-admin run)
  feeds both the new per-run `[INFO] Elevated: yes|no` line and the Miniconda AllUsers branch, which used to carry
  its own copy of the test. The two NI-VISA `install_failed` sites (download, post-check timeout) print a console
  `[WARN]` that says the driver is missing, that the pyvisa package is installed anyway, and that talking to real
  instruments needs the driver. Neither is fatal.
- **Test first.** `self.elevation.logged` (`tests/selftest.ps1`, every lane; `count` must be 1) was read red in run
  `38984687670` (`count:0` on every lane) and green in `39004972181` (`count:1`, `value:"yes"`; `justme-test`,
  which simulates a non-admin run, reports `"no"`). `pyvisa.nivisa.warn` (`selfapps_pyvisa.ps1`, `real` and
  `conda-full`, which already reach `install_failed` with installer exit `-125202`) was red with
  `installFailed:true`, `warnShown:false` in `38962853577` and `38984687670`, green in `39004972181`.

### Item 68 (closed 2026-10-17; PR #488)

- **Wording that told the user something untrue or useless now tells the truth.** The fail-fast probe line says
  `still running after 10 seconds` instead of `10000ms`; the Nuitka fallback and optimized-build messages say the
  build can take tens of minutes and point at `~setup.log` instead of promising "a minute or two";
  `~pipreqs.diff.txt` names the requirements file that is missing instead of "not both present"; a cached EXE
  that is not reused logs one line saying so before the rebuild; the optimized-build prompt carries the sentence
  naming the risk of the extra run (REQ-018.2, maintainer decision 2026-10-11, option A); both post-flight
  run-command panels say what a bare interpreter prompt is and how to run pip.
- **A dead gate.** The pipreqs auto-detect warning sat behind `if not defined DEP_SOURCE`, but `DEP_SOURCE` is
  initialized to `unknown` near the top of the file, so the warning never printed and `dependency_source.txt` never
  said `pipreqs`. The gate now tests for `unknown`. The static row `batch.req005.warn_gate` only matched the dead
  text and stayed green for months; it was retired, and the behavior rows `self.wording.dep_source_warn_shown` and
  `self.pipreqs.warn.gated` replace it (the lesson is in `docs/agent-lessons-learned.md`).
- **Test first.** `tests/selfapps_honest_wording.ps1` (`real` lane, gating: `self.wording.dep_source_warn_shown`,
  `.rebuild_notice`, `.diff_placeholder`), `self.failfast.probe.seconds`, the optimized-build decline scenario
  (prompt sentence, and exactly one program launch), and harness rows `batch.wording.nuitka_duration`,
  `batch.wording.optbuild_rerun`, `batch.wording.interpreter_prompt_note`; `batch.optbuild.noninteractive_default`
  guards that the offer resolves to no, without a prompt and without a second launch, under `HP_CI_LANE`,
  `NOINPUT` and `HP_NONINTERACTIVE`. All were read red for the right reasons in run `38962853577` (for example
  `warnShown:false`, `run2Rebuilt:true` with `run2Notice:false`, the old placeholder text, `1000ms`,
  `promptWarnsRerun:false` with `launchCount:1`) and green in `38984687670` and `39004972181`.
- **The cascade-prompt wording stays with Item 82.**

### Item 71 (closed 2026-10-17; PR #499)

- **`PVW_BUILDER=auto|pyinstaller|nuitka|both` is a super-user override, never a prompt** (decided 2026-10-09, Q6 = A).
  Absent or `auto` is today's behavior; `pyinstaller` never installs or tries Nuitka and never shows the optimized-build
  offer; `nuitka` skips the PyInstaller install and build and reports a failed build as `reason=builder_nuitka`; `both`
  builds with PyInstaller, then answers the optimized-build question itself and keeps the verify-then-swap path, so a
  verified EXE is never replaced by an unverified one. An unrecognized value is ignored with one warning that does not
  echo it. A cached EXE is still reused whatever the choice, and the fast path says so. Detail: `docs/agent-interconnect.md`.
- **Test first.** `self.builder.override` (five deterministic scenarios gate on `real` and `conda-full`; the `nuitka`
  and `both` scenarios build with real Nuitka on the `uv` lane and are non-gating because the compiler download can fail
  for network reasons). Read red for the right reason in run `39032527889` (`overrideLogged:false` in every
  scenario), green in `39044948167`. A review round added two proofs the first version lacked: the `invalid` scenario
  feeds a hostile value (`valueEchoed:false`), and the `nuitka` scenarios
  require `pyiInstallSkipped:true`, so a run that quietly installed PyInstaller no longer passes.

### Item 78 slice 2 (closed 2026-10-17; PR #499)

- **A driver import found only below a sub-folder asks before NI-VISA is installed.** Sub-folder scanning stays (an
  archived program keeps its real imports in packages), but the scanner now tells the two cases apart (`0` none, `1` a
  match next to `run_setup.bat`, `2` every match below a sub-folder), logs the file that triggered the question, and
  `:visa_subfolder_gate` asks with a 30 second timed prompt that defaults to no. A top-folder match installs exactly as
  before without a question. The answer is remembered for the run so a cascade re-entry does not ask twice, and the
  remembered answer is cleared once at the top of the file, because an `HP_VISA_DECISION=Y` inherited from the calling
  terminal would otherwise be taken as the user's answer (`self.nivisa.subfolder.declined` runs with exactly that stale
  value). Detail: `docs/agent-interconnect.md`'s NI-VISA scanner contract.
- **Test first.** `self.nivisa.subfolder.accepted`, `.declined`, `.timeout` and `self.nivisa.topfolder.noprompt` (`real`
  and `conda-full`, gating; `accepted` runs last because it may really install NI-VISA on the runner), plus
  `tests/test_detect_visa.py`. Red for the right reason in `39032527889` (`foundLine:false`), green in `39044948167`.

### Item 81 (closed 2026-10-17; PR #499)

- **The older pipreqs staging scan keeps its log, so a failed scan shows its reason.** `HP_PIPREQS_STAGE_LOG` was the
  relative name `~pipreqs_stage.log`, written after `pushd` into the copy that `:after_pipreqs_run` deletes, so the
  summary ended with `<log tail unavailable>` and the setup log had no traceback. It is now an absolute path in the
  app folder. A review round found that the PowerShell block of `:write_pipreqs_summary` pasted the (now absolute,
  user-chosen) paths into single-quoted literals, which an apostrophe or `[`/`]` in a folder name would break; it reads
  `$env:HP_SUMMARY_PATH`/`$env:HP_PIPREQS_FAILURE_LOG` with `-LiteralPath` instead. The apostrophe case is pinned by a
  static test only (`SummaryWriterIsApostropheSafe`), not by a Windows scenario.
- **Test first.** `self.pipreqs.output.locked_crash` now requires the crash reason (`reasonVisible`) in the summary or
  setup log and no `<log tail unavailable>`; read red in `39032527889` (`reasonVisible:false`, `summaryTailUnavailable:true`,
  `crashSeen:true`), green in `39044948167`.

### Item 77 (closed 2026-10-17; PR #499)

- **A run that fails with `DLL load failed` and a runner without the Visual C++ runtime gets a warning with the download
  link; nothing is installed.** `:warn_runtime_dll` reads `~run.err.txt`/`~run.out.txt` and warns only when System32 also
  lacks `msvcp140.dll` or `vcruntime140_1.dll`. It is called where a failed verification run is reported (the EXE path,
  the legacy interpreter branch, and after the fail-fast probe). CI runners have the runtime, so `HP_TEST_VCRT_MISSING=1`
  reports both missing; the real failure cannot be reproduced in CI.
- **Test first.** `self.vcruntime.warn.interp`, `.interp_probe`, `.exe` (`real`, gating) were red in `39032527889`
  (`warn.count:0`) and green in `39044948167`; `.runtime_present` and `.unrelated_error` are guard rows that are green
  before and after by design (the warning is neither printed when the runtime is present nor for an unrelated error).

### Item 66 (closed 2026-10-23; PR #497)

- **A provider that produced a verified run after a cascade is remembered, so the next run does not redo uv first.**
  Separate state file `~provider.state.json` (not `~env.state.json`), plus a super-user `PVW_PROVIDER=conda` switch
  (decided 2026-10-09, Q3, option B). A failed forced solve stops; it does not cascade.
- **Memory survives edits** (decided 2026-10-17, Q11, option A): `requirements.txt`, `pyproject.toml`, `runtime.txt` and
  `.py` edits never clear it; it is cleared only when the remembered provider is gone (Miniconda uninstalled) or the user
  deletes `~provider.state.json`, and every run that starts from memory says so and how to reset it.
- **Built** (one PR with Item 82 slice 2, README wording in the PR body): switch check after the `Python file count`
  log line, `:provider_memory_read` before the uv block, `:provider_memory_write` from `:success`,
  `~runtime_writeback.txt` record so a stale exact pin is dropped when conda goes first. Rows `self.provider.*` (real
  lane gating, the three uv rows non-gating because of the Miniconda download), unit tests
  `tests/test_provider_memory.py`. Not covered, by design: the cached-EXE fast path runs first, a failed memory-start
  conda run follows the existing conda-failure chain and uv is not retried, only conda is remembered. Detail:
  `docs/agent-interconnect.md`'s "Provider memory" section.

### Item 82 (closed 2026-10-23; slice 1 PR #495, slice 2 PR #497; filed 2026-10-11 from a maintainer brainstorm)

- **The problem**: the early cascade prompt (30 s, default N) fires only when warnfix leaves an import unresolved AND a
  repair install fails, so a missed prompt, or a failure that only shows at run time, got no later offer. Shape agreed
  2026-10-11 (option A), plan in `docs/plan-field-report-2026-10.md`.
- **Slice 1 (the W/C/N prompt)**: ONE untimed prompt after the verification run and the optional checkpoint, default
  "neither": it shows the last error line and offers worked-anyway / try Miniconda (says it runs the program once more,
  README REQ-018) / neither. uv to conda only; never on the fast path; auto-declines on
  `HP_CI_LANE`/`NOINPUT`/`HP_NONINTERACTIVE`. Setting `HP_CASCADE_APPROVED` late reuses the existing cascade with no
  change to it. `:last_chance_offer` is at the end of `:run_entry_smoke`, with its own helper `HP_LAST_ERROR_LINE`, the
  checkpoint's interpreter result kept as `HP_LC_CKPT_RC`, and the `RUNTIME_MISMATCH` hint reworded so it no longer
  rules out the environment. Rows `self.lastchance.*` (real lane gating; the silent-timeout and cascade scenarios on the
  uv lane, non-gating because of the Miniconda download and the force-stopped EXE).
- **Slice 2 (the window question)**, decided 2026-10-11 (was Q10, option a): on the cascade-reached conda tier only, a
  window app's silent timeout asks once whether it opened and worked, and only an explicit yes (a bare Enter means no)
  is recorded as `user_confirmed`. The gate is a marker the smoke runner writes when it stops a silent process
  (`~smokerun_killed.txt`, written by `tools/exe_smokerun.ps1` only inside its `Kill()` branch, read into
  `HP_EXE_KILLED_SILENT`), not `HP_EXE_EXIT=-1` alone, because a failed launch or a program exiting `-1` also leaves
  `-1`. The prompt says the check stops the program after about 30 seconds; the CI fixture is a silent script. Rows
  `self.lastchance.window_yes/_enter/_auto/_selfexit` (uv lane, non-gating), unit tests `tests/test_window_confirm.py`
  and the `KilledMarker` cases in `tests/test_exe_smokerun.py`. Item 66 receives the pass type (`exe_ok`,
  `interpreter_ok`, `user_confirmed`) as a field. Detail: `docs/agent-interconnect.md`'s "Last-chance offer" section.

### Item 74 (closed 2026-10-24, PR #504; bundled with Item 87)

- **What it asked for.** Curated example apps under `tests/fixtures/` that CI also uses, so a person has ready-made
  programs to drop next to `run_setup.bat` and every scenario that runs one reads a file, not an inline copy.
- **What shipped.** `tests/fixtures/examples/` holds `stdlib_single`, `pandas_excel`, `gui_exits` (a tkinter window that
  closes itself after half a second) and `multifile_sibling` plus a `README.txt` a beginner can follow.
  `tests/selfapps_example_apps.ps1` runs the first, third and fourth through the whole default path with no skip hook
  (rows `self.examples.stdlib_single`, `.multifile_sibling`, `.gui_exits`, `real` lane, gating from the first run);
  `tests/selfapps_pandas_excel.ps1` (conda-full) copies the second. A row passes only when the bootstrapper exited 0, the
  status is `ok`, an EXE was built, the EXE's own verification run exited 0, the log chose the expected entry, the Python
  file count is right and the program's own line is in `~run.out.txt`. `tests/test_example_fixtures.py` keeps the folder
  honest (exact file list, ASCII, in-memory compile, imports limited to stdlib / sibling / declared package, README names
  every folder) and pins the places that read it so a scenario cannot drift back to an inline copy.
- **Red first.** Run `40009502514` (tests without the fixtures): every `self.examples.*` row red with `fixture folder
  missing`, `self.pytest.unit` red for the folder test. The next run showed the three rows red although build and run were
  fine: the entry check demanded a backslash in front of the name and the log prints the bare name (`Chosen entry:
  solo.py`). Fixed with a pattern that takes an optional directory and a unit pin; found by reading the row's details,
  not the lane colour.
- **Decided, kept: Item 75's inline app stays inline.** `selfapps_realapp_pandas_excel.ps1` writes a multi-file app whose
  module names are chosen so that no PyPI project uses them and whose token file is the test's evidence; it is a test
  stand-in, not a program a beginner would try. Moving it into the examples folder would put those names and the
  `~realapp_*` files in front of the people the folder is for. The other inline apps are failure stand-ins
  (`selfapps_gui_timeout_hint.ps1`'s `time.sleep(600)`). A future example that shares a test's app is a new decision.

### Item 87 (closed 2026-10-24, PR #504; filed 2026-10-23 from PR #499's red run)

- **The problem.** A `dist\<env>.exe` that Windows cannot start (a text file, a zero-byte file, a cut-off copy after an
  interrupted build or an antivirus quarantine) made `Process.Start()` throw inside `tools/exe_smokerun.ps1`,
  `tools/failfast_probe.ps1` and `tools/exe_hint_rerun.ps1`. PowerShell carried on with a process object that has no
  process, `-not $p.HasExited` errored and read as true, and the poll loop waited for output that could never arrive: the
  step ran for over ten minutes until the next push cancelled the run (found when PR #499's first red commit seeded a text
  file for the stale-EXE scenarios of Item 71). Reproduced locally with `pwsh` on all three helpers before the fix.
- **The fix.** Each helper wraps `Start()` in `try/catch`, writes `~launch_failed.txt` (one printable-ASCII line, at most
  200 characters), prints `[WARN] The program could not be started, so it was not run.` and returns the failed-run result
  its caller already understands (`-1`; `0|-1` for the probe). The batch shows the reason with `type` (never `:log`: it is
  arbitrary .NET text). A fresh stub is removed, `HP_FRESH_BUILD_OK` cleared and the program checked through the
  interpreter; a cached stub goes through the existing discard-and-rebuild. Test hook `HP_TEST_CORRUPT_BUILT_EXE` turns the
  freshly built EXE into a text file (absence changes nothing). Payload margins afterwards: `HP_EXE_SMOKERUN` 1093,
  `HP_FAILFAST_PROBE` 1635, `HP_EXE_HINT_RERUN` 1875. Detail: `docs/agent-interconnect.md`'s "Launch failures" section.
- **Red first.** Run `40016661511` (fixtures plus the red tests, no fix): `self.unlaunchable.smoke_stub` red with
  `hookFired: true`, `timedOut: true`, `exitCode: -1`; `self.unlaunchable.fastpath_stub` red with the first run built (a
  9.9 MB EXE), the stub seeded and the second run `timedOut: true`; `self.pytest.unit` red because the helper tests were
  still running after their 25 seconds. The fix was pushed under the early-push rule once the real-lane rows were red for
  that reason; the final run (`40043552353`, head `ac31a8b`, all eight lanes read from the artifacts) shows Windows' own
  reason line, the stub removed, the interpreter run made, and the cached stub discarded and rebuilt into a real EXE.
- **Tests.** Rows `self.unlaunchable.smoke_stub` and `.fastpath_stub` (`tests/selfapps_unlaunchable_exe.ps1`, `real`
  lane, gating, a 15-minute watchdog per bootstrapper run so a regression is a red row and not a held job); unit tests
  `tests/test_unlaunchable_exe.py` run each helper through real `pwsh` under a 25-second hard timeout with a text, empty,
  cut-off and missing file. The lesson is in `docs/agent-lessons-learned.md` ("An unguarded `Process.Start()` before a
  polling loop spins forever instead of failing").

### Item 72 (closed 2026-10-24; experiment PR #501, follow-up PR #505; filed from the Aug-Sep 2026 field report)

- **The problem**: a field Nuitka fallback build took about an hour and its EXE needed about 60 s to first output
  with Defender busy at each launch (Finding 7 in `docs/prd-av-safe-build-path.md`). A Nuitka `--onefile` EXE unpacks
  into a fresh `%TEMP%\onefile_*` folder on every launch.
- **Decided**: (a) a build heartbeat is dropped (it needs a second process or a helper that owns the Nuitka process,
  and Item 68's wording already says to expect a long quiet step and where the log is); (c) the observed hour and the
  60 s launch are recorded as Finding 7. (b) is the experiment `tests/selfapps_nuitka_launchcache.ps1` (row
  `self.nuitka.launchcache`): on Windows (run `39941938491`, Nuitka 4.3.1) later launches took about 175 ms against a
  641 ms median for the default build, a same-spec rebuild ran the NEW code, and build time did not change. Defender
  was off on the runner, so the field effect stays unmeasured.
- **Adopting the flag was tried and NOT adopted (2026-10-24, run `40043297712`).** The follow-up built a
  `:nuitka_cache_arg` subroutine that put `--onefile-tempdir-spec={CACHE_DIR}/PVW/<env>-<token>` on both Nuitka lines
  (`<token>` = first 12 hex characters of the SHA-256 of the lower-cased app folder path, fail open, validated with
  `findstr /r /x`), with the rule written down first: adopt only if the safety row is green. The row
  `self.nuitka.cachesafety` was red. With the folder cold, three simultaneous launches ended `[0, 2, 0]`, the failing
  one printing `failed to open '...\PVW\safety-...\vcruntime140_1.dll' for writing` (the launch that arrives second
  tries to write a file the first has already loaded). It is intermittent: two of nine cold launches failed on run
  `40066145187` and none of nine on `40084563527`; building a new copy over a running old one exited 2 on both, and the follow-up launch
  after the old build was stopped (`updateAfterOldGoneOk`) failed on `40066145187` with the same
  `failed to open ... safety.exe` message and passed on `40084563527` with the stop confirmed, so read it together with
  `updateOldStopConfirmed`. Warm concurrent launches, an overlapping launch, five launches
  killed mid-unpack (each followed by a normal launch) and a normal launch after the failed cold race all passed.
  A beginner who double-clicks twice during a first unpack would see an error where today a second copy simply starts,
  so `run_setup.bat` keeps its two Nuitka lines without the flag; the subroutine and the `self.nuitka.cachespec` row
  were never merged.
- **What stays**: `tests/selfapps_nuitka_cachesafety.ps1` (uv lane, non-gating, records `adoptable` after three cold
  rounds and an update-while-the-old-build-runs scenario), `tests/test_nuitka_cachesafety.py` (fails if the batch gains
  the flag), and the revisit trigger in `docs/agent-cold-storage.md`. Detail and numbers:
  `docs/plan-field-report-2026-10.md`.

### Item 65 (closed 2026-10-24; slice 1 PR #487, slice 2 PR #493; filed 2026-10-08 from the Aug-Sep 2026 field report)

- **The problem.** A program can print `ModuleNotFoundError: No module named X` to stderr and still exit 0 (a GUI toolkit
  catches an exception raised in a callback and keeps running), so the exit code never showed a missing dependency and the
  bootstrapper reported a clean run.
- **Slice 1 (PR #487, merged 2026-10-16).** `:scan_runtime_missing_module` runs the embedded `~runtime_module_scan.py`
  (`HP_RUNTIME_MODULE_SCAN`, `tools/runtime_module_scan.py`) over the stderr of the run that just finished and names each
  module the interpreter does not have (stdlib names, modules next to the script and non-identifier text are not
  reported). Call sites: the EXE verification run, the interpreter run and the fail-fast probe (which also covers the
  post-execution checkpoint and the cached EXE). `:success` prints a closing reminder that names the file to edit for the
  dependency source in use. Red run `38146234107`; green rows on `real` in runs `38157389535`, `38178273898` and
  `38878638543`. Row `self.runtime.modnotfound` (`tests/selfapps_runtime_modnotfound.ps1`, real lane, gating).
- **Slice 2 (PR #493, merged 2026-10-16), decided 2026-10-09 as option B.** Ask for consent once, in the CI-safe prompt
  pattern, before any install, requirements edit or rebuild; a yes also covers exactly one verification run; a no changes
  nothing. `:runtime_install_offer` installs through the provider's own installer, appends the package to `requirements.txt`
  unless the dependency source is `pyproject` or `pep723` (those are copied over `requirements.txt` on every run, so the
  prompt and a log line name the file to edit instead), rebuilds the EXE with `--hidden-import=X --collect-submodules=X`
  and runs the check once. States: `declined`, `not_offered`, `install_failed`, `rebuild_failed`, `verified`,
  `still_missing`, `not_verified`. Red run `38888167808`: the three `self.runtime.install.*` rows failed on `real` with
  `prompted:false`, nothing else red there. Rows `self.runtime.install.accept`, `.decline`, `.pyproject`
  (`tests/selfapps_runtime_install.ps1`, real lane, gating). `HP_RUNTIME_MODULE_SCAN` has 354 characters of payload room
  left; the next feature for it needs its own payload (Item 82's last-error-line helper already got one).
- **Not covered, recorded.** A native DLL a newly installed conda package needs is not bundled
  (`:dll_bundle_recover` does not run again), and with a `pyproject.toml` or PEP 723 dependency source the package stays
  installed but a later source change that triggers a rebuild goes back to building without the `--hidden-import` flags
  until the user adds the package to that file. Detail: `docs/agent-interconnect.md`'s "Runtime missing-module scan" and
  "Consented install of a runtime-missing package" sections.

### Item 79 (closed 2026-10-24, PR #500 merged 2026-10-17; filed 2026-10-09 from a planning brainstorm)

- **The problem.** The PEP 723 reader (`pep723_extract.py`) and the pyproject fallback (`pyproj_deps.py`, used below Python
  3.11) are two hand-written TOML array walkers that had drifted apart, and `detect_python.py` read `requires-python` with
  an unscoped regex. Two bugs were reproduced: the pyproject fallback kept backslashes in escaped markers and accepted an
  unclosed array; `detect_python.py` matched a commented-out `requires-python` line and one under another table.
- **What shipped (one PR by the bundle rule: slices 2 and 3 touch disjoint files and slice 1's tests are slice 2's red
  tests).** (1) Oracle tests: tomllib is the oracle for both walkers over a PEP 508 corpus
  (`tests/test_toml_oracle.py`, `tests/toml_oracle_check.py`, the `RequiresPythonTomlScope` class, the flipped pyproject
  test) plus a uv-lane row, `self.toml.uvcorpus` (`tests/selfapps_toml_uvcorpus.ps1`, non-gating because it needs the
  network), that feeds the extractor what real `uv add --script` writes. (2) `pyproj_deps.py` decodes the same escapes as
  the extractor and refuses an unclosed array (exit 2, so the batch prints its usual "could not be parsed as valid TOML"
  warning); `HP_PYPROJ_DEPS` margin 198 to 2826 characters. (3) `detect_python.py` reads `requires-python` through tomllib
  and keeps the old pattern only when tomllib is missing or the file does not parse; `HP_DETECT_PY` margin 520.
  Dependency source priority (REQ-005.1) and the requires-python precedence (REQ-004) were not touched.
- **Parked, with triggers.** Payload headroom before any parser merge, and PEP 723 `requires-python` as a Python-version
  input, are in `docs/agent-cold-storage.md`. Detail: `docs/agent-interconnect.md`'s "Three TOML readers, one oracle"
  and `docs/plan-toml-reading-hygiene.md`.

### Item 89 (closed 2026-10-24, PR #506, merge commit 37fde25; filed 2026-10-23 from the maintainer's answer to open question 3)

- **The problem.** A program that declared its dependencies in more than one place got only one of them: the highest ranked
  input (PEP 723 header, then `pyproject.toml`, then `requirements.txt`) was copied over `requirements.txt` and the others
  were ignored, while the console said the winner "overrides requirements.txt". After a good first run the header written back
  outranked every later `requirements.txt` edit, so adding `termcolor` to `requirements.txt` did nothing and the file was
  overwritten (found by `self.realapp.edit_rerun` in PR #503). The maintainer expected all inputs merged, the rank used only
  for a conflict about one package, and both `requirements.txt` and the header rewritten after a run in which the environment
  was set up, with the console saying an input is used only when it is.
- **What shipped.** `tools/dep_merge.py` (`HP_DEP_MERGE`, 560 characters of payload room), called from `:dep_merge_inputs` right
  after the PEP 723 extraction. A cold first run installs the union. After a run in which every dependency installed,
  `:dep_merge_snapshot` (from `:success`) records the three lists (`~dep_base.requirements.txt`, `.pyproject.txt`,
  `.pep723.txt`); a later run reads a difference from its record as the user's change: an add is added everywhere, a removal
  from a list the bootstrapper wrote is removed everywhere (a header entry through `uv remove --script`), an edited pin beats
  the older pins without being called a conflict. A package `pyproject.toml` still lists stays, with a message, because the
  bootstrapper never rewrites that file. A change to any list, or to an include or option line of `requirements.txt`, bypasses
  the dep-check "already satisfied" skip. A helper failure falls back to the highest ranked list alone, with a warning.
  README REQ-005.1 is rewritten as REQ-005.1.1 to REQ-005.1.18 (one thought per shall, after two CodeRabbit rounds). Design
  detail: `docs/agent-interconnect.md`'s "Dependency lists merged"; the reusable lesson (tell the user's edits from our own
  output with a record of what we last wrote) is in `docs/agent-lessons-learned.md`.
- **Rows.** `self.depsource.all_three` (changed), `.requirements_pyproject` and `.conflict` (new),
  `self.pep723.pyproject.merge` (was `.override`, all eight lanes), `self.depmerge.later.*` (eight rows,
  `tests/selfapps_dep_merge_later.ps1`, `real` lane, gating from the first run), `self.realapp.edit_rerun`. Red first: run
  `40055807767` had nine red `real` rows, each for its own reason, plus `self.pep723.pyproject.merge` red on all eight lanes;
  two negative controls (`self.depmerge.later.stable`, `.header_add`) passed on the old code on purpose. The fix run
  `40065111924` was read on all eight lanes. Four fix rounds followed from review and from the rows themselves: the first
  unchanged run after a bare entry was written settles once because `uv add --script` adds a lower bound to a bare name
  (`toolz` becomes `toolz>=1.2.0`), so `.stable` runs one settling run first; a `requirements.txt` that holds only directives
  names no package and the removal still has to run (`.delete_last`, run `40085545694`); an edited include line counts as a
  change (three unit tests, run `40092164748`); and REQ-005.1.7, .8, .11 split into REQ-005.1.15 to .18 for the add and remove
  write-back and the two console lines. Final read: run `40130386532` (head `0609b36`), all eight lanes pre and post harness,
  zero red rows, the 64 rows of the dependency-source, merge, real-app and PEP 723 groups identical to run `40118067603`
  apart from seconds.
- **History dropped from the registry.** `self.realapp.edit_rerun` used to assert only that the run agreed with the source it
  named, because the header outranked the edit before this item, so a `requirements.txt` edit could not matter; it now asserts
  that termcolor is installed and in both lists. Its `docs/agent-ndjson.md` entry no longer carries that narrative. The old
  `found; overrides requirements.txt` wording is gone from the batch and `tests/test_dep_merge.py` pins its absence.
- **Consequences recorded in the README notes.** A folder last run before the change has no record, so its first run after is a
  cold run (the union). Packages removed from every input stay installed in the environment (harmless, as before).
- **Follow-up filed, not built here.** The Item 65 runtime-install offer still edited no file for a `pyproject` or `pep723`
  source (`HP_RTI_EDITS`), although an appended `requirements.txt` line now lasts: built as Item 91 (PR #511).

### Item 91 (closed 2026-10-30, PR #511; filed 2026-10-24 as the follow-up of Item 89, approved by the coordinator)

- **The problem.** `:runtime_install_offer` (Item 65 slice 2) installed the package a run asked for and then appended it to
  `requirements.txt` only when the dependency source was neither `pyproject` nor `pep723` (`HP_RTI_EDITS`), because before
  Item 89 those two sources were copied over `requirements.txt` on every run and an appended line was lost. Since Item 89 a
  list's change since the last run is kept by the merge, so the exception had no reason left: the user who said yes was told
  to add the package by hand to a file the prompt named, and the next run of the same folder knew nothing of it.
- **What shipped.** The offer always appends the package to `requirements.txt` (`--append`, unchanged helper) and says so in
  the prompt (`adds them to this program's own environment and to requirements.txt`) and in the log
  (`Runtime install: added <package> to requirements.txt.`). `HP_RTI_EDITS`, `:rti_not_edited`, `:rti_after_edit` and the
  second prompt wording are gone; `pyproject.toml` is still never rewritten and the header is only brought up to date by the
  usual write-back of a later run. README REQ-018.18 lost its `pyproject.toml`/header exception. `HP_RUNTIME_MODULE_SCAN` is
  unchanged (no payload edit).
- **Rows.** `self.runtime.install.pyproject` flipped from "left untouched, user told" to "requirements.txt gains the line,
  `pyproject.toml` byte-identical, a second bootstrap of the same folder (EXE folder deleted, answer N) reads the lists, keeps
  the line, removes nothing and asks nothing"; the new `self.runtime.install.pep723` requires the same for a header source and
  records, without asserting it, whether the header received the package (`secondHeaderHasPackage`). `.accept` and `.decline`
  stayed green. Both new scenarios run two bootstraps in `tests/selfapps_runtime_install.ps1` (`real` lane, gating); the cost
  is two extra bootstraps on that lane. Red first: run `40142245618` (head `6af480f`) had exactly two red rows on `real`,
  `.pyproject` and `.pep723`, for the predicted reasons (`promptNamesRequirements`, `saidAdded`, `requirementsGotIt` and
  `secondKeptLine` all false, everything else true, `pyprojectUntouched`/`headerKept` true), and every other row of all eight
  lanes identical to the Item 89 read `40130386532` except the one added row.
- **Not covered.** The computed-name import of the test program is missing again in any later rebuild unless hidden-import
  recovery fires, so the second bootstrap judges the lists and the log, not the program's output.

### Item 92 (closed 2026-10-31, PR #515; filed 2026-10-30 by the coordinator from PR #513's red run)

- **The problem.** Run `41074512594` (PR #513, `justme-test` lane): the first conda dry run in `tests/selfapps_reqspec.ps1`
  exited 1 on one `502 Server Error: Bad Gateway` for a repodata shard. The install and the second dry run in the same run
  worked, yet nine `reqspec.*` rows and the required aggregate check went red for a provider blip that touches nothing in the
  diff. The script had no retry at all; the product's own REQ-022 retry is a different code path and does not cover a test
  script's conda calls.
- **What shipped.** `Invoke-CondaCommand` in `tests/selfapps_reqspec.ps1` runs a conda network call, and on a non-zero exit
  whose output matches `$script:CondaTransientPattern` (a 5xx status, a failed connection, a read or connect timeout) waits
  15 seconds and runs it once more. At most two attempts, never for a solver answer or a 404, the first answer and a one-line
  notice are appended to the script's log. The five network call sites (`conda create`, the bulk install, the good dry run, the
  ingest dry run and the dry run that is expected to fail) go through it and record `attempts` in their row details; the local
  config and import calls stay raw. CodeRabbit pointed out that `reqspec.conda.dryrun.failcase` passed on any non-zero exit,
  so a 502 on that call would have passed it without proving the constraint was rejected: its verdict is now
  `Test-FailcaseRejected` (non-zero exit and no transient answer in the output), the call retries once like the others, and
  the row records `transientAnswer`.
- **Rows and tests.** Four rows prove the helper with a stub command that prints the real 502 line (`reqspec.retry.once`,
  `.bounded`, `.nontransient`, `.classify`; tag `N/A`, the script's own helper). `tests/test_reqspec_retry.py` cuts the helper
  out of the script and runs it under real `pwsh` with a function named `cmd` standing in for the native command, so the loop
  is checked on Linux as well; static pins keep the helper single, bounded (at most two attempts, a wait of 1 to 30 seconds),
  and the raw `cmd /c` calls on an allow list.
- **Red first.** Run `41149444391` (head `7d7f9db`, tests only, helper with `$maxAttempts = 1`): on every lane
  `reqspec.retry.once` and `.bounded` were red with `attempts` 1 and the 502 line as the output (the right reason),
  `.nontransient` and `.classify` green, and `self.pytest.unit` red; no other row of the eight lanes was red. The fix was
  pushed after the whole run had finished and every row was read (the check-in came after the last lane ended).
- **Not covered.** The product's own detection, which missed the same text, is Item 93 (same PR).

### Item 93 (closed 2026-10-31, PR #515; filed 2026-10-30 by the coordinator while reading Item 92's evidence)

- **The problem.** conda's sharded repodata path does not wrap a failed shard download: the crash ends in
  `requests.exceptions.HTTPError: 502 Server Error: Bad Gateway for url: ...msgpack.zst` (run `41074512594`). The two places
  in `run_setup.bat` that decide whether a conda failure is transient, the create check (`:conda_create_check_transient`,
  REQ-022.1) and the bulk install (`:conda_bulk_install`, REQ-005.2), searched the conda output for `CondaHTTPError`,
  `Failed to fetch`, `timed out` and `ConnectionError`, none of which that text holds. A user who hit the 502 got no wait and
  no second attempt, and went on down the failure chain (a fallback provider, or a failed install) for a blip.
- **What shipped.** Both `findstr /i` lines gained a fifth phrase, `Server Error`, with a `rem derived requirement:` comment.
  It matches `502 Server Error` and `503 Server Error` in any wrapping, case blind. It cannot match a 404, which conda words
  as `404 Client Error`, nor a solver answer; those are still not retried.
- **Tests.** `tests/selfapps_conda_transient.ps1` (`real` and `justme-test`, gating from the first run) cuts the two real
  blocks out of `run_setup.bat` at their labels, runs each in a driver with a stub `conda.bat` that counts its calls and prints
  the real 502 line, and checks the counted calls and the log: `self.conda.retry5xx.control` (the old wording is retried, which
  proves the harness itself), `.bulk` and `.create` (a 502 is retried once and the second answer is used), `.bounded` (a 502
  that stays is tried exactly twice and reported failed), `.nonretry` (a solver answer and a 404 run once). The same driver
  stays honest in `tests/test_conda_transient_terms.py`, which keeps the two sites on one phrase list, tests the list against
  real conda text with findstr's rules (case blind, literal, OR) and pins that the cut-out blocks reach only names the driver
  defines.
- **Red first.** Same run `41149444391`: on `real` and `justme-test` `self.conda.retry5xx.bulk` was red with 1 call
  instead of 2 (`RC=1`, no retry line), `.create` red with 0 retry calls and `RESULT=failed`, `.bounded` red the same way,
  while the harness check `.control` (the old `CondaHTTPError` wording is retried: bulk 2 calls `RC=0`, create 1 call
  `RESULT=done`) and `.nonretry` (a solver answer and a 404 run once) were green, so the stub conda and the cut-out blocks
  worked and only the missing phrase was red. `self.pytest.unit` red on every lane (the phrase test); nothing else.
- **Documented here, for the maintainer's README.** REQ-022.1 gains the fifth phrase (the unwrapped `requests` HTTP error
  text), REQ-022.3 says none of the five phrases, and REQ-005.2's signature list follows; the wording went to the PR body for
  lane 3, which owns README.md.

### Item 94a (closed 2026-10-31, PR #517; filed 2026-10-30 from the shall-tracing work)

- **The problem.** README REQ-018.2 [critical] asks the prompt that offers a further run to name the risk that the program may
  not be safe to run twice, REQ-018.8 asks it of the post-execution checkpoint, REQ-018.25 of the Miniconda choice, and
  REQ-021.3 asks the syntax-error report to say the mistake is in the user's program and not in installing dependencies or
  building the EXE. Only the optimized-build prompt said "running it twice could cause harm"; the checkpoint, the
  runtime-install offer and the last-chance [C] choice said only that the program runs again, and the syntax-error report named
  the file and the error but not whose mistake it was.
- **What shipped.** Four lines in `run_setup.bat`: the sentence in each of the three prompt blocks (the [C] one sits between
  [C] and [N]) and the report's "The mistake is in your own program" with the two things it is not. No README change: the shalls
  were right and the product was not.
- **Rows and tests.** `self.checkpoint.risk` (REQ-018.8), `self.runtime.install.risk` (REQ-018, the goal), `self.lastchance.risk`
  (REQ-018.25) and `self.preflight.attribution` (REQ-021.3) read the console text of real runs, each taking the prompt block from
  its heading to the line that records the decision, so an empty block fails the row. `tests/test_rerun_prompts.py` pins the same
  in the batch with synthetic cases that prove each rule can fail. After review the attribution check reads the sentence as an
  own-program statement plus the clauses that follow a `not`, so "not dependencies, but the EXE build caused it" cannot pass.
- **Red first.** Run `41172556451` (head `a5eac37`, tests only): on `real` the four rows and `self.pytest.unit` were red, on
  `conda-full` `self.checkpoint.risk`, `self.preflight.attribution` and `self.pytest.unit` (the other two rows are real-lane only),
  on the other five lanes only `self.pytest.unit`. Fix run `41191314038` (head `0866748`): no red row on any of the eight lanes.
- **Not covered.** REQ-018.2 itself is credited to no row: two starts without a prompt remain (the failure-hint re-run, Item 96,
  and the repair loop's starts, Item 97), so its entry in `UNTRACED_SHALLS` stays a `gap:` entry until a row shows that nothing
  starts the program a further time without a question.
  Closed by Items 96 and 97 (PR #522): the hint re-run is gone, the repair loop asks first, and REQ-018.2 is credited to the
  `self.repair.*` rows (its `gap:` entry is deleted).

### Item 94b (closed 2026-10-31, PR #517; filed 2026-10-30 from the shall-tracing work)

- **The problem.** README REQ-018.9: with `NOINPUT`, `HP_NONINTERACTIVE` or `HP_CI_LANE` set, the elective offers decline without
  waiting. The four gates (checkpoint, optimized build, runtime install, last chance) already did, but no row showed it for each
  signal, and a run with the prompt unreachable looks the same as a run that declined.
- **What shipped.** No product change. `tests/selfapps_offers_noninteractive.ps1` (`real` lane, gating, 600 seconds per run) runs
  the bootstrapper on two small programs (one that raises a computed-name import error and exits 0, one that exits 3) with
  exactly one signal set, the others scrubbed and standard input closed. A run passes when each offer reached its heading, none of
  the interactive prompt text follows it and the decline line is logged (`self.offers.noinput`, `.nonint`, `.cilane`). A fourth run
  with no signal must show the prompts (`self.offers.control`), which is what stops the three from passing on prompts that never
  appear. The launch ledger shows the missing-package program started once. `tests/test_offers_noninteractive.py` pins the shape
  of the four gates in the batch (heading, three live `defined` lines, the read, a decline log line the script's regexes match),
  the script's literal ids and tags, the scrub, the exit codes and the gating step.
- **Evidence.** Fix run `41191314038` (head `0866748`): the four rows true on `real`, no red row on any lane. The failing program
  is not counted by the ledger because the failure-hint re-run still starts a failed EXE a second time (Item 96).
  Item 96 removed that re-run, and `tests/selfapps_hint_norerun.ps1` now counts every start of a failing program.

### Item 95 (closed 2026-10-31, PR #517; filed 2026-10-30 from reading the cache lane's step)

- **The problem.** The cache lane's step "Validate restored conda binary" built `$exactArgs = @('-ExactHit')` and splatted the
  array into `tools/ci_cache_selfheal.ps1 -CondaDir ...`. An array splat hands its items over as positional values, so PowerShell
  offered the string `-ExactHit` to a script with no positional parameter left and stopped with "A positional parameter cannot be
  found that accepts argument '-ExactHit'". The runner's pwsh shell uses `$ErrorActionPreference = 'stop'`, so on every exact
  cache hit the step died before the health check ran, and `continue-on-error` kept the lane green: the exit-1 branch (a
  corrupted exact-key restore) could not fire. A prefix match and a miss pass no switch and were fine.
- **What shipped.** A hashtable splat (`$extra = @{ ExactHit = $true }`, then `@extra`) in the step, and a lessons-learned entry.
- **Tests.** `tests/test_cache_health_step.py` (inside `self.pytest.unit`, so every lane) runs the step's own text through real
  `pwsh` the way the runner does, against a stub with the real script's parameter block, and checks what the stub was given and
  the three `HP_CACHE_*` flags for exit codes 1, 2 and 3. A repository-wide rule fails any call of a `.ps1` file in the workflows,
  `tools/` or `tests/` that splats an array. Controls: the old shape fails with PowerShell's own message, a hashtable passes every
  row. After review the test passes the script path with single quotes doubled, so an apostrophe in the temp folder's name cannot
  break it.
- **Red first.** Run `41172556451` (head `a5eac37`, workflow unchanged): `self.pytest.unit` red on all eight lanes, together with
  the Item 94a pins of the same run; the exact-hit tests and the repository rule were among the failing tests. Fix run
  `41191314038`: green on all eight.
- **Not covered.** The step stays informational by design (`continue-on-error`, `exit 0`); only its body is proven, not that a
  corrupted exact-key restore is healed in a live run.

### Item 98 (closed 2026-10-31, PR #518; an Item 35 slice, filed 2026-10-31 after Items 84 and 95 found the same hole twice)

- **The problem.** The aggregate gate (`selftest-gate`, a required check) failed on a row with `pass:false` and on a missing,
  unexpected or duplicate lane. A row that was never written cannot be red. Item 84 found it for the self-tests (a skipped
  section left no trace) and Item 95 for the cache lane's health check (a step that never ran). A selfapps script that crashed
  before its first row, a parse error, a step dropped from the workflow or a conditional that went false all left a lane
  green with fewer rows than the day before.
- **What shipped.** `tests/expected_rows/<lane>.txt` (eight files, one per matrix lane, one id per line, sorted, ASCII, LF)
  lists the ids each lane wrote before `run_tests.bat` in every green run used to build it. `tools/check_expected_rows.py
  check` reads the pre-harness NDJSON snapshot of each lane (`ci_test_results-selftest-<lane>-<run>-<attempt>`, downloaded by
  the new "Download lane NDJSON" step of `selftest-gate`) and fails on a listed id that was not written, on a lane with no
  results at all, and on input it cannot read. Its exit code (0 complete, 1 a row or lane missing, 2 unusable input) is
  ANDed into the `has_failures` value the unchanged enforce step reads, with the same fail-closed shape as the aggregator
  (`$rowsRc` starts at 2, `$LASTEXITCODE` is cleared first, a missing python is a failure). The names of the missing rows are in
  the step output, the step summary ("Expected rows") and the `selftest-gate-report-*` artifact (`expected-rows.txt`/`.json`).
  The cache lane's own `self.cache.corrupted` / `self.cache.bootstrap.failed` rows (a declared infrastructure skip) waive that
  lane's list for the run and the report says so; they waive nothing in another lane. `tools/check_expected_rows.py generate`
  writes the lists from green runs (ids present in every run given).
- **Decided: list ids, not counts, and list only what appeared in every green run.** A count hides one row replaced by
  another; a conditional row would turn the gate red for a reason that is not a defect. A row that is not listed is simply not
  checked, so a new row needs no list change; a PR that removes or renames a row edits its list in the same change, and
  `tests/test_expected_rows.py` checks every listed id against `docs/agent-ndjson.md` so the message comes before a 2.5 hour
  run does. The first lists came from runs `41171609830`, `41191380406` and `41192472458` (all eight lanes green in each; the
  ids were identical across the three).
- **Tests.** `tests/test_expected_rows.py` (63 cases): the tool's checks and exit codes, the cache waiver and its limits, the
  refusal of unusable input, `generate` (also refusing a run that lacks a lane and a lane waived in every run, found by
  CodeRabbit, with nothing written), the repository's lists (one per matrix lane, clean and sorted, registered, none
  carrying a throwaway `probe.` id), and the workflow wiring read as text with a mutation case for each part (download before
  check, no `merge-multiple`, this attempt's artifacts only, the exit-code initialisation, `$value` ANDing both codes, the
  report upload). The step itself was also run under real `pwsh` with a stand-in artifact folder for four situations (a
  complete lane set, one id removed from a list, python missing, every artifact empty), each giving the expected
  `has_failures`.
- **Red first, proven on a real run.** Run `41192472458` (head `53041ea`): the `contract-uv-fail` list carried the throwaway id
  `probe.expected_rows.missing` that no code writes. All eight lanes and the CRLF check were green on their own; "Aggregate
  self-test verdicts" failed at "Enforce aggregate self-test verdict" with `expected-rows: MISSING lane=contract-uv-fail
  id=probe.expected_rows.missing` as the only missing row on any lane (every other lane `0 missing, 0 not listed`), its gate row
  `diag.selftest_gate.verdict` read `has_failures: true, exit_code: 0, expected_rows_exit: 1` (the per-lane verdicts were fine, only
  the new check was red), `model-quick-fix` and "Publish diagnostics to Pages" still ran and succeeded, and the gate report artifact
  held `expected-rows.txt`/`.json`. The next commit removed the probe; `tests/test_expected_rows.py` now fails if a `probe.` id is
  left in a list.
- **Not done on purpose.** Rows are not counted per lane, the lists are not regenerated by CI (a list that rewrites itself would
  accept a lost row as the new normal), and nothing checked the post-harness `batch.*` rows (gated per lane by "Gate on
  NDJSON results" and `run_tests.bat` itself, Item 84; Item 104 added the second list that closes it). Each scan of "CI lane gating maturity" reads the `unlisted` counts of the
  latest green run's `expected-rows.txt`; a lane that keeps writing many rows no list has is losing protection.
- Detail and the rule for adding an id: `docs/agent-interconnect.md`, "Expected-row baseline (Item 98)".

### Item 96 (closed 2026-11-06, PR #522; filed 2026-10-31 while building the launch ledger of Item 94b)

- **The problem.** After a failed EXE verification run, `:exe_smokerun_hints` started `dist\<env>.exe` once more through the emitted
  helper `~exe_hint_rerun.ps1` (killed after ten seconds), only to read the error text for a hint. README REQ-018.1 allows one
  automatic start per invocation and REQ-018.2 asks for the user's consent before any other; this start had no announcement and no
  question, so a program that fails was started three times (the check run, this re-run, and the repair loop's own start).
  The ledger rows of Item 94b could not count the failing program for exactly this reason.
- **What shipped.** The hints match against `~exe_out.txt` in the app root, filled from text a run already printed: after a repair
  rebuild that still failed, the repair loop's last output (`:hidden_import_recover_done` moves it there, so the hint describes
  the repaired EXE's failure and no longer repeats a hidden-import hint for a module the repair already added); otherwise it is
  built from `~run.out.txt` and `~run.err.txt`, the capture of the verification run from the app root. `:run_exe_smokerun` clears
  an older file before the launch. `tools/exe_hint_rerun.ps1`, the payload `HP_EXE_HINT_RERUN` and
  `tests/test_exe_hint_rerun.py` are deleted; `tests/test_hint_norerun.py` pins the batch side (no launch in the hints, the
  sources and their order, the pre-launch clear, the hand-over conditions), each with a synthetic case that proves it can fail.
- **Rows** (`tests/selfapps_hint_norerun.ps1`, `real` and `conda-full`, gating, a 15 minute limit per run, the start ledger written
  to an absolute path before anything else): `self.launch.count.failed_run` and `self.launch.count.repaired_run` (every start is
  announced or follows a rebuild: `starts <= announced + rebuilds`) are the red rows; `self.hint.datafile.capture` and
  `self.hint.final_failure` (REQ-007) are guards that stay green on purpose, they show the replacement keeps naming the missing
  file and, after a repair, describes the repaired EXE's failure.
- **Evidence.** Red run `42196914468` (head `54b0e2c`, tests only): on `real` and `conda-full` both count rows red with exactly one
  unannounced start each (3 starts for 2 announcements; 4 for 2 + 1 rebuild), both guards green, `self.pytest.unit` red on the
  batch-reading tests only, one red row (`self.pytest.unit`) on each of the other six lanes, no listed row missing in any lane.
- **Fix run.** `42232561657` (head `4308159`, the fix plus the main of that time): 0 red rows on all eight lanes and no listed row
  missing. On `real` and `conda-full` both count rows are green (`failed_run`: 1 start for 1 announcement; `repaired_run`: 3 starts
  for 2 announcements and 1 rebuild) and both guards stay green. The two starts of the repair loop in `repaired_run` ran in `dist\`
  (`startsFromDist` 2), which is the working-folder question of Item 101. `self.pytest.unit` passed (1449 tests) on every lane.
- **Known limit.** The second `:hidden_import_recover` call (after a DLL repair) starts its iteration count at 0, so when only that
  call ends in a failure the hint is explained from the verification run's capture, not from the DLL-repaired EXE.
  Detail: `docs/agent-interconnect.md`, "The failure hints read text a run already printed".

### Item 97 first pass (closed 2026-11-06, PR #522; filed 2026-10-31 as open question 7, answered by the maintainer the same day)

- **The problem.** After a failed check run, `:hidden_import_recover` started `dist\<env>.exe` again to read an error that
  `~run.err.txt` already held, then once after each repair rebuild (up to three in a call, and the loop can be called twice), with
  a one-line warning and no question. README REQ-018.1 allows one automatic start and REQ-018.2 any other only with explicit,
  risk-naming consent, while REQ-018.7 accepted the loop's 30 second run, so the README said two things about the same starts.
  `UNTRACED_SHALLS` carried REQ-018.2 as a `gap:` entry for it. A program that is not safe to run twice (it appends a suffix to
  every row, sends a message) repeated its work up to four times, unasked.
- **The decision** (maintainer, 2026-10-31, in the project chat): not the option that reads the saved output first, yet. A first
  pass that keeps the loop as it is and asks ONE question before its first extra start: default No after 30 seconds, the gate shape
  of the other elective offers, no waiting and no repair in a non-interactive run, no question when `HP_PVW_KNOWN_IDEMPOTENT` is
  set, and a test answer so the CI scenarios about the repair itself can say yes. The rest is recorded as the follow-ups in
  CLAUDE.md (reading `~run.err.txt` first, "do not ask again for N runs", the known-idempotent skip on the other offers, and the
  maintainer's idea of one up-front consent question).
- **What shipped.** `:hidden_import_consent` (README REQ-018.2 and REQ-018.9): five heading lines that name the risk, then
  `HP_PVW_KNOWN_IDEMPOTENT` / an answer already given in this bootstrap / `HP_TEST_REPAIR_ANSWER` / the three non-interactive
  signals / `choice /T 30 /D N`; only an exact Y goes on. `:hidden_import_recover` calls it right after the Nuitka skip and returns
  at once unless `HP_HIC_ALLOWED` is set, so a no starts nothing and rebuilds nothing and the usual hint for adding the package by
  hand follows. The four scripts that make the repair run (`selfapps_hidden_import`, `selfapps_hidden_import_exhaust`,
  `selfapps_exedyn_fail`, `selfapps_layered_e2e`) and the `repaired` scenario of `selfapps_hint_norerun` answer yes through
  `HP_TEST_REPAIR_ANSWER`. Detail and the rules for touching it: `docs/agent-interconnect.md`, "The `--hidden-import` repair loop
  asks before it starts the program again".
- **Rows** (`tests/selfapps_repair_consent.ps1`, `real`, gating): `self.repair.gate.noinput|nonint|cilane|control|answers|idempotent|once`
  run the real block cut out of `run_setup.bat` under cmd.exe with closed standard input (each signal alone, the no-signal control
  that must show the prompt, the test answers, the known-idempotent flag, the answer kept for the loop's second call), and
  `self.repair.consent.declined|accepted` bootstrap a failing program with a start ledger (declined: exactly one start and no
  rebuild; accepted: the consent line comes before the loop's announcement and its first `Adding --hidden-import`).
  `tests/test_repair_consent.py` (44 tests) and the fifth prompt in `tests/test_rerun_prompts.py` hold the shape. REQ-018.2 is
  credited to these rows and its `gap:` entry is gone.
- **Evidence.** Red run `42196914468` (head `54b0e2c`, tests only): on `real` all nine `self.repair.*` rows red for the right reason
  (the gate rows `blockFound: false`, `declined` 3 starts and 1 rebuild with no question, `accepted` no question and no accepted
  line), `self.pytest.unit` red on exactly the eight batch-reading tests, nothing else red and no listed row missing in any lane.
- **Fix run.** `42232561657` (head `4308159`): all nine `self.repair.*` rows green on `real`, the first time the real block ran under
  cmd.exe. The prompt text shows only in the control scenario (`promptShown` true there; false for each signal alone, the test
  answers and the once rows), `gate.once` shows the answer kept for the loop's second call, `consent.declined` ends after 1 start
  with no rebuild, and `consent.accepted` makes 3 starts with the consent line ahead of the first `Adding --hidden-import`. The
  four scripts that make the repair run (they answer yes through `HP_TEST_REPAIR_ANSWER`) show no red row on any lane.
- **README wording proposed** in the PR body for the README owner: REQ-018.2 names the repair run, REQ-018.9 lists the fifth
  elective offer, REQ-018.35 names `HP_PVW_KNOWN_IDEMPOTENT`.

### Item 97 follow-up (a) (closed 2026-11-21, PR #542; follow-up listed in CLAUDE.md since the first pass of 2026-11-06)

- **The problem.** After the first pass the loop still started `dist\<env>.exe` once only to read an error that the check run had
  already written to `~run.out.txt` and `~run.err.txt`, and asked its question before it knew whether the error named anything the
  build could add. A program that failed for its own reasons (an exit code of its own, a typo in an import, an `ImportError: cannot
  import name`) was asked about a repair that could not happen and, on a yes, started once for nothing. README REQ-018.1 allows
  one automatic start per invocation and every further one needs consent that names the risk, so each start that learns nothing
  new is a start the user should not be asked to allow.
- **The change.** `:hidden_import_recover` joins the two files into `dist\~exe_out.txt`, runs the loop's own scanner over them
  (`~hidden_import_scan.py`, strict: `ModuleNotFoundError` and installed in the build interpreter) and deletes the evidence file. No
  files, or no installed package named: one `[INFO] Repair loop: the error of the check run names no installed package ...` line and
  an exit before the question, any start and any rebuild. A package: the question (its heading now says up to three more starts,
  seven with a library file, and no longer says the program is started to read its error), and a yes goes straight to
  `:hidden_import_found`, the rebuild, so the invocation's starts are the check run plus one to check each rebuild. The second call
  of a build (after a DLL repair, `HP_HID_REREAD` set by its caller) reads nothing, because the EXE was rebuilt since the check run.
  The announcement of the throwaway check moved into the loop (`HP_HID_WARNED`) because the first start is no longer at the top.
  Rules and the places that must change together: `docs/agent-interconnect.md`, "The pre-read (Item 97 follow-up (a))".
- **A defect found on the way.** `HP_DLL_REPAIRED` was not cleared before the second-pass gate in `:run_exe_smokerun`. The build-time
  DLL pass can set it, and when no rebuild happened above the gate the old value stood for a repair this call never made, so the
  second call of the loop ran and started the program once for nothing. It is cleared on the line before the gate now
  (`tests/test_repair_preread.py` pins the line).
- **Rows** (`tests/selfapps_repair_consent.ps1`, `real` lane, gating): `self.repair.noread.plain` (a program that exits with 3 and
  names no module, the test answer yes: exactly one start, no question, no accepted line, no rebuild, the no-package log line) and
  `self.repair.noread.starts` (the accepted run of the older rows: starts equal 1 plus rebuilds). `tests/selfapps_workdir.ps1`'s
  repair row needs two starts now, not three.
- **Evidence.** Red first (run `44893863939`, head `88c8860`): only the two new rows red, every other lane zero red, the gate "0 missing".
  Fix run `44917930968` (head `5c2107f`): both new rows green on `real`, and the one red row was `self.workdir.repair` on conda-full, whose
  frozen-start proof still required three EXE starts while its ledger minimum had already moved to two; fixed with a unit pin
  (`tests/test_workdir_start.py`) in `6adf808`. Green run `44944966964` (head `6adf808`): all eight lanes zero red, the gate "0 missing"
  in both stages, `self.repair.noread.plain` 1 start and `.starts` 2 starts (1 + 1 rebuild) on `real`, `self.workdir.repair` 2 starts,
  `self.repair.consent.accepted` 2 starts and `.declined` 1, `self.repair.cap` 2 starts, and the `self.launch.count.*` and
  `self.hint.*` rows unchanged. The two new ids are listed in `tests/expected_rows/real.txt` from runs `44917930968` and `44944966964`.
  Merging main (Item 123, `53c0fcd`) brought the ratchet `tests/test_exe_wording.py` (README REQ-007.20: a console line about building or
  verifying names the EXE or the tool), which refused the new no-package line; it now ends "and the EXE is not rebuilt." (the log text the
  rows match, `names no installed package`, is unchanged).
- **README wording proposed** in the PR body for the README owner: the mechanism note of REQ-007.13 says the loop starts the
  program to read its error; it reads the check run's error instead.

### Item 100 (closed 2026-11-06, PR #520; an Item 35 slice, the "wider" Pages-publish gap CodeRabbit raised on PR #471)

- **The problem.** `publish_diag` ("Publish diagnostics to Pages") starts under `if: always()`, but its step "Prep site directories"
  made the `_site` folders and only then wrote `SITE`, `DIAG`, `ARTIFACTS` and `SHORTSHA` to `$GITHUB_OUTPUT`. GitHub's pwsh shell
  runs with `$ErrorActionPreference = 'stop'`, so one failing `New-Item` (a full disk, which is what run `19236437263` died of, or a
  name the file system refuses) ended the step with no outputs. About twenty later steps read `steps.prep.outputs.*`: an empty
  `ARTIFACTS` turned bash's `"${ARTIFACTS}/iterate"` into `/iterate`, an empty `SITE` pointed "Upload Pages artifact" at the
  repository root. CLAUDE.md Item 35 had carried this as "a future slice should generalize the `_site_prep_failed` fallback to a
  single shared early step" since 2026-08-30.
- **What shipped.** The four values are written first. They depend only on the working folder, the run id and the commit, never on
  the folders existing, so no per-consumer fallback is needed (the two `_site_prep_failed` fallbacks already in the job are now
  only a second line of defence). A folder failure still fails that one step; every later step sees the right paths and fails or
  skips on its own terms.
- **Tests.** `tests/test_publish_diag_prep.py` (12 cases): the step text is run through real `pwsh` the way the runner does it, once
  normally (the folders, both `.nojekyll` files and the four outputs) and once with a run id of 300 characters so the per-run
  folder name is refused on Linux and Windows alike (the step must stop at that folder and still leave all four outputs). The old
  step is kept in the test as a harness check: it must lose every output on that input and work on a normal one, so the harness
  cannot go quiet. Static rules: every output written before the first file-system line, every `steps.prep.outputs.NAME` the
  workflow reads is a name the step writes, the step keeps `id: prep`, `shell: pwsh` and `if: ${{ !cancelled() }}`. It runs inside
  `self.pytest.unit`, which the aggregate gate holds a PR on in every lane.
- **Not done on purpose.** No change to the job graph, to `selftest-gate` or to any other `publish_diag` step. A write to
  `$GITHUB_OUTPUT` itself failing (the disk is then full beyond saving) is not covered by any step order.

### Item 103 (closed 2026-11-06, PR #524; an Item 98 follow-up)

- **The problem.** The Item 98 lists are built once from green runs, and nothing made a PR that adds rows regenerate them. PR #517
  (Items 94a and 94b) added ten rows to the `real` lane (`self.checkpoint.risk`, `self.lastchance.risk`, `self.offers.cilane`,
  `self.offers.control`, `self.offers.noinput`, `self.offers.nonint`, `self.preflight.attribution`, `self.runtime.install.risk`) and
  two of them to `conda-full` (`self.checkpoint.risk`, `self.preflight.attribution`); `tests/expected_rows/real.txt` and
  `conda-full.txt` named none of them, so a script that stopped writing them would have kept the gate green.
- **What shipped.** Both lists were regenerated with `tools/check_expected_rows.py generate` from four green runs (`42192398047`,
  `42231172648`, `42194500845`, `42231664711`, ids present in all four); the diff is exactly the ten ids, nothing else moved.
- **The same drift again, caught within the day (2026-11-07).** PR #522 (Items 96 and 97) merged while this PR was open and added
  13 ids to `real` (`self.hint.datafile.capture`, `self.hint.final_failure`, `self.launch.count.failed_run`,
  `self.launch.count.repaired_run`, `self.repair.consent.accepted`, `.declined`, `self.repair.gate.answers`, `.cilane`, `.control`,
  `.idempotent`, `.noinput`, `.nonint`, `.once`) and the first four of them to `conda-full`; the coordinator relayed lane 2's
  note that no list named them. Regenerated into scratch from #522's two green runs (`42232561657`, `42277353916`): the diff was
  exactly those 13 and 4 ids, no id removed, and the post lists regenerated to the same ids (#522 added no post-harness row).
  The two lists carry the new ids in this PR; the merged head's own run is what proves they are written (`0 missing`).
- **And a third time, the same night (2026-11-07).** PR #523 (README REQ-013 to REQ-017, 020, 023, REQ-003.6) merged while the
  final run of this PR was being read and added 7 pre-harness ids to every lane (`self.ux.connectivity.empty`, `.noinput`,
  `.nonint`, `self.ux.system.gate.empty`, `.ci`, `self.ux.gitignore.create`, `self.ux.gitattributes.append`) and 7 post-harness
  ids to every lane (`self.corrupt.conda.real_detect`, `.real_ci`, `.real_ask`, `.real_decline`, `.real_locked`, `.real_override`,
  `self.corrupt.uv.real_probe`). Lane 3 named them in a note; regenerating from its two green runs (`42317314810`, `42278693709`,
  both with no failing row) showed exactly those ids as additions, and the only ids "removed" were #522's, which the older of the
  two runs predates. **Take the additions only (`comm -13` of the old list against the regenerated one) and keep every old id**: a
  regeneration from two runs is the intersection of what BOTH wrote, so an id added by a PR that merged after the older run
  disappears from the output. Merging main moved the base again, so the final run of this PR was read for a second head.
- **A fourth time, the same day.** PR #526 (README REQ-007 and REQ-008, Item 102) merged while the third head's run was green and
  waiting for the maintainer, and added one id per list kind: `self.sysbuild.ci_marker` (pre-harness, every lane but `conda-full`,
  whose scenario skips and writes no such row) and `self.nivisa.not_required` (post-harness, all eight lanes), both in lane 3's
  green run `42363383235` (the post file read from its `test-logs` artifact, since that run predates the post-harness upload).
  A second observation was not available before the merge, so this PR lists them and its own next run is the second: if either
  row is missing there, the gate goes red with the id named, which is the check the rule asks for.
- **A fifth time, the next day.** PR #525 (Items 101 and 99) merged while this PR's run was green and waiting for the maintainer's go-ahead.
  It added 13 pre-harness ids: `self.runtime.install.once`, `.notoffered`, `.listing`, `.stillmissing`, `.failed` and `.rebuildfailed` in
  `contract-uv`; `self.launch.warning.throwaway` and `self.skiphooks.exe_only.panel` in `real`; `self.workdir.verify`, `.fastpath`,
  `.interpreter`, `.repair` and `.optbuild` in `conda-full` (the script has exactly these five rows). All 13 were read as `pass:true` in
  both of #525's own green runs, `42363117371` (head 32ca38b) and `42384855330` (head 3888f4d; the run was marked cancelled only
  because the Pages publish job hit its time limit, every lane had finished). No post-harness id came with it.
- **Decided: no mechanical check that a PR regenerates the lists.** A test cannot know which rows a lane is meant to keep writing;
  the gate report already counts the `unlisted` rows per lane, and the "CI lane gating maturity" scan reads that count. The rule
  for a PR that adds rows is in `docs/agent-interconnect.md`.

### Item 104 (closed 2026-11-06, PR #524; an Item 98 follow-up)

- **The problem.** The Item 98 check reads the pre-harness snapshot (`ci_test_results-selftest-<lane>-...`). `run_tests.bat` runs
  `harness.ps1`, which deletes `tests/~test-results.ndjson` and writes the `batch.*` rows into a new file, and `selftest.ps1` and
  `selftests.ps1` append (`self.stub.*` and the other bootstrap self-tests, `entry.helper.ok`). None of those rows is in the
  snapshot, so about 119 ids per lane were still invisible to the "a row that was never written cannot be red" hole Items 84 and 98
  describe; they were gated only for `pass:false`, per lane, by "Gate on NDJSON results".
- **What shipped.** A lane step "Upload post-harness rows" (after "Append matrix mode meta row") uploads that file as
  `post_harness_rows-selftest-<lane>-<run>-<attempt>`; `selftest-gate` downloads them ("Download post-harness rows") and runs the
  tool a second time, `check --stage post --baseline tests/expected_rows_post`, with its own `$postRc` (starts at 2, `$LASTEXITCODE`
  cleared before each check) ANDed into the `has_failures` the enforce step reads. `tests/expected_rows_post/<lane>.txt`
  (eight files, 119 ids, 120 for `cache`) came from two runs after the last row was added (`42231172648`, `42231664711`). The
  tool grew a `--stage {pre,post}` switch on `check` and `generate` (the artifact name, the console tag `expected-post-rows:` and
  the list header follow the stage; the default is unchanged). The gate row `diag.selftest_gate.verdict` has `post_rows_exit`; the
  step summary and the report artifact have the post report.
- **Decided: a separate artifact, not the existing `test-logs-*` one.** That artifact is uploaded before the meta row, so it lacks
  `meta.env.mode`, and its `path:` list is the `INPUT_PATH` limit hazard (CLAUDE.md, "Persisted CI run-page warnings"). The
  separate artifact is one file, seven days, and the gate has no dependency on the large one. `meta.env.mode` is in the artifact but
  is not listed: it is not a test row.
- **Decided: the four rows `selftests.ps1` writes are in both folders.** It runs twice per lane (its own workflow step, then
  `run_tests.bat`); the post entry proves the second run, which is the Item 84 hole. The unit test allows exactly the ids it finds as
  literals in `tests/selftests.ps1` and refuses a `batch.*` id in a pre list. The first version of that test forbade any overlap and
  failed on the freshly generated lists, which is how the exception got written down.
- **Tests.** `tests/test_expected_rows.py` (125 cases): the tool in both stages (artifact names do not cross, the console tag, the
  list header, the unchanged default), the post lists (one per matrix lane, sorted, registered, no `probe.` id, a `batch.*` and a
  `self.stub.*` row each, the overlap rule and a synthetic case that makes it fail), and the workflow read as text for both checks
  with a mutation case for each part (the post upload after the meta row and `if: !cancelled()`, the download before the check, the
  `$postRc` initialisation and cleared `$LASTEXITCODE`, `$value` ANDing exactly three codes, the report upload).
- **Red first, then the gate proof.** The red tests alone ran on one Windows lane (run `42278650918`, `contract-uv-fail`): exactly
  the eight intended failures (the tool in post mode, the post lists, the workflow wiring), nothing else red, and the fix was
  pushed under the early-push rule. The gate itself was shown with the usual throwaway: run `42280859689` (head `2ba613e`) listed
  `probe.expected_post_rows.missing` in the `contract-uv-fail` post list. Read from its artifacts: all eight lanes uploaded
  `post_harness_rows-selftest-<lane>-42280859689-1`; `selftest-gate-report-42280859689-1` says `expected-post-rows: MISSING
  lane=contract-uv-fail id=probe.expected_post_rows.missing` (the only missing id; the other seven lanes `0 missing`, one `not
  listed` each, which is `meta.env.mode`) and `FAILED`; `expected-rows` said `every listed row was written` (all `0 missing`,
  `0 not listed`); the gate row had `expected_rows_exit` 0, `post_rows_exit` 1, `exit_code` 1; the job failed at "Enforce
  aggregate self-test verdict" and nowhere earlier, while `Model quick-fix (inline)` and `Publish diagnostics to Pages` still
  ran and succeeded (deploy attempt 1). The only `pass:false` row in each of the eight lanes was `self.pytest.unit`, red on
  purpose: the two unit tests that refuse a probe id (`test_no_list_carries_a_throwaway_probe_id`,
  `test_every_id_is_registered_in_the_ndjson_doc`) failed in every lane, nothing else. The probe was removed in the next commit.
- **Not done on purpose.** Rows are not counted, lists are not regenerated by CI, and the post file is not compared with the
  pre-harness one. The aggregator's own `pass:false` verdict still covers only the pre-harness rows; the post rows are gated for
  `pass:false` per lane by "Gate on NDJSON results" as before, and now also for absence by this check.

### Item 101 (closed 2026-11-07, PR #525; filed 2026-10-31 from the maintainer's wording of README REQ-003.6)

- **The problem.** Item 38 moved the primary verification run, the cached-EXE start and the interpreter run to the app folder, but two
  launches still did `pushd dist`: the optimized build's own verification run (`:offer_optimized_build`) and every EXE start of the
  `--hidden-import` repair loop (`:hidden_import_recover`). A program that opens a file by a relative name saw `dist\` there and the
  app folder everywhere else; in the repair loop that made the first start die on the missing file before it could print the
  `ModuleNotFoundError` the loop exists to read, so the repair never began. The maintainer's rule (2026-10-31): every run the
  bootstrapper makes starts in the folder that holds the user's `.py` files, wherever the EXE sits.
- **What shipped.** Both launch lines take the EXE from an absolute path in an environment variable (`HP_OPTBUILD_EXE`, `HP_HIR_EXE`,
  set from the current folder on the line before and cleared right after) and nothing changes directory around them. The loop's
  capture stays `dist\~exe_out.txt`, the path the scan and the Item 96 hand-over read. The two old comments that called the `pushd dist`
  a deferred follow-up are gone. `tests/test_repair_consent.py` now finds "the first start" by the launch line instead of `pushd dist`.
- **Rows** (`tests/selfapps_workdir.ps1`, `conda-full`, gating, 15 minute limit per bootstrap, the start ledger written to an absolute
  path before anything else): `self.workdir.verify`, `.fastpath` and `.interpreter` are guards that stay green on purpose (they show the
  three starts Item 38 fixed still start in the entry folder); `self.workdir.repair` and `.optbuild` were the red rows. The ledger line
  records the working folder, who started the program (frozen or interpreter) and whether `workdir_data.txt` next to the `.py` opens by
  its relative name. `tests/test_workdir_start.py` pins the batch side (no live `pushd dist`, an absolute path through an environment
  variable at both launches, no directory change inside the two subroutines) and runs the script's judging functions through real
  `pwsh` on synthetic ledgers. The README shall REQ-003.6 reached main in PR #523 while this one was open, so the rows carry
  `req = 'REQ-003.6'` and the gap entry for it in `tests/test_req_shall_trace.py` is gone.
- **Evidence.** Red run `42317237016` (head `21a10a2`, tests only): `self.pytest.unit` red on exactly one test
  (`RealFiles::test_no_start_of_the_program_runs_from_dist`) on all eight lanes and nothing else red on any lane but `conda-full`; there
  the three guards are green and `self.workdir.repair` and `.optbuild` are red for the right reason (start 2 ran in `...\dist`, the data
  file did not open by its relative name; in `repair` the loop's own start died on that file, so `--hidden-import=colorama` was never
  added and only 2 starts were recorded where the fixed flow makes 3). No listed row was missing in any lane.
- **Fix run.** `42341378682` (head `e19f0e3`): all eight lanes read, none red (rows written: cache 107, real 291, conda-full 183,
  justme-test 102, uv 142, contract-uv 97, contract-uv-fail 93, uv-dl-fallback 94) and no listed row missing. On `conda-full` the five
  `self.workdir.*` rows are green with `startsOutsideEntryFolder` 0 and `startsWithoutData` 0: `repair` recorded 3 frozen starts (the
  loop's own start no longer dies on the data file, so `--hidden-import=colorama` was added and the repaired EXE ran), `optbuild`
  2 frozen starts, `verify` one frozen and one interpreter start (the checkpoint).
- **Not changed on purpose.** A frozen EXE's own `sys.argv[0]`-relative files still land beside the EXE (`docs/agent-interconnect.md`,
  "Single-verification smoke model"), and a plain double-click of `dist\<env>.exe` starts in `dist\` whatever the bootstrapper does.

### Item 99 (closed 2026-11-07, PR #525; assigned 2026-10-31 from the `gap:` entries of `tests/test_req_shall_trace.py`)

- **The problem.** Seven README shalls had no row that could fail for them: REQ-018.5 (the throwaway-check warning before the
  verification run), REQ-012.5 (the neutral panel note when the EXE verification is skipped by request) and the edges of the
  runtime-install offer, REQ-018.14 (asked once per invocation, before any change, within 30 seconds), .16 (not offered for a system
  Python, no interpreter or a fallback-built EXE, and the log says so), .20 (the check run's answer when the module is STILL missing),
  .21 (a failed install or rebuild stops that step and starts no provider cascade) and .22 (the prompt lists every package, `cv2` as
  `opencv-python`, `PIL` as `pillow`). Each had a `gap:` entry in `UNTRACED_SHALLS` saying what was missing.
- **What shipped.** Eight rows and one hook. `self.skiphooks.exe_only.panel` and `self.launch.warning.throwaway` in
  `tests/selfapps_skiphooks_single.ps1` (real lane; a third bootstrap of the `HP_SKIP_ENTRY_SMOKE` folder after a source change gives
  the rebuild whose verification run the warning must precede). Six `self.runtime.install.*` rows in the new
  `tests/selfapps_runtime_install_edges.ps1` (contract-uv lane, the lane with the most wall-clock headroom; its own gating step): gate
  rows cut the real `:runtime_install_offer` block out of `run_setup.bat` and run it under cmd.exe with a driver of stubs (a control
  scenario with a uv provider IS asked, so a driver that never offers cannot pass), and three real default bootstraps cover a package
  still missing after the install (`xlsxwriter` installs, a name with a trailing underscore cannot), an install that fails, and a
  rebuild that fails through the new hook `HP_TEST_FORCE_RTI_REBUILD_FAIL` (read only in `:rti_rebuild`, it gives PyInstaller an option
  it rejects). The seven `gap:` entries are gone from `UNTRACED_SHALLS`; the accept row of `selfapps_runtime_install.ps1` now also
  carries REQ-018.20 for the `verified` half.
- **How it is kept honest.** `tests/test_edge_rows.py` pins the scripts, the cut (labels, calls, variables, once-per-bootstrap guard,
  gate order, the single `choice /C YN /T 30 /D N` line, the provider set), the hook, the texts the rows look for (live `call :log` or
  echo lines of the batch file), the workflow step and uploads and the registry, runs each judging function of both scripts through real
  `pwsh` on synthetic runs, and has a mutation case per rule on a unique anchor. Its first drafts found a variable-name collision in the
  script's own judge (`$calls` over `$Calls`, PowerShell names ignore case), see `docs/agent-lessons-learned.md`.
- **Left alone on purpose.** REQ-018.16's "when no interpreter was selected": the scan returns before it reads anything when `HP_PY` is
  undefined, so a real run logs no line for that case; the gate row shows the line only for the block called directly with no provider
  (a README wording question for the README owner, not a code change). The status of a bootstrap after a failed rebuild is recorded in
  the row details, not asserted. Item 105 (Ctrl+C read as a yes in three timed gates) was found on the way and filed separately.

### Item 107 (closed 2026-11-13, PR #527; found 2026-11-07 while writing the REQ-004 rows)

- **The problem.** README REQ-004.7 writes every character outside `A-Za-z0-9_-` as `_` in the environment name, dots included.
  The batch file took the folder name with `%%~nI`, which drops everything after the LAST dot (that is a file extension to cmd), so a
  folder `Report.v2.1` was given the environment name `Report_v2` and a folder `app.v2` the name `app`: two different folders could
  share an environment and an EXE name. `tests/harness.ps1`'s static row `env.foldername` pinned the old spelling.
- **What shipped.** `for %%I in ("%CD%") do set "ENVNAME=%%~nxI"`, so the whole folder name reaches the sanitizing lines that follow;
  `env.foldername` now pins `%%~nxI`. Side effect to know: a folder whose name has a dot gets a different environment and EXE name
  after the fix, so its first run rebuilds the EXE once (the cached EXE is looked up by the new name).
- **Rows.** `self.envname.dotted` (`tests/selfapps_envname.ps1`, req `REQ-004.7, REQ-004.12`; every lane runs it) passes only when the
  log says `Environment name: Report_v2_1`, fails on the old `Report_v2` and records the name it saw as `observedName`. Red run
  `42409621915` (head `72fbaa2`, tests only): red on all eight lanes with `sawExpected` false and exit code 0. That row did not yet
  record which wrong name it saw (the test-logs artifact does not hold that scenario's folder either), so the cause rests on the
  line of code above; `observedName` was added in the next commit so the following run shows it.
- **Not changed on purpose.** `:ci_skip_entry` (the `HP_CI_SKIP_ENV` path) still ignores a dragged file argument by design, which is
  why `self.entry.req011.case` (REQ-011.2) proves only the cross-folder pre-flight comparison (its first premise, that the skip-env run
  would then use the other spelling, was wrong and was corrected after the first run read red on every lane).

### Item 109 (closed 2026-11-13, PR #527; found by the first run of `self.entry.picker.number`)

- **The problem.** `:determine_entry` runs twice in one normal bootstrap (once in `:after_env_mode_selection`, once in
  `:after_env_bootstrap`). When several equally good entry files exist, `:pick_entry_interactive` therefore asked the question twice;
  with a typed answer the second question got no input, `choice` timed out and the DEFAULT replaced the file the user had chosen, so
  the program that ran was not the one picked. README REQ-002.14 and .15 say nothing about the second run, because nobody had a row
  that counted the questions. `choice` reads piped standard input, so the row could pipe the number and count.
- **What shipped.** `HP_PICKED_ENTRY`: set at the end of `:pick_entry_interactive` after the log line `Picker entry selected`, cleared
  ONCE near the top of the file (next to `HP_HIC_ANSWER`, so a value inherited from the terminal can never stand in for an answer), and
  read as the first lines of the subroutine (`if defined HP_PICKED_ENTRY set "HP_ENTRY=..."` then `exit /b 0`), before the non-interactive
  gates. New README shalls REQ-002.19 [minor] (the question of REQ-002.14 is asked at most once in a run) and REQ-002.26 [minor] (the
  chosen file is used in every later step; split out of REQ-002.19 on PR #527's review so each id states one obligation).
- **Rows and tests.** `self.entry.picker.number` (`tests/selfapps_entry_picker.ps1`, req `REQ-002.16, REQ-002.19, REQ-002.26`) now also records
  `asked` (the number of times the menu text was printed) and `pickerRuns`, and passes only when both are 1; it was red on `conda-full`
  in run `42409621915` (`pickedB` and `pickedDefaultA` both true, `ranB` false: the typed `2` was logged and then the default replaced it,
  and the program that ran printed `entry-a`). `tests/test_picker_gate.py` (`PickerAsksOnce`,
  `once_problems`) pins the memory (one clear, before the subroutine; set after the log line; read before the gates) with a mutation
  case per rule.
- **Left alone.** A provider cascade re-enters `:determine_entry` a third time; the memory covers it too, by the same read.
  Item 108 (the picker lists `._` files) is a separate defect in the same subroutine, closed next.
- **Considered, not built (CodeRabbit on PR #527).** The read could sit in `:determine_entry`, before the automatic discovery, so a
  remembered choice also beats a preferred name (`main.py`, `app.py`, `run.py`, `cli.py`) that appeared between the two runs. The
  path needs a file to be created in the program folder between two points that run no user code (the dependency phase; only the
  opt-in `HP_PVW_KNOWN_IDEMPOTENT` run or a provider cascade after the verification run executes the program), and the file that
  appears would then be the one the author means. The move would also skip `~find_entry.py`'s emit and syntax check on the second
  call, which `self.entry.*` and `helper.find_entry.syntax` exercise. Revisit if a row or a field report shows the entry changing
  between the two runs.

### Item 108 (closed 2026-11-13, PR #527; found while writing the REQ-002 rows)

- **The problem.** `:pick_entry_interactive` built its list with `dir /b /a-d *.py | findstr /v /b /c:"~" | sort`. A macOS AppleDouble
  file such as `._main.py` (a metadata copy a Mac writes next to the real file on a USB stick or a zip) was offered as a candidate, while
  `find_entry.py` skips it (`self.entry.ignored` shows that half). A person who typed its number ran a metadata file that is not a
  program. README REQ-002.13: the bootstrapper shall not take a file whose name starts with `~` or `._` as a candidate for the entry.
- **What shipped.** One more stage in the menu line: `findstr /v /b /l /c:"._"` (`/l`, so the dot is literal and not a regex character).
  `tests/test_picker_gate.py` (`PickerMenuFilter`, `menu_filter_problems`) pins both stages, the `~` one and the `._` one, and a mutation
  case per stage proves the pin can fail; it was read red against the old line first.
- **Row.** `self.entry.picker.metafile` (`tests/selfapps_entry_picker.ps1`, req REQ-002.13): a folder with `a_app.py`, `b_app.py` and
  `._a_app.py`, the picker forced with `HP_TEST_FORCE_PICKER` and the number piped; it passes only when the menu is shown, both real files
  are listed as `[1] a_app.py` and `[2] b_app.py`, and `._a_app.py` is not listed. Red run `43399944717` (head `eeeaa69`, before the fix):
  red on `conda-full` with `menuShown` true, `realListed` true, `metaListed` true and `numbered` false, and no other red row on any of
  the eight lanes. The test-logs artifact does not carry the picker scenario folders (the upload path list is at its length limit, see
  CLAUDE.md "Persisted CI run-page warnings"), so the row's own details are the evidence.

### Item 105 (closed 2026-11-13, PR #529; found 2026-11-07 while writing the Item 99 gate rows)

- **The problem.** `choice /C YN ... /T 30 /D N` leaves errorlevel 1 for Y, 2 for N and for the timeout default, 255 for an error and 0
  for Ctrl+C or Ctrl+Break, and `if errorlevel 2` is true for 2 or MORE. Three timed questions, `:cascade_consent_gate` (README
  REQ-005.10), `:visa_subfolder_gate` (REQ-008.11) and `:runtime_install_offer` (REQ-018.15), sent only 2 and 255 to their decline, so a
  person who pressed Ctrl+C at the question and answered N to cmd's own "Terminate batch job (Y/N)?" took the batch on to the accept
  line: a provider cascade (a second environment, the program started again), an NI-VISA driver install, or a package install plus a
  rebuild. README REQ-005.10 (the cascade follows explicit consent), REQ-008.11 (anything other than yes installs no driver) and
  REQ-018.15 (anything but an explicit yes installs, edits and rebuilds nothing) all make an interrupted question a no, and REQ-018.2
  asks for explicit consent before any further run. `:hidden_import_consent` (Item 97) already had both guards.
- **What shipped.** One line per gate, `if not errorlevel 1 goto <the same decline label>`, directly after the `if errorlevel 2 goto`
  line, so only a code of exactly 1 reaches the accept line. Nothing sits between the `choice` line and the guards, not even a `rem`;
  the explanation is a `rem` line above the `choice` line. The new script `tests/selfapps_choice_cancel.ps1` (contract-uv lane, its own
  gating step in `batch-check.yml`) cuts each real gate block out of `run_setup.bat`, runs it under cmd.exe with closed standard input
  and a stub in place of the one `choice` line that answers 1, 2, 0 and 255 in turn and records its arguments, and writes four rows,
  `self.consent.cancel.cascade`, `.visa`, `.install` and `.repair` (the control: `:hidden_import_consent` was already right, so a driver
  that cannot tell accept from decline fails it). `tests/test_choice_cancel.py` pins the batch side (the four labels once and in order,
  each block reaches only names the driver defines, one live `choice` line per block directly followed by the two guards with the same
  target, the heading and each decision's log line matched by one live line) and runs the script's judging functions through real
  `pwsh` on synthetic runs, with a mutation case for each rule; two anchors in `tests/test_edge_rows.py` moved with the inserted line.
- **Evidence.** Red run `43442985124` (head `d56ef96`, the test only): the contract-uv lane had exactly three red rows, `cascade`, `visa`
  and `install`, each red only in its Ctrl+C scenario (`errorlevel 0 (Ctrl+C or Ctrl+Break) was taken for a yes: the gate accepted`;
  the driver's own result file shows `RC=0`, `NEED_VISA=1` and the install call) while its yes, no and error scenarios behaved as the
  README says, and `repair` was green. Every other lane had no red row, no listed row was missing anywhere (contract-uv wrote 115 rows,
  4 of them not yet listed: these four) and the aggregate check was red for those three rows alone.
- **Fix run.** Read on all eight lanes before the merge; its run id and row counts are in the squash commit message (a docs-only push
  after the run would have cost a second full run).
- **Not changed on purpose.** The entry picker's `choice /C 123456789` takes a digit and not a yes, so it is a different shape and is
  not covered. The four new row ids belong in `tests/expected_rows/contract-uv.txt` once they have appeared in green runs (lane 1 owns
  those lists).

### Item 121: Pages publish deploy-retry budget (closed 2026-11-14, PR #528; found in run `42384855330`, the Pages publish of a green `main` run)

- **The problem.** `publish_diag` deployed the Pages artifact up to three times with a `sleep 1200` between attempts and no `timeout`
  on the `actions/deploy-pages` steps, so each hung attempt ran to the action's 10 minute default (606 s and 604 s in that run). The
  20 minute wait started about 22 minutes in and the job's `timeout-minutes: 40` cancelled it in the middle; attempt 3 never ran. The
  worst case was about 54 minutes against 40. The step that gave up is `continue-on-error`, so the job read as a cancelled publish with a
  long wait step and nothing else.
- **What shipped.** Attempt timeouts of 300000, 300000 and 600000 ms, set in each step so the action's default is never a term; waits of
  `sleep 30` and `sleep 600`; about 36 minutes in the worst case against the unchanged 40. `tests/test_pages_deploy_budget.py` adds the
  budget up from the workflow text (about 5 minutes of setup + every deploy `timeout` + every `sleep`) and fails with the total; the old
  shape of that run (no timeouts, `sleep 1200`) is one of its refused fixtures.
- **Evidence.** The normal path in practice: the Pages publish of `main` run `43559506767` (head `7bed154`, the merge of #528) deployed on
  attempt 1 in 8 seconds and skipped both waits and the other two attempts; every lane and the aggregate were green. The retry path
  itself (attempts that hang to their limit) has not been exercised by any run: a real hang cannot be made on demand, and the unit
  test only adds the budget up from the workflow text (it does not simulate a hanging deploy).
- **Rule kept.** A job that retries holds the arithmetic at or below `timeout-minutes`; see `docs/agent-lessons-learned.md`
  ("A job's `timeout-minutes` is a sum") and `docs/agent-interconnect.md` (`publish_diag` "Prep site directories").

### Item 120: the embed rows no longer depend on the runner's Miniconda (closed 2026-11-16, PR #534; found in run `43608572893`, PR #531)

- **The problem.** The four `self.embed.version.*` rows (`tests/selfapps_embed_version.ps1`, real lane, gating) ran the bootstrapper with
  the runner's real `PUBLIC`. In that run `~envsmoke` could not download uv from github.com, fell back to conda and installed Miniconda
  into `C:\Users\Public\Documents\Miniconda3`; 25 minutes later the embed rows found a Miniconda there, the main flow computed `PYSPEC`
  itself and the embed tier never printed its own "a Python version request was found" line, which each row requires. The product was
  right (the swap happened, the program ran under the requested minor) and the premise of the rows (no uv, no Miniconda, the chain README
  REQ-009 names for this tier) was not true, so a pull request that touched none of it was held by the aggregate check.
- **What shipped.** Every bootstrap of the script gets its own empty `PUBLIC` (`<work>_public`) from its launch file, which also writes
  `~embver_public.txt`; all five rows require `publicIsolated`. A fifth row, `self.embed.version.isolated`, puts a decoy Miniconda in the
  PROCESS `PUBLIC` (a stub `condabin\conda.bat` that records each call) and requires that it was never called, that the request line and
  the embed provider line are present and that the newest minor ran. `tests/test_embed_tier.py` pins the `PUBLIC` handling
  (`test_every_scenario_has_its_own_public_folder`, the decoy's contents, the `isolated` scenario's conditions) with mutation cases.
- **Evidence.** Red first, for the right reason: run `43685182910` (real lane) had the decoy's `conda.bat` called once (`python -V`),
  `publicSeen` the decoy folder, no request line and no embed provider line. Green after the fix: runs `43734481738` (head `e8ba2e4`) and
  `43763108492` (head `71f255a`), all five rows true with `publicIsolated` true, `decoyCalls` 0 and one `python3NN.dll`; the id
  `self.embed.version.isolated` joined `tests/expected_rows/real.txt` from the green run `43708161372` and was written again in both.
- **Rule kept.** A scenario that must not see something the runner may hold proves it with a planted copy of that thing, not by running
  where it happens to be absent: `docs/agent-lessons-learned.md` ("A scenario's premise can also be broken by an earlier scenario's
  fallback").

### Item 106 (shipped 2026-11-14; assigned 2026-11-13 from the `gap:` entries of `tests/test_req_shall_trace.py`)

- **The problem.** Five README shalls had no row able to fail for them: REQ-005.1.6 (a run whose install fails records nothing, so the
  next run sees the same changes again), REQ-005.1.12 (a PEP 723 header the user wrote is never removed from), REQ-005.1.13 and .14 (when
  the merge cannot run the bootstrapper warns, uses the highest ranked list alone and goes on to a normal end) and REQ-018.7 (the
  re-verification run inside the `--hidden-import` repair loop ends after 30 seconds whatever output it produces). `tests/test_dep_merge.py`
  pinned the helper; the batch lines around it were read by nothing that could fail.
- **What shipped.** Two scripts, five rows, each script in its own gating step of the contract-uv lane (the lane with the most wall-clock
  headroom). `tests/selfapps_dep_merge_edges.ps1` runs seven real default bootstraps of four folders with the user's program never started
  (`HP_SKIP_ENTRY_SMOKE`, `HP_SKIP_EXE_SMOKERUN`; the build still runs). F, three runs (a baseline, then the user deletes `termcolor` and
  adds `six==999.0.0`, a pin no index can satisfy, then a third unchanged run), shows the three `~dep_base.*.txt` records byte-identical
  after the failed install and the same removal reported again. U, two runs with the header write-back switched off in the first, shows
  that a header the user wrote keeps a package the user deleted from `requirements.txt` ("so it stays") and is never removed from. X
  (`HP_TEST_FORCE_EMIT_FAIL=HP_DEP_MERGE`) and H (`~requirements.merge.tmp` held open with `FileShare.None`, so the helper fails while it
  works and the batch file's `del` cannot clear it) show the `[WARN] The dependency lists could not be merged` line on the console and in
  the setup log, the `pyproject.toml` list alone in `requirements.txt` and installed, and state ok with exit code 0. Rows
  `self.depmerge.failed.records`, `.header.userwrote`, `.fallback.emit` and `.fallback.helper`. `tests/selfapps_repair_cap.ps1` runs one
  default bootstrap (`HP_TEST_REPAIR_ANSWER=Y`) of a program that loads colorama by a runtime string and then prints a flushed line a second
  for 100 seconds, with a ledger at an absolute path: the seconds from its first line to its last must be 10 to 45 and it must never
  reach `done`, the setup log must show the repair rebuild and then the TIMED OUT status line, and when the bootstrap returns no process may
  still run from `dist` (read through CIM before a leftover is stopped). A bootstrap that never reached the loop cannot pass. Row
  `self.repair.cap`.
- **What the first run found (a product defect, fixed in the same PR).** `self.repair.cap` was red on its first run, for the right
  reason and on no other lane (run `43532440009`, contract-uv: `spanSeconds` 100.1, `ticks` 100, `done` true, `orphansAfterBootstrap` 0,
  the repair line at 0:22:43 and the TIMED OUT status line at 0:24:32): the loop's run was reported as timed out, but only after the program
  had printed all 100 lines and ended by itself. The inline line called `Process.Kill()` after `WaitForExit(30000)` and then read both pipes.
  A PyInstaller onefile EXE is two processes; `Kill()` ended the bootloader, the program below it kept the pipes open and
  `ReadToEndAsync().Result` waited until it ended. The fix, pushed under the early-push rule (the row was red for the right reason and every
  other lane of that run was green): `taskkill /F /T /PID` on the id of the started process (waited for at most 5 seconds), `$p.Kill()` as the
  fallback when taskkill cannot be started, each read bounded by `Task.Wait(5000)`, the exit code or -1 still the last line printed.
  `tests/test_repair_cap.py` gained the pins and `TheLineRunThroughPwsh` (stand-in programs under pwsh on a POSIX host, the first version of
  the line as the control that shows the defect). Left alone and filed as Item 110: the same Kill-only shape in `:offer_optimized_build`'s
  verification line and in `tools/exe_smokerun.ps1`. (Slice (a), the optimized build's line, is closed, see "Item 110 slice (a)" below.)
- **How it is kept honest.** `tests/test_dep_merge_edges.py` and `tests/test_repair_cap.py` pin each script (literal row ids and tags, the
  environment of every run, closed standard input, the process-tree kill and the time limits, its own exit codes), the texts the rows look
  for (each is written by a live line of `run_setup.bat` or by the real `tools/dep_merge.py` run on the scenario inputs), the repair loop's
  one start line (the reads started before `WaitForExit(30000)`, the process-tree kill with its fallback, both reads bounded, the result
  printed last, the default -1 before the test for 0, all inside its own block), the workflow steps and the registry, and run every judging function through real `pwsh` in strict mode on synthetic
  runs, with a mutation case for each rule. The five `gap:` entries are gone from `UNTRACED_SHALLS`.
- **For the README owner.** REQ-005.1.12 says "a PEP 723 header that it did not write", but after one successful write-back the whole
  header, the user's lines included, has a record, so the product treats a header it has once added to as its own. The scenario tests the
  unambiguous reading (a header with no record, because the write-back was off in the run that met it).
- **Evidence.** The reading of the five rows on their first run is in the squash commit message (a docs-only push after the run would cost
  a second full run). The five ids join the contract-uv list in `tests/expected_rows/` once they have appeared in green runs (lane 1 owns it).

### Item 110 slice (a) (2026-11-20, PR #539; the optimized build's verification line, the first of the two launches Item 106 left alone)

- **The gap.** `:offer_optimized_build` starts the new Nuitka EXE for up to 30 seconds (README REQ-018.36 says the log tells for how long at most) with the repair
  loop's first version of the line: `$p.Kill()` after `WaitForExit(30000)` and then `$so.Result|Out-Null;$se.Result|Out-Null`, unbounded. A onefile EXE is two
  processes, so `Kill()` ends the bootloader only and the read waits until the program below it ends by itself. No row asked it to end a program that keeps printing.
- **What shipped (red test first).** `tests/selfapps_optbuild_cap.ps1` (row `self.optbuild.cap`, tag `REQ-018.36`, contract-uv lane, gating from its first run) cuts
  the real block (`set "HP_OPTBUILD_VERIFY_EXIT=-1"` up to `if not "%HP_OPTBUILD_VERIFY_EXIT%"=="0" (`) out of `run_setup.bat` and runs it under cmd.exe with closed standard
  input against a stand-in EXE, a `.cmd` that starts a holder program (the process-tree shape of a onefile EXE). Scenario `cap`: the holder prints a flushed line a second for 100
  seconds, the ledger (absolute path) must span 15 to 50 seconds without `done`, the driver must return the exit code -1 inside 75 seconds and nothing of the holder may still run
  from `dist` (read through CIM before a leftover is stopped). Scenario `exit`: a program that ends by itself gives 0 with `done`, so the cap cannot pass by killing everything.
  `tests/test_optbuild_cap.py` pins the script, the cut block, the line's text and its place, and runs the line's own PowerShell through pwsh on a POSIX host against stand-in
  bootloaders with the first version of the line as the control that must show the defect. The red test went up alone (head `8a7a6db`, run `44708958163`); the fix is a separate
  commit: the line now carries the repair line's stop text (`taskkill /F /T /PID`, waited for at most 5 seconds, `Kill()` as the fallback, both reads `Wait(5000)`, exit code or
  -1 printed last).
- **The red run, read before the fix was pushed (run `44708958163`, head `8a7a6db`).** `self.optbuild.cap` was red in contract-uv for the right reason: scenario `cap` finished with
  the stand-in reaching its last line (100 ticks, 99.3 seconds on its own clock, driver 101 seconds, exit -1 printed, nothing left running) and three problems that name the cap,
  the program's clock and the driver's clock; scenario `exit` (the control) was clean (0, `done`, 2.0 seconds). `self.pytest.unit` was red on every lane for the two
  `tests/test_optbuild_cap.py::RealFiles` tests that read the real batch file (the two more that fail on a Linux host run the real line through pwsh against shell-script stand-ins and are skipped on a Windows runner). Every other red row of
  that run was one cause that is not this change: on the Windows image `20261116.315.1` (provisioner `20261111.635`, OS build 26100.33828) the uv zip downloads (14.84 MB) and
  `~uv_bin\uv.exe` is still missing afterwards, so uv acquisition logs `uv: acquisition failed` and the run uses conda; lanes that landed on the older image
  `20261103.298.1` (the `uv` lane of that run, OS build 26100.33674) acquired uv 120 times. The two other branches CI started the same morning (`44708489835`, `44708165167`)
  show the same rows red on whichever lanes got the new image (`real` in both), so the held gate is an image rollout and not a change of any of the three branches. The smoke runner's silent window program may be wanted open for the last-chance offer's window question
  (Item 82 slice 2, `~smokerun_killed.txt`), so ending its whole tree is a decision first. That is slice (b), still Item 110 in CLAUDE.md.
- **The green read (PR #539, run `44843116242`, head `a3bc113`: main with Item 127's fix merged in plus the test-only nit commit).** All eight lanes green with no `pass:false` row in any pre- or post-harness file, `self.pytest.unit` true everywhere (2636 passed), `self.optbuild.cap` true in contract-uv (scenario `cap`: the holder's own clock 29.1 seconds, driver 30 seconds, never reached the last line, exit -1, nothing left running; scenario `exit`: 0, `done`, 2.0 seconds, nothing left running), and the gate report `0 missing` for every list. The two earlier runs of the fix (`44750686801`, `44799205275`) had the same `self.optbuild.cap` row true and were red only in rows of Item 127. The row is listed in `tests/expected_rows/contract-uv.txt` with the follow-up that also lists lane 3's six ids.
- **For the README owner.** REQ-018.36 only says the log names the limit. A shall that the run ends at that limit and that nothing the run started keeps running would state what
  the row proves; the proposal is in the PR body.

### Item 111 (shipped 2026-11-14; the next batch of `gap:` entries of `tests/test_req_shall_trace.py`, after Item 106)

- **The problem.** Six README shalls had no row able to fail for them: REQ-003.3 (the working files and the build output are created in
  the folder where the bootstrapper was started), REQ-015.7 (no file the user is meant to keep or share gets a name that starts with `~`),
  REQ-015.8 (deleting a `~` file does not lose the user's work), REQ-016.6 and REQ-016.7 (the briefing of a run whose EXE could not be
  verified shows the command and says what REQ-016.7 names) and REQ-008.14 (`NOINPUT` or `HP_NONINTERACTIVE` alone answers the NI-VISA
  subfolder question with no, without waiting). The README notes of REQ-015 and REQ-016 said so in words ("No row names REQ-015.7 or
  REQ-015.8"); the CI folders never start with `~`, so a name derived from the folder could not show the tilde rule, and every
  bootstrap of the NI-VISA rows carries the CI marker, so only that one of the three signals was ever shown to skip the wait.
- **What shipped.** Three scripts, eight rows, each in its own gating step of the contract-uv lane. `tests/selfapps_tilde_files.ps1`
  bootstraps a program (it imports colorama, so the pipreqs scan writes `requirements.txt`) in a folder named `~tilde_work`, twice by
  default: the first run must leave `~setup.log`, `~bootstrap.status.json` and `dist\_tilde_work.exe` in that folder, nothing beside it
  and nothing changed in the folder of the scripts or the repository root (`self.tilde.workfolder`); every file the briefing says to keep,
  the two git files and the EXE it names must exist under a name without `~` (`self.tilde.keepfiles`); every `~` entry is then deleted,
  as the briefing says is safe, and the second run must end ok with exit code 0, print the program's line, build the EXE again and leave
  the user's files as they were (`self.tilde.deletable`). `tests/selfapps_caveat_briefing.ps1` bootstraps a program that exits with 3 so
  that the EXE check fails, and reads the caveat briefing: the command it shows (two quoted paths, the interpreter exists) is written to
  a `.cmd` file as printed and run from the program folder and must print the program's line and leave exit code 3
  (`self.caveat.runline`), and the caveat must say the environment was set up and packaging finished without a fatal error, claim no
  verified installation and match the setup log's WARN line, not its INFO line (`self.caveat.sentences`).
  `tests/selfapps_visa_signals.ps1` cuts `:visa_subfolder_gate` out of `run_setup.bat` and runs it three times under cmd.exe with closed
  standard input and a stub that answers yes in place of the one `choice` line: `NOINPUT` alone and `HP_NONINTERACTIVE` alone must
  decline and must not read the console, and a run with no signal (the control) must reach the stub once with `/T 30 /D N` and honor its
  yes (`self.nivisa.signals.noinput`, `.nonint`, `.control`).
- **How it is kept honest.** `tests/test_tilde_files.py`, `tests/test_caveat_briefing.py` and `tests/test_visa_signals.py` pin each
  script (literal row ids and tags, the environment of every run, closed standard input, a process-tree kill and time limits, its own exit
  codes), the texts the rows look for, and the workflow step and registry entries. The briefing is replayed from the real echo lines of
  `:print_postflight_briefing` and handed to the scripts' own judging functions through real `pwsh`, so a reworded heading fails locally
  with the sentence to change; the judging functions run in strict mode on synthetic runs with one red case per comparison, and every
  pin has a mutation case that shows it can fail. The six `gap:` entries are gone from `UNTRACED_SHALLS`.
- **Review of PR #530 (CodeRabbit, three minor findings, all taken).** The sentence judge of `self.caveat.sentences` let a sentence off
  the claim check when it held any negation word, so "Your dependencies were verified, not just installed." passed; it now judges each
  verification word of a sentence about the dependencies or their installation and lets it off only when a negator stands at most two
  words in front of it or it starts with un-. It also accepted a console that carried the success wording as well (the runline judge
  already refused it), and the PowerShell-dependent classes of the five new unit-test files now skip when `pwsh` is absent, like the
  older ones. Each has a rejecting synthetic case and a mutation case. The three new behavior tests are red against the old judge (run
  through real `pwsh` before the change: it accepted "verified, not just installed" and a console with the success wording as well,
  and flagged the honest "is unverified"); the seven mutation tests need the new code to exist.
- **Left.** REQ-020.5 and .9 (need a hook), the rest of REQ-008 (.2, .5, .6, .12, .15), REQ-018.6, .13, .19 and .30, REQ-007.12, .17 and
  .20, REQ-016.8 (read from code: every CI lane carries the CI marker, so no row reaches a `pause`). The REQ-013 family, REQ-003.1 and .2,
  REQ-004.3 and .4 and REQ-023.1 are lane 3's.
- **Evidence.** The reading of the eight rows on their first run is in the squash commit message. The eight ids join the contract-uv list
  in `tests/expected_rows/` once they have appeared in green runs (lane 1 owns it).

### Item 122 (shipped 2026-11-15; the third batch of `gap:` entries of `tests/test_req_shall_trace.py`, after Items 106 and 111)

- **The problem.** Four README shalls had no row able to fail for them: REQ-008.2 (an NI-VISA driver that is already installed is
  neither downloaded nor installed again), REQ-008.15 (the Python `pyvisa` package is installed whether the answer to the subfolder
  question of REQ-008.7 is yes or no), REQ-020.5 (after the answer Y the damaged conda installation is deleted and a fresh Miniconda is
  installed in its place) and REQ-020.9 (when no conda installation exists after that, the run ends with exit code 4 and says that the
  fresh install failed). The README Tests note of REQ-020 called the last two "shown by inspection of `run_setup.bat`": the existing rows
  reach the answer Y only through `HP_TEST_SKIP_EVICT`, which skips the deletion and the download so that the CI Miniconda stays intact, or
  stop at a locked file (REQ-020.6), so nothing ran the deletion followed by the install and nothing ran the exit code 4. For REQ-008.2 no
  hosted runner has the driver (a real install attempt there ends with installer exit code -125202) and the registry value the block looks
  for cannot be written without a permanent change to HKLM, so the branch for a present driver never ran; and no row listed the packages
  of the environment after either answer to the subfolder question.
- **What shipped.** Two new scripts, one extended script, six rows and one helper module; five rows in two gating steps of the contract-uv
  lane (the lane with the most wall-clock headroom), one in the existing real and conda-full pyvisa step. `tests/selfapps_conda_evict.ps1`
  cuts the block `:evict_and_rebuild` and the subroutine `:select_conda_bat` out of `run_setup.bat` and runs them under cmd.exe with closed
  standard input against a driver of stubs (a `:log` and a `:die` that write to a ledger, a `:download_miniconda_exe` and a
  `:try_conda_install` that record whether the folder of the damaged installation is already gone). Scenario evict: the damaged
  installation (a `conda.bat` that exits 1, a marker file and a nested folder, in a private PUBLIC folder) is deleted by the block's own
  `rmdir`, the download and the install start with the folder gone, and the run goes on at `:after_conda_bat_validation` with `CONDA_BAT`
  pointing at the fresh `conda.bat`, `HP_CONDA_JUST_INSTALLED` set and nothing left of the old installation
  (`self.corrupt.conda.evict.install`). Control: the same with `HP_TEST_SKIP_EVICT` set, so nothing is deleted and the stubs are never
  called, which keeps the first scenario's result from being the driver's. Scenario nofresh: the install leaves no `conda.bat`, the block
  calls `:die` with the fresh-install message and the code 4 and ends with exit code 4 without reaching the line after it. One real
  bootstrap (private PUBLIC with a damaged conda, private TEMP, `HP_FORCE_CONDA_ONLY=1`, `HP_TEST_HEAL_ANSWER=Y`, `HP_OFFLINE_MODE=1`, every
  other `HP_` and `PVW_` variable cleared) shows the whole path: the real health check fails, the answer Y deletes the installation, the
  offline mode skips the Miniconda download, and the run must end with exit code 4 after the four log lines of the contract, in order
  (`self.corrupt.conda.evict.installfail`). `tests/selfapps_visa_present.ps1` cuts the NI-VISA block (`:visa_wanted` to `:visa_done`) out of
  `run_setup.bat`, replaces its two `reg query` lines, its two download lines, the installer call and `:visa_subfolder_gate` by recording
  stubs and runs it under cmd.exe in three scenarios with one ledger file that the driver, the stubs and the block's own log lines write in
  order. noinstall: `NEED_VISA=1` and the registry value is there from the start, so the block logs `[VISA] present` once and downloads
  nothing, installs nothing and logs no skip (`self.nivisa.present.noinstall`). subfolder: `NEED_VISA=2` (the import is only in a
  subfolder) with the value there, the same, and the question of REQ-008.7 is not asked because the look for a present driver comes before
  it (`self.nivisa.present.subfolder`). control: the value is absent at the first look and there after the installer stub ran, and the same
  block downloads once, starts the installer once, looks again and logs install_success, so the first two rows cannot pass because the block
  never installs (`self.nivisa.present.control`; its installer file is a four byte `MZ` file, so the block's own PowerShell check of the
  download runs on it). `tests/selfapps_pyvisa_subfolder.ps1` got a fifth row, `self.nivisa.pyvisa.installed`: it reads
  `~dependency_installed.txt`, the pip freeze the bootstrapper writes after the dependency install and before the NI-VISA step, of the
  declined run and of the accepted run, and requires the answer to be on record, the setup log to say that the installed packages were
  captured, and a `pyvisa` line (`pyvisa==...`, or `PyVISA @ ...` as conda lists it; `pyvisa-py` is another package) in both. The unit
  tests of the two new scripts share `tests/judge_support.py`.
- **How it is kept honest.** `tests/test_conda_evict.py`, `tests/test_visa_present.py` and `tests/test_judge_support.py` pin each script
  (literal row ids and tags, its own `exit 1` / `exit 0`, closed standard input, the environment of every run, the process-tree kill and the
  time limit), the cut blocks (each label once; only the calls, jumps and variables the driver defines; the deletion and the install
  behind the `HP_TEST_SKIP_EVICT` guard in the order the ledger reads; exactly two live `reg query` lines and the look at the registry
  before the question, the download and the installer; each line the driver replaces exactly once), the texts the rows look for (each is
  written by a live `call :log` or `:die` line), the workflow steps and the registry. The two drivers are built from the real blocks and run
  through real `pwsh`, and the judging functions run in strict mode on synthetic runs with one red case for each comparison (a download or an
  installer call for a present driver, a question that was asked, a control that never installed, a deletion that did not happen, an install
  that started with the old folder still there, a wrong exit code, a log line out of order, a freeze without `pyvisa`). Every mutation case
  edits a line that `mutate()` has shown to occur exactly once. The four `gap:` entries are gone from `UNTRACED_SHALLS`.
- **Stated limits (also in the scripts' headers).** The registry answer of the visa rows is the scenario's: they prove what the block does
  after each answer, and that its two lines look at the key and the value that NI-VISA writes is pinned as text. The real NI-VISA installer
  is not run (a hosted runner cannot install it), and the evict rows do not run the real Miniconda installer (a download of about 100 MB;
  the conda-full lane runs the same two subroutines on every bootstrap). Both pyvisa folders declare `pyvisa` in `requirements.txt`, so the
  row shows that the answer does not change which packages are installed, not that the import alone adds the package.
- **For the README owner (lane 3 owns README.md; the proposed wording is in the PR body).** The Tests note of REQ-020 says the fresh install
  of REQ-020.5 and the exit code of REQ-020.9 are shown by inspection of `run_setup.bat`; it can name `self.corrupt.conda.evict.install` and
  `self.corrupt.conda.evict.installfail` instead. The Tests bullet of REQ-008 can add `self.nivisa.present.noinstall`, `.subfolder` and
  `.control` (REQ-008.2) and `self.nivisa.pyvisa.installed` (REQ-008.15).
- **Left.** REQ-007.17 (answering yes to the system-Python build question would install PyInstaller into the runner's own Python) and
  REQ-007.20 (no check reads every message of the build step), REQ-016.8 (read from code: every CI lane carries the CI marker, so no row
  reaches a `pause`), and the shalls that are unit-tested only and can become rows later: REQ-008.5, .6 and .12, REQ-018.6, .13, .19 and
  .30. The REQ-013 family, REQ-003.1 and .2, REQ-004.3 and .4 and REQ-023.1 are lane 3's.
- **Evidence.** The reading of the six rows on their first run is in the squash commit message. The five contract-uv ids and the pyvisa row
  (real and conda-full) joined `tests/expected_rows/` on 2026-11-16 (lane 1 owns it), read from the push run of #535's merge
  (`43734580455`) and the first run after it (`43763108492`), both green with every one of the six rows true.

### Item 123 (shipped 2026-11-15; REQ-007.17 and REQ-007.20, the two `gap:` entries the Item 122 entry listed as left)

- **The problem.** Two README shalls had no row able to fail for them. REQ-007.17 (when the user agrees to the system-Python build question,
  the bootstrapper builds the EXE as it does for every other provider) was listed under "Not checked" in the README Tests note of REQ-007:
  the rows of `tests/selfapps_sysbuild.ps1` answer N or let the CI marker decline, so no scenario ran PyInstaller under the system tier, and
  a plain "answer Y" scenario would have installed PyInstaller into the runner's own interpreter. REQ-007.20 (every message about the build,
  the check run of the executable or its failure names the artifact and the tool in plain words) was a `gap:` entry as well, because
  nothing read the messages. Reading every console message of `run_setup.bat` found 33 that talk about building, bundling, packaging or
  verifying without saying EXE or naming a tool, for example `[INFO] Optimized build: declined.`, `[INFO] Building with the fallback build
  system only.`, `[REPAIR] rebuild complete after runtime install.` and the post-flight notes about "packaging your app", so a reader cannot
  tell that they are about the optional one-file program and not about the environment, which is already installed.
- **What shipped, in two commits (the first red on purpose, no product text changed).** A ratchet over every console message of
  `run_setup.bat` (`tools/exe_wording.py`, `tests/exe_wording_exempt.txt`, `tests/test_exe_wording.py`) and one real accept scenario on the
  `contract-uv` lane (`tests/selfapps_sysbuild_accept.ps1`, rows `self.sysbuild.accept` for REQ-007.17 and `self.sysbuild.wording` for
  REQ-007.20, gating from the first run; `tests/test_sysbuild_accept.py` pins what it assumes of the batch file and runs its judging functions
  through a real `pwsh`). The ratchet reads the batch file as text and finds each message the way a person sees it: consecutive line-start
  `echo` lines of one label are one message, and so are `call :log "..."` lines (a `call :sub "[TAG] ..."` too), the `set /p` and
  `choice /M` prompts, an inline `if ... echo` and both branches of a one-line if/else. `[DEBUG]`, `[TRACE]` and `[INSTALL]` lines are
  not messages (`:log` keeps them off the console). A message that holds a word about the build (build, builds, building, built, rebuild,
  packaging, packaged, bundle, smoke, verification) must also hold a plain word (EXE, `.exe`, executable, PyInstaller, Nuitka, standalone, or
  the cached EXE path variable), unless its normalized text is in `tests/exe_wording_exempt.txt` under a category (usage, environment,
  interpreter, provider, embed, exit_code, program, diagnostic, prompt: 34 entries, a cap the unit test holds). A stale, needless or duplicate
  entry fails too, so the list can only shrink or be re-decided on purpose. Its `console` mode judges the timestamped log lines of a real
  run by the same rules (an exempt entry with a variable becomes a template) and prints one JSON line. The scenario bootstraps one folder
  for real: a private virtual environment made from the runner's python is the system Python (its `Scripts` folder first on `PATH`, so
  PyInstaller is installed into it and not into the runner's own interpreter), the other tiers fail by decree (`HP_OFFLINE_MODE=1`,
  `HP_TEST_FORCE_CONDA_FAIL=1`, `HP_TEST_FORCE_VENV_FAIL=1`), both questions are answered Y (`HP_TEST_SYSCON_ANSWER`,
  `HP_TEST_SYSBUILD_ANSWER`), `HP_CI_LANE` makes the elective offers after the build decline without waiting, every `HP_`/`PVW_`/`NOINPUT`
  variable of the runner is cleared first and standard input is closed. `.accept` requires, each once and in order, the lines of the tried
  tier, the REQ-014 consent, the private interpreter, the provider, the REQ-007 consent, the start of the build, `PyInstaller produced
  dist\<exe>`, the check run through the packaged EXE (then exit 0 and success), none of the lines of the declined path, the EXE named
  under `Your standalone application is ready:`, the program's line in `~run.out.txt`, state `degraded_env` with exit code 0, and the EXE
  started on its own exiting 0 with the line. `.wording` hands the same console to the judge and requires that it ran, found no violation
  and read enough (at least 30 log lines, 6 about the build, 4 that name the EXE, 1 exempt), so a console that never reached the build
  cannot pass.
- **The rewording (second commit).** Insert or append only, so every substring an existing test pins stays (`Optimized build: declined`,
  `Pre-build collect-submodules:`, `[REPAIR] rebuild complete after warnfix.`, `attempting a fallback build` and the rest were checked
  with a scan of the pins before the edit and by the full suite after it). Of the 642 console messages of the file, 130 talk about the
  build: 61 already named the EXE or a tool, 36 are about something else and are listed (34 exempt entries; with an empty list the rule
  flags 69) and 33 were reworded, so the file now holds 94 named and 36 exempt. The 33 messages: the disk-space, pipreqs and fail-fast notes
  that said "building your app" or "rebuild" now say EXE; the optimized-build offer says it is a second standalone EXE built with Nuitka
  that replaces the current one only if it builds and runs (one echo line added), its decline, accept and the `PVW_BUILDER=both` notice
  say the optimized EXE, and its five failure warnings end with "Your current EXE is unchanged."; the three `[REPAIR]` notes say "The
  standalone EXE is rebuilt" or "was rebuilt"; the pyexpat, bundling, build-options and native-DLL notes, the repair-loop decline and the
  TIMED OUT status name the EXE; the fallback texts name the standalone EXE and Nuitka ("No fallback EXE was built."); the three post-flight
  DLL notes say "packaging your app as a standalone EXE" (re-wrapped, no test pins them). One fixture of `tests/test_choice_cancel.py`
  (`DECLINED_LOG["repair"]`) mirrors the repair-loop decline and was updated with it.
- **The first Windows run, read before the fix (red on purpose), run `43740185058`, contract-uv.** `self.sysbuild.accept` passed on its first
  run: the private interpreter was the system Python (a venv of the runner's python 3.12.10), PyInstaller was installed into it, the EXE
  `_selftest_sysbuild_accept.exe` was built and checked, the status was `degraded_env` with exit code 0, and the whole scenario took 18
  seconds. `self.sysbuild.wording` was red for exactly two real lines of that console, `[INFO] warnfix: some modules could not be
  automatically bundled (full list in ~warnfile.txt / ~setup.log); ...` and `[INFO] Optimized build: declined.` (judge: 127 lines, 48
  timestamped, 9 about the build, 5 naming the EXE, 2 exempt, 2 violations). The other seven lanes were red only for `self.pytest.unit`
  (the ratchet, which named the 33 messages) and the post-harness rows were green everywhere. The same capture judged locally gives the
  same counts, and judged after the rewording gives 7 naming the EXE and 0 violations, which is where the floors (30, 6, 4, 1: about two
  thirds of what the run showed) come from. `tests/test_exe_wording.py` keeps the two real lines, as that run printed them with CRLF line
  ends, as a case of its own.
- **How it is kept honest.** `tests/test_exe_wording.py` runs the tool on synthetic batch files, a clean one and a mutation for each rule,
  and on the real files (the list cap, every category says why in a sentence, the real file is clean, a message added to it is caught, the
  same text as a hidden diagnostic is not). `tests/test_sysbuild_accept.py` pins the script (literal row ids and tags, its launch settings,
  the floors, its own `exit 1` / `exit 0`), the batch side (each accepted-path text is a live `call :log` or echo line, the declined-path
  lines it forbids still exist, both consent gates test the answer before the CI marker, the ready line and the EXE under it), the
  workflow step and the registry, and runs the judging functions through real `pwsh` in strict mode on synthetic consoles with one red case
  for each comparison, bridged to the real `tools/exe_wording.py`. The two `gap:` entries are gone from `UNTRACED_SHALLS`.
- **The accept row was not hermetic (found in run `44708489835`, PR #537 review round 3).** The bootstrapper puts
  `%PUBLIC%\Documents\Miniconda3` and its `condabin`, `Scripts` and `Library\bin` first on `PATH` whether or not it exists, and the system
  tier takes the first python that `where python` finds. When the uv acquisition had failed in an earlier scenario of the job (`~envsmoke`) and
  the bootstrapper had installed Miniconda into the runner's shared `C:\Users\Public`, that Miniconda was taken for the system Python and
  `self.sysbuild.accept` was red for that alone (the interpreter line named `C:\Users\Public\Documents\Miniconda3\python.exe`; the product,
  the build and the EXE were fine). The script now gives the bootstrapper a `PUBLIC` of its own (`~selftest_sysbuild_accept_public`, an
  empty folder made fresh before the run), records the value the bootstrapper saw (`~accept_public.txt`) and `Get-IsolationProblems`
  requires it to be that folder. Two commits, the first red on purpose: the record and the judge without the `set` line (`66891f9`, run
  `44799268601`: the launch file recorded the runner's own Public folder and not the run's folder, and the interpreter line did not name
  the private venv), then the `set` line and the folder. `tests/test_sysbuild_accept.py` pins the naming, the order and the judge, with one
  red case for each comparison. The other cause of the same run's reds, uv missing after a full download on the new runner image, is Item
  127 (lane 3, PR #536).
- **Stated limits (also in the script's header and the registry entry).** The interpreter is a venv of the runner's python, so the row does
  not verify what is specific to a python.org installation: its folder layout, its registry entries and the `py` launcher. It does show
  that the bootstrapper takes the first interpreter on `PATH` as the system Python, builds with it and runs the EXE. The messages of a
  failing build (the Nuitka fallback, the repair loops) are held to
  the rule by the static ratchet and by the rows that reach them, not by this run. Only the timestamped lines of the real run are judged at
  run time; the `echo` text of the same messages is held by the static ratchet. Nothing of the script ran under cmd.exe before the first
  Windows run above.
- **For the README owner (lane 3 owns README.md; the proposed wording is in the PR body).** In the Tests note of REQ-007 name
  `self.sysbuild.accept` (REQ-007.17) and `self.sysbuild.wording` (REQ-007.20) with `tests/test_exe_wording.py`, and replace the "Not
  checked" bullet by one that says no row builds an EXE under the embedded Python, that the accepted system-Python build runs under a
  virtual environment that stands in for the system Python (its layout is not the python.org one), that REQ-007.12 is checked by the unit
  test of the double gate, and that REQ-007.20 is held for every message by a static test and for one real accepted run by the row. The
  log contract of that section quotes `[INFO] Pre-build collect-submodules:--collect-submodules=<package>` as a prefix, which still holds;
  the line now continues with ` -- PyInstaller options for the standalone EXE`.
- **Left.** Items 124 and later: the unit-only shalls REQ-018.6, .13, .19 and .30 and REQ-008.5, .6 and .12 as rows, REQ-016.8 (read from
  code: every CI lane carries the CI marker, so no row reaches a `pause`), REQ-007.12 and REQ-002.15 stay `unit:` or `inspection:` entries.
  `:offer_optimized_build`'s verification line and `tools/exe_smokerun.ps1` still stop the process they started and not the program below
  it (Item 110 in CLAUDE.md); a wording row does not touch that.
- **Evidence.** The reading of the rows on the fix run is in the squash commit message. `self.sysbuild.accept` and `self.sysbuild.wording`
  join `tests/expected_rows/` once they have appeared in two green runs (lane 1 owns it).

### Item 124 (shipped 2026-11-21; REQ-018.6, .13, .19 and .30 and REQ-008.5, .6 and .12 as rows, the unit-only shalls the Item 123 entry listed as left)

- **The problem.** Seven shalls were proved only by tests that run a helper alone, cut a block out of `run_setup.bat` or read its text, and by no row
  that runs the bootstrapper the way a person does and reads what the user sees (the seven `unit:` and `inspection:` entries of
  `tests/test_req_shall_trace.py`). REQ-018.6 (the verification run is force-stopped only when it has printed nothing 30 seconds after it
  started; any output, a prompt that waits for input included, keeps it going): `tests/test_exe_smokerun.py` shows both halves on the smoke
  runner alone with the wait cut to a fraction of a second by a test-only override, and nothing ran the wait production uses (30000 ms; the
  batch file never sets the override) on an EXE the bootstrapper built. REQ-018.13 (a standard library module and a module next to the script
  are not reported as missing, and the cached-EXE fast path skips the check): `tests/test_runtime_module_scan.py` ran the helper on synthetic
  text. REQ-008.5 and .6 (the NI-VISA scan skips `~` files and `~` and dot folders, reads every subfolder, and does not take `pyvista` or
  `vision` for `visa`): `tests/test_detect_visa.py` ran `tools/detect_visa.py` on folders. REQ-008.12 (the question waits at most 30 seconds)
  was an `inspection:` entry because `self.nivisa.subfolder.timeout` shortens the wait to 2 seconds, although `self.nivisa.signals.control`
  already reads the `choice /T 30 /D N` line of the real block and was tagged for REQ-008.14 only. REQ-018.19 (a yes under REQ-018.14 rebuilds
  the EXE with `--hidden-import` and `--collect-submodules` for each installed module): `self.runtime.install.accept` installs a package whose
  check run is clean with the first flag alone, so a rebuild that dropped the second flag would have passed it. REQ-018.30 (the window question
  says the check stops the program after 30 seconds): the `self.lastchance.window_*` rows matched only `Did it open and work`, and the
  wording was a static pin.
- **What shipped (test only, no product text changed; Windows rows first run green or red for a real defect, see Evidence).**
  - *REQ-018.6, `tests/selfapps_launch_cap.ps1`, rows `self.launch.cap.silent` and `self.launch.cap.output` (contract-uv, gating from the
    first run).* Two default bootstraps of one-file programs with the production 30 second wait, each in its own folder. A PyInstaller onefile
    EXE is two processes and the runner's `Kill()` ends the bootloader only (Item 110), so the length of the bootstrap says nothing about when
    the stop happened. The script therefore takes the process id from the runner's own `[INFO] Process ID <n>.` line, opens that process as
    soon as the line appears and reads the stop from the process's own start and end time (a polled fallback when the times cannot be read;
    the row says which source it used, `lifetimeSource`). `silent`: a program that prints nothing for 75 seconds must have written its first
    ledger line from the frozen EXE, and the process must have lived 28 to 45 seconds, with `Entry smoke exit=-1` and the TIMED OUT status
    line on the console. `output`: a program that prints `Launch cap name? ` through `input()` and waits; the script writes the answer to the
    bootstrap's standard input 46 seconds after the program's first ledger line, so the program has waited past the cap by its own clock;
    the prompt must have reached the console within 30 seconds, the EXE must have lived at least 44 seconds, and the console must say
    `Entry smoke exit=0` and `Run Status: SUCCESS` with no TIMED OUT line. Whether the program below the bootloader ends after the stop is
    recorded (`programSurvivedStop`) and not judged, because no shall names it (Item 110 is the work that would).
  - *REQ-018.13, two rows in `tests/selfapps_runtime_modnotfound.ps1` (real lane).* `self.runtime.scan.skipped` bootstraps one program that
    prints tracebacks to stderr for three names and exits 0: a package nobody installed (`xlsxwriter`), a standard library module Windows does
    not have (`fcntl`) and a module file next to the script (`rtmsibling.py`, which the frozen EXE cannot import because the folder is not on its
    path); every name is joined at run time. Passing needs a `ModuleNotFoundError: No module named` line for each of the three names in
    `~run.err.txt` (the premise), the console `[WARN]` line for `xlsxwriter` exactly once and for nothing else, the closing reminder to list
    only `xlsxwriter`, and the `self.runtime.module_missing` rows to name only it; naming `xlsxwriter` is also what proves the scan ran.
    **The first run (run `45973055196`, head `9df9b27`) had this row red for its own premise, not for the product**: the uv lane builds with
    Python 3.15, and the frozen EXE printed `ModuleNotFoundError: Standard library module 'fcntl' was not found` for the standard library
    module, not `No module named 'fcntl'` (the package and the sibling module kept the classic sentence, with `Site initialization is
    disabled, ...` appended). The scan reads only the classic sentence and rightly skips the new one
    (pip advice for a standard library module would be wrong), so the console named `xlsxwriter` alone, which is the right outcome, and the
    precondition judged the run as no longer showing the symptom. The fixture now imports each name for real and also raises the classic
    sentence for the standard library name by hand (`raise ModuleNotFoundError("No module named '" + stdlib + "'")`, caught and printed with
    `traceback.print_exc()`), so the stderr holds the text the scan has a rule for on every interpreter, and the row keeps proving that the
    rule skips it. The judge's precondition message and `tests/test_scan_skip_rows.py` say the same; the unit tests build the stderr of
    Python 3.15 for the real program (`stderr_python315`, `stderr_of_fixture_python315`) and show that without the hand-raised sentence the
    standard library half of the row would pass vacuously (`test_the_hand_raised_classic_sentence_is_what_gives_the_standard_library_rule_something_to_skip`). `self.runtime.scan.fastpath`
    bootstraps the same folder again with `HP_TEST_FORCE_INTERACTIVE_PROBE=1`, which makes the cached-EXE fast path launch the EXE through
    the probe, so the program's traceback reaches the console live (the plain fast path redirects it to files); the premise is exactly one
    `Launching your program now via the cached standalone EXE` line, no rebuild and the `xlsxwriter` traceback on the console after it, and
    then no `[WARN]` that names a module, no reminder and no row (no interpreter exists yet on that path).
  - *REQ-008.5 and .6, two rows in `tests/selfapps_pyvisa_subfolder.ps1` (real and conda-full lanes).* `self.nivisa.scan.skips` and
    `self.nivisa.scan.lookalike` bootstrap real folders with `HP_SKIP_NIVISA=1` (the run stops at `[VISA] skipped (disabled)` before any
    install step, so a wrong scan can never start a driver install) and with the program not started. `skips`: one `import visa` three folders
    down is the only match; one `import pyvisa` or `import visa` in each of `~scratch.py`, `~old\tool.py` and `.hidden\tool.py` is not, the
    setup log names the deep file and no other (the scanner prints a `~` as an underscore, so a taken `~scratch.py` reads `_scratch.py`),
    every fixture file is still in the folder afterwards, and the console shows `Detected pyvisa/visa import only in a subfolder` once.
    `lookalike`: `import pyvista`, `import vision`, `import pyviscoelastic` and `from pyvista import Plotter`, one file next to
    `run_setup.bat` and one in a subfolder, are not matches (`No pyvisa/visa imports detected.` once, `[VISA] skipped (not_required)` once, no
    file named); it also needs the deep file of the first row to have been found, so a scan that never ran cannot pass it.
  - *REQ-008.12, no new row.* `self.nivisa.signals.control` now carries the tag `REQ-008.12, REQ-008.14`: with no signal the real block reads
    the console exactly once with `/T 30 /D N` and honors the stub's yes.
  - *REQ-018.30, `Get-WindowQuestionProblems` in `tests/selfapps_lastchance.ps1`, judged in `self.lastchance.window_yes`.* The console must hold
    the three lines of the question each exactly once and in order: `*** Your program printed nothing, so the check stopped it after about 30
    seconds. ***`, `*** A program with a window prints nothing in this console, so that alone does not mean it failed. ***` and `*** Did it
    open and work? [y/N] ***`. A reworded statement turns the row red, so the shall and the wording are looked at together;
    `tests/test_window_confirm.py` compares the three lines with the echo lines of `:lc_window` and runs the judge on synthetic consoles. The
    stop itself is measured by `self.launch.cap.silent`, which runs with the default wait and no override.
  - *REQ-018.19, `self.runtime.install.submodules` in `tests/selfapps_runtime_install.ps1` (real lane).* A program that loads `pytz` and
    `pytz.reference` by names it joins at run time (so neither a static scan nor an earlier build sees either), answered yes. The runtime scan
    reports only a top-level name that is not installed, so a submodule missing from the rebuilt EXE of an installed package is invisible to it
    and the install row says `verified` either way; the check run is the only evidence. The row requires the first run's report of `pytz`, the
    install and rebuild lines, the package in the program's own environment, the install row `verified` with status `ok`, and a check run
    that prints `loaded pytz`, `loaded pytz.reference` and `submodule app done` with no `No module named` on its error output. The second half
    is a control: the script builds the same program once by hand with `--hidden-import=pytz` alone (the first half of what `:rti_rebuild`
    passes) into `~control\`, and that EXE must load `pytz`, must NOT load `pytz.reference` and must report it missing. So the row can fail
    only when `--collect-submodules` is dropped, and if a later PyInstaller starts bringing the submodule with the first flag alone, the
    control row goes red with the sentence that says so and the fixture needs another package: the scenario proves its own premise instead of
    passing vacuously. (Measured locally against PyInstaller 6.22.3 and pyinstaller-hooks-contrib 2026.10: the control lacks the submodule, a
    build with `--collect-submodules=pytz` has it.)
- **How it is kept honest.** Each script keeps its judging in functions that take plain values and return a list of problems (`Get-SilentCapProblems`,
  `Get-OutputCapProblems`, `Get-LaunchCapLogFacts`, `Get-LaunchCapLedgerFacts`, `Get-LaunchCapProcessId`, `Get-ScanSkipProblems`,
  `Get-FastPathScanProblems`, `Get-ScanSkipsProblems`, `Get-ScanLookalikeProblems`, `Get-VisaFoundFiles`, `Get-VisaLineCount`,
  `Get-SubmoduleProblems`, `Get-WindowQuestionProblems`), and the new unit tests run them through real `pwsh` in strict mode on synthetic runs
  with one red case for each comparison and the consoles built from the real `call :log` and echo lines of the batch file:
  `tests/test_launch_cap.py` (100 tests: the judges, the two programs run on a POSIX host, the step and its uploads, literal row ids and tags),
  `tests/test_scan_skip_rows.py` (48), `tests/test_visa_scan.py` (45 tests and 83 subtests: it builds the two fixture folders from the
  script's own text, runs the real `tools/detect_visa.py` on them, and runs it with one rule broken at a time, which a judge must report
  with the file named), `tests/test_submodule_row.py` (46), plus additions to `tests/test_window_confirm.py`, `tests/test_visa_signals.py` and
  `tests/test_runtime_module_scan.py`. The seven `unit:` and `inspection:` entries are gone from `UNTRACED_SHALLS`; what stays there is REQ-002.15,
  REQ-007.12 and REQ-016.8.
- **Stated limits (also in the scripts' headers and the registry entries).** `self.launch.cap.*` measure the runner's stop of the EXE the bootstrapper
  started; the program below a onefile bootloader may outlive the stop and the rows record that without judging it. The NI-VISA scan rows run
  with the install switched off, so they prove what the scan finds and not what the install does with it (the `accepted`, `declined` and
  `topfolder` rows already do that). `self.runtime.scan.fastpath` forces the interactive probe, which is how a person's double-click reaches
  the cached EXE with a console; the redirected fast path of CI shows nothing of the program's stderr. The submodule control depends on the
  PyInstaller release (above).
- **For the README owner (lane 3 owns README.md; the proposed wording is in the PR body).** The Tests note of REQ-008 can name
  `self.nivisa.scan.skips` and `self.nivisa.scan.lookalike` next to `tests/test_detect_visa.py` for REQ-008.5 and REQ-008.6, and
  `self.nivisa.signals.control` for REQ-008.12. The REQ-018 notes can name `self.launch.cap.silent` and `.output` (REQ-018.6),
  `self.runtime.scan.skipped` and `.fastpath` (REQ-018.13), `self.runtime.install.submodules` (REQ-018.19) and the exact question text
  judged in `self.lastchance.window_yes` (REQ-018.30).
- **Left.** REQ-007.12 stays a `unit:` entry (the double gate on the curated packages is shown by `tests/test_collect_submodules.py`, not by
  looking into a built EXE), REQ-016.8 stays `inspection:` (every CI lane carries the CI marker, so no row reaches a `pause`) and REQ-002.15
  stays `unit:` (the picker's wait is shortened to 2 seconds in the rows that run it). Item 110 (the smoke runner and the optimized build's
  verification line stop the process they started and not the program below it) is the work that would turn the `programSurvivedStop` that
  `self.launch.cap.silent` records into a judged value, and it needs a README shall to name first.
- **Evidence.** Filled in after the first Windows run. The new row ids (`self.launch.cap.silent`, `self.launch.cap.output`,
  `self.runtime.scan.skipped`, `self.runtime.scan.fastpath`, `self.nivisa.scan.skips`, `self.nivisa.scan.lookalike`,
  `self.runtime.install.submodules`) join `tests/expected_rows/` after two green runs (lane 1 owns it).

### Item 80 (closed 2026-10-24, PR #510; filed 2026-10-10 from reading PR #476's CI run)

- **The problem.** On 2026-10-09 uv's newest managed CPython became 3.15.0 and Nuitka 4.2.2 answered `FATAL: The Python
  version '3.15' is not supported by Nuitka '4.2.2'`; the `uv` lane's `self.exe.build.tiera`, `self.exe.tiera.hidden_skip`
  and two `self.optbuild.offer` scenarios went red. Not a regression of any PR.
- **The cause went away by itself.** Nuitka 4.3 accepted 3.15 within a day. Run `40118071438` (uv lane) shows Python 3.15.1
  with Nuitka 4.3.1 printing only `The Python version '3.15' is only experimentally supported by Nuitka '4.3.1'`, and the
  three rows pass (read from the artifacts, zero red rows on all eight lanes). That settled the "confirm the Nuitka version
  in a uv-lane setup log" step the 2026-10-11 note asked for.
- **What was still wrong, and is fixed.** When Nuitka does refuse the Python, the user saw "Fallback build did not complete
  successfully." and then a hint to install Visual Studio Build Tools, which cannot help. Both Nuitka command lines
  (`:try_nuitka_tier_a`, `:offer_optimized_build`) now take a mark of the matching lines in `~setup.log` right before the
  command and a check after a failure; if Nuitka's own "is not supported by Nuitka" line appeared in between, the run says
  the fallback build system does not support this Python version yet and the Visual Studio hint is left out. Any other
  failure keeps the hint. Detail: `docs/agent-interconnect.md`'s "Nuitka's unsupported Python answer" section.
- **Decided: no version table, and Nuitka is still attempted.** The item's first wording asked for Nuitka to be skipped
  without trying. That needs the batch to know which Pythons each Nuitka release supports, a list that goes stale exactly the
  way this problem did (4.2.2 refused 3.15, 4.3 accepted it); Nuitka answers in about a second and its answer is the source
  of truth. The other fix shape (a separate uv-managed 3.14 just for Nuitka) stays rejected: two interpreters cut against
  the two-layer rule in `docs/agent-lessons-learned.md`.
- **Red first.** Run `40129527496` (head `28cf021`, tests only): on the `real` lane `nuitka_unsupported` was red with
  `stubRan: true`, `installFailed: false`, `vsHint: true`, `honestLine: false`, and `both_unsupported` red the same way with
  `optFailed: true` (the original EXE untouched, status ok), while the negative control `nuitka_failother` passed (as it
  should before the fix) and every other row of the lane, including all earlier `self.builder.override` scenarios, was
  green. The fix was pushed under the early-push rule once those two rows were read red for that reason.
- **Tests.** Rows `self.builder.override` scenarios `nuitka_unsupported`, `nuitka_failother` and `both_unsupported`
  (`tests/selfapps_pvw_builder.ps1`; `real` and `conda-full`, gating from the first run: a stub `nuitka.py` stands in for
  the package, nothing is compiled); unit tests `tests/test_nuitka_unsupported_hint.py`. `batch-check.yml` was held for
  another lane's change when these were added, so the scenarios first ran as child runs of the `nuitka_forcefail` step;
  once the aggregate gate (#509) had merged, each got its own gating step (real and conda-full, logs in the `test-logs`
  artifact), the chain was deleted from the script, and the unit tests pin the steps.

### Item 90 (closed 2026-10-31; `codeql-action` PR #508, the other five and the Dependabot fix PR #513; filed 2026-10-24 from the October maintenance scan)

- **The problem.** `.github/dependabot.yml` (`github-actions`, weekly, added 2026-08-17) never opened a pull request, while
  six of the nine pinned actions had fallen one to two majors behind (`docs/open-questions.md` Q5 asked why; the cause is
  under "Dependabot" below). The run page carried "Node.js 20 is deprecated ... forced to run on Node.js 24" against
  `download-artifact@v6`.
- **What shipped.** One commit per action, every use of that action changed, to the latest major of 2026-10-30:
  `codeql-action` v3 to v4 (PR #508), `download-artifact` v6 to v7 to v8, `github-script` v8 to v9, `cache` (restore and
  save) v5 to v6, `checkout` v5 to v7, `upload-artifact` v6 to v7. `.github/dependabot.yml`'s comment no longer lists
  versions. The release notes of each new major were read first (WebFetch of the releases page); what mattered here:
  `github-script` v9 removes `require('@actions/github')` and injects `getOctokit`, and no script here requires that module
  or declares `getOctokit` (only `require('fs')`); `checkout` v7 blocks a fork PR checkout under `pull_request_target` and
  `workflow_run`, which no workflow uses, and the model quick-fix job's plain `git push` is reached only when the iterate
  gate has failures; `cache` v6 and `upload-artifact` v7 are ESM (`upload-artifact` v7 adds an `archive` input, default
  unchanged); `download-artifact` v7 is the first to run on Node.js 24 by default, and v8 fails the step on a digest mismatch
  by default (v7 only warned) and does not unzip a download that is not a zip. Every download here is a zip written by
  `upload-artifact`, by name or by `pattern:` without `merge-multiple`, so each artifact still lands in its own folder.
- **Why it was bundled.** The plan was two pull requests (the four lower-risk bumps first, then the artifact pair). The first
  run of PR #513 (`41074512594`, head `1f9df96`) read clean for the pins and red for an unrelated reason, and re-running failed
  jobs is not allowed on this workflow (see `docs/agent-lessons-learned.md`), so the second half was pushed to the same
  branch as the fresh commit instead of waiting for a second pull request.
- **First run, read.** No job carried the Node.js 20 notice (only the known `INPUT_PATH` length warning, now 56337 against
  32766, and the benign fixture annotations); `selftest-gate` downloaded all eight verdict artifacts with the digest logged
  and checked; every lane had the row count of the previous full run (real 259, conda-full 168, uv 138, cache 103,
  justme-test 93, contract-uv 93, uv-dl-fallback 90, contract-uv-fail 89); the only red rows were the nine `reqspec.*` rows
  of `justme-test`, because conda-forge answered `502 Bad Gateway` to its single `conda install --dry-run`.
- **Second run, read.** Run `41113603827` (head `a48d50a`, after one merge of main): 13 of 13 jobs green; every
  lane had the row ids and counts of the main run on the same base (`41112568792`: real 261, conda-full 168, uv 138,
  cache 103, justme-test 93, contract-uv 93, uv-dl-fallback 90, contract-uv-fail 89, no red row); 53 artifacts with the
  names of that run and sizes within 1%; `selftest-gate` and `publish_diag` logged the `download-artifact@v8` digest
  checks. "Model quick-fix (inline)" skipped its download (no gate failure), so the pattern download that shows the
  `v8` configuration in use is `publish_diag`'s. `workflow-lint.yml` and `batch-paren-hazard-probe.yml` run only by hand
  (`workflow_dispatch`): dispatching both on the branch gave a green lint and a red probe, which is by design (the probe
  confirms the same-line paren hazard), and a red check on the head that is no finding.
- **Dependabot (found and fixed in the same pull request).** The head of that run carried a failed check run named
  `.github/dependabot.yml` (app `dependabot`): `The property '#/updates/0/' contains additional
  properties ["open-pull-request-limit"] outside of the schema when none are allowed`. The file had said
  `open-pull-request-limit: 5` since 2026-08-17; the option is `open-pull-requests-limit`. Dependabot rejects a file
  with one unknown option (its documentation is silent on invalid options; the check run's text and ten weeks without a
  pull request are the evidence) and shows the error only on a pull request that touches the file, so it never ran,
  which is what `docs/open-questions.md` Q5 asked about. Fix: the spelling, plus `labels: ["no-automerge"]`, because
  `pr-automerge.yml` arms auto-merge for any same-repo pull request without it and a Dependabot-triggered run (no
  repository secrets) reaches its `GITHUB_TOKEN` step; whether such pull requests should merge themselves was the new
  Q6 (answered 2026-10-31: keep the label for the first few, then let them merge on green; CLAUDE.md's GitHub Actions
  entry). Test first: `tests/test_dependabot_config.py` (text based, option names from Dependabot's options reference,
  synthetic cases for each rule) was pushed alone (`a803e5d`), and run `41149101367` read it red on the four lanes
  that finish first (contract-uv, contract-uv-fail, uv-dl-fallback, justme-test): `self.pytest.unit` failed on
  `RealFile::test_dependabot_can_read_the_config` alone (1181 passed, 3 skipped), its message naming line 18 and the
  mistyped option, and no other row of those lanes was red (93, 89, 90 and 93 rows, the counts of the main run). The
  fix went up under the early-push rule, which cancelled that run. Dependabot's check run on the fixed head
  (`863409f`) read "Dependabot config file validation" / "All changes look good" (success, a second after the push),
  where it had failed on `a48d50a`. Not proven until Dependabot opens a first pull request, which waits for an
  action to release a major newer than its pin; CLAUDE.md's GitHub Actions entry keeps that as a watch item.
- **Not done on purpose.** `configure-pages@v6`, `upload-pages-artifact@v5` and `deploy-pages@v5` were current on
  2026-10-24 and were not re-read.

### Item 35 aggregate gate history (moved from CLAUDE.md 2026-10-24 when the gate became real; Item 35 itself stays open)

  **Aggregate-check mechanism: implemented and now the primary path for closing the required-
  checks maintenance treadmill (most lanes drifted non-gating simply because they were added AFTER
  the original required-checks list was set and never retrofitted in, not by deliberate policy).**
  `selftest-gate` ("Aggregate self-test verdicts") already downloads and aggregates every one of
  the 8 matrix lanes' `lane_verdict.json` files unconditionally via `tools/aggregate_selftest_
  verdicts.ps1`, comparing the SET of expected lane IDs against the SET of observed ones -- a
  missing, unexpected, or duplicate lane counts as `has_failures=true` on its own, independent of
  the overall job's own `success`/`failure` result (this fail-closed precondition was itself a
  real fix: the original mechanism only caught a TOTAL absence of verdict files, missing a single
  lane's silently-missing upload as long as the rest landed). Confirmed via
  `tests/test_aggregate_selftest_verdicts.ps1`'s fixtures (8 scenarios covering missing/
  unexpected/duplicate lanes, malformed JSON, and a missing `has_failures` field, none of which
  depend on a real Windows host) and several consecutive green real `real`-lane runs.

  **Actual gating step implemented 2026-08-30 (maintainer added the matching branch-protection
  required check the same day): a new "Enforce aggregate self-test verdict" step `exit 1`s when
  `steps.aggregate.outputs.has_failures == 'true'`**, mirroring the identical, already-proven
  "Enforce NDJSON failures for gated lanes" per-lane pattern. Re-verified first that
  `contract-uv`/`contract-uv-fail`/`uv-dl-fallback`'s own simulated-failure scenarios report a
  clean (non-`has_failures`) verdict on every real run observed to date, so gating on the
  aggregate does not turn them into permanent false blockers. Added ALONGSIDE the existing
  per-lane `real`/`conda-full` required checks, not replacing them -- collapsing to one aggregate
  check would lose today's per-lane visibility in the PR checks UI, and a bug in `selftest-gate`
  itself would otherwise remove the only signal. Consolidate down to just the aggregate check
  later, once its own reliability is separately proven across more runs.

  **Reverted to advisory (`continue-on-error: true`) the same day, on PR #471, after its own
  first two real activations both hard-failed on a genuine, reproducible, pre-existing condition
  unrelated to that PR's diff.** The pre-gating re-verification above checked only that the three
  simulated-failure lanes (`contract-uv`/`contract-uv-fail`/`uv-dl-fallback`) don't false-positive
  -- it never checked whether `cache`/`uv` had a CURRENTLY-real failure of their own, which they
  did: two separate runs, hours apart, produced byte-identical failing rows --
  `self.exe.smokerun` (`cache`, `exitCode:1`) and `self.cascade.exec` +
  `self.exe.warnfix.venv_repair` (`uv` -- cascade falls through to embed instead of stopping at
  conda; the warnfix repair-install precondition never fires). Identical detail payloads twice
  rules out flake. Neither PR touched `run_setup.bat`/any selfapps script, so this predates PR
  #471 and is a genuine, currently-open regression in the bootstrapper or its test scripts, not a
  CI-mechanism bug -- but since this gate is what first turned an already-non-gating lane's
  failure into a repo-wide merge blocker, leaving it hard-failing would have blocked every PR
  until someone separately root-causes and fixes it. `continue-on-error: true` keeps the step's
  own red result visible in the PR checks UI without failing the job. **Re-remove
  `continue-on-error` only after both root causes below are fixed and the mechanism has re-soaked
  per the process discipline already stated below** (it was not, in fact, fully met before this
  first gating attempt -- the sample only covered the 3 simulated-failure lanes, not all 8).

  **New, still-open sub-item spun out of this finding**: root-cause and fix (a) `self.cascade.exec`
  (`uv` lane) -- why the provider cascade currently falls through conda to embed
  (`condaToEmbed:1`) instead of stopping at conda, and (b) `self.exe.warnfix.venv_repair` (`uv`
  lane) -- why the forced-missing-xlrd precondition no longer triggers warnfix's repair-install
  path (`installedXlrd:false`) under venv mode. Both reproduced identically on 2026-08-30 across
  two separate `uv`-lane runs (workflow runs `33288809538` and `33293648911`); start there rather
  than re-deriving reproduction steps from scratch. **Update 2026-10-09 (CI logs, run
  `37733140007`)**: (b) is explained. `:venv_canary_ok` and the embed success path both reset
  `HP_SKIP_PIPREQS` to empty, so the test's `HP_SKIP_PIPREQS=1` is discarded, pipreqs runs and
  finds `xlrd`, and `requirements.txt` installs it up front (`~setup.log`: `Collecting xlrd~=2.0.2
  (from -r requirements.txt (line 1))`); warnfix never has anything to repair. The test's
  precondition is stale, not warnfix's venv branch, so the fix is test-side. (a) is NOT explained
  by this and stays open. **Update 2026-10-11 (run `38157663037`, PR #490; both reds share one cause,
  fixed on the follow-up PR)**: with the precondition fixed, `venv_repair` showed `warnInstallFired:true`,
  `attemptedXlrd:false`, `systemSkipWarn:false`, `preconditionOk:true`, and `cascade.exec` showed
  `repairMarkers:3`, `installAttempts:2`, `repairWithoutAttempt:1`. The warnfix repair dispatch in
  `run_setup.bat` had a second `if` nested in the else-if chain (`else if conda if defined CONDA_BAT (`),
  so cmd bound every later `else` to the inner `if defined` and the venv, embed and system branches never
  ran outside conda mode: no install, no failure flag, no cascade candidate, the chain stopped at embed.
  The conda test is now decided once into `HP_REPAIR_CONDA` before the chain. **Fixed by PR #491; green read
  2026-10-16**: run `38179263133` (head `4651e86`, all eight lanes read from the artifacts by run id) has
  zero failing rows on every lane and exactly three rows changed against the red run `38157663037`, each from
  red to green (`uv` `self.exe.warnfix.venv_repair` and `self.cascade.exec`, `cache` `self.exe.smokerun`).
  That run is the first complete green matrix of the re-soak; remove `continue-on-error` from the aggregate
  gate only after several consecutive complete green matrices, per the discipline below.

  **The `cache` lane's `self.exe.smokerun` red is explained (2026-10-11, run `38157663037`) and is a test
  artifact, not a product failure.** `selfapps_layered_e2e.ps1` (cache lane only) points its sub-bootstrap
  at the shared `HP_NDJSON` (Item 37). The uv tier of that chain builds an EXE that cannot import `pygrib`,
  so its verification run exits 1 by design and `:smokerun_ndjson` emits `self.exe.smokerun` `pass:false`
  before the cascade moves to conda; the conda tier's own `self.exe.smokerun` (`exitCode:0`) follows. The
  cache NDJSON shows exactly that order: uv `env.mode`, `pass:false`/`exitCode:1`, conda `env.mode`, DLL
  rows, `pass:true`/`exitCode:0`. It was the only red row on the lane for weeks. The test now gives the
  sub-bootstrap a private stream and forwards every row except an earlier `self.exe.smokerun` that matches
  the expected uv-tier failure on every point: `pass:false` with `exitCode:1`, the log shows the cascade
  left uv, and the setup log before the uv to conda hop holds `[HINT][HIDDEN_IMPORT] Hidden import likely
  missing: pygrib` (the bootstrapper's own read of the EXE's output, so the reason is checked, not just
  the code). Anything else stays in the stream and stays red, the last verification row is always
  forwarded, and `self.layered_e2e.chain` now also requires exactly one dropped row plus a passing last
  row (`smokeSequencePass`), so an unexpected uv-tier failure or a missing conda-tier pass fails the chain.
  The exit codes are kept as `smokerunExits`/`smokerunDropped` on that row.

### Item 35 (closed 2026-12-24; every written row gates and is required to be written)

A CodeRabbit review of PR #600 found one gap after the first write-up: a `pass:false` row in the post-harness file of a
lane with `continue-on-error` left the aggregate check green. The post stage of `tools/check_expected_rows.py` fails on
it now.

Checked against run 51510225433 (all eight lanes, 678 row ids): the aggregate check fails on any `pass:false` row, the
expected-row lists require the rows to be written, and the only rows no list names yet were the three PR #587 adds.
The one row that skips in every lane is `conda.url` (opt-in). The two rows the entry below calls inert both fire now:
`self.exe.smokerun` is listed in `tests/expected_rows/cache.txt`, and `self.lastchance.rerun` asserts a
`self.failfast.probe` row. The real pause and `set /p` reads are exercised by `self.stoppause.*`, `self.entry.picker.wait`
and `self.typedkeys.*`. Not done and not needed: a required status check per lane (a branch-protection setting).
The rule that the Pages publish is never blocked stays in `docs/agent-interconnect.md`. The entry as it last stood:

- **Item 35: systematically promote non-gating CI lanes/checks and inert NDJSON rows to real
  gating status -- EXTREME CAUTION, one lane/row per slice, diagnostics-site publish must never
  be blocked.** Goal: for every lane/row that is genuinely real (not a placeholder) and
  demonstrably non-flaky, make it capable of turning CI red for real, so "CI is green" stops being
  a partial truth for any lane or row this repo ships.

  **Known inventory to work through (re-derive against current state at slice time)**: non-gating
  lanes at the PER-LANE level -- `cache`, `justme-test`, `uv`, `contract-uv`, `contract-uv-fail`,
  `uv-dl-fallback` (the last three are explicitly load-bearing as non-gating, since they simulate
  failure/contract scenarios that intentionally diverge from a normal run -- re-verify that
  reasoning still holds before excluding them, don't just carry the text forward) still have no
  required-status-check of their OWN -- but since the "Enforce aggregate self-test verdict" gate
  below aggregates all 8 lanes, a real failure in any of them blocks a merge via the aggregate
  check even though the individual lane still shows non-required in the PR checks UI (the step is
  real since 2026-10-24, see "Aggregate gate" below). "Non-gating" in this item means "has no
  required check of its own", not "cannot block a merge." `ndjson-registry-check` (the doc/code sync
  job; gates since the Item 35 registry slice, see "Registry check gate" below); inert/never-fired NDJSON rows with zero real-CI observation confirmed via
  `docs/agent-ndjson.md` -- `self.failfast.probe`,
  `self.exe.smokerun` (audit for others, these two are only the confirmed set); the real
  interactive `set /p` prompts and `pause`/`HP_INTERACTIVE_RUN`'s natural un-forced state, neither
  ever exercised in any CI configuration at all (lower priority -- already mitigated via forced-
  branch tests, just not the ambient real-user condition).

  **Row added 2026-10-09 (Item 62)**: `self.pep723.writeback.roundtrip` (`selfapps_pep723_writeback.ps1`,
  `uv` lane, real uv writes the header and the next run must read it back) was green on its first
  full run (`37938844739`). It gates through the aggregate check like every other row now.

  **Non-negotiable constraint: the diagnostics-site-publish job must never be blocked or skipped
  by this work.** `publish_diag`'s `if: ${{ always() }}` / `needs: [selftest, selftest-gate,
  model-quick-fix]` guard already covers this -- any change to the job graph as part of this item
  must re-verify that `needs:` list still covers the right jobs and `if: always()` still applies,
  empirically (not just by reading the YAML) the first time `selftest-gate` actually goes red in
  practice.

  **A DIFFERENT, more specific gap in this same guarantee was found and fixed 2026-08-30, prompted
  by a maintainer question about whether Pages publishing was truly guaranteed.** Job-level
  `if: always()` only makes the JOB start regardless of `needs:` outcomes -- it does NOT make every
  STEP inside the job run regardless of an earlier step's failure (GitHub Actions gives every step
  an implicit `if: success()` unless it declares its own condition, which a genuine, not just
  skipped, prior-step failure turns false). Two of `publish_diag`'s own early steps -- "Checkout
  repository" and "Prep site directories" (the step that actually creates the `_site`/`.nojekyll`
  skeleton) -- had no explicit `if:` at all. Had either genuinely failed, everything downstream
  would still have attempted to run (nearly every later step in this job already carries its own
  `if: always()`, and the deploy steps' own `event_name`/`outcome`-gated conditions already bypass
  the default `success()` chaining too), but `_site` itself would never have been created, so
  "Upload Pages artifact" would fail for real (path doesn't exist) rather than the deploy simply
  being skipped or attempted against a thinner site. Fixed by adding `if: always()` to those two
  steps plus three more found lacking it for consistency ("Record iterate artifact status",
  "Fetch batch-check artifacts", "Append job summary" -- lower-stakes, since everything after them
  already had `always()`, but leaving them inconsistent was pointless risk). **Clarifying the
  causal story, since it wasn't quite what was suspected**: the widespread `continue-on-error`/
  `exit 0` patterns scattered across the OTHER jobs in this file (the non-gating matrix lanes, a
  handful of optional sub-steps) are NOT what protects Pages publishing -- `publish_diag`'s own
  `if: always()` at the job level already guarantees it starts regardless of whether `selftest`/
  `selftest-gate`/`model-quick-fix` succeed OR fail, with no dependency on those jobs being lenient
  with themselves. Those other patterns exist for unrelated reasons already documented under this
  repo's own CI lane policy (see "CI Overview" and the "CI lane gating maturity" periodic check).
  One inherent, unfixable-via-YAML platform limit remains: `always()` does not run a job if the
  whole workflow run itself is cancelled or the runner dies outright -- accepted as an unavoidable
  GitHub Actions characteristic, not a gap in this repo's own control.

  **The wider version of this gap is closed (Item 100, 2026-11-06).** Other `publish_diag` steps (`Package iterate logs
  archive`, `Mirror iterate logs into site bundle`, `Normalize iterate artifact layout`, `Publish diagnostics index`, the
  Pages upload) read `steps.prep.outputs.ARTIFACTS`/`DIAG`/`SITE` directly; if "Prep site directories" failed in its mkdirs
  (a full disk, the 19236437263 case) it had written no outputs yet and they resolved to malformed paths (`"${EMPTY}/iterate"`
  became `/iterate`). The step now writes all four outputs BEFORE anything that can fail, so no per-consumer guard is needed;
  `tests/test_publish_diag_prep.py` runs the step through pwsh with a refused folder name and pins the order.

  **"Gating" is a GitHub branch-protection setting, not a YAML edit.** This repo's actual merge
  gate is GitHub's native required-status-checks list on the default branch's protection rule
  (`pr-automerge.yml` delegates entirely to it, no custom required-check logic lives in this repo's
  own workflow code). Removing a job's `continue-on-error: true` is a necessary prerequisite but
  NOT sufficient -- someone with repo-admin access must also add the check's exact name to that
  list. Each slice's real deliverable is prove-readiness-then-flag-for-the-branch-protection-
  change (or make it directly, if the acting agent has that access) -- a YAML edit alone is never
  "done."

  **Aggregate gate: real since 2026-10-24 (criterion C6).** `selftest-gate` ("Aggregate self-test verdicts", a
  required check) aggregates the eight lanes' `lane_verdict.json` files through `tools/aggregate_selftest_verdicts.ps1`,
  fail-closed (a missing, unexpected or duplicate lane is `has_failures` on its own), and its "Enforce aggregate
  self-test verdict" step now `exit 1`s on `has_failures == 'true'` with no `continue-on-error`. So ANY row with
  `pass:false` in ANY lane (`cache`, `uv`, `justme-test`, `contract-uv`, `contract-uv-fail`, `uv-dl-fallback` included)
  turns that check red and holds auto-merge; the Pages publish and the iterate gate still run (`publish_diag` and
  `model-quick-fix` keep `if: always()`). A row that records a finding and not a failure must write `pass:true` plus a
  `details` flag (`self.nuitka.cachesafety` uses `inconclusive`); the per-lane verdict ignores nothing else.
  `tests/test_aggregate_gate.py` pins the step (no `continue-on-error`, its `if`, the lane list equal to the matrix,
  the `always()` jobs). Proof, run `40123300274` (a throwaway red row in `contract-uv-fail`, since removed): the
  aggregate job failed at that step while `model-quick-fix` and the Pages publish still ran and succeeded. All eight
  lanes were red in that run (the guard test fails while the probe is in), so it shows the step fails the job and the
  publish survives it; that a single failing lane is enough is shown by the fixtures in
  `tests/test_aggregate_selftest_verdicts.ps1`.
  **Consequence to know**: upstream drift on a provider-dependent `uv`-lane row (a new Python, uv or Nuitka release;
  Item 80 was five such rows for two days) now holds every PR until the row is fixed or its pass condition is
  corrected; do not skip or relax a row to get green (AGENTS.md). First case seen: `self.ux.connectivity.online` (a live-network row) went red on `uv-dl-fallback` in run `41034407669` when the
  runner had no internet for a moment; the scenario now repeats up to three times, only on the product's own offline line. The history (the 2026-08-30 revert on PR #471, the
  cascade and warnfix reds fixed by PR #491, the `cache` smokerun artifact, the soak evidence) is in
  `docs/agent-closed-backlog.md`, "Item 35 aggregate gate history".

  **Registry check gate (2026-10-30).** `ndjson-registry-check` compares `docs/agent-ndjson.md` with the row ids the
  code emits; its exit code is that static comparison alone (the observed-row list in its report never affects it), so
  it cannot fail from a network or provider problem and needed no further soak. The job lost `continue-on-error`, and
  because its own check is not a required status check (a branch-protection setting, the maintainer's), the same
  comparison also runs as a unit test of the real repository inside `self.pytest.unit`, which the aggregate gate
  already holds a PR on in every lane. `tests/test_aggregate_gate.py` pins both halves. A new or removed row now needs
  its `docs/agent-ndjson.md` line in the same PR, or `self.pytest.unit` and the registry job go red.

  **Expected-row baseline (Item 98, 2026-10-31).** The gate used to see only rows that were written: a row that never
  appeared (a script that crashed before its first row, a step that stopped running; Items 84 and 95) could not be red.
  `tests/expected_rows/<lane>.txt` now lists the ids each lane must write before `run_tests.bat`, and the selftest-gate
  job runs `tools/check_expected_rows.py` over the lane NDJSON it downloads; a missing id, a lane with no results or a
  check that cannot run sets the same `has_failures` the enforce step reads. A PR that removes or renames a row edits its
  list in the same change (`tests/test_expected_rows.py` says which). Cache-lane infrastructure skips waive only that
  lane's list. Mechanics and rules: `docs/agent-interconnect.md`, "Expected-row baseline".
  **Post-harness half (Item 104, 2026-11-06).** `harness.ps1` deletes and rewrites `tests/~test-results.ndjson`, so the
  harness `batch.*` rows, `self.stub.*`, `entry.helper.ok` and the rows `selftest.ps1` and `selftests.ps1` write in
  `run_tests.bat` are in no pre-harness snapshot and the first lists could not see them (about 119 ids per lane). A second
  small artifact (`post_harness_rows-selftest-<lane>-<run>-<attempt>`, uploaded right after "Append matrix mode meta row")
  carries that file, `tests/expected_rows_post/<lane>.txt` lists the ids, and the same job runs `check --stage post`
  with its own fail-closed exit code (`$postRc`) ANDed into the same `has_failures`. Item 103 (same day) added the 10 ids
  Items 94a and 94b put in the `real` and `conda-full` pre lists, which nothing had regenerated.

  **Process discipline for every future slice in this item**: (1) one lane/row at a time --
  confirm the mechanism is genuinely real and non-flaky, let the full 8-lane matrix run to
  completion several consecutive times before treating it as proven, only then take the gating
  step; (2) no shortcuts on "let CI run to completion" -- a partial or cancelled run never counts;
  (3) this soak applies to PROMOTING an existing non-gating lane or row, not to a new test: a new test
  gates from its first run and a red one holds auto-merge (see AGENTS.md, "New tests gate immediately").
  `docs/agent-ndjson.md`'s own notes on each currently-inert row already diagnose why it's inert;
  `docs/agent-closed-backlog.md`'s Item 19 entry is relevant prior art for the `cache` lane's own
  non-gating history.

### Item 110 (closed 2026-12-24; slice (b) was fixed by PR #577, merged 2026-12-23)

`tools/exe_smokerun.ps1` now tries to stop the whole process tree with `taskkill /T /F` and stops waiting on the pipes
5 seconds later. If `taskkill` is missing or fails, `Kill()` stops the started process only, a program below it can stay
alive, and the runner warns about it when that program still holds one of the output pipes after the wait (see `docs/agent-interconnect.md`, "The stop is a tree stop"). The entry below was not updated by that PR:

- **Item 110, slice (b) only: `tools/exe_smokerun.ps1` stops only the process it started, not the program below it (found by
  Item 106's `self.repair.cap`; slice (a), the optimized build's verification line, was fixed by `self.optbuild.cap`, see
  `docs/agent-closed-backlog.md`).** A PyInstaller onefile EXE is two processes and `Process.Kill()` ends the bootloader only. A silent
  program that the smoke runner force-stops after 30 seconds leaves the program below the bootloader running, and its loop then polls
  both pipes until they reach end of file and ends with an unlimited `WaitForExit()`, so unlike slice (a)'s line its reads are NOT
  bounded: while the program below keeps the pipes open the runner does not return, and the last-chance offer's window question may rely
  on the window staying open, so decide that first. Not built: no README
  shall names the whole tree ending for it (REQ-018.6 is about when the run ends), and a change needs a row first. Item 124's
  `self.launch.cap.silent` already runs the silent case through the real runner and records whether the program outlived the stop
  (`programSurvivedStop`, not judged); it measures the bootloader's own life from the runner's Process ID line. Next step: a scenario
  like `tests/selfapps_optbuild_cap.ps1` (a silent window program), then the same `taskkill /F /T`. Details:
  `docs/agent-interconnect.md`, "The cap on each of the loop's runs" and "The 30 second cap is read from that Process ID line".

## Known Findings (diagnosed, no action warranted)

### Two answered open questions (2026-12-23)

- **Stray keys before the other two questions after a run (open since 2026-12-17): answered B** ("seems prudent unless it
  will break CI"). The checkpoint's `Run again via the interpreter now?` and the window question `Did it open and work?`
  discard pending keys before they read, like the last-chance offer (README REQ-018.44 and REQ-018.45, rows
  `self.typedkeys.*`, PR #589). The questions about the optimized build, the runtime install and the repair loop were not
  part of that question and do not discard keys yet.
- **`run_setup.bat <file>` with a cached EXE of another program in the folder (from the review of PR #559): answered B.**
  A named file that is not the one the EXE was built from rebuilds it; a run without an argument keeps reusing the fresh
  EXE until a program file changes. Implemented in PR #578 (rows `self.entryarg.noarg_reuses`, `.other_entry_rebuilds`,
  `.same_entry_reuses`, `.no_record_rebuilds_once`).

- **The `requires-python = ">=X.Y"` line in a PEP 723 header is uv's own, and the bootstrapper never reads it (2026-12-04, maintainer
  question from a `real` run log in which `runtime.txt` pinned a version and the written header said `>=`).** `uv add --script <file> -p <python>`
  writes `requires-python = ">=<minor of the -p interpreter>"` once, when it creates the header, and never touches it again
  (`docs/plan-pep723-writeback.md`, Pass 1 and the reconfirmation near its end). `tools/pep723_writeback.py` passes the environment's own
  interpreter as `-p`, so a folder pinned to 3.12 normally gets `>=3.12` (the interpreter is usually the pin's minor, but `PVW_TARGET_PY` overrides
  the version a file asks for and the uv path can reuse an existing `.uv_env`, so a `runtime.txt` pin does not always decide it); checked again on
  uv 0.11.32 with a 3.13 interpreter (`>=3.13`). The bootstrapper's own version choice comes from `runtime.txt` and then `pyproject.toml` only
  (REQ-004.1 to .4, `tools/detect_python.py` has no PEP 723 reader), so the header's line cannot change what a later run sets up, and it cannot
  break when a newer Python appears because a lower bound has no ceiling. It matters only to someone who runs the script by hand with `uv run`,
  where uv may select a newer Python at or above that minor (or an older allowed interpreter it already has) and does not hold the run to the
  pinned one. **Decision: leave it.** An exact or capped value (`==3.12.*`, `<3.13`) would be a line the bootstrapper writes and a user must later
  edit, and a cap is the form that does break on a new release. Revisit only if a field report shows `uv run` picking a Python that a
  program cannot use.

- **Backlog item numbering: renumber-on-collision convention dropped, 2026-07-31 owner decision.**
  A prior pass found that Active Backlog items 9 and 11 (filed 2026-07-29) each collided with an
  older, already-closed item of the same number, and -- following a convention this file used to
  document -- renumbered them to 17 and 16 when archiving (see this file's own Item 16/17 entries
  above; left as-is, not worth unwinding already-completed, harmless work). That same
  pass flagged the remaining active items (8, 10, 12, 13, 14, 15) as likely sharing the same
  collision, filed as its own Active Backlog item to renumber them individually in a future pass.
  **Owner call: this is unnecessary maintenance overhead for a plain-text backlog** -- there is no
  practical way to keep hand-tracking collision-free numbers against a growing closed-history
  archive without an extra bookkeeping system, and a real uniqueness guarantee belongs in an
  actual issue tracker (e.g. GitHub Issues) if it's ever genuinely needed, not a markdown
  convention here. Decision: item numbers are now informal, non-unique labels (see `CLAUDE.md`'s
  Active Backlog section's own intro text); items 8, 10, 12, 13, 14, 15 keep their current
  numbers permanently, coincidental collisions with closed-item numbers are not a defect, and the
  item that tracked renumbering them is closed with no further action.

- **Cascade consent gate design (timed prompt, decline-by-default) kept exactly as shipped,
  2026-07-26 owner decision -- closes the former cascade-consent question in
  `docs/open-questions.md`.** Following the
  cascade-vs-postexec fix (see Closed Backlog below), a deeper investigation into the reliability
  of the `HP_CASCADE_CANDIDATE` signal was requested and completed -- a full truth table over its
  two constituent build-time static signals, with estimated odds the `.exe` still runs fine and
  odds each next provider tier would actually help, now preserved in
  `docs/agent-interconnect.md`'s "Cascade signal reliability" subsection (under "Post-execution
  checkpoint") rather than in the open-questions file, per that file's own convention of folding
  resolved questions into wherever they actually belong. Headline finding: the signal is real but
  imperfect (an estimated 60-75% chance of a genuine problem when it fires, not a certainty), and
  the uv->conda hop specifically has real, mechanism-level justification (a genuinely different
  package index) that later hops (conda->embed->venv->system, all pip/PyPI-based once bootstrapped)
  largely lack.
  - **Considered, not adopted**: flipping the timed prompt's default from decline (N) to accept
    (Y), specifically for the uv->conda hop, on the strength of that hop's own justification.
  - **Decision: keep `:cascade_consent_gate` exactly as shipped** -- the timed `choice /T` prompt,
    defaulting to decline (N) on timeout, unchanged for every hop including uv->conda. No code
    change resulted from this investigation.
  - Also considered and left out of the same pass, for a different reason (flagged as possibly
    too risky to be wrong and too complex to be robust, and the analysis didn't fully resolve
    that concern): telling the user their specific odds that the NEXT tier would help. Still not
    implemented.

- **The official `irm https://astral.sh/uv/install.ps1 | iex` installer script was researched as
  a possible replacement for the current uv acquisition method -- rejected, current approach is
  correct.** (Note: the exact official URL is `https://astral.sh/uv/install.ps1`, not the bare
  `https://astral.sh` domain -- verified directly against astral.sh's own installation docs.) The
  bootstrapper currently downloads uv's release zip directly from GitHub
  (`HP_UV_URL`/`HP_UV_FALLBACK_URL`, run_setup.bat) and extracts `uv.exe` into a private
  `~uv_bin\` directory that is prepended to `PATH` for the current process only (REQ-010 session
  isolation). The official installer script does something architecturally different and worse
  for this bootstrapper's needs: it installs uv to a persistent, shared, user-global location and
  writes a PATH update to the user's shell profile/registry -- a footprint the installer script's
  own documentation and general Windows tooling behavior both confirm requires a **fresh terminal
  window** to take effect, since PATH updates never propagate into an already-running process.
  That is fundamentally incompatible with `run_setup.bat`'s zero-terminal-restart promise (the
  same class of restart/PATH-propagation hazard flagged independently in
  `docs/prd-av-safe-build-path.md`'s Finding 6) -- the bootstrapper needs to use uv immediately,
  within the same running batch process, with no user interaction. It also conflicts with two of
  `CLAUDE.md`'s own stated Bootstrap Architecture Principles: "Never depend on
  console scripts during bootstrap" and preferring a private, disposable footprint over a shared,
  persistent one -- the same reasoning that separately ruled out winget/Microsoft Store Python as
  a REQ-009 tier. Decision: keep the current direct-zip-to-private-directory approach; the
  installer script is the right choice for a normal interactive user setting up their own
  machine, not for a script that needs the tool usable in the same process that downloaded it.

- **Embed zip download has no genuine second-host fallback available, unlike Miniconda/uv/get-pip
  -- researched, no action planned.** A background code-review pass flagged that the embed tier's
  download (`:try_embed_fallback`, run_setup.bat) retries the *same* `HP_EMBED_URL`
  (`www.python.org/ftp/python/...`) on failure, unlike Miniconda (has a `repo.continuum.io` legacy
  alias), uv (has a pinned-release GitHub URL distinct from its "latest" CDN redirect), and get-pip
  (has the get-pip project's own GitHub source as a second host). Researched whether an equivalent
  second host exists for python.org's embeddable zip distribution: it does not, in the same sense.
  `www.python.org/ftp` is itself the canonical, Fastly-CDN-backed distribution point for CPython
  releases -- there is no alternate *official* domain serving the identical embeddable-zip artifact.
  python.org does list community mirrors, but none are guaranteed to carry the embeddable-zip
  variant specifically, or to match this repo's pinned SHA256 the way the primary source does by
  construction (the checksum was computed directly from a `python.org/ftp` download at pin time) --
  pointing at one would be a real trust/availability decision, not a mechanical copy of the
  Miniconda/uv/get-pip pattern. Decision: no forced fallback host. The existing 2-attempt
  same-URL retry (curl, then PowerShell `Invoke-WebRequest`) already covers the common transient
  failure case; a genuine second-host fallback remains possible future work if a specific mirror is
  ever vetted, but is not a quick win and is not planned. **One specific candidate WAS identified
  and considered, then rejected**: the CPython core team publishes an embeddable-equivalent build
  to NuGet (`nuget.org/packages/python`) as part of their official release process -- a real,
  independently-hosted, officially-maintained artifact on a different CDN (Azure-backed vs.
  Fastly), reachable without the NuGet client via `nuget.org/api/v2/package/python/<version>`.
  Rejected because it is not the same artifact the pinned `EMBED_PYTHON_TABLE` checksums were
  computed against -- using it would mean maintaining a second SHA256 column per pinned version
  going forward, doubling the table's maintenance burden for a download that's already covered by
  the existing 2-attempt retry against a CDN that's rarely actually down. Revisit only if the
  same-host retry proves insufficient in practice.

- **winget / Microsoft Store Python evaluated as a possible additional REQ-009 tier -- rejected,
  no action planned.** Considered whether `winget install Python.Python.3` (or the Microsoft Store
  Python package) could serve as another fresh-acquisition fallback alongside or instead of the
  embedded-Python tier. Researched winget's actual install behavior: without an explicit
  `--scope machine` flag (which needs elevation), it installs **per-user** to
  `%LOCALAPPDATA%\Programs\Python\Python3XX` -- but "per-user" is not the same axis as "isolated"
  in the sense the embed tier cares about. Unlike embed's private, checksummed, disposable
  `~embed_python\` directory (never registered anywhere, verified before use, gone if the app
  stops using it), a winget/Store install is **shared and persistent**: it registers itself on
  PATH, in Add/Remove Programs, and in the App Execution Alias registry, is discoverable by other
  applications and future bootstrap runs of *other* projects, and its integrity is delegated
  entirely to winget's own signature verification rather than this repo's own embedded SHA256.
  Architecturally this makes it closer to the **system** tier (shared, uncontrolled, arguably
  needing the same REQ-014-style consent) than to the **embed** tier (private, disposable,
  pre-verified) -- adding it would mostly duplicate embed's job (fresh acquisition) with weaker
  isolation, for the same underlying failure causes embed already fails for (no network, or -- for
  winget itself -- winget/App Installer not being present on an older Windows 10 build, which is
  its own new dependency this bootstrapper doesn't otherwise have). Decision: not worth adding as
  a 6th tier.

- **User-code exit-code semantics are already correctly isolated from bootstrapper status --
  verified, no action needed.** Traced the full flow: `HP_SMOKE_RC` is captured directly from
  `%ERRORLEVEL%` immediately after launching the user's program at every verification call site
  (`:run_exe_smokerun`'s EXE smoke, `:verify_no_exe_interpreter`'s interpreter run,
  `:run_failfast_probe`'s interactive probe), via goto-based dispatch (not nested in a
  parenthesized if/else) with no bootstrapper logic interleaved between launch and capture --
  confirms it is purely the user program's own exit code. Separately confirmed the
  bootstrapper's own reported status is entirely decoupled: the terminating `exit /b 0` at the
  end of the `:success` label (the actual `run_setup.bat` process exit code on a real
  double-click) and every `call :write_status ok 0 ...` site pass a hardcoded literal `0`,
  never `%HP_SMOKE_RC%` -- so a crashing/non-zero-exiting user program is never reported as a
  bootstrapper failure. `~bootstrap.status.json`'s `exitCode` field means "did the
  bootstrapper's own env/build lifecycle succeed," not "what did the user's program return";
  the true user-program outcome is surfaced separately via the console
  `[STATUS] Run Status: SUCCESS/FAILED (Exit Code: N)` line. Also confirmed such a case does
  not get misrouted into repair logic: the `--hidden-import` auto-recovery loop only engages
  for a narrow signature (`ModuleNotFoundError` of a module that IS installed in the build
  interpreter -- see "--hidden-import auto-recovery must stay STRICT" in
  `docs/agent-lessons-learned.md`); any other user-program failure (a logic bug, an unrelated
  unhandled exception, etc.) takes no recovery action and is left exactly as observed, correctly
  not conflated with a packaging/bootstrapper problem. No code change needed; existing behavior
  already satisfies the intent.

- **NI-VISA real install fails fast in CI (`installer_rc=-125083`) -- environmental, NOT a repo/test/CI-code
  bug.** Diagnosed via the REQ-008 `[VISA]` diagnostic logging (download method / file size / PE check /
  installer exit code, surfaced in the `pyvisa.nivisa.reason` NDJSON details). On the conda-full lane the
  installer downloads cleanly via curl (~6.77 MB, `PE_OK` -- a genuine NI-VISA 21.5 online bootstrapper),
  then runs and exits `-125083` in ~10s. Because the install uses `start /wait`, the post-check budget never
  kills it; the failure is the online bootstrapper being unable to complete an unattended install on the
  runner (network policy to NI's package feed and/or no interactive/elevation path). Consequences:
  `[VISA] install_success` is **unreachable in CI by design**; the validated behavior is
  detect -> attempt -> log rc -> continue gracefully; **no dedicated real-install lane is warranted** (there
  is no slow-but-succeeding install to wait out). `HP_NIVISA_WAIT_SECS` remains a useful knob only for the
  narrow detached-child registry-propagation case.
  - **NOT YET CONFIRMED on a real machine.** This conclusion rests solely on CI evidence. It still needs a
    real user run (normal internet, interactive/admin session) to confirm the same valid installer succeeds
    off-CI (expected ~30-45 min per the maintainer's prior experience). Until then, treat the
    "environmental" classification as strongly-supported-but-provisional.
  - **Second off-CI datapoint (2026-10-09), same conclusion.** A real run in a clean, elevated Windows
    sandbox (`S-1-16-12288`) also failed, with `installer_rc=-125202` (the same family of NI
    installer exit code as the CI `-125083` and the `-125202` in `docs/demo-bootstrapper-output.md`'s
    Scenario 24). Afterwards Program Files held `National Instruments\NI Package Manager` and
    `Common` but no `NI-VISA` folder, so the installer started, installed its package manager and then
    failed at the NI-VISA component; it did not finish late. This does NOT confirm that the installer
    succeeds off-CI: it is another clean image. The maintainer's recollection of slow successful
    installs on a regular machine is still the only off-CI evidence for success, so the
    "environmental" classification stands, still provisional. The install was triggered by an
    `import visa` in an archived subfolder of a program that does not use VISA (Active Backlog Item
    78 covers the scan scope and the failure warning).

## Dependency Strategy Rationale (reference)

Full multi-paragraph justification behind the load-bearing rules CLAUDE.md states in its
"Dependency Discovery" sections -- moved here 2026-08-09 (Active Backlog Item 34 Loop 3) since
this is background evidence an agent needs only when questioning or extending one of those
rules, not on every session.

### pipreqs pin rationale (as of 2026-06-18): why 0.4.13, not 0.5.0

- pipreqs 0.5.0 (the latest release) added Jupyter notebook scanning, which hard-pins
  `ipython==8.12.3` (the last ipython supporting Python 3.8). ipython 8.12.3 does not support
  Python 3.13+, so 0.5.0's metadata declares `Requires-Python >=3.8.1,<3.13`.
- The bootstrapper always targets the latest conda-forge Python (currently 3.14+). On that
  Python, pip refuses to install 0.5.0 (version cap), so pipreqs would be lost entirely and
  every run would fall back to warnfix.
- pipreqs 0.4.13 has `Requires-Python >=3.7` (no upper cap), deps only `docopt`+`yarg`, supports
  the same `--mode compat` / `--force` / `--savepath` flags, uses only stable stdlib (ast-based
  scan), and runs on Python 3.14. It restores pipreqs as the primary discovery tool.
- **Do NOT "upgrade" the pin back to 0.5.0** -- it reintroduces the `<3.13` cap and silently
  disables pipreqs on modern Python. The only feature lost by 0.4.13 is `.ipynb` scanning, which
  was already non-functional on latest Python (0.5.0 cannot run there).

### pipreqs invocation rationale: why `python -m pipreqs.pipreqs`, not the console script

This is an intentional bootstrap execution strategy, not a workaround for pipreqs limitations.

**Constraints driving this choice:**
- Windows batch bootstrap never depends on shell state (PATH, activation, environment variables)
- Bootstrap runs immediately after environment creation in the same shell session
- Console scripts require PATH correctness and activation to persist -- neither is guaranteed
- Bootstrap reliability > API purity in this system class

**Why internal module invocation is safe here:**
- pipreqs is pinned to 0.4.13 permanently (no automatic upgrades)
- Version freeze makes internal module structure (`pipreqs/pipreqs.py`) stable by contract
- Internal coupling is a low-risk controlled assumption due to the pinned dependency version

**Comparison of approaches:**

| Approach | Reliability in Bootstrap | Architecture | Scope |
|----------|--------------------------|--------------|-------|
| `pipreqs` (console script) | Fragile (PATH dependent) | Official API | General use |
| `python -m pipreqs.pipreqs` | Deterministic (no PATH) | Internal mechanism | Bootstrap only |

See `run_setup.bat`'s own invocation comment (search `python -m pipreqs.pipreqs`) for the
in-code pointer. This is a **deterministic execution pattern required for bootstrap
reliability**, not a sign of fragility or a temporary workaround.

### warnfix `SKIP`-set walkthrough: why each group exists

`parse_warn.py` uses two distinct mechanisms, not one -- keep them separate when describing or
extending this filter:
- A generic, `SKIP`-independent rule (`if mod.startswith("_"): continue`) drops any
  leading-underscore internal module by name pattern alone -- this is what actually filters
  `_scproxy`, `_posixsubprocess`, and `_frozen_importlib_external`; none of the three is a
  `SKIP` entry.
- The `SKIP` frozenset covers everything else warnfix must not treat as an application
  dependency, across a few distinct groups: packaging/import-machinery internals
  (`pkg_resources`, `distutils`, `setuptools`, `importlib` and its submodules) -- these ARE
  real, installable PyPI packages, but PyInstaller's own bundling of the interpreter's import
  machinery can surface them as "missing" even though the app never actually needs a separate
  install; `collections` (also covers `collections.abc`, since dotted names truncate to their
  top-level package before the `SKIP` lookup) -- this one is the stdlib's own submodules
  surfacing as "missing," not a platform gap; Unix-only platform modules absent on Windows
  (`grp`, `pwd`, `posix`, `resource`, `fcntl`, `readline`, `termios`, `tty`, `pty`, `crypt`,
  `spwd`, `nis`, `syslog`, `ossaudiodev`); and Python-2-only stdlib shims removed entirely in
  Python 3 (`cStringIO`, `StringIO`) that still surface via real packages' own Python 2/3
  compatibility code -- e.g. `xlrd`'s `xlrd/timemachine.py` does `try: from cStringIO import
  StringIO except ImportError: from io import StringIO`, a dead code path under Python 3 that
  PyInstaller's static analysis still flags. Confirmed via a real, unflagged CI run of the
  layered-dependency E2E test (`self.layered_e2e.chain`) -- warnfix was genuinely attempting and
  failing to `conda install cStringIO`, which can never succeed, forcing an unnecessary extra
  provider cascade. Every entry in `SKIP` is covered by
  `tests/test_parse_warn.py::ParseWarnFileEdgeCasesTest::test_every_skip_entry_filtered_in_realistic_warn_line`,
  which iterates the current set and proves each one filters in the
  `(conditional)`/`(delayed)`/`(top-level)` PyInstaller 6.x forms -- any future `SKIP` addition
  is covered automatically, no separate test needed per entry.

**Item 64 slice 1 (2026-10-11) added three more mechanisms, all in `parse_warn.py`, and grew `SKIP`**
(README REQ-005.9 lists them; field evidence in `docs/plan-field-report-2026-10.md`, Item 64):
- The standard library, by `sys.stdlib_module_names` (Python 3.10+). Before 3.10 the fallback treats a
  name as stdlib when `importlib.util.find_spec` finds it outside a `site-packages` or `dist-packages`
  folder. A list is required, not an install attempt: `multiprocessing` resolves on PyPI to a Python 2
  backport that cannot build, so asking the index cannot tell a stdlib name from a package.
- PyInstaller's own modules, by prefix (`pyimod*`, `pyi_*`): `pyimod02_importers` is listed (delayed)
  as imported by PyInstaller's `pyi_rth_pkgutil.py` in every build that imports `pkgutil`, and exists on
  no index.
- `X.attr` entries whose top-level `X` is already installed (`find_spec`, which never imports `X`; any
  lookup error counts as not installed). PyInstaller reports `from X import name` as a missing module
  `X.name` when `name` is created at import time; installing `X` again cannot supply it. Undotted names
  are NOT given this rule, so the cascade signal for a bare module the provider cannot supply (the
  `self.layered_e2e.chain` pygrib case) is unchanged.
- `SKIP` grew by the names a Windows CPython can never install: removed stdlib (`imp`, `uu`, `test`),
  other interpreters and operating systems (`java`, `vms_lib`, `org`, `Foundation`, `AppKit`, `objc`),
  and the Python 2 standard library (`tkFileDialog`, `gdbm`, `urllib2`, `ConfigParser`, ...). `future`
  and `six` are real packages and are deliberately NOT in the list.
- `TRANSLATIONS` maps every pywin32 module (`win32pdh`, `win32pipe`, `servicemanager`, ...) to `pywin32`.
- Tests: `tests/test_parse_warn.py` (`NoiseIsNeverAnInstallTargetTest`, `StdlibListFallbackTest`,
  `InstalledTopLevelTest`, `Pywin32ModulesTest`; `_parse_lines` patches `importlib.util.find_spec` so no
  result depends on what is installed where the tests run) and the Windows scenario
  `tests/selfapps_warnfix_noise.ps1` (`self.warnfix.noise.stdlib`, real and conda-full).
- Payload budget: `HP_PARSE_WARN` has a 535-character margin after the SKIP comments were moved here;
  a slice that adds importer parsing needs more room than that.
- Red run before the fix (PR #482, run `38089448746`, tests only): `self.warnfix.noise.stdlib` failed on
  `real` and `conda-full` with `attempted` = `pyimod02_importers`, `multiprocessing`, `vms_lib` (each
  twice), `repairFailed` 6, `cascadeCandidate` true, while the EXE still built and ran. Those are the
  same three names the old parser yields from that run's own `~warnfile.txt`; the new parser yields none.
  The only other failing rows were `self.parse_warn.pytest` and `self.pytest.unit` (14 new unit tests).
- Green run after the fix (PR #482, run `38098172664`, merged 2026-10-11 02:19Z), rows read from the
  published diagnostics site, not the check colour: `self.warnfix.noise.stdlib` passed on `real` and
  `conda-full` with `attemptedCount` 0, `repairFailed` 0, `repairBlockRan` false, `cascadeCandidate`
  false, bootstrap exit 0, EXE built and ran (the warn file still listed `multiprocessing` and
  `pyimod02_importers`, so the precondition held). `self.parse_warn.pytest` and `self.pytest.unit`
  passed. `real` and `conda-full` had zero failing rows. `self.layered_e2e.chain` (cache lane) still
  reports `cascadeDetected` true and `condaSelected` true; the `self.exe.warnfix.*`,
  `self.cascade.detect`/`consent` and `self.collect.submodules` rows are unchanged from the red run. The
  only failing rows anywhere were the known baseline ones (`cache`: `self.exe.smokerun`; `uv`:
  `self.cascade.exec`, `self.exe.warnfix.venv_repair`).

**Item 64 slice 2 (2026-10-11): a missing module is installed only when the program's own code imports it.**
- Rule in `parse_warn.py` (`_wanted`, `_lib`): a 6.x line is read per importer entry; it counts when some
  importer is not library-owned and its kinds include top-level, delayed or conditional. Library-owned means
  a module `find_spec` places under a `site-packages` or `dist-packages` path component, a path importer
  inside one, or the standard library (`sys.stdlib_module_names`, 3.10+) unless `find_spec` resolves the name
  to a real file outside `sys.prefix`/`sys.base_prefix` (the user's own `code.py` borrowing a stdlib name).
  A line with no readable importer list keeps the old
  rule (the kind in the parentheses decides); an importer nothing can locate counts as the program's. The
  5.x `W: no module named` format has no importer and is unchanged. The plan's first wording (only
  delayed/conditional entries need the importer test) was widened to (top-level) after the real data:
  `plotly.basewidget` imports `traitlets` and `anywidget`, narwhals imports `numpy`/`pyarrow.compute`/`ibis.expr`,
  and pandas imports `markupsafe` and `numba.extending` at top level inside submodules nobody loads.
- Evidence behind the rule, measured before it was written: a PyInstaller 6.22.3 build of
  `import pandas as pd; print(df.sum())` (Linux, Python 3.13, 267 `missing module` lines) makes the v4 parser
  print 29 names (numba, numexpr, pyarrow, threadpoolctl, scipy, traitlets, IPython, botocore, xlsxwriter,
  openpyxl, odf, xlrd, pyxlsb, python_calamine, matplotlib, markupsafe, PyQt4, qtpy, adbc_driver_manager,
  sqlalchemy, tables, lxml, fsspec, psutil, pywin32, pyyaml, beautifulsoup4, pytest, typing_extensions); v5
  prints none. The CI plotly scenario's own warn file (`selfapps_collect`, run `38098172664`, `real` lane,
  65 `missing module` lines) goes from 22 names to none when the parser runs over it with plotly, narwhals,
  `_plotly_utils` and packaging reported installed (a simulation of the install state, not a Windows run).
- Payload budget: no multi-part `:emit_from_base64` was needed. `HP_PARSE_WARN` was 7688 characters (503 under the
  limit) after the SKIP group comments moved here, and 8096 (95 under) after the review fixes below; the next
  change to this payload needs a shrink or a split first.
- Tests: `tests/test_parse_warn.py` `LibraryImportsAreNotTargetsTest` (real pandas and plotly fixtures, the
  program's own top-level/delayed/conditional imports, helper modules, unplaceable importers, paths with
  spaces and parentheses) and the Windows scenario `tests/selfapps_warnfix_library.ps1`
  (`self.warnfix.noise.library`, `real` lane only: the filter is provider-independent).
- Review fixes (CodeRabbit, PR #485), both with a realistic path: (1) the first version tested
  `"-packages" in path`, so a project under `C:\my-packages\` or `C:\site-packages-demo\` had every import from
  its own script read as a library's; it now matches a whole `site-packages`/`dist-packages` component.
  (2) a name in `sys.stdlib_module_names` was library-owned before its origin was looked at, so a user's own
  `statistics.py` or `code.py` hid its dependencies; a real file outside the interpreter's folders now wins.
  Tests: `ImporterOwnershipTest` (10; the 5 that pin the user's own code were red first).
- Limits, deliberately not handled: Python before 3.10 treats a stdlib importer as the program's (the old
  behaviour); a project that sits inside the interpreter's own prefix folder would be read as library-owned for a
  stdlib-named module; a library's hard dependency that is genuinely missing is no longer repaired from the
  warn file and surfaces at run time (Item 65 names it).

## Closed Backlog

- **Cascade-vs-postexec fix (Active Backlog item 9), 2026-07-25, owner-directed follow-up to a
  question posed for maintainer decision the same day.** The owner reviewed
  `docs/open-questions.md` item 1 and directly instructed: implement the "skip both postexec
  offers once cascade is approved" piece (their own framing: "once they ask for cascade, then
  immediately cascade and don't do anything else"), and separately, make the cascade consent gate
  timed like sibling prompts plus add a persistent "dependencies may be incomplete" note for the
  decline path.
  - **The literal "don't do anything else" framing was investigated and found unsafe as a literal
    instruction -- caught before shipping, not after.** A first draft skipped `:run_exe_smokerun`
    itself (not just the two elective postexec offers) whenever `HP_CASCADE_APPROVED` was set.
    Tracing the actual control flow found a real regression: `HP_CASCADE_APPROVED` only means the
    NEXT provider tier will be TRIED -- `:provider_cascade` (reached later, from the top-level main
    line, only after the whole build+warnfix subroutine returns) can still find every remaining
    tier unavailable/declined (e.g. the terminal system tier's own REQ-014 consent being declined)
    and fall back to one of its six "keeping current build" exhaustion messages. Skipping the
    smoke run unconditionally would have left that KEPT build completely unverified in the
    exhaustion case -- a real regression from the pre-fix behavior, which always verified at least
    once even when the verified build later turned out to be replaced. Fixed by keeping the smoke
    run unconditional and only wrapping the two ELECTIVE follow-ups (`:run_postexec_checkpoint`,
    `:offer_optimized_build`, both called from `:smokerun_ndjson`) in the `HP_CASCADE_APPROVED`
    check. See `docs/agent-interconnect.md`'s new "Cascade-vs-postexec fix" subsection (under
    "Post-execution checkpoint") for the full trace.
  - **`:cascade_consent_gate` now uses a TIMED `choice /T` prompt** (default 30s,
    `HP_TEST_FORCE_INTERACTIVE_CASCADE=1` forces the branch under CI and shrinks it to 2s) instead
    of an unbounded `set /p`, mirroring `:pick_entry_interactive`'s own established pattern -- an
    unattended interactive user no longer hangs the whole bootstrap forever; on timeout it
    defaults to decline (N), so the current build is still tried once, unprompted. Rewritten with
    goto-based dispatch (not nested parens) per "Provider-cascade dispatch is goto-based on
    purpose" in `docs/agent-lessons-learned.md` -- `choice` followed by an `%ERRORLEVEL%`-reading
    `set` is exactly the bug class that lesson warns about inside a shared parenthesized block;
    `if errorlevel N` is used instead to sidestep it entirely.
  - **New `HP_DEP_MAYBE_INCOMPLETE` note**: set in `:warnfix_cascade_detect` when a cascade
    candidate was detected but not approved (declined, timed out, or CI auto-declined); reset at
    the top of every fresh build attempt so a provider needing no warnfix repair doesn't inherit a
    stale flag from an earlier, cascaded-away provider. Surfaced at two points -- an immediate
    `[WARN]` at decision time and a second reminder right before the EXE launches
    (`:warn_user_code_launch`) -- deliberately a note, never a second gate, since the user may know
    something the automated install missed and want to push through anyway.
  - **The "extra credit" idea (tell the user their odds of a specific next tier helping) was
    investigated with a real mechanism-level analysis, not implemented in this pass.** At the time
    this was written, the full reasoning lived as an open item in `docs/open-questions.md`; that
    item is now resolved (see this file's own Known Findings entry) and the analysis itself now
    lives in `docs/agent-interconnect.md`'s "Cascade signal reliability" subsection. Headline:
    cascading uv->conda has real, mechanism-justified value (a genuinely different package index),
    but conda->embed and beyond are all pip/PyPI-based and add comparatively little once uv and
    conda have both already struggled -- a well-supported qualitative claim, but left out of this
    pass at the owner's own flagged hesitation about complexity/risk, and still not implemented
    after the follow-up review that closed the broader question.
  - Test coverage: `tests/selfapps_cascade.ps1`'s existing `self.cascade.exec` (uv lane) gained an
    assertion that all 4 approved-cascade builds correctly skip their postexec offers (exactly 4
    occurrences, one per real cascade hop). New `tests/selfapps_cascade_timed.ps1` (conda-full
    lane, `self.cascade.timed`) proves the timed-choice mechanism and both dirty-flag injection
    points positively, and that the offers-skip message correctly does NOT fire on decline.

- **Env-var save/set/restore boilerplate dedup (Active Backlog item 3), 2026-07-25, owner-approved
  after confidence was raised to high.** New `Invoke-WithEnvOverrides` helper in
  `tests/selfapps_ux_hardening.ps1` (test-only, zero `run_setup.bat` risk) replaces the ~85 lines
  of near-identical save/set/restore code duplicated between `self.embed.fallback.decline` (6 env
  vars) and `self.embed.fallback.real` (5 different env vars) with a single hashtable-driven
  helper: `[Environment]::SetEnvironmentVariable($name, $null)` uniformly both unsets a
  previously-unset var and restores a previously-set one on the way out, removing the need for the
  original code's special-cased `if ($null -eq $saved) { Remove-Item } else { set }` branches
  entirely. Confirmed correct via direct local `pwsh` verification before touching the real file:
  proper unset-on-restore for a var that wasn't set before, proper restore-to-original-value for a
  var that was, and correct closure-scoping (the body scriptblock can read caller-scope variables
  like `$embedDeclineDir`, and its return value -- `$LASTEXITCODE` from inside a `try/finally` --
  propagates back through `& $Body` to the caller's own assignment) -- this is what raised
  confidence from "reasonable design" to "verified correct" before landing it.

- **`HP_PREP_REQUIREMENTS` canonical-source promotion (Active Backlog item 8), 2026-07-25,
  `/goal`-directed close-out pass.** New `tools/prep_requirements.py`, a byte-for-byte decode of
  the CURRENTLY embedded payload with deliberately NO header comment added (unlike all 17 other
  promoted payloads), plus a new `PayloadSync` test class in `tests/test_heuristics.py`.
  - **Resolves the item's core ask (canonical source + drift-detection test) without the
    originally-assumed prerequisite (shrinking the file to recover margin for a header
    comment).** Re-reading the backlog item's own wording, "proper promotion" implicitly assumed
    stylistic parity with the other 12 (now 17) promoted payloads, all of which carry a header
    comment -- but nothing about the `PayloadSync`/canonical-source MECHANISM actually requires
    one. Confirmed via `tools/sync_payload.py --check` that the byte-for-byte decode is trivially
    "already in sync" (304-char margin unchanged, zero cost) -- promotion and margin recovery are
    separable concerns, and only the margin-recovery half remains genuinely deferred (still
    correctly gated on the future helper-function-shrinking work the item originally described).
  - **Found and fixed a real, unrelated documentation-drift bug while updating README.md's
    payload inventory table to include this promotion**: the table's own header claimed "18
    embedded payloads, 14 with canonical source" -- re-counting the file's ACTUAL current base64
    payload declarations found 21 total (now 22 after this session's Active Backlog item 14 added
    `HP_INSTALLER_TIMEOUT`), 18 with canonical source. Two payloads (`HP_EXE_SMOKERUN` ->
    `tools/exe_smokerun.ps1`, `HP_PEP723_WRITEBACK` -> `tools/pep723_writeback.py`) had gained
    real canonical sources and `PayloadSync` tests in earlier work this repo has already shipped,
    but the README's own summary paragraph was never updated to include them -- a real, if
    cosmetic, drift between the doc and the code it describes. Corrected the count and both
    payloads' entries in the same commit.

- **Remaining Active Backlog items reviewed, 2026-07-25, `/goal`-directed close-out pass -- no
  new information changes any of these; each remains correctly deferred for the reason already
  on record.** Re-read items 1 (conda-full lane duration), 3 (env-var boilerplate dedup in
  `selfapps_ux_hardening.ps1`), 4 (PYSPEC-aware venv-vs-embed decision function), 7's remaining
  gating-lane half (`if: always()` hardening across ~50 `real`/`conda-full` steps), and 9
  (cascade-consent-vs-postexec-offers ordering) against the current state of the codebase before
  leaving them untouched, rather than assuming the existing text still applies without checking:
  - **Item 1** (conda-full ~80min lane duration): no new CI timing data gathered in this pass;
    remains a periodic-reassessment item, not a one-time fix. No action.
  - **Item 3** (~85 duplicated lines in `selfapps_ux_hardening.ps1`): confirmed the file and its
    two named blocks (`self.embed.fallback.decline`/`.real`) are unchanged since the item was
    written; the "each block needs real, different parameterization" reasoning still holds.
    Cosmetic; still correctly deferred until a change to those specific blocks is already in
    flight for another reason.
  - **Item 4** (PYSPEC-aware venv-vs-embed decision): confirmed `:try_venv_fallback` still uses
    the ambient Python unconditionally with no `PYSPEC` check; no new evidence of the
    network-correlated-embed-failure pattern the item's own "revisit if" trigger names. Not
    pursued -- still speculative complexity with no concrete trigger yet.
  - **Item 7 (gating-lane half)**: confirmed via a fresh grep of `.github/workflows/batch-check.yml`
    that no step restricted to `real`/`conda-full` currently carries `continue-on-error: true` (a
    fact this session's own item-11 work independently re-derived and relied on, see that closed
    entry above) -- the gating-lane half of this item remains exactly as risky and
    disproportionate to fix as a drive-by change as originally reasoned (touches ~50 existing step
    definitions across two lanes that already work correctly when nothing fails). Deliberately not
    attempted in this pass; the two reasons on record (would need `if: always()` on steps after
    the risk point in a job that already works today, and no evidence yet of this class of gap
    actually hiding a real regression) both still hold.
  - **Item 9** (cascade consent granted before postexec offers fire): re-traced the exact call
    chain (`:warnfix_cascade_detect`/`:cascade_consent_gate` before `:run_exe_smokerun`/
    `:run_postexec_checkpoint`/`:offer_optimized_build`) and confirmed it is unchanged since the
    item was written. This is the one item of the five that is NOT a "no new information" case in
    the same way as the others -- it is a genuine, unresolved UX design question (does a user who
    already said "yes, try the next provider" still want to see how the CURRENT,
    soon-to-be-replaced build performs?) with two reasonable answers and no way to pick one from
    the code alone. Per this pass's own instruction to document open questions to the maintainer
    rather than resolve them unilaterally: **this question is posed here, explicitly, for the
    maintainer to answer** -- either (a) reorder cascade consent to be asked AFTER the current
    build's own postexec offers, or (b) gate both offers on `HP_CASCADE_APPROVED` being unset. No
    code change made pending that answer.

- **Hidden-import auto-recovery exhaustion coverage (Active Backlog item 11), 2026-07-25,
  `/goal`-directed close-out pass.** New `tests/selfapps_hidden_import_exhaust.ps1`
  (real/conda-full lanes, same gating as its sibling `selfapps_hidden_import.ps1`): a stub app
  rotates through 3 distinct, always-installed (`colorama`/`six`/`certifi`, declared in
  `requirements.txt`) fabricated `ModuleNotFoundError` messages via a small state file next to
  the EXE that survives across the recovery loop's own rebuilds. **Distinctness is load-bearing,
  not cosmetic**: `~hidden_import_scan.py`'s own tried-list exclusion means a REPEATED module
  name is treated as already-fixed and returns nothing, which would stop the loop via the
  existing "no next hidden import found" exit well before the 3-iteration cap this test needs to
  reach -- traced the exact launch sequence (the pre-loop smoke run's fabricated module is never
  scanned at all, so only the loop's own 4 launches matter) to confirm 3 rotating modules,
  starting at state index 1 for the loop's first launch, produces exactly 3 distinct discoveries
  before the 4th launch hits the iteration cap. Asserts exactly 3 `Adding --hidden-import=`
  lines (proves the loop stopped at the cap, not an early exhaustion-of-distinct-modules exit),
  the exhaustion WARN line, the absence of the recovery-succeeded line, and
  `~bootstrap.status.json` still reading `state=ok` (the user program's own perpetual failure is
  not a bootstrapper failure, per the existing "User-code exit-code semantics" Known Finding).
  Landed directly in the gating `real`/`conda-full` lanes (no `continue-on-error`), matching its
  sibling test exactly -- confirmed no existing precedent in this repo for step-level
  `continue-on-error` within those two lanes (Active Backlog item 7's own gating-lane distinction
  applies at job level, not step level), and the underlying mechanism (fabricated stderr text +
  requirements.txt-declared modules) is already proven safe by the sibling test.

- **`PVW_CONDA_EXE` super-user-override's corrupt-conda path (`:corrupt_override_exit`) CI
  coverage (Active Backlog item 12), 2026-07-25, `/goal`-directed close-out pass.** New 4th
  scenario in `tests/selftest.ps1` (`self.corrupt.conda.override_exit`), added right after the
  three existing `self.corrupt.conda.*` scenarios: sets `PVW_CONDA_EXE=<a placeholder path that
  does not need to exist>` + `HP_TEST_CORRUPT_CONDA=1`, asserting exit code 2, the distinct
  `[ERROR] Corrupt user-managed conda (PVW_CONDA_EXE); fix manually.` log message, and the
  on-screen "Automatic self-healing is not available for user-managed conda." guidance.
  - **Turned out simpler than item 10 (no CI-ordering dependency), confirmed by tracing the code
    rather than assuming symmetry with the other three scenarios.** The three existing
    `self.corrupt.conda.*` scenarios are gated on `$condaBatOnDisk` (real Miniconda already
    installed from an earlier step in the same job) because they rely on `:select_conda_bat`
    finding a genuine `conda.bat` on disk. This new scenario does NOT need that: `run_setup.bat`
    unconditionally sets `CONDA_BAT=%PVW_CONDA_EXE%` the moment `PVW_CONDA_EXE` is defined
    (`run_setup.bat` ~line 651), BEFORE the Miniconda install-if-missing block even runs -- so
    `if defined CONDA_BAT` (the corruption-check gate) is satisfied regardless of whether
    Miniconda was ever installed anywhere in the job, and `HP_TEST_CORRUPT_CONDA=1` routes
    straight to `:conda_binary_corrupt` before `"%CONDA_BAT%" info` is ever actually invoked --
    so the placeholder path never needs to exist or be a real conda binary. Self-contained by
    construction; not gated on `$condaBatOnDisk` at all.

- **`:tci_both_failed` (Miniconda install fails under BOTH AllUsers and JustMe) CI coverage
  (Active Backlog item 10), 2026-07-25, `/goal`-directed close-out pass.** New hook
  `HP_TEST_FORCE_JUSTME_FAIL=1` (`run_setup.bat`, `:tci_justme`) deterministically skips the real
  JustMe `start "" /wait` call and forces a nonzero result; combined with the already-existing
  `HP_TEST_NOT_ELEVATED=1` (reaches `:tci_justme` by skipping straight past the AllUsers attempt),
  reaches `:tci_both_failed -> :die "[ERROR] Miniconda install failed (both AllUsers and
  JustMe)."` without depending on a genuinely broken installer/ACL environment.
  - **A real CI-ordering constraint was discovered while scoping the test, not anticipated by
    the original backlog text** ("plus a new or extended selfapps scenario" undersold the actual
    difficulty): Miniconda installs to the SHARED, machine-wide `%PUBLIC%\Documents\Miniconda3`
    path, not a per-test-directory location. If Miniconda was already installed by an EARLIER
    step in the same CI job (the main "Bootstrap environment" step, or an earlier selfapps script
    that forces conda -- e.g. `self.cascade.exec`, which cascades uv -> conda), `:try_conda_
    install`'s own top-level gate (`if not defined CONDA_BAT (...)`) would find `conda.bat`
    already present and skip the install block entirely, silently making this test's hooks
    unreachable regardless of how correct they are. New `tests/selfapps_conda_bothfail.ps1`
    (uv lane, non-gating) is wired into `batch-check.yml` immediately BEFORE the provider-
    cascade-exec step specifically to guarantee conda genuinely isn't installed yet when it
    runs -- the `uv` lane's own main bootstrap step normally succeeds via uv alone (no Miniconda
    installed), so this ordering reliably holds today. Documented as load-bearing in both the
    workflow YAML's own comment and `docs/agent-ndjson.md`'s new section, so a future CI reorder
    doesn't silently break this test's premise.
  - Asserts the `HP_TEST_NOT_ELEVATED` skip line, the `HP_TEST_FORCE_JUSTME_FAIL` hook-fired
    line, the exact `:tci_both_failed` `[ERROR]` message, and `~bootstrap.status.json` reading
    `state=error` -- not process exit code, matching this repo's established "graceful stop"
    contract for `:die`-triggered failures (`:success`'s own `exit /b 0` runs unconditionally
    regardless of `HP_BOOTSTRAP_STATE`).

- **Timeout ceiling for the three `start "" /wait` external-installer launches (Active Backlog
  item 14), owner-directed via `/goal` ("It's ok to make the start "" /wait timeout extra long
  to be conservative... check online for times... visa and Conda likely take longest, ni at
  least half hour"), 2026-07-25.** Reopens and resolves the item this same doc had previously
  closed-as-deliberately-deferred: the earlier reasoning (force-killing a real installer
  mid-write risks a worse outcome than a slow-but-succeeding install -- a genuinely corrupted
  half-installed target) is still correct and is exactly why this fix is a *generous safety
  ceiling*, not a responsiveness check -- but the owner's explicit direction to research real
  durations and pick a conservative-but-bounded value removed the "needs real design work
  first" blocker that had stalled it.
  - **Research (not guessed)**: Miniconda's Windows silent installer has a directly-corroborated
    real-world report of a 40+ minute install (Travis CI Community forum, "Installing
    Anaconda/Miniconda times out after 40 minutes"), plus multiple `conda/conda` and
    `ContinuumIO/anaconda-issues` GitHub issues reporting the installer hanging indefinitely at
    extraction or the post-install script (no duration, but confirms "eventually finishes" is
    not guaranteed). NI-VISA itself has no hard duration figure in public reports (only
    "stuck at 0%" complaints with no elapsed time), but the shared underlying NI
    Package-Manager-family installer stack has a directly-relevant NI Community report of
    installs/repairs taking multi-hour durations, explicitly attributed to antivirus scanning
    every file the installer writes.
  - **Chosen ceilings**: 60 minutes (3,600,000 ms) for both Miniconda AllUsers and Miniconda
    JustMe (generous headroom above the documented ~40 min real-world duration); 90 minutes
    (5,400,000 ms) for NI-VISA (satisfies the owner's explicit "at least half hour" floor with
    real margin for the AV-scanning-heavy scenarios the NI Package Manager family reports show,
    while staying well short of that family's multi-hour extreme outlier -- this repo's own
    Known Findings entry separately confirms NI-VISA fails FAST, ~10s, in THIS CI environment,
    so 90 minutes is deliberately generous headroom for a real user's machine, not a value tuned
    to this repo's own CI experience).
  - **Implementation**: new `tools/run_installer_with_timeout.ps1` (canonical source for the new
    `HP_INSTALLER_TIMEOUT` embedded payload, added via `tools/sync_payload.py` -- the first real
    user of the tool built in the immediately-preceding tooling pass), following the established
    `.NET Process` + `WaitForExit(ms)` pattern from `tools/exe_smokerun.ps1`/
    `tools/failfast_probe.ps1`, but with two deliberate differences from those: (1)
    `UseShellExecute=$true` (not `$false`) to preserve the same UAC-elevation-via-manifest
    behavior plain `start "" /wait` already had -- these installers may need elevation, unlike
    user-code launches; no stdout/stderr redirection is needed since the installers run silently
    (`/S`, `--quiet`); (2) on timeout, `taskkill.exe /F /T /PID <pid>` instead of
    `$p.Kill()` -- Windows PowerShell 5.1 (.NET Framework)'s `Process.Kill()` has no
    process-tree-kill overload (that's a .NET Core 3.0+ addition this runtime doesn't have), and
    this repo's own existing NI-VISA comment already notes "NI installers may spawn child
    processes," so a tree-kill is needed to avoid orphaning a sub-installer. New
    `:run_installer_timeout` subroutine in `run_setup.bat` (goto-based dispatch throughout, per
    "Provider-cascade dispatch is goto-based on purpose" in `docs/agent-lessons-learned.md` --
    the result-file read via `for /f` sets two variables that a later top-level, freshly-parsed
    line then reads, never inside the same parenthesized block) wraps all three call sites;
    returns the installer's real exit code (or `1` on timeout) via errorlevel, so each caller's
    existing `if errorlevel 1 goto ...` needed no change. Falls back to the OLD untimed
    `start "" /wait` behavior if the helper payload cannot be emitted to disk (extremely rare --
    disk/permission failure), so a helper-emission problem can never make an installer
    unreachable outright.
  - **Tests**: new `tests/test_run_installer_with_timeout.py` (8 tests, exercised end-to-end via
    real `pwsh` subprocesses, mirroring `tests/test_exe_smokerun.py`'s established pattern) --
    fast-exit result capture, argument forwarding (a single pre-assembled Arguments string,
    matching `HP_PROBE_ARGS`'s own "caller provides a ready string" contract), the
    timeout-detection path (confirmed the result file correctly reports `1|1` even on this
    non-Windows test host, where `taskkill.exe` genuinely doesn't exist and the script's own
    `try/catch` swallows that cleanly -- the actual process-tree kill itself can only be
    confirmed on real Windows CI), result-path override, `PayloadSync` byte-equality, and a
    regression guard scanning `run_setup.bat` for any bare (untimed) `start "" /wait` installer
    launch that should have been routed through the subroutine. **Found and fixed two of my own
    test-authoring bugs while verifying locally, both before committing**: (1) an argv-forwarding
    assertion expected the script's own path to appear in `sys.argv[1:]`, which is wrong --
    `sys.argv[0]` is the script path, excluded from the `[1:]` slice the stub script actually
    writes; (2) the timeout-path test hung past its own `subprocess.run(timeout=...)` because
    `capture_output=True`'s real pipes block on EOF, and the orphaned grandchild (left running
    since `taskkill.exe` isn't present on this Linux test host) inherits and holds those pipes
    open even after the direct `pwsh` child has exited -- fixed by redirecting to `DEVNULL`
    instead of a pipe for that one test, which doesn't block on EOF.
  - **CI flake found and fixed 2026-07-26, PR #390 gating-lane run (`conda-full`, run
    30226246284)**: `FastExit::test_arguments_forwarded_as_single_arguments_string` reported
    `"1|1"` (timed out) instead of `"0|0"` for a script that only writes a file and exits --
    the original `5000ms HP_INSTALLER_TIMEOUT_MS` window was too tight under real Windows
    CI-runner contention, the exact same flake class already fixed once for
    `HP_FAILFAST_PROBE_MS` (widened 5000ms->10000ms; see `docs/agent-lessons-learned.md`'s
    "Fail-fast probe window vs. the ~30s hard-kill cap" entry). Widened all four `FastExit`/
    `ResultPathOverride` call sites from 5000ms to 30000ms and the outer `_run_installer`
    `wait` default from 10s to 45s (to stay comfortably above the new 30s inner ceiling) --
    costs nothing in the normal case, since `WaitForExit` returns as soon as the child exits,
    not after the full window; it only adds headroom against a slow-starting process on a
    loaded runner. Unrelated to this PR's own `!cancelled()`/`always()` scope; a pure
    pre-existing timing-flake fix surfaced by watching the gating lane.

- **Tooling pass, owner-requested 2026-07-25 ("Update check delimiters to catch the rem space...
  see if there are any other lessons learned that can be baked into tools... expand the tools
  and agents.md"), directly following the PR #380 rem-comment CI catch.** Three concrete
  deliverables plus one honest bookkeeping fix:
  - **`tools/check_delimiters.py` gained `_check_bat_rem_comment_spacing`**, a new heuristic
    (matching the file's existing `# derived requirement:` convention) that flags any
    `.bat`/`.cmd` line whose first token starts with `rem` immediately followed by a non-
    whitespace character -- exactly the pattern that caused the PR #380 near-miss (see
    docs/agent-lessons-learned.md's "`rem` needs a space after it" entry). Verified it fires on
    a synthetic reproduction of the exact original bug and produces zero false positives against
    the real `run_setup.bat`. 4 new tests in `tests/test_check_delimiters_import.py`.
  - **New `tools/sync_payload.py`**: formalizes the "read run_setup.bat as bytes, build the
    candidate in memory, diff-verify exactly one line changed, only then write" safe procedure
    (previously hand-rolled via one-off `python -c` snippets every time) into a reusable,
    defensively-verified tool -- refuses to write if the target `set "HP_VARNAME=..."` line isn't
    found exactly once, if any OTHER line would change, or if the CMD 8191-char budget would be
    exceeded (without `--force`). 10 tests in `tests/test_sync_payload.py`, all against synthetic
    `.bat` files (never the real `run_setup.bat`). Dogfooded against the real repo (round-tripped
    a deliberate corruption of `HP_PYPROJ_DEPS` back to the byte-identical correct state) before
    committing. `docs/agent-lessons-learned.md`'s "Embedded Helper Update Workflow" and the
    original near-miss entry both updated to point at it as the required method going forward.
  - **New `tools/run_sanity_sweep.sh`**: runs CLAUDE.md's "Mandatory Sanity Checks" block (a
    block copy-pasted by hand dozens of times across this session alone) as one command with a
    clear per-check pass/fail summary. Deliberately does NOT auto-install missing tools
    (`pwsh`/`actionlint`/`yamllint`/`pyflakes`) -- installing system packages is a real,
    side-effect-having action a sweep script should not take silently; a missing tool is reported
    as a failed check pointing back to AGENTS.md's install instructions. Verified against both a
    clean pass (real repo, all 9 checks OK) and a genuine failure (a synthetic broken-Python fake
    repo, confirmed non-zero exit and correct FAIL reporting per check) before relying on it.
  - **Two entries from commit `17c483c` (the original PR #380 rem-comment docs writeup) were
    discovered to be completely missing from `main` and had to be restored.** Root cause: that
    commit was made LOCALLY but never pushed before the turn ended (a `ScheduleWakeup` call was
    made without a preceding `git push`); when the next turn ran
    `git checkout -B <branch> origin/main` to start slice 2, the local-only commit was silently
    discarded (this is expected, correct git behavior for `checkout -B` -- the loss was a process
    error, not a git bug). Found only by chance, while trying to update the very entries this
    pass was already updating and discovering they didn't exist. Restored both the
    `docs/agent-lessons-learned.md` entry (corrected in the process -- it originally said no
    local tool could catch this; that's no longer true now that `check_delimiters.py` does) and
    the `CLAUDE.md` Closed Backlog addendum, with a note on both explaining the loss and recovery
    so a future reader isn't confused by the discrepancy between the commit history and the
    restoration date. Added a new AGENTS.md rule ("Push every commit before it can be lost") to
    reduce the odds of a repeat.

- **`pyproj_deps.py`'s regex-fallback TOML parser could silently truncate a dependency list if a
  comment inside the `dependencies = [...]` array contained an unquoted `]`** (closes Active
  Backlog item 13). The char-walk loop treated any unquoted `]` as end-of-array with no
  comment-awareness, so a line like `"requests",  # supports array syntax e.g. [1,2]` inside the
  array had its comment's own `]` misread as the array's real closing bracket, silently dropping
  every dependency listed after that line (exit 0, no error surfaced). Fixed by adding a `#`
  branch to the char-walk: outside of a quoted string, `#` now skips to the next `\n` (or end of
  input) before continuing, matching TOML's own comment syntax (comments run to end of line and
  cannot appear inside a string -- confirmed the fix doesn't need to special-case `#` inside a
  string, since the existing quote-handling branch already consumes to the closing quote before
  this new branch is ever reached). Re-synced `HP_PYPROJ_DEPS`'s embedded payload (2346-char
  margin under the CMD 8191-char budget, comfortable). Two new tests in
  `tests/test_pyproj_deps.py`'s `RegexFallbackPath` class: the exact backlog-described scenario
  (comment-with-bracket inside the array, previously-dropped dependency now correctly captured),
  and a companion case confirming a `#` genuinely inside a quoted string (e.g. an environment
  marker like `"pkg; marker == 'a#b'"`) is still treated as ordinary string content, not
  mistakenly read as a comment start. 18/18 tests passing (up from 16), including `PayloadSync`.

- **Retry/loop-bound audit across `run_setup.bat` (owner-requested, "check for infinite or too
  many loops in bootstrapper like retries"), 2026-07-25 -- came back clean, with two real
  no-timeout findings unrelated to loops.** A dedicated research agent inventoried every
  goto-based retry/cascade mechanism in the file (REQ-022 conda create/bulk-install retry, REQ-013
  connectivity checks, the embed-tier download/swap retries, venv creation retry, the Miniconda
  AllUsers->JustMe fallback, the `--hidden-import` auto-recovery loop, the REQ-009 provider
  cascade, the corrupt-conda self-heal, the REQ-024 lock acquire/stale-evict) and confirmed EVERY
  ONE has a hard, provably-reachable cap (a counter incremented on a line always reached before
  its check, or a "tried" flag set unconditionally with no code path ever clearing it) -- this
  codebase's prior hardening passes (see the many "Provider-cascade dispatch is goto-based on
  purpose" / "No-loop guarantee" entries already in this file and docs/agent-lessons-learned.md)
  have genuinely eliminated the counter-bypass bug class they were designed to catch. No new fix
  needed for the loop-bound question itself.
  - **Two real findings surfaced, both about a DIFFERENT hazard class (single blocking calls with
    no timeout, not loops) -- one fixed, one deferred with reasoning.** (1) The NI-VISA installer
    download (`curl` at `run_setup.bat` ~line 1571, plus its PowerShell `Invoke-WebRequest`
    fallback) was the ONE download in the entire file missing the `--retry 3 --retry-delay 5
    --max-time 120` pattern every sibling download (uv/Miniconda/get-pip/embed) already carries --
    a stalled connection (e.g. a captive-portal network that completes the TCP handshake but never
    finishes the HTTP response) could hang the whole bootstrap indefinitely. Fixed by adding the
    same flags to the curl call and `-TimeoutSec 120` to the PowerShell fallback, matching the
    established sibling pattern exactly. (2) The three `start "" /wait` external-installer
    launches (NI-VISA installer, Miniconda AllUsers, Miniconda JustMe) have NO process-level
    timeout at all, unlike the deliberately-wrapped user-code launches elsewhere in this file
    (`.NET Process` + `WaitForExit(ms)` + `Kill()`). **Not fixed in this pass, deliberately**: these
    are REAL installer processes, not a stuck user script -- force-killing a Miniconda/NI-VISA
    installer mid-write risks leaving a genuinely corrupted, half-installed target directory
    (registry entries written but files missing, or vice versa), a materially worse outcome than
    the installer simply hanging. A correct fix needs real design work (e.g. detecting a stalled
    install and telling the user to intervene, rather than force-killing it), not a mechanical
    copy of the existing Kill()-after-timeout pattern. Logged as a new Active Backlog item with
    this reasoning attached so a future pass doesn't reach for the wrong fix shape.

- **PID display for stuck user programs (owner-requested), 2026-07-25 -- a deliberately simpler
  and safer alternative to process-group Ctrl+C isolation.** Follow-up to this session's earlier
  Ctrl+C research (see the Known Findings-style writeup in this session's own chat history):
  Ctrl+C broadcasts `CTRL_C_EVENT` to the ENTIRE console process group by default (confirmed via
  Microsoft's own docs), so a user pressing it to stop a stuck program would also risk killing
  `run_setup.bat` itself and `cmd.exe`'s own "Terminate batch job (Y/N)?" prompt -- making it
  fundamentally unsuited to "stop just my program" without real process-group-isolation
  engineering (P/Invoke `CREATE_NEW_PROCESS_GROUP`, `SetConsoleCtrlHandler`), which was assessed
  as disproportionate and left unbuilt.
  - **The chosen fix instead: print the real Windows Process ID and point the user at Task
    Manager's "End Task."** `TerminateProcess` (what Task Manager's End Task calls) targets a
    single PID directly -- it is NOT a console-signal broadcast, so it surgically kills only the
    stuck program, never touching `cmd.exe`/`powershell.exe`/the bootstrapper itself. This
    requires zero new isolation machinery (no P/Invoke, no signal handlers) since the PID is
    already sitting in the existing `$p` (`System.Diagnostics.Process`) object at both of this
    file's "never kill the process ourselves" launch points.
  - Added `Write-Host "[INFO] Process ID $($p.Id). If it seems stuck: Task Manager > Details tab >
    find this PID > End Task (this window stays open)."` immediately after `$p.Start()` in both
    `tools/exe_smokerun.ps1` (the primary fresh-build verification run -- the "activity-aware"
    kill from Requirement 3 means once output starts, this becomes genuinely unbounded) and
    `tools/failfast_probe.ps1` (covers the cached-EXE-reuse fast path, the no-EXE interpreter run,
    and the elective postexec-checkpoint second run -- all of which never kill at all past their
    classification window). **Deliberately `Write-Host`, not `[Console]::Out.Write`**: unlike the
    per-chunk child-output passthrough (which must avoid an auto-appended newline since chunks
    arrive at arbitrary boundaries), this is one complete, bootstrapper-generated line -- verified
    empirically (real `pwsh` runs) that it never lands in `~run.out.txt`/`~run.err.txt` (the files
    that specifically capture the CHILD's own output), so it cannot be mistaken for the user's
    program output or contaminate anything downstream that reads those files.
  - **Both payloads have the tightest CMD line-length budgets in the file** (per the existing
    table in this doc); the message was written to be maximally compact while still actionable,
    landing at 145/151-char margins after the addition -- tight but workable, verified via the
    established `base64.b64encode(...)`-length-measurement method.
  - **A real, pre-existing test bug was found and fixed while verifying this, not caused by this
    change**: `tests/test_failfast_probe.py`'s `NoNewlinePromptVisibility` test assumed the FIRST
    chunk read from the child process's stdout would be the child's own prompt text -- true before
    this change (nothing printed before the child), but now the new PID line is genuinely the
    first thing written. Fixed by having the test accumulate reads until the prompt substring
    appears (matching the pattern the same test already used for its own second phase), rather
    than assuming any single read IS the complete answer -- this is a more correct test regardless
    of the PID-message change, since assuming a single `os.read()` call returns exactly one
    logical unit of output was never guaranteed by the underlying pipe semantics to begin with.
  - 4 new regression tests (2 per file): the PID line appears with a real positive numeric PID and
    mentions "Task Manager"/"End Task", and the PID line never contaminates the captured output
    file. All existing tests re-verified passing (22/22 combined across both files, including
    `PayloadSync`).

- **`dep_check.py` name normalization (PEP-503-style): the dep-check fast-path skip could
  false-negative on separator-style mismatches**, another finding from the 2026-07-25 Python
  helper edge-case research. `parse_lock`/`parse_reqs` only `.lower()`ed extracted names, with no
  `-`/`_`/`.` folding -- conda-forge and PyPI sometimes spell the same logical package with
  different separators for the same name (e.g. `typing_extensions` in a conda lock vs.
  `typing-extensions` in pipreqs output), which would look "missing" from the lock on every run,
  forcing an unnecessary reinstall and defeating the fast path's whole purpose (not a
  correctness break -- the reinstall is idempotent -- just wasted time on affected package
  names). Fixed with a small `_norm()` helper (`re.sub(r"[-_.]+", "-", name).lower()`, PEP 503's
  own normalization rule) applied consistently in both functions. `tools/dep_check.py` is an
  already-promoted canonical source with `PayloadSync`; margin was comfortable (4604 chars
  before, 4000 after). 5 new tests in `tests/test_dep_check.py` (unit-level normalization in
  both functions, a repeated-separator collapse case, and two `main()`-level end-to-end
  regressions proving the fast path now correctly skips across a hyphen/underscore and a
  hyphen/dot mismatch) -- 21/21 passing (up from 16).
  - **A related agent finding -- adding PyQt5/PySide6 to `tools/collect_submodules.py`'s
    `DYNAMIC_PKGS` curated set, to fix the well-known "could not find or load the Qt platform
    plugin" PyInstaller runtime crash -- was investigated and NOT implemented, because it does
    not actually fix that problem.** Read `collect_submodules.py`'s own module docstring
    carefully before acting: `--collect-submodules` collects a package's PYTHON submodules
    (the exact gap sklearn/matplotlib/scipy/plotly genuinely have -- dynamically-dispatched
    Python code PyInstaller's static tracer can't see). Qt's platform-plugin loading is a
    completely different, NATIVE plugin-loading mechanism (DLLs, not Python submodules) that
    `--collect-submodules` has no ability to address at all -- PyInstaller's own bundled
    PyQt5/PySide6 hooks (or `--collect-data`) are the actual correct fix for that specific
    crash, a mechanism this file doesn't touch. Adding PyQt5/PySide6 here would have bloated
    GUI-app EXEs (a large framework) without fixing the real issue the finding was aimed at --
    a case where verifying an agent's suggestion against the actual mechanism it proposes using
    caught a misdiagnosis before it shipped.

- **`HP_TEST_JUSTME_FALLBACK` removed as vestigial dead test-scaffolding**, found by a
  background research agent auditing `run_setup.bat` against AGENTS.md's own "Branch coverage
  policy" (every branch needs a CI test). Confirmed via a repo-wide grep that no test file
  anywhere referenced this flag; it sat in `:try_conda_install` as a THIRD, redundant way to
  reach `:tci_justme` (skip straight to the JustMe Miniconda install), alongside the genuine
  elevation-check failure and the already-tested `HP_TEST_NOT_ELEVATED` flag (covered by
  `tests/selfapps_justme.ps1`) -- both of which already reach the exact same destination with
  real coverage. Rather than build a redundant test for a flag that added no coverage value
  beyond what `HP_TEST_NOT_ELEVATED` already provides, removed the flag entirely. `AGENTS.md`'s
  own "Branch coverage policy" section cited this flag by name as its example -- updated to cite
  `HP_TEST_NOT_ELEVATED` instead, a still-live flag with real test coverage.
  - **Three sibling findings from the same branch-coverage audit were NOT acted on in this pass,
    logged as new Active Backlog items instead**: `:tci_both_failed` (both AllUsers and JustMe
    Miniconda install fail -- no `HP_TEST_*` hook exists to force this deterministically),
    the hidden-import auto-recovery exhaustion WARN line (no test drives the loop to its 3-attempt
    cap without ever succeeding), and the `PVW_CONDA_EXE` super-user-override corrupt-conda path
    (`:corrupt_override_exit`, distinct "fix manually" messaging never exercised by
    `tests/selftest.ps1`'s existing corruption scenarios, which never set `PVW_CONDA_EXE`). All
    three are real, reachable production branches with zero CI coverage, but each needs a new
    `HP_TEST_*` hook plus a new or extended selfapps scenario -- real, if modest, engineering
    investment better sequenced as its own dedicated pass than rushed alongside this session's
    other fixes. See Active Backlog for the full reasoning per item.

- **Two more findings from the same 2026-07-25 deep research pass, both in the REQ-027/AV-Safe
  Build Path area** -- a background research agent specifically tasked with finding interaction
  gaps between the newest, least-battle-tested features (live-tee, argv passthrough, honest
  messaging, the elective second/optimized-build runs) found two real, independently-verified
  bugs:
  - **`HP_NOEXE_VERIFY_FAILED` was never cleared on success, unlike its sibling
    `HP_EXE_VERIFY_FAILED`.** `:smokerun_ok` explicitly clears `HP_EXE_VERIFY_FAILED` on a clean
    EXE run; both call sites that set `HP_NOEXE_VERIFY_FAILED` (the legacy and probe branches of
    `:verify_no_exe_interpreter`/`:verify_no_exe_probe`) only ever SET it on failure, never
    cleared it on success. Since the variable is a process-global initialized once at the top of
    the file, a stale `1` from an earlier REQ-009 cascade tier's failed no-EXE run could in
    principle survive into a later tier's genuinely successful run (requires `HP_SKIP_EXE_SMOKERUN`
    plus a cascade spanning a failing-then-succeeding tier -- narrow, but real, and directly
    falsifies the flag's own code comment claiming it mirrors `HP_EXE_VERIFY_FAILED`'s behavior).
    Fixed by adding the matching clear on both success branches. No dedicated new CI test added
    (the trigger condition is narrow and hard to construct deterministically without a purpose-
    built multi-tier-cascade fixture) -- consistent with this repo's established practice of not
    building speculative test scaffolding for a narrow, low-frequency correctness path; flagged
    here for a future dedicated pass if this path's real-world trigger rate ever justifies it.
  - **`:offer_optimized_build`'s internal build-verify launch never forwarded `HP_APP_ARGS`, and
    this doc's own prior reasoning for treating that as intentional (grouped with
    `:hidden_import_recover`'s unrelated omission) did not actually hold for this call site.**
    See `docs/agent-interconnect.md`'s "AV-Safe Build Path requirement 9" section for the full
    fix and the corrected "Argv passthrough escape hatch" text -- in short: unlike
    `:hidden_import_recover`'s repair-check-on-an-already-working-build, this call site verifies
    a BRAND-NEW, never-before-run Nuitka binary, so any program requiring launch arguments to
    even start would always fail this check regardless of whether the build itself was fine.
    Fixed by having the inline PowerShell `-Command` read `$env:HP_APP_ARGS` (PowerShell's own
    inherited-environment access) rather than having cmd.exe substitute the batch variable
    directly -- `HP_APP_ARGS` contains literal embedded double-quotes per token, which would have
    corrupted the `-Command` argument via the same quote-parsing hazard already documented in
    `docs/agent-lessons-learned.md` for `HP_FAILFAST_PROBE`'s inline-vs-emitted-`.ps1` history.
  - **A third finding from the same agent (cascade consent granted before the current tier's own
    postexec offers fire, so a user can be asked to build/rerun a soon-to-be-discarded EXE) was
    investigated but NOT fixed in this pass** -- the sequencing is real (confirmed via direct
    tracing: `:warnfix_cascade_detect`/`:cascade_consent_gate` run before `:run_exe_smokerun`/
    `:run_postexec_checkpoint`/`:offer_optimized_build` within the same build attempt), but a
    correct fix requires either reordering when cascade consent is asked relative to postexec
    offers, or gating the offers on `HP_CASCADE_APPROVED` -- a genuine design decision with
    UX tradeoffs (e.g. does the user still want to see how the CURRENT build performs even
    though it's about to be superseded?) that deserves its own dedicated, reviewed pass rather
    than a rushed fix folded into an unrelated research sweep. Logged as a new Active Backlog
    item with the full reasoning preserved.

- **`HP_PARSE_WARN` TRANSLATIONS table: 12 new import-name-to-package mappings**, second finding
  from the same 2026-07-25 deep research pass (see the sibling entry below for the pass's
  headline finding). A background research agent flagged several common import/package-name
  mismatches missing from the warnfix repair table; each was independently verified (correct
  conda-forge/PyPI package name, real mismatch) before adding. New entries: `win32com`,
  `win32gui`, `win32file`, `win32process`, `win32event`, `pywintypes`, `pythoncom`, `winerror`
  (all -> `pywin32` -- the table previously only covered `win32api`/`win32con`, but COM
  automation via `win32com.client` and other common pywin32 usage patterns are at least as likely
  in a beginner Windows-automation script), `pptx` -> `python-pptx` (direct analog of the
  existing `docx` -> `python-docx` entry), `skimage` -> `scikit-image` (direct analog of the
  existing `sklearn` -> `scikit-learn` entry), `Cryptodome` -> `pycryptodome` (pycryptodome's own
  dedicated import namespace, used specifically to avoid pycrypto/pycryptodome conflicts -- the
  table already had `Crypto` -> `pycryptodome` for the other import spelling), and
  `zmq` -> `pyzmq`. `tools/parse_warn.py` is an already-promoted canonical source with
  `PayloadSync` (`tests/test_parse_warn.py::ParseWarnPayloadSync`), so this was a normal
  edit-reencode-verify cycle, not a payload-promotion project -- margin was comfortable (2603
  chars before, 2151 after). `TranslationTableCompletenessTest` (an existing guard requiring
  every `TRANSLATIONS` key to have a dedicated test) forced -- correctly -- a matching test method
  and `_TESTED_KEYS` entry per new mapping; all added. 12 new tests, 55/55 passing in
  `tests/test_parse_warn.py` (up from 43).

- **Deep research/review pass, owner-requested ("general research refinement and code review...
  shoring up and checking if things are really the way they need to be... burn cheap promo time
  this week"), 2026-07-25.** Ran three parallel background research agents (run_setup.bat branch
  coverage, Python-helper edge cases, CLI-interactive-verification feature interactions) plus
  independent direct-code-tracing investigation. All findings independently re-verified before
  acting, per this repo's established practice -- see the sibling entries below for the individual
  fixes; this entry covers the single highest-value finding from the pass.
  - **`~prep_requirements.py`'s heuristic dependency-augmentation output (REQ-005.8: pandas,
    sqlalchemy, requests, matplotlib, cryptography/pycryptodome rules) was silently dead for
    every non-conda provider -- uv/venv/system/embed, the DEFAULT since the REQ-009 uv-first
    reorder -- confirmed via direct tracing, not assumption.** The helper writes two files:
    `~reqs_conda.txt` (genuinely consumed, by `:conda_bulk_install`) and `~reqs_pip.txt` -- which,
    confirmed via `grep -rn "reqs_pip" run_setup.bat tests/`, is **written but never read anywhere
    else in the entire repo**. Every pip-based install branch in `:after_env_mode_selection`
    (conda's own "pip gap fill", venv, uv, embed) installs from `requirements.txt` directly,
    unaugmented -- confirmed by reading each branch's exact command
    (`"%HP_PY%" -m pip install -r requirements.txt` / `uv pip install ... -r requirements.txt`).
    This means a pandas+`pd.read_excel()` app bootstrapped via the now-default uv path never got
    `openpyxl`/`xlsxwriter` installed by this mechanism at all -- exactly the runtime-dependency
    class (CLAUDE.md's own "Dependency Discovery" section) this heuristic exists to catch, silently
    not firing for most real users. A prior agent's own comment in
    `tests/selfapps_pep723_writeback.ps1` (found while investigating) had already partially
    diagnosed this for the `requests->certifi` rule specifically and correctly judged it harmless
    THERE ONLY because `certifi` happens to already be a real transitive dependency of `requests`,
    so pip/uv installs it anyway regardless of the heuristic -- that reasoning does NOT extend to
    `openpyxl`/`xlsxwriter` (neither is a `pandas` dependency; both are optional, lazily-imported
    Excel-engine packages pandas' own metadata never declares) or `pymysql` (not a `sqlalchemy`
    dependency; a DB-driver choice sqlalchemy is deliberately agnostic about) -- both are genuine,
    silently-unfixed gaps for non-conda providers before this fix.
  - **A second, independent bug was compounding in the same code and is fixed by the same
    change**: the `matplotlib->tk` rule's `pip_specs.append('tk')` line. Researched (not assumed)
    whether `pip install tk` fails cleanly: it does not -- there IS a real, unrelated third-party
    PyPI package literally named `tk` (confirmed via web search), so this heuristic would have
    silently installed the WRONG package while giving the false impression the Tk-backend
    dependency was handled, had `~reqs_pip.txt` ever been wired up naively without also fixing
    this. `tk` is correctly conda-only (it maps to the real Tcl/Tk system libraries via
    conda-forge, with no correct pip equivalent at all) -- removed `pip_specs.append('tk')`
    entirely; `conda_specs.extend(format_line('tk', []))` (the correct, still-needed path) is
    unchanged.
  - **Fix**: after the six heuristic rules run, `main()` now additively merges any package
    genuinely NEW to `pip_specs` (tracked via a pre-heuristics length marker, `n0 = len(pip_specs)`,
    then `added = pip_specs[n0:]`) back into `requirements.txt` itself -- the one file every
    provider's install step already reads, so no `run_setup.bat` install-branch code needed to
    change at all. Idempotent by construction: a second run re-reads the now-augmented
    `requirements.txt`, so `names_lower` already contains the added package and the corresponding
    `if 'X' in names_lower and 'Y' not in names_lower:` guard correctly skips re-adding it --
    exactly mirroring the established idempotent-additive-merge pattern already used by
    `tools/autopep_merge.py` (REQ-005.12) and `tools/pep723_writeback.py` (REQ-005.11), just without
    a shared helper (this payload has no canonical `tools/` source, see below).
  - **This payload's CMD 8191-char line-length budget was the tightest in the whole file
    (188-char margin per the existing table in this doc) and the fix initially blew it by 48
    chars.** Recovered margin by finding and removing a second, independent piece of dead code in
    the same file: `normalize_specifiers()`, a fully-defined function with zero call sites anywhere
    in the file (confirmed via a call-site grep of every function in the module) -- its removal
    alone recovered enough space to land the fix with a healthier 304-char margin than the
    ORIGINAL (pre-fix) payload had, a net improvement in future edit headroom despite adding real
    functionality. Verified via the same `base64.b64encode(...)`-length-measurement method this
    doc's own "CMD.EXE 8191-Character Line Limit" section already documents.
  - **Deliberately NOT promoted to a canonical `tools/prep_requirements.py` source file with
    `PayloadSync` in this pass**, unlike the 6 other payloads already promoted -- this payload's
    extraordinarily tight budget makes even a single-line header comment a real, avoidable risk
    (a `# canonical source: ...` pointer line would cost real margin that a future functional
    edit might need more), and mid-way through this exact fix a careless verification script
    accidentally truncated `run_setup.bat` to zero bytes (caught immediately via `git status`/
    `wc -l`, restored losslessly from the last commit with zero data loss -- see
    `docs/agent-lessons-learned.md`'s new entry on this near-miss) -- a second reminder that this
    file deserves extra care, not additional edit surface, until a dedicated pass can also address
    the budget itself (e.g. trimming other helper functions, which was NOT attempted here to keep
    this fix's own diff minimal and reviewable). Tracked as a new Active Backlog item.
  - Five new regression tests in `tests/test_heuristics.py` (`TestRequirementsWriteback`): the
    pandas rule's additive writeback, idempotency across two runs, `tk`'s exclusion from
    `requirements.txt` specifically (not just from `~reqs_pip.txt`), the kill-switch leaving
    `requirements.txt` untouched, and an unrelated package (`flask`) leaving it untouched too. All
    20 tests in the file (15 pre-existing + 5 new) pass with zero regressions.


Items completed and shipped:

- **Multi-agent parallel bug-hunt pass, requested directly by the owner ("general research
  refinement and code review... shoring up and checking if things are really the way they need to
  be"), 2026-07-24.** Two parallel research-only agents (`run_setup.bat` itself; CI workflow +
  test infrastructure) swept the codebase for new bugs beyond what earlier passes had already
  found. Every finding was independently re-verified by direct code tracing before being acted on.
  - **8 `selfapps_*.ps1` files never propagated their computed `$pass` to a process exit code --
    a NEW instance of the exact bug class already found and fixed twice before (3 files, then
    separately `tests/selftest.ps1`, per the earlier Closed Backlog entries).** A fresh sweep found
    `selfapps_contract_uv.ps1`, `selfapps_entry.ps1`, `selfapps_envsmoke.ps1`,
    `selfapps_pandas_excel.ps1`, `selfapps_pipgap.ps1`, `selfapps_reqspec.ps1`, and
    `selfapps_runtime_writeback.ps1` all missing `if (-not $pass) { exit 1 }; exit 0` at the end --
    confirmed via `grep` that none contained any final exit statement (a few had only mid-file
    `exit 0` skip-guards for non-Windows hosts or missing conda, all writing `pass=$true` rows
    only, genuinely safe as unconditional exits). Four of these files (`entry`, `envsmoke`,
    `reqspec`, `runtime_writeback`) run unconditionally in the GATING `real`/`conda-full` lanes
    with no `continue-on-error`, meaning a real regression in entry selection, env-smoke
    verification, requirement-spec translation, or runtime.txt write-back could compute
    `pass=$false`, write it correctly into the NDJSON row -- and the step, job, and PR check would
    still report green. **`selfapps_pandas_excel.ps1` had the more severe variant already seen
    once before in `reqspec.ps1`'s own conda-not-found branch**: its `HP_FORCE_CONDA_ONLY -eq '1'`
    branch (the conda-full gating lane, where conda genuinely missing IS a real failure) writes
    six `pass=$false` NDJSON rows and then unconditionally `exit 0`s -- and `reqspec.ps1`'s own
    structurally identical conda-not-found branch (line 347-353, same `HP_FORCE_CONDA_ONLY -eq '1'`
    condition, same pattern of real `pass=$false` rows via `Write-ReqspecRows`) turned out to have
    the SAME gap, caught in a follow-up self-check rather than the original sweep, and fixed the
    same way. **A follow-up, targeted grep pass (files with zero `exit 1` occurrences anywhere,
    run after the first 7 were fixed) found an 8th instance the two research agents both missed:
    `selfapps_single.ps1`** (REQ-002, `entry.single.direct`/`helper.invoke`/`pipreqs.run`/
    `entry.expected` rows) -- unconditional `exit 0` at end of file with zero `exit 1` anywhere,
    despite four call sites that can write `pass=$false`. Lower real-world severity than the other
    7 (this file's own header docstring notes it's gated on `pyFiles==1`, which the bootstrapper
    repo's own multi-file CI runs never satisfy -- so this repo's CI has likely never actually
    exercised the buggy branch -- but the file is an explicit template "In consumer repos it checks
    the entry selection breadcrumbs when exactly one Python file is present," where the gap is
    real). Fixed via the identical central-choke-point pattern: each file's `Write-NdjsonRow`
    function now sets a script-scoped `$script:AnyRowFailed` flag whenever a row's `pass` is
    `$false`, and every exit site (final, plus the genuinely-unsafe mid-file ones in
    `pandas_excel.ps1` and `reqspec.ps1`) checks it -- chosen over hand-deriving each file's own
    "real" aggregate pass condition, since `reqspec.ps1`'s own ingest rows use locally-scoped pass
    variables that are NOT folded into its `$overallPass`, making a per-file manual aggregation
    riskier to get right than the already-proven central-tracking mechanism. This pass's own
    lesson: a grep for "zero `exit 1` occurrences despite `pass=$false` literals present" is a
    cheap, mechanical way to re-run this exact check in the future without needing a fresh agent
    sweep -- worth remembering as the go-to verification method if this bug class is ever
    suspected to have a 9th instance.
  - **`tests/harness.ps1`'s `$allowedStates` for the `bootstrap.state` check was missing
    `'embed_env'`** -- the state value `:try_embed_fallback` (REQ-009 Tier 5) sets on a successful
    embed-tier fallback, confirmed present in `run_setup.bat` alongside the already-allowlisted
    `venv_env`/`degraded_env` sibling states. Since the provider chain is
    `uv -> conda -> embed -> venv -> system`, a genuine (non-test-forced) double failure of uv and
    conda in the `real` (gating) lane would legitimately land here -- and would have been reported
    as a `harness.ps1` failure despite being correct, designed fallback behavior, exactly mirroring
    the already-allowlisted `venv_env`/`degraded_env` cases. Fixed by adding it to the allowlist.
  - **The warnfix-triggered PyInstaller rebuild (`run_setup.bat`, inside the `HP_WARNFIX_NEEDED`
    block) had zero failure handling, unlike its sibling original-build call a few dozen lines
    earlier.** See `docs/agent-interconnect.md`'s "AV-Safe Build Path Tier A and hidden-import
    auto-recovery" section for the full trace, failure scenario, and fix (mirrors the original
    build's `if errorlevel 1 (...) else if not exist ... (...) else (...)` shape and
    `HP_BOOTSTRAP_STATE=error` handling, deliberately without a `:try_nuitka_tier_a` retry; also
    clears `HP_NUITKA_FALLBACK_USED` on a genuine PyInstaller rebuild success so
    `:hidden_import_recover`'s existing Nuitka-skip guard doesn't misfire afterward). No dedicated
    CI test added -- flagged here as a candidate for a future dedicated test pass (a
    `HP_TEST_FORCE_WARNFIX_REBUILD_FAIL` hook mirroring the existing
    `HP_TEST_FORCE_PYINSTALLER_FAIL` pattern) if this path's real-world trigger rate ever
    justifies the investment; not built speculatively here, consistent with this repo's general
    bias against untriggered speculative work.
  - **Real bug in this exact fix, caught on the very first real Windows CI run (PR #380,
    2026-07-25): a `rem` comment split a hyphenated word across two lines, and the second line
    (`rem-nested failure path.`) was missing the space `rem` needs to be treated as a comment --
    cmd.exe ran it as a literal (nonexistent) command instead, leaving a nonzero errorlevel sitting
    right in front of the brand-new `if errorlevel 1` check this same fix added.** This made the
    check fire on every run, including fully successful ones -- confirmed via the real
    `~warnfix_bootstrap.log` from the failed CI run (downloaded directly via
    `mcp__github__actions_get`'s `download_workflow_run_artifact` method): PyInstaller had already
    produced the EXE successfully, and the only actual error was the stray
    `'rem-nested' is not recognized as an internal or external command` line. Fixed by keeping
    "already-nested" together instead of splitting it across two `rem` lines; confirmed via
    `grep -nP '^\s*rem\S' run_setup.bat` that no other line in the file has the same "rem
    immediately followed by a non-space character" pattern. See
    `docs/agent-lessons-learned.md`'s new "`rem` needs a space after it" entry for the full
    mechanism and a reusable grep-based check for future multi-line `rem` comment edits.
    **This was originally documented here in commit 17c483c, but that commit was never pushed
    before the branch was reset for the next slice, silently discarding it -- restored 2026-07-25
    during a tooling/documentation pass that also formalized `tools/check_delimiters.py`'s
    `_check_bat_rem_comment_spacing` check (which now catches this exact class of bug locally,
    before any CI push) and `tools/sync_payload.py` (which would have made the original mistake
    structurally harder to repeat, though it doesn't guard against an unpushed commit).**
  - **Investigated and found NOT a new issue, no action**: the `real`-lane review agent's other
    observations (a loose substring match in `selfapps_pyinstaller_fail.ps1`'s `$testHookFired`
    clause, two cache-lane steps still missing `continue-on-error`) were both judged low-impact
    (the loose match is ANDed with 3 other specific assertions so the test as a whole isn't
    tautological; the cache-lane gap sits right before a step that already has `if: always()`) and
    left for a future pass rather than expanding this one's scope further. The `run_setup.bat`
    review agent's broader sweep (parse-time `%VAR%` freezing, fallback-tier state consistency,
    unquoted risky `:log`/`echo` values, `move`/`rd` swap verification, guaranteed-vs-assumed-set
    variables, and the newest REQ-026/REQ-027/activity-aware-kill code) found the codebase
    consistently applying its own already-documented defensive patterns everywhere else traced,
    including a specific check of whether `HP_NOEXE_VERIFY_FAILED`/`HP_FASTPATH_RUN_FAILED` could
    go stale across a REQ-009 provider-cascade re-entry (confirmed they cannot, since
    `HP_CASCADE_APPROVED` is unconditionally cleared at the top of `:provider_cascade` on every
    re-entry) -- no further findings surfaced there.

- **CLI-args/stdin-interactive support, P2 (honest ambiguous-exit messaging) -- final slice,
  `docs/plan-cli-interactive-verification.md`'s plan is now FULLY SHIPPED (P0, P1, P2 all
  complete).** Scope was narrowed from the plan's literal wording during implementation: the
  original sketch suggested a NEW "let us try a deeper dependency-resolution pass?" prompt at the
  final `[STATUS]` line, but tracing the actual code flow found this mechanism already exists and
  fires EARLIER, at build time (`:warnfix_cascade_detect` + `:cascade_consent_gate`, the REQ-009
  provider cascade) -- re-offering it post-hoc at the final status line would be redundant and
  architecturally awkward (it would need to re-enter build/dependency-install logic from a point
  that currently only prints and exits). Documented this scope decision in both
  `docs/plan-cli-interactive-verification.md` (Open Question 3, now marked RESOLVED) and
  `docs/agent-interconnect.md` rather than silently deviating from the plan's wording.

  What P2 actually ships instead: two real, previously-undiscovered honesty gaps found by tracing
  what P0/P1 had already changed, both fixed with a new outcome-tracking flag apiece, no new
  consent prompts, no `~bootstrap.status.json`/exit-code changes -- messaging only.
  - **Gap 1**: `:print_no_exe_briefing` (the no-EXE postflight panel, shipped earlier this same
    day -- see the "No-EXE postflight briefing panel" Closed Backlog entry above) unconditionally
    claimed "your code ran successfully just now" regardless of whether the interpreter fallback
    run that immediately precedes it (`:verify_no_exe_interpreter`) actually exited 0 -- a real,
    pre-existing dishonest claim. Fixed with a new `HP_NOEXE_VERIFY_FAILED` flag (set in both of
    `:verify_no_exe_interpreter`'s branches -- the legacy/CI branch on a non-zero `HP_SMOKE_RC`,
    and the interactive fail-fast-probe branch the same way, noting that call site has zero
    `-1`/timeout ambiguity since `:run_failfast_probe` never kills, so `HP_SMOKE_RC` is always the
    interpreter's true final exit code once observed). `:print_no_exe_briefing` was rewritten with
    goto-based dispatch (mirroring `:print_postflight_briefing`'s own `:pfb_caveat` shape) into a
    new `:noexe_caveat` branch when the flag is set, replacing the false success claim with
    "NO STANDALONE .EXE -- AND WE CAN'T CONFIRM YOUR CODE RAN CLEANLY" and honest wording that
    points the user at running the program themselves.
  - **Gap 2**: the cached-EXE fast path (`:try_fast_exe`) had NO postflight signal at all -- beyond
    one WARN log line buried among other console output -- for the case where the fail-fast probe
    classifies a reused `dist\<env>.exe` as alive/healthy (so it is kept, never discarded/rebuilt)
    and it later exits non-zero. Fixed with a new `:print_fastpath_ambiguous_note` subroutine,
    called from `:success`'s dispatch only when `HP_FASTPATH_USED` AND `HP_FASTPATH_RUN_FAILED`
    are both set -- a plain informational print, never a consent gate, preserving the fast path's
    "zero friction for PROMPTS" design invariant (`docs/agent-interconnect.md`). Suggests deleting
    `dist\<env>.exe` and re-running for a fully fresh dependency check.

  **Neither panel claims to know WHY the run was ambiguous** (a bug in the user's own code vs.
  something this bootstrapper missed vs. an unresolved dependency) -- both are deliberately honest
  about that limit rather than attempting a diagnosis, which is what Open Question 3 asked and is
  now resolved by: P2 does not attempt to distinguish root causes, it only states the outcome
  honestly and points the user at the full output.

  Test coverage extends existing scenarios rather than adding net-new test files, matching this
  repo's established convention: `tests/selfapps_failfast_probe.ps1`'s existing "alive" scenario
  (already produces the exact "cached EXE kept, later exits non-zero" condition via a stub that
  sleeps 6s then exits 7) gained an assertion that the new fastpath-ambiguous-note text appears;
  `tests/selfapps_pyinstaller_fail.ps1` gained a third `PYI_FAIL_SCENARIO` value,
  `execfail_runtimefail` (both PyInstaller and the Nuitka fallback fail, AND the interpreter
  fallback that runs afterward also exits non-zero via a stub that prints then
  `sys.exit(3)`), wired into `real`/`conda-full` in `batch-check.yml`, asserting the new
  `:noexe_caveat` text appears instead of the false-success text -- reuses the existing
  `self.exe.build.xfail` NDJSON row id, matching the file's established multi-scenario-same-row
  pattern. `docs/agent-ndjson.md` updated to describe all three `PYI_FAIL_SCENARIO` values.

- **CLI-args/stdin-interactive support, P1 requirement 4 (argv passthrough escape hatch) --
  owner-approved next work after all of P0 shipped ("P1 and p2 at least look good enough to
  try", 2026-07-24).** `HP_APP_ARGS` is captured once, at the very top of `run_setup.bat` (right
  after `set "DEP_SOURCE=unknown"`), from `%2`-`%9` directly -- deliberately NOT via `shift`,
  since `%~1` (the entry file) is read directly by several later call sites in this file (the
  top-of-file UNC check, both `:determine_entry` call sites), and shifting would silently change
  what those later `"%~1"` reads see. This caps the feature at 8 extra arguments, a documented
  limitation, not a silent one. Each present token is individually re-quoted at capture time so a
  token containing spaces survives as one argv element to the target program.

  **Required changing `HP_PROBE_ARGS`'s own contract in `tools/failfast_probe.ps1`, not just
  wiring up new callers.** The script used to wrap WHATEVER was in `HP_PROBE_ARGS` in exactly one
  extra pair of quotes (`$si.Arguments = '"' + $rawArgs + '"'`) -- correct only for a single
  token (a path, possibly with spaces); wrapping a multi-token string the same way would collapse
  it into one literal argv element instead of several. Fixed by using `$rawArgs` verbatim as
  `$si.Arguments`, shifting the quoting responsibility to the caller (`run_setup.bat`). Every
  existing `HP_PROBE_ARGS` assignment site had to be re-audited under the new contract: the EXE
  fast-path probe (`:try_fast_exe_probe`) now sets it to `%HP_APP_ARGS%` alone (no entry-file
  prefix needed, the EXE is self-contained); the interpreter probe (`:verify_no_exe_probe`) and
  the post-execution checkpoint's second run (`:run_postexec_checkpoint`) both now set it to
  `"%HP_ENTRY%"%HP_APP_ARGS%` (the entry path explicitly re-quoted at the call site, since the
  script no longer does this implicitly). The two DIRECT invocation sites that never went through
  the probe helper at all (`:try_fast_exe`'s legacy/CI branch,
  `:verify_no_exe_interpreter`'s legacy branch) got `%HP_APP_ARGS%` appended straight to their
  command lines instead. `tools/exe_smokerun.ps1` gained a NEW variable, `HP_SMOKERUN_ARGS`
  (it never had any `Arguments` handling before -- the EXE smoke previously always ran with zero
  argv), using the same "caller provides a ready string" contract.

  **`:log` echoes UNQUOTED (documented in `docs/agent-lessons-learned.md`), so the one new log
  line this feature adds (confirming forwarding is active right after `:determine_entry`
  succeeds) is deliberately content-free** -- it never interpolates `%HP_APP_ARGS%` itself, since
  a user-supplied argument could legitimately contain `<`/`>`/`|`/`&` and corrupt the line the
  same way `%HP_ENTRY%`'s own already-documented "accepted risk" does at its 4 existing call
  sites.

  **Test-suite consequence: this REPLACED an existing test that had documented the OLD contract
  as correct, not just added new ones.** `tests/test_failfast_probe.py`'s
  `ArgsIsSingleArgumentOnly` class explicitly asserted that a multi-token `HP_PROBE_ARGS` was
  misparsed as one argument -- true before this change, actively WRONG after. Replaced with
  `ArgvPassthrough` (proves multiple pre-quoted tokens now forward as separate argv elements, and
  documents that an unquoted token containing a space is now the CALLER's responsibility to
  quote, not a script bug). A second, previously-passing test
  (`test_single_argument_path_with_spaces_quoted_correctly`) also needed a fix: it relied on the
  script's own old auto-quoting for an unquoted path with spaces, which now fails under the new
  contract -- fixed by having the test quote the path itself, matching production usage.
  `tests/test_exe_smokerun.py` gained its own `ArgvPassthrough` class; its existing test harness
  (launches `sys.executable` fed the test program via inherited stdin, with zero CLI args, to
  mimic a frozen EXE's own invocation shape -- see that file's module docstring) had no spare
  "script path" slot to attach extra CLI args to the normal way. Solved with CPython's own
  documented `python - arg1 arg2` form (a literal `-` as the script name means "read the program
  from stdin," with everything after becoming `sys.argv[1:]`), confirmed directly
  (`python3 - --foo "bar baz" < script.py` -> `ARGV:--foo|bar baz`) before relying on it in the
  test.

  **Documented in README's new `[REQ-026]` section and both postflight briefing panels**,
  including the practical 8-argument limit, the unsupported-embedded-quote limitation, and an
  explicit correction that forwarding does NOT persist into how a later plain double-click of the
  built EXE launches it (an early draft of the briefing text incorrectly implied it would be
  "baked into" future re-runs -- caught and fixed before shipping, since that would have been a
  materially misleading claim about what the feature actually does).

  **Deliberately out of scope, matching precedent already established for this class of
  decision**: the two internal, bounded repair/optimization verification loops
  (`:hidden_import_recover`'s own re-run, `:offer_optimized_build`'s internal verify launch) do
  NOT receive `HP_APP_ARGS` -- both are diagnostic checks against an already-confirmed-working
  build, not the user's primary run. (Later corrected: the optimized build's launch got the arguments in the same
  item, and the repair loop's start got them in Item 129, because the loop runs after a FAILED check run.) The `HP_CI_SKIP_ENV=1` CI-only test path
  (`:ci_skip_entry`'s system-Python launch) was also left out -- test infrastructure, not one of
  the plan's four named real launch sites, and CI has no interactive terminal to benefit from it
  anyway. See `docs/agent-interconnect.md`'s new "Argv passthrough escape hatch (REQ-026, P1)"
  section for the full call-site-by-call-site trace. P2 (honest ambiguous-exit messaging) is the
  one remaining un-started P0/P1/P2 slice from the plan.

- **CLI-args/stdin-interactive support, Finding 9 -- `ReadLineAsync()` line-buffering hid
  no-newline prompts from BOTH the live-tee and the activity-aware kill, found during a
  requested research/refinement pass and fixed the same day, with owner authorization
  ("if you think the raw character read is the fix then go for it and test locally and let CI
  confirm").** While reviewing the just-shipped requirement-3 work, confirmed empirically
  (standalone `pwsh` + Python repro, not assumption) that Python's canonical `input("prompt")`
  idiom -- the pattern this whole plan is built around -- writes its prompt WITHOUT a trailing
  newline by design, and `StreamReader.ReadLineAsync()` (the read primitive both
  `tools/failfast_probe.ps1` and `tools/exe_smokerun.ps1` used, per the just-prior
  `Register-ObjectEvent` fix) does not surface ANY text for a stream until it sees a full
  newline-terminated line. A child process writing `"Enter your name: "` and blocking on stdin
  produced zero completed reads for 2+ seconds even though the bytes were genuinely flushed and
  sitting in the OS pipe. Two real consequences: (1) a real user watching the console during
  verification would see nothing until AFTER blindly typing an answer, undercutting requirement
  1's whole stated goal; (2) `$sawOutput` (requirement 3's activity-aware kill flag, shipped
  hours earlier) inherited the same blind spot, meaning the 30s kill could still fire for the
  EXACT scenario requirement 3 was built to protect. The owner independently confirmed hitting a
  closely related symptom in their own code (progress dots not appearing until later when
  frozen into an EXE, fixed by an explicit flush) -- separately caused by Python's OWN writer-side
  buffering, not this bug, but the two together motivated a careful investigation of the actual
  reading mechanism rather than assuming it was already correct.

  **Fix**: replaced `ReadLineAsync()` with `StreamReader.ReadAsync(char[], int, int)` chunk reads
  on a 4096-char buffer in both helper scripts (same single-read-in-flight polling shape the
  `Register-ObjectEvent` fix already established -- only the read primitive changed).
  `[Console]::Out.Write($chunk)`/`[Console]::Error.Write($chunk)` (no auto-newline) replace
  `Write-Host`/`WriteLine`, since chunks now arrive at arbitrary boundaries; EOF became a
  0-length read instead of a null result. Verified the fix empirically before touching
  production code (a no-newline prompt became readable in single-digit milliseconds, versus
  never within 2s before), then wrote two NEW regression tests specifically targeting the
  no-newline-chunk case (existing tests all use newline-terminated output, so none of them
  exercised this) -- `tests/test_failfast_probe.py::NoNewlinePromptVisibility` (drives stdin via
  a live, test-controlled pipe using raw `os.read`/`select`, not a pre-loaded answers file, since
  a static file makes the whole answer available to the OS instantly regardless of read strategy
  and cannot distinguish the timing bug at all) and
  `tests/test_exe_smokerun.py::ActivityAwareStop::test_output_with_no_trailing_newline_still_
  prevents_kill`. Both new tests were confirmed to genuinely FAIL when checked out against the
  pre-fix implementation (from the actual merge commits) and PASS against the fix -- proven
  regression tests, not new tests that happen to pass. Full existing suite (19 tests across both
  files, including the pre-existing 20/20-clean interactive round-trip test) re-verified clean
  with the new read primitive, run 3x with no flakiness. See
  `docs/plan-cli-interactive-verification.md` Finding 9, `docs/agent-interconnect.md`'s "Live-echo
  redesign" (point 6) and "Activity-aware EXE-smoke kill" sections, and
  `docs/agent-lessons-learned.md`'s new dedicated entry for the full trace and a reusable rule of
  thumb for future async-output consumers in this repo.

- **CLI-args/stdin-interactive support, P0 requirement 3 (activity-aware EXE-smoke kill) --
  resolves Open Question 1, direct owner decision.** Owner's exact framing: "I think don't change
  the timeout if they were told at the beginning that it was timed. At best, if interactive input
  was received then extend or stop the timeout." Implemented in `tools/exe_smokerun.ps1`: the
  `HP_SMOKERUN_KILL_MS` window stays fixed at 30000ms (unchanged, per "don't change the timeout"),
  but it is now a classification checkpoint rather than an unconditional deadline -- `Kill()` only
  fires if the process has produced ZERO output by that point. The parent cannot observe stdin
  directly without reintroducing the exact risk the requirement-1 live-tee redesign just fixed
  (`RedirectStandardInput` is deliberately left inherited), so "interactive input was received" is
  approximated by the best available proxy: any output at all, since Python's `input(prompt)`
  flushes stdout before blocking (confirmed) -- a process at its first prompt has already printed
  something. Chose "stop" (unbounded wait once alive, mirroring `~failfast_probe.ps1`'s own
  philosophy) over "extend by a fixed increment," since a bounded extension only relocates the
  same ambiguity to a later deadline. Accepted trade-off, matching Open Question 1's own
  previously-listed option (b): a process that prints something once and then genuinely
  deadlocks for a non-stdin reason now hangs the bootstrap instead of being caught at 30s.
  `:warn_user_code_launch` now takes a parameter (`main`/`hidden_import`) so each of its two
  callers gets accurate messaging -- the main EXE smoke describes the new conditional behavior;
  the separate, still-unconditional hidden-import recovery loop (a bounded repair-verification
  check, deliberately out of this requirement's scope) keeps its original wording, since its
  actual behavior didn't change. `tests/test_exe_smokerun.py`'s `KillTimeout` class was split so
  the pre-existing "hung process is killed" test uses a genuinely silent script (the case still
  correctly caught); a new `ActivityAwareStop` class proves a process that prints, then runs well
  past a short kill window, then exits on its own, is never force-stopped. See
  `docs/agent-interconnect.md`'s new "Activity-aware EXE-smoke kill" section for the full
  mechanism. This closes out all of P0 in `docs/plan-cli-interactive-verification.md`; P1 and P2
  are the next owner-approved slices ("P1 and p2 at least look good enough to try").

- **CLI-args/stdin-interactive support: `Register-ObjectEvent` line-reordering bug found and
  fixed, plus a real interactive round-trip test added -- direct follow-up to requirement 1's
  shipment, requested by the owner ("Do we have a test to fake a selected entry py that uses
  output and input()... Would the command line interface input() tee stuff work on the QuickStart
  uv and all lanes and such?").** Building the requested test (a multi-round `input()`-driven stub
  script: ask for a name, greet, then loop `ping`/`exit`) surfaced a genuine, previously-unknown
  bug in the just-shipped live-tee mechanism: `Register-ObjectEvent` on
  `OutputDataReceived`/`ErrorDataReceived` dispatches via `ThreadPool.QueueUserWorkItem`, which
  gives no ordering guarantee between events -- a confirmed, filed upstream PowerShell bug
  (PowerShell/PowerShell#11937) that reordered lines WITHIN a single stream when several arrived
  close together (round 2 of the test conversation appearing before round 1's in the captured/teed
  text, non-deterministically -- 2 failures out of 5 local runs). Fixed by replacing
  `Register-ObjectEvent` entirely in both `tools/failfast_probe.ps1` and `tools/exe_smokerun.ps1`
  with self-sequenced `StreamReader.ReadLineAsync()` polling (only ever one read in flight per
  stream, so no out-of-order delivery is possible by construction) -- this also subsumes and
  removes the separate async-drain-race workaround from requirement 1's own original fix, since a
  completed `ReadLineAsync()` task with a `$null` result IS the stream's definitive EOF signal.
  Verified with 20 repeated runs of the new interactive round-trip test (0/20 failures after the
  fix, versus 2/5 before) and 5 repeated full test-suite runs. See
  `docs/agent-lessons-learned.md`'s new dedicated entry and `docs/plan-cli-interactive-verification.md`
  Finding 8 for the full trace.

  **New CI test closes (pending its first observed real run) the remaining confirmation gap for
  requirement 2**: `tests/selfapps_interactive_stdin.ps1` (new, uv lane, non-gating) builds a real
  PyInstaller EXE from the same multi-round `input()`-driven stub shape and pipes a scripted
  answer sequence into `cmd.exe`'s own stdin, exercising the FULL real chain (`cmd.exe ->
  :run_exe_smokerun -> ~exe_smokerun.ps1 -> the built EXE`) rather than a simplified local proxy --
  asserting ordering (via `IndexOf` comparisons on the bootstrap log), that the EXE was genuinely
  built, and that the bootstrap reports `state=ok`. Provider-agnostic by construction
  (`:run_exe_smokerun`/`~exe_smokerun.ps1` behave identically regardless of which REQ-009 tier
  built the environment), so one passing run in the uv lane is representative of every lane -- a
  per-provider repeat would exercise the same code path, not a different one. New NDJSON row
  `self.interactive.stdin.roundtrip`, registered in `docs/agent-ndjson.md`.

  **Answered the owner's third question directly, via source-reading, not assumption**: the
  separate "PVW QuickStart" (`HP_PVW_KNOWN_IDEMPOTENT`, REQ-005.13) execute-mode discovery path
  was NEVER affected by this bug (or by any tee mechanism at all) -- `tools/pvw_known_idempotent.py`'s
  `run_script()` invokes `uvx autopep723 <entry>` via a plain `subprocess.run(..., timeout=120)`
  with full stdio inheritance and zero redirection, so both the original drain-race and the
  Finding-8 reordering bug are entirely out of scope for it; its output/input always passed
  straight through unmodified. Flagged, not fixed here: that helper carries its own separate
  `timeout=120` risk (a genuinely slow interactive session during discovery could be killed by it)
  -- a distinct, not-yet-actioned observation, out of scope for this pass.

- **CLI-args/stdin-interactive support, P0 requirement 1 (live-echo + result-file redesign) --
  Active Backlog item 8's first shipped slice.** Owner asked to empirically validate the proposed
  fix locally with `pwsh` before implementing, then said "proceed with whatever you are confident
  on" once that testing (documented in PR #373's own commits to
  `docs/plan-cli-interactive-verification.md`, Findings 5b/6/7) held up. Implemented and shipped:
  - `tools/failfast_probe.ps1` (the shared, never-kills helper behind `:run_failfast_probe`, used
    by the cached-EXE fast path / interpreter fallback / postexec checkpoint) rewritten to
    live-tee the child's stdout/stderr via `Register-ObjectEvent` (polling `WaitForExit(100)`
    loop, never a single blocking wait -- confirmed both empirically and against
    PowerShell/PowerShell#11065 that a blocking wait prevents event dispatch) instead of only
    writing captured output to disk at exit.
  - **New `tools/exe_smokerun.ps1`**: `:run_exe_smokerun`'s old inline `-Command "..."`
    one-liner converted to a proper emitted `.ps1` helper (via the existing `:emit_from_base64`
    mechanism) -- required because `Register-ObjectEvent`'s `-Action { ... }` needs
    literal-quote-containing PowerShell an inline `-Command` string can't safely hold. Same
    live-tee pattern, with the one intentional behavioral difference preserved exactly: still
    calls `$p.Kill()` after 30s (now `HP_SMOKERUN_KILL_MS`, default 30000 when unset -- production
    behavior byte-for-byte unchanged; the override exists purely for
    `tests/test_exe_smokerun.py` to exercise the `Kill()` branch without a real 30s wait).
  - **Both callers in `run_setup.bat` (`:run_failfast_probe`, `:run_exe_smokerun`) stopped
    wrapping their helper invocation in `for /f ('powershell ...') do (...)`.** `for /f` captures
    the ENTIRE stdout of the wrapped command -- which would swallow every live-teed line (never
    shown to the user) and corrupt the `exceeded|exitcode`/exit-code result parsing (every teed
    line misparsed as a candidate result). Confirmed with a bash proxy of the identical
    command-substitution shape before touching production code (see the plan doc's Finding 6).
    Fixed by invoking each helper directly (a plain top-level `powershell -File ...` statement)
    and having each write its result to a dedicated file (`HP_PROBE_RESULT`/
    `HP_SMOKERUN_RESULT`) read afterward via a separate, safe (static-file) `for /f`.
  - **A second, independent race was found and fixed while empirically testing the above in
    `pwsh` -- not anticipated by the original plan.** Microsoft's own documented guidance for
    async-redirected output ("call the no-arg `WaitForExit()` after a timed one returns `true`,
    to ensure async event handling has completed") was empirically PROVEN INSUFFICIENT in this
    environment: a direct repro showed the final `OutputDataReceived` event (carrying a line
    Python only flushed at process exit -- an ordinary unflushed `print()` before a
    redirected/non-tty stdout) firing AFTER both `WaitForExit()` calls had already returned,
    silently losing that line from the captured buffer/file. Fixed by tracking each stream's own
    null-`Data` EOF event explicitly and adding a bounded drain-wait poll for both streams before
    reading the buffers -- see `docs/agent-lessons-learned.md`'s new ".NET Process
    async-redirected-output" entry for the full mechanism, a companion confirmed fact (Python's
    `input()` DOES flush stdout before blocking on stdin, even when redirected -- so the owner's
    actual target use case, `input()`-driven prompts, isn't at risk of this specific hazard), and
    a rule of thumb for any future `Register-ObjectEvent` consumer in this repo.
  - Both embedded payloads hit the CMD 8191-char line-length budget for real during this work
    (`HP_FAILFAST_PROBE`'s first draft exceeded it by 2021 chars) -- both header comments were
    trimmed to the terse, point-to-docs style already used by `HP_EMBED_PYVER_CHECK`.
  - `tests/test_failfast_probe.py` updated (result now read from a file, not `proc.stdout`; new
    `LiveTee` test class asserting live output reaches the script's own stdout/stderr) and new
    `tests/test_exe_smokerun.py` added (fast-exit, `Kill()`-timeout, output-path overrides,
    `PayloadSync`) -- both exercise the real scripts end-to-end via `pwsh` subprocesses.
  - **Requirement 2 (confirm stdin passthrough on real Windows CI) and requirement 3 (revisit the
    30s kill, Open Question 1) remain OPEN**, as does all of P1 (argv passthrough) and P2 (honest
    ambiguous-exit messaging) -- see the updated Active Backlog item 8. Requirement 2 specifically
    needs a real Windows run (cmd.exe's own console/stdin semantics for a double-clicked `.bat`
    cannot be reproduced in this sandbox), flagged as the natural next non-gating CI experiment.

- **No-EXE postflight briefing panel (docs/open-questions.md item 1, owner-approved "just better
  UX, go for it").** When BOTH PyInstaller and the Nuitka Tier A fallback fail outright and the
  interpreter fallback then runs cleanly, the final console line previously read a bare
  `[STATUS] Run Status: SUCCESS (Exit Code: 0)` -- identical to a genuine EXE success, with the
  only prior signal being one `[ERROR]` line several seconds earlier. Traced the actual gap:
  `:print_postflight_briefing` (the existing "SETUP COMPLETE" panel) is only ever called `if
  exist "dist\%ENVNAME%.exe"`, so when no EXE was ever produced at all, no briefing panel is
  shown at all -- not even the existing "SETUP COMPLETE -- WITH A CAVEAT" variant, since that one
  also assumes an EXE artifact exists. Fixed by adding a sibling `:print_no_exe_briefing` panel,
  gated on `HP_BUILD_OK` being defined (a build was actually attempted -- distinguishes this from
  "no entry file found" or a declined system-Python build, neither of which set it) AND
  `dist\%ENVNAME%.exe` not existing (distinguishes it from a real EXE success). Purely additive:
  does not touch `~bootstrap.status.json`'s `state=error` (already correct, via `:die`'s own
  `HP_BOOTSTRAP_STATE=error`) or the process exit code. Extended `selfapps_pyinstaller_fail.ps1`'s
  existing xfail scenarios (which already force total packaging failure via
  `HP_TEST_FORCE_PYINSTALLER_FAIL`/`HP_TEST_FORCE_OUTPUT_VANISH` + `HP_TEST_FORCE_NUITKA_FAIL`) to
  also assert the new panel's header text appears in the log, folded into the existing
  `$xfailPass` condition.

- **Multi-agent parallel bug-hunt pass, requested directly by the owner ("Do several refinement
  and iteration passes. Do deep dives to find bugs and potential issues. Dig in... launch some
  agents if you want").** Five parallel research-only agents swept `run_setup.bat`, `tools/*.py`,
  `tests/*.ps1`, `.github/workflows/*.yml`, and `tools/diag/*.py` respectively for new bugs beyond
  what earlier passes had already found; every finding was independently re-verified by direct code
  tracing before being acted on (two agent findings that didn't hold up on verification are noted
  below, not silently accepted). Six real, fixed issues:
  - **`:die`'s `HP_BOOTSTRAP_STATE=error` gap was systemic, not limited to the 3 already-fixed
    PyInstaller call sites -- fixed centrally instead of per-call-site.** Confirmed via direct
    tracing (not just the agent's claim) that `call :die "[ERROR] conda env create failed."` at
    the end of `:handle_conda_failure`'s exhausted-fallback chain falls straight through to
    `:conda_create_done` with `HP_PY` left pointing at a nonexistent interpreter path, and if
    execution eventually reaches `:after_cascade_decision`/`:after_env_skip` with
    `HP_BOOTSTRAP_STATE` still at its line-163 default of `"ok"`, the final status write silently
    reverts a real failure back to reported success -- the identical bug class already fixed for
    PyInstaller build failures (see "PyInstaller build-failure silently masked as success" below),
    just present at roughly 22 of the file's ~26 `call :die` sites instead of 3. Several of these
    were saved from being an OBSERVABLE bug purely by accident: a broken `HP_PY` downstream usually
    makes the later PyInstaller build itself fail too, which hits one of the 3 already-fixed sites
    and "rescues" the final state via a code path unrelated to the actual original failure -- but
    any run where the pipeline never reaches that rescue point (e.g. no entry file ever resolved,
    so PyInstaller is never invoked) would still silently report `state=ok`. Rather than touching
    ~22 call sites individually, fixed at the single point all of them funnel through: `:die` itself
    now sets `HP_BOOTSTRAP_STATE=error` unconditionally as its first action, before its existing
    `call :write_status "error" ...` line -- covering every existing AND future `call :die` site
    with one line. Verified this doesn't change any currently-passing test's outcome: tests like
    `self.embed.fallback.decline` that already assert `state=='error'` for an exhausted-fallback
    scenario were previously passing only via the PyInstaller-failure "rescue" coincidence; they now
    pass via the direct, reliable mechanism instead. See `docs/agent-lessons-learned.md`'s `:die`
    entry for the full trace.
  - **`tools/pvw_known_idempotent.py`'s live execute-mode discovery run had no timeout, unlike its
    own sibling calls in the same file (60s/120s).** `run_script()` genuinely executes the user's
    entry script (not a smoke test -- that's the whole point of `HP_PVW_KNOWN_IDEMPOTENT`'s
    execute-mode discovery). A GUI-mainloop app or a script blocking on `input()` -- both ordinary
    Python programs -- would hang this call, and therefore the entire bootstrap, forever with zero
    feedback, since it runs before any build/verification phase. Unlike `:run_failfast_probe`'s
    later verification runs (which must never be killed, since they represent the user's real
    deliverable output), this is a throwaway discovery pass that happens before two more runs of
    the same script anyway, so bounding it costs nothing a real run needs. Fixed with a 120s
    timeout, `subprocess.TimeoutExpired` caught and mapped to return code 1 (routing through
    `main()`'s existing "other nonzero" best-effort-fillin-and-retry branch, same as any other
    non-2 failure) rather than raising. New tests in `RunScript` assert both that a timeout is set
    and that it's caught cleanly.
  - **The same file's malformed-header strip-and-retry path could silently corrupt a non-UTF-8
    entry file, on both the success AND the double-failure "restore original" paths.** Unlike its
    sibling `tools/pep723_writeback.py` (which validates UTF-8-ness before ever opening the file
    for a destructive write), this file read with `errors="ignore"` with no prior validation --
    for a non-UTF-8 file, this silently drops invalid bytes on the very first read, so the
    in-memory "original" used for the failure-path restore was itself already corrupted before any
    write happened. Fixed by removing the ignoring read entirely and instead catching
    `UnicodeDecodeError` on a strict read, bailing out before any write -- simpler than the sibling
    file's two-open pre-check-then-read pattern while providing the identical guarantee. New
    regression test confirms a non-UTF-8 file is left byte-for-byte untouched.
  - **The embed tier's version-swap directory-move fix from an earlier pass was itself wrong, and
    a second pass caught it before it reached CI.** An earlier session had "fixed" `:embed_swap_
    retry`'s unreliable post-move success check by mirroring requirement 9's file-move pattern
    (check whether the source is gone instead of the destination). That mirroring doesn't actually
    hold: requirement 9 is a FILE move (atomic replace-or-noop onto an existing destination,
    verified via direct Windows `move` semantics), but this is a DIRECTORY move, and a directory
    `move` onto an existing destination silently NESTS the source inside it instead of failing --
    so if the preceding `rd /s /q` fails to fully clear the destination (the exact lock race this
    code exists to handle), BOTH "check destination" and "check source gone" read as false success,
    for different reasons (the stale prior destination content is still there either way; the
    source path is gone either way, since it got renamed into the nested subfolder rather than
    genuinely swapped). Fixed by gating `move` on `rd` having actually cleared the destination
    first, so `move` only ever runs onto a confirmed-nonexistent target (nesting becomes
    structurally impossible), making the destination-existence check reliable again. New general
    lesson added to `docs/agent-lessons-learned.md`: a Windows move/swap verification pattern
    proven for a FILE does not automatically transfer to a DIRECTORY (or vice versa) -- re-derive
    the semantics explicitly rather than assuming. Not CI-confirmed (no test currently exercises
    a non-default Python version through this tier), based on static reasoning about documented
    Windows `move`/`rd` semantics.
  - **Three `selfapps_*.ps1` test scripts always exited 0 regardless of their own computed
    `$pass`, silently masking a genuinely broken feature as a green CI step.** Every sibling test
    file in this batch ends with `if (-not $pass) { exit 1 }` before the final `exit 0` --
    `selfapps_pvw_idempotent.ps1`, `selfapps_autopep_discovery.ps1`, and `selfapps_pvw_quickstart.ps1`
    were each missing this guard (an omission, confirmed by comparing against every sibling file's
    identical ending pattern). Each already computes `$pass` correctly and writes it into the
    correct NDJSON row -- so the machine-readable signal was never wrong -- but a human scanning
    the GitHub Actions UI, or any tooling checking step-level (not NDJSON-content-level) status,
    would see a passing green step for a broken REQ-005.12/REQ-005.13/PVW-QuickStart feature. All
    three steps already carry `continue-on-error: true` in CI (non-gating `uv` lane), so this fix
    changes zero merge-gating behavior -- it only restores accurate step-level signal.
  - **`tests/selftest.ps1` -- the largest, oldest, most heavily-used self-test file, run in EVERY
    lane including the two true gating lanes -- had no exit statement at all, and this one DOES
    affect merge gating, not just step-level display.** Found via manual follow-up after the
    PS-test agent's finding above prompted checking every OTHER test file, not just the three
    newest ones the agent was scoped to. Confirmed via direct tracing: `run_tests.bat` (this
    file's own caller) does `if errorlevel 1 set ERR=1` right after invoking `selftest.ps1`, and
    the "Run tests (map empty repo to success)" CI step (`batch-check.yml`) does `exit $rc` using
    `run_tests.bat`'s own exit code, with NO `continue-on-error` -- so for `real`/`conda-full`
    (the lanes with no job-level `continue-on-error` either), this step's exit code directly
    determines job success/failure. Since `selftest.ps1` never had an `exit` statement, PowerShell's
    default (0, absent an unhandled exception) was always returned regardless of how many of its
    ~40+ internal scenarios (`self.stub.*`, `self.warn.*`, `self.guardrail.*`, `self.pep723.*`,
    `self.corrupt.*`, etc.) computed `pass=$false` -- a genuinely broken scenario here was
    previously invisible to the GATING mechanism itself, not just to a human eyeballing the Actions
    UI. Fixed at the single choke point every scenario already funnels through (`Write-NdjsonRow`,
    called by all ~40+ scenarios) rather than touching each one: the function now sets a
    script-scoped `$script:AnyRowFailed` flag whenever a row's `pass` is `$false`, and the file's
    final lines check it and `exit 1`/`exit 0` accordingly. Chose this central-choke-point approach
    specifically because retrofitting each of the ~40+ scenario blocks individually would have been
    a much larger, higher-risk change to the repo's oldest and most load-bearing test file for the
    same outcome. Verified the tracking logic in isolation (a standalone `pwsh` repro of the exact
    pattern, confirming both the failure-detection and all-pass cases) since the full file can't run
    end-to-end outside real Windows CI. No xfail/expected-failure scenarios exist in this file (
    confirmed via search), so `pass=$false` unambiguously means "this scenario's assertion did not
    hold" everywhere in it -- no risk of the aggregate flag misfiring on an intentional-failure row.
  - **`tools/diag/publish_index.py`'s NDJSON summary silently miscounted rows/pass/fail when
    multiple JSON objects were concatenated onto one physical line.** `tools/diag/ndjson_fail_list.py`
    already has a brace-depth-aware, string-escape-aware splitter (`_ndjson_segments`) specifically
    because real NDJSON artifacts in this repo can have `{...}{...}` on one line -- but
    `_summarize_ndjson_file` (which feeds the live public dashboard's `rows=X pass=Y fail=Z`
    summary block) used a naive `json.loads(line)` with no such splitting, so a concatenated line
    threw `JSONDecodeError` and the whole blob (potentially dozens of real rows) was silently
    counted as a single row/failure -- understating row counts and inflating the apparent fail
    rate with no error surfaced anywhere. Fixed by importing and reusing the existing splitter
    (same package, same established cross-module-import pattern already used for
    `generate_fail_list`) instead of writing a second, divergent implementation. New
    `SummarizeNdjsonFileTest` class (3 tests) covers the concatenated-line case directly, plus the
    normal one-object-per-line and `status`-field-fallback paths that had no prior coverage either.

  **Two agent findings investigated and NOT acted on, verification failed or impact judged
  too low relative to risk**: a `detect_python.py` PEP 440 wildcard-clause regex claim was traced
  and found to be a real but narrow silent-misparse (`!=3.0.*` truncates to `!=3.0`) -- correct as
  described but low real-world impact (wildcard exclusions are rare in `requires-python` fields
  specifically) and not fixed in this pass, left as a candidate for a future dedicated loop rather
  than folded in here. A `pyproj_deps.py` ASCII-with-`errors='replace'` output-encoding claim (a
  non-ASCII character in a dependency string silently becomes `?` on write) is real but requires an
  adversarial non-ASCII `pyproject.toml` dependency string, an uncommon real-world case; also left
  for a future pass rather than expanding this one's scope further.

- **User-facing messaging cleanup pass, requested directly by the owner via a detailed
  question-and-answer message reviewing several prior findings.** Four small, independent
  wording fixes plus a documentation restructuring:
  - `:warn_user_code_launch`'s "Verifying the built standalone EXE (PyInstaller) now" message now
    branches on `HP_NUITKA_FALLBACK_USED` and says "(fallback build system)" instead when the EXE
    being verified was actually Nuitka-built (Tier A or requirement 9's optimized build) -- this
    subroutine fires for both cases and previously always claimed PyInstaller regardless. The
    postflight briefing's "PyInstaller build cache" line for `build\` was deliberately left
    unchanged: Nuitka never creates a `build\<env>\` folder of its own (its `--remove-output`
    flag cleans up its own intermediates), so that line stays literally true either way -- if a
    `build\` folder exists at all, it's PyInstaller's, confirmed by tracing both build paths
    before deciding not to touch it.
  - The warnfix console message ("Platform-specific modules in the list above are expected on
    Windows...") referenced a "list above" that was never actually on the console -- the raw
    warn-file dump immediately before it (`type "build\<env>\warn-<env>.txt" >> "%LOG%"`) is
    redirected straight into `~setup.log` only, confirmed by tracing the exact redirect operator.
    Reworded to drop the false "above" reference and instead point at `~warnfile.txt` (already
    copied next to the app a few lines earlier) and `~setup.log` for the full list.
  - Added a one-line reassurance right after "[INFO] Building standalone executable..." for the
    benign "The system cannot find the drive specified." message that appears on-screen near
    almost every build attempt (confirmed already known-harmless and allowlisted by
    `tests/selfapps_envsmoke.ps1`). Researched the likely source before adding this: confirmed via
    direct code tracing (not assumption) that ALL of PyInstaller's own subprocess invocations in
    `run_setup.bat`, and `:compute_collect_flags`'s own Python subprocess call, have both
    stdout AND stderr fully redirected -- so the message cannot be literal PyInstaller output
    leaking through the normal redirect, and `:compute_collect_flags` runs before (not after) the
    log line the message appears near, ruling that subroutine out as the direct cause too. Root
    cause remains unconfirmed (most likely an unrelated background process whose output happens
    to flush around the same wall-clock window); not chased further per explicit instruction not
    to go deep (this exact investigation had already stalled in a prior pass) -- the message
    itself is the fix, not a suppression attempt. **Found and fixed a self-inflicted near-miss
    while writing this message**: the first draft quoted the trigger phrase verbatim inside the
    reassurance text, which would have made `tests/selfapps_envsmoke.ps1`'s unanchored
    `Get-LineSnippet` substring search capture the REASSURANCE line itself (appearing earlier in
    the transcript) instead of the real system-generated line, fail the exact-match allowlist
    check against it, and produce a false test failure. Reworded to avoid the literal trigger
    substrings entirely; grepped the whole test suite for both trigger phrases afterward to
    confirm no other detector collides. See `docs/agent-scratchlog.md` for the full trace.
  - **Documentation restructuring, per direct owner instruction**: `docs/demo-bootstrapper-output.md`
    is now latest-state-only (quotes updated in place, no historical narrative, no per-session
    dated log). Removed its "Refinement pass log" and "Findings worth a second look" sections
    entirely -- their still-relevant content was either folded into the demo doc's own scenario
    write-ups (as plain current-state notes, not history) or moved to one of two new files:
    `docs/agent-scratchlog.md` (internal working notes -- verification checks, dead ends, things
    ruled out; not user-facing, freely prunable) and `docs/open-questions.md` (unresolved
    questions needing a maintainer decision only; answered questions get removed from it and
    folded into wherever they actually belong once resolved). Two genuinely open questions moved
    into the new file: whether total EXE-packaging failure should change the final on-screen
    `[STATUS]` wording (recommended yes, not implemented pending confirmation), and the
    CLI-args-only-programs architecture question (tabled by the owner for a future dedicated
    discussion, not sized yet).
  - **Partial fix for CLAUDE.md Active Backlog item 7** (see that item's own updated entry above)
    landed in this same pass: `continue-on-error: true` added to 9 CI steps restricted to
    already-non-gating lanes, so one failing self-test scenario no longer hides its siblings'
    results within the same lane run. Does not touch the gating (`real`/`conda-full`) lanes, which
    remain deliberately deferred.

- **Refinement-pass fix on shipped requirement 9: the post-swap "did it work" check tested the
  wrong file, silently misreporting a failed swap as success.** Found via a self-directed
  refinement/code-review pass on the just-merged PR #370 (`:offer_optimized_build`), requested
  directly by the owner ("do some more refinement iterations on latest work"). The original check
  was `if not exist "dist\%ENVNAME%.exe"` after `move /y "dist\%HP_OPTBUILD_TMP%"
  "dist\%ENVNAME%.exe"` -- but `dist\%ENVNAME%.exe` is the DESTINATION, the already-working
  original EXE this subroutine exists to (maybe) replace, so it already exists BEFORE the move
  runs, success or failure alike. A same-volume `move /y` onto an existing destination is an
  atomic rename-replace: on success the SOURCE is consumed; on failure (e.g. an AV/indexer lock on
  the destination -- the exact hazard class already documented for `:try_embed_fallback`'s own
  `rd`/`move` swap, see `docs/agent-lessons-learned.md`) the whole operation is rejected and the
  source is left untouched, with the destination unaffected either way -- so the old
  destination-existence check could never actually detect a failed swap. A real failure would have
  been silently misreported as `[INFO] Optimized build succeeded and verified...`,
  `HP_NUITKA_FALLBACK_USED` would be wrongly set (incorrectly disabling
  `:hidden_import_recover`'s auto-recovery for what is still a PyInstaller-built EXE), and the
  leftover temp file would never be cleaned up (the old failure branch didn't route through the
  shared `:optbuild_cleanup` label either). Fixed by checking whether the SOURCE is gone instead,
  and by routing this failure through `:optbuild_cleanup` like every other failure branch (fixes
  the temp-file leak too). New test hook `HP_TEST_FORCE_OPTBUILD_SWAP_FAIL` (skips the real
  `move`, deliberately leaving the temp file in place to reproduce the exact "source still exists
  after move" failure signature without depending on an artificial OS-level file lock) and a new
  `swapfail` scenario in `tests/selfapps_optimized_build.ps1` (uv lane, non-gating, real Nuitka
  build + verify, like `accept`) prove the fix. See `docs/agent-interconnect.md`'s requirement 9
  section for the full trace. CLOSED by this pass.

- **AV-Safe Build Path requirement 9 (P1): the elective "want an optimized build too?" upsell
  after a normal successful PyInstaller build.** Owner explicitly greenlit this ("go ahead and
  do requirement 9 ... I personally want the optimized build") in the same message that
  explicitly DEFERRED requirement 5/Tier B (see the updated Active Backlog item 6 note above).
  New `:offer_optimized_build` subroutine (`run_setup.bat`, called from `:smokerun_ndjson` right
  after `call :run_postexec_checkpoint exe`, while `HP_EXE_EXIT` still holds this run's real
  outcome). Gated on `HP_NUITKA_FALLBACK_USED` being unset (skip if Tier A already ran -- the
  user already has an optimized build) and `HP_EXE_EXIT` genuinely `"0"` (skip on a failed/timed
  -out run). Reuses `:run_postexec_checkpoint`'s exact CI-safe 4-way auto-decline consent gate
  (`HP_TEST_OPTBUILD_ANSWER` override, then `HP_CI_LANE`/`NOINPUT`/`HP_NONINTERACTIVE`
  auto-decline, then interactive `set /p`) with the PRD's own suggested copy.

  **Strictly safer than Tier A's own build sequence, and deliberately so**: Tier A is free to
  delete-then-rebuild `dist\%ENVNAME%.exe` because the original PyInstaller build already
  failed there -- nothing working to lose. Requirement 9 runs in the OPPOSITE situation (a
  confirmed-working, already-smoke-tested EXE already exists), so it never touches the original
  until a replacement is PROVEN good: builds to a distinct temp filename
  (`%ENVNAME%.optimized_build.exe`), runs its own internal 30s-capped verification launch
  against that temp file (same `ProcessStartInfo`/`WaitForExit(30000)`/`Kill()`-on-timeout
  pattern `:run_exe_smokerun` already uses), and only on confirmed build-AND-run success does
  `move /y` swap it into place. Every failure branch deletes only the temp file and leaves the
  original completely untouched, with a plain-language "your app is still ready to use as-is"
  message -- matching requirement 7's plain-language, no-safety-framing messaging rule. On
  success, sets `HP_NUITKA_FALLBACK_USED=1` too (semantically accurate; harmless this late in
  the flow since hidden-import recovery has already completed for this pass).

  **Reactive-only Visual Studio hint added to both this subroutine's and `:try_nuitka_tier_a`'s
  failure paths, per direct owner question about whether Nuitka auto-detects an installed VS2022
  and whether to hint proactively or reactively.** Researched via Nuitka's own GitHub issue
  tracker (Nuitka/Nuitka#3317): confirmed Nuitka auto-detects an installed Visual Studio via the
  registry with no need for a Developer Command Prompt or `vcvarsall.bat` -- a plain VS2022
  install with the "Desktop development with C++" workload (which includes a Windows SDK by
  default) should have Nuitka "just work" via MSVC with zero extra setup. Per the owner's own
  framing ("we said probing wasn't a great idea... blindly proactive, failure reactive?"), the
  hint is a static `[WARN]` line that only prints AFTER Nuitka's own build already failed --
  never a proactive nag on a successful run, and no new detection/fingerprinting logic added
  (research Finding 2 already argued against that class of probing; Tier A's own design already
  committed to trusting Nuitka's internal discovery entirely).

  New test hooks `HP_TEST_OPTBUILD_ANSWER`/`HP_TEST_FORCE_OPTBUILD_FAIL` and
  `tests/selfapps_optimized_build.ps1` (uv lane, non-gating, `self.optbuild.offer`, three
  scenarios via `OPTBUILD_SCENARIO`): `accept` proves a REAL Nuitka build succeeds, verifies,
  and swaps in; `forcefail` proves a forced failure leaves the original PyInstaller EXE
  completely untouched and still runnable (re-executed directly by the test after the bootstrap
  completes, not just checked for existence); `decline` proves the default/CI path shows the
  prompt but never attempts a build. See `docs/agent-interconnect.md`'s new "AV-Safe Build Path
  requirement 9" section for the full design rationale. CLOSED by this pass.

- **Refinement pass on shipped Tier A: real bug found and fixed -- `:hidden_import_recover` had no
  guard against rebuilding via PyInstaller against a Nuitka-built EXE.** While doing a requested
  refinement/code-review pass on the just-merged Tier A work (PR #369; no other actionable work was
  open at the time), traced `:hidden_import_recover` (REQ-016 Slice 2, the `--hidden-import`
  auto-recovery loop) and found it had zero awareness of `HP_NUITKA_FALLBACK_USED` -- it would
  unconditionally re-run the EXE, scan for a fixable `ModuleNotFoundError`, and rebuild via
  `PyInstaller -y --onefile ... --hidden-import=X` regardless of whether `dist\<env>.exe` was
  actually built by PyInstaller or by Nuitka (Tier A). Since Tier A only ever runs after the
  ORIGINAL PyInstaller build already failed once in the same invocation, this PyInstaller rebuild
  inside the recovery loop had a real chance of reproducing the exact failure Tier A exists to
  route around (e.g. AV quarantine), or at minimum silently discarding a working Nuitka-built EXE
  for a PyInstaller rebuild attempt of undefined outcome. Confirmed `HP_NUITKA_FALLBACK_USED` is
  safely readable at `:hidden_import_recover`'s entry (process-global; the file's only `setlocal`
  is at the very top, disabling delayed expansion, with no scoping boundary in between). Fixed
  with an early-skip guard (`if defined HP_NUITKA_FALLBACK_USED exit /b 0`, with a log line)
  placed right after the subroutine's existing `if not exist "dist\%ENVNAME%.exe" exit /b 0`
  early-return -- deliberately a SKIP, not a Nuitka-aware repair (wiring up Nuitka's own
  `--include-module`/`--follow-import-to` missing-import mechanism is out of scope for this fix).
  New regression test `tests/selfapps_nuitka_tiera_hidden_skip.ps1` (uv lane, non-gating,
  `self.exe.tiera.hidden_skip`, wired into `batch-check.yml` right after the sibling Tier A step):
  forces Tier A via `HP_TEST_FORCE_PYINSTALLER_FAIL=1`, lets a real (unforced) Nuitka build
  succeed, and has the stub app print a FABRICATED, exact-format
  `ModuleNotFoundError: No module named 'nuitka'` to stderr before exiting 1 -- `nuitka` is
  guaranteed pip-installed into the exact build interpreter Tier A just used, so
  `~hidden_import_scan.py`'s `find_spec` gate would treat this as genuinely fixable if the skip
  guard were missing or broken; since the scanner is a pure text-based regex match against
  captured process output (not real Python introspection), this fabricated signal deterministically
  constructs the exact trigger condition the guard must catch, without depending on fragile,
  non-deterministic genuine Nuitka missing-import behavior. Asserts the new skip log line fires,
  the OLD `[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=` rebuild line does NOT, and
  `~bootstrap.status.json` still reads `state=ok` (the user program's own non-zero exit is not a
  bootstrapper failure). See `docs/agent-interconnect.md`'s new "AV-Safe Build Path Tier A and
  hidden-import auto-recovery" section for the full interaction and a note that any FUTURE
  alternate-build-tool path (e.g. Tier B) needs this same class of guard. CLOSED by this pass.

- **AV-Safe Build Path requirements 2-4: automatic dispatch + Tier A (real Nuitka fallback build
  in the existing environment, no reprovisioning).** New `:try_nuitka_tier_a` subroutine
  (`run_setup.bat`, placed right before `:die`) is `call`ed (never `goto`'d, so it's safe
  regardless of the caller's block depth) from all three of requirement 1's converging failure
  points (forced-fail test hook, real PyInstaller build errorlevel, missing/vanished output --
  requirement 3's single trigger category) before any of them falls through to `:die`. It
  installs Nuitka into the CURRENT environment (uv or pip, matching `HP_ENV_MODE` -- no
  reprovisioning, per requirement 4), then runs `python -m nuitka --onefile
  --assume-yes-for-downloads --remove-output --output-dir=dist -o "<env>.exe" <entry>`, doing
  no independent compiler probing (Nuitka's own MSVC-then-MinGW64 discovery is trusted
  entirely, exactly as requirement 4 specifies -- the same "don't fingerprint" principle
  research Finding 2 already established). `--assume-yes-for-downloads` is load-bearing: without
  it, Nuitka can prompt interactively to confirm its own dependency downloads, which would hang
  both CI and a real non-interactive double-click run -- a Prime Directive violation. On success,
  `HP_NUITKA_FALLBACK_USED=1` is set and the produced `dist\<env>.exe` is treated exactly like a
  PyInstaller-produced one by the rest of the pipeline; no special-casing needed downstream (the
  existing warn-file/smoke-test code already degrades gracefully when no warn file exists, and
  the EXE smoke-test itself doesn't care which tool built the file).

  **Verified 2026-07-20 against real Windows CI (run 29788624195, `self.exe.build.tiera`,
  uv lane): the Nuitka CLI flags above are correct as written.** No Windows machine was
  available in this sandbox to confirm them before shipping, so this was written from
  documented Nuitka CLI knowledge only -- the first real run genuinely built
  `dist\_selftest_nuitka_tiera.exe` via Nuitka 4.1.3, ran it, and the stub app's stdout came
  through cleanly. The FIRST real run of this new test did fail, but the root cause was a test
  bug, not a `run_setup.bat`/Nuitka-flags bug: `tests/selfapps_nuitka_tiera.ps1` hardcoded the
  expected EXE path as `dist\~selftest_nuitka_tiera.exe` (the literal tilde-prefixed workDir
  name) instead of the sanitized `dist\_selftest_nuitka_tiera.exe` that `run_setup.bat`'s
  ENVNAME derivation actually produces (every non-alnum/underscore/hyphen character, including
  the leading `~`, is replaced with `_` -- see run_setup.bat lines ~350-356), and it searched
  the console-redirected bootstrap log for the app's stdout instead of the `~run.out.txt`
  capture file where `:run_exe_smokerun` actually writes it. Fixed to compute the sanitized
  name the same way `selfapps_collect.ps1`/`selfapps_envsmoke.ps1` already do, and to read
  `~run.out.txt` directly. Second run (29788624195) passed clean.

  New test hook `HP_TEST_FORCE_NUITKA_FAIL` (forces Tier A to fail deterministically, without a
  real Nuitka attempt) and a new `tests/selfapps_nuitka_tiera.ps1` (uv lane, deliberately
  non-gating for its first landing -- promote once proven stable across several real runs,
  matching this repo's established lane-graduation pattern) prove the Tier A SUCCESS path for
  real: forces PyInstaller to "fail," lets a genuine Nuitka build run, and asserts the fallback
  succeeds, `dist\<env>.exe` exists, the stub app's own stdout came through the existing
  (unmodified) EXE smoke-test path, and `~bootstrap.status.json` reads `state=ok` (a successful
  fallback is bootstrap SUCCESS, not the error case). `tests/selfapps_pyinstaller_fail.ps1`
  (requirement 1's test, real/conda-full, gating) was updated to ALSO set
  `HP_TEST_FORCE_NUITKA_FAIL=1`, so it keeps testing tier EXHAUSTION (both PyInstaller and the
  fallback fail) rather than being accidentally saved by a real fallback success once Tier A
  existed -- without this update, that test would have silently started testing a different
  scenario than it was designed for. Tier B (requirement 5, reprovisioned pinned-3.12
  environment via the existing provider chain) is NOT implemented yet; a Tier A failure
  currently falls through to the pre-existing `:die` path, unchanged from before this feature.

- **PyInstaller build-failure silently masked as success -- real, independent correctness bug,
  found while scoping AV-Safe Build Path (item 6) requirement 1's failure-simulation tests, fixed
  before those tests were written.** Traced (via a dedicated static-analysis pass, since no
  Windows machine is available in this sandbox) exactly what happens today when the PyInstaller
  build command genuinely fails (nonzero exit, or never produces `dist\<env>.exe`): the two
  `call :die "..."` sites at that call site only return from `:die`'s own `call` frame (see
  `docs/agent-lessons-learned.md`'s `:die` entry) -- nothing downstream re-checks the outcome, so
  execution falls through to a misleading `[INFO] PyInstaller produced...` log line,
  `:run_exe_smokerun` silently no-ops (EXE missing), `:verify_no_exe_interpreter` runs the raw
  entry via the interpreter instead, and `:after_cascade_decision` unconditionally overwrites
  `~bootstrap.status.json` back to `state=ok` and the process exits 0 -- completely masking a
  build failure the user had explicitly consented to (`HP_BUILD_OK`). Fixed by setting
  `HP_BOOTSTRAP_STATE=error` at the PyInstaller call site (in `:run_entry_smoke`'s else-branch),
  mirroring the pre-existing, already-correct precedent in the SAME subroutine's
  preflight-failure branch. Deliberately restructured as nested `if/else` (not `goto`+labels)
  to avoid introducing labels inside the enclosing parenthesized block -- see the inline comment
  at the fix site and `docs/agent-lessons-learned.md`'s "Provider-cascade dispatch is goto-based
  on purpose" entry for why that specific combination (goto targeting a label inside the same
  block) is a known risk class in this file; `call`/`if errorlevel`/`if defined`/`set` are all
  already-confirmed runtime-safe inside a block, so the fix needed no goto at all. Two new test
  hooks (`HP_TEST_FORCE_PYINSTALLER_FAIL`, `HP_TEST_FORCE_OUTPUT_VANISH`) and a new
  `tests/selfapps_pyinstaller_fail.ps1` (two scenarios, real/conda-full lanes, matching
  `selfapps_exefail.ps1`'s sibling pattern) assert the fix: `~bootstrap.status.json` genuinely
  reads `state=error`, not silently overwritten (the process's own exit code stays 0 either way
  -- `:success`'s `exit /b 0` runs unconditionally regardless of `HP_BOOTSTRAP_STATE`, matching
  the pre-existing `selfapps_preflight.ps1` precedent's own contract, which never checks exit
  code either; caught and corrected in this same PR after the first real-CI run's `bootstrapExit`
  detail showed 0, initially misread as a test failure before tracing it to an over-specified
  assertion, not a bug in the fix itself). This
  simultaneously ships requirement 1's first fixture from `docs/prd-av-safe-build-path.md`
  ("a generic PyInstaller build failure... confirmed [to fail] in the expected way") -- "the
  expected way" is now a correct, visible failure rather than the bug this entry describes; the
  second fixture (output vanishing immediately after creation, research Finding 2) ships in the
  same test file via the `output_vanish` scenario. No Tier A/B fallback logic exists yet; that's
  future work under item 6. CLOSED by this PR (this bug-fix slice only).

- **Post-ship refinement pass on the two-tier `autopep723` work (both PR #365/Tier 1 and PR
  #366/Tier 2, requested directly by the maintainer after both merged) -- one real bug found and
  fixed, plus closes out backlog items 5 and 8, both now fully satisfied by the shipped tiers.**
  - **Real bug: `tools/pvw_known_idempotent.py`'s retry paths were exposed to a live, still-open
    uv caching bug (astral-sh/uv#15156, "Cached Script Dependencies Not Properly Invalidated"),
    already documented in `docs/agent-lessons-learned.md` from an unrelated dev-testing repro but
    never checked against this specific shipped call site until now.** Read `autopep723`'s own
    source (`autopep723/__init__.py`'s `run_with_uv`, pulled from the local `uv` cache) and
    confirmed its default "run" mode shells out to `uv run` itself. `main()`'s "other nonzero" and
    post-strip-repair branches both call `persist()` (writes a NEW header via `uv add --script`)
    then immediately re-run the SAME entry file via `run_script()` -- exactly the
    change-then-rerun-same-filename sequence #15156 describes. Fixed by adding a `force_fresh`
    parameter to `run_script()` that sets `UV_NO_CACHE=1` in the subprocess env, applied ONLY to
    the two post-persist retry calls (the first attempt -- the common, successful case, since the
    whole premise of the flag is "trust me, my script already works" -- keeps normal caching for
    speed). `tests/test_pvw_known_idempotent.py` gained a dedicated `RunScript` class plus
    assertions in both retry-branch `MainDispatch` tests confirming the env split, so a future
    edit that drops `force_fresh` from either retry call site is caught in CI. Re-synced
    `HP_PVW_IDEMPOTENT` (had to trim several comments to restore budget under the CMD 8191-char
    line limit -- see `docs/agent-lessons-learned.md`'s budget table).
  - **Investigated and found NOT a bug, correctly consistent with pre-existing architecture**: Tier
    2's unconditional `copy /y` of the entry's (now-updated) PEP 723 header into `requirements.txt`
    (no `if not exist` guard, unlike Tier 1's additive merge) initially looked like a destructive
    overwrite risk for a multi-file app whose `requirements.txt` covers more than the entry file's
    own direct imports. Traced the pre-existing (pre-Tier-2) PEP-723-header-in-source and
    `pyproject.toml` paths (`run_setup.bat` ~line 1008-1119) and confirmed this repo already treats
    a PEP 723 header as the AUTHORITATIVE, self-contained dependency declaration for a script --
    both paths already do an unconditional overwrite of `requirements.txt` when active, by
    long-standing, deliberate design (matches PEP 723's own single-file-script intent). Tier 2 is
    correctly consistent with this existing precedence system, not a new hazard.
  - **One asymmetry noted, not fixed (too small/speculative to act on without a concrete report)**:
    the pre-existing PEP-723-header-in-source path also syncs `requirements.auto.txt` (line 1119)
    so dep-check's own next-run comparison stays aware of it; neither Tier 1 nor Tier 2 do this --
    both only ever touch `requirements.txt`. This is the SAME accepted trade-off Tier 1's own
    Closed Backlog entry already documents (a repeat-run's dep-check gate is scoped to what pipreqs
    itself finds, not the full `requirements.txt`; the unconditional pip-gap-fill step is what
    actually covers the gap in practice), so Tier 2 sharing it is consistent, not a regression.
  - **Backlog items 5 and 8 closed**: item 5 ("opt-in trust-me-idempotent fast-discovery mode")
    described exactly what Tier 2 (`HP_PVW_KNOWN_IDEMPOTENT`) now ships; item 8's own remaining
    open piece (README QuickStart, `tests/selfapps_pvw_quickstart.ps1` as its CI proof) is also
    fully shipped. Confirmed with the maintainer directly: the still-not-built standalone
    downloadable `pvw_quickstart.ps1` (a packaged-script alternative to the copy-paste README
    commands, for end users rather than CI) and the deferred `HP_QUICKSTART_MODE` `run_setup.bat`
    hook remain deliberately not pursued -- both were always recorded as optional fallbacks, not
    required scope, and nothing else was outstanding under either item.

- **Two-tier `autopep723` integration, Tier 2 (REQ-005.13, `HP_PVW_KNOWN_IDEMPOTENT`) -- an
  opt-in flag causing `run_setup.bat` to actually run the entry script live via `uvx autopep723
  <entry>` as execute-mode dependency discovery, now SHIPPED, same day as Tier 1 (below).** Full
  design at `docs/plan-autopep723-two-tier.md`'s Tier 2 section. Picked back up immediately once
  Tier 1's PR merged, satisfying this doc's own explicit sequencing dependency. Relocates
  README's already-shipped, already-tested "Just run it (and remember what it needed)" QuickStart
  logic into `run_setup.bat` itself -- same exit-code branching (0 = ran clean, best-effort
  persist; 2 = malformed header, strip-and-retry-once; other nonzero = fill in what's missing
  without stripping, retry once), not a new mechanism.

  **Hook point: right after `:determine_entry` returns (`run_setup.bat` ~line 980), before the
  pyproject.toml/PEP 723 header/pipreqs block even begins** -- earlier than Tier 1's own insertion
  at `:after_pipreqs_run`, since Tier 2's whole premise is "skip static discovery, use execution
  instead," so it must run before any static-analysis-based source gets a chance to populate
  `requirements.txt` first. Does not need its own PEP-723-awareness: `uvx autopep723 <entry>`
  already respects an existing header on its own.

  **Real design wrinkle resolved during the code-grounded pass (before implementation): `uv add
  --script` only updates the PEP 723 header, not `requirements.txt`.** A naive "run, persist,
  continue" implementation would have left `requirements.txt` empty, since everything downstream
  (the dep-check fast path, heuristic augmentation, the actual install step) all operate on
  `requirements.txt`, never the header directly. Fixed by reusing the ALREADY-EXISTING
  `:extract_pep723_requirements` subroutine (the same one the pre-existing-header case already
  uses) to re-extract the just-updated header straight into `requirements.txt` -- no second
  requirements.txt-writing mechanism was added.

  **Deliberately does NOT set `HP_SKIP_PIPREQS`** -- additive layering, not a replacement:
  pipreqs and Tier 1's own `autopep723 check` merge still run normally afterward, catching
  anything a single execution path didn't happen to exercise (e.g. a conditionally imported
  module whose branch wasn't hit during this particular run). Mirrors Tier 1's own "augment,
  never replace" philosophy.

  **A real, non-hypothetical bug was found and fixed before shipping, via direct reasoning about
  file-descriptor inheritance, not via a test failure.** The Tier 2 helper's `run_script()`
  deliberately inherits stdio for the "run the user's script live" step, so the user sees their
  own program's output exactly like a normal `python entry.py` run. The first draft had the batch
  caller redirect the helper's stdout to a result file to capture its printed result marker --
  copying `tools/pep723_writeback.py`'s proven pattern verbatim. But `pep723_writeback.py` never
  inherits a child's stdio (its own `uv add --script` call is always `capture_output=True`),
  while Tier 2's helper does. Redirecting the OUTER Python process's stdout to a file would have
  meant the INNER `uvx autopep723 <entry>` child process -- which inherits whatever stdio its own
  parent has -- silently redirected its stdout into that same result file too, swallowing the
  user's live script output instead of showing it on the console. Fixed by moving the helper's
  own result marker to **stderr** and having the batch caller redirect only stderr, leaving
  stdout completely unredirected end-to-end. `tests/selfapps_pvw_idempotent.ps1` asserts the stub
  app's own `print()` output appears directly in the bootstrap log, specifically to guard against
  this exact regression recurring.

  **What shipped**: `tools/pvw_known_idempotent.py` (new, canonical source for
  `HP_PVW_IDEMPOTENT`) -- `strip_pep723_block` deliberately duplicated (not imported) from
  `tools/pep723_writeback.py`'s function of the same name, since independently-decoded
  single-file embedded payloads cannot share imports at runtime. The `:pvw_known_idempotent_run`
  subroutine, gated on `HP_PVW_KNOWN_IDEMPOTENT` defined AND `HP_ENV_MODE=uv` AND `HP_ENTRY`
  defined AND the derived `uvx.exe` path existing on disk -- never gates the lane; any failure
  (the run itself failing even after its one retry, the helper payload failing to write) falls
  back gracefully to the Default Path. `tests/test_pvw_known_idempotent.py` (16 unit tests:
  `strip_pep723_block`, dependency-name extraction from `autopep723 check` output, the
  discover-and-persist sequence, and all three exit-code branches via a mocked `subprocess.run`
  that dispatches on argv shape, plus `PayloadSync`). `tests/selfapps_pvw_idempotent.ps1` (new,
  uv lane, non-gating): `HP_SKIP_PIPREQS=1` isolates Tier 2's own contribution (test-level only,
  not how Tier 2 behaves in production), asserts the discovery-succeeded log line, the stub app's
  own stdout passthrough, `requirements.txt` population, and that the app actually builds and
  runs afterward. Doc updates: README's new REQ-005.13 section and `HP_PVW_KNOWN_IDEMPOTENT`
  table row, `docs/agent-ndjson.md`'s new `self.pvw_idempotent.discovery` row registration,
  `docs/agent-interconnect.md`'s new "HP_PVW_KNOWN_IDEMPOTENT execute-mode discovery" section, and
  `docs/plan-autopep723-two-tier.md` itself updated to SHIPPED status throughout -- both tiers of
  that doc are now fully implemented. CLOSED by this PR.

- **Two-tier `autopep723` integration, Tier 1 (REQ-005.12) -- "add `autopep723 check` alongside
  `pipreqs` in the Default Path discovery phase," now SHIPPED.** Full design at
  `docs/plan-autopep723-two-tier.md`; this entry is the historical record of the whole
  investigation through Tier 1 shipping (Tier 2, `HP_PVW_KNOWN_IDEMPOTENT`, shipped the same day
  -- see the entry directly above). Originated from a user-supplied third-party spec proposing (a) this
  Tier 1 discovery augmentation and (b) an opt-in Tier 2 runtime-discovery flag -- the concrete
  design that supersedes `plan-pvw-quickstart.md`'s deferred "Shape B." Found and fixed two real
  problems in the source spec before it could be treated as implementation-ready, both via direct
  testing and source-code reading, not just review:
  - **The proposed v1 command (`uvx autopep723 check . > requirements.autopep.txt`) was broken as
    written.** `autopep723` is strictly single-file (confirmed via its own argument parser -- no
    directory/glob mode exists at all); passing `.` hits `Path.read_text()`'s
    `IsADirectoryError`, silently caught and turned into an empty result with **exit code 0** --
    confirmed directly, reproducibly. The spec's own "autopep723 fail != lane fail" fallback
    would never even trigger, since nothing ever reports nonzero. As designed, the merge would
    have been a permanent no-op on every run. Fixed by targeting the resolved entry file
    (`%HP_ENTRY%`) as shipped, never a directory.
  - **The spec's central claim ("autopep723 check never reports delta, environment-independent")
    is false as a blanket statement -- confirmed by reading `autopep723`'s actual source (pulled
    from the local `uv` cache) and by direct reproduction: a venv with only `requests`
    pre-installed running `autopep723 check` on a script importing `requests` + `click` silently
    dropped `requests` from the output.** Root cause: `get_builtin_modules()` unions
    `sys.builtin_module_names` with `pkgutil.iter_modules()`, which walks whatever Python process
    is actually running the tool -- any package already installed there gets misclassified as
    "not third-party." Confirmed this is invocation-method-dependent, not universal: `uvx
    autopep723 check` is immune to an active `VIRTUAL_ENV` (confirmed directly) but still
    vulnerable to a leaked `PYTHONPATH` (also confirmed directly) -- and a *direct* interpreter
    invocation (no `uvx`) is not protected at all. Full empirical trail lives in
    `docs/agent-lessons-learned.md`'s autopep723 section since it's a standalone, reusable fact,
    not specific to this one plan. **Practical resolution, shipped as designed**: `run_setup.bat`
    invokes via `uvx` (resolved as `%HP_UV_EXE:uv.exe=uvx.exe%`, not a bare PATH lookup or a path
    derived from `HP_UV_BIN` directly -- the latter would silently break under the `PVW_UV_EXE`
    super-user override), and `run_setup.bat` already clears `PYTHONPATH`/`PYTHONHOME` well before
    the discovery phase (REQ-010) -- so Tier 1 as shipped is safe from this hazard as scoped. This
    also resolves, not just caveats, a mystery the original requester raised: a collaborator
    suspected this exact delta bug, lost the specific repro, and couldn't tell if it was a
    miscommunication -- it wasn't; the bug is real, it's just conditional on invocation method in
    a way that made it easy to "fix" by accident between test sessions without anyone identifying
    why.

  **Code-grounded pass (2026-07-19), then implementation (2026-07-20).** Traced the exact
  `run_setup.bat` insertion point (`:after_pipreqs_run`'s `requirements.txt`/
  `requirements.auto.txt` diff computation, before the dep-check fast-path setup), confirmed
  `%HP_ENTRY%` is reliably set there across every reachable code path (one narrow pre-existing
  edge case -- AppleDouble `._`-prefixed shadow files as the only top-level `.py` match -- handled
  via a defensive `if defined HP_ENTRY` guard, not a design change), and settled the merge-target
  question (`requirements.txt` only, not `requirements.auto.txt` -- the existing unconditional pip
  gap-fill step already covers the correctness gap that would otherwise create, with one
  documented, accepted trade-off on conda-vs-pip installation path for a narrow repeat-run case).
  `tests/selfapps_pvw_quickstart.ps1` (Closed Backlog, above) served as the isolated, already-
  passing dry-run proof that the underlying `uv`/`autopep723` mechanics work correctly in this
  exact CI environment, sequenced before this tier's own bootstrapper-integrated code, exactly as
  intended.

  **What shipped**: `tools/autopep_merge.py` (new, canonical source for `HP_AUTOPEP_MERGE`) --
  a small, dedicated helper doing case-insensitive set-union against `requirements.txt`'s existing
  top-level names, plus a defensive trailing-newline repair before appending; always exits 0
  (best-effort, additive-only, never removes or reorders existing content). The `run_setup.bat`
  insertion sits between the REQ-005.5 diff-computation log line and the dep-check fast-path
  reset, gated on `HP_ENV_MODE=uv` AND `HP_ENTRY` defined AND the derived `uvx.exe` path existing
  on disk AND `HP_SKIP_AUTOPEP_DISCOVERY` unset (new suppression-only flag, REQ-019-compliant).
  `tests/test_autopep_merge.py` (18 unit tests: PEP-723-style dependency-array extraction
  including the no-dependencies-key and malformed/error-output cases, name-collision dedup,
  missing-file handling for both inputs, trailing-newline repair, and `PayloadSync`).
  `tests/selfapps_autopep_discovery.ps1` (new, uv lane, non-gating): isolates Tier 1's own
  contribution by setting `HP_SKIP_PIPREQS=1` so the merged `requirements.txt` is populated by
  autopep723 discovery alone (no other source present), then asserts the app actually builds and
  runs from it -- not just that a log line appears. Doc updates: README's new REQ-005.12 section
  and `HP_SKIP_AUTOPEP_DISCOVERY` table row, `docs/agent-ndjson.md`'s new
  `self.autopep_discovery.merge` row registration, `docs/agent-interconnect.md`'s new "autopep723
  discovery merge (REQ-005.12, Tier 1)" section (documents the `:after_pipreqs_run` neighbor
  dependency and the `HP_UVX_EXE`-derivation-from-`HP_UV_EXE` decision), and
  `docs/plan-autopep723-two-tier.md` itself updated to SHIPPED status throughout.

  What held up unchanged from the original spec review: `uv add --script` over `autopep723 add`
  for writeback (already established elsewhere), UV-only writeback (no other package manager has
  an equivalent mechanism), and Tier 2's exit-code branching being a relocation of README's
  already-shipped, already-tested QuickStart logic rather than a new mechanism -- confirmed true
  when Tier 2 shipped the same day (see the entry directly above). CLOSED by this PR (Tier 1
  only; Tier 2 shipped separately, same day).

- **PVW QuickStart CI dry-run test (`tests/selfapps_pvw_quickstart.ps1`, new, uv lane only)**:
  requested directly by the maintainer as "a good isolated dry run for the next two before any
  bootstrapper integration" -- i.e. proof, in real CI, that the underlying `uv`/`autopep723`
  mechanics README's "PVW QuickStart" section documents actually work as written, BEFORE
  `docs/plan-autopep723-two-tier.md`'s Tier 1 and Tier 2 build bootstrapper-integrated logic on
  top of the same mechanics. Two scenarios (`QUICKSTART_SCENARIO=check`/`run`), each copying the
  relevant README command close to verbatim (the "spaced out" form for `run`, filename
  substituted only) -- including README's own `irm https://astral.sh/uv/install.ps1 | iex`
  uv-acquisition line, so the test is self-contained and does not depend on any other CI step's
  PATH state (`run_setup.bat`'s own uv download is process-local PATH, invisible to a separate
  PowerShell CI step). Not a `run_setup.bat` test at all -- standalone `uv`/`autopep723` usage
  only. `check` validates the read-only `uvx autopep723 check <file>` command (exit 0, dependency
  discovered, file byte-for-byte unchanged) -- this is the exact call Tier 1 will make against
  `%HP_ENTRY%`. `run` validates the full persist-on-success one-liner (script's own stdout came
  through, proving real execution; success message printed; PEP 723 header now contains the
  dependency; no `.bak` left behind on the clean-header path) -- this is the exact logic Tier 2's
  `HP_PVW_KNOWN_IDEMPOTENT` relocates into `run_setup.bat`. Verified locally before shipping: the
  underlying `uv`/`autopep723` round-trip (check -> extract dependency names via regex -> `uv add
  --script`) reproduced directly against a real `uv` 0.8.17 binary, then the actual `.ps1` file's
  own logic re-verified end-to-end via `pwsh` (both scenarios, `pass:true`, real NDJSON rows) --
  the only piece that could not be locally verified is the `irm | iex` uv-acquisition line itself,
  blocked by this sandbox's proxy restrictions on `releases.astral.sh`/`github.com` (identical
  limitation to every other network-dependent CI step in this repo, e.g. Miniconda/embed-Python
  downloads -- not something local testing has ever been able to cover). **Found and fixed one
  real scanner-compatibility bug before shipping**: the first draft computed the NDJSON row id
  once into a `$ndjsonId` variable and passed it via `-Id $ndjsonId` at both call sites --
  `tools/check_ndjson_registry.py`'s PowerShell scanner only matches a LITERAL `-Id '...'` string
  at the call site (documented in `selfapps_pep723_writeback.ps1`'s own `Write-Pep723Row` comment,
  which this file should have followed from the start), so the scanner reported both new rows as
  "registered in docs but no matching code emission site found" on the very first
  `check_ndjson_registry.py` run. Fixed by branching on `$scenario` and using a literal `-Id`
  string in each branch instead -- confirmed the registry check goes clean afterward. Wired into
  `batch-check.yml` as two new non-gating steps (own `continue-on-error: true` each, matching the
  sibling PEP 723 write-back steps' established per-step pattern) right after the write-back
  block. `docs/agent-ndjson.md` updated with the two new row IDs in the same commit. Deliberately
  does not add explicit `upload-artifact` path entries for this test's scratch directories (unlike
  most sibling tests) -- there is no `run_setup.bat` bootstrap log to capture here, and the NDJSON
  `details` field already carries the load-bearing evidence (exit codes, stdout matches, the exact
  success/failure message); the full-tree `diag-selftest-*` artifact still captures everything at
  a coarser level if ever needed. Distinct from the still-not-built "standalone downloadable
  `pvw_quickstart.ps1` file" mentioned in Active Backlog item 8's history (a packaged script FOR
  END USERS to run themselves) -- this is a CI test, not a user-facing deliverable. CLOSED by this
  PR.
- **`embed_pyver_check.py`'s unreachable "fellback" tag for above-ceiling requests (Active
  Backlog item 2)**: `main()`'s second early-return (after `resolve_table_entry`, firing when the
  resolved `minor` equals `LATEST_MINOR`) previously always wrote `"unchanged|{minor}"`, even
  when `resolve_table_entry` reached that branch via its own fallback path (`fell_back=True` --
  an above-ceiling request, e.g. `python>=3.99`). Confirmed via `ResolveTableEntry`'s existing
  tests that this early-return is ONLY reachable through the fallback path (an exact match for
  `LATEST_MINOR` is already intercepted by `main()`'s first early-return, one guard clause
  earlier) -- so `fell_back` is always `True` here, and the fix writes `"fellback|{minor}"`
  unconditionally rather than adding a now-always-true conditional. This makes the
  `:embed_pyver_check_tagcheck` WARN (`run_setup.bat`, "requested Python not in embed table;
  using ... instead") reachable for an above-ceiling request too, matching the below-floor
  request's already-correct behavior -- purely a diagnostic-visibility fix, the actual behavior
  (falling back to latest, no swap needed) is unchanged either way. Added `MainDispatch` to
  `tests/test_embed_tier.py` (3 new tests) exercising `main()`'s two early-return branches
  directly, including the specific regression this fix targets
  (`test_above_ceiling_request_is_fellback_not_unchanged`); the actual swap path (exact in-table
  match or below-floor fallback) is untouched by this fix and already has real end-to-end CI
  coverage via `self.embed.fallback.real`, so it wasn't re-tested here with mocked network calls.
  **Hit the CMD 8191-char line-length budget for real while writing this**: an initial, more
  verbose comment explaining the fix pushed `HP_EMBED_PYVER_CHECK`'s line to 8395 chars (204 over
  budget) -- trimmed to a 2-line comment, landing at 452-char margin. Re-encoded and re-synced
  `run_setup.bat`'s `HP_EMBED_PYVER_CHECK` line; `test_embed_tier.py`'s existing
  `BatchPythonConsistency`/`PayloadSync` tests confirm the batch-side constants and payload stay
  in sync. CLOSED by this PR.
- **`HP_DETECT_VISA` false-positive regex fix (Active Backlog item 10, found during the payload
  promotion above, fixed in its own isolated commit per that entry's own stated precedent)**:
  `PATTERNS` in `tools/detect_visa.py` now anchors on the FULL module name (`pyvisa`/`visa`) with
  a trailing `\b`, instead of the truncated `pyvis`/`vis` prefixes that previously had no boundary
  at all. **The exact regex shipped differs from the backlog entry's own literal suggestion, and
  deliberately so**: that entry proposed adding `\b` immediately after the truncated prefixes
  (`pyvis\b`, `vis\b`) -- verified directly, before writing any code, that this literal suggestion
  is wrong and would have introduced a regression: `\b` only matches at a word/non-word character
  transition, and there is no such transition between "vis" and the "a" in "visa" (both are word
  characters), so a `vis\b` pattern fails to match the genuine, already-tested `import visa` case.
  The correct fix anchors the boundary after the COMPLETE correct word instead of after a
  truncated prefix (`pyvisa\b`, `visa\b`) -- confirmed via direct regex testing before implementing
  that this excludes all three cited false positives (`import pyvista`, `import vision`,
  `import pyviscoelastic` -- none of these contain "pyvisa"/"visa" as a literal substring, so the
  fix rejects them structurally, not just via the boundary) while still matching every existing
  true-positive case (`import pyvisa`, `from pyvisa import ...`, `import visa`) AND a dotted
  submodule import (`import pyvisa.constants`, `from pyvisa.constants import ...` -- `\b` still
  matches before a non-word `.` character). `tests/test_detect_visa.py`'s
  `test_import_pyvista_false_positive_documented_not_fixed` flipped to
  `test_import_pyvista_false_positive_fixed` (now asserts `"0"` instead of `"1"`) exactly as that
  entry predicted; added `test_import_vision_false_positive_fixed`,
  `test_import_pyviscoelastic_false_positive_fixed`, and `test_dotted_submodule_import_still_matches`
  as new coverage (15 total tests, up from 12). Re-encoded and re-synced `run_setup.bat`'s
  `HP_DETECT_VISA` line (4958-char margin under the CMD 8191-char budget). Audited
  `tests/selfapps_pyvisa.ps1` (the only other test file referencing pyvisa/NI-VISA behavior) and
  confirmed it only ever uses plain `import pyvisa`, unaffected by the fix. CLOSED by this PR.
- **Mac-garbage filter for entry detection (first of the two Cross-platform pre-flight checks
  items, see the remaining System-directory guard bullet in Active Backlog)**: `tools/find_entry.py`'s
  `is_py()` now excludes `._`-prefixed names (macOS AppleDouble metadata files, e.g. `._main.py`)
  the same way it already excluded `~`-prefixed names, closing a real, common cross-platform
  papercut when a Windows user unzips something a Mac user zipped. `HP_FIND_ENTRY`'s embedded
  base64 payload re-synced to match (`tests/test_find_entry.py`'s `PayloadSync` test confirms
  byte-equality); new `test_apple_double_metadata_file_excluded` case added.
  **Investigated and found NOT applicable, no action needed**: the backlog item's original text
  also called for "skipping any `__MACOSX` directory in the same walk." Traced `main()`'s actual
  file discovery (`os.listdir(".")`, non-recursive, filtered through `is_py()`'s own
  `os.path.isfile()` check) and confirmed a `__MACOSX` folder -- a directory, not a `.py` file --
  can never match `is_py()` regardless of any prefix filter, since `os.path.isfile()` already
  excludes it by construction. No code change was needed or made for this half of the original
  item; noted here so it is not mistaken for an oversight later.
- **`HP_DETECT_PY` promoted to canonical-source-plus-`PayloadSync`-plus-logic-test (first of the
  six-payload backlog item, now shipped alongside `HP_PYPROJ_DEPS` below -- see Active Backlog item
  7 for the remaining four)**: extracted the
  embedded payload to `tools/detect_python.py`, verified the functional code is byte-identical to
  what was already embedded (only a new module docstring was added, mirroring the
  `find_entry.py`/`collect_submodules.py` header convention), then re-encoded and re-synced
  `run_setup.bat`'s `HP_DETECT_PY` line (well within the CMD 8191-char budget -- 1552-char
  margin). Added `tests/test_detect_python.py`: a `PayloadSync` byte-equality test plus 20 total
  unit tests covering `pep440_to_conda` (the same 6 cases already exercised by
  `tests/dynamic_tests.py`'s `dp.pep440` rows, kept in sync rather than duplicated, plus 5 new
  edge cases: single-digit `~=`, empty spec, unmatched clause, duplicate-clause dedup, comma
  whitespace tolerance) and `detect_requires_python`'s REQ-004 Tier 1/2 precedence (runtime.txt
  wins over pyproject.toml when both exist; pyproject.toml alone; missing files; a patch version
  in runtime.txt is accepted but not forwarded, since providers pin by minor only; an unparseable
  runtime.txt falls through to pyproject.toml rather than failing; single- vs double-quoted
  `requires-python` values). **Correction to this backlog item's own original wording**: it
  previously said `HP_DETECT_PY` had "zero automated test coverage of any kind" -- not quite
  accurate even before this change: `tests/dynamic_tests.py` already exercised
  `pep440_to_conda`/`detect_requires_python` via `dp.pep440`/`dp.detect.runtime`/
  `dp.detect.pyproject` rows (decoding and importing the embedded payload at real-CI runtime).
  That coverage is real but Windows-CI-only, has no `PayloadSync` guarantee, and is thinner than a
  dedicated suite -- the distinction this backlog item is actually drawing is the dedicated,
  cross-platform, locally-runnable `pytest tests/test_*.py` pattern, not "any coverage at all".
  Updated README's "Rebuilding embedded helper payloads" inventory table (7 of 16 payloads now
  have canonical source + `PayloadSync`, not 6; `HP_DETECT_PY` moved out of the zero-coverage
  list). CLOSED by this PR (only the `HP_DETECT_PY` slice; the item stays open in Active Backlog
  for the remaining five payloads).
- **`HP_PYPROJ_DEPS` promoted to canonical-source-plus-`PayloadSync`-plus-logic-test (second of the
  six-payload backlog item, now shipped alongside `HP_DETECT_VISA` below -- see Active Backlog
  item 7 for the remaining three)**: extracted
  the embedded payload to `tools/pyproj_deps.py`, verified byte-identical to what was already
  embedded (docstring-only addition), then re-encoded and re-synced `run_setup.bat`'s
  `HP_PYPROJ_DEPS` line (3410-char margin under the CMD 8191-char budget). Added
  `tests/test_pyproj_deps.py`: 16 total tests including a `PayloadSync` byte-equality check. The
  script is a flat, top-level `sys.exit()`-based script with no importable functions (unlike
  `find_entry.py`/`detect_python.py`), so it is exercised via subprocess, mirroring
  `test_find_entry.py`'s pattern. The interesting code path -- the regex-based char-by-char
  dependency-array walk that only runs when `tomllib` is unavailable -- turned out to be
  essentially untestable via the obvious route (this sandbox and real CI both run Python 3.11+,
  so `tomllib` is always importable, and a `[project].dependencies` key that tomllib CAN parse
  never falls through to the regex path at all). Solved by shadowing `tomllib` with a stub module
  (`raise ImportError` at import time) placed on `PYTHONPATH` ahead of the real stdlib path for
  the subprocess call -- confirmed directly that this reliably reproduces the script's own
  `try: import tomllib / except ImportError: tomllib = None` branch without needing an actual
  pre-3.11 interpreter. This let 9 of the 16 tests exercise the fallback path for real, including
  its own independent malformed-`[project`-header detection (a second, narrower TOML-parse-error
  check that only matters when tomllib itself isn't there to catch it) and the double-gate that
  `[tool.other].dependencies` never bleeds into a `[project]` table lacking its own key.
  **Found and documented, not fixed, a genuine pre-existing minor behavioral difference between
  the two paths**: tomllib properly unescapes a backslash-escaped quote inside a dependency
  string (`weird\"quote` -> `weird"quote`), but the regex fallback's char-by-char walk only skips
  over the escaped character to avoid stopping early -- it does not strip the backslash from the
  collected text, so the same input comes out as `weird\"quote` (backslash intact) via the
  fallback. Confirmed via direct side-by-side reproduction, not just inferred from reading the
  code. Left as-is and captured in a test asserting the fallback's actual behavior, since
  "fixing" it would be a functional change out of scope for a payload-promotion pass, and
  real-world `pyproject.toml` dependency strings essentially never contain escaped quotes.
  Updated README's inventory table (8 of 16 payloads now have canonical source + `PayloadSync`).
  CLOSED by this PR (only the `HP_PYPROJ_DEPS` slice; the item stays open in Active Backlog for
  the remaining four payloads: `HP_DEP_CHECK`, `HP_DETECT_VISA`, `HP_ENV_STATE`,
  `HP_FAILFAST_PROBE`).
- **`HP_DETECT_VISA` promoted to canonical-source-plus-`PayloadSync`-plus-logic-test (third of the
  six-payload backlog item, see Active Backlog item 7 for the remaining three)**: extracted the
  embedded payload to `tools/detect_visa.py`, verified byte-identical to what was already embedded
  (docstring-only addition), then re-encoded and re-synced `run_setup.bat`'s `HP_DETECT_VISA` line
  (5550-char margin under the CMD 8191-char budget). Added `tests/test_detect_visa.py`: 12 total
  tests including a `PayloadSync` byte-equality check, exercised via subprocess against a crafted
  temp project directory (mirrors `test_find_entry.py`'s pattern), covering positive/negative
  detection, the `~`/`.`-prefixed dir/file skip rules, and recursive nesting. **Found and
  documented, not fixed, a real (non-hypothetical) false-positive**: `PATTERNS`'s two regexes have
  no word-boundary anchor after the letters they match (`pyvis`/`vis`), so `import pyvista` (a
  real, popular, unrelated 3D-visualization package) -- confirmed via direct reproduction, along
  with `import vision`/`import pyviscoelastic` -- also matches, incorrectly triggering the REQ-008
  NI-VISA driver install branch for apps that have nothing to do with instrument control. Unlike
  the `HP_PYPROJ_DEPS` escape-quote finding (genuinely rare in practice), this one is realistically
  reachable by any user whose app happens to import a `vis`/`pyvis`-prefixed package -- added as a
  new Active Backlog item 10 (not fixed in this pass, consistent with the escape-quote precedent:
  a regex behavior change belongs in its own isolated, reviewable commit) with a concrete fix
  shape (add `\b` after each matched prefix) and the exact existing test that should flip once
  fixed. Updated README's inventory table (9 of 16 payloads now have canonical source +
  `PayloadSync`). CLOSED by this PR (only the `HP_DETECT_VISA` promotion slice; the false-positive
  fix itself is tracked separately as Active Backlog item 10; three payloads remain in item 7:
  `HP_DEP_CHECK`, `HP_ENV_STATE`, `HP_FAILFAST_PROBE`).
- **`HP_DEP_CHECK` promoted to canonical-source-plus-`PayloadSync`-plus-logic-test (fourth of the
  six-payload backlog item, see Active Backlog item 7 for the remaining two)**: extracted the
  embedded payload to `tools/dep_check.py` -- unlike the previous three payloads, this one already
  had a proper functional docstring (matching the `parse_warn.py` precedent), so the only addition
  was a short "canonical source" note for consistency with the other promotions, and it already
  exposes importable functions (`parse_lock`, `parse_reqs`, `main`) rather than being a flat
  script. Re-encoded and re-synced `run_setup.bat`'s `HP_DEP_CHECK` line (4604-char margin under
  the CMD 8191-char budget). Added `tests/test_dep_check.py`: 16 total tests -- `parse_lock`/
  `parse_reqs` take an explicit path argument, so most are called directly (name normalization,
  version-specifier and extras stripping, comment/blank-line skipping, missing-file handling);
  `main()` reads hardcoded relative filenames from the current directory, so its six run-vs-skip
  decision paths (no lock file, lock present with no reqs file, empty lock, empty reqs, all reqs
  covered, a genuinely missing req) are exercised via subprocess with `cwd` set to a crafted temp
  directory, mirroring `test_find_entry.py`'s pattern. Updated README's inventory table (10 of 16
  payloads now have canonical source + `PayloadSync`). CLOSED by this PR (only the `HP_DEP_CHECK`
  promotion slice; two payloads remain in item 7: `HP_ENV_STATE`, `HP_FAILFAST_PROBE`).
- **`HP_ENV_STATE` promoted to canonical-source-plus-`PayloadSync`-plus-logic-test (fifth of the
  six-payload backlog item, see Active Backlog item 7 for the remaining one)**: extracted the
  embedded payload to `tools/env_state.py` -- like `HP_DEP_CHECK`, already had a proper functional
  docstring, so the only addition was a short "canonical source" note, and it already exposes
  importable functions (`read_state`, `write_state`, `check_state`). Re-encoded and re-synced
  `run_setup.bat`'s `HP_ENV_STATE` line (4568-char margin under the CMD 8191-char budget). Added
  `tests/test_env_state.py`: 14 total tests. All three functions reference module-level
  `STATE_FILE`/`LOCK_FILE` constants (CWD-relative filenames, not parameterized) and read
  `ENVNAME`/`ENV_PATH`/`HP_ENV_MODE` from `os.environ`, so tests patch those module attributes
  (mirrors `test_detect_python.py`'s `RUNTIME_PATH`/`PYPROJECT_PATH` patching technique) and
  `os.environ` via `patch.dict(..., clear=True)` for full isolation from the real process
  environment, rather than invoking a subprocess. Covers `read_state`/`write_state` round-tripping
  (missing file, malformed JSON, env-var defaults) and `check_state`'s full run-vs-skip decision
  matrix (no state file, `ENVNAME` unset, name mismatch, non-conda `envMode`, empty `envPath`,
  missing `python.exe`, lock-size mismatch, and the all-valid skip case). Updated README's
  inventory table (11 of 16 payloads now have canonical source + `PayloadSync`). CLOSED by this PR
  (only the `HP_ENV_STATE` promotion slice; `HP_FAILFAST_PROBE` -- PowerShell, not Python -- is
  the only payload remaining in item 7).
- **`HP_FAILFAST_PROBE` promoted to canonical-source-plus-`PayloadSync`-plus-logic-test (sixth and
  final payload of the six-payload backlog item -- item 7 is now fully CLOSED)**: extracted the
  embedded payload to `tools/failfast_probe.ps1` -- the first PowerShell (not Python) canonical
  source in this promotion sequence, mirroring the `tools/embed_extract.ps1` precedent: the
  script itself never had a standalone source file or a header comment (only a `rem`-prefixed
  "decoded content" echo block sitting next to the `set "HP_FAILFAST_PROBE=..."` line in
  `run_setup.bat`, the same convention `HP_FAST_CHECK` still uses), so the new file's header
  comment folds that existing decoded-content block's information into a proper docstring-style
  comment (purpose, the never-`Kill()` invariant, the env-var input contract, the
  single-argument-only constraint on `HP_PROBE_ARGS`, and a "canonical source" pointer) while
  keeping the functional body byte-identical (diffed directly against the prior embedded payload
  before re-encoding). The redundant `rem HP_FAILFAST_PROBE decoded content:` echo block in
  `run_setup.bat` was removed in the same pass, since the same information now lives in the
  payload's own header comment (matching how `HP_EMBED_EXTRACT`/`HP_EMBED_PYVER_CHECK` already
  carry their own header comments instead of a separate `rem` block). Re-encoded and re-synced
  `run_setup.bat`'s `HP_FAILFAST_PROBE` line (4439-char margin under the CMD 8191-char budget).
  Added `tests/test_failfast_probe.py`: 8 tests, all exercised end-to-end via a real `pwsh`
  subprocess (no importable functions exist -- the script reads env vars and prints one line to
  stdout) covering fast-exit classification (`exceeded=0`) with both zero and nonzero exit-code
  passthrough, probe-window-exceeded classification (`exceeded=1`) with the true final exit code
  still captured after the unbounded second wait, default-vs-caller-specified output-path
  behavior, stdout/stderr capture content, and a `PayloadSync` byte-equality check
  (CRLF/LF-normalized, per the `.ps1` `.gitattributes` `eol=crlf` gotcha documented in
  `docs/agent-lessons-learned.md` "Embedded Helper Update Workflow"). **One test iteration
  surfaced a real, pre-existing constraint the script's own header comment already documented but
  this promotion pass is the first to have verified empirically**: an initial test attempt passed
  a two-token string (`"<path> 5"`) via `HP_PROBE_ARGS` expecting it to arrive as two CLI
  arguments; because `$si.Arguments = '"' + $rawArgs + '"'` wraps the ENTIRE string in one pair of
  quotes, the whole two-token string is handed to the child process as a single literal
  (nonexistent) filename, which the child interpreter reports as exit code 2 ("can't open file"),
  not as a second positional argument. This is not a bug -- it is exactly the documented
  single-argument-only contract -- but the test suite now asserts this behavior explicitly
  (`ArgsIsSingleArgumentOnly`) rather than silently avoiding it, so a future change to the
  quoting logic that relaxes or breaks this constraint is caught either way. Updated README's
  inventory table (12 of 16 payloads now have canonical source + `PayloadSync`; the "no automated
  test coverage" list is now empty -- `HP_CONDARC` remains static config, correctly out of scope).
  CLOSED by this PR (final slice of Active Backlog item 7; item removed from Active Backlog).
- **System-directory guard (second and final half of the Cross-platform pre-flight checks item --
  now fully closed)**: `run_setup.bat` now aborts early (`exit /b 1`, plain-language message) when
  the script root resolves under `%WINDIR%`, `%ProgramFiles%`, or `%ProgramFiles(x86)%`. Placed
  right after the existing OneDrive guard, matching its style, but check-and-abort rather than
  warn-only -- unlike the OneDrive/path-length/disk-space guards (marginal conditions that MIGHT
  fail), a script dropped into a system folder without elevation will essentially always fail on
  write-permission errors several steps in (creating `~setup.log`, `~uv_bin`, `.uv_env`, etc. right
  next to itself), so a clear early abort is kinder than a cryptic failure deep in the bootstrap.
  Detection uses `findstr` substring matching (mirrors the existing top-of-file UNC-path check)
  rather than the `%VAR:%OTHER%=%` nested-substitution idiom, since the latter has no existing
  precedent anywhere in this file and could not be verified against a real cmd.exe from this
  sandbox. **A real bug shipped in the first version and was caught by the new test's own first
  real CI run**: the `findstr /C:"..."` search patterns originally ended in a single backslash
  immediately before the closing quote (e.g. `%WINDIR%\"`), which per the standard Windows
  argv-parsing rule `findstr.exe` itself applies to its own command line, escapes the quote
  instead of closing it -- silently corrupting the search pattern (and swallowing the trailing
  `>nul`) so the guard could never fire. Fixed by doubling the trailing backslash
  (`%WINDIR%\\"`), which collapses to the intended single literal backslash while letting the
  quote close normally; verified against a direct Python re-implementation of the parsing rule,
  not just asserted. See `docs/agent-lessons-learned.md`'s new "A single trailing backslash
  before a closing quote silently corrupts a subprocess argument" entry for the full mechanism
  and a rule of thumb for future `findstr`/subprocess-argument call sites. `%WINDIR%`/
  `%ProgramFiles%` are each guarded with their own `if defined` check before the `findstr` call
  (an undefined variable would otherwise expand to an empty search pattern, which is not itself
  a false-positive risk here since `HP_SCRIPT_ROOT` always ends with a trailing backslash the
  pattern also requires, but the guard is kept anyway for defensive parity with the disk-space
  guard's own `if defined HP_FREE_GB` gate). `%ProgramFiles(x86)%` is copied to a plain-named
  `HP_PF86` variable first, since referencing `%ProgramFiles(x86)%` directly as a bare token inside
  `if defined ...` risks cmd's parser misreading the literal parentheses in the variable name.
  New behavioral test `self.warn.sysdir` (`tests/selftest.ps1`) creates a real directory under
  `%WINDIR%\Temp` (writable without elevation, unlike Program Files) and runs the bootstrapper
  there for real -- the same "real environmental trigger" approach as the existing OneDrive test,
  not a new `HP_TEST_FORCE_*` scaffolding flag -- asserting the `[ERROR] System-directory guard`
  message appears and the process exits 1. No static `harness.ps1` check was added, matching the
  existing precedent that the OneDrive/path-length/disk-space guards are covered by behavioral
  tests only, not a static string-presence check. CLOSED by this PR (both halves of the
  Cross-platform pre-flight checks backlog item are now shipped).
- **PEP 723 dependency write-back via `uv add --script` (REQ-005.11)**: full design at
  `docs/plan-pep723-writeback.md`. Promotes a resolved dependency set into the entry file's own
  PEP 723 header after a fresh, fully-successful uv-mode dependency install or a fully-successful
  warnfix repair round, so the pin becomes part of the user's own source rather than only a
  transient `requirements.txt`/lock file this bootstrapper manages. v1 scope: `HP_ENV_MODE=uv`
  only, best-effort/non-gating (any failure logs a `[WARN]` and the run continues unaffected).
  Shipped in two loops per the plan's own Part 4 sizing split:
  - **Loop 1** (PR #349): the two hook points (`:pep723_writeback`, called from `:lock_done` for
    the fresh trigger and from the warnfix repair block for the warnfix trigger), the
    `HP_UV_INSTALL_OK` confirmed-installed gate (reset on every `:after_env_mode_selection` entry
    for REQ-009 cascade re-entrancy), `tools/pep723_writeback.py` (embedded as
    `HP_PEP723_WRITEBACK`; strip-and-retry-once on uv's exit code 2, encoding pre-check, file-lock
    canary, `.py.lock` sidecar check), the `HP_SKIP_PEP723_WRITEBACK` opt-out flag (`[REQ-019]`),
    and the three simplest/most load-bearing test scenarios (`fresh`/`idempotent`/`skipflag`).
    A same-PR self code-review pass (Codex reviewer was unavailable/rate-limited; 8 parallel
    finder-angle agents against the diff) found and fixed two real, confirmed correctness bugs
    before merge: `read_packages()` didn't filter pip-only requirement-file directives (`-e`,
    `--hash`, ...), which exit uv's clap parser with the SAME code 2 used to detect a malformed
    existing header -- confirmed directly against a real `uv` binary that this would wrongly
    strip a perfectly valid header; and the exit-code-2 strip/retry path read the entry file in
    text mode without `newline=""`, silently collapsing all CRLF in the whole file to LF on both
    the stripped write and the restore-on-double-failure write, violating the feature's own "no
    line-ending normalization, anywhere, ever" rule -- also confirmed via direct repro. Also added
    a `subprocess` timeout on the `uv add --script` call (same bug class already fixed once for
    `tools/embed_pyver_check.py`) and reordered `:pep723_writeback`'s gate checks so a
    dependency-free (stdlib-only) app no longer gets a misleading "install did not fully succeed"
    log line.
  - **Loop 2**: the five adversarial-input test scenarios (`malformed`, `trailing_ws_malformed`,
    `existing_lockfile`, `non_utf8`, `warnfix`) and CI wiring. Confirmed via direct local testing
    (a scratch `pipreqs` 0.4.13 venv, built from wheels since docopt's sdist doesn't build under
    modern setuptools) that pipreqs crashes with an unhandled `UnicodeDecodeError` on non-UTF-8
    source regardless of a PEP 263 coding-cookie override -- a pre-existing limitation independent
    of this feature, not fixed here -- so the `non_utf8` and `warnfix` scenarios set
    `HP_SKIP_PIPREQS=1` to keep pipreqs away from the crafted entry file entirely. Wired into the
    non-gating `uv` lane only for this first CI pass (not the gating `real` lane) so these
    brand-new scenarios can prove out in real Windows CI without risking a merge block; promoting
    to `real`/`conda-full` is a natural follow-up once stable, mirroring how `self.cascade.exec`
    graduated from uv-lane-only. `pip-compile-multi` and `vulture` (researched alongside the
    original design) were **not applicable** to this repo and were not carried forward.
- **Three small hardening/cleanup items from the reorder's research pass**: (1)
  `:conda_base_update`'s inline `-Command` PowerShell (run_setup.bat, `:conda_base_update`)
  rewritten to raw .NET APIs (`[System.IO.File]::Exists`/`ReadAllText`/`WriteAllText`,
  `[datetime]::Now`) in place of `Test-Path`/`Get-Content`/`Get-Date`/`Set-Content` -- closes the
  plausible (never confirmed; masked by an existing `try/catch`) Windows PowerShell 5.1
  `Microsoft.PowerShell.Utility` module-autoload gap documented in
  `docs/agent-lessons-learned.md`'s "Prefer raw .NET types over Utility-module cmdlets" entry;
  notably `Get-Date` needed replacing too, not just `Get-Content`/`Set-Content`, since it lives in
  the same module and would fail identically if the gap were ever triggered here. All three
  PowerShell snippets stayed inline `-Command "..."` one-liners (not converted to an emitted
  `.ps1` file) since the .NET replacements use only single-quoted PowerShell string literals, so
  no literal `"` was ever introduced into the `-Command` body -- the quoting hazard that would
  have forced the more invasive `.ps1`-file conversion never actually applied once written out
  correctly. (2) `tests/harness.ps1`'s `batch.req009.provider_logs` static check extended with a
  5th pattern (`Embedded Python`) and retitled "all five provider log lines" -- it previously only
  asserted the pre-Tier-5 four providers (UV/Conda/Local venv/System Python), never covering
  embed's own `[BOOT] REQ-009: Selected Python provider: Embedded Python (python.org).` line even
  though embed shipped as a fifth tier. (3) The embed-tier declaration-block comment at
  run_setup.bat ~line 163 (`rem REQ-009 Tier 5: embeddable-Python fallback...`) still read "last
  resort when uv/conda/venv/system all fail" -- stale since the REQ-009 provider-chain reorder
  made embed execute 3rd (right after conda), not last; this was missed during that reorder
  because only the two dispatch-chain sections' own comments were fixed at the time, not this
  earlier declaration-block comment. Updated to state the tier's actual position and rationale
  (front-loaded so a pinned runtime.txt/pyproject.toml version is honored before falling back to
  ambient venv/system Python). All three were confirmed via a dedicated research pass (which also
  covered two items that stayed open -- see Active Backlog -- and the embed-fallback-URL question,
  which resolved to "no action" -- see Known Findings). CLOSED by this PR.

- **Embed version table quarterly-maintenance-checklist entry**: the Tier 5 design doc stated
  the `EMBED_PYTHON_TABLE` in `tools/embed_pyver_check.py` should refresh on the same quarterly
  cadence as the pipreqs pin, but no corresponding entry existed in "Periodic Maintenance
  Checks." Added an "Embed version table (REQ-009 Tier 5)" entry there, recording the current
  table range (3.10-3.14) and going-forward checks (new CPython minors, patch EOL within a
  pinned minor, whether `FLOOR_MINOR` should advance to track five-minors-behind-latest). Also
  noted that `tests/test_embed_tier.py`'s `BatchPythonConsistency` test already catches a
  batch/table cross-reference drift in CI automatically, independent of the quarterly scan.
  Doc-only. CLOSED by this PR.

- **REQ-009 provider-chain reorder (`uv -> conda -> embed -> venv -> system`)**: the embed tier
  (Tier 5 by naming/history) moved from last-resort (after venv and system) to right after conda,
  so a user who pinned a specific Python version via `runtime.txt`/`pyproject.toml` still gets it
  via a fresh checksummed python.org download when uv/conda are unreachable, instead of silently
  falling back to whatever's already ambient on the machine (venv/system just wrap the ambient
  interpreter; they cannot acquire a different one). System stays absolute final regardless,
  since it's the only tier gated by the REQ-014 consent prompt. Both dispatch mechanisms that
  encode provider order moved together: `:handle_conda_failure` (the linear initial fallback
  chain) and `:provider_cascade` (the goto-based, re-entrant post-warnfix cascade -- added a new
  `:cascade_from_embed` label + `HP_CASCADE_TRIED_EMBED` guard, deleted `:cascade_from_system` +
  `HP_CASCADE_TRIED_SYSTEM` since system has no cascade target now, exactly mirroring how embed
  had none before). Confirmed via a full repo-wide trace that no downstream consumer of
  `HP_ENV_MODE`/`HP_ENV_READY` needed to change (every consumer does pure exact-string-equality,
  order-agnostic) -- only the two dispatch chains and their comments moved. Tier numbering
  ("Tier 4" = system, "Tier 5" = embed) was deliberately kept as a historical/naming label, not
  renumbered to match new execution order, since renumbering would touch ~15 comment sites plus
  two docs files for zero functional benefit (the load-bearing NDJSON `id` fields are not
  tier-numbered). `tests/selfapps_ux_hardening.ps1`'s `self.embed.fallback.decline`/`.real` and
  `tests/selfapps_cascade.ps1`'s `self.cascade.exec` updated to match, including new assertions
  that prove the reordered edges actually fire (not just that embed is reachable). See
  `docs/agent-interconnect.md` "Standalone Python-download tier" for the full ordering rationale
  and dispatch-chain detail. CLOSED by this PR.

- **Embed tier's version-swap mechanism was dead code (correctness bug, found via code review of
  the shipped Tier 5 PR)**: the "pull latest, then swap to the user's requested Python version"
  design -- the core value proposition of the embed tier's two-stage split -- had never actually
  executed, in production or in CI. The version-check-and-swap sequence in `run_setup.bat` was
  wrapped in one parenthesized `if not errorlevel 1 ( ... )` block; a `for /f` loop inside that
  block set `HP_EMBED_SWAP_DIR`/`_TAG`/`_MINOR` from the Python stage's output, and code later in
  the SAME block read `%HP_EMBED_SWAP_DIR%` to decide whether to swap -- but CMD's parse-time
  `%VAR%` expansion substitutes every `%VAR%` in a parenthesized block using the value from
  BEFORE the block began, not a value a `for /f` loop set during the same block's own execution
  (the exact bug class documented in `docs/agent-lessons-learned.md`'s "Provider-cascade
  dispatch is goto-based on purpose", previously hit by the drag-and-drop empty-filename bug and
  the fail-fast-probe `%ERRORLEVEL%` bug). Since `HP_EMBED_SWAP_DIR` was never set earlier in the
  subroutine, that read was always empty, so the swap body never ran regardless of what version
  was actually requested. No test caught it because `self.embed.fallback.real` never requests a
  non-default version through this tier. Fixed via goto-based dispatch, matching this file's
  established fix pattern for this bug class. CLOSED by this PR.

- **REQ-013 connectivity-check retry hardening (found via a real CI failure analysis, requested
  by the user after having to manually retrigger PR #336)**: `:check_net_after_dl_fail` did
  exactly one `ping -n 1 8.8.8.8` and, if that failed, exactly one `curl --connect-timeout 5
  --max-time 8` to `conda.anaconda.org` before concluding "no internet detected" -- root-caused a
  real `conda-full` lane failure (`self.ux.connectivity.online`) to this: a single dropped ICMP
  echo plus a curl connect exceeding 5s under shared-runner network contention is enough to
  misclassify a genuinely-online host as offline, which would show a real user an unnecessary
  offline prompt for the same transient blip. Added a 2-total-attempts retry to both checks,
  mirroring the REQ-022 transient-retry idiom already used by
  `:try_conda_create`/`:conda_bulk_install`. The top-level check uses a counter-based goto loop;
  the interactive "Y" retry branch (nested in a parenthesized block) uses literal duplication
  instead, since a counter var set+read inside the same block would hit the same parse-time
  `%VAR%` expansion trap described above. CLOSED by this PR.

- **Diagnostics artifact bloat (root-caused 2026-07-09 via a debug-logging-enabled CI retrigger
  of the merge-commit run, 29002681009 attempt 2; fix implemented 2026-07-10)**:
  `batch-check.yml`'s "Build public diagnostics tree" step (`publish_diag` job) blanket-copied
  the ENTIRE post-test repo working tree into each lane's `diag-selftest-*` artifact with zero
  exclusion for build/binary output (`dist\*.exe`, `build\`, conda envs, `.venv`, `.uv_env`,
  `~uv_bin`, `~embed_python*` extraction, Miniconda3, downloaded zips). Confirmed via exact
  per-artifact byte sizes in a debug log: per-lane bundles totaled ~5.4 GB combined while the
  final published `github-pages` artifact was only ~32 MB -- proving the published site itself
  wasn't bloated, but `publish_diag` had to download all ~5.4 GB before filtering it down, the
  most likely cause of the `Publish diagnostics to Pages` cancellation on the Tier 5 merge-commit
  run. Fixed by extending the existing `Where-Object` exclusion filter to also skip known
  scratch/binary directories and extensions. YAML-only, zero `run_setup.bat`/Prime-Directive
  risk. CLOSED by this PR.

- **REQ-016 hidden-import auto-recovery: no dedicated user-facing message on exhaustion.**
  `:hidden_import_recover_done` logged nothing when the 3-attempt cap was reached with the EXE
  still failing -- the subroutine just returned. Added one `[WARN]` log line for that branch;
  purely additive. CLOSED by this PR.

- **`:try_venv_fallback`'s `:venv_canary_fail` HP_PY leak**: sibling of the `:try_system_fallback`
  leak already fixed in the Tier 5 PR (see `docs/agent-lessons-learned.md` "A declined/failed
  fallback tier must clear HP_PY"). Fixed by clearing `HP_PY=` before that path's `exit /b 1`,
  exact mirror of the already-shipped fix. CLOSED by this PR.

- **`embed_pyver_check.py`'s `download_and_verify` had no socket timeout** (validated finding
  from a 3rd-party review): `urllib.request.urlretrieve(url, dest_zip)` used Python's default
  (unbounded) socket timeout, so a stalled connection during the rare version-swap path could
  hang the whole bootstrap indefinitely. **Note: the originally-proposed fix (`timeout=` kwarg on
  `urlretrieve`) was wrong** -- `urlretrieve` does not accept a `timeout=` parameter (verified
  via `inspect.signature`), which would have shipped a `TypeError` crash. Fixed instead with
  `socket.setdefaulttimeout(120)` near the top of the script, safe since the whole helper is a
  one-shot script that exits immediately after use. CLOSED by this PR.

- **`:try_embed_fallback`'s `rd /s /q` + `move /y` swap (a real, low-severity Windows
  deletion-race)** (validated finding from a 3rd-party review): `rd /s /q` can return before all
  file handles are released (AV/indexer lock), causing the immediately-following `move /y` to
  fail. Already failed safely (checked `python.exe` exists after, logged `[WARN]`, failed the
  tier cleanly) -- added a retry of the pair up to 3 total attempts with a short pause between,
  using `ping -n 2 127.0.0.1` (this file's existing delay idiom at line 1461) rather than the
  `timeout` command, so a rare transient lock doesn't needlessly fail the last-resort tier.
  CLOSED by this PR.
  - **Investigated and NOT valid, no action**: the companion 3rd-party claim that the `for /f`
    capturing `~embed_extract.ps1`'s stdout "swallows PowerShell failures" and leaves
    `HP_EMBED_PY` holding stale prior state on a crash is already defended against -- the code
    explicitly clears `HP_EMBED_PY=` immediately before the `for /f` call, so a zero-output
    crash leaves it empty (not stale), and the following existence check correctly treats an
    empty value as a failure and retries/exits. No gap here.

- **Standalone Python-download tier (REQ-009 Tier 5)**: closes the confirmed gap in the REQ-009
  provider cascade (uv -> conda -> venv -> system) where uv and conda both self-acquire a full
  Python interpreter (uv's managed CPython, conda's bundled Miniconda Python) but venv and system
  (`:resolve_system_python`) both require an *ambient* interpreter already on the host and have no
  download path of their own -- if uv is unreachable, conda create/install fails, and no ambient
  `python`/`py` launcher exists, the bootstrap previously had no remaining way to acquire a Python
  interpreter and fell straight through to `:die`. Implements Tier 5: download the official
  python.org embeddable zip, verify against an embedded SHA256, extract, patch its disabled-`site`
  `._pth` file, bootstrap pip via the existing `:download_get_pip` subroutine (reused from
  REQ-023b, not duplicated), and canary-probe (`import sys, pip`) before selecting it as the
  provider. No REQ-014-style consent gate -- unlike system Python (a shared, uncontrolled,
  version-unknown ambient environment), the embeddable zip is a private, checksummed,
  bootstrapper-controlled extraction under `~embed_python\`, more REQ-010-isolated than the system
  tier, not less; it behaves like `venv` (freely installable-into), not like `system`
  (install-avoiding). New subroutine `:try_embed_fallback`, called from both fallback ladders
  (`:handle_conda_failure`'s initial chain, after `:try_system_fallback`; and `:provider_cascade`'s
  post-warnfix cascade via a new `:cascade_from_system` label, guarded by the standard
  `HP_CASCADE_TRIED_SYSTEM` no-loop var -- embed is the final tier, no further cascade target). A
  new `HP_ENV_MODE=embed` case was threaded through the one call site that mattered most: the
  dependency-install branch (`:after_env_mode_selection`), which previously would have silently
  caught `embed` in the conservative no-install `system` catch-all -- embed now gets the same
  plain `pip install -r requirements.txt` treatment as venv.

  **Two-stage PowerShell/Python design (the key implementation decision, refined beyond the
  original design discussion)**: this tier runs precisely when no Python interpreter exists
  anywhere on the system, so per-request version-selection logic cannot live in Python until some
  interpreter is on disk first. Stage 1, `tools/embed_extract.ps1` (embedded as
  `HP_EMBED_EXTRACT`), is pure PowerShell with zero per-request branching -- it only verifies,
  extracts, and patches ONE hardcoded "latest" version batch already downloaded
  (`HP_EMBED_LATEST_PATCH`/`HP_EMBED_LATEST_SHA256`). Stage 2, `tools/embed_pyver_check.py`
  (embedded as `HP_EMBED_PYVER_CHECK`), runs under that fresh interpreter and is the ONLY place
  per-request version logic lives -- it reuses the same `PYSPEC` value `~detect_python.py` already
  computed (the value uv/conda already honor), and if it requests a minor other than "latest",
  re-fetches/verifies/extracts the correct version itself via `urllib.request`/`hashlib`/`zipfile`.
  `EMBED_PYTHON_TABLE` covers Python 3.10-3.14 (5 pinned minor -> (patch, sha256) entries, all
  independently verified via real downloads plus local SHA256 computation before shipping); an
  out-of-range request falls back to the table's floor (below) or latest (above) with a WARN,
  never growing the table indefinitely. A `BatchPythonConsistency` unit test asserts the "3.14"
  table entry matches the batch-side constants exactly, so a refresh that updates one but not the
  other is caught at CI time.

  **Windows self-file-lock fix**: a running process cannot delete/replace its own executable/DLLs,
  so a version swap in stage 2 cannot extract directly into the directory it is running from.
  Fixed by extracting any swap into a sibling `_swap` directory; the actual `rd /s /q` + `move /y`
  swap happens in the BATCH caller only after the Python subprocess has fully exited (confirmed
  via the `for /f` capture call having already returned), releasing its file locks first.

  Sigstore verification was evaluated and rejected for MVP: it requires `cosign` or
  `sigstore-python`, both of which themselves require an existing Python/tool installation --
  circular for a tier whose entire purpose is "no Python exists yet." Embedded SHA256 (computed
  once at pin-time, independently verified) is proportionate and matches this repo's "bootstrap
  reliability > API correctness" principle.

  Test coverage: `tests/test_embed_tier.py` (10 tests: version-table resolution logic, batch/table
  consistency, and `PayloadSync`-style byte-equality of both embedded payloads against their
  `tools/` canonical sources, mirroring the established `test_collect_submodules.py`/
  `test_hidden_import_scan.py` pattern). CI: `tests/selfapps_ux_hardening.ps1`'s
  `self.embed.fallback.decline` (forces the full uv/conda/venv/system chain to fail, then forces
  the embed tier itself to fail via `HP_TEST_FORCE_EMBED_FAIL=1`, asserting a clean `:die` instead
  of a hang or false success) and `self.embed.fallback.real` (same chain, but
  `HP_TEST_FORCE_EMBED_REAL=1` -- a narrow, test-only hole through the `HP_OFFLINE_MODE=1` gate,
  mirroring the existing `HP_TEST_FORCE_VENV_CREATE_FAIL` exception pattern for
  `:download_get_pip` -- exercises the real download-verify-extract-patch-pip-bootstrap-canary-
  build-run path end-to-end). Both skip gracefully in the conda-full lane. Full interconnect
  detail (the complete `HP_ENV_MODE` call-site audit, the two-stage split rationale, the file-lock
  fix, and the offline-mode exception chain touching two call sites) lives in
  `docs/agent-interconnect.md`'s "Standalone Python-download tier (REQ-009 Tier 5, SHIPPED)"
  section. One pre-existing, unrelated gap was confirmed (not fixed) during this work: the warnfix
  REPAIR-install branch has no plain-pip fallback for venv/system-family modes; embed inherits
  this identical gap, matching venv's/system's current behavior -- remains its own future backlog
  item, not folded into this PR. CLOSED by this PR.

- **`ndjson-registry-check` Python-source scanning (closes the permanent 16-row noise gap)**:
  `tools/check_ndjson_registry.py` previously only scanned `tests/*.ps1`, `run_setup.bat`, and
  `.github/workflows/*.yml` -- `tests/dynamic_tests.py` (Python) was out of scope by design, so
  the 16 rows it emits (`pr.to_conda`, `dp.pep440`, `entry.select.*`, etc.) showed up as
  "registered in docs but no matching code emission site found" on literally every single run,
  forever, with zero chance of ever converging to green. Added `scan_dynamic_tests_ids()`: an
  `ast`-based resolver (not regex -- the id-construction shapes turned out more varied than the
  original backlog note assumed) that walks `record({"id": ...})` calls and resolves the id
  value three ways: a plain string literal; an f-string templated from an enclosing `for`
  loop's literal iterable (`f"pr.{_pkg}.{_target}"`, including `dict.items()` iteration via a
  locally-tracked dict-literal assignment, e.g. `needed = {...}; for dst, var in
  needed.items():`); or a *bare* loop variable used directly as the id with no string literal
  at all (`for rec_id, ... in [("entry.select.single", ...), ...]: record({"id": rec_id, ...})`
  -- the `entry.select.*` rows use this shape, which a pure regex cannot resolve at all). Also
  handles the one-hop `rec = {"id": ...}; ...; record(rec)` indirection
  `ensure_extracted()` uses. Deliberately does not attempt anything more dynamic than that
  (nested loops, non-literal iterables, function calls) -- see the module docstring and
  `_for_loop_bindings`'s own docstring for the exact resolution scope.
  Running the extended scanner against this repo's real state immediately surfaced 7
  **genuinely new**, previously-invisible undocumented rows the old scope could never have
  found even in principle: `helpers.run_setup`, `bootstrap.status`, and 5
  `helpers.decode.~<name>.py` rows (one per embedded helper payload
  `ensure_extracted()` decodes out of `run_setup.bat`). Backfilled all 7 into
  `docs/agent-ndjson.md`'s "Dynamic-tests NDJSON" section in the same commit, matching this
  repo's established backfill-in-the-same-PR convention. Also fixed a latent bug the tilde in
  `helpers.decode.~detect_python.py` exposed: `DOC_TOKEN_RE` (the doc-side token regex) didn't
  include `~` in its character class, so it silently mis-split any tilde-containing id into two
  bogus tokens at the tilde boundary -- fixed by adding `~` to the regex's character class.
  A local dry-run now shows a clean `PASS: no doc/code registry mismatches found.` for the
  first time since the job was added -- see the new Active Backlog entry above for the
  follow-up (confirm this holds in real CI, then consider flipping the job off
  `continue-on-error`). 3 new unit tests in `tests/test_check_ndjson_registry.py` cover the
  three id-resolution shapes plus the `.items()`/`rec` indirection and an end-to-end `main()`
  wiring check. CLOSED by this PR.

- **Proactive disk-space check (REQ-025)**: closes the 2026-07 iteration-pass finding that the
  only disk-space-related output anywhere in `run_setup.bat` was the post-flight "SAFE TO DELETE
  to reclaim disk space" hint -- there was no pre-flight free-space check before Miniconda
  download/install or conda env creation (which together can require several hundred MB to a few
  GB depending on packages), so a beginner on a low-spec/older machine who ran out of space
  mid-bootstrap saw whatever low-level error curl/conda/pip happened to surface for "no space
  left on device" instead of a clear, early, plain-language message. Added a new guard block
  (grouped with the existing path-length and OneDrive early-warning checks, right before
  `%STATUS_FILE%` cleanup -- runs before `:acquire_lock`, though order relative to the lock does
  not matter since this check never acquires or gates anything) that reads the script's drive's
  free space via a single PowerShell `Get-PSDrive` one-liner (using `$env:HP_SCRIPT_ROOT` inside
  the command rather than textually interpolating the path into the command string, matching the
  existing path-length guard's safer idiom) and logs a `[WARN] REQ-025: low disk space detected`
  message when free space is under a generous 2 GB threshold. **Warn-only, by design, per REQ-001
  (env-var flags are scaffolding, never a Prime-Directive gate)**: a low reading never aborts the
  run -- the user may still have just enough space, or may free some and retry after seeing the
  warning; a hard-block here would be exactly the kind of flag-gated behavior REQ-001 forbids for
  anything the Prime Directive needs. New test hook `HP_TEST_FORCE_LOW_DISK` (deterministically
  forces the low-disk branch, since a CI runner's drive is never actually low) and a new
  `tests/selftest.ps1` row, `self.stub.low_disk_warn`, asserting both that the WARN fires AND
  that the bootstrap still completes normally (`state=ok`, `exitCode=0`) -- proving the guard
  never blocks. CLOSED by this PR.

- **Concurrent-instance lock (REQ-024, double-click race)**: closes the 2026-07 iteration-pass
  finding that no mutex/lockfile mechanism existed anywhere in `run_setup.bat`, so a beginner
  double-clicking the `.bat` twice in quick succession (plausible -- no console window may be
  visibly open yet during the earliest startup checks) could launch two concurrent bootstrap
  processes racing on the same `conda create -n <name>` / `~setup.log` writes / `dist\<name>.exe`
  build target. Added `:acquire_lock`/`:lock_is_stale`/`:release_lock` (new subroutines, right
  after `:rotate_log`): `mkdir "~bootstrap.lock"` is the atomic acquire primitive (NTFS `mkdir`
  is race-free, unlike a check-then-create sequence), called near the very top of the main line
  (right after `%STATUS_FILE%` cleanup, before any real bootstrap work) with the caller checking
  `errorlevel` and exiting the whole process directly if acquisition fails -- matching the
  existing top-level `call :subroutine` / `if errorlevel 1 exit /b 1` idiom already used for the
  REQ-014 test-hook consent gate a few lines above it. A losing instance prints a friendly
  message (points the user at deleting the `~bootstrap.lock` folder if they're sure no other
  instance is really running), logs `[WARN] REQ-024: setup already running...`, and critically
  never deletes or otherwise touches the lock directory it does not own. Staleness is age-based
  (`~bootstrap.lock`'s `LastWriteTime`, >= 2 hours via the same PowerShell
  `(Get-Date)-$d).TotalHours` idiom already used by the conda-base-update timer), deliberately
  NOT PID-liveness-based -- a dead process's PID can be recycled by an unrelated program, so
  automated staleness logic must not trust PID liveness; the PID is still written to
  `~bootstrap.lock\owner.txt` for human troubleshooting only. Release is hooked at `:die` and
  `:success` (the two confirmed universal termination funnels for the normal flow), NOT at every
  one of the ~100 `exit /b` sites in the file -- CMD has no `finally`/`trap`, so a design that
  depended on *proving* every exit path releases the lock would be the wrong shape regardless of
  audit thoroughness; staleness is the correctness backstop, the `:die`/`:success` hooks are
  purely an optimization to avoid an ordinary successful run or ordinary handled failure leaving
  a lock sitting for up to 2 hours. See `docs/agent-interconnect.md` "Concurrent-instance lock
  (REQ-024) touches every exit path" for the call-graph tracing method used to scope this (and
  its limits -- a line-based CFG walk cannot fully resolve parenthesized `if/else` block
  structure without a paren-balance parser, which was assessed as disproportionate for this
  feature). Test hooks: `HP_TEST_DISABLE_LOCK` (opt out entirely, for tests that don't want
  lock semantics at all) and `HP_TEST_FORCE_LOCK_STALE` (deterministically force the staleness
  check without waiting out the real threshold). (`HP_TEST_DISABLE_LOCK` was removed in 2026-10: no test or
  workflow step ever set it.) Three new `tests/selftest.ps1` rows:
  `self.stub.lock_no_leak` (lock does not persist after a normal successful run -- reuses the
  already-completed pipreqs-fail-fallback run above it at zero extra CI cost),
  `self.stub.lock_held_decline` (a fresh pre-existing lock blocks a second instance, which exits
  non-zero, logs the message, and leaves the lock untouched), and `self.stub.lock_stale_evict`
  (a forced-stale pre-existing lock is evicted and the bootstrap proceeds and completes
  normally). CLOSED by this PR.

- **NDJSON registry backfill + scanner scope fix + `selftest-gate` artifact-collision fix**:
  follow-up to the registry-check tool below (same day). Investigating its first real findings
  (11 code-only rows, 3 doc-only "stale" rows) found the "stale" classification was **wrong**:
  those 3 rows (`self.heuristics.pytest`, `self.parse_warn.pytest`, `self.pytest.unit`) were
  never removed from code -- they're emitted directly from inline PowerShell in
  `.github/workflows/batch-check.yml`, a file the scanner never read (it only scanned
  `tests/*.ps1` and `run_setup.bat`). Extended `tools/check_ndjson_registry.py`'s `code_paths`
  to also scan `.github/workflows/*.yml`/`*.yaml`, which fixed the false "stale" classification
  and surfaced 3 MORE genuinely-undocumented rows the old scope had made invisible entirely
  (`meta.env.mode`, `self.cache.bootstrap.failed`, and `workflow.lint` from the separate dormant
  `workflow-lint.yml`) -- bringing the real gap count to 14, not 11. Also found and added a 4th
  PowerShell/JSON emission convention while scanning workflow YAML: a raw JSON-string literal
  (`'{"id":"...",...}'`), used by the "Catch cache lane bootstrap failure" step instead of the
  `id = '...'` hashtable-literal form the other three conventions use. All 14 rows are now
  registered in `docs/agent-ndjson.md` (see that file's "Key facts" section for the full
  per-row breakdown); a clean re-run now shows 0 code-only findings and exactly the 16
  genuinely-out-of-scope `dynamic_tests.py` rows as the only doc-only findings. Two new unit
  tests cover the JSON-literal pattern and workflow-YAML scanning.

  Separately, while auditing the repo for other instances of the exact artifact-collision bug
  the registry-check job itself had (see the entry below), found a second, pre-existing
  instance: `selftest-gate`'s "Download lane verdicts" step had the identical
  `merge-multiple: true` + identical-local-filename (`lane_verdict.json`) collision, silently
  limiting its `has_failures` aggregation to whichever single lane's verdict survived instead of
  ORing all 8 matrix lanes. Lower severity than it sounds: `has_failures` only gates
  `model-quick-fix`'s auto-fix trigger, not PR merge gating (the `real`/`conda-full` matrix jobs
  gate merges via their own independent check conclusions) -- but it could silently skip
  auto-fix attempts when a non-surviving lane had real failures. Fixed with the same one-line
  removal of `merge-multiple`. Audited the workflow's two other `merge-multiple: true` usages:
  one (`iterate-logs-*` download) is a single-named-artifact download with no collision
  possible, confirmed safe and left as-is. Added a general lessons-learned entry
  (`docs/agent-lessons-learned.md`, "`download-artifact@v6` `merge-multiple: true` silently
  overwrites same-named files") documenting the hazard class and an audit method for future
  additions, so this class of bug is checked for by construction rather than rediscovered a
  third time. CLOSED by this PR.

- **CI-side NDJSON row registry check (3-way: doc vs code vs log)**: no automated signal
  existed that `docs/agent-ndjson.md`'s row registry had drifted from what the code actually
  emits, despite the file's own AGENT DIRECTIVE asking for in-commit sync. Added
  `tools/check_ndjson_registry.py` (stdlib-only): parses doc-registered IDs from the fenced
  code blocks (with brace-expansion for `prefix.{a,b,c}` syntax and parenthetical-annotation
  stripping), statically scans `tests/*.ps1` and `run_setup.bat` for all three PowerShell
  emission conventions in use (`id = '...'` hashtable literals, `Write-Result '...'`
  positional, `-Id '...'` named-parameter), and optionally cross-references against IDs
  actually observed in a directory of downloaded NDJSON artifacts. Deliberately excludes
  `tests/dynamic_tests.py` (Python, different emission pattern, and its "Dynamic-tests
  NDJSON" doc section already documents several rows as "(x many)" per-test-case IDs) --
  documented as an explicit scope limitation, not silently ignored. Discovered along the way
  that the doc's own "(x many)" annotation means "same literal id fires multiple times in a
  loop," not "dynamically-suffixed id family" as first assumed -- verified by tracing actual
  emission sites (`pr.to_conda`, `dp.pep440`, `emit.extract` are all single literal IDs
  called repeatedly, not templated); an earlier draft that treated them as wildcards produced
  a false positive on `emit.extract`, fixed before shipping. Wired into `batch-check.yml` as
  a new `ndjson-registry-check` job (`needs: [selftest]`, `ubuntu-latest`, downloads only the
  small `ci_test_results-selftest-*` artifacts -- not the multi-hundred-MB `diag-*` bundles)
  with job-level `continue-on-error: true`, matching this repo's established non-gating-lane
  convention so a real finding is visible without blocking merges while the tool is new. Five
  unit tests in `tests/test_check_ndjson_registry.py` cover brace expansion, all three code
  emission patterns, log-file parsing, and both pass/fail end-to-end paths via `main()`. First
  real run against this repo found 11 genuine undocumented rows and 3 stale registry entries
  (see the new Active Backlog item to backfill them -- deliberately left unfixed in this same
  PR). CLOSED by this PR.

- **Pages-deploy retry with backoff**: the "Deploy to GitHub Pages" step (`publish_diag` job)
  previously made a single `actions/deploy-pages@v5` attempt with no retry, so a transient
  backend failure ("Deployment failed, try again later" -- observed directly in this repo's own
  CI, e.g. run 28798318708) required a manual empty-commit retrigger. Split the single step into
  up to three attempts: attempt 1, then (only on failure) a 30s wait and attempt 2, then (only
  if both failed) a 20-minute wait and a final attempt 3 -- escalating rather than flat, on the
  theory that two consecutive failures signal a longer-lived backend issue worth giving real
  recovery time rather than hammering on a short cadence. Mirrors this repo's existing
  detect-transient-failure-then-retry idiom (conda create/bulk install) rather than pulling in a
  third-party retry-wrapper action. The job's `timeout-minutes` was widened 25 -> 40 to
  accommodate the worst case. Non-gating and safe to wait long: the job already has
  `concurrency.cancel-in-progress: true` scoped to the ref, so a sleeping attempt is safely
  superseded (not wasted runner time) if a newer push lands in the meantime. CLOSED by this PR.

- **Add `.github/dependabot.yml`**: no dependabot config existed anywhere in the repo, so there
  was no automated signal when a GitHub Action pin fell behind (the 2026-07 maintenance sweeps
  found every pin already on its latest major, but that was a manual, point-in-time audit).
  Added a minimal config with a single `github-actions` ecosystem entry (weekly schedule,
  `open-pull-request-limit: 5`) -- the only ecosystem with anything for Dependabot to track,
  since this repo has no committed `requirements.txt`/`pyproject.toml` (CI installs ad-hoc pip
  packages inline in workflow YAML `run:` steps, which Dependabot's `pip` ecosystem has no
  manifest file to scan). Dependabot PRs land on a same-repo branch (not a fork), so the
  existing `pr-automerge.yml` handler picks them up automatically like any other PR -- auto-merge
  is armed (not an instant merge), so the `real`/`conda-full` gating lanes still have to pass
  before a version bump actually merges. No workflow changes needed. CLOSED by this PR. (Correction 2026-10-31: the option
  was mistyped here, Dependabot rejected the file and nothing ever arrived; fixed in Item 90's pull request, which
  also holds Dependabot's pull requests for a reader with the `no-automerge` label.)

- **Fail-fast probe window widened 5000ms -> 10000ms**: `HP_FAILFAST_PROBE_MS` (the REQ-018
  Slice 2b-C fail-fast probe's classification window -- see the entry below for the full
  mechanism) was tuned assuming the window only needs to outlast a failing process's own error
  handling (effectively instant). It does not: a PyInstaller *onefile* EXE must first extract its
  bundled runtime to a temp directory and boot an embedded interpreter before any user code (or
  its failure) can run at all, and that cold-start step alone is commonly 1-3+ seconds even on an
  idle machine. Root-caused against a real CI flake in `self.failfast.probe.fastfail`: identical
  code produced `discardedAndRebuilt: true` on one run and `discardedAndRebuilt: false` on the very
  next run of the same commit -- a pure timing race between cold-start-plus-failure and the
  classification window, worsened by CI-runner CPU/disk contention or a Defender on-access scan of
  the freshly-extracted EXE/DLLs. Widening this value is unconditionally low-risk since it is
  classification-only and never introduces a kill point (see `docs/agent-lessons-learned.md`
  "Fail-fast probe window vs. the ~30s hard-kill cap are unrelated numbers" for why); the only
  cost of widening it is a few extra seconds before a genuinely broken cached EXE is recognized
  and rebuilt. Justifying comment added directly above the `set "HP_FAILFAST_PROBE_MS=10000"`
  line in `run_setup.bat` so a future reader does not "fix" it back down. Updated the matching
  static assertion in `tests/harness.ps1` (`batch.failfast.probe`) and all doc mentions of the old
  default. CLOSED by this PR.

- **venv creation resilience, part 2 (REQ-023b, --without-pip + get-pip.py retry)**:
  `:try_venv_fallback` previously declined the venv tier outright the
  moment plain `python -m venv .\.venv` failed, with no retry -- the most commonly-cited
  real-world failure mode (a stripped-down host Python missing `ensurepip`, which plain `venv`
  requires but `--without-pip` does not) had no recovery path. Added a single retry with
  `--without-pip` on the first failure, followed by a manual pip bootstrap via a newly downloaded
  `get-pip.py` (new `:download_get_pip` subroutine, mirroring the existing Miniconda/uv
  download-with-fallback pattern: curl, then PowerShell `Invoke-WebRequest`, then a fallback URL
  via both methods -- no interactive REQ-013 connectivity gate, since a plain failure here should
  silently decline the tier, not pause to ask the user). Goto-based dispatch throughout per
  "Provider-cascade dispatch is goto-based on purpose" in `docs/agent-lessons-learned.md`. New
  test hook `HP_TEST_FORCE_VENV_CREATE_FAIL` forces the first plain attempt to fail so the retry
  runs for real (including a real network download of `get-pip.py`); it also carves out a narrow
  exception in `:download_get_pip`'s offline check so the test can still use `HP_OFFLINE_MODE=1`
  to cheaply skip the unrelated Miniconda download, without weakening real-user offline
  protection (the flag is never set outside CI). New test `self.venv.nopip_retry` in
  `tests/selfapps_ux_hardening.ps1` exercises this end-to-end. This closes the second half of the
  "venv creation resilience" backlog item (part 1, the REQ-023 canary probe below, shipped
  separately). Explicitly **rejected** as part of this item, and not planned for any future round:
  relocating venv creation to `%LOCALAPPDATA%\hp_cache\...` and a `PYTHONUSERBASE`-based "stealth
  isolation" fallback tier -- both have a blast radius disproportionate to their benefit here
  (nearly every downstream path in this bootstrapper assumes CWD-relative execution, and
  `PYTHONUSERBASE` directly contradicts the REQ-010 host-isolation invariant this repo already
  enforces while risking leaving dependency residue on the user's machine, arguably worse than
  simply falling through to the existing system-Python tier below it in the cascade). CLOSED by
  this PR.

- **venv fallback canary probe (REQ-023)**: `:try_venv_fallback` (the canary-probe-specific
  logic this entry describes sits right before the final `[BOOT] REQ-009: Selected Python
  provider` log line in that subroutine -- see REQ-023b above, which added the `--without-pip`
  retry earlier in the same subroutine) previously declared the venv tier ready as soon as
  `.venv\Scripts\python.exe` existed on disk,
  without ever confirming the interpreter actually runs -- a venv can be "created" (directory +
  exe present) yet non-functional (missing DLLs, broken symlinks, execution-policy blocks),
  exactly the failure mode a stripped-down or corrupted host Python produces. Added a
  post-creation canary probe (`python -c "import sys"`) right before the tier is declared ready;
  on failure it logs a WARN and `exit /b 1` exactly like the tier's three existing failure
  branches already do, falling through to the next REQ-009 provider (system Python) with no new
  failure-handling path needed. Goto-based dispatch (not nested in a parenthesized if/else) per
  "Provider-cascade dispatch is goto-based on purpose" in `docs/agent-lessons-learned.md`. New
  test hook `HP_TEST_FORCE_VENV_CANARY_FAIL` plus `self.venv.canary_fail` in
  `tests/selfapps_ux_hardening.ps1` exercise this end-to-end. This was split from the broader
  "venv creation resilience" backlog item -- the other half (a `--without-pip` + `get-pip.py`
  retry when venv creation itself fails outright, above) shipped separately. CLOSED by this PR.

- **conda-create transient-retry gap (REQ-022)**: `:try_conda_create` previously
  had zero retry logic on a `conda create` failure -- it fell straight to `:handle_conda_failure`
  (venv/system cascade) on the very first non-zero exit, asymmetric with the sibling
  `:conda_bulk_install` phase's already-proven transient-retry pattern. Root-caused against a
  real CI failure (conda-full lane, run #1517: a transient `conda.anaconda.org` 403 during the
  `repodata.json` fetch, resolved only by a manual retrigger to run #1518). Fixed by porting the
  identical detect-transient-error-and-retry-once pattern from `:conda_bulk_install`
  (`findstr` for `CondaHTTPError`/`Failed to fetch`/`timed out`/`ConnectionError`, wait 15s,
  retry once) into `:try_conda_create`, using goto-based dispatch throughout (never nesting the
  create call + `%ERRORLEVEL%` capture inside a parenthesized if/else block) per the
  "Provider-cascade dispatch is goto-based on purpose" lesson in
  `docs/agent-lessons-learned.md`. On a non-transient or retry-also-fails outcome, behavior is
  byte-for-byte identical to before (falls through to `:handle_conda_failure` then `:die` exactly
  as it always did). New test hook `HP_TEST_FORCE_CONDA_CREATE_NETWORK_FAIL` (separate from
  `HP_TEST_FORCE_CONDA_NETWORK_FAIL`, which only covers the bulk-install phase) plus
  `self.stub.conda_create_retry` in `tests/selftest.ps1` exercise this end-to-end. CLOSED by
  this PR.

- **REQ-018 Slice 2b-C -- unified run-model, both halves**: shipped in two PRs. The **fail-fast
  probe** (`:compute_interactive_run`, `:run_failfast_probe`, `HP_FAILFAST_PROBE_MS` default
  10000ms as of a later widening -- see Closed Backlog entry above) times out the two
  previously-untimed user-code launch points (`:try_fast_exe`'s
  cached-EXE reuse, `:verify_no_exe_interpreter`'s no-EXE path): an interactive user gets a short
  classification window then an unbounded, never-killed wait so a genuinely long-running app is
  never force-stopped, while a stale/broken cached EXE that fails fast still triggers
  discard-and-rebuild. Also fixed a silent-success gap it surfaced (`HP_FASTPATH_RUN_FAILED`
  decouples "keep the cached EXE" from "declare full success"). CLOSED by PR #318. The
  **post-execution checkpoint** (`:run_postexec_checkpoint`, `HP_TEST_CHECKPOINT_ANSWER`) is the
  other half of the original design: after the FIRST verification run's `[STATUS]` telemetry
  prints, offers an ELECTIVE second run via the interpreter (diagnostic tool), gated by the same
  3-branch consent-gate pattern as `:system_build_consent_gate`/`:cascade_consent_gate` -- never
  offered on the zero-friction fast path. Reuses `:run_failfast_probe` for the actual second
  launch rather than a fourth execution mechanism. See `docs/agent-interconnect.md` "Post-execution
  checkpoint (Slice 2b-C, second half)" for the full state-touching/safety analysis. CLOSED by
  this PR.

- **Iterate-gate pre-flight snapshot contradiction**: `tools/iterate_gate.ps1` emitted
  `has_failures:false` even when NDJSONs were missing, contradicting the intent that missing
  `tests/~test-results.ndjson` / `ci_test_results.ndjson` are treated as failures so empty
  streams never pass. Fixed by setting `$hasFailingTests = $true` after the NDJSON probing
  loop when `$missing.Count -gt 0`, but only when `$skipIterate` is not already `$true` --
  `batchcheck_failing.txt`/`failing-tests.txt` is itself derived from NDJSON rows by the
  harness, so an authoritative "no failures" verdict from the fail list is trusted over
  NDJSON copies this gate invocation did not have staged (an unconditional override broke
  `test_iterate_gate_skips_when_fail_list_is_none`, which stages a clean fail list with no
  NDJSON files present). Also updated the "Append iterate gate to Summary" CI step header in
  `batch-check.yml` to remove the confusing "expected has_failures:true while NDJSONs are
  missing" phrase (which appeared alongside `has_failures:false` in green runs where NDJSONs
  ARE present, creating a misleading appearance). CLOSED by this PR.

- **Progress messaging for >5s steps**: Added `[INFO]` progress messages before the two
  longest silent steps (conda env create at `:try_conda_create`, PyInstaller install+build in
  the main EXE-build branch) so users never mistake silence for a hang. Harness static checks
  `batch.progress.conda_create` and `batch.progress.pyi_build` verify both strings are present
  in `run_setup.bat`. CLOSED by PR #308.

- **uv DL fallback CI coverage**: Added a dedicated non-gating `uv-dl-fallback` lane
  (`HP_TEST_UV_DL_FALLBACK=1`) that forces the primary uv download URL to fail so the
  pinned-release fallback URL (`HP_UV_FALLBACK_URL`) is exercised and uv is acquired from it.
  `self.dl.uv.fallback` now fires as a real test in this lane (verifies `Trying fallback uv URL:`
  logged and `uv: acquired at ~uv_bin\uv.exe` confirms binary acquired). In `justme-test` it
  continues to pass with `skip=true` (HP_TEST_FORCE_UV_FAIL bypasses uv before any download).
  Fixed a duplicate `self.dl.uv.fallback` block in `selfapps_dl_fallback.ps1`. CLOSED by this PR.

- **Miniconda probe deferred to after uv detection**: the probe (CI-only, HP_CI_TEST_CONDA_DL=1)
  was firing before uv acquisition, downloading ~99 MB unnecessarily in all uv-first lanes
  (real, uv, contract-uv*). The probe is now deferred to after `:uv_first_skip`; when
  `HP_UV_PROVIDING_PYTHON=1` the probe emits `skipped=true, reason=uv-first` via
  `emit_conda_probe_skip` instead of downloading. The conda-full lane is unaffected (uv
  disabled there). Harness static check `batch.conda.probe.deferred` verifies the probe call
  appears after `UV_PYTHON_PREFERENCE` in the file and the `HP_UV_PROVIDING_PYTHON` guard is
  present. CLOSED by this PR.

- **Provider cascade on warnfix hard failure (REQ-009 / REQ-005.10)**: shipped in three slices.
  Slice 1 (#301) detects an unresolved-after-rebuild candidate (`:warnfix_cascade_detect`):
  fires only when warnfix still reports missing modules AND a repair install failed
  (`HP_CASCADE_CANDIDATE`). Slice 2 (#303) adds the user-consent gate
  (`:cascade_consent_gate`, `HP_CASCADE_APPROVED`; CI-safe via `HP_TEST_CASCADE_ANSWER` /
  `HP_CI_LANE` auto-decline). Slice 3 adds EXECUTION: on approval the main line jumps to
  `:provider_cascade`, which re-attempts the dependency phase under the next REQ-009 tier in
  priority order (uv -> conda -> venv -> system; uv->conda is the main gain since conda is the
  strongest solver). Re-entry reuses the existing env-create paths (`:try_conda_create` /
  `:after_env_mode_selection`); a uv->conda cascade acquires Miniconda on demand
  (`:cascade_acquire_conda`) because uv-first runs skip it. Per-tier `HP_CASCADE_TRIED_*`
  guards ensure a tier is never used as a cascade source twice, so the tiers exhaust and the
  run stops -- it never loops. conda-only mode (`HP_FORCE_CONDA_ONLY=1`) and a cleared
  `HP_ALLOW_SYSTEM_FALLBACK` suppress the respective downstream tiers. Tests: gating warnfix
  `xfail` now declines (stable, provider-independent) -> `self.cascade.consent`; the dedicated
  NON-gating `uv`-lane test `tests/selfapps_cascade.ps1` exercises the heavy uv->conda
  execution -> `self.cascade.exec`; harness static check `batch.req009.cascade_exec`. CLOSED
  by this PR.

- **Spurious "add requirements.txt" WARN when one already exists**: gated the WARN (lines
  900-902 of `run_setup.bat`) on `not defined DEP_SOURCE`; it now fires only when no
  user-provided dep source was found (no requirements.txt / pyproject / PEP 723). When the
  user has explicit deps, pipreqs runs as an augmentation pass and the WARN is suppressed with
  a `[TRACE]` log. Also fixed the silent regression where `DEP_SOURCE=pyproject` was being
  overwritten to `pipreqs` (now `DEP_SOURCE` is only set to `pipreqs` when it was unset).
  Confirmed that a user-provided `requirements.txt` is never overwritten by
  `requirements.auto.txt` (guarded by `if not exist "%REQ%"` at line 1058).
  Covered by `self.pipreqs.warn.gated` (selftest.ps1, conda-retry scenario) and
  `batch.req005.warn_gate` (harness.ps1 static check). CLOSED by this PR.

- **uv floor-vs-pin: loose `>=`/`>` constraints now forward the range to uv**: previously
  `run_setup.bat` regex-extracted only the lower-bound `X.Y` from PYSPEC and passed a concrete
  `uv venv --python X.Y`, so `requires-python = ">=3.11"` pinned exactly 3.11. Confirmed uv's
  `--python` accepts PEP 440 ranges (`>=3.12,<3.13`) and prefers newer versions, so the
  translation now emits two values: `HP_UV_PY_REQ` (forwarded to uv -- the full range for
  loose forms, bare `X.Y` for exact `=`/`==` pins) and `HP_UV_PY_DISP` (operator-free log
  string, since `:log` echoes unquoted). The range (with `<`/`>`) flows only through the
  double-quoted `--python "%HP_UV_PY_REQ%"` argument. Conda path untouched (PYSPEC unchanged).
  Covered by new rows `self.contract.uv.pyver.range` and `self.contract.uv.pyver.exactpin`
  (contract-uv lane). CLOSED by this PR.

- **pandas[excel] extras syntax not triggering heuristic**: `names_lower` was built without
  stripping pip extras, so `pandas[excel]` was stored as `"pandas[excel]"` and `'pandas' in
  names_lower` returned False. Fixed by applying `re.sub(r"\[.*?\]", "")` before the lookup.
  Covered by `test_heuristics.py::TestPandas::test_pandas_extras_triggers`. CLOSED by this PR.

- **uv-first: skip Miniconda download when uv can provide Python**: Moved uv acquisition
  before the Miniconda block. After acquiring uv, runs `~detect_python.py` via
  `uv run --no-project python` to detect PYSPEC without needing Miniconda base Python.
  Sets `HP_UV_PROVIDING_PYTHON=1` on success; all Miniconda-dependent guards check this
  flag. Miniconda is still downloaded when uv is unavailable or HP_FORCE_CONDA_ONLY=1.
  Verified by `self.uv.first.miniconda.skip` NDJSON row (contract-uv lane). CLOSED by this PR.

- **Drag-and-drop message empty filename**: `:determine_entry` printed
  `*** Using drag-and-drop file: ` with no name (and set `HP_ENTRY` empty on the first
  call) because `%MAIN_FILE%` was expanded at parse time inside the parenthesized
  `if exist "%~1" (...)` block, before `set "MAIN_FILE=%~1"` ran. Fixed by using the `%~1`
  parameter directly for both `HP_ENTRY` and the message. Guarded by the tightened
  `self.entry.override` assertion (drag line must include the filename). CLOSED by this PR.

- **Warn-file driven missing-import install**: after PyInstaller build, read the warn file,
  extract flagged missing modules, apply the import-to-conda translation table, install via
  conda, and rebuild once. Supersedes the earlier runtime retry-loop design. CLOSED by
  (warn-file feature PR).

- **Conda `justme` fallback**: if AllUsers Miniconda install fails, retry with
  `/InstallationType=JustMe`. CLOSED by feat: retry Miniconda install with JustMe if AllUsers fails.
- **Diag index clickable links for stub/depcheck setup logs**: add Quick Links on the
  diagnostics index page for ~selftest_stub/~setup.log and ~selftest_depcheck/~setup.log.
  CLOSED by diag: add clickable preview links for stub and depcheck setup logs.
- **Auto-merge on PR creation**: ensure auto-merge is enabled when a PR is opened after
  commits are pushed (pull_request:opened trigger). CLOSED by ci: enable auto-merge when
  PR is opened, not just on push.
- **Python version detection Tier 2 (pyproject.toml) CI coverage**: end-to-end CI
  coverage of the pyproject.toml `requires-python` parse path. CLOSED by #192.
- **parse_warn v3 (delayed/conditional imports)**: Extend HP_PARSE_WARN to process
  `delayed` (function-scoped) and `conditional` (platform-guarded) PyInstaller 6.x imports
  in addition to `top-level`; skip `optional`-only entries. Added `real_warnfix_delayed`
  CI scenario for branch coverage. CLOSED by #232.
- **Fallback URL handling**: Miniconda and uv downloads now try a secondary URL if the
  primary fails. download logic extracted to :download_miniconda_exe subroutine (CMD
  parse-time expansion fix). HP_TEST_CONDA_DL_FALLBACK for justme-test CI coverage.
  HP_TEST_UV_DL_FALLBACK is implemented but has no active CI lane (see Active Backlog).
  CLOSED by this PR (uv DL fallback coverage deferred).
- **Conda base periodic update**: conda update -n base runs at :after_env_mode_selection
  when HP_ENV_MODE==conda; skipped on first install (timestamp seeded in ~conda.lastupdate);
  timer threshold 30 days. HP_TEST_CONDA_UPDATE=1 CI injection was removed because
  conda update -n base --all upgrades conda to a broken solver version that cascades
  failures across the rest of the conda-full job. Feature is live in production code;
  CI coverage deferred. CLOSED by this PR.
- **Python version detection Tier 3 write-back**: Removed `python<3.13` hard-coded cap so
  conda picks the latest available Python (no-hard-coded fallback per REQ-004). After env
  creation, bootstrapper writes runtime.txt in `python-X.Y.Z` format and logs
  `[INFO] runtime.txt written: python-X.Y.Z`. Write-back guarded by `HP_RUNTIME_TXT_PREEXIST`
  so Tier 1 files (pre-existing runtime.txt) are never overwritten. Silent WARN on write
  failure (read-only filesystem). CLOSED by this PR.
- **REQ-004 uv Python version forwarding (Tiers 1-2)**: When PYSPEC is set from runtime.txt
  (Tier 1) or pyproject.toml (Tier 2), the detected Python version is now forwarded to
  `uv venv` via `--python X.Y`. PYSPEC is parsed by inline PowerShell regex to extract the
  lower-bound version from all forms (python=X.Y, python==X.Y, python>=X.Y, python>X.Y).
  Log line: `[INFO] uv: creating venv at .uv_env with Python X.Y`. Covered by new NDJSON
  row `self.contract.uv.pyver` (contract-uv lane). CLOSED by this PR.
- **Edit Detection Sprint (Loops 1-3)**: the earliest fast-path work in this repo's history,
  predating most of the conventions documented above. Loop 1 (PyInstaller build artifact
  cleanup): after a successful build, deletes `build\%ENVNAME%\` and `%ENVNAME%.spec` unless
  a spec file pre-existed (`HP_SPEC_PREEXIST`), logging `[INFO] PyInstaller build artifacts
  cleaned up.` Loop 2 (`HP_DEP_CHECK`/`~dep_check.py`) and Loop 3 (`HP_ENV_STATE`/
  `~env_state.py`) are the dep-check skip and env-state fast paths already summarized under
  "run_setup.bat Rules" above; their runtime-artifact schedule (`~bootstrap.status.json`,
  `~setup.log`, `~environment.lock.txt`, `~env.state.json`) and the `~env.state.json` schema
  both live in AGENTS.md's "Runtime artifact paths" section -- not duplicated here. All three
  loops are complete and live in `run_setup.bat`. CLOSED (this entry condensed from a
  standalone top-level section during a 2026-07 documentation thinning pass).

---

## Interconnect Narrative Archive

Added 2026-08-30 during the large-scale compaction of the three auto-loaded docs plus CLAUDE.md's
own Active Backlog (`docs/agent-interconnect.md`, `docs/agent-lessons-learned.md`,
`docs/agent-ndjson.md`, and CLAUDE.md's own Active Backlog section).
Each subsection below preserves the "how we found this out" detail -- which review round caught it,
which fix attempt was wrong first, the confirming CI run -- that was trimmed from
`docs/agent-interconnect.md`'s current-state entries of the same name. Read on demand only when the
provenance behind a rule actually matters (debugging a regression in the same area, or deciding
whether a "fixed" claim is trustworthy) -- the rule itself lives in the auto-loaded file.

### `:define_helper_payloads` call-order bug (Item 60, PR #455)

Found via a real Windows CI failure that local `pwsh` testing could never have caught, since the
bug depends purely on `call`-statement line order in `run_setup.bat`'s main flow, not on any
runtime state a sandbox could vary. `:merge_git_config` (REQ-015) is called earlier than
`:define_helper_payloads`, and had always been harmless -- until Item 60 added the first payload
use (`HP_MIGRATE_GITATTRIBUTES`) inside it. Reproduced 100% deterministically on every single
bootstrap run in the `real` lane across every scenario. Fixed by moving `call
:define_helper_payloads` to run immediately before `call :merge_git_config`.

### AV-Safe Build Path Tier A + hidden-import interplay (2026-07-21, same day Tier A shipped)

Two separate, mirror-image gaps found the same day: (1) `:hidden_import_recover` had no
`HP_NUITKA_FALLBACK_USED` check before its first real work, so it would unconditionally rebuild via
PyInstaller and silently discard a Nuitka-built EXE -- fixed with an early-skip guard right after
the existing `if not exist "dist\%ENVNAME%.exe"` check, regression-tested by
`tests/selfapps_nuitka_tiera_hidden_skip.ps1` (a fabricated `ModuleNotFoundError: No module named
'nuitka'`, since `nuitka` is guaranteed installed in Tier A's own build interpreter and would
otherwise look like a genuinely fixable target). (2) The warnfix-triggered rebuild (a SECOND
PyInstaller rebuild call site) had NO failure handling at all -- no `if errorlevel 1` check, the
next line unconditionally logged "rebuild complete" regardless of outcome, and nothing re-checked
the EXE existed. Fixed with the same nested if/else shape as other repair loops; on success it also
clears `HP_NUITKA_FALLBACK_USED` (a stale flag from a Tier-A-rescued build earlier in the same run
could otherwise survive and wrongly keep `:hidden_import_recover` skipping repair on an EXE that is
now genuinely PyInstaller-built again). No dedicated CI test for (2) -- a review-pass correctness
fix reusing an already-tested failure-handling shape.

`--collect-submodules` pairing (Item 28, closed 2026-08-08, confirmed via real CI the same day):
found via a real pygrib 2.1.8 failure where `--hidden-import=packaging` alone left
`packaging.version` (a real submodule, never referenced by `packaging/__init__.py` itself) still
missing. New `HP_PYI_HID_COLLECT` accumulator mirrors `HP_PYI_HIDDEN_IMPORTS`'s shape.

### Conda native-DLL bundling repair loop (CLAUDE.md Item 24 and successors -- the longest bug chain in this repo)

PR #414 shipped `:dll_bundle_recover` with the DLL-bundling repair loop for native (conda)
dependencies like `pygrib`'s `eccodes.dll`. CodeRabbit's own review round on that same PR found
FOUR real bugs before it ever reached real CI:
1. **Detection itself was gated on `HP_ENV_MODE=conda`** -- a non-conda provider or Nuitka EXE got
   ZERO detection and ZERO log line, not the documented "detected, repair skipped" state. Fixed by
   restructuring so detection (a cheap `--detect`-mode call, log-parsing only) runs first and
   unconditionally, with the Nuitka-guard and conda-gate each becoming a "detected but here's why
   we can't act" log branch instead of a silent early exit before detection happened.
2. **Tried-list was inline argv (`HP_DLL_TRIED`), not a file** -- a DLL basename can legally
   contain a space or cmd.exe metacharacter (`&`/`|`/`^`), risking command-line injection when
   expanded unquoted. Fixed with a tilde-prefixed file (`~dll_bundle_tried.txt`), appended via
   `type ... >>` (pure byte-copy, never routed through `%VAR%` expansion).
3. **`main()` stalled on the first untried-but-not-on-disk candidate** instead of continuing to try
   successive candidates found later in the same log. Fixed with a small retry loop in `main()`.
4. **The "bundling complete" log line could fire on a genuine rebuild failure** -- `HP_DLL_ITER`
   increments BEFORE the rebuild attempt, so a naive `>= 1` check at the exit label read true on
   both success AND failure paths. Fixed with an explicit `HP_DLL_FAILED` flag set only on a real
   failure branch (also sets `HP_BOOTSTRAP_STATE=error`, mirroring the warnfix-rebuild precedent).

A FIFTH bug (Item 25, found via a LATER CodeRabbit round on the same PR): `:dll_bundle_loop` found
the next candidate BEFORE checking the 3-iteration cap, silently discarding a real, locatable 4th+
DLL instead of reporting `exhausted`. Fixed with `HP_DLL_EXHAUSTED`, set at the cap-check branch
and checked before the "repaired" branch at `:dll_bundle_recover_done`. Low real-world trigger rate
(needs 4+ conda-forge packages each separately needing `--add-binary` in one build, never observed
for a real package) -- covered only by `tests/harness.ps1`'s static wiring check, not a live
trigger.

An EIGHTH bug, found via the first real `cache`-lane run of the whole feature (2026-08-07):
`HP_PY_DIR`'s single trailing backslash (from `%~dpI`) corrupted the argv passed to
`~dll_bundle_scan.py` when immediately followed by another quoted argument -- Python's own
Windows argv parser treated the trailing backslash as escaping the closing quote instead of
closing it, silently merging two arguments into garbage. Confirmed directly against the real
`eccodes-2.48.0-h3bec8ca_0` conda-forge package (genuinely ships `Library\bin\eccodes.dll`) and the
real CI run's own `~environment.lock.txt` (confirmed installed) -- yet the loop still reported "could
not locate." Deterministic on every conda-provider run (not flaky), and plausibly the reason
`self.layered_e2e.chain`'s `chainPass`/`mech3Pass` had never been observed passing at all: the
frozen EXE never got past the corrupted-DLL pygrib import to reach colorama's own separate
hidden-import gap. Fixed with `HP_PY_DIR_ARG` (one extra backslash appended before quoting) at this
one call site. Verified via a faithful Python simulation of the documented Windows argv-parsing
algorithm (`tests/test_dll_bundle_scan.py`'s `HpPyDirArgvQuoting` class) rather than a real Windows
subprocess repro, since Linux's `execve` has no equivalent re-tokenizing step to reproduce the
hazard at all. **Confirmed fixed via real CI** (commit `45ec269`, `cache`-lane run `31208498606`):
`eccodes.dll` genuinely located and bundled for the first time.

Item 28's own fix (above) uncovered a DEEPER gap the same investigation session, closed as Item 29
(2026-08-08, confirmed via real CI the same day): a `--collect-submodules=X` hidden-import fix can
surface a BRAND NEW native-DLL warning that never existed in any earlier build (confirmed via a
real `pyproj`/`proj_9.dll` failure -- once `--collect-submodules=pyproj` bundled `pyproj`'s own
`.pyd` files, PyInstaller's build log showed 9 fresh "could not resolve 'proj_9.dll'" warnings).
Fixed by running `:dll_bundle_recover` a SECOND time per fresh build, after
`:hidden_import_recover`'s own loop finishes. Two independent cross-call state-leak bugs were found
and fixed while wiring this up: (1) `:dll_bundle_recover` unconditionally reset `HP_PYI_DLLBIND` at
its own top, which would silently wipe a FIRST call's accumulated `--add-binary` flags before a
genuine second call's rebuild ran; (2) `:hidden_import_recover` had the identical bug for
`HP_PYI_HIDDEN_IMPORTS`/`HP_PYI_HID_COLLECT`, in TWO places (its own entry AND its own exit
trailer). Both fixed by moving the resets out of the subroutines entirely, into
`:run_entry_smoke`'s own once-per-fresh-build-attempt init block. A CodeRabbit review round on PR
#421 found two more refinements needed: `:hidden_import_recover`'s own rebuild wasn't advancing
`HP_LOG_SIZE_BEFORE` (widening the second DLL scan's window further than necessary, though not
provably causing an actual false-positive for any real observed scenario); and a caller-side early
`if "%HP_EXE_EXIT%"=="0" goto :smokerun_ok` (right after the FIRST `:hidden_import_recover` call)
could skip the entire second-pass block outright whenever the first rebuild happened to already
pass its own smoke run -- defeating the whole point of build-time detection for exactly the case
this feature exists to catch. Removed entirely. **Confirmed via real CI** (PR #421 merge commit
`dcfce1d`, `cache`-lane run `31264219121`): the exact designed sequence played out end to end
(numpy/pyproj hidden-imported, `proj_9.dll` located and bundled on the second pass, colorama fixed
on the second hidden-import pass, EXE verified clean) -- `chainPass` read `true` for the first time
across the whole feature's history.

A NINTH sanitization-specific bug (the `%`/`^` display-safety mechanism, `HP_DLL_DETECTED_SAFE`
etc.) went through THREE rounds of "fixed" before actually working, all confirmed only via a live
`cmd.exe`-executed CI fixture (`tests/harness.ps1`'s `batch.dll_bundle.pct_sanitizer`), never by
reasoning alone: attempt 1 (`set "VAR=%VAR:%%=_%"` doubled-percent substitution) silently produced
an empty string instead of sanitized text; attempt 2 (shell out to PowerShell with a
`-replace '%','_'` literal) put an unpaired literal `%` into the same cmd.exe logical line as a
legitimate `%LOG%` reference, and cmd.exe's `%`-pairing scan (left-to-right, whole-line, no
quote-awareness) paired the lone `%` with `%LOG%`'s own opening `%` instead, silently deleting
everything between them (an even total `%` count is NOT proof of safety -- two lone `%`s can pair
with EACH OTHER instead of each correctly pairing with the real reference). Attempt 3 (build the
percent character via `[char]37` inside PowerShell, so no literal `%` ever appears in the
cmd.exe-visible text) worked, but the final, load-bearing fix was to stop generating cmd.exe-unsafe
`-Command` text at all: the sanitizer moved into a real emitted file
(`tools/dll_pct_sanitize.ps1`, `HP_DLL_PCT_SANITIZE`), invoked via `-File` with env-var names and
output paths as plain argv, removing cmd.exe's tokenizer from the equation entirely. See
`docs/agent-lessons-learned.md`'s "`:log` echoes UNQUOTED" entry for the current-state rule this
established (any future PowerShell one-liner needing a literal `%` should default to `-File`
immediately, not re-attempt `-Command` reasoning).

### `:offer_optimized_build` swap-verification bug (PR #370, fixed same day)

First-shipped version checked `if not exist "dist\%ENVNAME%.exe"` after `move /y` to decide whether
the swap succeeded -- but that's the DESTINATION, the already-working original EXE, which exists
BEFORE the move regardless of outcome. A same-volume FILE `move /y` onto an existing destination is
atomic (fully replaces or fully fails, source consumed only on success), so checking the
destination can never detect a failure (e.g. an AV/indexer lock). Fixed by checking whether the
SOURCE (the temp build) is gone instead, routed through the shared `:optbuild_cleanup` label (fixing
a temp-file leak on the failure path too). New test hook `HP_TEST_FORCE_OPTBUILD_SWAP_FAIL` and the
`swapfail` scenario in `tests/selfapps_optimized_build.ps1` prove the fix.

The embed tier's own directory-swap (`:embed_swap_retry`) initially mirrored this exact "check
whether the source is gone" pattern -- caught before shipping that a DIRECTORY `move` onto an
existing destination silently NESTS the source instead of erroring, so neither "check destination"
nor "check source gone" can detect a failed `rd` (an AV/indexer lock leaving the destination not
fully cleared). Fixed by gating `move` itself on `rd` having genuinely cleared the destination
first, making the subsequent move a pure rename (nesting structurally impossible). NOT CI-confirmed
-- `self.embed.fallback.real` never requests a non-default version through this path, so this
remains static reasoning about documented Windows semantics only.

### Embed tier version-swap dead code (found in a later deep-dive, distinct from the above)

The version-check-and-swap sequence was originally wrapped in one parenthesized
`if not errorlevel 1 ( ... )` block, with a `for /f` loop inside setting `HP_EMBED_SWAP_DIR`/`_TAG`/
`_MINOR` and later code in the SAME block reading `%HP_EMBED_SWAP_DIR%` -- CMD's parse-time `%VAR%`
expansion substitutes using the value from BEFORE the block began, so the read was always empty and
the swap body never actually ran. No test caught it (`self.embed.fallback.real` never requests a
non-default version). Fixed via goto-based dispatch instead of the parenthesized block.

### `runtime.txt` write-back poisoning a cascade re-entry (Item 24, found via real CI evidence 2026-08-07)

Confirmed via a real `self.layered_e2e.chain` cache-lane run: uv resolved `python-3.14.7`,
write-back wrote that to `runtime.txt` the moment uv's venv succeeded, then the uv->conda cascade
(pygrib still failing under uv) re-derived `PYSPEC=python=3.14.7` from that freshly-written file
and forwarded it verbatim to `conda create ... python=3.14.7` -- but conda-forge's own `python`
package release cadence is a wholly separate index from CPython's/uv's and did not carry that exact
patch, producing a hard `PackagesNotFoundInChannelsError` and cascading the run all the way through
embed/venv without ever reaching a real conda environment (so Item 24's own DLL-bundling loop was
never exercised at all in that run, regardless of its own correctness). Fixed same day with
`HP_PYSPEC_WRITEBACK`. Refined the SAME day, before real CI ever confirmed the first version, in
response to both a maintainer question (whether a plain SUBSEQUENT run had the same problem -- it
did not, since `tools/detect_python.py`'s `read_runtime_spec()` already truncates any version
string to major.minor before ever returning a constraint, so only the SAME-PROCESS in-memory
`PYSPEC` reused during a cascade re-entry was ever actually exposed) and an independent CodeRabbit
finding (unconditionally dropping to "no constraint" also discards a genuine user-authored
pyproject/PEP 723 range). Added `HP_PYSPEC_ORIGINAL` (a snapshot taken immediately before each
write-back reassignment) so a genuine range still reaches a cascade target's solver. A genuine,
independent, pre-existing bug was found and fixed in the same pass: `%PYSPEC%` was used UNQUOTED on
both `conda create` command lines -- a PEP 440 range containing live `<`/`>` would be parsed as
real redirection operators by cmd.exe, corrupting the invocation (this predates the session
entirely; a plain non-cascade first run with a ranged `requires-python` would already have hit it
against the original, unmodified code). Fixed by quoting both call sites. Base drop-to-unconstrained
behavior confirmed via real CI (PR #421 merge commit `dcfce1d`, `cache`-lane run `31264219121`,
`pinDropped:true`); the `HP_PYSPEC_ORIGINAL` range-preservation half remains unconfirmed by any real
range-constrained cascade run, since that test's own fixture uses a Tier 3/no-constraint
pyproject.toml.

### Cascade signal reliability investigation (no code change resulted)

A maintainer asked how confident the `HP_CASCADE_CANDIDATE` signal actually is, and whether the
cascade consent gate's default (decline) should change as a result -- specifically, whether the
uv->conda hop deserved a different default than later hops, given conda-forge's real advantage for
native-extension packages. The investigation built a full confidence table (Signal A: still
unresolved after repair; Signal B: an install genuinely failed) with informed-estimate odds per
combination, and reasoned through why only the uv->conda hop has a real mechanism-level
justification (later hops -- embed/venv/system -- all resolve via the same plain PyPI pip uv
already tried, so they mainly help only for environment-specific root causes). Despite this
supporting a case for flipping the default specifically for that one hop, the maintainer decided to
keep `:cascade_consent_gate` exactly as shipped -- the "tell the user their odds of a DIFFERENT tier
helping" idea was considered too, and also not implemented. No code changed as a result of this
investigation; it is recorded here (and pointed to from `docs/agent-interconnect.md`) purely so a
future agent does not re-litigate the same question from scratch without knowing it was already
asked and deliberately left as-is.

### Live-tee async output: three superseded implementations (`~failfast_probe.ps1`/`~exe_smokerun.ps1`)

Found via `tests/test_failfast_probe.py`'s `InteractiveRoundTrip` test (a scripted `input()`/
`print()` conversation): 2/5 local runs showed a LATER round's output appearing BEFORE an EARLIER
round's. Root cause: `Register-ObjectEvent` dispatches each event via
`ThreadPool.QueueUserWorkItem` with no ordering guarantee between queued items (confirmed upstream:
PowerShell/PowerShell#11937). Before that, Microsoft's own documented claim that calling the no-arg
`WaitForExit()` after a timed one guarantees async output handling has completed was ALSO
empirically false for `Register-ObjectEvent` -- a direct `pwsh` repro (5/5 deterministic) showed
the final event (a line flushed only at process exit) firing after both `WaitForExit()` calls
returned, silently truncating the buffer. Both were fixed by abandoning `Register-ObjectEvent`
entirely for a single-in-flight-read polling loop (verified 20/20 clean vs. 2/5 before).

A THIRD, later bug (found during a refinement pass, motivated by the owner independently hitting
the same class of bug with progress dots delayed in a frozen EXE): `StreamReader.ReadLineAsync()`
is line-buffered, so Python's `input(prompt)` -- which flushes its prompt WITHOUT a trailing
newline -- produced zero completed reads for 2+ seconds even though the bytes were provably in the
pipe (confirmed via `CanRead`). Neither prior test (both feed the ENTIRE scripted answer sequence
through stdin essentially instantly) could ever have caught this, since both "surfaced instantly"
and "surfaced only once something else flushed a line" produce the same final captured text --
this is a structural blind spot of any timing-insensitive test. Fixed by switching to chunk-based
`ReadAsync(char[], int, int)`. The NEW regression test built to catch this class of bug (driving
stdin live via a test-controlled pipe, asserting readability before writing) itself then hit a
FOURTH bug on its first real Windows CI run: `select.select()` on the pipe object passed every
local Linux run but failed with `OSError: [WinError 10038]` on 4 separate Windows CI lanes (CPython
`select.select()` on Windows only supports socket objects). Fixed with a background
`threading.Thread` doing blocking `os.read()` into a `queue.Queue`. This whole chain -- 4 distinct
real bugs across roughly a week of work on what looks like "just tee stdout to the console" -- is
why `docs/agent-lessons-learned.md`'s current entry states the final rules bluntly rather than
re-deriving them.

### Paren-hazard in nested echo/rem prose: three real shipped regressions before the rule was fully generalized

PR #408 (commit `fd52a3f`): a stray `(` on one `echo` line and its matching `)` on the NEXT `echo`
line, inside an already-open `if (...)` block, silently closed the block early -- cmd.exe counts
`(`/`)` characters in raw text with no concept of "this paren is just prose," and must do so before
deciding whether to execute or skip the block, so corruption happens regardless of the block's own
runtime condition. `check_delimiters.py` did not catch it (a stray same-file paren pair is
individually balanced under a whole-file LIFO scan) -- fixed by teaching the checker to track
"already nested, opened on an echo line, closes on a DIFFERENT line" specifically.

PR #445 (Item 52): the identical hazard in `rem` comment text, not caught because
`check_delimiters.py`'s own `.bat`/`.cmd` handling treated `rem` lines as fully opaque and skipped
them from paren-scanning entirely (unlike the echo-line handling, which DID scan characters). Broke
all 8 CI lanes simultaneously (a comment 3 levels deep inside real `if (...)` blocks). Fixed for
the specific instance by rewording; the general gap in the checker was closed later as CLAUDE.md
Item 61 (`prose_kind` generalized to cover `rem`, plus two more general fixes found only by running
the extended checker against the real file: `^`-escaped brackets treated as literal, and `'`/`"` on
prose lines treated as inert rather than opening a persistent fake string).

The SAME PR #445 commit shipped a SECOND, independent paren bug in the code added alongside the
rem-comment fix: a `(exit 3)` pair that opens AND closes on the SAME line, inside echo text nested
FOUR levels deep. The prevailing assumption at the time (a same-line, self-contained pair is safe,
per the PR #408 precedent and `check_delimiters.py`'s own `line != last.line` exemption) turned out
to be WRONG for a NESTED same-line pair -- confirmed via a downloaded diagnostics artifact showing
the identical corruption signature as PR #408's original incident. This was fixed by rewording, but
the general question ("does a same-line pair nested inside a real block need the same treatment as
a cross-line one?") stayed open until a dedicated live-`cmd.exe` probe (`tools/probe_paren_hazard.ps1`
+ a `workflow_dispatch`-only CI workflow, CLAUDE.md Item 61, dispatched manually by the maintainer
after the acting agent's own GitHub integration hit a `403` trying to call the dispatch API itself)
tested a full fixture matrix (nesting depth 1-4, with/without redirection prefixes) against real
`cmd.exe` -- EVERY same-line fixture corrupted, including the simplest possible case (one level of
nesting, no redirection). This confirmed the final, unconditional rule now stated in
`docs/agent-lessons-learned.md`: nested is unsafe, full stop, regardless of same-line vs.
cross-line or redirection. `check_delimiters.py`'s `line != last.line` exemption was removed
entirely as a result, surfacing 63 further genuine findings in `run_setup.bat` (on top of the 26
the `rem`-generalization pass had already found), all fixed by rewording with no functional change.

### Item 112 (filed 2026-11-14, PR #532; REQ-013 rows for the download, check and swap code)

- **The gap.** README REQ-013.1, .3, .10, .11, .14, .15, .17 and .18 had no row (`gap:` entries of `tests/test_req_shall_trace.py`):
  nothing showed curl's `--retry 3`, the Windows PowerShell second method, the check running before the secondary URL, the repeat of each
  probe, the get-pip.py and Miniconda offline skip lines, the second download after a wrong checksum or an unreadable zip, or the folder
  swap tried again. A real network failure reaches each of them and the forced hooks of the earlier rows (`HP_TEST_*_DL_FALLBACK`,
  `HP_TEST_OFFLINE`, `HP_TEST_FORCE_EMBED_DL_FAIL_ONCE`) skip the code that matters.
- **What shipped.** `tests/selfapps_net_resilience.ps1` (14 `self.netres.*` rows, real lane, gating from the first run) cuts the five
  real blocks out of `run_setup.bat` and runs them under cmd.exe against a local `HttpListener` and a compiled stub `ping.exe`/`curl.exe`;
  `tests/test_net_resilience.py` pins what the script assumes; README REQ-013's tests note names the rows; eight `gap:` entries were removed
  from `UNTRACED_SHALLS` (REQ-013.12 stayed; Item 116 closed it). Design and coupling: `docs/agent-interconnect.md`, "The REQ-013 download, check and swap
  code is cut out and run against a local server".
- **Not covered.** The uv download (a text pin in the unit test). REQ-013.12 followed in Item 116.

### Item 113 (filed 2026-11-14, PR #533; REQ-023.1, the venv canary probe with the real command)

- **The gap.** `UNTRACED_SHALLS` carried REQ-023.1 as "shown by inspection": the existing rows (`self.venv.canary_fail`) force the decline through
  `HP_TEST_FORCE_VENV_CANARY_FAIL`, which skips the probe command, so no row ran `"%HP_PY%" -c "import sys"` against an interpreter that fails.
- **What shipped.** `tests/selfapps_venv_probe.ps1` (4 `self.venvprobe.*` rows, real lane, gating from the first run) cuts `:try_venv_fallback` out of
  `run_setup.bat` and runs it under cmd.exe with a compiled stub Python; `tests/test_venv_probe.py` pins what the script assumes and runs its judging
  functions through pwsh; README REQ-023's tests note names the rows; the REQ-023.1 `gap:` entry is gone (233 of 265 shalls named). Design and coupling:
  `docs/agent-interconnect.md`, "The venv fallback's interpreter probe is cut out and run with a stub Python".
- **Red first.** Run `43636493617` (head `7ff2a27`, rows only, no fix): `self.venvprobe.command`, `.nofile` and `.declines` true on `real`; `self.venvprobe.crash` red, and for the
  right reason. Both negative exit codes of the stub (`-1` and `-1073741515`, the missing-DLL code) ended with `venv fallback ready`, `Selected Python provider: Local venv (fallback)`,
  tier return 0 and `HP_PY` and `HP_ENV_MODE` set, i.e. the venv was selected although its probe failed. The cause is the product, not the test (next bullet).
- **The finding.** The probe line was followed by `if errorlevel 1 goto :venv_canary_fail`. `if errorlevel N` is true for N or more, so a probe that exits
  with a negative code (`0xC0000135`, a DLL that cannot be loaded, is -1073741515; an access violation is -1073741819; the stub's `-1`) was read as a
  pass and the venv was selected, which is the failure README REQ-023 exists for. Fixed in the fix commit that follows the red run, by copying the code to `HP_CANARY_RC` and
  comparing it as text; the embedded Python tier's canary had the same line and got the same fix, pinned as text only. Not found elsewhere by this
  work: a search for other `if errorlevel` tests that follow a launch of an interpreter is a separate audit (CLAUDE.md, Item 46 style batches).


### Item 114 (filed 2026-11-14, PR #533; REQ-004.3 and .4, the two uv version cases that had no row)

- **The gap.** `UNTRACED_SHALLS` carried REQ-004.3 (runtime.txt wins when both files name a version) as a unit test of the helper only, and REQ-004.4 (no request: the
  provider's newest Python) as a gap: no row started a bootstrap with both files, or with neither, and read the interpreter that was set up.
- **What shipped.** `self.contract.uv.pyver.conflict` and `self.contract.uv.pyver.nopin` in `tests/selfapps_contract_uv.ps1` (contract-uv lane, gating through the aggregate check
  from the first run), judged by pure functions that `tests/test_pyver_rows.py` runs through pwsh. The conflict row has a control scenario (the same `pyproject.toml`
  alone must give a newer minor) so that 3.12 can only mean runtime.txt was read. The no-request row compares with a plain `uv venv --seed` under
  `UV_PYTHON_PREFERENCE=only-managed`, the same call the batch makes without a version, so it shows "no version forwarded, uv chooses" and not an absolute "newest".
  The conda and embedded providers are not covered for these two shalls. 235 of 265 shalls named.
- **First run, a test bug (run `43636493617`).** `conflict` was true (3.12.16, control 3.15.2). `nopin` was red for a reason of its own: the reference venv was made (the row printed
  uv's output) and its version read as empty, because uv 0.11 writes `version_info = 3.14` (minor only) to `pyvenv.cfg` for a managed interpreter, and only the bootstrap's venv had the
  fallback to the interpreter itself. Both venvs now go through `Get-VenvInterpreterVersion` (cfg first, then `Scripts\python.exe --version`), run through pwsh on venv folders of each shape by
  `tests/test_pyver_rows.py`.

### Item 115 (filed 2026-11-14, PR #533; REQ-003.2, the Miniconda folder)

- **The gap.** `UNTRACED_SHALLS` carried REQ-003.2 as a gap: the provider rows install Miniconda and are tagged REQ-003, but no row asserted the folder.
- **What shipped.** `self.env.smoke.minicondafolder` in `tests/selfapps_envsmoke.ps1` (every lane that runs the script, gating from the first run). When the
  setup log says conda was the selected provider, the interpreter the bootstrap printed has to be in an environment folder of the Miniconda under
  `%PUBLIC%\Documents\Miniconda3` and its `conda.bat` has to be there; where uv is the provider the row skips, and with `HP_FORCE_CONDA_ONLY=1` (`conda-full`) a
  missing provider line fails it. The folder alone is not enough: a GitHub runner image holds a Miniconda of its own (`C:\Miniconda3`) that the script's search for
  `conda.bat` falls back to, so the printed interpreter path is what shows which one was used. The judging is a pure function that
  `tests/test_miniconda_folder.py` runs through pwsh on synthetic runs. 236 of 265 shalls named.
- **Not covered.** REQ-003.1 (the Windows floor, `curl` and PowerShell from System32) and REQ-003.3 (the working files go to the folder where the bootstrapper was
  started, owned by the other thread).

### Item 116 (filed 2026-11-14, PR #533; REQ-013.12 and REQ-003.1, the last two gap entries of the REQ-013 and REQ-003 families I took)

- **The gap.** `UNTRACED_SHALLS` carried REQ-013.12 (offline mode uses an installed Miniconda or uv as it is: no row had one installed) and REQ-003.1 (Windows 10 1809 or newer,
  using the curl and PowerShell Windows ships: rows were tagged REQ-003 but none named the shall).
- **What shipped.** Three rows in `tests/selfapps_net_resilience.ps1` (real lane, gating from the first run). `self.netres.offline.uv` and `self.netres.offline.conda` cut the uv
  acquisition and the Miniconda folder decision out of `run_setup.bat`, run them under `HP_OFFLINE_MODE=1` with a stub `uv.exe` or `conda.bat` installed (the installed one has to be
  the one used, untouched, with no request to the server) and with nothing installed (the offline skip line must appear, so the gate is shown to be live). `self.netres.shipped.tools`
  runs the real get-pip.py download with PATH cut to the System32 folders, curl failing once and Windows PowerShell delivering, and compares the User-Agent of each request with
  `System32\curl.exe --version` and `WindowsPowerShell/5.1`, on a build at or above 17763. 238 of 265 shalls named. The REQ-003.1 row is honest about its limit: the bootstrapper
  makes no version check of its own, so it shows the runner at the floor and the download code independent of everything but the Windows-shipped programs.
- **Not covered.** The Windows floor itself on a real 1809 machine (no runner image is that old), and REQ-003.3.

### Item 125 (filed 2026-11-15, PR #536; a test module was taken as the entry script, a side finding of the unit-test idea in `docs/agent-cold-storage.md`)

- **The bug.** `tools/find_entry.py` had no notion of test files. A folder with `weather.py` and `test_weather.py` (a unittest runner with `if __name__ == "__main__": unittest.main()`)
  has two guarded files, so the alphabetical fallback chose `test_weather.py` (it sorts first) and a beginner who double-clicked got an EXE of the test runner built and verified. A folder with
  a library `calc.py` (no guard) and `calc_test.py` chose `calc_test.py` by rule 3, the sole guarded file, with exit code 0 and no picker.
- **README.** REQ-002.27 (a test module is not a candidate of REQ-002.11 or .12 while the folder holds a `.py` file that is not one) and REQ-002.28 (when every file is a test module, the rules apply to all of
  them, so something still runs). A test module is a file named `test_<name>.py` or `<name>_test.py` whose source imports `unittest` or `pytest`.
- **Design call (reversible).** The name alone is not enough: lab and instrument scripts called `test_scope.py` are common for this audience (VISA users) and are programs, so the file must also
  import a framework (an import anywhere in the file counts, including inside a function; a word in a string or comment does not; an unparseable file is not a test module). `test.py`, `tests.py` and
  `conftest.py` do not match. The preferred names, a sole `.py` file and a named first argument are decided earlier and do not change. The picker still lists test modules. If the maintainer prefers
  name-only matching, only `is_test_module` and REQ-002.27 change.
- **Red first, read in CI.** Run `43708861560` (head `de14545`, the commit with the tests only): on the four short lanes (`uv`, `contract-uv`, `contract-uv-fail`, `uv-dl-fallback`, read from each lane's
  `ci_test_results` artifact) `self.entry.testmodule.guard` was red with `chosen: test_weather.py` and `.library` red with `chosen: calc_test.py`; `.script` and `.only` (the controls) were green; the only other
  red rows were `self.entry.results` (it summarizes the four) and `self.pytest.unit` (the nine unit tests written first). The fix was pushed once those rows were read (the early-push rule).
- **The fix.** `is_test_module` and a `_parse` helper in `tools/find_entry.py`; `main()` takes `base = [non-test files] or all files` for the guard rule and the fallback. The payload was 249 characters over the 8191 limit
  at first (`tools/sync_payload.py` refused it), so the module docstring was cut and the import scan folded into one set; margin 151. 251 of 267 shalls named.
- **BOM follow-up (CodeRabbit, PR #536).** `_parse` opened the file as `utf-8`, so a BOM stayed in the string as U+FEFF and `ast.parse` refused it: a BOM-prefixed test module was not recognized and, an older defect, a BOM-prefixed program had no
  guard for rule 3. Two unit tests written first failed locally for those two reasons (`('test_zeta.py', 3) != ('zeta.py', 3)` and `('a_lib.py', 3) != ('b_tool.py', 0)`), a third (a cp1252 byte) passed as the control; the fix is `encoding="utf-8-sig"`
  (parsing raw bytes was rejected: it would drop the tolerance for stray bytes), margin 151 down to 87. The finding about stale cached EXEs after a selector change went to cold storage ("Make the cached-EXE fast path notice a change of the chosen entry").
- **Not covered.** A `tests` folder, `conftest.py` and `pytest.ini` are not read (those belong to the unit-test idea in cold storage); a test module that imports neither framework (a script of plain asserts) stays a candidate.

### Item 127 (filed 2026-11-20, PR #536; uv could not be acquired on Windows runner image 20261116.315.1, so every run fell back to Miniconda)

- **The symptom.** On the new image the uv archive downloaded in full (14.84 MB) and `~uv_bin\uv.exe` did not exist afterwards: 0 of 29 acquisitions on 2026-11-20 against 120 of 120 on image
  20261103.298.1, which held every unrelated PR (lane 1 and lane 2 saw the same failure). The old unpack line printed nothing, so the setup log said only "acquisition failed".
- **Diagnostic first.** Two rows were written before any fix: `self.netres.uv.acquire` (REQ-009.22, a good archive must leave `uv.exe`, `uvx.exe` and `uvw.exe`, one request, the archive removed) and
  `self.netres.uv.unpackfail` (REQ-009.23, a file that is no archive must leave a non-empty `uv: unpack failed: <reason>` log line, the listing and the fallback), in `tests/selfapps_net_resilience.ps1` over the real block
  `:pvw_uv_exe_skip` to `:uv_acquire_done`, and the unpack line was changed to append its own output to the setup log. Both rows were red for the right reason in the real lane of run `44753214156`
  (`UV=;REASON=acquire_failed`, no `uv.exe`, `uvExeLength` -1; `.acquire` logged `uv: unpack failed: Cannot find an overload for "ExtractToDirectory" and the argument count: "3".`, which is the
  reason the old line had thrown away, and `.unpackfail` logged the line with an empty reason, a second red). The run before the diagnostic line, `44708165167` (this branch, head `f381710`), had shown the symptom without a reason (the setup log said only that acquisition failed).
- **Cause, proven by a probe job (run `44800976347`).** Every CI step is `pwsh` 7.6.10 whose `PSModulePath` starts with the PowerShell 7 module folders. A `powershell.exe` that pwsh starts itself gets a clean
  path (the first probes, which therefore passed with every extraction method), but the `powershell.exe` that `cmd.exe` starts (the bootstrapper's chain: pwsh, `cmd.exe`, `powershell.exe`) inherits it, so
  `Expand-Archive` resolved to `Microsoft.PowerShell.Archive` 1.2.7 in `c:\program files\powershell\7\Modules`, which calls an overload of `ZipFile.ExtractToDirectory` that exists only in .NET Core. The same line
  gave rc 1 there and the raw .NET line gave rc 0 with `uv.exe` and `uvx.exe` written, in the same chain. The Windows image changed which module PowerShell 7 ships and how a child sees it; the bootstrapper
  itself did not change between 20261103.298.1 and 20261116.315.1.
- **The fix.** The unpack line uses `System.IO.Compression.ZipFile.OpenRead` and `ZipFileExtensions.ExtractToFile` with each entry under its bare `Name` (the route `tools/embed_extract.ps1` already takes), reads the archive
  and folder from `$env:HP_UV_ZIP` and `$env:HP_UV_BIN`, holds no percent sign but `%LOG%` and appends the reason of a failure to the setup log through the command's own output (never `:log`). README REQ-009.22 and .23 state the two
  conditions. `uv_unpack_problems` in `tests/test_net_resilience.py` pins the shape and names `Expand-Archive` if it comes back; the unit test runs five mutation cases of the pin.
- **Lesson.** `docs/agent-lessons-learned.md`, "`powershell.exe` started by `cmd.exe` under a pwsh step inherits PowerShell 7's module folders". It may also explain the older note that `Get-FileHash` did not load in a `for /f` subshell (not tested).
- **Left.** A search of `run_setup.bat` and `tools/*.ps1` finds no other call of `Expand-Archive`, `Compress-Archive` or `Get-FileHash` (only comments). The core cmdlets the cmd-started lines still use
  (`Invoke-WebRequest`, `Test-Path`, `Get-Item`, `Get-Date`) were not affected: the three `.powershell` rows of `self.netres.*` run the real `Invoke-WebRequest` lines through the same chain and were green on the new image (run
  `44753214156`). That is evidence for those lines only, not a proof for every cmdlet. 257 of 269 shalls named.

### Item 128 (filed 2026-11-21, PR #540; the uv unpack's exit code was ignored and a partly unpacked `~uv_bin` was accepted)

- **Finding.** CodeRabbit on PR #536, valid and older than Item 127: after the unpack line the batch tested only `if exist "%HP_UV_BIN%\uv.exe"`. `uv.exe` is the first archive entry, so an unpack that stops on `uvx.exe` or `uvw.exe`
  (a scanner or another program holds the file open) leaves a `uv.exe` that passes the test: the run uses it, a later run takes it as the cached binary once `uv --version` answers, and the discovery guarded by
  `if exist "%HP_UVX_EXE%"` (REQ-005.12 and .13) is off without a line saying so.
- **Red first.** README REQ-009.24 and the row `self.netres.uv.partial` (`tests/selfapps_net_resilience.ps1`, `real` lane) went in alone: the cut-out uv block runs against the local server with `~uv_bin\uvx.exe` held open and must decline
  (`UV=;REASON=acquire_failed`, the `unpack failed` line, no `uv.exe`), then the same driver runs again with the lock released and must unpack in full. Red run: `44844102496` (`real` lane, the only red row of the eight lanes): the unpack stopped on the held `uvx.exe` ("being used by another process"), yet the run took `uv.exe` (4608 bytes, the stub's length) as `UV=...;REASON=`, logged `uv: acquired at`, and the second run, with the lock released, found it as the cached binary, made no request and left `uvx.exe` at 4 bytes and `uvw.exe` missing.
- **The fix.** `HP_UV_UNPACK_BAD` is cleared once before the unpack and set on the two lines directly after it (`if errorlevel 1`, `if not errorlevel 0` for a negative code); on a failure the block logs one warning and
  deletes `uv.exe`, `uvx.exe` and `uvw.exe` (a held file can stay, see the follow-up below); `HP_UV_OK` is `uv.exe` exists and no failure was flagged, and the success branch tests `if defined HP_UV_OK`.
  `uv_unpack_problems` in `tests/test_net_resilience.py` pins the order and rejects a bare `if exist` verdict; four mutation cases put each part back.
- **Lesson.** `docs/agent-lessons-learned.md`, "The file I need exists is not the step that makes it succeeded".
- **Left.** No `uv --version` check right after a successful unpack: a `uv.exe` that unpacks without an error but cannot start is still accepted at that point. 258 of 270 shalls named.
- **Follow-up in the same PR, a survivor (CodeRabbit on PR #540, valid).** The cleanup above can fail: a `uv.exe` that another program holds open stays, and the next run's cached-binary test takes it because `uv --version` answers. README REQ-009.25 and the
  row `self.netres.uv.survivor` went in alone (red commit `421b17f`, run `44870788075`): the row runs the failed unpack of the `partial` row, copies the stub program over `~uv_bin\uv.exe` (a lock cannot plant it, the unpack writes that file itself) and runs the block
  again, which must unpack in full without ever starting the planted file (the stub records each start in `uv.calls`); a third run is the control and must take the cached binary. The fix is a marker file `~uv_bin\~unpack.incomplete`, written before the
  unpack and removed only after one that succeeded; the cached-binary branch tests it first, and a marker left with no successful unpack this run vetoes the result like a failed exit code. 259 of 271 shalls named.
  **Red proof (run `44870788075`, `real` lane, read from the pre-harness artifact):** `self.netres.uv.survivor` false for the right reason, the second run logged `uv: cached binary found at ~uv_bin\uv.exe` with `requests` 0 and `uvCallsCount` 1 (the planted file was started) and no earlier-unpack warning, `nextRunUnpacksAgain` and `runAfterTakesCachedUv` false, `firstRunFailsTheUnpack` true; the other 20 `self.netres.*` rows were true, `self.netres.uv.partial` with both of its flags.

### Item 126 (Python 3.9 grammar tests for every embedded helper, lane 3)

- **The gap.** A fallback tier (venv, system, the embedded Python) can hand `HP_PY` an interpreter as old as 3.9, and an embedded helper is parsed in full before its first line runs, so one `match` statement or `except*` is a
  `SyntaxError` that no `try/except` inside it can catch. Six helpers (`HP_DEP_MERGE`, `HP_LAST_ERROR_LINE`, `HP_PEP723_EXTRACT`, `HP_PIPREQS_PRECHECK`, `HP_PREFLIGHT_CHECK`, `HP_RUNTIME_MODULE_SCAN`) had their own
  `ast.parse(..., feature_version=(3, 9))` test; the other sixteen Python helpers had none, and nothing made a new payload add one.
- **What shipped.** `tests/test_helper_grammar.py` reads every payload line of `run_setup.bat` through `test_payload_inventory.embedded_payloads` (the one decoder), takes each payload's kind from its emit site (`.py` is Python, `.ps1`
  is PowerShell, `~condarc` is listed as neither, anything else or a payload no emit site writes fails the test), and requires all 22 Python payloads to parse with `feature_version=(3, 9)` plus rules that
  `feature_version` does not give on a 3.12 or newer host (a quote reused inside an f-string replacement field, a starred subscript, `X | Y` in an annotation that is evaluated when the def runs; later rounds added more, see below). 27 tests in the first version, of which
  24 are synthetic cases (three of them skip below Python 3.12, where `ast.parse` refuses those f-strings itself) that prove each rule and each classification branch can fail (a `match` statement, `except*`, a `type` statement, a generic def, each of the three extra rules and its non-trigger, a payload nothing
  emits, an unknown file kind, a payload written as two kinds, a bad payload found through the whole path from a batch text).
- **CodeRabbit's review (PR #543), five defects in the first version of those three rules, all reproduced before the fix.** The rules were wrong in both directions: four false alarms (a variable annotation inside a def, which 3.9 never
  evaluates; `f"{f'{x}'}"`, a nested f-string with another delimiter; `f"""{ "ok" }"""`, a single quote inside a triple-quoted f-string; `d[(*items,)]`, a tuple display and not PEP 646) and one gap (a backslash in the expression part of a
  replacement field, which `ast.parse(feature_version=(3, 9))` accepts on 3.12 or newer and 3.9 refuses). The red cases went in first (14 failed against the old code), then the rules were rewritten: annotation scope is tracked
  (function-local ones are skipped, a class body and a def's signature are not), the f-string check keeps the full delimiter of each enclosing f-string and tests every token inside its fields (and every nested f-string's start) against it, the backslash
  rule covers the expression part only, and `d[...]` is a tuple display when the parentheses of the slice's own tokens enclose all of it. `CPYTHON_39`, a table of sources (17, later 25) with the answer of a real CPython 3.9 `compile()`,
  is the ground truth: the guard must agree with every row on every host (a rule that rejects what 3.9 accepts is as red as one that accepts what it refuses), and a second test re-runs the table against a `python3.9` on PATH
  when there is one. Each new rule was shown to fail by a mutation (annotation scope, class scope,
  the backslash rule and its format-spec exemption, the nested-start check, the token check, the parenthesis test and both of its conditions). The same review asked for the vanished-folder case in the Item 128 cold-storage entry; it is there now.
- **CodeRabbit's second round (same PR), one more gap, reproduced red first (six failures: three synthetic cases and three table rows).** The backslash of a line continuation is in no token on Python 3.12 and newer, so
  `f"{x + \<newline> 1}"` passed the token-text check although 3.9 refuses it. `_fstring_problems` now also reads the source text between two consecutive tokens inside a replacement field (`_between`, which cuts the
  rows the gap spans) and names a backslash found there; the literal text and the format spec are tokens of their own that touch their neighbours, so no continuation can sit between them (a brute force of 14,040 literal and spec
  bodies read the same with and without a test for that token type, so the type test was left out). The table has eight new sources (continuation in a field, in a triple-quoted field, before the closing brace, in a nested f-string in a
  field, on the middle row of a three-row gap: all refused by 3.9; in the literal part, in the format spec, a plain newline in a triple-quoted field: all accepted), taken with a real 3.9 and agreed with by 3.12 and 3.13.
  Mutations shown caught: the whole gap check dropped, the in-a-field test dropped, the gap text never read, the start cut dropped, the first row or the middle rows lost from the chunk (the last two were first not caught, which is what
  the middle-row case and the simplification of `_between` to the chunk form came from). 52 tests now (47 synthetic cases, of which the f-string ones skip below Python 3.12, two for the table, three over the repository's payloads).
- **CodeRabbit's third round (same PR), three more gaps, each reproduced red first and checked against a real 3.9.** (1) A single-quoted f-string is one string token to 3.9, so an unescaped line break anywhere in it, a replacement field included, is refused;
  3.12 and newer accept it inside a field. `_fstring_problems` keeps where each f-string starts and, at its end, reads the whole span of a single-quoted one for a newline that no backslash escapes (`_RAW_NEWLINE`, an even number of backslashes in front);
  a backslash-newline continuation in the format spec is legal on 3.9 and stays quiet, a triple-quoted f-string is not judged. (2) Format specs nested three deep (`f"{x:{y:{z}}}"`) give `expressions nested too deeply` on 3.9 and parse on newer hosts
  (`_spec_depth`, `_too_deep_specs`: two is fine, a dict with a colon in a field is not a spec, an f-string written inside a spec starts again at one; a fourth level is refused by every parser, so it never reaches the rule). (3) The `X | Y` rule
  flagged `Literal[1 | 2]` and `Annotated[int, 1 | 2]`, which run on 3.9 (integer OR); `_union_sites` skips the arguments of `Literal` and the metadata of `Annotated` and still names a union in the first argument of `Annotated`, around a `Literal` and
  inside the subscript of another generic. Known limit, not covered: the check goes by the name `Literal` or `Annotated`, so an alias (`from typing import Literal as L`) is not recognised. `RUNS_ON_39` is a second table (5 sources) with what 3.9 does when
  the source RUNS, because an annotation is evaluated at def time and `compile()` cannot say; a second test re-runs it with a `python3.9` on PATH. `CPYTHON_39` has 36 rows now. Mutations shown caught: the single-quote gate, the escaped-newline allowance, the depth
  threshold, the Literal skip, the Annotated skip, the metadata-only limit and the whole union loop. A mutation that counted nested fields twice could not be caught on any host (a fourth level never reaches the rule), so that code was removed, and the
  four-deep test says it is the parser's own refusal. The same review also carried one finding CodeRabbit marked unverified: a module-level `return` passes `ast.parse` but is refused by the compiler. It is real
  (`grammar_problems` now compiles the parsed tree and reports `does not compile`; `return`, `break` and `await` outside their place were red first, a `return` inside a def is the control), and it is version independent, so it is a check
  the host's own compiler can make. 78 tests now; they pass under Python 3.9 (17 skipped), 3.11, 3.12, 3.13 and 3.14.
- **Result.** All 22 helpers pass today, so there was no red state to read first: this is a guard, not a fix, and it gates from its first run through `self.pytest.unit`. Not covered: library calls an old interpreter lacks
  (`zip(strict=True)`, an unguarded `tomllib` import), which are a different question from grammar and need a real 3.9 interpreter in CI.

### Item 129 (filed 2026-11-27, PR #545; the repair loop's start line dropped the program arguments, found by CodeRabbit on PR #542)

- **Finding.** CodeRabbit on PR #542, valid and older than that PR: the `--hidden-import` repair loop's one start line (`:hidden_import_loop`) never set `$si.Arguments`, so every start of the loop ran the EXE with no
  arguments, while README REQ-026.1 says every launch of the user's program gets the arguments given to `run_setup.bat`, and the log line says so too ("extra launch argument(s) detected ... forwarded at every launch").
  A program that needs `--input "data file.csv"` passed the check run (which had them), was repaired by the loop (the module the check run named was added and the EXE rebuilt) and then failed the
  loop's start for the missing argument, so a repair that worked was reported as not verified. The older note ("the loop's re-run is a diagnostic check, it does not receive `HP_APP_ARGS`") was written for the
  PyInstaller-build verification of a working build and was never true of a loop that runs after a failed one.
- **Red first.** PR #545 went up with the red test alone: scenario `args` of `tests/selfapps_repair_consent.ps1` (row `self.repair.args`, tags REQ-026.1 and REQ-018.2) bootstraps `app.py --input "data file.csv"` with a
  program that records its argv at every start in a ledger at an absolute path, exits 2 unless argv is exactly those two arguments, and loads colorama by a runtime string so the loop has a module to add; the judge
  `Get-ArgsProblems` needs the check run's start, the post-rebuild start and every other recorded start to have both arguments and the repaired EXE to pass. The unit pins in `tests/test_repair_cap.py` (the clause in
  the line, three `pwsh` stand-in cases against a program that prints its argv, three mutation cases) were red locally. **Red proof (run `46012728834`, read from the artifacts of all eight lanes):** `real` lane
  `self.repair.args` false for the right reason, start 1 argv `[--input, data file.csv]` and start 2 (after the rebuild) argv `[]`, `args: start 2 was given [] instead of [--input | data file.csv]`; every other row of
  every lane green except `self.pytest.unit` (the one pinned unit test, red in all eight lanes, as intended) and conda-full's "Enforce NDJSON failures" step, which fails on that one row alone.
- **The fix.** One clause in the loop's start line, `if($env:HP_APP_ARGS){$si.Arguments=$env:HP_APP_ARGS};` directly after `$si.FileName=$env:HP_HIR_EXE;`, the clause the optimized build's line already had.
  PowerShell reads the value from the environment, because it holds one quoted token per argument and cmd must never substitute it into `-Command` text. No other line changed; `HP_APP_ARGS` is never echoed (README
  REQ-026.5).
- **Rules and places that change together:** `docs/agent-interconnect.md`, "Argv passthrough (REQ-026, P1)" (the loop's omission was listed there as deliberate and is corrected) and the evidence paragraph of
  "The failure hints read text a run already printed". The two lines that share the stop text (`:hidden_import_loop`, `:offer_optimized_build`) now share the argument clause too.
- **README wording (lane 3 owns the README, so it is in the PR body):** the REQ-026 note that says the loop's re-run does not receive the arguments is replaced by a sentence that it does, and REQ-026.1 already covers it
  (every launch). `self.repair.args` is listed in `tests/expected_rows/real.txt` only after two green runs. The README sentence is in (lane 3, with the wording of Item 123 for REQ-007.17 and .20, after PR #543).

### Item 130 (filed 2026-11-27, PR #546; README REQ-016.8, four ends of a run closed the window before the message could be read)

- **Finding.** README REQ-016.8 says the window stays open until a key is pressed at the end of a run, succeeded or failed, except with the CI marker `HP_CI_LANE`. `:die`, `:success` and the usage stop of Item 67 had the pause; four other ends did not:
  the system-folder guard, the REQ-011 pre-flight stop for a file dragged from another folder, and both `Workspace path invalid` exits (the second is what a double-click on a script that sits on a network share reaches, because cmd.exe cannot make a UNC
  folder its current folder). A person saw the window close before the message could be read. Every CI lane carries `HP_CI_LANE`, so no row had ever reached a pause and the shall sat in `UNTRACED_SHALLS` as "read from the code".
- **Red first.** PR #546 went up with the test alone: `tests/selfapps_stop_pause.ps1`, seven rows `self.stoppause.success|die|usage|req011|sysdir|unc|marker` (tag REQ-016.8, contract-uv lane, gating), six real runs of `run_setup.bat` each in a folder
  of its own with every `HP_`/`PVW_`/`NOINPUT` variable of the runner removed, the CI marker absent and standard input held open: wait for `Press any key to continue`, require the process alive five seconds later, send a key, require the run to end with
  the exit code of its stop; a seventh set of runs sets the marker and closes input (no prompt, ends by itself). The three ends that already paused are the controls. **Red proof (run `46057207700`, read from the artifacts of all eight lanes):** contract-uv
  `.success`, `.die`, `.usage` and `.marker` green with the right facts (`pauseSeen` true, `aliveAfterPause` true, `laneSeen` undefined, exit codes 0, 1, 1; the marker runs `laneSeen` defined, no prompt, each ended by itself), `.req011`, `.sysdir`
  and `.unc` red for the one reason, "the run ended with no 'Press any key to continue'", with the stop's own message as the last console line (`[ERROR] REQ-011: Dragged files must reside...`, the system-folder asterisk block and
  `[ERROR] Workspace path invalid: \\localhost\D$\a\...`); the UNC route ran (not skipped) on that runner. Every other row of every lane green (`unlisted` 7 in contract-uv and 1 in real, as intended); the aggregate gate red on that lane alone.
- **The fix.** One line, `if not defined HP_CI_LANE pause`, directly in front of each `exit /b` of the four stops (after `call :release_lock` and the status write where the stop has them), plus the same line at the two `if errorlevel 11 (` returns after
  `:determine_entry`, which the earlier pre-flight stop makes unreachable but which would end a run with the same defect. `tests/test_stop_pause.py` pins each site by a unique live line with a mutation case per site that names the stop.
- **Review finding, valid (CodeRabbit on PR #546):** a runner without the admin share skips the unc marker run, and the marker row recorded the skip only inside `details.runs`, while the registry promises `skip=true` and `reason='unc-share-unavailable'` on the row itself.
  The row now carries `skip`, `reason` and `skippedScenarios` for a skipped run and still judges the other five; four tests run the real aggregation lines through `pwsh` on synthetic runs.
- **Rules and places that change together:** `docs/agent-interconnect.md` (the REQ-024 lock section: a new top-level `exit /b` that a person can reach gets the pause in the same change), `docs/agent-lessons-learned.md` (a shall that the CI marker switches off needs a row that removes
  the marker, scrubs the environment and holds input open), `docs/demo-bootstrapper-output.md` (the three stops now end with the prompt), the registry section of `docs/agent-ndjson.md`.
- **README wording (lane 3 owns the README, so it is in the PR body):** the closing note of the REQ-016 tests paragraph says REQ-016.8 is read from the code; it is replaced by `self.stoppause.*` (`tests/selfapps_stop_pause.ps1`, contract-uv lane): six real runs without the CI marker
  must print `Press any key to continue` after the stop's own message and wait for a key, and the same six runs with the marker must show no prompt. `self.stoppause.*` ids are listed in `tests/expected_rows/contract-uv.txt` only after two green runs, and they are: all seven were true in run `46086886716` (head `06024cf`) and run `46110709421` (head `369a250`), each a full green matrix with a gate report of 0 missing (`.unc` ran, no skip, both times), so the PR lists them.

### Item 131 (filed 2026-12-11, PR #556, merged 2026-12-12 as `033eb89`; README REQ-007.12, an installed library that the program never imports stays out of the EXE, the last shall that had no row)

- **The gap.** README REQ-007.12 says an installed library that the program does not use does not enter the EXE: the pre-build `--collect-submodules` flags of the curated packages are gated on used by the source AND installed in the interpreter,
  never on installed alone (a fat environment must not bloat a lean app). The shall had a unit test of the helper that chooses the flags (`tests/test_collect_submodules.py`, `GatingMatrix`) and `self.collect.submodules`, which shows the step
  firing for a program that DOES use the package; nothing looked into an EXE of a program that does not. It was the only entry left in `UNTRACED_SHALLS`.
- **The row.** `tests/selfapps_unused_pkg.ps1` (contract-uv lane, gating from its first run, row `self.collect.unused`, tag `REQ-007.12`) runs one default bootstrap of a program that uses the standard library only (`importlib.util.find_spec` for `json` and for
  a name it joins at run time, so no static scan sees an import) in `tests/~selftest_unused`, whose `requirements.txt` names plotly (installed by the run, never imported). The evidence is PyInstaller's own archive viewer (`-l -r -b`) run over the EXE with
  the interpreter the console names: at least 40 entries, a `json` entry and no line that names plotly; the setup log has no `Pre-build collect-submodules:` line with `--collect-submodules=plotly`; the EXE the row starts prints
  `UNUSED_APP_RAN frozen=True items=[1, 2]` and `UNUSED_PROBE stdlib=True unused=False`. **The control is the premise:** the same program built by hand with `--collect-submodules=plotly` in the same interpreter must list plotly at least 100 times and
  print `unused=True`, so a listing that cannot see the package is a red row and never a green one. A bootstrap that did not install plotly leaves the row without its premise (red).
- **No red run, and why.** The behavior was already right, so there was no defect to show red first. The PR's first Windows run (run `48856904898`, head `2598b9f`, all eight lanes) was green with every row read: `problems: []`, default listing 200 entries with a
  `json` entry and 0 plotly lines, no `collect-submodules` line in the setup log, the EXE's two lines as above; the control built (exit 0) with 1920 entries and 1522 plotly lines and printed `unused=True` (Python 3.15.2, PyInstaller 6.22.3,
  pyinstaller-hooks-contrib 2026.11, plotly 7.2.0). The second run (`48907863134`, head `2506243`, after the review answers) was green again with the same numbers and a gate report of 0 missing and 0 not listed in the pre-harness lists of all eight lanes
  (contract-uv 165 of 165). What shows the row can fail is local: `tests/test_unused_pkg_row.py` runs each judge through real `pwsh` in strict mode on synthetic runs shaped after real listings (one red case per comparison) and runs copies of the judges and of
  the script with one comparison silenced at a time, each of which must change the verdict of its case.
- **What the Windows runs settled.** The archive viewer takes a full path and runs under the bootstrapper's interpreter; the control build of about 1500 plotly modules fits its 20 minute limit with a wide margin (the whole step, one bootstrap and the control
  build, took 38 seconds in the first run and 48 in the second); the 15 minute limit per run was never near. Nothing in `run_setup.bat` changed.
- **Review answers (CodeRabbit on PR #556).** The row was listed in `tests/expected_rows/contract-uv.txt` from the first run's artifacts (the second run is the second observation); `tests/test_unused_pkg_row.py` reads the gating step and the
  14 upload lines from the steps themselves and no longer searches the whole workflow text for substrings (thirteen new cases break one rule of a workflow copy at a time); two doc claims were corrected (the listing floors are a check of the listing's content, not
  of which file was listed; the provider-memory known limit no longer says the next run rebuilds in both fast-hash failure cases). Two findings were declined in their threads with numbers: new build trees in the diagnostics bundle (+74 MB on 1.09 GB, the same for about 108
  scripts) and `Add-Content` under `Continue` (the shared `Write-NdjsonRow` pattern).
- **Rules and places that change together:** `docs/agent-interconnect.md` ("An installed package the program never imports stays out of the EXE: `self.collect.unused` reads the EXE's own listing"), `docs/agent-lessons-learned.md` ("Not in the build is shown by looking
  inside the build, with an instrument that is shown to see the thing"), `docs/agent-ndjson.md`, `docs/plan-test-suite-gaps.md` (274 of 274 numbered shalls are named), CLAUDE.md (test table and map) and `UNTRACED_SHALLS`, which is empty. The README note for REQ-007.12 is
  lane 3's and merged as PR #558.

### Item 132 (filed 2026-12-11, PR #559; the demo-doc ratchet, every console message is quoted in `docs/demo-bootstrapper-output.md` or listed on a frozen baseline)

- **Finding.** The standing direction is robustness and, above all, what the user sees in the console, with the demo doc kept current: the demo doc is the one place where the console wording gets read by a person, because
  the maintainer cannot test on Windows by hand. `tools/audit_console_messages.py` (a by-hand report until now) reads every `echo` run and `call :log` text of `run_setup.bat` that reaches the console and asks whether the literal parts of
  its text occur in the doc. On main `033eb89` it read 842 console records, set aside 23 test-only and 17 log-only lines (`[DEBUG]`, `[TRACE]`, `[INSTALL]`: `:log` keeps them off the live console, so no user sees them) and found **388 records, 366
  distinct texts, that the doc does not quote**. Nothing kept that number from growing, so each new message was an unreviewed one. (The first extraction said 412 records: two matcher rules were stricter than a reader, a caret escape such as `^(` and a quote
  that wraps over a line break, and were fixed in the tool before any baseline was written; `docs/agent-lessons-learned.md` has the entry.)
- **Red first.** PR #559 went up with the tests and a header-only `tests/demo_doc_baseline.txt` (`BASELINE_ENTRIES = 0`): the rule `test_every_console_message_is_quoted_in_the_demo_doc_or_listed_on_the_baseline` is red on the real files with 366 problems, one
  per distinct text, each naming the `run_setup.bat` lines of the message, while the synthetic cases of `tests/test_demo_doc_ratchet.py` (each rule can fail: a quoted message needs no entry, a new message names its line, a listed message that is quoted now
  or that nothing prints any more is stale, a reworded message is one new and one stale, a count mismatch, hidden and test-only lines need no quote) and the new cases of `tests/test_audit_console_messages.py` are green.
  **Red proof (run `48935621506`, head `068b40d`, read from the artifacts of all eight lanes):** in every lane exactly one row is false, `self.pytest.unit` (exit 1, `1 failed, 3588 passed, 28 skipped, 1374 subtests passed`; the failure is that test and its
  first problem reads `run_setup.bat line 76 prints a console message that the demo doc does not quote and the baseline does not list: *** [ERROR] PowerShell was not found on this machine.`); no row is missing (the gate's `expected_rows_exit` and
  `post_rows_exit` are 0), and the CRLF check, the registry check, the model quick-fix and the Pages publish are green.
- **The fix.** The 366 texts, normalized the way the audit tool normalizes them (each `%VAR%`, `%1`, `%~dp0` and `%%X` is one `<V>`, so the baseline holds no percent sign), became the baseline (`tests/demo_doc_baseline.txt`, sorted, unique, ASCII, LF, a
  seven-line header that says what it is and how to shrink it). The only code change is in the audit tool: `classify(records, corpus)` returns the three buckets (not found, test-only, log-only) so the test and the command line read one rule, and a leading
  `[DEBUG]`/`[TRACE]`/`[INSTALL]` puts a line in the log-only bucket (test-only wins when both apply). `python tools/audit_console_messages.py` prints one more line, the log-only count.
- **The reader was widened before the baseline merged (CodeRabbit, PR #559).** The review (three minor findings, all in the audit tool) showed the first reader was too narrow, and the real file confirmed each: it read an `echo` that starts
  a line and the first `call :log` of a line, with the text cut at the first quote of either kind, so a `call :log` text with an apostrophe was cut there (18 lines), the inline `if ... echo` and `|| echo`, the tagged calls
  (`call :die "[ERROR] ..." 3`, `:handle_conda_failure`, `:warn_build_incomplete`) and the prompts (`set /p`, `choice /M`) were not read, and a `[DEBUG]`/`[TRACE]`/`[INSTALL]` tag hid any message although only `:log` hides one. Decision: widen it in this pull request,
  because the baseline was not merged yet, so the first merged list already holds everything the wider reader sees and "the list only shrinks" has no exception. `extract_records` now returns `Record` pairs (a `(line, text)` pair that unpacks, compares and hashes like
  the old one, plus `.kind`: `log`, `echo` or `prompt`), reads the double-quoted text of `call :log` up to the closing double quote, and adds what `tools/exe_wording.py`'s `messages()` finds beyond that (that function, which follows cmd.exe's rules for what reaches the console,
  is loaded by its path next to the tool, so the tool still works as a module, as a script and under `python -I`); `classify` hides a log tag only for kind `log`. **Numbers** (real `run_setup.bat` at the head of this branch): records 842 to 891 (323 echo, 555 log, 13 prompt), every old record kept (18 hold
  their full text now), unquoted console lines 344 to 374 and distinct texts 322 to 346 (7 old cut texts gone, 31 new), test-only 23 to 24, log-only 17 to 17. `BASELINE_ENTRIES` is 346, `MIN_RECORDS` 800 (891 real) and `MIN_PROMPTS` 8 (13 real). The reader's own red proof:
  its new cases and two cases of the ratchet test were pushed alone (`3a52cb8`) and went red as intended in every lane on `self.pytest.unit` only (run `50267444383`: 12 failed, 3606 passed, 28 skipped, 1385 subtests passed in each of the eight lanes, no other row red in the pre-harness or the post-harness file, the gate's `has_failures` true with 0 missing rows; the row names ten of the failures, all in `tests/test_audit_console_messages.py`, and cuts its text there, the other two are the ratchet test's and match the local red state), then the tool, the regenerated baseline and the docs followed in one push.
  **Measured before the merge order was decided**: each of the eight open overnight pull requests, read at its head and at its merge base with main (so the numbers are deltas): #553 is doc-only (0 new, 0 stale), #561 adds 8 console records of which 6 are new unquoted messages (three `[VISA] repair: ...` lines, the
  NI-VISA driver step note, the NI-VISA install failure and the restart note; its demo doc quotes none of them), #562, #563, #564, #565, #566 and #567 add none and make no baseline line stale. A merge of this branch with each of them was tried too: conflicts only in docs (#563 the demo doc, #564 `CLAUDE.md`, #565 `docs/agent-interconnect.md`).
  Each of those pull requests merges main in anyway under the strict protection, so landing this one first costs them only that merge and, for #561, the quoting of its six messages.
- **The second CodeRabbit review (PR #559, six findings, each confirmed against the code).** The push that fixed the first review (`41a955d`) had gone green in run `50313606273` (all eight lanes, no false row in the pre-harness or the post-harness file, `self.pytest.unit` 3618 passed,
  28 skipped, 1385 subtests passed, the gate's `has_failures` false). The second review's four code findings are defects of the widened reader that no line of `run_setup.bat` reaches today and a synthetic line does. (1) A caret escape was decoded twice, once by
  `tools/exe_wording.py`'s `messages()` for an echo and an unquoted prompt and again by `normalize()`: `echo [WARN] Use 2^^3 as the value` read `23`, cmd.exe prints `2^3`. `normalize(text, decode_carets=True)` is the one place that decodes, and the two kinds that arrive decoded pass
  `decode_carets=False`. (2) The per-line dedupe key was the text alone, so `call :log "[DEBUG] x" & echo [DEBUG] x` lost the echo, which prints, and the log call then hid the rest; the key is `(kind, text)`. (3) A tagged call (`call :die "[DEBUG] ..." 3`) was read as kind `log`,
  so the log-tag rule hid it although `:die` echoes its text itself: the audit pairs each message the sibling reader reports as `log` with a `call :log` text of its source line (consume once, by text, with the sibling's own patterns) and calls the rest kind `tagged`, and `classify()`
  exempts kind `log` only (the real file has 29 tagged calls and none carries a hidden tag; `tools/exe_wording.py` is untouched). (4) A line-start `echo` with an unescaped `>` anywhere was dropped, which also dropped `2>nul`, `2>> file` and `>&2` lines that print; such a line now
  goes to `messages()` one line at a time and only its `echo` items become records (the real file has 16 of them, 12 that write to a file and 4 piped into `findstr`, so none is a message and the record set is unchanged; an echo piped into a command with no `>` anywhere was still
  read as a message, none exists; the third review closed that, see the next bullet). The other two findings were demo-doc accuracy: the environment-name paragraph now gives the rules in the order `run_setup.bat` applies them (`&` becomes `and` first, other characters outside letters, digits, `_` and `-` become `_`, leading hyphens
  become one `_`, a name over 64 characters is cut and a name with nothing left is `env` with a warning), and the claim of Scenario 10 that `run_setup.bat <file>` runs that file is qualified for a folder that holds a fresh cached EXE, whose fast path runs before the entry is chosen
  and never reads the argument. That last point is a product question and is not fixed here: `docs/open-questions.md` has it with a default (keep and document, as built) and the alternative (record which entry an EXE was built from).
  **Numbers:** the real file still reads 891 records (323 echo, 526 log, 29 tagged, 13 prompt), 374 unquoted lines, 346 distinct texts, 24 test-only and 17 log-only, with identical lines and texts to before the fix (the kind of 29 records changed from `log` to `tagged`);
  `BASELINE_ENTRIES` stays 346. **Red proof:** the eleven tests that fail on the old tool (ten new, and the existing `test_extract_records_reads_the_text_of_a_tagged_call`, whose expected kind changes) were pushed alone (`ebf7736`, on top of a merge of main #553) and ran as
  intended in run `50374340319`: all eight lanes red on `self.pytest.unit` alone, "11 failed, 3681 passed, 28 skipped, 1402 subtests passed" in each lane (the row's summary names the first ten failures; the eleventh is `test_a_visible_echo_is_not_hidden_by_a_log_call_with_the_same_text_on_its_line`), no other row red before or after the harness, no listed row missing (the seven unlisted `self.uvrecipe.*` rows of `contract-uv` come from main, not from this change), the gate's `has_failures` true, and the Pages publish still ran and succeeded.
- **The third CodeRabbit review (PR #559, three inline findings and five notes, all minor, on `b81d168`).** The head `b81d168` had gone green in run `50416796189` (all eight lanes and the gate, no `pass:false` row before or after the harness, `self.pytest.unit` 3692 passed, 28 skipped,
  1402 subtests passed in every lane, no listed row missing; the only unlisted rows are the seven `self.uvrecipe.*` ids of `contract-uv`, which come from main, and the post-harness `meta.env.mode` row, which is not a test row). The review found one more defect of the widened reader and six places
  where the demo doc or the open question said more than the code does.
  (1) **Fixed, with red tests first.** A line-start `echo` with an unescaped `&`, `&&`, `||` or `|` and no `>` was read by the line reader as one message whose text ran to the end of the line, so `echo [TEST] x & echo [WARN] y` was ONE record of kind `echo` that `classify()` put in the
  test-only bucket (the message after the separator was hidden), `echo done & set X=1` held `set X=1` in its text, and `echo x| findstr y` was a message. The test that sends a line to `messages()` now also asks for an unescaped `&` or `|` in the echo body, so a chained line is one record per
  echo and the command after a separator is no part of the text; a separator behind a caret or between double quotes is text and `messages()` applies that rule. The real file has no line-start echo with a separator and no redirect (every line with a separator already went to `messages()` for its
  redirect), so nothing changed there: the record dump of the whole file is identical before and after (891 records, 788 distinct texts, 374 unquoted lines, 346 baseline texts, 24 test-only, 17 log-only). Seven tests were added to `tests/test_audit_console_messages.py` (62 in all): six fail
  on the old tool and the seventh, the control for a separator behind a caret or between quotes, passes on both. **That red proof was local only**: `pytest` on the unchanged tool said 6 failed, 56 passed, and on the fixed tool 62 passed. The change is pure Python logic with no behavior that
  only a CI lane shows, and every push of this pull request was held for one final push (the plan to land it last), so the first CI run of these tests is the final run.
  (2) **Declined, with the path traced.** The finding says an echo with a double-quoted caret (`echo "[WARN] Use 2^3 as the value"`) is recorded as `23` while cmd.exe prints the caret. True for that shape, and no line of `run_setup.bat` has it: of 392 line-start `echo` lines 6 hold a caret
  and none inside double quotes, and none of the 526 `call :log` texts holds a caret. A future line of that shape would make the ratchet fail for a message the doc cannot quote with the text cmd.exe prints, which is loud, not silent. The fix is not local to `normalize()`:
  `tools/exe_wording.py` drops a caret before any character the same way (`_norm_echo` for an echo, `_prompt_span` for an unquoted prompt), so it is two readers and two test files, and what the quoted text of a `call :log` should do with a caret depends on how `call` re-reads a quoted
  caret, which no test here can show without Windows. Left as is. A line of that shape is the trigger to do it: a quote-aware decode in both readers, a case each, and no baseline change.
  (3) and the five notes, **fixed in the docs, each checked against the code.** The hash that decides whether a cached EXE is fresh covers the `.py` files whose names do not start with `~` and `requirements.txt`, `pyproject.toml` and `runtime.txt` (`tools/fast_check.ps1`, `$infraPattern` and
  `-notlike '~*.py'`), so Scenario 10 and the open question tell the user to delete `dist\<name>.exe` or to change one of the program's own files, not any `.py` file; Scenario 6 no longer says a matching hash means the run succeeded (a cached EXE that exits non-zero is deleted and rebuilt
  unless an interactive run had already passed the ten second window of the probe, Scenario 43b); the house rule about `[DEBUG]`, `[TRACE]` and `[INSTALL]` says they are hidden only when they go through `:log` and are shown with `HP_VERBOSE_CONSOLE=1`; the open question names the interactive
  launch line (`Launching your program now via the cached standalone EXE ...`) next to the non-interactive `Fast path: reusing` line, points at the `HP_ENTRY_FILE_ARG` block and the first `call :try_fast_exe` instead of line numbers, and says that the one `self.entryarg.*` row that reuses an EXE
  (`self.entryarg.stops_release_lock`, run 6) reuses the EXE that run 1 built from the same file, so it cannot tell an EXE built from another file. **Numbers:** unchanged, 891 records, 374 unquoted lines, 346 distinct texts, `BASELINE_ENTRIES = 346`.
- **The fourth CodeRabbit review (PR #559, two inline findings, both real, on `1895dee`).** Both were reproduced with a probe before any code changed, and both sit in the audit tool, not in the doc.
  (A) **`is_covered` called a short message covered by being short.** A message whose text, placeholders dropped, was shorter than 6 characters counted as quoted with nothing in the doc (a new `echo ERROR` needed neither a quote nor a baseline line), and a longer message with no 6-character piece was asked for as one string, so `dist\<V>.exe` (stripped `dist\.exe`) could never be covered although the doc quotes `dist\` and `.exe` around a value and stayed on the baseline for want of a string no doc holds. The rule is now piecewise: every piece of 6 or more characters has to be in the doc, and where there is none, every piece that holds a letter or a digit has to be, while a piece of decoration only (`***`, the brackets around a placeholder) is free. On the real file and the real doc the stricter rule flips one message to covered, `dist\<V>.exe`, whose baseline line is deleted, and none to uncovered.
  (B) **The two readers did not own the same echo lines.** The line reader took `echo text`, while `tools/exe_wording.py` reads `echo.text` too (`^@?echo(?:\.|\s+)(.*)$`). With `echo [INFO] documented message` followed by `echo.[WARN] newly visible message`, `messages()` built one block named for its first line, `_wider_records` dropped that block as line-reader-owned, and the line reader's own pass skipped the dotted line, so the second message was in no record and the ratchet could never ask for its quote. `_ECHO_LINE_RE` is now `^echo(?:\.|\s+)(.*)$`; a blank `echo.`, `echo off` and `echo on` carry no text and are no message. `echo(` and `echo:` are read by neither reader and the file has none (its 60 `echo.` lines are 59 blank ones and `echo.>>"~dll_bundle_tried.txt"`, which writes to a file). `test_the_line_reader_and_exe_wording_own_the_same_echo_lines` runs both patterns over every spelling and over every line of the real file and demands the same answer, so a change to either reader fails there.
  **Numbers:** 898 records (327 echo, 529 log, 29 tagged, 13 prompt; 7 more than the 891 of the third review because main moved in between, none of them an unquoted text), 372 unquoted lines, 345 distinct texts, 24 test-only, 17 log-only, `BASELINE_ENTRIES = 345` (the one deleted line is `dist\<V>.exe`). **Red proof:** the fourteen new tests (eleven that fail on the old tool and three controls that pass on both: a blank dotted echo and a hidden one are no message, chained and redirected dotted echoes read like plain ones, a message of decoration only needs no quote) were pushed alone as `83c3db7` and ran in run `50480268082`: all eight lanes red on `self.pytest.unit` alone, "11 failed, 3719 passed, 28 skipped, 1407 subtests passed" in each lane (the row's summary names ten failures; the eleventh, `test_a_short_message_the_doc_does_not_quote_is_a_message_too`, is in the job log of `contract-uv-fail`, which lists all eleven), no other row red before or after the harness, no listed row missing, the gate's `has_failures` true, the CRLF and registry checks green, and the Pages publish still ran and succeeded. The rows the gate lists as not listed (the seven `self.uvrecipe.*` ids of `contract-uv`, `self.lastchance.rerun` in `real` and the post-harness `meta.env.mode` row of every lane) come from main, not from this change.
- **The first quoting slice, in the same PR.** 44 of the 366 texts left the baseline because the doc quotes them now (`BASELINE_ENTRIES = 322` and 344 console records still open for the first reader; 346 and 374 for the widened one, 345 and 372 after the fourth review above). Each quote is from a real CI capture of run `48907863134` (the `real` and
  `contract-uv` job logs, with the test file named next to the block) or is a source excerpt of `run_setup.bat` labelled as one: the start-up guards at the top of the file (PowerShell missing, cannot check, wrong line endings, folder not writable, the
  system-directory stop, `Workspace path invalid` through a UNC folder, the path-length guard), the elevation line both ways, the folder name that starts with a tilde, the hash-based freshness test and the rebuild notice, the REQ-011 stop, the usage stops and an
  entry named without `.py` (Scenarios 2, 6, 7, 10 and 18 and the header's list of source-excerpt scenarios). A capture whose trigger was a test hook says so in the prose outside the fence; no test-hook text sits inside a quoted block (the doc's house rule).
- **The policy, and how to undo it.** Touched means documented: a new message is quoted in the demo doc, in the scenario that shows it, in the same commit; a reworded message that was on the baseline is a NEW message (quote the new wording, delete the old
  text's line, lower `BASELINE_ENTRIES`); a line is never added to get green. The three rules (new uncovered message, stale entry, count) are read from the real files inside `self.pytest.unit`, so they fail on every lane. To undo the whole policy delete
  `tests/test_demo_doc_ratchet.py` and `tests/demo_doc_baseline.txt`; nothing else reads either, and the audit tool keeps working by hand.
- **Not a shall.** No README change: this is a process ratchet like `tests/exe_wording_exempt.txt`, not a requirement of the product. The README's REQ-016 wording about the demo doc, if lane 3 wants one, is a separate decision.
- **Rules and places that change together:** `AGENTS.md` (the "Interface contract with CI" bullet), `CLAUDE.md` (repo map and Testing table), `docs/agent-interconnect.md` ("Every console message is quoted in the demo doc or listed on a frozen baseline"),
  `docs/agent-lessons-learned.md` (a ratchet over existing debt is keyed on the text, has a stale rule and carries a count), `docs/demo-bootstrapper-output.md` (the house rule paragraph near the top), `tools/README.md` (the audit tool is wired into CI now).
- **Next.** Burn the 345 down in slices: quote a group of messages in the scenario that shows it, delete their lines, lower the number. Each slice is docs plus a shorter baseline, so it needs no Windows run beyond the usual matrix. The baseline's order is
  alphabetical, so the slices are better cut by area (the `[ERROR]` lines first: a person reads those hardest) with `python tools/audit_console_messages.py` and the line numbers it prints. A later PR of any lane that adds or rewords a console message now has to
  quote it in the demo doc in the same commit.
- **Slice 2 (docs only, no code).** The runtime-install family (the offer of Item 65 and its follow-ups, 25 baseline entries: the question's lines, the install and
  rebuild lines, the check run's verdicts and the two warnings that name the missing module) is quoted in a new Part and Scenario of the demo doc with the console text of real
  CI runs (run `48989129906`, `real` and `contract-uv` lanes), and the scenario of the last-chance offer no longer says that `W` may remember something. The Scope
  paragraph's Part count was one behind before this slice (the package-entry Part did not change it) and is right now. `BASELINE_ENTRIES` went from 345 to 320;
  the next slices are the dependency check, PEP 723 and pipreqs group, the uv acquisition and fallbacks, and the post-run, optimized-build and briefing group.

### Item 133 (filed 2026-11-28; REQ-002.15, the picker's real 30 second wait, the first of the last three untraced shalls lane 3 took)

- **The gap.** REQ-002.15 (after the numbered list the bootstrapper waits 30 seconds for a number) had only a unit entry: `tests/test_picker_gate.py::PickerWait` reads `set "HP_PICK_T=30"` and the one `choice` line from the batch file.
  Every row that runs the picker sets `HP_TEST_FORCE_PICKER`, which shortens the wait to 2 seconds and is also the only way past the CI marker, so no row ever held the question open for the real time, and nothing showed that
  the 30 is what a person without a test setting gets (a `HP_PICK_T` that the test setting also overwrote would have passed every row).
- **The row.** `tests/selfapps_picker_wait.ps1` (contract-uv lane, gating from its first run) bootstraps a folder of two programs with none of the three non-interactivity signals of REQ-018.9 and no test setting, types nothing, and
  measures from the console line `If you do nothing, the alphabetically-first file is used: a_app.py` (echoed directly before the `choice` line) to the first `Picker entry selected: a_app.py` in `~setup.log` (written directly
  after it), polled every 200 ms. `self.entry.picker.wait` needs `wait 30s` in the prompt, 29 to 38 seconds and `a_app.py` selected (REQ-002.22); `self.entry.picker.wait.control` runs the same folder with `HP_TEST_FORCE_PICKER` and
  needs about 2 seconds, which shows the measurement follows the batch file's own setting and the 30 of the other row is the product's.
- **The open unknown, settled by the first run.** `choice.exe` reads the keyboard, and nothing in the repository had measured what it does with standard input that is a pipe nobody writes to (`selfapps_cascade_timed.ps1` only says
  it "degrades to its default"). The script therefore has two ways to give the bootstrapper an input that stays open and silent, a hidden console window (`console`) and a redirected pipe the harness holds open (`pipe`), and
  calibrates each with a bare `choice /T 5 /D 1` that must still be waiting after 4 seconds and return the default 1; the first that passes runs both bootstraps and both calibrations are in the details. If neither holds the wait both
  rows are red with the calibration sentences, never skipped and never green. A closed standard input (`< nul`) is excluded on purpose: it ends the question at once, which is what the non-interactive rows rely on.
- **Rules that changed together.** `tests/test_picker_wait.py` (66 tests: the batch lines the clock reads in their order, the launch settings of the script, the three judges through real `pwsh` on 36 synthetic runs with the edge of every bound,
  the step and its four upload patterns, the registry, the README note and the shall list); the README note of REQ-002.15 no longer says no row waits the full time; the `UNTRACED_SHALLS` entry is removed; `tests/test_picker_gate.py`'s
  header names the new row; `docs/agent-ndjson.md`, CLAUDE.md and `docs/plan-test-suite-gaps.md` (262 of 271 shalls named, REQ-002 28 of 28).
- **A stop before the rows is red, not silent (CodeRabbit, PR #548).** The two ids cannot be in `tests/expected_rows/contract-uv.txt` before two green runs have written them, so for the first runs a script that stopped before its rows would have left nothing for the aggregate gate to read. The script records each row it wrote (`$rowsWritten`), catches an unexpected stop in the main block (`$crashMessage`, `$allPass` false) and, after the block, writes a failing row with the reason for every id it has not written, before the exit code is decided. `ARowThatWasNotWrittenIsWrittenRed` in `tests/test_picker_wait.py` runs that real block under pwsh (both written, one written, none written) and has a mutation case for each line of it. The second review round found that the work folder and the scrub of the runner's flags still ran before the block, so a stop there bypassed the fallback: both now sit inside it (the folder with `-ErrorAction Stop`), the restore in `finally` is guarded per variable, `ASetupThatStopsBeforeTheRowsIsWrittenRed` runs the real block with a setup that stops (two red rows with the reason, never a calibration) and `script_problems` pins that each setup line sits between the `try` and the `catch`. A script that cannot start at all (a parse error) is not caught by anything inside it: that case is the expected-row list's job after two green runs, and until then the pull request keeps the `no-automerge` label so its first run is read row by row.
- **Not covered, stated.** The keyboard is never typed into (a typed number is `self.entry.picker.number`'s job), and a hidden console and an open pipe stand in for a person's console on a desktop; the calibration shows what the runner's
  `choice.exe` does with each, not what every Windows desktop does. **Result.** The first full run of the final head (`46112397735`, PR #548 at `ffba788`, read from the contract-uv pre-harness artifact) and the main push run of the merge (`46133352882`) were green on all eight lanes. Both rows passed with no skip in both runs: the harness method was `console` (calibration 5.1 s, answer 1; the `pipe` method did not return its calibration choice within the 40 second limit, so it is never used), the control measured 2.1 s with the test setting, and the real row measured 29.9 s and 30.1 s with nothing typed and selected `a_app.py`. The two ids are listed in `tests/expected_rows/contract-uv.txt` from those two runs. The `ccr` review thread of the pull request was answered and resolved; CodeRabbit kept its changes-requested review of an earlier commit because it would not mark the missing-row detection addressed before the ids were listed, which this listing closes.

### Item 134 (filed 2026-12-04; a short, human-readable recipe for a one-file EXE from a PEP 723 script, without the bootstrapper)

- **The ask.** A requestor wanted a lessons-learned page near the demo doc (not in the README) that breaks the usable middle of the bootstrapper out as a recipe of at most five commented PowerShell lines: uv, a throwaway
  environment, the Python version read from the header and never hard-coded (a pin observed), the header never edited, the script never run, `pyinstaller --onefile` as a pipeline-only dependency, no call to `run_setup.bat`. A follow-up wanted a variant that uses an
  existing `requirements.txt` and `runtime.txt` instead of generating from the header, three versions at most. The page is `docs/lessons-uv-pyinstaller-recipe.md`; it lists what the recipes leave out compared with the bootstrapper.
- **The README two-liner does not do it.** `irm https://astral.sh/uv/install.ps1 | iex` and `uvx autopep723 solve_my_probs.py` run the script in a temporary environment in uv's cache (checked on Linux with uv 0.13.13: the program's sentinel file appears, no environment folder is left,
  the header is not edited and PyInstaller is not in that environment), so even when running the code is acceptable it gives PyInstaller nothing to use and one more command is needed. The recipes are that command.
- **The commands.** `uv python find --managed-python --script X.py` prints the Python the header asks for (and fetches a managed one if needed); `uv venv --clear --python <that> .venv`; `uv pip install --python .venv -r X.py pyinstaller` (`-r` accepts a PEP 723 script, so no
  requirements file is generated); `.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile X.py`. The `requirements.txt` variant skips the header, the `runtime.txt` variant reads the minor from `python-3.12.4` (README REQ-004.3: runtime.txt wins over a header range)
  and the short form is one `uv run --no-project --managed-python --python <that> --with-requirements X.py --with pyinstaller pyinstaller ...`.
- **The third-party sample was not used.** It called `uv workspace metadata --script ... --output-version preview` (experimental, absent on uv 0.11.32) and `uv export --script ... --no-emit-project` (the two flags are refused together on uv 0.13.13). Both were checked before they were dropped.
- **Proof.** `tests/selfapps_uv_recipe.ps1` (contract-uv lane, gating, seven `self.uvrecipe.*` rows) reads each recipe out of the doc and runs it under Windows PowerShell 5.1; `tests/test_uv_recipe.py` holds the judges to one red case per rule. The first Windows run (`47451642704`, PR #553 at `7f16841`, the test and the
  draft doc only, the draft holding the third-party sample) was red for the right reasons: the sample failed with "uv is not recognized" (the uv installer does not change the PATH of the window it ran in, so the recipes carry `$env:Path = "$HOME\.local\bin;$env:Path"` on the install line) and the rows
  that need a recipe that the draft lacked said so. It also showed a defect of the test's own fixture (`@($null).Count` is 1 in Windows PowerShell and in PowerShell 7, so a scenario with no requirements wrote a stray `requirements.txt`), fixed with a test first.
- **CodeRabbit follow-up on PR #553 (three findings, all valid, red tests pushed alone first).** (1) The verdicts read the files a recipe left and never its exit code, so a recipe that built the EXE and then failed or hung passed: `Get-BuildProblems` now also takes the recipe's
  exit code, the time out flag and the EXE's own exit code. `powershell.exe -File` ends with 0 unless the script exits or throws, so the harness ends `~recipe.ps1` with `exit $LASTEXITCODE` (the doc's recipes do not carry it) and the recipe's exit code is that of its last native command.
  (2) The `runtime` recipe read `runtime.txt` with a `[version]` cast; in Windows PowerShell (and in PowerShell 7) a failed cast ends only that statement, so `$py` stayed empty and the recipe went on to `uv venv --python` with no value and failed three commands later with
  messages that never named the file. The parse line is now `[regex]::Match("$(Get-Content runtime.txt -Raw)", '\d+\.\d+').Value; if (-not $py) { throw 'runtime.txt names no Python version' }` (`python-3.12.x` is read as 3.12; the `"$( )"` keeps an empty or missing file from
  being a null argument), run through pwsh on real files by `DocRuntimeParseLine` and proven on Windows by `self.uvrecipe.badruntime`, which requires the exact message because the old recipe's own PowerShell error echoes its source line, and that line names runtime.txt too. (3) The work
  folder was removed with `-ErrorAction SilentlyContinue` and made with `New-Item -Force`, so a leftover `dist\solve_my_probs.exe` that could not be removed would have been taken for a build: `Reset-Folder` (the function `tests/selfapps_sysbuild_accept.ps1` has since PR #537) clears it or
  every build row goes red with the reason. The red commit alone (run `47507579979`, head `f398f85`) was red for the right reasons: `self.pytest.unit` in every lane on the new static pins, and `self.uvrecipe.badruntime` on Windows (the old recipe exited 0 after pyinstaller was not found and no line named `runtime.txt`).
- **Second CodeRabbit round on PR #553 (two more findings, both valid, each red test pushed before its fix).** (1) The doc's Known limits said the recipe stops after a failed command. It does not: Windows PowerShell 5.1 goes on to the next line after a native command exits with an error, so a failed `uv` or `pyinstaller.exe` is followed by the commands after it. The doc now says so and tells the reader to treat the build as done only when `dist\solve_my_probs.exe` exists; guarding each line with `if ($LASTEXITCODE) { throw }` would double the five lines, so the doc states the limit and the harness (which ends `~recipe.ps1` with `exit $LASTEXITCODE` and judges the EXE) carries the check. `DocSaysAFailedCommandDoesNotStop` in `tests/test_uv_recipe.py` reads the Known limits section; only its real-doc case was red first (run `47563353714`, head `51eefa0`: `self.pytest.unit` red in all eight lanes for that one test, 3365 passed, and all seven `self.uvrecipe.*` rows true in `contract-uv`). (2) `self.uvrecipe.badruntime` looked for `build` and the EXE but not an empty `dist` folder, so a recipe that got as far as creating `dist` before it stopped would have passed; the caller line now also tests `dist` (`BadRuntimeBuildExistsLine` runs the real line through pwsh on real folders, with the old line as the control that misses an empty `dist`). Red first: run `48750351943` (head `dc7cdf6`, the doc fix plus this test): in all eight lanes `self.pytest.unit` was red for `test_an_empty_dist_is_a_build_left_behind` alone, the doc test green, and the seven `self.uvrecipe.*` rows true in `contract-uv`.
- **Third CodeRabbit round on PR #553 (five findings, all valid).** (1) The page called `.venv` disposable and never said that `uv venv --clear` deletes an existing one, and (2) never said that PyInstaller replaces an existing `solve_my_probs.spec`: the page has a section `What a run overwrites` (a pointer from each of the four recipes, a repeat in the Known limits) and keeps these as a warning, because a separate environment folder would change the five lines of every recipe and the rows that read them; a customized spec goes under another name. (3) The limits told the reader to treat the build as done when `dist\solve_my_probs.exe` exists, which an EXE left by an earlier run satisfies when a `uv` line failed before PyInstaller started: the sign is now the exit code of the `pyinstaller.exe` line (`$LASTEXITCODE` is 0 straight after it), with a delete of an old EXE before a repeat run, and still no sixth recipe line. (4) `CLAUDE.md` said each of the seven rows judges the exit code and the EXE, which `shape` (the doc text alone) and `badruntime` (a nonzero exit and no build) do not: the entry names the five build rows. (5) `BadRuntimeBuildExistsLine` wrote the temporary folder into the driver text as a single-quoted string with ASCII encoding, so a user profile with an apostrophe or a letter outside ASCII in its name would have broken the test on Windows: the folder now travels in the child's environment (`$env:BADRUNTIME_TEST_DIR`). The two doc findings are documentation and exempt from test-first, but their wording is pinned (`DocSaysAFailedCommandDoesNotStop`, `DocSaysWhatARunOverwrites`) and the red commit (`41b58af`, tests only) was pushed alone first: run `48856441311` has `self.pytest.unit` red in all eight lanes for exactly four tests (the two real-doc checks and the two temporary-folder tests) and no other row red; the seven `self.uvrecipe.*` rows were true in `contract-uv`. The fix commit `1c0d73a` ran as `48903721396`: seven lanes (`cache`, `conda-full`, `contract-uv`, `justme-test`, `real`, `uv`, `uv-dl-fallback`) have no red row, `self.pytest.unit` is true in each, and the seven `self.uvrecipe.*` rows are true in `contract-uv`; `contract-uv-fail` has one red row of 115, `self.ux.connectivity.online` (the runner reported no internet on all three attempts of its live-network scenario, which nothing in this change reads), so "Aggregate self-test verdicts" was red on that head and the merge waited for the next commit's full run. That run, `48935890792` on `130b694` (main with Item 131 merged in), has no red row in any of the eight lanes or in the gate artifact (rows per lane: `cache` 129, `conda-full` 218, `contract-uv` 172, `justme-test` 124, `real` 361, `uv` 164, `uv-dl-fallback` 116, `contract-uv-fail` 115), `self.pytest.unit` and `self.ux.connectivity.online` are true in each, and the seven `self.uvrecipe.*` rows are true in `contract-uv`. No re-run of failed jobs was used.
- **Fourth CodeRabbit round on PR #553 (two minor findings, both valid).** (1) The `contract-uv` upload list named `~recipe.*`, `requirements.txt` and `runtime.txt` of each scenario folder but not `solve_my_probs.py`, the program the scenario built and ran, so a red row could not be read without it: `tests/~selftest_uvrecipe/*/solve_my_probs.py` is the fourth selector (forward-slash only like the other three; the list is already past the 32766 character `INPUT_PATH` limit, so no backslash variants). (2) `class Judges` in `tests/test_uv_recipe.py` had no `skipUnless(js.PWSH, ...)`, so on a machine without `pwsh` its tests errored with a `TypeError` (the program path is `None`) instead of skipping; every other `pwsh` class of that file had the decorator. Finding (1) went red first: the pin `test_the_logs_are_uploaded` got the fourth pattern in a commit of its own (`31c7e37`, tests only), and run `48963047475` has `self.pytest.unit` red in all eight lanes for exactly that one test (1 failed, 3627 passed in every lane), no other row red in any lane (`self.ux.connectivity.online` true in `contract-uv-fail`), the seven `self.uvrecipe.*` rows true in `contract-uv`, and the gate artifact red only because of that row. Finding (2) has no CI red form (every runner has `pwsh`), so its proof is local: with `pwsh` off `PATH` the first `Judges` test errors with `TypeError: expected str, bytes or os.PathLike object, not NoneType`, and after the decorator the class is skipped. The fix commit carries both, plus the workflow line.
- **Fifth CodeRabbit round on PR #553 (one minor finding, valid).** The `CLAUDE.md` row of `tests/test_uv_recipe.py` said the test pins closed standard input, but `test_the_scrub_and_the_closed_input_are_there` only looked for the word `ProcessStartInfo`, so deleting `$psi.RedirectStandardInput = $true` or `$p.StandardInput.Close()` from `tests/selfapps_uv_recipe.ps1` left it passing. The needle list now names both lines and the test also requires the redirect to come before the `Close()`. This is a test-only change that is green against the existing script, so no red CI run exists for it (the claim was wrong, the script was not); the proof that each assertion can fail is local: the same test run with the redirect line, and then the close line, replaced in the script text fails, the unchanged text passes.
- **Not covered, stated in the doc.** No fallback provider, no retries, no hidden-import or DLL repair, no check that the EXE starts, no merge of several dependency lists, a `runtime.txt` is read for its first `N.N` only (a file with no version stops the recipe with a message), an open-ended `requires-python` takes the newest Python. The rows are not in `tests/expected_rows/contract-uv.txt` yet: that
  folder belongs to the lane that owns the gate, and an id is listed only after it has appeared in two green runs.

### Item 135 (filed 2026-12-18, PR #563; REQ-007.19, REQ-014.4, REQ-016.8 and REQ-020.3, NOINPUT and HP_NONINTERACTIVE still met the end-of-run pause and the four consent questions)

- **Finding.** README Terms names three non-interactivity signals: `NOINPUT` and `HP_NONINTERACTIVE`, which a person or a scheduler sets, and the CI marker `HP_CI_LANE`. REQ-016.8 and the four consent gates (the System Python question of REQ-014.4,
  the system-Python build question of REQ-007.19, the cascade question of REQ-009 and the damaged-conda question of REQ-020.2/.3) read only the CI marker. So a run started with `NOINPUT=1` or `HP_NONINTERACTIVE=1` and no console still stopped at
  `Press any key to continue` on all 15 pauses, and still read the keyboard at each of the four questions (a closed input answered for it, an open one waited). Every other question of the bootstrapper (the picker, the NI-VISA gate, the hidden-import and repair gates and others) already honoured them.
- **Red first.** PR #563 went up with the tests alone (head `8fb6b2e`): ten Windows rows that clear `HP_CI_LANE` and set one signal each, `self.stoppause.noinput|nonint` (the six stops of Item 130 must end with no prompt and by themselves),
  `self.ux.system.gate.noinput|nonint`, `self.sysbuild.noinput|nonint`, `self.cascade.noinput|nonint` and `self.corrupt.conda.real_noinput|real_nonint` (each question must take its existing no-answer path and print neither its prompt text nor
  a read), plus `tests/test_noprompt_signals.py` (the batch-file rules, red by design on that head). The red run is `50216300861`.
- **The fix.** `run_setup.bat` clears `HP_NOPAUSE` once and sets it from each of the three signals (one line each) before the first pause; the 15 pauses read `if not defined HP_NOPAUSE`. The System Python and build gates gained an
  `else if defined NOINPUT` and an `else if defined HP_NONINTERACTIVE` branch that set the answer `n` after the CI branch; the cascade gate goes to its CI decline label on either signal; the damaged-conda question takes `n` the same way.
  No new log line and no new prompt text: the rows tell a read from a skip by the prompt text that only a real read prints.
- **Rules and places that changed together.** README REQ-007.19, REQ-014.4 and REQ-016.8 name the three signals, REQ-020.3 says the damaged-conda question takes no without asking under `NOINPUT` or `HP_NONINTERACTIVE` (the README note on the provider cascade says the same of its question), and their notes; the
  `batch.ux.pause.gated` row of `tests/harness.ps1`; the pins of `tests/test_stop_pause.py`, `tests/test_sysbuild_accept.py` and `tests/test_choice_cancel.py`; the ten ids in `docs/agent-ndjson.md` and in every baseline that lists
  their CI-marker sibling (listed with the fix commit, citing the red run, as PR #526 did); CLAUDE.md's test table; `docs/open-questions.md` Q2 (the connectivity retry stays open).

### Open question from PR #559, item 1 (answered B 2026-12-21; PR #578, a named file never runs a cached EXE built from another file)

- `run_setup.bat <file>` no longer reuses a fresh cached EXE that was built from another entry file. `~fast_check.entry.txt`
  records the entry after a real build and `:fast_entry_check` compares it with the first argument; an EXE with no record is
  rebuilt once when a file is named; a run without an argument keeps reusing the fresh EXE. README REQ-002.3, rows
  `self.entryarg.noarg_reuses`, `.other_entry_rebuilds`, `.same_entry_reuses`, `.no_record_rebuilds_once`; red run `50914698846`.

### Item 46 (`:die` returns, so a failed run went on and asked for a key press more than once)

`:die` ends with `exit /b`, which returns from its own call only. Closed by goto stopgaps in batches, the maintainer's
decision of 2026-08-21: PyInstaller build failures to `:warn_build_incomplete` and the conda and entry chains to a safe
sink (PR #468 and a follow-on), the two Miniconda install sites to `call :log` (PR #528), six optional-write sites to a
`[WARN]` (PR #531, rows `self.softfail.*`). The last slice (PR #587): a run with no Python interpreter still asked for a
key press three times and ran pipreqs and the dependency step with an empty interpreter. Red row `self.nointerp.onestop`
in run 51239879620 (3 key prompts, 1 expected). Fix: the failures on the way log and set state `error` without pausing,
and `:no_interpreter_stop` explains, calls `:die` once and ends the run. Converting `:die` into a real process halt was
not done; it is in `docs/agent-cold-storage.md`.

### Item 138 (filed 2026-12-23; a second line for a package in one dependency list was erased or ignored)

Found by simulating `tools/dep_merge.py` while reviewing PR #585. One list's lines for a package were reduced to the first one,
so a pin added below an existing line was erased when `requirements.txt` was rewritten; with two bounds on two lines,
`uv add --script` kept only the last in the PEP 723 header, the header outranks `requirements.txt`, and the next run dropped
the other bound. Red rows `self.depmerge.later.second_line` and `.two_bounds` (README REQ-005.1.19 and .20), pushed alone,
run 51289692345. Fix: `tools/dep_join.py` (`HP_DEP_JOIN`), run by `:dm_join_lines` before anything reads the lists. A new
payload and not a change to `dep_merge.py` alone, because the header write-back needs the joined line too and neither
`HP_DEP_MERGE` (about 560 characters free then) nor `HP_PEP723_WRITEBACK` (about 800) had room for the parsing. Not
covered: the same package on two lines with different markers is left as written.

### Item 37 (`self.dll_bundle.recover`, closed 2026-12-23; the last open part was its promotion to a gating row)

The DLL-bundling row first fired in real CI with PR #452. Its promotion needed no change of its own: the row is listed in
`tests/expected_rows/cache.txt` (Item 98) and the aggregate gate fails any `pass:false` row in any lane (Item 35), so a
missing row or a failed rebuild turns a required check red. Seen passing twice (`state: repaired`) in the `cache` lane of
run 51343022834.

### Item 141 (filed 2026-12-25, PR #601; a failed `uv venv` never reached Miniconda)

Found by reading the code. A uv-first run skips the Miniconda download, so when `uv venv` failed and the retry did not
help (a `runtime.txt` that asks for a Python uv has no build of, such as 3.7 on Windows), `:uv_venv_fail` went to
`:try_conda_create` with no `conda.bat`, no conda was tried and the program ran on the embedded Python. README "Provider
fallback trigger" promises the next provider. Red row `self.uv.venvfail.conda` (contract-uv), run 51871184660. Fix:
`call :cascade_acquire_conda` there when the run is uv-first and no `CONDA_BAT` is set, so `PVW_CONDA_EXE` stands.
`self.pvw.workspace.invalid` got a `PUBLIC` of its own, because that path now installs Miniconda.

### Item 142 (filed 2026-12-25, PR #601; the start file was picked differently under Python 3.7)

`tools/find_entry.py` runs under the target interpreter, which a `runtime.txt` can make 3.7 (conda). There `ast.parse`
yields `Str` and `Num` nodes and `ast.Module` takes one argument, so a `__name__ == "__main__"` guard was not recognized
and a file that did not parse crashed the helper, and no program ran. Red rows `self.entry.py37.guard` and
`.unparseable` (conda-full), run 51871184660. Fix: compare node class names and use `ast.Pass()`.

### Item 146 (filed 2026-12-26, PR #601; no package without a wheel could be built on the embedded Python)

The embedded Python tier installed pip with `get-pip.py` alone, which brings `setuptools` and `wheel` only below Python
3.12, and pip's separate build folder reaches the interpreter through `PYTHONPATH`, which the embeddable `._pth`
ignores. So `docopt`, which pipreqs needs, could not build (`No module named 'setuptools'`), and the console blamed the
Python version. Red row `self.embed.sdist.build` (real lane), run 51901640616. Fix: `:try_embed_fallback` installs
`setuptools` and `wheel` right after pip and warns if that fails; the pipreqs failure line names `~setup.log` instead of
a cause.

### Item 147 (filed 2026-12-26; a key pressed after a `set /p` question was on screen was thrown away)

The five questions that follow a run (checkpoint, optimized build, last-chance menu, window, Miniconda) discarded the
pending keys directly before the read, which is after the question is on screen, so an answer typed at once was lost and
a bare Enter then meant no. The reply on PR 589 that this gap was too small to move the line for was the reviewing
session's own judgment, not a maintainer decision; it was filed here to be fixed. Fix: the same
line runs before each question's first shown line, and before the last-chance offer is shown again after `R`, and it is
skipped on automated runs, which never read the console. Rows: the early and rerun runs of `self.typedkeys.*`
(`tests/selfapps_typed_keys.ps1`, contract-uv lane). Red first: run 53148936078 (tests alone, head 50863c2), where the
checkpoint, optimized build, last-chance, window and Miniconda rows failed and `self.typedkeys.control` passed.

The package-folder question of Item 151 (PR 605) had the same shape and got the same line before its screen (README
REQ-021.20, row `self.typedkeys.package`). Red first: run 53221293427 (head 72056a6), where that row failed because a
key typed once the screen showed was thrown away, and the two drain-position unit tests failed.

The question about another Python (PRs 606, 609 and 620, `:python_switch_gate`) came to main in batch 9 with its
line directly before the read, and got the same move (README REQ-018.66, row `self.typedkeys.pyswitch`). Red first:
run 53315844827 (head d70c82e).

### Item 148 (filed 2026-12-26; a failed write of `~provider.state.json` was reported as remembered)

Filed as a guess from reading the code, and reproduced on Windows by run 53148936078 (`self.provider.writefail`, real
lane). The block tested `if errorlevel 1` after `echo ...> "~provider.state.json"`. A redirect that fails leaves
ERRORLEVEL alone, so a read-only file and a folder of that name both got the success line, with only Windows' own
`Access is denied.` on the console. The same test was wrong the other way round: a 1 left by an earlier command stayed
after a write that worked, so the warning was printed for a file that had been written. Fix: `|| goto :pm_write_failed`
on the write line, which sees that line's own result. Two writes of `runtime.txt` use the same `if errorlevel 1` shape and
were not changed here.

### Item 150 (filed 2026-12-26, PR #603; the `__main__.py` hint sent a user to run setup from inside a package)

`:check_deep_main_hint` named the `__main__.py` file's own folder as the place to copy `run_setup.bat`. For a
package (a folder with `__init__.py`) that cannot work: its own imports need the folder above the top package.
Fix (README REQ-002.35 to REQ-002.37): the hint climbs past every folder that holds `__init__.py`, names the
first folder above, and says to copy `run_setup.bat` there only where REQ-002.31 would write a launcher;
otherwise it says setup cannot start the package by itself. The one-folder hint leaves out a runnable package.
Rows `self.empty_repo.deep_main_hint_pkg`, `_pkg_nested`, `_pkg_scripts`, `_pkg_here`, `_pkg_two`, `_pkg_badname`
(`tests/selftest.ps1`).

### Item 152 (filed 2026-12-26; two console lines named the wrong thing)

Seen while reading the console messages for Item 132. When `runtime.txt` asked for a Python the embedded table lacks, the
tier swapped to the floor minor and said `swapped to requested Python 3.10` before the warning that the request was not in
the table. When `PVW_BUILDER=nuitka` and the system-Python build was declined, the next line said it was skipping
PyInstaller packaging. Red rows `self.embed.version.floor` (real lane) and `self.sysbuild.nuitka_prompt`, run 53222123476.
Fix: the swap line says `swapped to Python` for a fallback minor, and the decline line names the Nuitka build.

The same change closes three points CodeRabbit left on PR 601, red first in the same run (`self.pytest.unit`): the embed
sdist row gets a pip cache of its own and requires the built wheel (pip would otherwise reuse one that another scenario
built), `find_entry.py` counts no Python 3.7 `Num`, `Bytes` or `NameConstant` literal as work, and
`self.pvw.workspace.invalid` removes the private `PUBLIC` folder with the Miniconda it installed.
