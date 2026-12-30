Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes

function Find-CancelInDialog {
    $root = [System.Windows.Automation.AutomationElement]::RootElement
    $condAll = [System.Windows.Automation.Condition]::TrueCondition
    $els = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $condAll)
    $cancelBtn = $null
    $hasEpicText = $false
    foreach ($el in $els) {
        try {
            $name = $el.Current.Name
            if ($name -and $name.Contains("EpicGamesLauncher")) { $hasEpicText = $true }
            if ($name -eq "取消" -or $name -eq "Cancel") {
                $ctrlType = $el.Current.ControlType.ProgrammaticName
                if ($ctrlType -eq "ControlType.Button") { $cancelBtn = $el }
            }
        } catch {}
    }
    return @{ Cancel = $cancelBtn; HasEpic = $hasEpicText }
}

$bat = 'C:\project\engine\greyline\启动游戏_灰区撤离.bat'
Start-Process -FilePath $bat -WindowStyle Hidden
$t0 = Get-Date
$pidFound = $null
while (((Get-Date) - $t0).TotalSeconds -lt 45) {
    $p = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1
    if ($p) { $pidFound = $p.ProcessId; break }
    Start-Sleep -Seconds 2
}
"Game PID: $pidFound"
$clicked = $false
$reappeared = $false
while (((Get-Date) - $t0).TotalSeconds -lt 75) {
    $r = Find-CancelInDialog
    if ($r.HasEpic) {
        if (-not $clicked -and $r.Cancel) {
            $pat = $r.Cancel.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
            if ($pat) {
                $pat.Invoke()
                $clicked = $true
                "UIA Invoke Cancel succeeded at $([Math]::Round(((Get-Date)-$t0).TotalSeconds,1))s"
                Start-Sleep -Milliseconds 800
            } else {
                "Cancel has no InvokePattern"
            }
        } elseif ($clicked) {
            $reappeared = $true
            "Dialog reappeared after Cancel!"
            Start-Sleep -Seconds 2
        }
    }
    Start-Sleep -Seconds 2
}

$hwnd = (Get-Process -Id $pidFound -ErrorAction SilentlyContinue).MainWindowHandle
if ($hwnd -and $hwnd -ne 0) {
    & 'C:\project\engine\greyline\tools\capture_window_shot.ps1' -Hwnd $hwnd -OutPng 'C:\project\engine\greyline\reports\screenshots\final\00_standalone_launcher_game.png'
}
# WM_CLOSE clean shutdown
Add-Type -Namespace W2 -Name U2 -MemberDefinition '[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool PostMessageW(System.IntPtr h, uint m, System.IntPtr w, System.IntPtr l);'
if ($hwnd) { [W2.U2]::PostMessageW([IntPtr]$hwnd, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null }
for ($i=0; $i -lt 25; $i++) {
    Start-Sleep -Seconds 1
    if (-not (Get-Process -Id $pidFound -ErrorAction SilentlyContinue)) { break }
}
"Closed clean: $(-not [bool](Get-Process -Id $pidFound -ErrorAction SilentlyContinue))"
Start-Sleep -Seconds 3
$rEnd = Find-CancelInDialog
"Summary: clickedCancel=$clicked reappeared=$reappeared leftoverDialog=$($rEnd.HasEpic)"
