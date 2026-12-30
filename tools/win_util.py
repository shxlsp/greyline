import ctypes
import ctypes.wintypes as wt
import sys, json, time

user32 = ctypes.windll.user32

def enum_top_windows(pid=None):
    out = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        wp = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wp))
        if pid is not None and wp.value != pid:
            return True
        ln = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(ln + 1)
        user32.GetWindowTextW(hwnd, buf, ln + 1)
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        out.append({"hwnd": hwnd, "pid": wp.value, "title": buf.value, "cls": cls.value})
        return True
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return out

def resize_client(hwnd, cx, cy, x=30, y=30):
    # 目标客户区 cx*cy，考虑边框和标题栏换算外框
    style = user32.GetWindowLongW(hwnd, -16)  # GWL_STYLE
    exstyle = user32.GetWindowLongW(hwnd, -20) # GWL_EXSTYLE
    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
    r = RECT(0, 0, cx, cy)
    user32.AdjustWindowRectEx(ctypes.byref(r), style, False, exstyle)
    ow, oh = r.right - r.left, r.bottom - r.top
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetWindowPos(hwnd, 0, x, y, ow, oh, 0x0040)  # SWP_SHOWWINDOW
    time.sleep(0.5)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)
    cr = RECT()
    user32.GetClientRect(hwnd, ctypes.byref(cr))
    return (cr.right - cr.left, cr.bottom - cr.top)
