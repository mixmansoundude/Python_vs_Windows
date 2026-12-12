# AGENTS.md

Operating policy for automated agents (Codex, Copilot, others).

## Ground truth
- Use GitHub Actions CI results as the source of truth:
  - Run page Job Summary.
  - Grouped log tails printed by the workflow.
  - PR failure comment posted by the workflow.
- Local or sandbox runs are advisory only. Windows runner behavior is authoritative.

## CI cost and capacity (do not optimize against these)
- This is a **public repository**, so GitHub Actions minutes are **free and unmetered**. Do not avoid
  adding jobs/lanes, re-runs, or long-running diagnostics out of a concern for billing -- there is none.
- Matrix jobs run on **separate runner VMs in true parallel**. Total CI wall-clock is the duration of the
  *slowest* lane, not the sum. A new lane is "free" in wall-clock terms as long as it finishes within the
  current critical lane's time and a runner is available (standard public-repo `windows-latest` = 4 vCPU /
  16 GB RAM; concurrency limits are generous and not a practical constraint here).
- Therefore: when a step is slow, flaky, or environment-dependent (e.g. a real NI-VISA install that can take
  30-45 min), prefer isolating it in its **own non-gating (`continue-on-error`) lane** rather than embedding
  it in an existing lane -- isolation costs no extra wall-clock and keeps gating lanes fast and deterministic.
