# ASCII only
# selfapps_preflight.ps1 - REQ-021: static syntax pre-flight.
# A user entry with a SyntaxError must be reported clearly and EARLY (attributed to the
# user's code) and stop the run gracefully BEFORE the doomed PyInstaller build -- not surface
# later as a confusing "[ERROR] PyInstaller execution failed". The check compiles the entry in memory
# with the interpreter's own parser, so it has zero false positives for the entry file.
#
# self.preflight.syntax      the report is shown, the run stops gracefully, the doomed build is never reached
# self.preflight.attribution README REQ-021.3: the report itself says the mistake is in the user's own program and
#                            not in installing dependencies or building the EXE (read from the same run's console)
# self.preflight.encoding    README REQ-021.7: an entry saved by Notepad in the ANSI code page (cp1252, no coding line) is
#                            reported as not saved as UTF-8, with how to resave it, and not as a syntax error (PR #566,
#                            real-world program notepad_ansi)
# self.preflight.syntax.pasted_pip, .pasted_path, .pasted_fixed
#                            README REQ-021.18 and .19: a pasted "!pip install" line and a pasted "C:\Users\..." string get a
#                            hint that names the line, says why it fails and prints the changed line; with only those two
#                            lines put in, the program runs and finds its package (real-world programs colab_pip_line and
#                            windows_path_escape, PR #612)
# self.preflight.syntax.hint_emit_fail the report stays whole, without a hint, when the hint helper cannot be written
#
# Lane: real and conda-full only.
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

# Non-Windows skip
if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    $platform = [System.Environment]::OSVersion.Platform.ToString()
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.syntax'
        req     = 'REQ-021.2'
        pass    = $true
        desc    = 'REQ-021 pre-flight: syntax error reported + graceful stop (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.attribution'
        req     = 'REQ-021.3'
        pass    = $true
        desc    = 'REQ-021 pre-flight: the report says the mistake is in the own program (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.encoding'
        req     = 'REQ-021.7'
        pass    = $true
        desc    = 'REQ-021 pre-flight: a file not saved as UTF-8 is reported as such (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    foreach ($skipId in @('self.preflight.package', 'self.preflight.package.launcher', 'self.preflight.package.starter',
                          'self.preflight.package.above', 'self.preflight.package.keep')) {
        Write-NdjsonRow ([ordered]@{
            id      = $skipId
            req     = 'REQ-021'
            pass    = $true
            desc    = 'Package folder screen (skipped on non-Windows)'
            details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
        })
    }
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.syntax.hint_emit_fail'
        req     = 'REQ-021.2'
        pass    = $true
        desc    = 'REQ-021 pre-flight: hint for a pasted line (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.syntax.pasted_pip'
        req     = 'REQ-021.18'
        pass    = $true
        desc    = 'REQ-021 pre-flight: hint for a pasted line (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.syntax.pasted_path'
        req     = 'REQ-021.19'
        pass    = $true
        desc    = 'REQ-021 pre-flight: hint for a pasted line (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.syntax.pasted_fixed'
        req     = 'REQ-021.18, REQ-021.19'
        pass    = $true
        desc    = 'REQ-021 pre-flight: hint for a pasted line (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.syntax'
        req     = 'REQ-021.2'
        pass    = $false
        desc    = 'REQ-021 pre-flight: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.preflight.attribution'
        req     = 'REQ-021.3'
        pass    = $false
        desc    = 'REQ-021 pre-flight: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    exit 1
}

$workDir = Join-Path $here '~selftest_preflight'
if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir }
New-Item -ItemType Directory -Force -Path $workDir | Out-Null
Copy-Item -Path $batchPath -Destination $workDir -Force

# derived requirement: entry.py has an unambiguous SyntaxError (unclosed paren). The check
# exits 1 with a SyntaxError on stderr; the pre-flight surfaces it and stops the run.
# HP_SKIP_PIPREQS=1 keeps pipreqs from any network lookup.
Set-Content -Path (Join-Path $workDir 'entry.py') -Value @'
print("this program has a syntax error"
x = 1
'@ -Encoding ASCII

$bootstrapLog = '~preflight_bootstrap.log'

$prev = if (Test-Path Env:HP_SKIP_PIPREQS) { $env:HP_SKIP_PIPREQS } else { $null }
$env:HP_SKIP_PIPREQS = '1'

Push-Location $workDir
try {
    cmd /c "call run_setup.bat > $bootstrapLog 2>&1"
    $runExit = $LASTEXITCODE
} finally {
    if ($null -eq $prev) {
        Remove-Item Env:HP_SKIP_PIPREQS -ErrorAction SilentlyContinue
    } else {
        $env:HP_SKIP_PIPREQS = $prev
    }
    Pop-Location
}

$logPath  = Join-Path $workDir $bootstrapLog
$setupLog = Join-Path $workDir '~setup.log'
$statusF  = Join-Path $workDir '~bootstrap.status.json'
$logLines = if (Test-Path $logPath)  { Get-Content -LiteralPath $logPath  -Encoding ASCII } else { @() }
$setupTxt = if (Test-Path $setupLog) { Get-Content -LiteralPath $setupLog -Raw -Encoding ASCII } else { '' }
$combined = ($logLines -join "`n") + "`n" + $setupTxt

# Assertions:
#  - REQ-021 error message present and mentions a syntax error
#  - the SyntaxError detail (the check's stderr) made it through
#  - bootstrap status state == error (graceful stop, not a crash)
#  - the run did NOT reach the doomed PyInstaller build (no "PyInstaller execution failed")
#  - no EXE was produced
$req021Fired   = $combined -match [regex]::Escape('REQ-021') -and ($combined -match 'syntax error')
$syntaxDetail  = $combined -match 'SyntaxError'
$state = ''
if (Test-Path $statusF) {
    try { $state = (Get-Content -LiteralPath $statusF -Raw -Encoding ASCII | ConvertFrom-Json).state } catch { $state = 'unparseable' }
}
$stateError    = ($state -eq 'error')
$noPyiCrash    = -not ($combined -match [regex]::Escape('PyInstaller execution failed'))
$noExe         = -not (Test-Path (Join-Path $workDir 'dist\~selftest_preflight.exe')) -and
                 -not (Test-Path (Join-Path $workDir 'dist'))

$pass = $req021Fired -and $syntaxDetail -and $stateError -and $noPyiCrash

Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.syntax'
    req     = 'REQ-021.1, REQ-021.2'
    pass    = $pass
    desc    = 'REQ-021 pre-flight: SyntaxError reported clearly and run stops gracefully before the build'
    details = [ordered]@{
        bootstrapExit = $runExit
        req021Fired   = $req021Fired
        syntaxDetail  = $syntaxDetail
        statusState   = $state
        noPyiCrash    = $noPyiCrash
        noExe         = $noExe
        log           = $bootstrapLog
    }
})

