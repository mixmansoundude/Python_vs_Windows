param([string]$Bat, [string]$Builder, [string]$Name)
$ErrorActionPreference = 'Stop'
$src = Get-Content -Raw tests\selfapps_run_advice.ps1
$game = [regex]::Match($src, "(?s)\`$game = @'\r?\n(.*?)\r?\n'@").Groups[1].Value -replace "`r", ''
$apple = [regex]::Match($src, "\`$apple = '([^']+)'").Groups[1].Value
$dir = Join-Path $env:RUNNER_TEMP $Name
New-Item -ItemType Directory -Force -Path "$dir\images" | Out-Null
Copy-Item $Bat "$dir\run_setup.bat"
[IO.File]::WriteAllText("$dir\game.py", "import pgzrun`n" + $game + "`npgzrun.go()`n")
[IO.File]::WriteAllBytes("$dir\images\apple.png", [Convert]::FromBase64String($apple))
[IO.File]::WriteAllText("$dir\runtime.txt", "python-3.13`n")
[IO.File]::WriteAllText("$dir\go.cmd", "@echo off`r`nset `"PVW_BUILDER=$Builder`"`r`ncall run_setup.bat > console.log 2>&1 < nul`r`nexit /b %ERRORLEVEL%`r`n")
$p = Start-Process cmd.exe -ArgumentList '/c', 'call go.cmd' -WorkingDirectory $dir -NoNewWindow -PassThru; $null = $p.Handle
if (-not $p.WaitForExit(35 * 60000)) { taskkill /F /T /PID $p.Id | Out-Null; Write-Host 'TIMED OUT' }
Write-Host "@@@@ $Name builder=$Builder exit=$($p.ExitCode)"
Get-Content "$dir\console.log" | Select-String 'builder|Build|build|EXE|Run Status|GAME|Error|HINT|optimized' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(260, $_.Line.Length)) }
Write-Host '--- nuitka lines of the log'; Get-Content "$dir\~setup.log" | Select-String 'Nuitka' | Select-Object -Last 12 | ForEach-Object { $_.Line }
$exe = Get-ChildItem "$dir\dist\*.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $exe) { Write-Host 'NO EXE'; exit 1 }
$far = Join-Path $env:RUNNER_TEMP "$Name-far"; New-Item -ItemType Directory -Force $far | Out-Null; Copy-Item $exe.FullName $far
$q = Start-Process (Join-Path $far $exe.Name) -WorkingDirectory $far -NoNewWindow -PassThru -RedirectStandardOutput "$far\out.txt" -RedirectStandardError "$far\err.txt"; $null = $q.Handle
if (-not $q.WaitForExit(90000)) { taskkill /F /T /PID $q.Id | Out-Null }
$out = [string](Get-Content -Raw "$far\out.txt"); Write-Host "--- alone in another folder: size $($exe.Length) exit $($q.ExitCode)`n$out"; Get-Content "$far\err.txt" | Select-Object -Last 4
if ($out -match 'GAME 32 32') { Write-Host "RESULT $Name PASS"; exit 0 } else { Write-Host "RESULT $Name FAIL"; exit 1 }