- External/environmental failures (blocked downloads, third-party installer quirks) are **not** repo/test/CI
  bugs. Make them legible in logs/NDJSON (e.g. capture installer exit codes and emit a `reason=` token) so a
  non-gating lane surfaces them without being mistaken for a regression. The lane's `continue-on-error` excuses
  only the lane job: a `pass:false` row still fails the "Aggregate self-test verdicts" check (see the "Any
  `pass:false` row" bullet below), so a failed download or installer error stays `pass:false` and holds the
  merge until the row or the code is fixed; `pass:true` plus a `details` flag is for a finding that is not a failure.
- Enforce the single-bootstrapper Prime Directive: `run_setup.bat` must work when dropped next to the app with no committed helper files.
- The CI harness may use additional scripts or assets under `tests/` to inspect the bootstrapper, but those files cannot be required for the real bootstrap flow.

### Current agents
- One CI auto-patcher exists: `.github/workflows/batch-check.yml` job **Model quick-fix (inline)** calling `tools/inline_model_fix.py` with the `gpt-codex-5` model via the inline Models.OpenAI request.
- Iterate and the diagnostics publisher consume NDJSON/git results only; they do not invoke models directly.
- Older "online model" or extra inline experiments were removed; extend this single path for any future model work.

## Do not
- Do not weaken tests or remove logging/artifacts.
- Do not delete or skip checks to obtain a green build.
- Do not change workflow triggers, permissions, or retention.

## No silent features
If something new is observable in logs or produces an artifact, it needs an NDJSON row AND the
artifact path must be added to the test-logs upload in batch-check.yml (both slash-style variants
per existing convention). Observable = any new log line, new file written to disk, or new behavior
detectable by an assertion. Silent features are forbidden.

## Branch coverage policy

Every code branch added to run_setup.bat or related helpers must have a
corresponding test that exercises that branch in CI. This includes:

- Feature flags and fallback paths (e.g. HP_TEST_NOT_ELEVATED)
- Error recovery paths (e.g. retry logic, warn-file driven installs)
- Fast path vs full path branches (e.g. env-state fast path, dep-check skip)

When adding a new branch or fallback:

1. Add an NDJSON row that asserts the branch fired (pass=true when the
   specific log line or artifact is present)
2. If the branch cannot be triggered by the normal CI flow, add a dedicated
   test lane or HP_* flag to force it
3. Do not ship a branch without a test that would catch it being silently
   deleted or bypassed

## Interface contract with CI
- CI asserts on the exact bootstrapper messages emitted by `run_setup.bat` and related helpers.
- When adjusting bootstrap log text or status summaries, update the workflow checks that parse them at the same time.
- Likewise, when tightening CI parsing or summaries, ensure `run_setup.bat` keeps emitting the expected phrases.
- Always validate both sides together so the message contract stays synchronized and avoids false regressions.
- Every console message of `run_setup.bat` is quoted in `docs/demo-bootstrapper-output.md` or listed on the frozen
  `tests/demo_doc_baseline.txt`, and `tests/test_demo_doc_ratchet.py` (inside `self.pytest.unit`, so on every lane) fails on
  a new or reworded message that is neither. A change to console text therefore edits the demo doc in the same commit; a
  reworded message that was on the baseline is a new message, so quote it, delete its old baseline line and lower
  `BASELINE_ENTRIES` in the test. The baseline only shrinks: never add a line to it to get green.
- The only parser-facing signal for iterate presence is the single line '* Iterate logs: {found|missing}'. Any additional iterate-related details are advisory and must not change consumer logic.
- The diagnostics publisher expects the iterate job to upload a single artifact named `iterate-logs-${run_id}-${run_attempt}` that contains the `iterate/_temp/` payload plus the job summary. Missing that artifact yields '* Iterate logs: missing'.
- The pre-flight iterate gate intentionally fails when NDJSON inputs are missing; do not "fix" that failure. The later NDJSON summary (cache+real) is the real verdict once results land.

## Test-first for bug fixes and new behavior (mandatory)
- Before changing run_setup.bat, tools/, or any payload for a bug fix or a new behavior, first add
  a regression test (a Windows CI scenario, or a Python unit test where that is enough) that
  reproduces the ORIGINAL symptom.
- Push that test alone and prove it turns CI red on the real check it belongs to. A test that has
  never failed proves nothing. Record the red run (run id) in the PR description.
- Only then land the fix in a separate commit that turns the same check green.
- A red regression test that is part of a gating lane blocks PR automerge, as it should. Do not
  mark it non-gating, skip it, or weaken it to get past that block.
- Exception: pure documentation changes, and fixes where no CI check can observe the symptom. For
  the exception, say why in the PR description and name the check that would have caught it.

## New tests gate immediately (mandatory)
- A new test gates from its first run. A red new test usually means the test is still being written,
  and red holds auto-merge, which is the safe outcome. Do not park a new test in a non-gating lane or
  behind `continue-on-error` so that it can "soak" first, and do not hide a red row to look green.
- Only a test whose failure can come from a transient network or provider condition rather than from
  the code (a download, a third-party installer, a test that deliberately bypasses a fallback) may start
  non-gating. Say why in the PR description, keep its row visible in the diagnostics, and watch it on
  every run: a failure that looks transient can turn out to be permanent.
- No false green. Putting a test in a non-gating lane, or dropping a row from the shared results,
  never turns a failing result green: the check either asserts the expected failure and its reason, or
  the row stays red.
- Promoting an EXISTING non-gating lane or row (CLAUDE.md Item 35) still needs several consecutive
  complete green matrices first; that is a different question from how a new test starts.
- Any `pass:false` row in ANY of the eight lanes holds auto-merge, including the lanes with no required
  check of their own (`cache`, `uv`, `justme-test`, `contract-uv`, `contract-uv-fail`, `uv-dl-fallback`):
  the "Aggregate self-test verdicts" check, which branch protection requires, reads every lane's
  pre-harness rows and fails on the first one (Item 35, criterion C6). A row that records a finding and
  not a failure (a measurement that may come out either way) writes `pass:true` and a `details` flag, as
  `self.nuitka.cachesafety` does with `inconclusive`. A provider-dependent `uv`-lane row can turn every
  PR red when upstream moves (Item 80 was five rows for two days): fix the row or the code, never mute
  the gate.

## Writing README requirements (mandatory)
The README is the specification, so a requirement in it has to be something a test, a demonstration, an
inspection or an analysis can settle. This is a light reference to formal practice (NASA Systems Engineering
Handbook, SP-2016-6105, Appendix C on writing requirements; the INCOSE Guide to Writing Requirements); when
a case is unclear, read those and keep the intent of the existing text.
- **Keywords.** `shall` is a binding, verifiable requirement. `should` is a goal or preference. `will` is a
  statement of fact. Use no other modal verb in a requirement, and never `must`, `may` or `might` in a shall.
- **Section shape.** A `[REQ-nnn]` section opens with its goal, written with `should`, and keeps that id.
  Beneath it, each verifiable requirement is one `shall` with its own id `REQ-nnn.m`, a criticality tag
  (`[critical]`, `[major]` or `[minor]`) and nothing else in its bullet. Rationale, mechanism, file names,
  commands, flags and examples go in a "Notes (non-normative)" block after the shalls, never in a shall.
  Every goal has at least one shall under it (`tests/test_req_trace.py` fails a converted section without
  one), and every shall has a stable id: do not renumber or reuse one.
- **One shall, one thought** (NASA Appendix C): one subject and one predicate, so a sentence joined by "and"
  or "when ... otherwise" becomes two ids. Active voice with a named subject ("the bootstrapper shall").
  State the need, not the means. Positive form ("shall complete", not "shall never abort"), unless the
  prohibition is the need. Use defined terms from the README's Terms section and the definite article.
- **No vague or open words in a shall**: "about", "such as", "etc.", "and/or", "as appropriate", "fast",
  "user-friendly", "TBD". Give limits as numbers (10 seconds, 3 rebuilds) and lists in full. A figure or
  a list in a shall is checked against the code before it is written.
- **Verifiable means any of four methods**: test, demonstration, inspection (read the code, the log or the
  command line) or analysis. A shall is not demoted to a goal because no CI row covers it today; a missing
  row is a gap in the trace, which `tests/test_req_trace.py` and `docs/plan-test-suite-gaps.md` track. An
  absolute negative that no method can settle (for example "contains only the libraries the program uses")
  is a goal; keep a shall for the part that can be checked (which libraries are excluded, and when).
- **Tests trace to shalls.** A row's `req` tag names the sub-id it verifies (`REQ-021.4`, or `REQ-005.1.17` at the
  third level); a row that proves several shalls lists them with commas (`req = 'REQ-009, REQ-018.27'`), and one
  shall may have several rows. A new shall gets its row in the same change, written first and read red.
  `tests/test_req_shall_trace.py` fails a README shall that no row names unless `UNTRACED_SHALLS` lists it with
  a reason: `gap:` for a clause nothing proves, `unit:` for a unit test that does, `inspection:` where the
  README names inspection. Tag a row only when it, with the unit tests that run next to it, shows the shall's
  response and no clause is left without proof; a tag that only shortens the list is a false green.
