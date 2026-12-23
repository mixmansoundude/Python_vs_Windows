# ASCII only
# selfapps_interactive_stdin.ps1 - closes the remaining gap in
# docs/plan-cli-interactive-verification.md's live-echo redesign: requirement 1 (live tee) is
# shipped and unit-tested (tests/test_failfast_probe.py, tests/test_exe_smokerun.py) via direct
# pwsh subprocess calls, but nothing had exercised the FULL real-Windows nesting a double-clicked
# run_setup.bat actually uses (cmd.exe -> :run_exe_smokerun -> the emitted ~exe_smokerun.ps1
# helper -> the built EXE) with genuine interactive stdin flowing all the way through. This test
# builds a real PyInstaller EXE from a multi-round input()-driven stub app (the owner's actual
# target program shape: no launch args, ask setup questions, loop on stdin until a quit command)
# and pipes a scripted sequence of answers into cmd.exe's OWN stdin -- since nothing in this
# chain (:run_exe_smokerun, ~exe_smokerun.ps1, the frozen EXE's own Process launch) redirects
# stdin away, it should propagate unbroken from cmd.exe's inherited stdin down to the EXE's
# input() calls.
#
# This is provider-agnostic by construction: :run_exe_smokerun/~exe_smokerun.ps1 run identically
# regardless of which REQ-009 tier (uv/conda/embed/venv/system) built the environment -- once
# dist\<env>.exe exists, verification does not care how it got there. One passing run in one
# lane is therefore representative of the mechanism working across all lanes; a per-provider
# repeat of this exact test would not exercise any different code path. Placed in the uv lane
# (non-gating) matching this repo's established pattern for new/risky test additions -- promote
# once proven stable across several real runs (see CLAUDE.md's "CI lane gating maturity" note).
#
# Does NOT prove a live human's own typing timing (impossible to automate) -- it proves the
# PLUMBING (the full process-launch chain) does not silently drop or reorder stdin/stdout, which
# is the part that was genuinely unconfirmed. See docs/plan-cli-interactive-verification.md
# requirement 2 for what remains open after this.
#
# Item 136 follow-up (README REQ-018.43): a second scenario, self.interactive.stdin.depscan, runs the same program
# with the dependency scan ON (no HP_SKIP_PIPREQS), so pipreqs writes requirements.auto.txt, it is copied to
# requirements.txt and the two are compared. The real-world guessing game (#566) got no answers on that path; a
# probe on windows-latest found that fc.exe, which compares the two files, reads the shared stdin to its end.
#
# Lane: uv only, non-gating.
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

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.interactive.stdin.roundtrip'
        req     = 'REQ-018'
        pass    = $true
        desc    = 'Interactive stdin round-trip test skipped on non-Windows host'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.interactive.stdin.roundtrip'
        req     = 'REQ-018'
        pass    = $false
        desc    = 'Interactive stdin round-trip test: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    exit 1
}

