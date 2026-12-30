import ctypes, struct
from ctypes import wintypes

k32 = ctypes.windll.kernel32
psapi = ctypes.windll.psapi
class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", wintypes.DWORD), ("EntryPoint", ctypes.c_void_p)]
psapi.EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
psapi.GetModuleInformation.argtypes = [wintypes.HANDLE, wintypes.HMODULE, ctypes.c_void_p, wintypes.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wintypes.HANDLE, wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
k32.GetCurrentProcess.restype = wintypes.HANDLE

mods_arr = (ctypes.c_void_p * 1024)()
needed = wintypes.DWORD()
psapi.EnumProcessModules(k32.GetCurrentProcess(), mods_arr, ctypes.sizeof(mods_arr), ctypes.byref(needed))
mods = []
for i in range(needed.value // 8):
    mi = MODULEINFO(); h = wintypes.HMODULE(int(mods_arr[i]))
    psapi.GetModuleInformation(k32.GetCurrentProcess(), h, ctypes.byref(mi), ctypes.sizeof(mi))
    buf = ctypes.create_unicode_buffer(260)
    psapi.GetModuleBaseNameW(k32.GetCurrentProcess(), h, buf, 260)
    mods.append((mi.lpBaseOfDll, mi.lpBaseOfDll + mi.SizeOfImage, buf.value))
mods.sort()

def where(addr):
    for lo, hi, nm in mods:
        if lo <= addr < hi: return f"{nm}+0x{addr-lo:x}"
    return None

# 注意：每次 Python 进程堆地址会变，重新扫描定位当前进程中的这两个值
import re
addr = 0x10000
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wintypes.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wintypes.DWORD), ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
t0 = struct.pack("<Q", 0x7ff8b67b0730)
t1 = struct.pack("<Q", 0x7ff8b67b0000)
locs = []
while addr < 0x7ff800000000:
    mbi = MBI()
    if k32.VirtualQuery(ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)) == 0:
        addr += 0x10000; continue
    addr = mbi.BaseAddress + mbi.RegionSize
    if mbi.State != 0x1000 or mbi.Protect & 0x101 or mbi.RegionSize == 0 or mbi.RegionSize > 32*1024*1024:
        continue
    try: blob = ctypes.string_at(mbi.BaseAddress, mbi.RegionSize)
    except Exception: continue
    for tb in (t0, t1):
        pos = blob.find(tb)
        while pos != -1:
            locs.append(mbi.BaseAddress + pos)
            pos = blob.find(tb, pos + 8)

print("locations in this process:", [hex(x) for x in locs])
for loc in locs[:2]:
    start = (loc - 128) & ~7
    print(f"=== dump around {hex(loc)} from {hex(start)} ===")
    for off in range(0, 320, 8):
        p = start + off
        try: v = ctypes.c_uint64.from_address(p).value
        except Exception: continue
        w = where(v)
        extra = ""
        if w:
            extra = "MODULE " + w
        else:
            # 尝试当 char* 或 wchar_t* 读字符串
            if 0x10000 < v < 0x7fffffffffff:
                try:
                    raw = ctypes.string_at(v, 32)
                    if all(32 <= b < 127 for b in raw[:12]) and len(raw) >= 8:
                        extra = f"ASCII '{raw.split(chr(0).encode())[0].decode(errors='ignore')[:40]}'"
                    elif raw[:4].endswith(b"\x00\x00") or raw[1] == 0:
                        s = ctypes.wstring_at(v, 24)
                        if s and s.isprintable() and len(s.strip()) > 3:
                            extra = f"WSTR '{s[:40]}'"
                except Exception: pass
        mark = " <==" if p == loc or v in (0x7ff8b67b0730, 0x7ff8b67b0000) else ""
        if v != 0 or mark:
            print(f"  {hex(p)} (+{off-128:4d}): {hex(v):18s} {extra}{mark}")
