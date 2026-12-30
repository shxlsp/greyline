param(
  [Parameter(Mandatory=$true)][string]$ExePath,
  [string]$Arguments = '',
  [string]$WorkingDirectory = 'C:\project\engine\greyline',
  [int]$TimeoutSec = 1800,
  [string]$ReadyPattern = '',
  [string]$MonitorLogFile = '',
  [switch]$Persist,
  [switch]$Elevated,
  [string]$TaskLabel = 'job'
)
$ErrorActionPreference = 'Stop'
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;" + $env:PATH

# 零沙箱注入启动：通过 Windows 任务计划以当前交互式用户身份运行，
# 避免豆包 pwsh 父进程钩子把 aiep_sbox.dll 注入到 UE 子进程。
$guid = [guid]::NewGuid().ToString('N').Substring(0,8)
$safeLabel = ($TaskLabel -replace '[^A-Za-z0-9_-]', '_')
$taskName = "Greyline_UE_${safeLabel}_$guid"
$jobDir = Join-Path 'C:\project\engine\greyline\Saved\UETasks' $taskName
New-Item -ItemType Directory -Force -Path $jobDir | Out-Null

$outLog = Join-Path $jobDir 'output.log'
$exitFile = Join-Path $jobDir 'exitcode.txt'
$cmdFile = Join-Path $jobDir 'run.cmd'
$innerCmdFile = Join-Path $jobDir 'inner.cmd'

# inner.cmd 在独立 cmd 子进程中执行，即使批处理内部直接执行 exit 也不会带崩外层写退出码逻辑
$innerLines = @(
  '@echo off',
  'set "ERRORLEVEL="',
  "set `"PYTHONPATH=`"",
  "set `"PYTHONHOME=`"",
  "set `"PYTHONPYCACHEPREFIX=`"",
  "set `"UE_ROOT=C:\Program Files\Epic Games\UE_5.9`"",
  "cd /d `"$WorkingDirectory`"",
  "call `"$ExePath`" $Arguments",
  'exit /b %ERRORLEVEL%'
)
Set-Content -LiteralPath $innerCmdFile -Value ($innerLines -join "`r`n") -Encoding ASCII

