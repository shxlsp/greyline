param([Parameter(Mandatory=$true)][long]$Hwnd, [Parameter(Mandatory=$true)][string]$OutPng)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class WinCap {
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hWnd, ref POINT lpPoint);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
    public struct POINT { public int X; public int Y; }
}
"@
$h = [IntPtr]$Hwnd
[WinCap]::ShowWindow($h, 9) | Out-Null
[WinCap]::SetWindowPos($h, [IntPtr](-1), 80, 40, 0, 0, 0x0041) | Out-Null  # HWND_TOPMOST, NOMOVE|NOSIZE|NOACTIVATE
[WinCap]::SetWindowPos($h, [IntPtr](-2), 80, 40, 0, 0, 0x0041) | Out-Null  # HWND_NOTOPMOST
Start-Sleep -Milliseconds 600
$r = New-Object WinCap+RECT
[WinCap]::GetClientRect($h, [ref]$r) | Out-Null
$p = New-Object WinCap+POINT
$p.X = 0; $p.Y = 0
[WinCap]::ClientToScreen($h, [ref]$p) | Out-Null
$w = $r.Right - $r.Left
$ht = $r.Bottom - $r.Top
$bmp = New-Object System.Drawing.Bitmap($w, $ht)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($p.X, $p.Y, 0, 0, (New-Object System.Drawing.Size($w, $ht)))
$bmp.Save($OutPng, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "Saved $OutPng ($w x $ht)"
