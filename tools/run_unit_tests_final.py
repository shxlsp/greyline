import subprocess, time, os, sys

exe = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
proj = r"C:\project\engine\greyline\Greyline.uproject"
log = r"C:\project\engine\greyline\Saved\Logs\unit_test_final.log"
if os.path.exists(log):
    os.remove(log)

# 确认看门狗在跑（PatchBacktracer 已在后台守护 UnrealEditor-Cmd.exe）
wd_running = subprocess.run(["powershell", "-NoProfile", "-Command", "if (Get-Process PatchBacktracer -ErrorAction SilentlyContinue) { 'YES' } else { 'NO' }"], capture_output=True, text=True).stdout.strip()
print("Watchdog running:", wd_running, flush=True)
if wd_running != "YES":
    subprocess.Popen([r"C:\project\engine\greyline\tools\PatchBacktracer.exe"], creationflags=0x00000008 | 0x00000200, close_fds=True)
    time.sleep(2)

args = [
    exe, proj,
    '-ExecCmds=Automation RunTests Greyline',
    '-TestExit=Automation Test Queue Empty',
    '-unattended', '-nullRHI', '-nosplash', '-nosound',
    '-abslog=' + log
]
print("Launching unit tests...", flush=True)
t0 = time.time()
proc = subprocess.Popen(args, creationflags=0x00000008 | 0x00000200, close_fds=True)
try:
    rc = proc.wait(timeout=220)
except subprocess.TimeoutExpired:
    print("Unit test timed out; terminating test proc via TerminateProcess", flush=True)
    import ctypes
    h = ctypes.windll.kernel32.OpenProcess(0x0001, False, proc.pid)
    ctypes.windll.kernel32.TerminateProcess(h, 1)
    ctypes.windll.kernel32.CloseHandle(h)
    rc = -999
print("Unit test exit code:", rc, "elapsed:", round(time.time() - t0, 1), "s", flush=True)
if os.path.exists(log):
    txt = open(log, encoding="utf-8", errors="ignore").read()
    for line in txt.splitlines():
        if "Test Completed" in line or "Automation Test Queue" in line or "Found 0 tests" in line:
            print(line, flush=True)