# REQ-021.3: between the report's heading and its closing line (the SyntaxError text from the check sits in between) the
# report says whose mistake it is. The block is taken from the console text the user sees; an empty block (heading or
# closing line missing) fails the row.
$attrBlock = ''
$attrFrom = $combined.IndexOf('Your Python program has a syntax error and cannot run.', [System.StringComparison]::Ordinal)
if ($attrFrom -ge 0) {
    $attrRest = $combined.Substring($attrFrom)
    $attrTo = $attrRest.IndexOf('Fix the syntax error shown above', [System.StringComparison]::Ordinal)
    if ($attrTo -ge 0) { $attrBlock = ($attrRest.Substring(0, $attrTo) -replace '\s+', ' ').Trim() }
}
# The positive claim is the exact phrase (a report that says the mistake is NOT in the own program must not pass), and
# the two things ruled out are read from the clause that follows a 'not' and stops at punctuation or at but, so,
# because, instead or rather: 'not a problem with installing dependencies, but building the EXE caused it' rules out the
# dependencies only (CodeRabbit, PR 517).
$attrOwn  = $attrBlock -match '(?i)\bmistake is in your own program\b'
$attrDeps = $false
$attrExe  = $false
foreach ($nm in [regex]::Matches($attrBlock, '(?i)\bnot\b((?:(?!\b(?:but|so|because|instead|rather)\b)[^.,;])*)')) {
    $clause = $nm.Groups[1].Value
    if ($clause -match '(?i)dependenc') { $attrDeps = $true }
    if ($clause -match '(?i)\bEXE\b') { $attrExe = $true }
}
$attrPass = ($attrBlock.Length -gt 0) -and $attrOwn -and $attrDeps -and $attrExe
$attrShown = $attrBlock
if ($attrShown.Length -gt 500) { $attrShown = $attrShown.Substring(0, 500) }
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.attribution'
    req     = 'REQ-021.3'
    pass    = $attrPass
    desc    = 'REQ-021 pre-flight: the report says the mistake is in the own program and not in installing dependencies or building the EXE'
    details = [ordered]@{
        blockFound   = ($attrBlock.Length -gt 0)
        namesOwnProgram = $attrOwn
        ruleOutDependencies = $attrDeps
        ruleOutExe   = $attrExe
        reportText   = $attrShown
    }
})


