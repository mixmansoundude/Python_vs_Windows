# ASCII only. CLAUDE.md Active Backlog Item 39: the EXE fast path's freshness check was
# mtime-only over *.py files, so (a) a timestamp-preserving delivery method (a ZIP, xcopy,
# robocopy) could carry a genuinely changed file whose mtime still predates the built EXE,
# silently reusing stale logic with no signal to the user, and (b) a requirements.txt/
# pyproject.toml/runtime.txt change was invisible to the scan entirely, mtime or not. Fixes
# both: freshness is now a content-hash comparison (never fooled by a preserved/backdated
# mtime) over the SAME *.py file set already scanned, extended to include those three
# dependency files.
#
# Two modes, selected by the second positional argument (default 'check'):
#   check  (run from :try_fast_exe): print 'fresh' iff a stored hash exists AND matches the
#          hash of the CURRENT source set. Prints nothing (falls through to a rebuild) on any
#          mismatch, or when no stored hash exists yet (e.g. the first run under this fix,
#          or dist\<env>.exe was built by an older run_setup.bat with no hash file at all) --
#          a safe, one-time-cost default that never mis-reports staleness as freshness.
#   write  (run from :success, only when a fresh build attempt just happened -- see the
#          call site's own HP_FASTPATH_USED gate for why the fast-reuse case skips this and
#          avoids a redundant second hash pass): unconditionally (re)write the hash of the
#          CURRENT source set. Always run from the app root as CWD (both call sites already
#          guarantee this), so relative paths captured via Resolve-Path -Relative match
#          between the write and a later check.
#
# ~web_folders.txt (tools/web_folders.py, only for a Flask app) lists the page folders inside the EXE and the hash of
# each of their files as it was before the build. It is part of the source set, and check mode compares it with the
# files of today, so a changed, added or deleted page makes the EXE stale even when it was edited while the EXE ran.
#
# Uses [System.Security.Cryptography.SHA256] directly, not Get-FileHash -- see
# docs/agent-lessons-learned.md's "Prefer raw .NET types over Utility-module cmdlets" entry:
# Microsoft.PowerShell.Utility is not guaranteed to auto-load in the for/f-backtick and
# -File invocation shapes this repo's embedded helpers run under on real Windows PowerShell
# 5.1, and this class of gap is invisible to local pwsh (Linux, PowerShell 7) testing.
#
# This is the canonical source for the HP_FAST_CHECK base64 payload embedded in
# run_setup.bat. After editing, re-sync via:
#   python tools/sync_payload.py HP_FAST_CHECK tools/fast_check.ps1
# tests/test_fast_check.py asserts the embedded payload matches this file byte-for-byte
# (after CRLF/LF normalization, since this file is eol=crlf but was authored on LF).

$exe = $args[0]
if (-not $exe) { $exe = $env:HP_FAST_EXE }
$mode = $args[1]
if (-not $mode) { $mode = 'check' }

$hashFile = '~fast_check.hash.txt'
$infraPattern = '(?i)(^|[/\\])(\.git|\.github|dist|\.venv|\.uv_env|__pycache__|\.conda|site-packages)([/\\]|$)'
# Only the part below the program folder counts: a program that lies below a folder called site-packages is still the program.
$rootLength = (Get-Item -LiteralPath '.' -Force).FullName.Length
$py = @(Get-ChildItem -Recurse -File -Filter '*.py' | Where-Object { $_.FullName.Substring($rootLength) -notmatch $infraPattern -and $_.Name -notlike '~*.py' })
$webFile = '~web_folders.txt'
$depNames = @('requirements.txt', 'pyproject.toml', 'runtime.txt', $webFile)
$deps = @($depNames | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | ForEach-Object { Get-Item -LiteralPath $_ })
$sources = @($py) + @($deps)

if (-not $sources) {
  if ($mode -eq 'check') { exit 1 } else { exit 0 }
}

$sha = [System.Security.Cryptography.SHA256]::Create()
# A file that cannot be read makes the EXE not fresh and leaves no hash. A failed read does not stop the script, and the
# bytes of the file before it would stand for this one.
function Get-Hex($path) {
  try { $bytes = [System.IO.File]::ReadAllBytes($path) } catch {
    if ($mode -eq 'write') { Remove-Item -LiteralPath $hashFile -Force -ErrorAction SilentlyContinue }
    exit 1
  }
  -join ($sha.ComputeHash($bytes) | ForEach-Object { $_.ToString('x2') })
}
$lines = foreach ($f in ($sources | Sort-Object -Property FullName)) {
  $relPath = Resolve-Path -LiteralPath $f.FullName -Relative
  "$relPath|$(Get-Hex $f.FullName)"
}
$combined = [string]::Join("`n", $lines)
$combinedBytes = [System.Text.Encoding]::UTF8.GetBytes($combined)
$digestBytes = $sha.ComputeHash($combinedBytes)
$digest = -join ($digestBytes | ForEach-Object { $_.ToString('x2') })

if ($mode -eq 'write') {
  [System.IO.File]::WriteAllText($hashFile, $digest)
  exit 0
}

if (-not (Test-Path -LiteralPath $hashFile)) { exit 1 }
if (-not $exe) { exit 1 }
if (-not (Test-Path -LiteralPath $exe)) { exit 1 }
$stored = [System.IO.File]::ReadAllText($hashFile).Trim()
if ($stored -ne $digest) { exit 0 }
if (Test-Path -LiteralPath $webFile -PathType Leaf) {
  $web = [System.IO.File]::ReadAllLines((Get-Item -LiteralPath $webFile -Force).FullName)
  $root = (Get-Location).ProviderPath.TrimEnd('\', '/').Length + 1
  $now = foreach ($line in $web) {
    if ($line -notmatch '^[DN]\|') { continue }   # N: missing or empty at the build, so any file in it now is a change
    if (-not (Test-Path -LiteralPath $line.Substring(2) -PathType Container)) { if ($line.StartsWith('N|')) { continue } else { exit 0 } }
    foreach ($f in @(Get-ChildItem -LiteralPath $line.Substring(2) -Recurse -File -Force)) {
      'F|' + $f.FullName.Substring($root) + '|' + (Get-Hex $f.FullName)
    }
  }
  $was = @($web | Where-Object { $_.StartsWith('F|') } | Sort-Object)
  if ([string]::Join("`n", $was) -ne [string]::Join("`n", @($now | Sort-Object))) { exit 0 }
}
'fresh'
