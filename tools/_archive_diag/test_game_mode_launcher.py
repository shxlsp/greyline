import subprocess, time, ctypes, os, json
from ctypes import wintypes

bat = r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"
log = r"C:\project\engine\greyline\Saved\Logs\standalone_game_test.log"

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout.strip()

# 确保测试前没有其它 Unreal 实例
running = ps("Get-Process UnrealEditor -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count")
print("UnrealEditor count before test:", running, flush=True)

# 用 cmd /c 执行用户双击的 bat（stdin/stdout/stderr 全部用 DEVNULL，避免子进程继承管道导致 EOF 等待）
subprocess.run(["cmd.exe", "/c", bat], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
print("BAT executed.", flush=True)

# 找到命令行带 -game 的 UnrealEditor PID
pid = None
t0 = time.time()
while time.time() - t0 < 45:
    out = ps("(Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*-game*' } | Select-Object -First 1 -ExpandProperty ProcessId)")
    if out.strip().isdigit():
        pid = int(out.strip())
        break
    time.sleep(2)

res = {"game_pid": pid, "firewall_popup_seen": False}

def has_firewall_popup():
    out = ps("Get-Process | Where-Object { $_.MainWindowTitle -match '是否允许|防火墙' } | Select-Object -ExpandProperty MainWindowTitle")
    return bool(out.strip())

if has_firewall_popup():
    res["firewall_popup_seen"] = True
if not pid:
    print("FAILED to find -game process!", flush=True)
    raise SystemExit(2)

# 等窗口出现并记录句柄
def find_main_hwnd(p_id):
    out = ps(f"(Get-Process -Id {p_id} -ErrorAction SilentlyContinue).MainWindowHandle")
    return int(out.strip()) if out.strip().isdigit() else 0

hwnd = 0
while time.time() - t0 < 60 and hwnd == 0:
    hwnd = find_main_hwnd(pid)
    if hwnd == 0: time.sleep(2)
res["hwnd"] = hwnd
print("Game PID:", pid, "HWND:", hwnd, flush=True)

# 检查 30s、60s、80s 存活状态（跨过约 60s 崩溃雷区）
checkpoints = []
for target in (25, 50, 82):
    wait = target - (time.time() - t0)
    if wait > 0: time.sleep(wait)
    alive = ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}")
    hwnd_now = find_main_hwnd(pid)
    title = ps(f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).MainWindowTitle")
    cp = {"t_sec": round(time.time() - t0, 1), "alive": alive == "ALIVE", "hwnd": hwnd_now, "title": title}
    if has_firewall_popup():
        res["firewall_popup_seen"] = True
    checkpoints.append(cp)
    print("Checkpoint:", cp, flush=True)
    if alive == "ALIVE" and target == 50:
        p50 = r"C:\project\engine\greyline\reports\screenshots\final\00_standalone_50s.png"
        print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {hwnd_now} -OutPng "{p50}"'), flush=True)
res["checkpoints"] = checkpoints

# 80s 终态抓图
out_png = r"C:\project\engine\greyline\reports\screenshots\final\00_standalone_launcher_game.png"
hwnd_now = find_main_hwnd(pid) or hwnd
print(ps(f'& "C:\\project\\engine\\greyline\\tools\\capture_window_shot.ps1" -Hwnd {hwnd_now} -OutPng "{out_png}"'), flush=True)

# 干净 WM_CLOSE 关闭测试实例（不留给用户后台测试窗）
WM_CLOSE = 0x0010
ctypes.windll.user32.PostMessageW(hwnd_now, WM_CLOSE, 0, 0)
closed_clean = False
for _ in range(25):
    time.sleep(1)
    alive = ps(f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}")
    if alive == "DEAD":
        closed_clean = True
        break
res["closed_clean_by_wmclose"] = closed_clean
res["closed_in_sec"] = round(time.time() - t0, 1)
print("Closed cleanly via WM_CLOSE:", closed_clean, flush=True)

prof_txt = open(r"C:\project\engine\greyline\Saved\GreylineProfile.json", encoding="utf-8").read()
res["profile_clean_450k"] = ('"credits":450000' in prof_txt and '"total_extracts":0' in prof_txt)
print("Profile clean after -game run:", res["profile_clean_450k"], flush=True)
json.dump(res, open(r"C:\project\engine\greyline\reports\qa_standalone_launcher.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