# README REQ-021.8 to REQ-021.14 (maintainer, 2026-12-26): an entry file with a module-level dot import belongs to a
# package (markitdown's __main__.py has `from .__about__ import __version__`). Run as a loose script, Python always stops
# it with "attempted relative import with no known parent package". Before anything is installed the bootstrapper shows
# why and the steps that start it from the folder above, asks A, S or N, and ends the run in this folder.
#
# self.preflight.package          an automated run: the screen with the exact starter lines, no wait, nothing written above,
#                                 nothing installed or built, the program not started, state error. The gate's two error
#                                 branches run too: a screen that fails still stops, a check that cannot run does not
# self.preflight.package.launcher the steps work as printed: run_setup.bat one folder up, with the printed lines saved as
#                                 run_mypkg.py, runs the package and ends ok, and the briefing says how to pass options,
#                                 also when the entry was given with its full path
# self.preflight.package.starter  answer S: only the starter file is written, with the printed lines; and an answer counts
#                                 only as a whole, so "Anything" is not A
# self.preflight.package.above    answer A, started by a full path from another folder, below a folder name with a space and
#                                 an ampersand: starter and copy are written, setup runs there with the same arguments, the
#                                 built EXE holds the package, and the package's own files are unchanged
# self.preflight.package.keep     another run_mypkg.py is already above: answer A replaces nothing and starts nothing
$pkgFiles = [ordered]@{
    '__init__.py'  = ''
    '__about__.py' = '__version__ = "4.5.6"'
    '__main__.py'  = @(
        'from .__about__ import __version__', '', '', 'def main():', '    print("PKG_LAUNCHER_OK " + __version__)', '', '',
        'if __name__ == "__main__":', '    main()') -join "`n"
}
function New-PkgFolder {
    param([string]$Root, [string]$Name, [System.Collections.IDictionary]$Files)
    if (Test-Path -LiteralPath $Root) { Remove-Item -LiteralPath $Root -Recurse -Force }
    $dir = Join-Path $Root $Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -Path $batchPath -Destination $dir -Force
    foreach ($f in $Files.Keys) { [System.IO.File]::WriteAllText((Join-Path $dir $f), $Files[$f] + "`n") }
    return $dir
}
function Get-PkgFilesText {
    param([string]$Dir, [System.Collections.IDictionary]$Files)
    return (@($Files.Keys | ForEach-Object { $_ + '=' + [System.IO.File]::ReadAllText((Join-Path $Dir $_)) }) -join '|')
}
function Invoke-PkgSetup {
    param([string]$Dir, [string]$LogName, [string]$EntryArg, [string]$Answer)
    $names = @('HP_SKIP_PIPREQS', 'HP_TEST_PACKAGE_ANSWER')
    $saved = @{}
    foreach ($n in $names) { $saved[$n] = [Environment]::GetEnvironmentVariable($n) }
    $env:HP_SKIP_PIPREQS = '1'
    if ($Answer) { $env:HP_TEST_PACKAGE_ANSWER = $Answer } else { Remove-Item Env:HP_TEST_PACKAGE_ANSWER -ErrorAction SilentlyContinue }
    Push-Location -LiteralPath $Dir
    try {
        if ($EntryArg) { cmd /c "call run_setup.bat $EntryArg > $LogName 2>&1" } else { cmd /c "call run_setup.bat > $LogName 2>&1" }
        return $LASTEXITCODE
    } finally {
        foreach ($n in $names) { [Environment]::SetEnvironmentVariable($n, $saved[$n]) }
        Pop-Location
    }
}
function Read-Text([string]$Path) { if (Test-Path -LiteralPath $Path) { Get-Content -LiteralPath $Path -Raw } else { '' } }
function Read-State([string]$Dir) {
    $f = Join-Path $Dir '~bootstrap.status.json'
    if (-not (Test-Path -LiteralPath $f)) { return '' }
    try { return [string](Get-Content -LiteralPath $f -Raw -Encoding ASCII | ConvertFrom-Json).state } catch { return 'unparseable' }
}
function Test-Has([string]$Text, [string]$What) { return $Text.IndexOf($What, [System.StringComparison]::Ordinal) -ge 0 }

