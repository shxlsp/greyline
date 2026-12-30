param(
  [string]$Target = 'GreylineEditor',
  [string]$Configuration = 'Development',
  [string]$Platform = 'Win64',
  [switch]$Clean,
  [int]$TimeoutSec = 1800
)
$ErrorActionPreference = 'Continue'
chcp 65001 > $null
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'local_env.ps1')
if (-not $UERoot) {
  Write-Output "BUILD FAILED: UE 5.9 root not found"
  exit 1
}
$uproject = Join-Path $ProjectRoot 'Greyline.uproject'
$taskRoot = Join-Path $ProjectRoot 'Saved\UETasks'
if (-not (Test-Path -LiteralPath $taskRoot)) { New-Item -ItemType Directory -Path $taskRoot -Force | Out-Null }

# 构建前清理旧构建任务目录标记（仅标记时间戳）
$startTime = Get-Date
$buildBat = Join-Path $UERoot 'Engine\Build\BatchFiles\Build.bat'
$argStr = "$Target $Platform $Configuration `"-Project=$uproject`" -WaitMutex -NoHotReload"
if ($Clean) { $argStr += ' -Clean' }

Write-Output "Running UBT via invoke_ue.ps1: $argStr"
$psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
& $psExe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'invoke_ue.ps1') -ExePath $buildBat -Arguments $argStr -WorkingDirectory $ProjectRoot -TimeoutSec $TimeoutSec -TaskLabel 'build'
$rawExit = $LASTEXITCODE
Write-Output "invoke_ue.ps1 raw exit code = $rawExit"

# 寻找本次启动后更新的最新构建日志
$dirs = @(Get-ChildItem -LiteralPath $taskRoot -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'Greyline_UE_build_*' } | Sort-Object LastWriteTime -Descending)
$latestLog = $null
foreach ($d in $dirs) {
  $p = Join-Path $d.FullName 'output.log'
  if (Test-Path -LiteralPath $p) {
    $fi = Get-Item -LiteralPath $p
    if ($fi.LastWriteTime -ge $startTime.AddSeconds(-10)) { $latestLog = $p; break }
  }
}
if (-not $latestLog -and $dirs.Count -gt 0) { $latestLog = Join-Path $dirs[0].FullName 'output.log' }

if ($latestLog -and (Test-Path -LiteralPath $latestLog)) {
  $txt = Get-Content -LiteralPath $latestLog -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
  Write-Output "Inspecting build log: $latestLog (length=$($txt.Length))"
  if ($txt -match 'Result: Succeeded') {
    Write-Output 'BUILD VERIFIED: Result: Succeeded'
    exit 0
  }
  # 输出所有 error 行方便定位
  $errLines = $txt -split "`r?`n" | Where-Object { $_ -match 'error C|error :|fatal error|ERROR:|Result: ' } | Select-Object -First 80
  foreach ($l in $errLines) { Write-Output "LOG_ERR: $l" }
  Write-Output "BUILD FAILED VERIFICATION"
  exit 1
}
Write-Output "BUILD FAILED: no output.log found"
exit 1
