# ASCII only
# selfapps_pvw_overrides.ps1 - CLAUDE.md former Active Backlog item 10: PVW_PYTHON_EXE and
# PVW_WORKSPACE had ZERO test coverage of any kind (unlike PVW_UV_EXE and PVW_TARGET_PY, which
# each have real, valid-value end-to-end CI coverage incidental to another test's own purpose,
# and PVW_CONDA_EXE, which has dedicated coverage). Scoped to the cheapest, highest-value gap
# per the backlog item's own suggested shape: valid-value paths for these two variables only,
# not the full 5x2 valid/invalid combinatorial matrix -- see CLAUDE.md's own backlog history
# for why that full matrix was deliberately deferred.
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane -and -not $Row.ContainsKey('lane')) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd   -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

# Same save/set/restore helper as selfapps_ux_hardening.ps1 -- see that file's own comment for
# why a hashtable-based helper (not a fixed var list) and why restoring via
# [Environment]::SetEnvironmentVariable($name, $null) needs no separate "was it null" branch.
function Invoke-WithEnvOverrides {
    param(
        [Parameter(Mandatory)][hashtable]$Overrides,
        [Parameter(Mandatory)][scriptblock]$Body
    )
    $saved = @{}
    foreach ($name in $Overrides.Keys) {
        $saved[$name] = [Environment]::GetEnvironmentVariable($name)
        [Environment]::SetEnvironmentVariable($name, [string]$Overrides[$name])
    }
    try {
        & $Body
    } finally {
        foreach ($name in $saved.Keys) {
            [Environment]::SetEnvironmentVariable($name, $saved[$name])
        }
    }
}