- **Terms, flags and status.** Words such as "interactive run" are defined once in the Terms section, by the
  documented controls (`NOINPUT`, `HP_NONINTERACTIVE`, and the CI marker `HP_CI_LANE`); `HP_TEST_*` hooks
  never appear in a shall. Words about build status ("built", "planned", "decided, not yet built") do not
  belong in the README; status lives in CLAUDE.md and the traceability notes.
- **README and code disagree.** If the difference is only how a goal is reached, raise the shall to the
  goal and move the mechanism to the notes. If the code does not meet the goal, that is a bug: file it and
  keep the shall. If the owner has to choose, add the question to `docs/open-questions.md`.
- **Convert incrementally.** Rewrite a requirement's section in the change that works on its tests, not in
  a bulk restructure, and keep its existing prose where the intent is not yet restated.

## Conda policy (mandatory)
- Enforce conda-forge only.
- Before any update/install:
  - `conda config --env --add channels conda-forge`
  - `conda config --env --remove channels defaults` (ok if absent)
- Always install with `--override-channels -c conda-forge`.

## How to work here
- Read and enforce the **README.md** and follow the "Software Requirements Directive".
- Make minimal, surgical patches in failing areas:
  - `run_tests.bat`, `tests/harness.ps1`, files under `tests/**`.
- If you cannot call Actions APIs:
  - Trigger CI by push (or an empty commit) and wait for completion.
- Base every decision on CI output (Job Summary, grouped tails, PR failure comment).

## CI Polling and Verification

### 1. Pushing cancels the running CI, so push once and wait

`batch-check.yml` runs with `concurrency: batch-check-<ref>` and `cancel-in-progress: true`, so every
push to a branch cancels that branch's in-progress run. A full run (all 8 matrix lanes plus the
diagnostics publish) takes about 90 minutes (see CLAUDE.md "CI wall-clock duration"). A cancelled
run still publishes a near-empty page to the diagnostics site, which is not evidence of anything.

- Real code change (anything that touches `run_setup.bat`, `tools/`, `tests/`, or `.github/`): push
  once, then do not push again until that run has finished and the diagnostics site shows it.
  Pushes to different branches do not cancel each other.
- A test-first regression test (see "Test-first" above) is a code change: wait for its red run to
  finish and record the run id before pushing the fix.
- Docs-only follow-up commits may be pushed back to back once the last code change is green. Each
  push cancels the previous docs-only run, which is fine because only the last one has to finish.
  Never stack a docs push on a code push whose run is still going.

How to tell a run has finished: the run for the pushed commit has `status: completed` in
Actions. That is the authoritative check. The diagnostics site is a single shared page that every
branch's publish overwrites (and each publish rebuilds the whole site), so `diag/latest.json` only
confirms your run while it names your run id; if it names a different run, another branch
published after yours, so read your run's artifacts through the Actions API instead. The smallest
useful one is `ci_test_results-selftest-<lane>-<run>-1` (about 10 KB, one `~test-results.ndjson`
with every row of that lane); the `diag-selftest-*` artifacts are large (over a gigabyte each until the snapshot step
left the scratch folders out at every depth, PR 557), so read the size in the artifact list before downloading one.

```bash
# status of the run for a pushed commit (REST works where GraphQL does not)
gh api "repos/mixmansoundude/Python_vs_Windows/actions/runs?head_sha=<sha>" \
  --jq '.workflow_runs[] | [.id, .name, .status, .conclusion] | @tsv'
# which run the diagnostics site currently shows (any branch's, not necessarily yours)
curl -s "https://mixmansoundude.github.io/Python_vs_Windows/diag/latest.json"
```

