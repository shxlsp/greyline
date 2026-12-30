import ctypes, subprocess, time, json
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.EnumWindows.argtypes = [ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM), wintypes.LPARAM]
u32.EnumWindows.restype = ctypes.c_bool
u32.EnumChildWindows.argtypes = [wintypes.HWND, ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM), wintypes.LPARAM]
u32.EnumChildWindows.restype = ctypes.c_bool
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u32.IsWindowVisible.argtypes = [wintypes.HWND]
u32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.SendMessageW.restype = ctypes.c_longlong
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

CB = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

def get_text(h):
    buf = ctypes.create_unicode_buffer(512)
    u32.GetWindowTextW(h, buf, 512)
    return buf.value

def get_cls(h):
    buf = ctypes.create_unicode_buffer(128)
    u32.GetClassNameW(h, buf, 128)
    return buf.value

def list_top_windows():
    out = []
    def cb(h, l):
        out.append(h)
        return True
    u32.EnumWindows(CB(cb), 0)
    return out

def find_epic_fw_dialog():
    for h in list_top_windows():
        if not u32.IsWindowVisible(h):
            continue
        if get_cls(h) != "#32770":
            continue
        texts = []
        btns = []
        def ccb(ch, l):
            cls = get_cls(ch)
            t = get_text(ch)
            texts.append(t)
            if cls == "Button" and t:
                btns.append((ch, t))
            return True
        u32.EnumChildWindows(h, CB(ccb), 0)
        joined = " ".join(texts)
        if "EpicGamesLauncher" in joined:
            cancel_btn = None
            for bh, bt in btns:
                # 取消按钮（不点允许，避免改动网络放行规则）
                if "取消" in bt or bt == "Cancel":
                    cancel_btn = bh
                    break
            return h, btns, cancel_btn
    return None

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

bat = r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"
subprocess.run(["cmd.exe", "/c", bat], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)

t0 = time.time()
pid = None
while time.time() - t0 < 45:
    out = ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)")
    if out.strip().isdigit():
        pid = int(out.strip())
        break
    time.sleep(2)
print("Game PID:", pid, flush=True)

res = {"pid": pid, "clicked_cancel_at": None, "reappeared_after_cancel": False}
seen_cancel_once = False
while time.time() - t0 < 85:
    found = find_epic_fw_dialog()
    if found:
        dh, btns, cb = found
        if cb and not seen_cancel_once:
            # 点击“取消”，让 Windows 防火墙永久记录阻止 EpicGamesLauncher 入站监听
            u32.SendMessageW(cb, 0x00F5, 0, 0)  # BM_CLICK
            seen_cancel_once = True
            res["clicked_cancel_at"] = round(time.time() - t0, 1)
            res["btn_texts"] = [b[1] for b in btns]
            print("Clicked Cancel on EpicGamesLauncher firewall dialog at", res["clicked_cancel_at"], flush=True)
        elif seen_cancel_once:
            res["reappeared_after_cancel"] = True
            print("Dialog reappeared after cancel! hwnd=", dh, flush=True)
            time.sleep(1)
    time.sleep(1.0)

# 检查存活与截屏
alive = ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "ALIVE"
res["alive_at_85s"] = alive
hwnd = int(ps(f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).MainWindowHandle").strip() or 0)
out_png = r"C:\project\engine\greyline\reports\screenshots\final\00_standalone_launcher_game.png"
print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {hwnd} -OutPng "{out_png}"'), flush=True)

# 关闭游戏并再观察 5 秒确认桌面无弹窗残留
u32.PostMessageW(hwnd, 0x0010, 0, 0)
closed = False
for _ in range(25):
    time.sleep(1)
    if ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "DEAD":
        closed = True
        break
time.sleep(3)
res["closed_clean"] = closed
res["leftover_fw_dialog_after_close"] = find_epic_fw_dialog() is not None
res["profile_clean"] = '"credits":450000' in open(r"C:\project\engine\greyline\Saved\GreylineProfile.json", encoding="utf-8").read()
print(json.dumps(res, ensure_ascii=False), flush=True)
json.dump(res, open(r"C:\project\engine\greyline\reports\qa_standalone_launcher.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
