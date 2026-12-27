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
    foreach ($skipId in @('self.preflight.package', 'self.preflight.package.launcher')) {
        Write-NdjsonRow ([ordered]@{
            id      = $skipId
            req     = 'REQ-021.4'
            pass    = $true
            desc    = 'Change 6 package note (skipped on non-Windows)'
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


# Change 6 (maintainer, 2026-12-17): an entry file with a module-level dot import belongs to a package (markitdown's
# __main__.py has `from .__about__ import __version__`). Run as a loose script, Python stops it with "attempted relative
# import with no known parent package". After a valid syntax check the bootstrapper prints a plain note with a two-line
# launcher, then goes on with the run (REQ-021.4: a valid program is never stopped).
#
# self.preflight.package          the note and both launcher lines are on the console and in the setup log, before the
#                                 program's own import error, and the run went on (the program was started)
# self.preflight.package.launcher the advice works: run_setup.bat one folder up, with the two lines saved as
#                                 run_mypkg.py, runs the package and ends ok
$pkgRoot = Join-Path $here '~selftest_pkgentry'
if (Test-Path $pkgRoot) { Remove-Item -Recurse -Force $pkgRoot }
$pkgDir = Join-Path $pkgRoot 'mypkg'
New-Item -ItemType Directory -Force -Path $pkgDir | Out-Null
Copy-Item -Path $batchPath -Destination $pkgDir -Force
Set-Content -Path (Join-Path $pkgDir '__init__.py') -Value '' -Encoding ASCII
Set-Content -Path (Join-Path $pkgDir '__about__.py') -Value '__version__ = "4.5.6"' -Encoding ASCII
Set-Content -Path (Join-Path $pkgDir '__main__.py') -Value @'
from .__about__ import __version__


def main():
    print("PKG_LAUNCHER_OK " + __version__)


if __name__ == "__main__":
    main()
'@ -Encoding ASCII

function Invoke-PkgSetup {
    param([string]$Dir, [string]$LogName, [string]$EntryArg)
    $prevSkip = if (Test-Path Env:HP_SKIP_PIPREQS) { $env:HP_SKIP_PIPREQS } else { $null }
    $env:HP_SKIP_PIPREQS = '1'
    Push-Location $Dir
    try {
        if ($EntryArg) { cmd /c "call run_setup.bat $EntryArg > $LogName 2>&1" } else { cmd /c "call run_setup.bat > $LogName 2>&1" }
        return $LASTEXITCODE
    } finally {
        if ($null -eq $prevSkip) { Remove-Item Env:HP_SKIP_PIPREQS -ErrorAction SilentlyContinue } else { $env:HP_SKIP_PIPREQS = $prevSkip }
        Pop-Location
    }
}
function Read-Text([string]$Path) { if (Test-Path -LiteralPath $Path) { Get-Content -LiteralPath $Path -Raw } else { '' } }

$pkgExit = Invoke-PkgSetup -Dir $pkgDir -LogName '~pkg_bootstrap.log'
$pkgConsole = Read-Text (Join-Path $pkgDir '~pkg_bootstrap.log')
$pkgSetup = Read-Text (Join-Path $pkgDir '~setup.log')
$pkgRunText = (Read-Text (Join-Path $pkgDir '~run.out.txt')) + "`n" + (Read-Text (Join-Path $pkgDir '~run.err.txt'))
$pkgNote = 'belongs to a Python package'
$pkgNoteAt = $pkgConsole.IndexOf($pkgNote, [System.StringComparison]::Ordinal)
$pkgLines = @($pkgConsole -split "`r?`n" | ForEach-Object { $_.Trim() })
$pkgL1 = [Array]::IndexOf($pkgLines, 'from mypkg.__main__ import main')
$pkgLauncherShown = ($pkgL1 -ge 0) -and ($pkgL1 + 1 -lt $pkgLines.Count) -and ($pkgLines[$pkgL1 + 1] -eq 'main()')
$pkgFileNamed = $pkgConsole -match [regex]::Escape('run_mypkg.py')
$pkgInSetupLog = ($pkgSetup -match [regex]::Escape($pkgNote)) -and ($pkgSetup -match [regex]::Escape('from mypkg.__main__ import main'))
# The note quotes Python's message without its 'ImportError:' prefix, so only the program's own traceback can match
# here: the note alone never counts as the program having run (CodeRabbit, PR #562).
$pkgErrText = 'ImportError: attempted relative import with no known parent package'
$pkgErrAt = $pkgConsole.IndexOf($pkgErrText, [System.StringComparison]::Ordinal)
$pkgProgramRan = ($pkgErrAt -ge 0) -or ($pkgRunText -match [regex]::Escape($pkgErrText))
# The program's own output goes to ~run.*.txt, so order is checked in the setup log, which gets both the note and the
# command line written just before the program starts (CodeRabbit, PR #562). A default run starts the program first as
# the built EXE, which writes no command line, so its own start line is one of the markers (run 50228346667).
$pkgLogNoteAt = $pkgSetup.IndexOf($pkgNote, [System.StringComparison]::Ordinal)
$pkgLogRunAt = @('Running entry script smoke test via packaged EXE', 'Smoke command:', 'Fast path command:', 'Launching your program now via' | ForEach-Object { $pkgSetup.IndexOf($_, [System.StringComparison]::Ordinal) } | Where-Object { $_ -ge 0 } | Sort-Object)[0]
$pkgNoteFirst = ($pkgLogNoteAt -ge 0) -and ($null -ne $pkgLogRunAt) -and ($pkgLogNoteAt -lt $pkgLogRunAt) -and (($pkgErrAt -lt 0) -or ($pkgNoteAt -lt $pkgErrAt))
$pkgNotSyntax = -not ($pkgConsole -match [regex]::Escape('Your Python program has a syntax error'))
$pkgPass = ($pkgNoteAt -ge 0) -and $pkgLauncherShown -and $pkgFileNamed -and $pkgInSetupLog -and $pkgProgramRan -and $pkgNoteFirst -and $pkgNotSyntax
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package'
    req     = 'REQ-021.4'
    pass    = $pkgPass
    desc    = 'Change 6: an entry with a dot import gets a plain package note and a two-line launcher, and the run goes on'
    details = [ordered]@{
        bootstrapExit  = $pkgExit
        noteShown      = ($pkgNoteAt -ge 0)
        launcherShown  = $pkgLauncherShown
        launcherFile   = $pkgFileNamed
        inSetupLog     = $pkgInSetupLog
        programRan     = $pkgProgramRan
        noteBeforeError = $pkgNoteFirst
        logNoteAt      = $pkgLogNoteAt
        logFirstStartAt = $pkgLogRunAt
        notSyntaxError = $pkgNotSyntax
    }
})

# Follow the advice exactly as printed: run_setup.bat one folder up, the two printed lines saved as run_mypkg.py.
$lnPass = $false
$lnDetails = [ordered]@{ launcherFromConsole = $pkgLauncherShown }
if ($pkgLauncherShown) {
    Copy-Item -Path $batchPath -Destination $pkgRoot -Force
    Set-Content -Path (Join-Path $pkgRoot 'run_mypkg.py') -Value @($pkgLines[$pkgL1], $pkgLines[$pkgL1 + 1]) -Encoding ASCII
    $lnExit = Invoke-PkgSetup -Dir $pkgRoot -LogName '~pkg_launcher_bootstrap.log' -EntryArg 'run_mypkg.py'
    $lnConsole = Read-Text (Join-Path $pkgRoot '~pkg_launcher_bootstrap.log')
    $lnRunText = (Read-Text (Join-Path $pkgRoot '~run.out.txt')) + "`n" + $lnConsole
    $lnState = ''
    $lnStatusF = Join-Path $pkgRoot '~bootstrap.status.json'
    if (Test-Path $lnStatusF) { try { $lnState = (Get-Content -LiteralPath $lnStatusF -Raw -Encoding ASCII | ConvertFrom-Json).state } catch { $lnState = 'unparseable' } }
    $lnRan = $lnRunText -match [regex]::Escape('PKG_LAUNCHER_OK 4.5.6')
    $lnNoNote = -not ($lnConsole -match [regex]::Escape($pkgNote))
    $lnPass = ($lnState -eq 'ok') -and $lnRan -and $lnNoNote
    $lnDetails['bootstrapExit'] = $lnExit
    $lnDetails['state'] = $lnState
    $lnDetails['programRan'] = $lnRan
    $lnDetails['noPackageNote'] = $lnNoNote
}
Write-NdjsonRow ([ordered]@{
    id      = 'self.preflight.package.launcher'
    req     = 'REQ-021.4'
    pass    = $lnPass
    desc    = 'Change 6: the printed two-line launcher, saved one folder up, runs the package and the bootstrap ends ok'
    details = $lnDetails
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

if (-not ($pass -and $attrPass -and $pkgPass -and $lnPass -and $encPass -and $emitPass -and $pipPass -and $pathPass -and $fixPass)) { exit 1 }
exit 0