Do not poll in a tight loop: check every 10 to 15 minutes, or rely on PR activity notifications
where the environment provides them. If CI is red, self-heal before proceeding to the next commit.

### 2. After CI is green, verify outputs via the diag site

Green NDJSON rows are necessary but not sufficient. Also:

- Fetch the relevant ~setup.log.txt from the diag site and confirm expected log lines are
  present for the change made.
- Check that new artifact files appear in the inventory if the change was supposed to produce them.
- Confirm the NDJSON row count in each lane is non-decreasing from the last known-good run (check the diag site).

URL pattern for setup logs:

```
https://mixmansoundude.github.io/Python_vs_Windows/diag/<RUN>/_mirrors/_artifacts/batch-check/test-logs/test-logs-selftest-conda-full-<RUN>/tests/~envsmoke/~setup.log.txt
```

### 3. Opening a PR

After all commits are pushed and CI is confirmed green with diag verification, open a PR with:

```
gh pr create --title "<descriptive title>" --body "<summary of changes>"
```

No label is required. Auto-merge fires automatically for all non-draft PRs unless the
'no-automerge' label is present.

Do NOT open a PR before CI is green on the final commit. Exception: a test-first change opens
its PR as soon as the regression test is pushed, so the thread receives CI events. Do not add
the 'no-automerge' label (maintainer decision 2026-10-09). The PR body names the rows that are
expected red; a green check mark is never evidence either way, so read the NDJSON rows of the
run itself. Record the red run, push the fix, and confirm the same rows are green on the fix.

# Iteration Contract (Agent)

You MUST follow this order every loop:
Always run yml lint on workflow.

IF scope change requested -> create backlog item; DO NOT edit current requirements unless explicitly told to do so.

IF CI red -> fix CI.

IF tests error (crash/invalid) -> fix tests/harness. Run yml lint, python compile, install and run pyflakes, do other self checks/tests.

IF tests fail (assert red) -> fix product code at root cause.

IF all green -> verify no false passes (hunt flakiness/missing checks).

ELSE IF unmet requirement exists -> implement ONE slice.

ELSE IF implemented behavior lacks a test -> add ONE test.

IF any code is untraceable to a requirement -> add comment:
`derived requirement: <why needed>` and propose a requirement.

THEN stop and open/append a PR. One loop = one change set.

- Canonical pipreqs invocation (locked by CI gates):

  `pipreqs . --force --mode compat --savepath requirements.auto.txt`

  compat mode ensures cross-runner determinism; --force overwrites stale output; --savepath keeps the generated file separate from the source-of-truth requirements.

## Admin scope
- Core flow is non-admin (Miniconda + env under `%PUBLIC%\Documents`).
- NI-VISA is optional and may require admin rights; treat as warn-only unless the app imports `pyvisa` or `visa`.

## Windows Scripting Conventions

### Batch path quoting
- Assign with `set "VAR=value"` (quotes wrap the whole assignment, not the value).
  Never use `set VAR="value"` -- the quotes become part of the string and cause double-quoting on expansion.
- Execute with `"%VAR%"` at every file-system call site (`del`, `if exist`, `mkdir`, `move`, `copy`, `pushd`).
- Exception: NSIS installer `/D=` parameter cannot be quoted -- leave as `/D=%VAR%` (NSIS restriction).

### PowerShell 5.1 web requests (TLS)
- Prepend `[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12;`
  to every `Invoke-WebRequest` call. PS 5.1 on older Windows defaults to TLS 1.0/1.1 which modern CDNs reject.
- Keep `-UseBasicParsing` on all `Invoke-WebRequest` calls.

### Admin awareness before system-wide installs
- Before any system-wide install, check elevation silently:
  `fsutil dirty query %systemdrive% >nul 2>&1`
  If `errorlevel 1`, skip the system-wide path and fall back to per-user installation.
  This avoids unexpected UAC prompts on non-elevated machines.

## Style and robustness
- Keep ASCII plain text; avoid non-ASCII punctuation.
- Prefer quoting/escaping and logic fixes over silencing errors.
- Avoid `EnableDelayedExpansion` unless strictly scoped; disable afterward.
- Batch file syntax has been a critical source of failures. Especially for escaping special characters.
  - Since batch file syntax is tricky, and there is not an easy checker, if you cannot run it on a windows environment then utilize the CI workflow actions that run on every push so wait for the results to appear and recheck after the push.
- Do not change line endings manually; follow .gitattributes.
- If you change the bootstrapper's console text or these entry rules in a future PR, update the self-test and any entry-selection tests accordingly.
- The bootstrapper's exit code when no Python files are present is not a release contract; guard on the console text instead.
- Be sure to sanity check anything touched before submitting code. Recommended options include:
  - Python: `python -m compileall -q .` and `python -m pyflakes .` (install `pyflakes` if needed).
