import os, sys, time, datetime, subprocess, ctypes
from ctypes import wintypes

ROOT = r"C:\project\engine\greyline"
LOGDIR = os.path.join(ROOT, "Saved", "Logs")
os.makedirs(LOGDIR, exist_ok=True)
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
uelog = os.path.join(LOGDIR, "editor_pfix_" + ts + ".log")
wlog = os.path.join(LOGDIR, "patch_bt_" + ts + ".log")

ue = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
uproj = os.path.join(ROOT, "Greyline.uproject")

args = [ue, uproj, "-ModelContextProtocolPort=8000", "-nosplash", "-log", f"-abslog={uelog}"]

# 先启动看门狗（它会自动捕捉新出现的 UnrealEditor / ShaderCompileWorker 并打 RET）
wf = open(wlog, "w", buffering=1)
wp = subprocess.Popen(
    [os.path.join(ROOT, "tools", "PatchBacktracer.exe")],
    stdout=wf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
    creationflags=0x00000008 | 0x00000200, close_fds=True
)

p = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                     creationflags=0x00000008 | 0x00000200, close_fds=True)
print(f"UE launched pid={p.pid} log={uelog} watcher={wp.pid}", flush=True)

txt = ""
for i in range(75):
    time.sleep(4)
    alive = False
    ph = ctypes.windll.kernel32.OpenProcess(0x1000, False, p.pid)
    if ph:
        code = wintypes.DWORD()
        ctypes.windll.kernel32.GetExitCodeProcess(ctypes.c_void_p(ph), ctypes.byref(code))
        alive = (code.value == 259)
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(ph))
    tail = ""
    mcp_up = False
    if os.path.exists(uelog):
        try:
            with open(uelog, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            tail = " | ".join(txt.splitlines()[-3:])
            mcp_up = "Starting MCP server on port 8000" in txt
        except Exception as e:
            tail = str(e)
    print(f"[{4*(i+1)}s] alive={alive} tail={tail[-240:]}", flush=True)
    if not alive:
        print("UE EXITED EARLY!", flush=True)
        break
    if mcp_up:
        print("MCP_UP_OK", flush=True)
        break

try:
    print("=== Watcher log ===", flush=True)
    print(open(wlog, encoding="utf-8", errors="ignore").read()[:3000], flush=True)
except Exception:
    pass
