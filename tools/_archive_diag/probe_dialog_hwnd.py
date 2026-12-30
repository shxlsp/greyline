import ctypes, subprocess, time, json
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.WindowFromPoint.argtypes = [wintypes.POINT]
u32.WindowFromPoint.restype = wintypes.HWND
u32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
u32.GetAncestor.restype = wintypes.HWND
u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
u32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.EnumChildWindows.argtypes = [wintypes.HWND, ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM), wintypes.LPARAM]

def info(h):
    t = ctypes.create_unicode_buffer(256); u32.GetWindowTextW(h, t, 256)
    c = ctypes.create_unicode_buffer(128); u32.GetClassNameW(h, c, 128)
    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    r = wintypes.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
    return {"hwnd": h, "cls": c.value, "title": t.value, "pid": pid.value, "rect": [r.left, r.top, r.right, r.bottom]}

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

subprocess.run(["cmd.exe", "/c", r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
time.sleep(32)

pid = int(ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)").strip())
ghwnd = int(ps(f"(Get-Process -Id {pid}).MainWindowHandle").strip())
pt = wintypes.POINT(0, 0)
u32.ClientToScreen(ghwnd, ctypes.byref(pt))
print("Client origin on screen:", pt.x, pt.y, flush=True)

# 对话框在客户端图像中的位置约 (960..1410, 410..805)，取消按钮约 (1260..1390, 775..808)
for name, cx, cy in [("dialog_center", 1180, 600), ("cancel_btn", 1295, 792), ("allow_btn", 1085, 792), ("body_text", 1080, 600)]:
    sx, sy = pt.x + cx, pt.y + cy
    h = u32.WindowFromPoint(wintypes.POINT(sx, sy))
    root = u32.GetAncestor(h, 2)  # GA_ROOT
    owner = u32.GetAncestor(h, 1)  # GA_OWNER? GA_OWNER=4, GA_PARENT=1
    owner4 = u32.GetAncestor(h, 4)
    print(name, "WindowFromPoint:", info(h), flush=True)
    print("   root:", info(root), "parent:", info(owner), "owner4:", info(owner4), flush=True)

# 尝试对所有带 Epic 字样的子窗口树按钮做枚举并打印（从 root 顶层句柄枚举子窗口）
root = u32.GetAncestor(ghwnd, 2)
child_dump = []
def ccb(ch, l):
    d = info(ch)
    if d["title"] or d["cls"] in ("Button", "#32770", "DirectUIHWND"):
        child_dump.append(d)
    return True
u32.EnumChildWindows(root, ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(ccb), 0)
print("Non-empty child controls count:", len(child_dump), flush=True)
for d in child_dump[:25]:
    print("  child:", d, flush=True)

# 抓当前桌面截图留证
print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {ghwnd} -OutPng "C:\\project\\engine\\greyline\\reports\\screenshots\\final\\diag_probe.png"'), flush=True)

# 干净关闭游戏
u32.PostMessageW(ghwnd, 0x0010, 0, 0)
time.sleep(6)
print("Game still running after WM_CLOSE:", ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'YES' }} else {{ 'NO' }}"), flush=True)