# README REQ-009.27 and REQ-009.28: what a PVW_PYTHON_EXE run has to show. The judges take plain values and
# tests/test_item137_rows.py runs them through pwsh on runs that must fail for each comparison.
function Get-PyExeValidProblems {
    param([int]$ExitCode, [string]$LogText, [string]$OverridePy, [string]$RunText, [bool]$DepInOverride, [bool]$DepInOwnEnv)
    if ($ExitCode -ne 0) { "the bootstrapper exited with $ExitCode" }
    if (-not $LogText.Contains('[INFO] Python host: using super-user override PVW_PYTHON_EXE.')) { 'the console does not say the override is used' }
    if (-not $LogText.Contains("Interpreter: $OverridePy")) { "the interpreter line does not name $OverridePy" }
    if (-not $LogText.Contains('[INFO] PyInstaller produced dist\')) { 'no EXE was built' }
    if (-not $LogText.Contains('[INFO] EXE smokerun: exited 0 (ok)')) { 'the check run of the EXE did not pass' }
    if (-not $RunText.Contains('stage2-override-ok from-override-only-module')) { 'the program did not run with the module that only the override interpreter has' }
    if (-not $DepInOverride) { 'the requirement was not installed with the override interpreter' }
    if ($DepInOwnEnv) { 'the requirement was installed in the environment of the provider' }
}

function Get-PyExeInvalidProblems {
    param([string]$LogText, [int]$ExeCount, [string]$State)
    if (-not $LogText.Contains('[INFO] Python host: using super-user override PVW_PYTHON_EXE.')) { 'the console does not say the override is used' }
    if (-not $LogText.Contains('[WARN] Interpreter smoke test failed (continuing).')) { 'the interpreter test did not fail' }
    if (-not $LogText.Contains('No Python interpreter is available')) { 'the console does not say no interpreter can be used' }
    if ($ExeCount -ne 0) { "an EXE was built ($ExeCount in dist)" }
    if ($State -ne 'error') { "the run did not end in state error (state '$State')" }
}

# Non-Windows skip
if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    $platform = [System.Environment]::OSVersion.Platform.ToString()
    $skipDetails = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    foreach ($id in @('self.pvw.python_exe.valid', 'self.pvw.workspace.valid', 'self.pvw.python_exe.invalid', 'self.pvw.workspace.invalid')) {
        Write-NdjsonRow ([ordered]@{
            id      = $id
            pass    = $true
            desc    = 'PVW override test (skipped on non-Windows host)'
            details = $skipDetails
        })
    }
    return
}

# ===== PVW_PYTHON_EXE: valid-value override actually wins over provider-selected interpreter =====
# PVW_PYTHON_EXE's documented purpose (run_setup.bat's own top-of-file RECOVERY comment): when
# auto-detection breaks on a future Python version, a user installs a known-good interpreter and
# points the bootstrapper at it directly, bypassing provider acquisition/selection entirely for
# HP_PY specifically. run_setup.bat overrides HP_PY with it at :after_env_mode_selection --
# AFTER normal provider selection (uv/conda/etc.) has already run and set its own HP_PY -- so the
# only way to prove this override genuinely takes effect is to point it at a DIFFERENT, already-
# working interpreter than whatever this run's own provider selection would have chosen, and
# confirm the pipeline (dependency install, entry smoke) succeeds using THAT borrowed interpreter.
#
# Two-stage design: stage 1 does an ordinary uv bootstrap of a throwaway stub app purely to
# materialize a real, working python.exe on disk (with pip already usable in it). Stage 2 is a
# GENUINELY FRESH scratch directory (never bootstrapped before, so :try_fast_exe's EXE-cache
# fast path -- which runs before :after_env_mode_selection is ever reached -- cannot short-circuit
# past the override) running a DIFFERENT stub app, with PVW_PYTHON_EXE pointed at stage 1's
# interpreter. Skipped in conda-full lane: PVW_PYTHON_EXE overrides HP_PY regardless of provider,
# but stage 1 needs a fast, low-cost way to materialize a real interpreter, and conda-full forces
# every stage through the (slow) real Miniconda path -- not worth the extra CI minutes for a
# scenario this test can already prove cleanly via uv.
$pyExePass = $true
if ($env:HP_FORCE_CONDA_ONLY -eq '1') {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.python_exe.valid'
        pass    = $true
        desc    = 'PVW_PYTHON_EXE super-user override: a valid interpreter path wins over provider selection'
        details = [ordered]@{ skip = $true; reason = 'conda-full-lane-not-worth-the-extra-minutes' }
    })
} else {
    $stage1Dir = Join-Path $here '~selftest_pvw_pyexe_stage1'
    if (Test-Path $stage1Dir) { Remove-Item -Recurse -Force $stage1Dir }
    New-Item -ItemType Directory -Force -Path $stage1Dir | Out-Null
    Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $stage1Dir -Force
    Set-Content -LiteralPath (Join-Path $stage1Dir 'stage1_app.py') -Value 'print("stage1-materialize-ok")' -Encoding Ascii

    $stage1Exit = Invoke-WithEnvOverrides -Overrides @{ HP_CI_LANE = 'test'; HP_SKIP_PIPREQS = '1' } -Body {
        Push-Location -LiteralPath $stage1Dir
        try {
            cmd /c "run_setup.bat > ~stage1_bootstrap.log 2>&1"
            $LASTEXITCODE
        } finally {
            Pop-Location
        }
    }
    $stage1Py = Join-Path $stage1Dir '.uv_env\Scripts\python.exe'

    if ($stage1Exit -ne 0 -or -not (Test-Path -LiteralPath $stage1Py)) {
        # Stage 1 itself failed to produce a real interpreter -- cannot proceed to stage 2's
        # actual assertion. Report as a genuine failure (not a skip): this is test-infra
        # breakage, not a runner limitation like the former self.warn.longpath's skip case (removed, see selfapps_longpath_near.ps1).
        Write-NdjsonRow ([ordered]@{
            id      = 'self.pvw.python_exe.valid'
            pass    = $false
            desc    = 'PVW_PYTHON_EXE super-user override: a valid interpreter path wins over provider selection'
            details = [ordered]@{ stage1Exit = $stage1Exit; stage1PyExists = (Test-Path -LiteralPath $stage1Py) }
        })
    } else {
        $stage2Dir = Join-Path $here '~selftest_pvw_pyexe_stage2'
        if (Test-Path $stage2Dir) { Remove-Item -Recurse -Force $stage2Dir }
        New-Item -ItemType Directory -Force -Path $stage2Dir | Out-Null
        Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $stage2Dir -Force
        # derived requirement: REQ-009.27 also covers the EXE build. pvw_override_marker is a bare file in the override
        # interpreter's site-packages and nowhere else (not on PyPI), so the EXE can print its text only when that
        # interpreter built it. Discovery is skipped below so no step asks an index for the name.
        Set-Content -LiteralPath (Join-Path $stage1Dir '.uv_env\Lib\site-packages\pvw_override_marker.py') -Value 'TEXT = "from-override-only-module"' -Encoding Ascii
        Set-Content -LiteralPath (Join-Path $stage2Dir 'stage2_app.py') -Value @('import pvw_override_marker', 'print("stage2-override-ok " + pvw_override_marker.TEXT)') -Encoding Ascii
        # Stage 1 has no requirements.txt, so six is in neither environment before stage 2 installs it.
        Set-Content -LiteralPath (Join-Path $stage2Dir 'requirements.txt') -Value 'six' -Encoding Ascii
        $depBefore = Test-Path -LiteralPath (Join-Path $stage1Dir '.uv_env\Lib\site-packages\six.py')

        $stage2Exit = Invoke-WithEnvOverrides -Overrides @{
            HP_CI_LANE                  = 'test'
            HP_SKIP_PIPREQS             = '1'
            HP_SKIP_AUTOPEP_DISCOVERY   = '1'
            PVW_PYTHON_EXE              = $stage1Py
        } -Body {
            Push-Location -LiteralPath $stage2Dir
            try {
                cmd /c "run_setup.bat > ~stage2_bootstrap.log 2>&1"
                $LASTEXITCODE
            } finally {
                Pop-Location
            }
        }

        $stage2LogPath = Join-Path $stage2Dir '~stage2_bootstrap.log'
        $stage2LogText = ''
        if (Test-Path -LiteralPath $stage2LogPath) {
            $stage2LogText = Get-Content -LiteralPath $stage2LogPath -Raw -Encoding Ascii
        }
        $stage2RunOut = Join-Path $stage2Dir '~run.out.txt'
        $stage2RunText = ''
        if (Test-Path -LiteralPath $stage2RunOut) {
            $stage2RunText = Get-Content -LiteralPath $stage2RunOut -Raw -Encoding Ascii
        }
        $depInOverride = (-not $depBefore) -and (Test-Path -LiteralPath (Join-Path $stage1Dir '.uv_env\Lib\site-packages\six.py'))
        $depInOwnEnv = Test-Path -LiteralPath (Join-Path $stage2Dir '.uv_env\Lib\site-packages\six.py')
        $pyExeProblems = @(Get-PyExeValidProblems -ExitCode $stage2Exit -LogText $stage2LogText -OverridePy $stage1Py -RunText $stage2RunText -DepInOverride $depInOverride -DepInOwnEnv $depInOwnEnv)
        $pyExePass = ($pyExeProblems.Count -eq 0)
        Write-NdjsonRow ([ordered]@{
            id      = 'self.pvw.python_exe.valid'
            req     = 'REQ-009.27'
            pass    = $pyExePass
            desc    = 'PVW_PYTHON_EXE super-user override: a valid interpreter path wins over provider selection'
            details = [ordered]@{
                stage1Py      = $stage1Py
                stage2Exit    = $stage2Exit
                depBefore     = $depBefore
                depInOverride = $depInOverride
                depInOwnEnv   = $depInOwnEnv
                problems      = $pyExeProblems
            }
        })
    }
}