# One full scenario in its own scratch folder: build the EXE from the input()-driven stub and pipe the
# scripted answers into cmd.exe's stdin. Returns the facts the row reports. $ExtraEnv is applied for the
# bootstrap run only and restored afterwards.
function Invoke-StdinRoundtrip {
    param([string]$DirName, [hashtable]$ExtraEnv = @{}, [switch]$WithDepScan)
    $wd = Join-Path $here $DirName
    if (Test-Path $wd) { Remove-Item -Recurse -Force $wd }
    New-Item -ItemType Directory -Force -Path $wd | Out-Null
    Copy-Item -Path $batchPath -Destination $wd -Force

    # The owner's actual target shape: no launch args, setup questions via input(), a loop that
    # exits on a quit command. Mirrors tests/test_failfast_probe.py's INTERACTIVE_SCRIPT so the
    # local unit test and this real-Windows test exercise the same conversation shape.
    Set-Content -Path (Join-Path $wd 'entry.py') -Value @'
name = input("Enter your name: ")
print("Hello, " + name + "!")
while True:
    cmd = input("Type ping or exit: ")
    if cmd == "exit":
        print("Goodbye!")
        break
    elif cmd == "ping":
        print("pong")
    else:
        print("unknown command: " + cmd)
'@ -Encoding ASCII

    $answersPath = Join-Path $wd '~answers.txt'
    # No trailing newline quirks: three lines, LF-terminated, matches Python's input() one
    # line-per-call contract.
    [System.IO.File]::WriteAllText($answersPath, "Alice`nping`nexit`n", [System.Text.Encoding]::ASCII)

    $savedEnv = @{}
    $envToSet = @{ HP_SKIP_PIPREQS = '1'; HP_CI_LANE = 'test' }
    # $null removes the variable for the run, so pipreqs and the steps after it run as they do for a user.
    if ($WithDepScan) { $envToSet['HP_SKIP_PIPREQS'] = $null }
    foreach ($k in $ExtraEnv.Keys) { $envToSet[$k] = $ExtraEnv[$k] }
    foreach ($k in $envToSet.Keys) {
        $savedEnv[$k] = [Environment]::GetEnvironmentVariable($k)
        [Environment]::SetEnvironmentVariable($k, $envToSet[$k])
    }

    $logName = '~interactive_bootstrap.log'
    Push-Location -LiteralPath $wd
    try {
        # Redirects cmd.exe's OWN stdin from the answers file. Nothing between here and the
        # built EXE's own input() calls (:run_exe_smokerun, ~exe_smokerun.ps1) redirects stdin
        # away, so this exercises the real inheritance chain, not a synthetic shortcut.
        cmd /c "call run_setup.bat < `"$answersPath`" > $logName 2>&1"
        $bootstrapExit = $LASTEXITCODE
    } finally {
        Pop-Location
        foreach ($k in $savedEnv.Keys) { [Environment]::SetEnvironmentVariable($k, $savedEnv[$k]) }
    }

    $logPath = Join-Path $wd $logName
    $logLines = if (Test-Path $logPath) { Get-Content -LiteralPath $logPath -Encoding ASCII } else { @() }
    $logText = $logLines -join "`n"

    $statusPath = Join-Path $wd '~bootstrap.status.json'
    $statusState = $null
    if (Test-Path $statusPath) {
        try { $statusState = (Get-Content -LiteralPath $statusPath -Raw | ConvertFrom-Json).state } catch { $statusState = $null }
    }
    $exeCandidates = @(Get-ChildItem -Path (Join-Path $wd 'dist') -Filter '*.exe' -ErrorAction SilentlyContinue)
    $capturedOutPath = Join-Path $wd '~run.out.txt'
    $capturedOut = if (Test-Path $capturedOutPath) { Get-Content -LiteralPath $capturedOutPath -Raw -Encoding ASCII } else { '' }

    # Ordering, not just presence -- proves each answer was consumed by the RIGHT prompt in the
    # RIGHT round, not just that all expected substrings happen to appear somewhere in the log.
    $iName = $logText.IndexOf('Enter your name:')
    $iHello = $logText.IndexOf('Hello, Alice!')
    $iPrompt2 = $logText.IndexOf('Type ping or exit:')
    $iPong = $logText.IndexOf('pong')
    $iBye = $logText.IndexOf('Goodbye!')
    $orderedCorrectly = ($iName -ge 0) -and ($iHello -gt $iName) -and ($iPrompt2 -gt $iHello) -and ($iPong -gt $iPrompt2) -and ($iBye -gt $iPong)

    $exeBuilt = $exeCandidates.Count -gt 0
    $capturedFileMatches = ($capturedOut -match [regex]::Escape('Hello, Alice!')) -and ($capturedOut -match [regex]::Escape('pong')) -and ($capturedOut -match [regex]::Escape('Goodbye!'))
    $bootstrapOk = ($bootstrapExit -eq 0) -and ($statusState -eq 'ok')
    # The scan scenario only counts when the scan and the comparison of its result really ran.
    $setupPath = Join-Path $wd '~setup.log'
    $setupText = if (Test-Path $setupPath) { Get-Content -LiteralPath $setupPath -Raw -Encoding ASCII } else { '' }
    $depScanRan = ($setupText -match 'pipreqs [0-9.]+ installed successfully') -and (Test-Path (Join-Path $wd 'requirements.auto.txt')) -and (Test-Path (Join-Path $wd 'requirements.txt')) -and (Test-Path (Join-Path $wd '~pipreqs.diff.txt'))
    $firstAnswerSeen = ''
    $mFirst = [regex]::Match($capturedOut, 'Hello, ([^!\r\n]*)!')
    if ($mFirst.Success) { $firstAnswerSeen = $mFirst.Groups[1].Value }
    $passCore = $orderedCorrectly -and $exeBuilt -and $capturedFileMatches -and $bootstrapOk
    if ($WithDepScan) { $passCore = $passCore -and $depScanRan }

    return [ordered]@{
        pass                = $passCore
        depScanRan          = $depScanRan
        firstAnswerSeen     = $firstAnswerSeen
        bootstrapExit       = $bootstrapExit
        statusState         = $statusState
        exeBuilt            = $exeBuilt
        orderedCorrectly    = $orderedCorrectly
        capturedFileMatches = $capturedFileMatches
        log                 = $logName
    }
}

$roundtripPass = $false
$details = [ordered]@{}
try {
    $first = Invoke-StdinRoundtrip -DirName '~selftest_interactive_stdin'
    $roundtripPass = [bool]$first.pass
    $details = [ordered]@{
        bootstrapExit       = $first.bootstrapExit
        statusState         = $first.statusState
        exeBuilt            = $first.exeBuilt
        orderedCorrectly    = $first.orderedCorrectly
        capturedFileMatches = $first.capturedFileMatches
        log                 = $first.log
    }
    if (-not $roundtripPass) {
        # Failure-only diagnosis: the same scenario with the bootstrapper's elevation test skipped
        # (HP_TEST_NOT_ELEVATED=1 never starts fsutil). Passing here with the first run failing
        # points at a helper process started at the top of the run that took the shared stdin.
        $second = Invoke-StdinRoundtrip -DirName '~selftest_interactive_stdin_ne' -ExtraEnv @{ HP_TEST_NOT_ELEVATED = '1' }
        $details['rerunWithoutElevationTestPass'] = [bool]$second.pass
        $details['rerunOrderedCorrectly'] = $second.orderedCorrectly
    }
} catch {
    $details = [ordered]@{ error = $_.Exception.Message }
}

$depscanPass = $false
$depscanDetails = [ordered]@{}
try {
    $scan = Invoke-StdinRoundtrip -DirName '~selftest_interactive_stdin_scan' -WithDepScan
    $depscanPass = [bool]$scan.pass
    $depscanDetails = [ordered]@{
        bootstrapExit       = $scan.bootstrapExit
        statusState         = $scan.statusState
        exeBuilt            = $scan.exeBuilt
        depScanRan          = $scan.depScanRan
        orderedCorrectly    = $scan.orderedCorrectly
        capturedFileMatches = $scan.capturedFileMatches
        firstAnswerSeen     = $scan.firstAnswerSeen
        log                 = $scan.log
    }
} catch {
    $depscanDetails = [ordered]@{ error = $_.Exception.Message }
}

Write-NdjsonRow ([ordered]@{
    id      = 'self.interactive.stdin.depscan'
    req     = 'REQ-018.43'
    pass    = $depscanPass
    desc    = 'README REQ-018.43: with the dependency scan on (pipreqs writes requirements.auto.txt and it is compared with requirements.txt), the built EXE still receives every piped answer in order'
    details = $depscanDetails
})

Write-NdjsonRow ([ordered]@{
    id      = 'self.interactive.stdin.roundtrip'
    req     = 'REQ-018'
    pass    = $roundtripPass
    desc    = 'A multi-round input()-driven program, built into a real EXE, receives piped stdin answers correctly through the full cmd.exe -> :run_exe_smokerun -> ~exe_smokerun.ps1 -> EXE chain, in order, and the bootstrap reports state=ok'
    details = $details
})

if (-not $roundtripPass -or -not $depscanPass) { exit 1 }
exit 0