# Runs a few lines cut out of run_setup.bat, once per value, and gives back what they print.
function Invoke-BatPiece {
    param([string]$Name, [string]$From, [string]$To, [string]$Head, [string]$Tail, [string]$Var, [string[]]$Values)
    $bat = [System.IO.File]::ReadAllText($batchPath) -replace "`r`n", "`n"
    $a = $bat.IndexOf("`n$From`n", [System.StringComparison]::Ordinal)
    $b = if ($a -ge 0) { $bat.IndexOf("`n$To`n", $a, [System.StringComparison]::Ordinal) } else { -1 }
    if ($b -lt 0) { return @('piece not found') }
    $file = Join-Path $here $Name
    [System.IO.File]::WriteAllText($file, (("@echo off`n" + $Head + $bat.Substring($a, $b - $a) + "`n" + $Tail) -replace "`n", "`r`n"))
    $old = [Environment]::GetEnvironmentVariable($Var)
    Push-Location -LiteralPath $pkgRoot
    try {
        return @($Values | ForEach-Object {
            [Environment]::SetEnvironmentVariable($Var, $_)
            (@(cmd /c "call `"$file`"" 2>&1) | ForEach-Object { [string]$_ }) -join ' '
        })
    } finally {
        [Environment]::SetEnvironmentVariable($Var, $old)
        Pop-Location
    }
}

$pkgStopped = "None of your program's packages were installed and no EXE was built."
$pkgHeading = "This program can't start from this folder."
$pkgRoot = Join-Path $here '~selftest_pkgentry'
$pkgDir = New-PkgFolder -Root $pkgRoot -Name 'mypkg' -Files $pkgFiles
$pkgBefore = Get-PkgFilesText $pkgDir $pkgFiles
$pkgExit = Invoke-PkgSetup -Dir $pkgDir -LogName '~pkg_bootstrap.log'
$pkgConsole = Read-Text (Join-Path $pkgDir '~pkg_bootstrap.log')
$pkgSetup = Read-Text (Join-Path $pkgDir '~setup.log')
$pkgLines = @($pkgConsole -split "`r?`n" | ForEach-Object { $_.Trim() })
$pkgL1 = [Array]::IndexOf($pkgLines, 'from mypkg.__main__ import main')
$pkgLauncherShown = ($pkgL1 -ge 0) -and ($pkgL1 + 1 -lt $pkgLines.Count) -and ($pkgLines[$pkgL1 + 1] -eq 'main()')
$pkgD = [ordered]@{
    bootstrapExit   = $pkgExit
    headingShown    = Test-Has $pkgConsole $pkgHeading
    importShown     = Test-Has $pkgConsole 'from .__about__ import __version__'
    launcherShown   = $pkgLauncherShown
    starterPath     = Test-Has $pkgConsole ((Join-Path $pkgRoot 'run_mypkg.py') + ',')
    commandShown    = Test-Has $pkgConsole 'run_setup.bat run_mypkg.py'
    choicesShown    = (Test-Has $pkgConsole '[A] Do steps 1, 2 and 3 for me.') -and (Test-Has $pkgConsole '[S] Do step 1 only.') -and (Test-Has $pkgConsole '[N] Do nothing.')
    inSetupLog      = Test-Has $pkgSetup 'from mypkg.__main__ import main'
    noQuestionAsked = Test-Has $pkgSetup 'Package folder: automated run, no question asked'
    saidStopped     = Test-Has $pkgSetup $pkgStopped
    state           = Read-State $pkgDir
    nothingAbove    = @(Get-ChildItem -LiteralPath $pkgRoot -Force).Count -eq 1
    noDependencyPhase = -not (Test-Has $pkgSetup 'pipreqs (direct) command')
    notBuiltOrRun   = -not (Test-Path (Join-Path $pkgDir 'dist')) -and -not (Test-Path (Join-Path $pkgDir '~run.out.txt'))
    filesUnchanged  = (Get-PkgFilesText $pkgDir $pkgFiles) -ceq $pkgBefore
}
# The whole gate, cut out and run with the real check, a screen helper that always fails, and then no check at all.
$pkgPy = @('python', 'python3') | ForEach-Object { Get-Command $_ -CommandType Application -ErrorAction SilentlyContinue } | Select-Object -First 1
$pkgHead = "set `"HP_PY=$($pkgPy.Source)`"`nset `"LOG=~pkggate_piece.log`"`ncall :package_gate`necho NEXT=[%HP_PKG_NEXT%]`nexit /b 0`n"
$pkgLogStub = "`n:log`necho %~1`nexit /b 0`n"
$pkgEmitStub = ":emit_from_base64`nif `"%~2`"==`"HP_PACKAGE_GATE`" echo raise SystemExit(3)> `"%~1`"& exit /b 0`n" +
    "copy /y `"$(Join-Path $repo 'tools\preflight_check.py')`" `"%~1`" >nul`nexit /b 0`n"
$pkgGate = @{ Name = '~pkggate_piece.cmd'; From = ':package_gate'; To = ':compute_collect_flags'; Head = $pkgHead; Var = 'HP_ENTRY'; Values = @('mypkg\__main__.py') }
$pkgNoScreen = Invoke-BatPiece @pkgGate -Tail ($pkgEmitStub + $pkgLogStub)
$pkgNoCheck = Invoke-BatPiece @pkgGate -Tail (":emit_from_base64`nexit /b 0`n" + $pkgLogStub)
$pkgD['screenFails'] = [string]$pkgNoScreen
$pkgD['checkFails'] = [string]$pkgNoCheck
$pkgErrPass = (Test-Has $pkgD.screenFails 'Start it from the folder ABOVE the package') -and (Test-Has $pkgD.screenFails $pkgStopped) -and
    (Test-Has $pkgD.screenFails 'NEXT=[stop]') -and (Test-Has $pkgD.checkFails 'continuing without it.') -and (Test-Has $pkgD.checkFails 'NEXT=[]')
$pkgPass = $pkgErrPass -and ($pkgExit -eq 1) -and $pkgD.headingShown -and $pkgD.importShown -and $pkgLauncherShown -and $pkgD.starterPath -and $pkgD.commandShown -and
    $pkgD.choicesShown -and $pkgD.inSetupLog -and $pkgD.noQuestionAsked -and $pkgD.saidStopped -and ($pkgD.state -eq 'error') -and
    $pkgD.nothingAbove -and $pkgD.noDependencyPhase -and $pkgD.notBuiltOrRun -and $pkgD.filesUnchanged
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package'
    req     = 'REQ-021.8, REQ-021.13, REQ-021.14'
    pass    = $pkgPass
    desc    = 'an entry that belongs to a package: the steps are shown before anything is installed, an automated run changes nothing and stops'
    details = $pkgD
})

# Follow the steps exactly as printed: run_setup.bat one folder up, the printed lines saved as run_mypkg.py.
$lnPass = $false
$lnD = [ordered]@{ launcherFromConsole = $pkgLauncherShown }
if ($pkgLauncherShown) {
    Copy-Item -Path $batchPath -Destination $pkgRoot -Force
    Set-Content -Path (Join-Path $pkgRoot 'run_mypkg.py') -Value @($pkgLines[$pkgL1], $pkgLines[$pkgL1 + 1]) -Encoding ASCII
    $lnD['bootstrapExit'] = Invoke-PkgSetup -Dir $pkgRoot -LogName '~pkg_launcher_bootstrap.log' -EntryArg 'run_mypkg.py'
    $lnConsole = Read-Text (Join-Path $pkgRoot '~pkg_launcher_bootstrap.log')
    $lnD['state'] = Read-State $pkgRoot
    $lnD['programRan'] = Test-Has ((Read-Text (Join-Path $pkgRoot '~run.out.txt')) + "`n" + $lnConsole) 'PKG_LAUNCHER_OK 4.5.6'
    $lnD['noPackageScreen'] = -not (Test-Has $lnConsole $pkgHeading)
    $lnD['helpNote'] = (Test-Has $lnConsole 'your program is a package') -and (Test-Has $lnConsole 'run_setup.bat "run_mypkg.py" --help')
    # The note alone, for the ways an entry can be named: its full path (a drag), another file, no folder next to it, and
    # a run_<name>.py that only sits beside a folder of data and does not import it.
    New-Item -ItemType Directory -Force -Path (Join-Path $pkgRoot 'data') | Out-Null
    Set-Content -Path (Join-Path $pkgRoot 'run_data.py') -Value 'print(1)' -Encoding ASCII
    $lnNotes = @(Invoke-BatPiece -Name '~pkghelp_piece.cmd' -From ':pfb_package_help' -To ':print_no_exe_briefing' `
        -Head "set `"HP_PY=$($pkgPy.Source)`"`n" -Tail '' `
        -Var 'HP_ENTRY' -Values @((Join-Path $pkgRoot 'run_mypkg.py'), (Join-Path $pkgRoot 'mypkg.py'), 'run_other.py', 'run_data.py'))
    $lnD['notesByEntry'] = (@($lnNotes | ForEach-Object { [string](Test-Has $_ 'run_setup.bat "run_mypkg.py" --help') }) -join ',')
    $lnPass = ($lnD['state'] -eq 'ok') -and $lnD['programRan'] -and $lnD['noPackageScreen'] -and $lnD['helpNote'] -and
        ($lnD['notesByEntry'] -eq 'True,False,False,False') -and ($lnNotes[1] -eq '') -and ($lnNotes[2] -eq '') -and ($lnNotes[3] -eq '')
}
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package.launcher'
    req     = 'REQ-021.8, REQ-016.20'
    pass    = $lnPass
    desc    = 'the printed steps, done by hand, run the package and the bootstrap ends ok with the note about options'
    details = $lnD
})

# Answer S.
$stRoot = Join-Path $here '~selftest_pkgstarter'
$stDir = New-PkgFolder -Root $stRoot -Name 'mypkg' -Files $pkgFiles
$stExit = Invoke-PkgSetup -Dir $stDir -LogName '~pkg_bootstrap.log' -Answer 'S'
$stConsole = Read-Text (Join-Path $stDir '~pkg_bootstrap.log')
$stNames = @(Get-ChildItem -LiteralPath $stRoot -Force | ForEach-Object { $_.Name } | Sort-Object)
$stText = Read-Text (Join-Path $stRoot 'run_mypkg.py')
$stD = [ordered]@{
    bootstrapExit = $stExit
    starterText   = $stText
    namesAbove    = ($stNames -join ', ')
    saidWhatIsLeft = Test-Has $stConsole 'Steps 2 and 3 above are yours to do.'
    saidStopped   = Test-Has $stConsole $pkgStopped
    state         = Read-State $stDir
    notBuilt      = -not (Test-Path (Join-Path $stDir 'dist'))
}
# The lines that read the answer, with an echo in place of what each answer does: once with A on offer, once without.
$stAnswers = @('A', 's', ' a ', 'N', 'Anything', 'Sure', 'A S', 'x&echo A', '')
foreach ($rc in @('0', '4')) {
    $stD["answers$rc"] = (Invoke-BatPiece -Name '~pkganswer_piece.cmd' -From ':pg_gate_resolve' -To ':pg_starter' -Head "set `"HP_PKG_RC=$rc`"" `
        -Tail ":pg_starter`necho S`nexit /b 0`n:pg_all`necho A`nexit /b 0`n:pg_stopped`necho N`n:log`nexit /b 0`n" -Var 'HP_PKG_RAW' -Values $stAnswers) -join ','
}
$stPass = ($stExit -eq 1) -and ($stText -ceq "from mypkg.__main__ import main`r`nmain()`r`n") -and ($stD.namesAbove -eq 'mypkg, run_mypkg.py') -and
    $stD.saidWhatIsLeft -and $stD.saidStopped -and ($stD.state -eq 'error') -and $stD.notBuilt -and
    ($stD.answers0 -eq 'A,S,A,N,N,N,N,N,N') -and ($stD.answers4 -eq 'N,S,N,N,N,N,N,N,N')
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package.starter'
    req     = 'REQ-021.9, REQ-021.11'
    pass    = $stPass
    desc    = 'answer S writes only the starter file, with the lines the screen shows, and the run stops'
    details = $stD
})

