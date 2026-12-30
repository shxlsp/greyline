param(
  [Parameter(Mandatory=$true)][string]$ComponentId,
  [Parameter(Mandatory=$true)][string]$VerifyFilePath,
  [string]$TaskLabel = 'vsadd'
)
$ErrorActionPreference = 'Continue'
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;" + $env:PATH

$vsRoot = 'C:\Program Files\Microsoft Visual Studio\18\Community'
$setupExe = 'C:\Program Files (x86)\Microsoft Visual Studio\Installer\setup.exe'

if (Test-Path $VerifyFilePath) {
  Write-Output "Component marker already exists: $VerifyFilePath"
  exit 0
}

$argStr = "modify --installPath `"$vsRoot`" --add $ComponentId --passive --norestart"
Write-Output "Installing VS component $ComponentId (elevated scheduled task)..."
# bootstrapper 最多等 6 分钟；之后继续后台监听安装进程结束
& (Join-Path $PSScriptRoot 'invoke_ue.ps1') -ExePath $setupExe -Arguments $argStr -WorkingDirectory 'C:\project\engine\greyline' -TimeoutSec 360 -Elevated -TaskLabel $TaskLabel

$deadline = (Get-Date).AddMinutes(20)
while ((Get-Date) -lt $deadline) {
  $procs = Get-CimInstance Win32_Process -Filter "Name='setup.exe' OR Name='vs_installerservice.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'modify|--passive' }
  if (-not $procs -and (Test-Path $VerifyFilePath)) {
    Write-Output "COMPONENT INSTALL VERIFIED: $VerifyFilePath"
    exit 0
  }
  Write-Output ("[wait] setupRunning=" + [bool]$procs + " markerExists=" + (Test-Path $VerifyFilePath))
  Start-Sleep -Seconds 15
}
Write-Error "Timed out verifying component $ComponentId ($VerifyFilePath not found)."
exit 1
