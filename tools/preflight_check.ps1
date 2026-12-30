# Greyline 本机开发预检脚本（只读，不修改系统状态）
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;" + $env:PATH
$out = @()
function Log($s) { $script:out += $s; Write-Output $s }

Log "=== Greyline Preflight $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==="
Get-CimInstance Win32_Processor | ForEach-Object { Log "CPU: $($_.Name) ($($_.NumberOfCores)C/$($_.NumberOfLogicalProcessors)T)" }
Log ("RAM GB: " + [math]::Round((Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize/1MB,1))
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
  & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader | ForEach-Object { Log "GPU: $_" }
}
Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object {
  Log ("Disk $($_.DeviceID) free=" + [math]::Round($_.FreeSpace/1GB,1) + "GB / total=" + [math]::Round($_.Size/1GB,1) + "GB")
}
$epic = Get-ChildItem 'C:\Program Files (x86)\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe','C:\Program Files\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe' -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
Log "Epic Launcher: $epic"
$blender = Get-ChildItem 'C:\Program Files\Blender Foundation' -Recurse -Filter blender.exe -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
Log "Blender: $blender"
if ($blender) { & $blender --version | Select-Object -First 2 | ForEach-Object { Log $_ } }
$ueRoots = @('C:\Program Files\Epic Games', 'D:\Epic Games', 'E:\Epic Games') | Where-Object { Test-Path $_ }
$ueVers = @()
foreach ($r in $ueRoots) { $ueVers += Get-ChildItem $r -Directory -Filter 'UE_*' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName }
Log "Installed UE versions: $($ueVers -join ', ')"
$regB = Get-ItemProperty 'HKLM:\SOFTWARE\Epic Games\Unreal Engine\Builds' -ErrorAction SilentlyContinue
if ($regB) { $regB.PSObject.Properties | Where-Object { $_.Name -notmatch '^PS' } | ForEach-Object { Log "UE Build $($_.Name) -> $($_.Value)" } }
Log "Git: $((& 'C:\Program Files\Git\cmd\git.exe' --version) -join '')"
$pyExe = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $pyExe) { $pyExe = 'C:\Users\sunhaoxing1\AppData\Local\Programs\Python\Python313\python.exe' }
Log "PythonExe: $pyExe"
$pyVer = & $pyExe --version 2>&1
Log "Python: $pyVer"

$reportDir = Join-Path $PSScriptRoot '..\reports'
New-Item -ItemType Directory -Path $reportDir -Force | Out-Null
$out | Out-File -FilePath (Join-Path $reportDir 'preflight_latest.txt') -Encoding utf8