# ===== PVW_WORKSPACE: valid-value override relocates the uv venv =====
# PVW_WORKSPACE only takes effect inside the uv venv-creation block (run_setup.bat,
# `if defined PVW_WORKSPACE set "HP_UV_ENV_PATH=%PVW_WORKSPACE%"`, gated behind
# `if not defined HP_UV_EXE goto :try_conda_create` above it) -- so this scenario forces uv mode
# implicitly by running in a fresh directory with no HP_TEST_FORCE_UV_FAIL. Confirms the venv is
# actually created at the CUSTOM path (not the default `.uv_env`) and the app still
# builds/installs/runs successfully from there. Skipped in conda-full lane (uv is never the
# provider there, so PVW_WORKSPACE's own effect is unreachable -- same reasoning this repo
# already uses for the other uv-only PVW/embed scenarios in selfapps_ux_hardening.ps1).
$workspacePass = $true
if ($env:HP_FORCE_CONDA_ONLY -eq '1') {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.workspace.valid'
        pass    = $true
        desc    = 'PVW_WORKSPACE super-user override: relocates the uv venv to a custom path'
        details = [ordered]@{ skip = $true; reason = 'uv-not-the-provider-in-conda-full' }
    })
} else {
    $wsAppDir = Join-Path $here '~selftest_pvw_workspace'
    if (Test-Path $wsAppDir) { Remove-Item -Recurse -Force $wsAppDir }
    New-Item -ItemType Directory -Force -Path $wsAppDir | Out-Null
    Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $wsAppDir -Force
    Set-Content -LiteralPath (Join-Path $wsAppDir 'ws_app.py') -Value 'print("workspace-relocate-ok")' -Encoding Ascii

    $customWorkspace = Join-Path $here '~selftest_pvw_workspace_env'
    if (Test-Path $customWorkspace) { Remove-Item -Recurse -Force $customWorkspace }

    $wsExit = Invoke-WithEnvOverrides -Overrides @{
        HP_CI_LANE      = 'test'
        HP_SKIP_PIPREQS = '1'
        PVW_WORKSPACE   = $customWorkspace
    } -Body {
        Push-Location -LiteralPath $wsAppDir
        try {
            cmd /c "run_setup.bat > ~ws_bootstrap.log 2>&1"
            $LASTEXITCODE
        } finally {
            Pop-Location
        }
    }

    $wsLogPath = Join-Path $wsAppDir '~ws_bootstrap.log'
    $wsLogText = ''
    if (Test-Path -LiteralPath $wsLogPath) {
        $wsLogText = Get-Content -LiteralPath $wsLogPath -Raw -Encoding Ascii
    }
    $wsRunOut = Join-Path $wsAppDir '~run.out.txt'
    $wsRunText = ''
    if (Test-Path -LiteralPath $wsRunOut) {
        $wsRunText = Get-Content -LiteralPath $wsRunOut -Raw -Encoding Ascii
    }
    # derived requirement (CLAUDE.md Item 42, lever 1): [DEBUG]-tagged lines are suppressed from
    # the live console by default, so ~ws_bootstrap.log (a redirected capture of that same console
    # stream) no longer carries this line -- read the always-complete ~setup.log instead, which
    # :log writes unconditionally regardless of console tiering.
    $wsSetupLogPath = Join-Path $wsAppDir '~setup.log'
    $wsSetupLogText = ''
    if (Test-Path -LiteralPath $wsSetupLogPath) {
        $wsSetupLogText = Get-Content -LiteralPath $wsSetupLogPath -Raw -Encoding Ascii
    }
    $wsDebugLogFound = ($wsSetupLogText -match [regex]::Escape('[DEBUG] Using super-user override for PVW_WORKSPACE:'))
    $customPyExists = Test-Path -LiteralPath (Join-Path $customWorkspace 'Scripts\python.exe')
    $defaultEnvAbsent = -not (Test-Path -LiteralPath (Join-Path $wsAppDir '.uv_env\Scripts\python.exe'))
    $wsAppRan = ($wsRunText -match [regex]::Escape('workspace-relocate-ok'))
    $workspacePass = ($wsExit -eq 0) -and $wsDebugLogFound -and $customPyExists -and $defaultEnvAbsent -and $wsAppRan
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.workspace.valid'
        req     = 'REQ-009.29'
        pass    = $workspacePass
        desc    = 'PVW_WORKSPACE super-user override: relocates the uv venv to a custom path'
        details = [ordered]@{
            customWorkspace   = $customWorkspace
            wsExit            = $wsExit
            debugLogFound     = $wsDebugLogFound
            customPyExists    = $customPyExists
            defaultEnvAbsent  = $defaultEnvAbsent
            appRan            = $wsAppRan
        }
    })
}

