import subprocess, time, os, ctypes, datetime
from ctypes import wintypes

exe = r"C:\project\engine\greyline\Binaries\Win64\Greyline.exe"
work = r"C:\project\engine\greyline"
log_dir = os.path.join(work, "Saved", "Logs")
os.makedirs(log_dir, exist_ok=True)
# Greyline.exe 默认日志 Saved\Logs\Greyline.log（在 exe 目录或 cwd 的 Saved 下，按 uproject 走项目 Saved）
expected_log = os.path.join(work, "Saved", "Logs", "Greyline.log")
old_size = os.path.getsize(expected_log) if os.path.exists(expected_log) else 0

p = subprocess.Popen(
    [exe, "-windowed", "-ResX=1920", "-ResY=1080", "-nosplash", "-log", "-unattended"],
    cwd=work, creationflags=0x00000008 | 0x00000200, close_fds=True
)
print(f"Launched Greyline.exe pid={p.pid} at {datetime.datetime.now().strftime('%H:%M:%S')}", flush=True)

u = ctypes.windll.user32
t0 = time.time()
for sec in (10, 20, 40, 60, 75, 95):
    while time.time() - t0 < sec:
        time.sleep(1)
    alive = (p.poll() is None)
    # 找主窗口
    hwnds = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, lp):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == p.pid and u.IsWindowVisible(hwnd):
            hwnds.append(hwnd)
        return True
    u.EnumWindows(cb, 0)
    log_info = ""
    for lp in [expected_log, os.path.join(os.path.dirname(exe), "Saved", "Logs", "Greyline.log")]:
        if os.path.exists(lp):
            with open(lp, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.read().splitlines()
            log_info = f"{lp} lines={len(lines)} last={lines[-1][:140] if lines else ''}"
            break
    print(f"[t={sec}s] alive={alive} exit={p.poll()} visible_wins={len(hwnds)} log={log_info[:260]}", flush=True)
    if not alive:
        break

# 保存 PID 供后续脚本干净关闭
with open(r"C:\project\engine\greyline\tools\standalone_pid.txt", "w") as f:
    f.write(str(p.pid))

# 抓主窗口画面（PrintWindow 后台绘制）
if p.poll() is None:
    hwnds = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb2(hwnd, lp):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == p.pid and u.IsWindowVisible(hwnd):
            hwnds.append(hwnd)
        return True
    u.EnumWindows(cb2, 0)
    if hwnds:
        hwnd = hwnds[0]
        buf = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(hwnd, buf, 256)
        print("Window title:", buf.value, flush=True)
        r = wintypes.RECT()
        u.GetWindowRect(hwnd, ctypes.byref(r))
        w, h = r.right - r.left, r.bottom - r.top
        print(f"Window rect: {w}x{h}", flush=True)
        try:
            from PIL import Image
            # PrintWindow 抓窗口位图
            gdi = ctypes.windll.gdi32
            hdc_screen = u.GetDC(0)
            hdc_mem = gdi.CreateCompatibleDC(hdc_screen)
            hbmp = gdi.CreateCompatibleBitmap(hdc_screen, w, h)
            old = gdi.SelectObject(hdc_mem, hbmp)
            ok = u.PrintWindow(hwnd, hdc_mem, 2)
            print("PrintWindow ok:", ok, flush=True)
            class BITMAPINFOHEADER(ctypes.Structure):
                _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                            ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                            ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]
            bi = BITMAPINFOHEADER()
            bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
            bi.biWidth = w; bi.biHeight = -h; bi.biPlanes = 1; bi.biBitCount = 32; bi.biCompression = 0
            raw = ctypes.create_string_buffer(w * h * 4)
            gdi.GetDIBits(hdc_mem, hbmp, 0, h, raw, ctypes.byref(bi), 0)
            img = Image.frombuffer("RGBA", (w, h), raw, "raw", "BGRA", 0, 1).convert("RGB")
            out_png = r"C:\project\engine\greyline\reports\screenshots\final\24_standalone_game.png"
            img.save(out_png)
            print("Saved screenshot:", out_png, os.path.getsize(out_png), flush=True)
            gdi.SelectObject(hdc_mem, old)
            gdi.DeleteObject(hbmp)
            gdi.DeleteDC(hdc_mem)
            u.ReleaseDC(0, hdc_screen)
        except Exception as e:
            print("Screenshot error:", e, flush=True)
