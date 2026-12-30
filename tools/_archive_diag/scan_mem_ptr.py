import ctypes, struct
from ctypes import wintypes

k32 = ctypes.windll.kernel32
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wintypes.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wintypes.DWORD), ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]

k32.VirtualQuery.argtypes = [ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.VirtualQuery.restype = ctypes.c_size_t

targets = [struct.pack("<Q", v) for v in [0x7ff8b67b0730, 0x7ff8b67b0000]]
target_offsets = [0x730, 0x0]

# 先拿模块列表把地址归类
class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", wintypes.DWORD), ("EntryPoint", ctypes.c_void_p)]
psapi = ctypes.windll.psapi
psapi.EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
psapi.GetModuleInformation.argtypes = [wintypes.HANDLE, wintypes.HMODULE, ctypes.c_void_p, wintypes.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wintypes.HANDLE, wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
k32.GetCurrentProcess.restype = wintypes.HANDLE
mods_arr = (ctypes.c_void_p * 1024)()
needed = wintypes.DWORD()
psapi.EnumProcessModules(k32.GetCurrentProcess(), mods_arr, ctypes.sizeof(mods_arr), ctypes.byref(needed))
mods = []
for i in range(needed.value // 8):
    mi = MODULEINFO()
    h = wintypes.HMODULE(int(mods_arr[i]))
    psapi.GetModuleInformation(k32.GetCurrentProcess(), h, ctypes.byref(mi), ctypes.sizeof(mi))
    buf = ctypes.create_unicode_buffer(260)
    psapi.GetModuleBaseNameW(k32.GetCurrentProcess(), h, buf, 260)
    mods.append((mi.lpBaseOfDll, mi.lpBaseOfDll + mi.SizeOfImage, buf.value))
mods.sort()

def where(addr):
    for lo, hi, nm in mods:
        if lo <= addr < hi:
            return f"{nm}+0x{addr-lo:x}"
    return "anon/heap"

addr = 0x10000
found = 0
hits_summary = {}
while addr < 0x7ff800000000:
    mbi = MBI()
    if k32.VirtualQuery(ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)) == 0:
        addr += 0x10000
        continue
    reg_base = mbi.BaseAddress
    reg_size = mbi.RegionSize
    addr = reg_base + reg_size
    if mbi.State != 0x1000 or mbi.Protect & (0x01 | 0x100):  # not MEM_COMMIT or PAGE_NOACCESS or GUARD
        continue
    if mbi.Protect & 0xEE == 0:  # execute-only
        continue
    if reg_size > 64 * 1024 * 1024 or reg_size == 0:
        continue
    try:
        blob = ctypes.string_at(reg_base, reg_size)
    except Exception:
        continue
    for t_idx, tbytes in enumerate(targets):
        pos = 0
        while True:
            idx = blob.find(tbytes, pos)
            if idx == -1: break
            p = reg_base + idx
            w = where(p)
            mod_only = w.split("+")[0]
            key = (mod_only, hex(struct.unpack("<Q", tbytes)[0]))
            hits_summary[key] = hits_summary.get(key, 0) + 1
            if hits_summary[key] <= 8:
                print(f"HIT target{t_idx} at {w} (addr={hex(p)})")
            found += 1
            pos = idx + 1
            if hits_summary[key] > 200:
                break

print("done, total hits:", found)
for k, v in sorted(hits_summary.items(), key=lambda x: -x[1])[:20]:
    print(" summary:", k, v)
