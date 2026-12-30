import ctypes, time, subprocess, sys
from ctypes import wintypes
u = ctypes.windll.user32

out = subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id) -join ','"]).decode().strip()
pids = [int(x) for x in out.split(",") if x.strip()]
print("UnrealEditor pids:", pids, flush=True)
if not pids:
    sys.exit(0)

wins = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
def cb(hwnd, lParam):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value in pids and u.IsWindowVisible(hwnd):
        cbuf = ctypes.create_unicode_buffer(256); u.GetClassNameW(hwnd, cbuf, 256)
        tbuf = ctypes.create_unicode_buffer(512); u.GetWindowTextW(hwnd, tbuf, 512)
        if cbuf.value == "UnrealWindow":
            wins.append((hwnd, tbuf.value))
    return True

u.EnumWindows(cb, 0)
for hwnd, title in wins:
    u.PostMessageW(hwnd, 0x0010, 0, 0)
    print("WM_CLOSE ->", hwnd, title, flush=True)

for _ in range(25):
    time.sleep(1)
    still = subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor -ErrorAction SilentlyContinue | Measure-Object).Count"]).decode().strip()
    if still == "0":
        print("All UnrealEditor exited cleanly.", flush=True)
        sys.exit(0)
print("Still running count after 25s; listing windows again:", flush=True)
u.EnumWindows(cb, 0)
print("Remaining UnrealWindows:", wins, flush=True)
