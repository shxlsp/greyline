import ctypes, subprocess, time, json
from ctypes import wintypes

u32 = ctypes.windll.user32
u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
u32.FindWindowW.restype = wintypes.HWND
u32.IsWindowVisible.argtypes = [wintypes.HWND]
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

def visible_fw():
    h = u32.FindWindowW("Shell_SystemDialog", "Windows 安全中心")
    return bool(h and u32.IsWindowVisible(h))

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

subprocess.run(["cmd.exe", "/c", r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
t0 = time.time()
pid = None
while time.time() - t0 < 40:
    out = ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)")
    if out.strip().isdigit():
        pid = int(out.strip()); break
    time.sleep(1.5)

res = {"pid": pid, "visible_fw_seen": False}
while time.time() - t0 < 82:
    if visible_fw():
        res["visible_fw_seen"] = True
    time.sleep(0.8)

res["alive_at_82s"] = ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}") == "ALIVE"
res["epic_launcher_running"] = ps("if (Get-Process EpicGamesLauncher -ErrorAction SilentlyContinue) { 'YES' } else { 'NO' }") == "YES"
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
res["closed_clean"] = closed
res["profile_clean"] = '"credits":450000' in open(r"C:\project\engine\greyline\Saved\GreylineProfile.json", encoding="utf-8").read()
print(json.dumps(res, ensure_ascii=False), flush=True)
json.dump(res, open(r"C:\project\engine\greyline\reports\qa_standalone_launcher.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