- PowerShell:
    - **Do NOT skip PowerShell validation just because the host is Linux.** `pwsh` installs and runs
      reliably on these Linux runners -- this is a proven, repeatable path, not a long shot. If a script
      under `.ps1` is touched, install `pwsh` and validate it. "I'm on Linux so I can't check PowerShell"
      is not an acceptable reason to push unvalidated `.ps1` changes.
    - **Fastest check (no PSGallery, no script execution): AST parse via the .NET parser.** This catches
      every syntax error (unbalanced braces, bad here-strings, parameter-name `-or`/`-and` traps) in
      milliseconds and runs identically on Linux and Windows. Use it as the default `.ps1` pre-commit gate:
      ```
      pwsh -NoProfile -c "[System.Management.Automation.Language.Parser]::ParseFile('tests/selftest.ps1', [ref]\$null, [ref]\$null)"
      ```
      Exit code 0 with no output means the file parses cleanly. To sweep every PowerShell file:
      ```
      pwsh -NoProfile -c "Get-ChildItem -Recurse -Include *.ps1,*.psm1,*.psd1 | ForEach-Object { \$errs=\$null; [System.Management.Automation.Language.Parser]::ParseFile(\$_.FullName,[ref]\$null,[ref]\$errs) > \$null; if (\$errs) { Write-Host \"FAIL \$(\$_.FullName)\"; \$errs } }"
      ```
      (`tools/ps-compileall.ps1` wraps this sweep if you prefer a named helper.)
    - If `pwsh` is not yet present, install it first (works on these runners as of 2025-11-09):
      ```
      sudo apt-get update
      sudo apt-get install -y wget apt-transport-https software-properties-common lsb-release
      wget -q "https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/packages-microsoft-prod.deb" -O packages-microsoft-prod.deb
      sudo dpkg -i packages-microsoft-prod.deb && rm packages-microsoft-prod.deb
      sudo apt-get update
      sudo apt-get install -y powershell
      ```
      Verify with `pwsh --version` (7.5.4 installs cleanly). If the apt path is blocked, the Microsoft
      install docs cover tarball and snap alternatives -- try those before declaring pwsh unavailable.
    - **No-sudo / restricted-env fallback (verified 2026-06-22): direct tarball install.** When apt/sudo
      is unavailable in the cloud session, download the release tarball straight from GitHub and run it
      from a local prefix -- no root needed:
      ```
      curl -fsSL --max-time 90 \
        https://github.com/PowerShell/PowerShell/releases/download/v7.4.6/powershell-7.4.6-linux-x64.tar.gz \
        -o /tmp/pwsh.tar.gz
      mkdir -p /opt/pwsh && tar -xzf /tmp/pwsh.tar.gz -C /opt/pwsh && chmod +x /opt/pwsh/pwsh
      /opt/pwsh/pwsh --version   # -> PowerShell 7.4.6
      ```
      Then use `/opt/pwsh/pwsh -NoLogo -NoProfile -File tools/ps-compileall.ps1` for the syntax sweep.
    - **Correction (2026-08-04): PSGallery is NOT currently blocked** -- `Install-Module -Name PSScriptAnalyzer -Scope CurrentUser` installed cleanly (v1.25.0, real download from
      powershellgallery.com) in this same sandbox class. The prior "blocked by proxy 403" note was
      either environment-specific or has since been fixed upstream; re-verify before trusting either
      claim if this keeps changing. PSScriptAnalyzer is a genuine style/correctness linter for
      `.ps1`/`.psm1`/`.psd1` files -- functionally different from the AST-parse sweep above (that
      only proves a file parses; PSScriptAnalyzer flags style/best-practice issues within a file that
      already parses fine, closer to what `pyflakes` does for Python in CLAUDE.md's sanity sweep).
      **Not currently wired into the sanity sweep or CI** -- a full run across `tests/`+`tools/`
      produces real signal buried in heavy repo-specific noise: ~90% of findings come from
      `PSAvoidUsingWriteHost` and `PSAvoidUsingEmptyCatchBlock`, both of which fire against this
      repo's own deliberate, established conventions (`Write-Host` for test diagnostic output --
      never captured into comparison buffers, by design; the shared "swallow an unparseable
      `~bootstrap.status.json` and let the pass predicate's exact-match handle it" pattern used
      across 6+ `selfapps_*.ps1` files) plus `PSAvoidUsingPositionalParameters` (a style preference
      this repo's scripts don't consistently follow). Wiring it in would need a
      `PSScriptAnalyzerSettings.psd1` excluding at least those three rules first, mirroring how the
      sanity sweep's own MARKDOWNLINT step is already scoped to MD029 only rather than every
      markdownlint rule -- not done speculatively ahead of an actual need. When linting IS needed
      ad hoc, prefer `Import-Module PSScriptAnalyzer; Invoke-ScriptAnalyzer -Path <file>` directly
      over relying on CI, since CI (CodeRabbit's own review tooling) already surfaces PSScriptAnalyzer
      findings on PRs independently.
    - After installing `pwsh`, sanity-check modified scripts by invoking them directly. For example, populate temporary directories for `DIAG`/`ARTIFACTS` and run `pwsh -NoLogo -File tools/diag/publish_index.ps1` to catch syntax errors.
    - Use `pwsh -NoLogo -NoProfile -File tools/ps-compileall.ps1` for syntax-only sweeps across `.ps1`/`.psm1`/`.psd1` files when you need a lightweight pre-commit check without PSGallery access.
- YAML (and GitHub Actions): run `python -m yamllint <file>` (or `actionshub/yamllint@v1`) and `actionlint -oneline` for workflow validation.
  - Preferred actionlint install: `curl -sSLO https://github.com/rhysd/actionlint/releases/latest/download/actionlint_linux_amd64.tar.gz && tar -xzf actionlint_linux_amd64.tar.gz actionlint && ./actionlint -oneline .`
  - If the release tarball resolves to "Not Found" due to proxy filtering, install with Go instead: `go install github.com/rhysd/actionlint/cmd/actionlint@v1.7.1` and add `/root/.local/share/mise/installs/go/1.24.3/bin` to `PATH` before running `actionlint`. On this runner `go env GOPATH` resolves to `/root/go`, so the compiled binary also lives under `/root/go/bin` -- add that directory to `PATH` if the mise shim is absent.
  - JSON: `jq -e .` over `*.json`.
- Markdown (`CLAUDE.md` specifically): `npm install -g markdownlint-cli2`, then `markdownlint-cli2 CLAUDE.md` (or via `tools/run_sanity_sweep.sh`, which runs this automatically -- see "Recurring tooling" below). Deliberately narrow: `.markdownlint-cli2.jsonc` at the repo root disables every rule except `MD029` (ordered-list-item-prefix). This repo's docs are a long-form historical record, not GFM-polished prose -- a full default pass produces ~2700 hits on `CLAUDE.md` alone, almost all line-length (`MD013`), a rule this repo has no interest in enforcing. `MD029` is kept because it backstops a real convention: `CLAUDE.md`'s "Active Backlog" section uses item numbers as **stable cross-referenced identifiers** (e.g. "(Active Backlog item 14)"), not literal sequential list order, so a new numbered item can silently collide with markdown's own ordered-list renumbering rules if written as a literal `N.` marker. **New Active Backlog items should be bullets (`- **...`) with the number spelled out in prose, not literal ordered-list markers.** (Item 7 -- the one entry that historically used a literal `7.` marker instead, grandfathered as a known MD029 exception -- was closed and moved to `docs/agent-closed-backlog.md` on 2026-07-31, so this check should now come back fully clean with zero findings; a finding here again is a real regression, not an expected baseline.) This check is advisory only (never fails the sweep) and scoped to `CLAUDE.md` only -- `README.md`/`docs/*.md` use their own numbering schemes (e.g. "Finding N") that were not reviewed against this convention.
  - Generic paired-delimiter scan for `.bat`, `.cmd`, `.ps1`, `.py`, `.yml`, `.yaml`, `.json`:
    - `tools/check_delimiters.py` validates (), {}, [], and quotes " ' (handle escapes and ignore comments when practical), plus a growing set of targeted `.bat`/`.cmd`/`.ps1` heuristics for regressions that have actually bitten this repo -- each one has a `# derived requirement:` comment in the source explaining the exact incident it guards against. Current heuristics: `-like` PowerShell wildcard patterns embedded in batch strings with an unmatched `[`; `set VAR="value"` instead of `set "VAR=value"`; unquoted `%VAR%` in a file-system command (`del`/`if exist`/`mkdir`/`copy`/`move`/`pushd`); unescaped `|` inside a `for /f` backtick subshell; PowerShell `-or`/`-and` outside a conditional; and (added 2026-07-25, see docs/agent-lessons-learned.md's "`rem` needs a space after it" entry) a `rem` comment line whose very next character is not whitespace, which cmd.exe parses as an attempt to run a literal command rather than a comment.
    - For `.bat/.cmd`, treat `^` as escape and `REM`/`::` as comment starts; avoid over-parsing redirection symbols.
    - For `.ps1`, respect `#` comments and here-strings (@'...'@, @"..."@) when counting delimiters.
    - **When a real bug is found only via a real Windows CI run (not catchable by any local static check that existed at the time), treat "can this become a `check_delimiters.py` heuristic" as a standing question before closing out the fix.** Not every lesson generalizes into a safe, low-false-positive static check -- see docs/agent-lessons-learned.md's "Prefer raw .NET types over Utility-module cmdlets" entry for an example that was deliberately NOT automated (the root cause is scoped to a specific invocation topology under Windows PowerShell 5.1 that a text-level scanner cannot reliably detect; a blanket flag on `Get-FileHash`/`Get-Content`/etc. usage across every `.ps1` file would be mostly false positives, confirmed by grepping the current `tools/*.ps1` files before deciding against it) -- but when a check is both cheap and has zero observed false positives against the real codebase (as with the `rem`-spacing check), add it.
    - **Blinter** (`pip install blinter`, `tboy1337/Blinter` -- a general-purpose Windows batch-file
      linter, 147 rules across error/security/warning/performance/style categories; this is what
      surfaces as CodeRabbit's own automated-review findings against `.bat`/`.cmd` files, e.g. its
      `SEC016` rule) is functionally DIFFERENT from `check_delimiters.py`, not a duplicate --
      Blinter is broad, generic batch-linting; `check_delimiters.py` is narrow, repo-specific
      hazard detection tuned to incidents that have actually bitten this repo. **Investigated
      2026-08-04, NOT currently wired into the sanity sweep**: running Blinter directly against
      `run_setup.bat` produces heavy false-positive noise against confirmed-correct patterns --
      e.g. `E001` ("63 unclosed parenthesis blocks") when `check_delimiters.py` finds zero issues
      on the same file; `E006` ("undefined variable") flagging every intentional `HP_*`/`PVW_*`
      scaffolding var this repo deliberately never `set`s (see "Env-var flags are scaffolding" in
      `docs/agent-lessons-learned.md`); `E030` flagging CORRECT `^>` caret-escaping inside `echo`
      lines as an error. Blinter supports a `blinter.ini` `enabled_rules`/`disabled_rules` config
      (same scoping mechanism the sanity sweep already uses for markdownlint's MD029-only pass),
      so a scoped adoption is plausible in principle, but would need a real per-rule audit across
      all 147 rules to build a trustworthy repo-specific allowlist first -- not done speculatively.

## Recurring tooling (do not re-derive these procedures by hand)

Two scripts exist specifically because their underlying procedure was being re-derived ad hoc,
repeatedly, across sessions -- formalizing them removes the risk of a slightly-wrong one-off
version (see docs/agent-lessons-learned.md's "Never open a real source file in Python `'w'` mode"
entry for a near-miss this class of mistake actually caused). If you find yourself writing a
similar one-off script for the third time in a session, consider whether it belongs here instead.

- **`tools/run_sanity_sweep.sh`** -- runs the full "Mandatory Sanity Checks" block from
  `CLAUDE.md` (compileall, pyflakes, `check_delimiters.py`, an advisory `markdownlint-cli2`
  MD029-only pass over `CLAUDE.md` -- see the Markdown bullet above -- yamllint, actionlint, the
  ASCII sweep, `git diff --stat`, the PowerShell AST parse sweep, pytest) as one command with a clear
  per-check pass/fail summary at the end, instead of copy-pasting the block by hand before every
  commit. Pass extra touched files as arguments to extend the ASCII sweep's file list (CLAUDE.md:
  "illustrative, not exhaustive -- extend it to cover whatever files the current change actually
  touches"). Exit code reflects overall pass/fail. Does not auto-install missing tools (`pwsh`,
  `actionlint`, `yamllint`, `pyflakes`) -- a missing tool is reported as a failed check with a
  pointer back to this file's own install instructions above.
- **`tools/sync_payload.py`** -- the ONLY sanctioned way to re-sync an embedded `HP_*` base64
  payload line in `run_setup.bat` after editing its canonical `tools/` source. Never hand-roll
  the read/re-encode/splice/write sequence with a one-off `python -c` snippet -- that is exactly
  what caused the near-miss documented in docs/agent-lessons-learned.md. Usage:
  `python tools/sync_payload.py HP_VARNAME tools/the_file.py` (add `--check` to verify without
  writing). It refuses to write if the target line isn't found exactly once, if the resulting
  diff touches anything other than the one intended line, or if the line would exceed the CMD
  8191-character budget (unless `--force`). See "Embedded Helper Update Workflow" in
  docs/agent-lessons-learned.md for the full procedure, including the no-canonical-source case.

- Work in an explicit loop: **Plan -> Check the plan -> Execute -> Self-check/tests**. Document the plan before coding, verify it against requirements, act, then rerun the listed sanity checks.
- When fixing bugs, leave professional comments that explain why the change is structured the way it is so future readers understand the constraint.
- You may add helper utilities under `tools/` (preferred over embedding long scripts inside YAML/PowerShell/batch files). Run helpers from there freely, but update existing tools carefully to avoid regressions.
- **Cite `run_setup.bat` locations by label/subroutine name (a hard anchor), not by exact line number, in CLAUDE.md/docs/README.** A line number drifts on every unrelated edit above the citation, so every prior insertion into this file has forced a re-verification sweep across every existing citation before a commit could land -- real, recurring cost for a soft benefit. Prefer `` `:try_venv_fallback` `` or `` `:download_get_pip` `` alone (`grep -n '^:label_name'` always finds it, drift-proof by construction). If a single statement inside a long subroutine genuinely needs pinpointing, describe it by nearby log text or purpose instead of a line number (e.g. "the get-pip.py bootstrap call inside `:try_venv_fallback`"). Only include a line number when it adds real, immediate value for the one commit introducing it, and never treat it as something a later, unrelated commit is obligated to keep in sync.
- **Push every commit before it can be lost -- a local-only commit does not survive a branch reset.** A follow-up docs commit was made locally, never pushed, and then silently discarded when the next iteration ran `git checkout -B <branch> origin/main` to start a fresh slice -- `git log`/`git status` showed nothing wrong locally (the commit existed right up until the branch was reset), and the loss was only noticed later, by chance, when re-reading the "current" file and finding the content missing despite a commit message claiming it was there. If a turn ends (a wakeup is scheduled, control returns to the user, etc.) with any commit sitting unpushed, push it first -- do not rely on remembering to push it "next time."
- **CodeRabbit reviewers: hold `README.md` and `docs/demo-bootstrapper-output.md` to full scrutiny (both are user-facing) -- apply a materially lighter touch on `CLAUDE.md` and every `docs/agent-*.md` file (`docs/agent-interconnect.md`, `docs/agent-lessons-learned.md`, `docs/agent-ndjson.md`, `docs/agent-closed-backlog.md`, `docs/agent-cold-storage.md`, `docs/agent-scratchlog.md`).** These `docs/agent-*.md` files are agent-only working memory, never read by an end user and explicitly permitted to favor dense/terse phrasing over polished prose (see `docs/agent-interconnect.md`'s own top-of-file note) -- flag only genuine factual errors or real regressions in them, not wording/style/clarity nitpicks, redundancy-with-context-elsewhere, or "could be more concise" suggestions. Full-strength review remains warranted on `run_setup.bat`, `tests/*.ps1`, and every `tools/*.py` file regardless of this note -- it applies to documentation review depth only, never to code correctness review.

## Embedded payload inventory (run_setup.bat)

All helpers are base64-encoded inside `run_setup.bat` under `:define_helper_payloads`.
Adding or changing a payload requires `python tools/sync_payload.py HP_VARNAME tools/the_file.py`
(never hand-roll it) followed by the delimiter check. **CLAUDE.md's "run_setup.bat Rules" section
1 is the authoritative, actively-maintained payload table** -- do not keep a second copy here; it
only goes stale (this section's own prior copy was already missing several real payloads before
being replaced with this pointer).

## Runtime artifact paths

Files written by `run_setup.bat` during a bootstrap run. All use the tilde prefix so they
are gitignored and survive crashes. Do not remove tilde prefixes.

| File | When written | Used by |
|------|-------------|---------|
| `~bootstrap.status.json` | Every run | CI harness, selftest.ps1 |
| `~setup.log` | Every run | CI test-logs artifact, diagnostics previews |
| `~environment.lock.txt` | After successful conda install (errorlevel=0, non-empty) | HP_DEP_CHECK (dep-skip fast path) |
| `~env.state.json` | After successful full bootstrap | HP_ENV_STATE (env-state fast path) |

Schema for `~env.state.json` (schema=1):
```json
{"schema": 1, "env_name": "...", "env_path": "...", "python_version": "...",
 "req_hash": "...", "runtime_hash": "...", "lock_hash": "..."}
```
Unknown schema is treated as stale (triggers full rebuild, not error).

## Version Metadata Maintenance

The `[VERSION_METADATA]` block at the top of `run_setup.bat` records the last verified execution environment.

**Maintenance Rule:** If a CI run passes on a version of Windows, PowerShell, or Python newer than
what is listed in the `[VERSION_METADATA]` block, update that block to reflect the latest verified
environment. Fields to keep current:

- `Last Verified Date` -- date of the confirming CI run (YYYY-MM-DD)
- `Verified Windows` -- Windows version(s) confirmed passing
- `Verified PowerShell` -- PowerShell version confirmed present on the runner
- `Verified Python` -- Python version(s) used in CI (CI Default / Latest)
