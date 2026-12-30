import ctypes, subprocess, time, json
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.EnumWindows.argtypes = [ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM), wintypes.LPARAM]
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.IsWindowVisible.argtypes = [wintypes.HWND]
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

CB = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

def visible_shell_dialogs():
    res = []
    def cb(h, l):
        if u32.IsWindowVisible(h):
            c = ctypes.create_unicode_buffer(128)
            u32.GetClassNameW(h, c, 128)
            if c.value == "Shell_SystemDialog":
                t = ctypes.create_unicode_buffer(256)
                u32.GetWindowTextW(h, t, 256)
                res.append((h, t.value))
        return True
    u32.EnumWindows(CB(cb), 0)
    return res

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

# 1. 关闭所有可见的 Shell_SystemDialog 通知（清空通知队列）
for i in range(15):
    ds = visible_shell_dialogs()
    if not ds:
        break
    print(f"Round {i} closing {len(ds)} Shell_SystemDialog: {ds}", flush=True)
    for h, _ in ds:
        u32.PostMessageW(h, 0x0010, 0, 0)  # WM_CLOSE
    time.sleep(1.0)
print("Remaining visible Shell_SystemDialog before launch:", len(visible_shell_dialogs()), flush=True)

# 2. 关闭残留 CrashReportClientEditor 窗口（温和 WM_CLOSE，不强杀）
pids_crc = ps("(Get-Process CrashReportClientEditor -ErrorAction SilentlyContinue).Id -join ','")
for x in pids_crc.split(","):
    if x.strip().isdigit():
        h = int(ps(f"(Get-Process -Id {x.strip()} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
        if h:
            u32.PostMessageW(h, 0x0010, 0, 0)
time.sleep(3)

# 3. 启动游戏并全程检测可见系统弹窗
subprocess.run(["cmd.exe", "/c", r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
t0 = time.time()
pid = None
while time.time() - t0 < 40:
    out = ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)")
    if out.strip().isdigit():
        pid = int(out.strip()); break
    time.sleep(1.5)

seen_dialogs = []
while time.time() - t0 < 80:
    ds = visible_shell_dialogs()
    if ds and not seen_dialogs:
        seen_dialogs = ds
        # 如果启动过程中又有积压通知弹出，关闭它并记录
        for h, _ in ds:
            u32.PostMessageW(h, 0x0010, 0, 0)
    time.sleep(0.8)

alive = ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "ALIVE"
hwnd = int(ps(f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
out_png = r"C:\project\engine\greyline\reports\screenshots\final\00_standalone_launcher_game.png"
print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {hwnd} -OutPng "{out_png}"'), flush=True)
u32.PostMessageW(hwnd, 0x0010, 0, 0)
closed = False
for _ in range(25):
    time.sleep(1)
    if ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "DEAD":
        closed = True
        break

res = {"pid": pid, "alive_at_80s": alive, "dialogs_popped_and_closed": seen_dialogs, "visible_dialogs_at_capture": len(visible_shell_dialogs()), "closed_clean": closed,
       "profile_clean": '"credits":450000' in open(r"C:\project\engine\greyline\Saved\GreylineProfile.json", encoding="utf-8").read()}
print(json.dumps(res, ensure_ascii=False), flush=True)
json.dump(res, open(r"C:\project\engine\greyline\reports\qa_standalone_launcher.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