# Answer A. The entry has no main(), so its starter runs it with runpy and the EXE must still hold the package. The bootstrapper
# is started by its full path from this tests folder, the way a drag starts it, with two arguments for the program.
$abFiles = [ordered]@{
    '__init__.py' = ''
    'helpers.py'  = 'VALUE = 5'
    'cli.py'      = "import sys`nfrom . import helpers`nprint('PKG_ABOVE_OK', helpers.VALUE, '|'.join(sys.argv[1:]))"
}
$abOuter = Join-Path $here '~selftest_pkgabove'
if (Test-Path -LiteralPath $abOuter) { Remove-Item -LiteralPath $abOuter -Recurse -Force }
$abRoot = Join-Path $abOuter 'R&D files'
$abDir = New-PkgFolder -Root $abRoot -Name 'tool' -Files $abFiles
$abBefore = Get-PkgFilesText $abDir $abFiles
$abDriver = Join-Path $here '~pkgabove_launch.cmd'
Set-Content -LiteralPath $abDriver -Encoding ASCII -Value @('@echo off', 'set "HP_SKIP_PIPREQS=1"', 'set "HP_TEST_PACKAGE_ANSWER=A"',
    'cd /d "%~dp0"',
    'call "%~dp0~selftest_pkgabove\R&D files\tool\run_setup.bat" "%~dp0~selftest_pkgabove\R&D files\tool\cli.py" one "two words" > "%~dp0~pkgabove.log" 2>&1',
    'exit /b %ERRORLEVEL%')
