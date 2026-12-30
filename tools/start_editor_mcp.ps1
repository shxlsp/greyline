param(
  [int]$TimeoutSec = 360,
  [string]$MapPath = '/Engine/Maps/Templates/OpenWorld',
  [string]$ExtraArgs = ''
)
$ErrorActionPreference = 'Stop'
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;" + $env:PATH

$ueEditor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
$uproject = 'C:\project\engine\greyline\Greyline.uproject'
$projRoot = 'C:\project\engine\greyline'
$ueLog = Join-Path $projRoot ('Saved\Logs\editor_mcp_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.log')
New-Item -ItemType Directory -Force -Path (Split-Path $ueLog -Parent) | Out-Null

# 先关掉可能残留的监听 8000 的旧编辑器（不随便杀，只提示；若 8000 已通直接复用）
$existing = $null
try {
  $c = New-Object System.Net.Sockets.TcpClient
  $iar = $c.BeginConnect('127.0.0.1', 8000, $null, $null)
  if ($iar.AsyncWaitHandle.WaitOne(800)) { $c.EndConnect($iar); $existing = $true }
  $c.Close()
} catch {}

$py = 'C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe'
if ($existing) {
  Write-Output "Port 8000 already listening; verifying MCP client connection..."
  & $py (Join-Path $PSScriptRoot 'ue_mcp.py') list-tools
  exit $LASTEXITCODE
}

$argsStr = "`"$uproject`" $MapPath -ModelContextProtocolPort=8000 -nosplash -log -abslog=`"$ueLog`" $ExtraArgs"
Write-Output "Starting persistent UE editor with MCP autostart; UE log=$ueLog"
& (Join-Path $PSScriptRoot 'invoke_ue.ps1') -ExePath $ueEditor -Arguments $argsStr -WorkingDirectory $projRoot -TimeoutSec $TimeoutSec -ReadyPattern "Starting MCP server on port 8000 at URL path" -MonitorLogFile $ueLog -Persist -TaskLabel 'mcp_editor'
$rc = $LASTEXITCODE
if ($rc -ne 0) {
  Write-Output "Editor startup failed or timed out. Last UE log lines:"
  if (Test-Path $ueLog) { Get-Content $ueLog -Tail 50 }
  exit $rc
}

# 给工具集异步注册留一点余量，再验证 MCP 握手
Start-Sleep -Seconds 5
$py = 'C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe'
& $py (Join-Path $PSScriptRoot 'ue_mcp.py') list-tools
exit $LASTEXITCODE
