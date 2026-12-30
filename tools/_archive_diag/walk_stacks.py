import ctypes
from ctypes import wintypes
import struct

pid = 57708
k32 = ctypes.windll.kernel32
dbg = ctypes.windll.dbghelp

k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.OpenProcess.restype = wintypes.HANDLE
k32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.OpenThread.restype = wintypes.HANDLE
k32.SuspendThread.argtypes = [wintypes.HANDLE]
k32.ResumeThread.argtypes = [wintypes.HANDLE]
k32.GetThreadContext.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.restype = wintypes.BOOL
hProc = k32.OpenProcess(0x1F0FFF, False, pid)
print("hProc:", hProc)

class MODULEENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("th32ModuleID", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("GlblcntUsage", wintypes.DWORD), ("ProccntUsage", wintypes.DWORD),
                ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", wintypes.DWORD), ("hModule", ctypes.c_void_p),
                ("szModule", ctypes.c_char * 256), ("szExePath", ctypes.c_char * 260)]

class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ThreadID", wintypes.DWORD),
                ("th32OwnerProcessID", wintypes.DWORD), ("tpBasePri", ctypes.c_long), ("tpDeltaPri", ctypes.c_long), ("dwFlags", wintypes.DWORD)]

k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
k32.Thread32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
k32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
k32.Module32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32)]
k32.Module32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32)]

hsnap = k32.CreateToolhelp32Snapshot(0x18, pid)  # MODULE|MODULE32
mods = {}
me = MODULEENTRY32(); me.dwSize = ctypes.sizeof(me)
if k32.Module32First(hsnap, ctypes.byref(me)):
    while True:
        mods[int(me.modBaseAddr)] = me.szModule.decode(errors="ignore")
        if not k32.Module32Next(hsnap, ctypes.byref(me)): break
k32.CloseHandle(hsnap)

print("flhhlp in 57708:", [ (hex(b), n) for b,n in mods.items() if "flh" in n.lower() ])
print("nvldumdx in 57708:", [ (hex(b), n) for b,n in mods.items() if "nvldum" in n.lower() ])

def mod_of(addr):
    best_b = 0; best_n = "???"
    for b, n in mods.items():
        if b <= addr < b + 64*1024*1024 and b >= best_b:
            best_b = b; best_n = n
    return f"{best_n}+0x{addr-best_b:x}"

# 初始化 dbghelp 符号
dbg.SymInitialize.argtypes = [wintypes.HANDLE, ctypes.c_char_p, wintypes.BOOL]
print("SymInitialize:", dbg.SymInitialize(hProc, None, True))
dbg.SymSetOptions(0x10 | 0x2)  # DEFERRED_LOADS | UNDNAME

READMEM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, ctypes.c_uint64, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
def _readmem(hp, base, buf, size, pread):
    ok = k32.ReadProcessMemory(hp, base, ctypes.c_void_p(buf), size, pread)
    return 1 if ok else 0
cb_read = READMEM(_readmem)

dbg.SymFunctionTableAccess64.argtypes = [wintypes.HANDLE, ctypes.c_uint64]
dbg.SymFunctionTableAccess64.restype = ctypes.c_void_p
dbg.SymGetModuleBase64.argtypes = [wintypes.HANDLE, ctypes.c_uint64]
dbg.SymGetModuleBase64.restype = ctypes.c_uint64
dbg.StackWalk64.argtypes = [wintypes.DWORD, wintypes.HANDLE, wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]

hsnap_t = k32.CreateToolhelp32Snapshot(4, pid)
te = THREADENTRY32(); te.dwSize = ctypes.sizeof(te)
threads = []
if k32.Thread32First(hsnap_t, ctypes.byref(te)):
    while True:
        if te.th32OwnerProcessID == pid:
            threads.append(te.th32ThreadID)
        if not k32.Thread32Next(hsnap_t, ctypes.byref(te)): break
