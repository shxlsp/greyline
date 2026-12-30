import ctypes, struct
from ctypes import wintypes

k32 = ctypes.windll.kernel32
nt = ctypes.windll.ntdll

# 读 ntdll!LdrLoadDll+0x160 附近机器码（文件 RVA 0x3e6b0）
data = open(r"C:\Windows\System32\ntdll.dll", "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
osize = struct.unpack_from("<H", data, pe + 20)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
sec_off = pe + 24 + osize
def rva2off(rva):
    for i in range(nsec):
        s = sec_off + i*40
        vsz, va, rsz, rp = struct.unpack_from("<IIII", data, s+8)
        if va <= rva < va + max(vsz, rsz): return rp + (rva - va)
o = rva2off(0x3e6a0)
print("ntdll bytes around RVA 0x3e6a0..0x3e6d0:", data[o:o+48].hex())

# 获取当前进程 PEB 地址（经 NtQueryInformationProcess ProcessBasicInformation=0）
class PBI(ctypes.Structure):
    _fields_ = [("ExitStatus", ctypes.c_long), ("PebBaseAddress", ctypes.c_void_p),
                ("AffinityMask", ctypes.c_size_t), ("BasePriority", ctypes.c_long),
                ("UniqueProcessId", ctypes.c_size_t), ("InheritedFromUniqueProcessId", ctypes.c_size_t)]

pbi = PBI()
retlen = wintypes.ULONG()
k32.GetCurrentProcess.restype = wintypes.HANDLE
hSelf = k32.GetCurrentProcess()
status = nt.NtQueryInformationProcess(wintypes.HANDLE(hSelf), 0, ctypes.byref(pbi), ctypes.sizeof(pbi), ctypes.byref(retlen))
peb = pbi.PebBaseAddress
ldr = ctypes.c_void_p.from_address(peb + 0x18).value
print(f"PEB={hex(peb)} Ldr={hex(ldr)}")

def is_mem_ok(addr):
    class MBI(ctypes.Structure):
        _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                    ("AllocationProtect", wintypes.DWORD), ("RegionSize", ctypes.c_size_t),
                    ("State", wintypes.DWORD), ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
    mbi = MBI()
    # VirtualQuery from kernel32 takes pointer
    r = k32.VirtualQuery(ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
    return r != 0 and mbi.State == 0x1000  # MEM_COMMIT

for name, head_off, link_off in [
    ("InLoadOrderModuleList", 0x10, 0x0),
    ("InMemoryOrderModuleList", 0x20, 0x10),
    ("InInitializationOrderModuleList", 0x30, 0x30),
]:
    head = ldr + head_off
    flink = ctypes.c_void_p.from_address(head).value
    print(f"=== {name} head={hex(head)} flink={hex(flink)} ===")
    seen = set()
    idx = 0
    while flink and flink != head and idx < 300:
        if flink in seen:
            print("  CYCLE detected at", hex(flink)); break
        seen.add(flink)
        ok_node = is_mem_ok(flink)
        entry_base = flink - link_off if link_off else flink
        if not ok_node:
            print(f"  [{idx}] BAD NODE UNMAPPED addr={hex(flink)} entryBase={hex(entry_base)} prevFlinkWas... BREAK!")
            break
        # LDR_DATA_TABLE_ENTRY: InOrderLinks(0x0) InMemoryOrder(0x10) InInitOrder(0x30) DllBase(0x30 for InMemory entry? standard x64 LDR_DATA_TABLE_ENTRY: InLoadOrder 0x0, InMemoryOrder 0x10, InInitOrder 0x20? Standard Win10 x64 offsets: DllBase=0x30, SizeOfImage=0x40, FullDllName=0x48, BaseDllName=0x58)
        dll_base = ctypes.c_void_p.from_address(flink - link_off + 0x30).value
        base_name_ptr = ctypes.c_void_p.from_address(flink - link_off + 0x58).value
        bname = ""
        try:
            # UNICODE_STRING: Length(0), MaxLen(2), Buffer(8)
            if base_name_ptr and is_mem_ok(base_name_ptr):
                ubuf = ctypes.c_uint64.from_address(base_name_ptr + 8).value
                ulen = ctypes.c_ushort.from_address(base_name_ptr).value
                if ubuf and ulen < 512 and is_mem_ok(ubuf):
                    bname = ctypes.wstring_at(ubuf, ulen//2)
        except Exception as e:
            bname = "ERR"
        dll_base_ok = is_mem_ok(dll_base) if dll_base else False
        if not dll_base_ok or idx < 4 or "flh" in bname.lower() or "sbox" in bname.lower():
            print(f"  [{idx}] node={hex(flink)} DllBase={hex(dll_base) if dll_base else None} baseMemOk={dll_base_ok} name='{bname}'")
        nxt = ctypes.c_void_p.from_address(flink).value
        flink = nxt
        idx += 1
    print(f"  total walked: {idx}, ended flink={hex(flink) if flink else None} == head? {flink == head}")