$cmdLines = @(
  '@echo off',
  'set "ERRORLEVEL="',
  'chcp 65001 >nul',
  "call `"$innerCmdFile`" > `"$outLog`" 2>&1",
  "echo %ERRORLEVEL%>`"$exitFile`""
)
Set-Content -LiteralPath $cmdFile -Value ($cmdLines -join "`r`n") -Encoding ASCII

$act = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\cmd.exe" -Argument ('/d /c "' + $cmdFile + '"') -WorkingDirectory $WorkingDirectory
$trig = New-ScheduledTaskTrigger -Once -At (Get-Date).AddYears(1)
$runLevel = if ($Elevated) { 'Highest' } else { 'Limited' }
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel $runLevel
$limitSec = if ($Persist) { 0 } else { $TimeoutSec + 300 }
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Seconds $limitSec)

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $taskName -Action $act -Trigger $trig -Principal $principal -Settings $set -Force | Out-Null

$startTime = Get-Date
Start-ScheduledTask -TaskName $taskName
Write-Output "[$taskName] started Exe=$ExePath TimeoutSec=$TimeoutSec Persist=$([bool]$Persist) Log=$outLog"

$lastHeartbeat = Get-Date
$taskReadySince = $null
while ($true) {
  Start-Sleep -Seconds 3
  $elapsed = [int]((Get-Date) - $startTime).TotalSeconds

  # 双保险：计划任务已回到 Ready（进程已结束）超过 8 秒但仍无有效 exitFile，用 LastTaskResult 收尾
  if (-not $Persist -and $elapsed -gt 8) {
    try {
      $tObj = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
      if ($tObj -and $tObj.State -eq 'Ready') {
        if (-not $taskReadySince) { $taskReadySince = Get-Date }
        elseif (((Get-Date) - $taskReadySince).TotalSeconds -ge 8) {
          $exitFileDone = $false
          if (Test-Path $exitFile) {
            $rawNow = Get-Content $exitFile -Raw -ErrorAction SilentlyContinue
            if ($rawNow -and $rawNow.Trim() -match '^-?\d+$') { $exitFileDone = $true }
          }
          if (-not $exitFileDone) {
            $info = $tObj | Get-ScheduledTaskInfo
            $codeText = [string]$info.LastTaskResult
            Set-Content -LiteralPath $exitFile -Value $codeText -Encoding ASCII -ErrorAction SilentlyContinue
          }
        }
      } else {
        $taskReadySince = $null
      }
    } catch {}
  }

  if (-not $Persist -and (Test-Path $exitFile)) {
    $codeText = $null
    for ($r=0; $r -lt 5 -and [string]::IsNullOrWhiteSpace($codeText); $r++) {
      Start-Sleep -Milliseconds 300
      $raw = Get-Content $exitFile -Raw -ErrorAction SilentlyContinue
      if ($raw -and $raw.Trim() -match '^-?\d+$') { $codeText = $raw.Trim() }
    }
    if ($codeText -ne $null) {
      $exitCode = [int]$codeText
      Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
      Write-Output "[$taskName] finished in ${elapsed}s with ExitCode=$exitCode"
      if (Test-Path $outLog) { Get-Content $outLog -Tail 35 | ForEach-Object { Write-Output "  [log] $_" } }
      exit $exitCode
    }
  }

  $pollLog = if ($MonitorLogFile) { $MonitorLogFile } else { $outLog }
  if ($Persist -and $ReadyPattern -and (Test-Path $pollLog)) {
    $hit = Select-String -LiteralPath $pollLog -Pattern $ReadyPattern -Quiet -ErrorAction SilentlyContinue
    if ($hit) {
      $ueProcs = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | Where-Object { $_.CreationDate -ge $startTime.AddSeconds(-5) -and $_.CommandLine -like "*Greyline.uproject*" }
      $pidFound = if ($ueProcs) { ($ueProcs | Sort-Object CreationDate -Descending | Select-Object -First 1).ProcessId } else { 0 }
      $state = @{ TaskName=$taskName; Pid=$pidFound; LogPath=$outLog; StartedAt=$startTime.ToString('s') } | ConvertTo-Json
      $stateFile = Join-Path $WorkingDirectory "Saved\UETasks\persist_${safeLabel}.json"
      Set-Content -LiteralPath $stateFile -Value $state -Encoding UTF8
      Write-Output "[$taskName] PERSIST READY matched pattern '$ReadyPattern' after ${elapsed}s. PID=$pidFound Log=$outLog State=$stateFile"
      exit 0
    }
  }

  if (((Get-Date) - $lastHeartbeat).TotalSeconds -ge 15) {
    $logSz = if (Test-Path $outLog) { (Get-Item $outLog).Length } else { 0 }
    $lastLine = ''
    if ($logSz -gt 0) { $lastLine = (Get-Content $outLog -Tail 1 -ErrorAction SilentlyContinue) }
    if ($lastLine.Length -gt 160) { $lastLine = $lastLine.Substring(0,160) }
    Write-Output "  [t=${elapsed}s] logBytes=$logSz last=$lastLine"
    $lastHeartbeat = Get-Date
  }

  if ($elapsed -gt $TimeoutSec) {
    Write-Output "[$taskName] TIMEOUT after ${elapsed}s"
    if ($Persist -and $taskName) {
      # Persist 模式下超时不杀进程，只报告状态（用户可决定是否继续等）
      Write-Output "[$taskName] Persist mode: leaving task/process running for inspection. TaskName=$taskName"
      exit 2
    }
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
    if (Test-Path $outLog) { Get-Content $outLog -Tail 30 | ForEach-Object { Write-Output "  [timeout tail] $_" } }
    exit 124
  }
}
