import os, subprocess, time, datetime

ROOT = r"C:\project\engine\greyline"
LOGDIR = os.path.join(ROOT, "Saved", "Logs")
os.makedirs(LOGDIR, exist_ok=True)
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
uelog = os.path.join(LOGDIR, "editor_notrace_" + ts + ".log")
wlog = os.path.join(LOGDIR, "disable_modtrace_" + ts + ".log")

ue = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
uproj = os.path.join(ROOT, "Greyline.uproject")

DETACHED = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
flags = DETACHED | CREATE_NEW_PROCESS_GROUP

# 用 cmd start 启动，让 UE 脱离当前 PowerShell 进程树（避免沙箱句柄/控制台继承异常）
cmd_ue = f'start "" "{ue}" "{uproj}" -ModelContextProtocolPort=8000 -nosplash -log -abslog="{uelog}"'
subprocess.run(["cmd.exe", "/c", cmd_ue], cwd=ROOT)

# 找到最新启动的 UnrealEditor PID
import ctypes
from ctypes import wintypes

def find_ue_pid():
    # 用 wmic / powershell 太重，直接用 CreateToolhelp32Snapshot
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    class PE32(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    pe = PE32(); pe.dwSize = ctypes.sizeof(PE32)
    pids = []
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PE32)]
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PE32)]
    if k32.Process32FirstW(snap, ctypes.byref(pe)):
        while True:
            if pe.szExeFile.lower() == "unrealeditor.exe":
                pids.append(pe.th32ProcessID)
            if not k32.Process32NextW(snap, ctypes.byref(pe)):
                break
    k32.CloseHandle(ctypes.wintypes.HANDLE(snap))
    return pids

ue_pid = None
t0 = time.time()
while time.time() - t0 < 30:
    pids = find_ue_pid()
    if pids:
        ue_pid = pids[0]
        break
    time.sleep(0.5)

print("UE PID =", ue_pid, "log =", uelog, flush=True)
if not ue_pid:
    raise SystemExit(2)

wf = open(wlog, "w")
wp = subprocess.Popen(
    [os.path.join(ROOT, "tools", "DisableModuleTrace.exe"), str(ue_pid)],
    stdout=wf, stderr=subprocess.STDOUT, creationflags=flags, close_fds=True
)
print("Watchdog PID =", wp.pid, "wlog =", wlog, flush=True)

# 监控最多 240 秒，看是否越过 RHI 检查并启动 MCP
last_size = -1
for i in range(80):
    time.sleep(3)
    alive = False
    # 检查进程是否还在
    ph = ctypes.windll.kernel32.OpenProcess(0x1000, False, ue_pid)  # QUERY_LIMITED_INFORMATION
    if ph:
        code = wintypes.DWORD()
        ctypes.windll.kernel32.GetExitCodeProcess(ctypes.c_void_p(ph), ctypes.byref(code))
        alive = (code.value == 259)  # STILL_ACTIVE
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(ph))
    tail = ""
    if os.path.exists(uelog):
        try:
            with open(uelog, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            tail = "".join(lines[-4:]).strip().replace("\n", " | ")
        except Exception as e:
            tail = str(e)
    print(f"[{int(time.time()-t0)}s] alive={alive} {tail[-260:]}", flush=True)
    if not alive:
        print("UE EXITED! Watchdog log:", flush=True)
        try:
            print(open(wlog).read(), flush=True)
        except Exception:
            pass
        break
    if "Starting MCP server on port 8000" in (open(uelog, encoding="utf-8", errors="ignore").read() if os.path.exists(uelog) else ""):
        print("SUCCESS: MCP server started! UE survived RHI!", flush=True)
        break
