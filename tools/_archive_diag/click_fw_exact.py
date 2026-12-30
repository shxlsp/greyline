import ctypes, subprocess, time, json
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.WindowFromPoint.argtypes = [wintypes.POINT]
u32.WindowFromPoint.restype = wintypes.HWND
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
u32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]

def cls_of(h):
    if not h: return ""
    b = ctypes.create_unicode_buffer(64)
    u32.GetClassNameW(h, b, 64)
    return b.value

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

# 确保开始前无残留游戏
for p in (ps("(Get-Process UnrealEditor -ErrorAction SilentlyContinue).Id -join ','") or "").split(","):
    if p.strip().isdigit():
        hh = int(ps(f"(Get-Process -Id {p.strip()} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
        if hh: u32.PostMessageW(hh, 0x0010, 0, 0)
time.sleep(2)

subprocess.run(["cmd.exe", "/c", r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
t0 = time.time()
pid = None
ghwnd = 0
while time.time() - t0 < 45:
    out = ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)")
    if out.strip().isdigit():
        pid = int(out.strip())
        ghwnd = int(ps(f"(Get-Process -Id {pid}).MainWindowHandle").strip() or 0)
        if ghwnd:
            break
    time.sleep(1.5)

res = {"pid": pid, "click_attempts": 0, "dismissed": False}
# 等待对话框浮现在屏幕上（WindowFromPoint 探中心点）
found_h = 0
while time.time() - t0 < 75 and not found_h:
    pt = wintypes.POINT(0, 0)
    u32.ClientToScreen(ghwnd, ctypes.byref(pt))
    h = u32.WindowFromPoint(wintypes.POINT(pt.x + 1180, pt.y + 600))
    if cls_of(h) == "Shell_SystemDialog":
        found_h = h
        break
    time.sleep(1.0)

res["found_h"] = found_h
if found_h:
    for attempt in range(4):
        r = wintypes.RECT()
        ok = u32.GetWindowRect(found_h, ctypes.byref(r))
        w, ht = r.right - r.left, r.bottom - r.top
        res[f"rect_{attempt}"] = [r.left, r.top, r.right, r.bottom, bool(ok)]
        if w < 200 or ht < 200:
            time.sleep(1.5)
            continue
        # 取消按钮位置（矩形内相对坐标 0.725, 0.824）
        bx_s = int(r.left + w * 0.725)
        by_s = int(r.top + ht * 0.824)
        cx, cy = int(w * 0.725), int(ht * 0.824)
        lparam = (cy << 16) | (cx & 0xFFFF)
        # 方式1：窗口消息点击
        u32.PostMessageW(found_h, 0x0201, 1, lparam)  # WM_LBUTTONDOWN
        time.sleep(0.08)
        u32.PostMessageW(found_h, 0x0202, 0, lparam)  # WM_LBUTTONUP
        time.sleep(1.2)
        res["click_attempts"] += 1
        # 检查弹窗位置是否已不再由 Shell_SystemDialog 占据（注意游戏背景盖住原位置属正常，只要不再是 Shell_SystemDialog 即消失）
        h_after = u32.WindowFromPoint(wintypes.POINT(bx_s, by_s))
        if cls_of(h_after) != "Shell_SystemDialog":
            res["dismissed"] = True
            res["method"] = "WM_LBUTTON"
            break
        # 方式2：真实坐标 SetCursorPos + mouse_event
        u32.SetCursorPos(bx_s, by_s)
        time.sleep(0.2)
        u32.mouse_event(0x0002, 0, 0, 0, 0)
        time.sleep(0.08)
        u32.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(1.5)
        h_after2 = u32.WindowFromPoint(wintypes.POINT(bx_s, by_s))
        if cls_of(h_after2) != "Shell_SystemDialog":
            res["dismissed"] = True
            res["method"] = "SetCursorPos_mouse_event"
            break

# 点完后再持续观察 35 秒，检查窗口中心上方是否还有 Shell_SystemDialog
reappear = False
t_end = time.time() + 35
while time.time() < t_end:
    pt = wintypes.POINT(0, 0)
    u32.ClientToScreen(ghwnd, ctypes.byref(pt))
    h = u32.WindowFromPoint(wintypes.POINT(pt.x + 1180, pt.y + 600))
    if cls_of(h) == "Shell_SystemDialog":
        reappear = True
        break
    time.sleep(1.0)
res["reappear_after_dismiss"] = reappear

# 用 PrintWindow (PW_RENDERFULLCONTENT=2) 抓游戏自身像素
def capture_printwindow(hwnd, out_png):
    import subprocess as sp
    script = r'''
param([long]$Hwnd, [string]$OutPng)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PW {
    [DllImport("user32.dll")] public static extern bool GetClientRect(System.IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(System.IntPtr h, System.IntPtr hdc, uint flags);
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@
$h = [IntPtr]$Hwnd
$r = New-Object PW+RECT
[PW]::GetClientRect($h, [ref]$r) | Out-Null
$w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
$bmp = New-Object System.Drawing.Bitmap($w, $ht)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
$ok = [PW]::PrintWindow($h, $hdc, 2)
$g.ReleaseHdc($hdc)
$bmp.Save($OutPng, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "PrintWindow ok=$ok ($w x $ht)"
'''
    res_pw = sp.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], capture_output=True, text=True)
    return (res_pw.stdout or res_pw.stderr).strip()

pw_png = r"C:\project\engine\greyline\reports\screenshots\final\00_standalone_launcher_game.png"
res["printwindow_out"] = capture_printwindow(ghwnd, pw_png)
print(json.dumps(res, ensure_ascii=False), flush=True)
u32.PostMessageW(ghwnd, 0x0010, 0, 0)
for _ in range(25):
    time.sleep(1)
    if ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "DEAD":
        break
res["closed_clean"] = ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "DEAD"
res["profile_clean"] = '"credits":450000' in open(r"C:\project\engine\greyline\Saved\GreylineProfile.json", encoding="utf-8").read()
print("FINAL:", json.dumps(res, ensure_ascii=False), flush=True)
json.dump(res, open(r"C:\project\engine\greyline\reports\qa_standalone_launcher.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