# ===== PVW_PYTHON_EXE: invalid-value path is absorbed gracefully, not an uncontrolled crash =====
# A nonexistent PVW_PYTHON_EXE path is never validated before HP_PY is overridden with it
# (`:after_env_mode_selection`) -- the very next real use is the pre-existing interpreter smoke
# test a few lines later (`"%HP_PY%" -c "print('py_ok')" ... || (call :log "[WARN] Interpreter
# smoke test failed (continuing)." & set "HP_NO_INTERPRETER=1")`), which already exists
# specifically to absorb exactly this class of broken-HP_PY failure gracefully (cmd.exe's own
# "is not recognized" error on a nonexistent .exe trips the `||` fallback). This asserts that
# absorption actually happens for the PVW_PYTHON_EXE case specifically -- confirms the WARN
# fires and the bootstrap completes (bounded, not hung), rather than a raw, unhandled batch error.
$pyExeInvalidPass = $true
if ($env:HP_FORCE_CONDA_ONLY -eq '1') {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.python_exe.invalid'
        pass    = $true
        desc    = 'PVW_PYTHON_EXE super-user override: an invalid interpreter path is absorbed gracefully, not an uncontrolled crash'
        details = [ordered]@{ skip = $true; reason = 'conda-full-lane-not-worth-the-extra-minutes' }
    })
} else {
    $pyInvalidDir = Join-Path $here '~selftest_pvw_pyexe_invalid'
    if (Test-Path $pyInvalidDir) { Remove-Item -Recurse -Force $pyInvalidDir }
    New-Item -ItemType Directory -Force -Path $pyInvalidDir | Out-Null
    Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $pyInvalidDir -Force
    Set-Content -LiteralPath (Join-Path $pyInvalidDir 'pyinvalid_app.py') -Value 'print("pyinvalid-app-ok")' -Encoding Ascii
    $bogusPy = Join-Path $pyInvalidDir 'this_python_exe_does_not_exist.exe'

    $pyInvalidExit = Invoke-WithEnvOverrides -Overrides @{
        HP_CI_LANE      = 'test'
        HP_SKIP_PIPREQS = '1'
        PVW_PYTHON_EXE  = $bogusPy
    } -Body {
        Push-Location -LiteralPath $pyInvalidDir
        try {
            cmd /c "run_setup.bat > ~pyinvalid_bootstrap.log 2>&1"
            $LASTEXITCODE
        } finally {
            Pop-Location
        }
    }

    $pyInvalidLogPath = Join-Path $pyInvalidDir '~pyinvalid_bootstrap.log'
    $pyInvalidLogText = ''
    if (Test-Path -LiteralPath $pyInvalidLogPath) {
        $pyInvalidLogText = Get-Content -LiteralPath $pyInvalidLogPath -Raw -Encoding Ascii
    }
    $pyInvalidExeCount = @(Get-ChildItem -Path (Join-Path $pyInvalidDir 'dist\*.exe') -ErrorAction SilentlyContinue).Count
    $pyInvalidState = ''
    $pyInvalidStatus = Join-Path $pyInvalidDir '~bootstrap.status.json'
    if (Test-Path -LiteralPath $pyInvalidStatus) {
        $pyInvalidState = [string](Get-Content -LiteralPath $pyInvalidStatus -Raw -Encoding Ascii | ConvertFrom-Json).state
    }
    $pyInvalidProblems = @(Get-PyExeInvalidProblems -LogText $pyInvalidLogText -ExeCount $pyInvalidExeCount -State $pyInvalidState)
    $pyExeInvalidPass = ($pyInvalidProblems.Count -eq 0)
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.python_exe.invalid'
        req     = 'REQ-009.28'
        pass    = $pyExeInvalidPass
        desc    = 'PVW_PYTHON_EXE super-user override: a path that does not run ends in a named error and no EXE'
        details = [ordered]@{
            bogusPy       = $bogusPy
            pyInvalidExit = $pyInvalidExit
            state         = $pyInvalidState
            exeCount      = $pyInvalidExeCount
            problems      = $pyInvalidProblems
        }
    })
}

