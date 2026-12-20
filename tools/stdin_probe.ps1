# Throwaway diagnostic (never merged): which step of run_setup.bat reads the shared standard input?
$ErrorActionPreference = 'Continue'
$repo = Split-Path -Parent $PSScriptRoot
$bat = Join-Path $repo 'run_setup.bat'
$root = Join-Path $env:RUNNER_TEMP 'stdinprobe'
if (Test-Path $root) { Remove-Item $root -Recurse -Force }
New-Item -ItemType Directory -Path $root | Out-Null
$answers = Join-Path $root 'answers.txt'
$sb = New-Object System.Text.StringBuilder
for ($i = 1; $i -le 2000; $i++) { [void]$sb.Append(('ANS{0:D4}' -f $i) + "`n") }
[IO.File]::WriteAllText($answers, $sb.ToString(), [Text.Encoding]::ASCII)
$app = @'
try:
    first = input("Q1? ")
except EOFError:
    first = "<EOF>"
print("FIRST=" + first)
'@
$clear = @('HP_SKIP_ENTRY_SMOKE','HP_SKIP_EXE_SMOKERUN','HP_SKIP_PEP723_WRITEBACK','HP_SKIP_AUTOPEP_DISCOVERY','HP_SKIP_PIPREQS','HP_FORCE_CONDA_ONLY','PVW_PROVIDER','HP_DISABLE_HEURISTICS','HP_CI_SKIP_ENV')
$results = [ordered]@{}
function Run-Boot([string]$name, [hashtable]$extra, [string]$reqs) {
    $wd = Join-Path $root $name
    New-Item -ItemType Directory -Path $wd | Out-Null
    Set-Content -LiteralPath (Join-Path $wd 'echo_app.py') -Value $app -Encoding ASCII
    if ($reqs -ne $null) { Set-Content -LiteralPath (Join-Path $wd 'requirements.txt') -Value $reqs -Encoding ASCII }
    Copy-Item $bat $wd
    $lines = @('@echo off')
    foreach ($k in $clear) { $lines += ('set "' + $k + '="') }
    foreach ($k in $extra.Keys) { $lines += ('set "' + $k + '=' + $extra[$k] + '"') }
    $lines += 'set "HP_CI_LANE=test"'
    $lines += ('call run_setup.bat > ~boot.log 2>&1 < "' + $answers + '"')
    Set-Content -LiteralPath (Join-Path $wd '~launch.cmd') -Value $lines -Encoding ASCII
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process cmd.exe -ArgumentList @('/c','call ~launch.cmd') -WorkingDirectory $wd -NoNewWindow -PassThru -Wait
    $out = ''
    $ro = Join-Path $wd '~run.out.txt'
    if (Test-Path $ro) { $out = (Get-Content $ro -Raw) }
    $m = [regex]::Match($out, 'FIRST=(\S+)')
    $first = if ($m.Success) { $m.Groups[1].Value } else { '(no FIRST line)' }
    $results[$name] = [ordered]@{ first = $first; exit = $p.ExitCode; sec = [int]$sw.Elapsed.TotalSeconds }
    Write-Host ("BOOT {0}: FIRST={1} exit={2} sec={3}" -f $name, $first, $p.ExitCode, [int]$sw.Elapsed.TotalSeconds)
    return $wd
}
$w1 = Run-Boot 'v1_default' @{} $null
$null = Run-Boot 'v2_skip_pipreqs' @{ HP_SKIP_PIPREQS = '1' } $null
$null = Run-Boot 'v3_skip_pipreqs_reqs' @{ HP_SKIP_PIPREQS = '1' } "# nothing`n"
$null = Run-Boot 'v4_default_reqs' @{} "# nothing`n"

# Per-command probes in v1's folder: ( candidate & reader ) < answers, one shared handle.
$py = Join-Path $w1 '.uv_env\Scripts\python.exe'
$uv = Join-Path $w1 '~uv_bin\uv.exe'
Write-Host "py exists: $(Test-Path $py)  uv exists: $(Test-Path $uv)"
$batText = Get-Content $bat -Raw
$mm = [regex]::Match($batText, 'set "HP_PIPREQS_PRECHECK=([A-Za-z0-9+/=]+)"')
if ($mm.Success) { [IO.File]::WriteAllBytes((Join-Path $w1 '~pc_probe.py'), [Convert]::FromBase64String($mm.Groups[1].Value)) }
Set-Content -LiteralPath (Join-Path $w1 '~empty_reqs.txt') -Value "# nothing" -Encoding ASCII
Set-Content -LiteralPath (Join-Path $w1 '~a.txt') -Value "a" -Encoding ASCII
Set-Content -LiteralPath (Join-Path $w1 '~b.txt') -Value "b" -Encoding ASCII
$stage = Join-Path $env:RUNNER_TEMP 'stdinprobe_stage'
$cands = [ordered]@{
    'control_rem'          = 'rem nothing'
    'python_c_pass'        = ('"' + $py + '" -c "pass"')
    'uv_pip_install_pipreqs' = ('"' + $uv + '" pip install --python "' + $py + '" -q pipreqs==0.4.13')
    'pipreqs_scan'         = ('"' + $py + '" -m pipreqs.pipreqs . --force --mode compat --savepath "%TEMP%\~probe_req.txt" --encoding utf-8 --ignore ".uv_env,dist,build,__pycache__"')
    'precheck'             = ('"' + $py + '" "~pc_probe.py" "." "' + $stage + '" ".uv_env" "~pc_report.txt"')
    'uv_pip_install_r_empty' = ('"' + $uv + '" pip install --python "' + $py + '" -r ~empty_reqs.txt')
    'uv_pip_freeze'        = ('"' + $uv + '" pip freeze --python "' + $py + '"')
    'fc'                   = 'fc ~a.txt ~b.txt'
    'copy'                 = 'copy /y ~a.txt ~c.txt'
    'powershell_command'   = 'powershell -NoProfile -ExecutionPolicy Bypass -Command "$x = 1"'
    'uvx_autopep723'       = ('"' + $uv + '" tool run autopep723 --help')
}
foreach ($k in $cands.Keys) {
    $cmdFile = Join-Path $w1 ('~probe_' + $k + '.cmd')
    $lines = @('@echo off', ('cd /d "' + $w1 + '"'),
        ('( ' + $cands[$k] + ' >nul 2>&1 & "' + $py + '" -c "import sys; l=sys.stdin.readline().strip(); print(''FIRST='' + (l or ''<EOF>''))" ) < "' + $answers + '"'))
    Set-Content -LiteralPath $cmdFile -Value $lines -Encoding ASCII
    $o = & cmd.exe /c ('"' + $cmdFile + '"') 2>&1 | Out-String
    $m = [regex]::Match($o, 'FIRST=(\S+)')
    $first = if ($m.Success) { $m.Groups[1].Value } else { '(none) ' + ($o -replace '\s+', ' ') }
    $results['probe_' + $k] = $first
    Write-Host ("PROBE {0}: FIRST={1}" -f $k, $first)
}
Write-Host '=== RESULTS JSON ==='
Write-Host ($results | ConvertTo-Json -Compress -Depth 5)
foreach ($n in @('v1_default','v2_skip_pipreqs','v3_skip_pipreqs_reqs','v4_default_reqs')) {
    $f = Join-Path (Join-Path $root $n) '~setup.log'
    Write-Host "=== $n setup.log ==="
    if (Test-Path $f) { Get-Content $f | Select-String -Pattern '^\[' | ForEach-Object { $_.Line } }
}
