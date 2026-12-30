param([Parameter(Mandatory=$true)][long]$Hwnd)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$el = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$Hwnd)
if (-not $el) { Write-Output "NO_ROOT_EL"; exit 1 }
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
$btns = $el.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
$cancelText = ([char]0x53D6) + ([char]0x6D88)
Write-Output "BTN_COUNT=$($btns.Count)"
foreach ($b in $btns) {
    $nm = $b.Current.Name
    Write-Output ("BTN_NAME_LEN=" + $nm.Length + " RECT=" + $b.Current.BoundingRectangle.ToString())
    if ($nm -eq $cancelText -or $nm -eq "Cancel") {
        $pat = $b.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        if ($pat) {
            $pat.Invoke()
            Write-Output "INVOKED_OK"
            exit 0
        }
    }
}
Write-Output "NOT_INVOKED"