cmd /c "call `"$abDriver`""
$abExit = $LASTEXITCODE
$abConsole = Read-Text (Join-Path $here '~pkgabove.log')
$abRunOut = Read-Text (Join-Path $abRoot '~run.out.txt')
$abExe = @(Get-ChildItem -LiteralPath (Join-Path $abRoot 'dist') -Filter '*.exe' -ErrorAction SilentlyContinue)
$abExeText = ''
if ($abExe.Count -eq 1) { $abExeText = (& $abExe[0].FullName 'direct' 2>&1 | Out-String) }
$abD = [ordered]@{
    bootstrapExit  = $abExit
    starterText    = Read-Text (Join-Path $abRoot 'run_tool.py')
    copyIdentical  = (Test-Path -LiteralPath (Join-Path $abRoot 'run_setup.bat')) -and
        ((Get-FileHash -LiteralPath (Join-Path $abRoot 'run_setup.bat')).Hash -eq (Get-FileHash -LiteralPath $batchPath).Hash)
    stateAbove     = Read-State $abRoot
    stateHere      = Read-State $abDir
    argumentsKept  = Test-Has ($abRunOut + "`n" + $abConsole) 'PKG_ABOVE_OK 5 one|two words'
    exeCount       = $abExe.Count
    exeRunsAlone   = Test-Has $abExeText 'PKG_ABOVE_OK 5 direct'
    helpNote       = Test-Has $abConsole 'run_setup.bat "run_tool.py" --help'
    notBuiltHere   = -not (Test-Path -LiteralPath (Join-Path $abDir 'dist'))
    filesUnchanged = (Get-PkgFilesText $abDir $abFiles) -ceq $abBefore
}
$abPass = ($abExit -eq 0) -and (Test-Has $abD.starterText 'runpy.run_module("tool.cli"') -and
    (Test-Has $abD.starterText 'as _pvw_main  # never called; puts the package in the EXE') -and $abD.copyIdentical -and ($abD.stateAbove -eq 'ok') -and
    ($abD.stateHere -eq 'error') -and $abD.argumentsKept -and ($abExe.Count -eq 1) -and $abD.exeRunsAlone -and $abD.helpNote -and $abD.notBuiltHere -and $abD.filesUnchanged
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package.above'
    req     = 'REQ-021.10, REQ-016.20'
    pass    = $abPass
    desc    = 'answer A writes the starter file and a copy of run_setup.bat in the folder above and runs setup there with the same arguments'
    details = $abD
})

# Another run_mypkg.py is already above: nothing there may be replaced, whatever the answer.
$kpRoot = Join-Path $here '~selftest_pkgkeep'
$kpDir = New-PkgFolder -Root $kpRoot -Name 'mypkg' -Files $pkgFiles
[System.IO.File]::WriteAllText((Join-Path $kpRoot 'run_mypkg.py'), "print('mine')`n")
$kpExit = Invoke-PkgSetup -Dir $kpDir -LogName '~pkg_bootstrap.log' -Answer 'A'
$kpConsole = Read-Text (Join-Path $kpDir '~pkg_bootstrap.log')
$kpNames = @(Get-ChildItem -LiteralPath $kpRoot -Force | ForEach-Object { $_.Name } | Sort-Object)
$kpD = [ordered]@{
    bootstrapExit = $kpExit
    kept          = (Read-Text (Join-Path $kpRoot 'run_mypkg.py')) -ceq "print('mine')`n"
    namesAbove    = ($kpNames -join ', ')
    saidWhy       = Test-Has $kpConsole 'A different file of that name is there'
    noChoiceA     = -not (Test-Has $kpConsole '[A] Do steps')
    state         = Read-State $kpDir
}
$kpPass = ($kpExit -eq 1) -and $kpD.kept -and ($kpD.namesAbove -eq 'mypkg, run_mypkg.py') -and $kpD.saidWhy -and $kpD.noChoiceA -and ($kpD.state -eq 'error')
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package.keep'
    req     = 'REQ-021.12'
    pass    = $kpPass
    desc    = 'a different run_mypkg.py in the folder above is never replaced: no question, the steps say why, the run stops'
    details = $kpD
})