k32.CloseHandle(hsnap_t)
print("thread count:", len(threads))

for tid in threads[:40]:
    ht = k32.OpenThread(0x0008 | 0x0020 | 0x0040, False, tid)  # SUSPEND_RESUME|GET_CONTEXT|QUERY_INFORMATION
    if not ht:
        ht = k32.OpenThread(0x1F03FF, False, tid)
    if not ht: continue
    k32.SuspendThread(wintypes.HANDLE(ht))
    raw = ctypes.create_string_buffer(2048)
    addr = (ctypes.addressof(raw) + 15) & ~15
    ctx = ctypes.c_void_p(addr)
    ctypes.c_uint32.from_address(addr + 0x30).value = 0x10001F
    if not k32.GetThreadContext(wintypes.HANDLE(ht), ctx):
        k32.ResumeThread(wintypes.HANDLE(ht)); k32.CloseHandle(wintypes.HANDLE(ht)); continue

    sf = ctypes.create_string_buffer(256)
    sfa = ctypes.addressof(sf)
    rip = ctypes.c_uint64.from_address(addr + 0xF8).value
    rsp = ctypes.c_uint64.from_address(addr + 0x98).value
    rbp = ctypes.c_uint64.from_address(addr + 0xA8).value  # x64 CONTEXT: Rbp offset? verify: Rax=0x78? Let's use StackWalk for all after first from context offsets known in dbghelp

    # x64 CONTEXT offsets (Microsoft official):
    # Rdi=0xB8? 正确偏移：P1..P6(0..0x28), ContextFlags(0x30), MxCsr(0x34),
    # SegCs(0x38), SegDs(0x3A), SegEs(0x3C), SegFs(0x3E), SegGs(0x40), SegSs(0x42), EFlags(0x44),
    # Dr0(0x48),Dr1(0x50),Dr2(0x58),Dr3(0x60),Dr6(0x68),Dr7(0x70),
    # Rax(0x78),Rcx(0x80),Rdx(0x88),Rbx(0x90),Rsp(0x98),Rbp(0xA0),Rsi(0xA8),Rdi(0xB0),
    # R8(0xB8),R9(0xC0),R10(0xC8),R11(0xD0),R12(0xD8),R13(0xE0),R14(0xE8),R15(0xF0),Rip(0xF8)
    rip = ctypes.c_uint64.from_address(addr + 0xF8).value
    rsp = ctypes.c_uint64.from_address(addr + 0x98).value
    rbp = ctypes.c_uint64.from_address(addr + 0xA0).value

    def set_addr(off, val):
        ctypes.c_uint64.from_address(sfa + off).value = val
        ctypes.c_uint32.from_address(sfa + off + 8).value = 3  # AddrModeFlat
    set_addr(0, rip)    # AddrPC
    set_addr(32, rbp)   # AddrFrame
    set_addr(48, rsp)   # AddrStack

    frames = []
    for step in range(28):
        ok = dbg.StackWalk64(0x8664, wintypes.HANDLE(hProc), wintypes.HANDLE(ht), ctypes.c_void_p(sfa), ctx, cb_read,
                             ctypes.cast(dbg.SymFunctionTableAccess64, ctypes.c_void_p),
                             ctypes.cast(dbg.SymGetModuleBase64, ctypes.c_void_p), None)
        pc = ctypes.c_uint64.from_address(sfa + 0).value
        if pc == 0:
            break
        frames.append(mod_of(pc))
    k32.ResumeThread(wintypes.HANDLE(ht))
    k32.CloseHandle(wintypes.HANDLE(ht))
    interesting = [f for f in frames if any(k in f.lower() for k in ["d3d", "dxgi", "nv", "flh", "ntdll", "kernelbase", "delay", "rpcrt4", "win32u"])]
    if interesting or tid == threads[0]:
        print(f"--- TID {tid} ---")
        for f in frames[:18]:
            print("   ", f)
