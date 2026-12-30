import ctypes, os, subprocess, time

# 1. 写纯 ASCII + 单行 if + CRLF 的批处理文件
bat = r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"
lines = [
    "@echo off",
    'REM Greyline one-click launcher (UE5 standalone game window)',
    'tasklist /FI "IMAGENAME eq PatchBacktracer.exe" | find /I "PatchBacktracer.exe" >nul',
    'if errorlevel 1 start "GreylineWatchdog" /min "C:\\project\\engine\\greyline\\tools\\PatchBacktracer.exe"',
    'start "GreylineGame" "C:\\Program Files\\Epic Games\\UE_5.9\\Engine\\Binaries\\Win64\\UnrealEditor.exe" "C:\\project\\engine\\greyline\\Greyline.uproject" L_GreylinePort -game -windowed -ResX=1920 -ResY=1080 -WinX=80 -WinY=40',
    "exit /b 0",
    ""
]
raw = "\r\n".join(lines).encode("ascii")
with open(bat, "wb") as f:
    f.write(raw)
with open(bat, "rb") as f:
    check = f.read()
assert b"\r\n" in check and b"\n" not in check.replace(b"\r\n", b"")
print("BAT written CRLF ASCII OK, bytes:", len(check), flush=True)

# 2. 清理我们自己的旧僵尸测试进程（指定 PID 精确清理）
k32 = ctypes.windll.kernel32
def term(pid):
    h = k32.OpenProcess(0x0001, False, int(pid))
    if h:
        k32.TerminateProcess(h, 1)
        k32.CloseHandle(h)

for pid in (56584, 51784):
    term(pid)
time.sleep(0.5)

# 3. 收敛 PatchBacktracer 到 1 个：先全停（仅停我们自己的补丁工具），再以无窗口、DEVNULL 方式拉起唯一 1 个
out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process PatchBacktracer -ErrorAction SilentlyContinue).Id -join ','"], capture_output=True, text=True).stdout.strip()
ids = [int(x) for x in out.split(",") if x.strip().isdigit()]
for pid in ids:
    term(pid)
time.sleep(1.0)
subprocess.Popen([r"C:\project\engine\greyline\tools\PatchBacktracer.exe"],
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                 creationflags=0x00000008 | 0x00000200, close_fds=True)
time.sleep(1.5)
left = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process PatchBacktracer -ErrorAction SilentlyContinue).Count"], capture_output=True, text=True).stdout.strip()
print("Watchdog count after dedupe:", left, flush=True)
