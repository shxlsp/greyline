import ctypes, subprocess, time, json
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
u32.FindWindowW.restype = wintypes.HWND
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
u32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]

def find_fw():
    return u32.FindWindowW("Shell_SystemDialog", "Windows 安全中心") or 0

def run_uia(hwnd):
    out = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", r"C:\project\engine\greyline\tools\uia_click_cancel.ps1", "-Hwnd", str(hwnd)],
        capture_output=True, text=True, timeout=20
    ).stdout.strip()
    return out

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

def launch_game():
    subprocess.run(["cmd.exe", "/c", r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    t0 = time.time()
    pid = None
    while time.time() - t0 < 45:
        out = ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)")
        if out.strip().isdigit():
            pid = int(out.strip()); break
        time.sleep(1)
    return pid, t0

def close_game(pid, hwnd):
    if hwnd:
        u32.PostMessageW(hwnd, 0x0010, 0, 0)
    for _ in range(25):
        time.sleep(1)
        if ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "DEAD":
            return True
    return False

res = {"launch1": {}, "launch2": {}}
# 先清理可能遗留的测试游戏进程
for _ in range(3):
    pids = ps("(Get-Process UnrealEditor -ErrorAction SilentlyContinue).Id -join ','")
    if not pids.strip():
        break
    for x in pids.split(","):
        if x.strip().isdigit():
            hh = int(ps(f"(Get-Process -Id {x.strip()} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
            if hh:
                u32.PostMessageW(hh, 0x0010, 0, 0)
    time.sleep(3)
# ---- 第一次启动：找弹窗并点击取消 ----
pid, t0 = launch_game()
res["launch1"]["pid"] = pid
clicked = False
fw_seen = False
while time.time() - t0 < 60:
    h = find_fw()
    if h:
        fw_seen = True
        r = run_uia(h)
        res["launch1"]["uia_out"] = r
        print("UIA out:", r, flush=True)
        time.sleep(1.0)
        if find_fw() == 0:
            clicked = True
            break
        else:
            # 兜底：直接按弹窗矩形比例点击“取消”按钮中心
            rect = wintypes.RECT()
            u32.GetWindowRect(h, ctypes.byref(rect))
            bx = int(rect.left + (rect.right - rect.left) * 0.725)
            by = int(rect.top + (rect.bottom - rect.top) * 0.82)
            u32.SetCursorPos(bx, by)
            time.sleep(0.15)
            u32.mouse_event(0x0002, 0, 0, 0, 0)  # LEFTDOWN
            time.sleep(0.06)
            u32.mouse_event(0x0004, 0, 0, 0, 0)  # LEFTUP
            time.sleep(1.2)
            res["launch1"]["fallback_mouse_click_at"] = [bx, by]
            if find_fw() == 0:
                clicked = True
                break
    time.sleep(1.0)

res["launch1"]["fw_seen"] = fw_seen
res["launch1"]["dismissed"] = clicked
# 继续观察 35 秒看是否再弹
reappear1 = False
t_rem_end = time.time() + 35
while time.time() < t_rem_end:
    if find_fw():
        reappear1 = True
        break
    time.sleep(1)
res["launch1"]["reappear_same_session"] = reappear1
hwnd1 = int(ps(f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {hwnd1} -OutPng "C:\\project\\engine\\greyline\\reports\\screenshots\\final\\00_standalone_after_cancel_1.png"'), flush=True)
res["launch1"]["closed_clean"] = close_game(pid, hwnd1)
time.sleep(2)

# ---- 第二次启动：验证永久不再弹 ----
pid2, t02 = launch_game()
res["launch2"]["pid"] = pid2
reappear2 = False
alive_secs = 0
while time.time() - t02 < 78:
    if find_fw():
        reappear2 = True
        res["launch2"]["fw_at_sec"] = round(time.time() - t02, 1)
    time.sleep(1)
    alive_secs = time.time() - t02
res["launch2"]["fw_ever_appeared_78s"] = reappear2
res["launch2"]["alive_at_78s"] = ps(f"if (Get-Process -Id {pid2} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "ALIVE"
hwnd2 = int(ps(f"(Get-Process -Id {pid2} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
out_png2 = r"C:\project\engine\greyline\reports\screenshots\final\00_standalone_launcher_game.png"
print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {hwnd2} -OutPng "{out_png2}"'), flush=True)
res["launch2"]["closed_clean"] = close_game(pid2, hwnd2)
res["launch2"]["profile_clean"] = '"credits":450000' in open(r"C:\project\engine\greyline\Saved\GreylineProfile.json", encoding="utf-8").read()

print(json.dumps(res, ensure_ascii=False, indent=2), flush=True)
json.dump(res, open(r"C:\project\engine\greyline\reports\qa_standalone_launcher.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