# ===== PVW_WORKSPACE: invalid-value path (occupied by a file) cascades to conda, not a crash =====
# A PVW_WORKSPACE path that already exists as a FILE (not a directory) makes `uv venv --seed ...
# <path>` fail outright -- `if errorlevel 1 goto :uv_venv_fail` / `if not exist
# "%HP_UV_ENV_PATH%\Scripts\python.exe" goto :uv_venv_fail` (run_setup.bat) both cascade cleanly
# to the SAME already-established, already-tested `:uv_venv_fail` -> `:try_conda_create` fallback
# every other uv-venv-creation failure in this file already goes through -- confirms this
# specific trigger (an occupied PVW_WORKSPACE path) reaches that same fallback rather than a raw,
# unhandled failure. Deliberately does NOT require conda create to actually SUCCEED (a real
# Miniconda download in this lane is a real, accepted cost already established by this repo's own
# self.conda.bothfail scenario) -- only that the cascade is reached and the bootstrap terminates
# with a real signal either way, not hung or silently swallowed.
$workspaceInvalidPass = $true
if ($env:HP_FORCE_CONDA_ONLY -eq '1') {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.workspace.invalid'
        pass    = $true
        desc    = 'PVW_WORKSPACE super-user override: a path occupied by a file cascades to the conda fallback, not a crash'
        details = [ordered]@{ skip = $true; reason = 'uv-not-the-provider-in-conda-full' }
    })
} else {
    $wsInvalidAppDir = Join-Path $here '~selftest_pvw_workspace_invalid'
    if (Test-Path $wsInvalidAppDir) { Remove-Item -Recurse -Force $wsInvalidAppDir }
    New-Item -ItemType Directory -Force -Path $wsInvalidAppDir | Out-Null
    Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $wsInvalidAppDir -Force
    Set-Content -LiteralPath (Join-Path $wsInvalidAppDir 'wsinvalid_app.py') -Value 'print("wsinvalid-app-ok")' -Encoding Ascii

    $occupiedWorkspace = Join-Path $here '~selftest_pvw_workspace_occupied'
    if (Test-Path $occupiedWorkspace) { Remove-Item -Recurse -Force $occupiedWorkspace }
    # A plain file, not a directory -- uv cannot create a venv "inside" a file.
    Set-Content -LiteralPath $occupiedWorkspace -Value 'this is a file, not a directory' -Encoding Ascii
    # derived requirement (Item 141): the conda step after a failed uv venv installs Miniconda now, so this run gets a PUBLIC of
    # its own and leaves nothing in the runner's shared Public folder for a later scenario to find.
    $wsInvalidPublic = Join-Path ([System.IO.Path]::GetTempPath()) ('pvw_public_wsinv_' + ([guid]::NewGuid().ToString('N').Substring(0, 8)))
    New-Item -ItemType Directory -Force -Path $wsInvalidPublic | Out-Null

    $wsInvalidExit = Invoke-WithEnvOverrides -Overrides @{
        HP_CI_LANE      = 'test'
        HP_SKIP_PIPREQS = '1'
        PVW_WORKSPACE   = $occupiedWorkspace
        PUBLIC          = $wsInvalidPublic
    } -Body {
        Push-Location -LiteralPath $wsInvalidAppDir
        try {
            cmd /c "run_setup.bat > ~wsinvalid_bootstrap.log 2>&1"
            $LASTEXITCODE
        } finally {
            Pop-Location
        }
    }

    $wsInvalidLogPath = Join-Path $wsInvalidAppDir '~wsinvalid_bootstrap.log'
    $wsInvalidLogText = ''
    if (Test-Path -LiteralPath $wsInvalidLogPath) {
        $wsInvalidLogText = Get-Content -LiteralPath $wsInvalidLogPath -Raw -Encoding Ascii
    }
    # derived requirement (CLAUDE.md Item 42, lever 1): same reasoning as the valid-value scenario
    # above -- [DEBUG] is suppressed from the console capture by default, so read ~setup.log for it.
    $wsInvalidSetupLogPath = Join-Path $wsInvalidAppDir '~setup.log'
    $wsInvalidSetupLogText = ''
    if (Test-Path -LiteralPath $wsInvalidSetupLogPath) {
        $wsInvalidSetupLogText = Get-Content -LiteralPath $wsInvalidSetupLogPath -Raw -Encoding Ascii
    }
    $wsInvalidDebugLogFound = ($wsInvalidSetupLogText -match [regex]::Escape('[DEBUG] Using super-user override for PVW_WORKSPACE:'))
    $cascadeReached = ($wsInvalidLogText -match [regex]::Escape('falling back to conda create'))
    $wsInvalidCompletedGracefully = ($null -ne $wsInvalidExit) -and (Test-Path -LiteralPath $wsInvalidLogPath)
    $workspaceInvalidPass = $wsInvalidDebugLogFound -and $cascadeReached -and $wsInvalidCompletedGracefully
    Write-NdjsonRow ([ordered]@{
        id      = 'self.pvw.workspace.invalid'
        req     = 'REQ-009.30'
        pass    = $workspaceInvalidPass
        desc    = 'PVW_WORKSPACE super-user override: a path occupied by a file cascades to the conda fallback, not a crash'
        details = [ordered]@{
            occupiedWorkspace     = $occupiedWorkspace
            wsInvalidExit         = $wsInvalidExit
            debugLogFound         = $wsInvalidDebugLogFound
            cascadeReached        = $cascadeReached
            completedGracefully   = $wsInvalidCompletedGracefully
        }
    })
    # derived requirement: this run installed Miniconda into a PUBLIC folder of its own, which would otherwise stay on the runner.
    Remove-Item -LiteralPath $wsInvalidPublic -Recurse -Force -ErrorAction SilentlyContinue
}
