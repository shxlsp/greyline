param()
$ErrorActionPreference = 'Continue'
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;" + $env:PATH

$vsRoot = 'C:\Program Files\Microsoft Visual Studio\18\Community'
$msvcDir = Join-Path $vsRoot 'VC\Tools\MSVC'
$setupExe = 'C:\Program Files (x86)\Microsoft Visual Studio\Installer\setup.exe'
$compId = 'Microsoft.VisualStudio.Component.VC.14.44.17.14.x86.x64'

$beforeDirs = @()
if (Test-Path $msvcDir) { $beforeDirs = @(Get-ChildItem $msvcDir -Directory | Select-Object -ExpandProperty Name) }
Write-Output "Existing MSVC dirs before install: $($beforeDirs -join ', ')"

# 检查是否已经装好 14.44 白名单版本（>=14.44.35211）
function Test-GoodMsvc {
  if (-not (Test-Path $msvcDir)) { return $false }
  foreach ($d in Get-ChildItem $msvcDir -Directory) {
    $cl = Join-Path $d.FullName 'bin\Hostx64\x64\cl.exe'
    if (Test-Path $cl) {
      $fv = (Get-Item $cl).VersionInfo.FileVersion
      if ($fv -match '^(\d+)\.(\d+)\.(\d+)\.') {
        $major=[int]$Matches[1]; $minor=[int]$Matches[2]; $build=[int]$Matches[3]
        if ($major -eq 19 -and $minor -eq 44 -and $build -ge 35211) { return $true }
      }
    }
  }
  return $false
}
if (Test-GoodMsvc) { Write-Output "GOOD MSVC ALREADY INSTALLED"; exit 0 }

$argStr = "modify --installPath `"$vsRoot`" --add $compId --passive --norestart"
Write-Output "Launching elevated VS setup via invoke_ue.ps1: $argStr"
& (Join-Path $PSScriptRoot 'invoke_ue.ps1') -ExePath $setupExe -Arguments $argStr -WorkingDirectory 'C:\project\engine\greyline' -TimeoutSec 240 -Elevated -TaskLabel 'vsmodify'
$invokeExit = $LASTEXITCODE
Write-Output "invoke_ue exit=$invokeExit (VS bootstrapper may return early while background install continues)"

$deadline = (Get-Date).AddMinutes(25)
while ((Get-Date) -lt $deadline) {
  if (Test-GoodMsvc) {
    # 再确认 setup 安装进程不在跑了
    Start-Sleep -Seconds 15
    $activeSetup = Get-CimInstance Win32_Process -Filter "Name='setup.exe' OR Name='vs_installer.exe' OR Name='vs_installerservice.exe' OR Name='ServiceHub.Host.dotnet.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'modify|--passive' }
    if (-not $activeSetup) {
      Write-Output "=== NEW MSVC TOOLCHAIN READY ==="
      Get-ChildItem $msvcDir -Directory | ForEach-Object {
        $cl = Join-Path $_.FullName 'bin\Hostx64\x64\cl.exe'
        $v = if (Test-Path $cl) { (Get-Item $cl).VersionInfo.FileVersion } else { 'NO_CL' }
        Write-Output ("  Dir=" + $_.Name + " clVer=" + $v)
      }
      exit 0
    }
  }
  Start-Sleep -Seconds 20
  $activeNames = @(Get-Process -Name setup,vs_installerservice,ServiceHub.Host.dotnet -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName -Unique)
  Write-Output ("[wait] GoodMsvc=$(Test-GoodMsvc) activeInstallProcs=$($activeNames -join ',')")
}
Write-Error "Timed out waiting for MSVC 14.44 toolchain install (25 min)."
exit 1