# REQ-021.18 and .19: one program with both pasted lines, bootstrapped by default (no skip hook, so the claim
# that setup installs the package is tested too). Python stops at the pip line first. After each of the next two runs the
# line that the hint names is replaced by the line it prints, and nothing else is touched; the last run has to work.
$pasteDir = Join-Path $here '~selftest_pasted'
if (Test-Path $pasteDir) { Remove-Item -Recurse -Force $pasteDir }
New-Item -ItemType Directory -Force -Path $pasteDir | Out-Null
Copy-Item -Path $batchPath -Destination $pasteDir -Force
$pasteEntry = Join-Path $pasteDir 'scores.py'
Set-Content -Path $pasteEntry -Value @'
!pip install colorama
import os
import colorama

folder = "C:\Users\Public"
print("PASTE_OK", os.path.isdir(folder), colorama.__name__)
'@ -Encoding ASCII

function Invoke-PasteRun([string]$LogName) {
    Push-Location $pasteDir
    try { cmd /c "call run_setup.bat > $LogName 2>&1" | Out-Null } finally { Pop-Location }
    $console = Read-Text (Join-Path $pasteDir $LogName)
    $state = ''
    $statusFile = Join-Path $pasteDir '~bootstrap.status.json'
    if (Test-Path $statusFile) { try { $state = (Get-Content -LiteralPath $statusFile -Raw -Encoding ASCII | ConvertFrom-Json).state } catch { $state = 'unparseable' } }
    # The hint: from its first line to the closing line of the report. The one line in it without stars is program text.
    $block = [regex]::Match($console, '(?s)\*\*\* HINT: [^\r\n]*\bline (\d+)\b.*?(?=\*\*\* Fix the syntax error shown above)')
    $plain = @($block.Value -split "`r?`n" | Where-Object { $_.Trim() -and -not $_.StartsWith('***') })
    return @{
        console = $console; state = $state; hint = $block.Value
        line = if ($block.Success) { [int]$block.Groups[1].Value } else { 0 }
        newText = if ($plain.Count -eq 1) { $plain[0] } else { '' }
        inSetupLog = $block.Success -and (Read-Text (Join-Path $pasteDir '~setup.log')).Contains(($block.Value -split "`r?`n")[0])
        ownError = $console -match [regex]::Escape('Your Python program has a syntax error and cannot run.')
    }
}
function Set-PasteLine([hashtable]$Run) {
    $text = @(Get-Content -LiteralPath $pasteEntry -Encoding ASCII)
    $text[$Run.line - 1] = $Run.newText
    Set-Content -LiteralPath $pasteEntry -Value $text -Encoding ASCII
}

# First with a hint helper that cannot be written: the report must stay whole, without a hint.
$prevEmit = $env:HP_TEST_FORCE_EMIT_FAIL
$env:HP_TEST_FORCE_EMIT_FAIL = 'HP_SYNTAX_HINT'
try { $noHelper = Invoke-PasteRun '~paste0_bootstrap.log' } finally { $env:HP_TEST_FORCE_EMIT_FAIL = $prevEmit }
$emitFailed = $noHelper.console.Contains('HP_TEST_FORCE_EMIT_FAIL=HP_SYNTAX_HINT: simulating')
$emitSaysFix = $noHelper.console.Contains('Fix the syntax error shown above, then run this batch again.')
$emitNoHint = -not $noHelper.console.Contains('*** HINT: ')
$emitPass = $emitFailed -and $emitSaysFix -and $emitNoHint -and $noHelper.ownError -and ($noHelper.state -eq 'error')
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.syntax.hint_emit_fail'
    req     = 'REQ-021.2'
    pass    = [bool]$emitPass
    desc    = 'REQ-021 pre-flight: the syntax error report stays whole when the hint helper cannot be written'
    details = [ordered]@{
        state = $noHelper.state; syntaxErrorReported = $noHelper.ownError; emitFailed = $emitFailed; saysFix = $emitSaysFix; noHint = $emitNoHint
    }
})

$pip = Invoke-PasteRun '~paste1_bootstrap.log'
$pipSaysNotNeeded = $pip.hint -match [regex]::Escape('run_setup.bat installs the packages')
$pipPass = $pip.ownError -and ($pip.state -eq 'error') -and ($pip.line -eq 1) -and $pipSaysNotNeeded -and
           ($pip.newText -ceq '# !pip install colorama') -and $pip.inSetupLog
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.syntax.pasted_pip'
    req     = 'REQ-021.18'
    pass    = [bool]$pipPass
    desc    = 'REQ-021 pre-flight: a pasted !pip install line gets a hint with the line number, the reason and the changed line'
    details = [ordered]@{
        state = $pip.state; syntaxErrorReported = $pip.ownError; line = $pip.line; saysNotNeeded = $pipSaysNotNeeded
        newText = $pip.newText; inSetupLog = $pip.inSetupLog; hint = $pip.hint
    }
})

if ($pipPass) { Set-PasteLine $pip } else { (Get-Content -LiteralPath $pasteEntry) | Select-Object -Skip 1 | Set-Content -LiteralPath $pasteEntry -Encoding ASCII }
$path = Invoke-PasteRun '~paste2_bootstrap.log'
$pathWant = if ($pipPass) { 5 } else { 4 }
$pathSaysWhy = $path.hint -match [regex]::Escape('as the start of a special character')
$pathPass = $path.ownError -and ($path.state -eq 'error') -and ($path.line -eq $pathWant) -and $pathSaysWhy -and
            ($path.newText -ceq 'folder = r"C:\Users\Public"') -and $path.inSetupLog
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.syntax.pasted_path'
    req     = 'REQ-021.19'
    pass    = [bool]$pathPass
    desc    = 'REQ-021 pre-flight: a pasted C:\Users path in plain quotes gets a hint with the line number, the reason and the changed line'
    details = [ordered]@{
        state = $path.state; syntaxErrorReported = $path.ownError; line = $path.line; wantLine = $pathWant; saysWhy = $pathSaysWhy
        newText = $path.newText; inSetupLog = $path.inSetupLog; hint = $path.hint
    }
})

$fixPass = $false
$fixDetails = [ordered]@{ adviceFollowed = [bool]($pipPass -and $pathPass) }
if ($pipPass -and $pathPass) {
    Set-PasteLine $path
    $fix = Invoke-PasteRun '~paste3_bootstrap.log'
    $fixRan = ($fix.console + "`n" + (Read-Text (Join-Path $pasteDir '~run.out.txt'))) -match [regex]::Escape('PASTE_OK True colorama')
    $fixPass = ($fix.state -eq 'ok') -and $fixRan -and -not $fix.ownError -and -not $fix.hint
    $fixDetails['state'] = $fix.state
    $fixDetails['programRan'] = $fixRan
    $fixDetails['noHint'] = -not $fix.hint
}
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.syntax.pasted_fixed'
    req     = 'REQ-021.18, REQ-021.19'
    pass    = [bool]$fixPass
    desc    = 'REQ-021 pre-flight: with the two lines the hints print, the program runs and has the package of the pip line'
    details = $fixDetails
})

# REQ-021.7: the real-world program notepad_ansi (PR #566) is classroom code saved by Notepad in the ANSI code page:
# cp1252 bytes (e acute is 0xE9), no coding line. Python reads a .py file as UTF-8, so it cannot run as saved. The
# report must say the file is not saved as UTF-8 and how to resave it, name the line, stop the run before the build,
# and must not call it a syntax error (the old report did, quoting "'utf-8' codec can't decode byte 0xe9").
$encDir = Join-Path $here '~selftest_preflight_enc'
if (Test-Path $encDir) { Remove-Item -Recurse -Force $encDir }
New-Item -ItemType Directory -Force -Path $encDir | Out-Null
Copy-Item -Path $batchPath -Destination $encDir -Force
$encBytes = [byte[]](@(0x23,0x20,0x6E,0x6F,0x74,0x65,0x73,0x0D,0x0A) +
    [System.Text.Encoding]::ASCII.GetBytes('print("Moyenne g') + @(0xE9) + [System.Text.Encoding]::ASCII.GetBytes('n') + @(0xE9) +
    [System.Text.Encoding]::ASCII.GetBytes('rale :", 13.5)') + @(0x0D,0x0A))
[System.IO.File]::WriteAllBytes((Join-Path $encDir 'moyenne.py'), $encBytes)
$encExit = Invoke-PkgSetup -Dir $encDir -LogName '~enc_bootstrap.log'
$encConsole = Read-Text (Join-Path $encDir '~enc_bootstrap.log')
$encSetup = Read-Text (Join-Path $encDir '~setup.log')
$encState = ''
$encStatusF = Join-Path $encDir '~bootstrap.status.json'
if (Test-Path $encStatusF) { try { $encState = (Get-Content -LiteralPath $encStatusF -Raw -Encoding ASCII | ConvertFrom-Json).state } catch { $encState = 'unparseable' } }
$encSaysUtf8 = $encConsole -match [regex]::Escape('not saved as UTF-8')
$encHowTo = $encConsole -match [regex]::Escape('Save As')
$encLine = $encConsole -match '(?i)\bline 2\b'
$encInSetupLog = $encSetup -match [regex]::Escape('not saved as UTF-8')
$encNotSyntax = -not ($encConsole -match [regex]::Escape('Your Python program has a syntax error'))
$encNoBuild = -not ($encConsole -match [regex]::Escape('PyInstaller execution failed')) -and -not (Test-Path (Join-Path $encDir 'dist'))
$encPass = ($encState -eq 'error') -and $encSaysUtf8 -and $encHowTo -and $encLine -and $encInSetupLog -and $encNotSyntax -and $encNoBuild
$encAt = $encConsole.IndexOf('REQ-021', [System.StringComparison]::Ordinal)
$encShown = if ($encAt -ge 0) { $encConsole.Substring($encAt, [Math]::Min(700, $encConsole.Length - $encAt)) } else { '' }
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.encoding'
    req     = 'REQ-021.7'
    pass    = $encPass
    desc    = 'REQ-021 pre-flight: an entry saved by Notepad as ANSI (cp1252) is reported as not saved as UTF-8, with how to resave it, and the run stops'
    details = [ordered]@{
        bootstrapExit  = $encExit
        state          = $encState
        saysNotUtf8    = $encSaysUtf8
        saysHowToFix   = $encHowTo
        namesLine2     = $encLine
        inSetupLog     = $encInSetupLog
        notSyntaxError = $encNotSyntax
        noBuild        = $encNoBuild
        reportText     = $encShown
    }
})

if (-not ($pass -and $attrPass -and $pkgPass -and $lnPass -and $stPass -and $abPass -and $kpPass -and $encPass -and $emitPass -and $pipPass -and $pathPass -and $fixPass)) { exit 1 }
exit 0
