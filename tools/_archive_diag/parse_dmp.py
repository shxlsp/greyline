import glob, os, struct

d = sorted(glob.glob(r"C:\project\engine\greyline\Saved\Crashes\UECC-Windows-*"), key=os.path.getmtime, reverse=True)[0]
data = open(os.path.join(d, "UEMinidump.dmp"), "rb").read()
sig, ver, nstreams, sdir_rva = struct.unpack_from("<IIII", data, 0)

streams = {}
for i in range(nstreams):
    stype, sz, rva = struct.unpack_from("<III", data, sdir_rva + i*12)
    streams[stype] = (sz, rva)

# Exception stream
_, er = streams[6]
tid = struct.unpack_from("<I", data, er)[0]
code, flags, rec, ex_addr, nparams = struct.unpack_from("<IIQQI", data, er + 8)
loc_sz, loc_rva = struct.unpack_from("<II", data, er + 160)
print(f"ex code={hex(code)} ex_addr(RIP)={hex(ex_addr)} ctx_size={loc_sz} ctx_rva={hex(loc_rva)}")

regs_off = {"Rax":0x78,"Rcx":0x80,"Rdx":0x88,"Rbx":0x90,"Rsp":0x98,"Rbp":0xA0,"Rsi":0xA8,"Rdi":0xB0,
            "R8":0xB8,"R9":0xC0,"R10":0xC8,"R11":0xD0,"R12":0xD8,"R13":0xE0,"R14":0xE8,"R15":0xF0,"Rip":0xF8}
R = {nm: struct.unpack_from("<Q", data, loc_rva + o)[0] for nm, o in regs_off.items()}
for k, v in R.items():
    print(f"  {k} = 0x{v:x}")

# Module list (stream 4)
_, mr = streams[4]
nmod = struct.unpack_from("<I", data, mr)[0]
mods = []
for i in range(nmod):
    b = mr + 4 + i*108
    base = struct.unpack_from("<Q", data, b)[0]
    sz = struct.unpack_from("<I", data, b + 8)[0]
    name_rva = struct.unpack_from("<I", data, b + 20)[0]
    nlen = struct.unpack_from("<I", data, name_rva)[0]
    nm = data[name_rva+4:name_rva+4+nlen].decode("utf-16le", errors="ignore")
    mods.append((base, base + sz, os.path.basename(nm)))

mods.sort()
def modname(addr):
    for lo, hi, nm in mods:
        if lo <= addr < hi: return f"{nm}+0x{addr-lo:x}"
    return None

print("Rip module:", modname(R["Rip"]))
# Memory list stream (type 4) 或 Memory64List (type 9)
mem_ranges = []
if 5 in streams:
    _, m4 = streams[5]
    nmem = struct.unpack_from("<I", data, m4)[0]
    for i in range(nmem):
        b = m4 + 4 + i*16
        saddr, dsz, drva = struct.unpack_from("<QII", data, b)
        mem_ranges.append((saddr, saddr + dsz, drva))
if 9 in streams:
    _, m9 = streams[9]
    nmem, base_rva = struct.unpack_from("<QQ", data, m9)
    cur_rva = base_rva
    for i in range(nmem):
        saddr, dsz = struct.unpack_from("<QQ", data, m9 + 16 + i*16)
        mem_ranges.append((saddr, saddr + dsz, cur_rva))
        cur_rva += dsz

def read_mem(addr, size):
    for lo, hi, drva in mem_ranges:
        if lo <= addr and addr + size <= hi:
            return data[drva + (addr - lo): drva + (addr - lo) + size]
    return None

# 指令字节（从磁盘 Core 读 RVA 0x669393）
core_p = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Core.dll"
cd = open(core_p, "rb").read()
pe = struct.unpack_from("<I", cd, 0x3C)[0]
osize = struct.unpack_from("<H", cd, pe + 20)[0]
nsec = struct.unpack_from("<H", cd, pe + 6)[0]
sec_off = pe + 24 + osize
def cr2o(rva):
    for i in range(nsec):
        s = sec_off + i*40
        vsz, va, rsz, rp = struct.unpack_from("<IIII", cd, s + 8)
        if va <= rva < va + max(vsz, rsz): return rp + (rva - va)
# (compute Core RVA below)
# 直接用 RIP - CoreBase
core_base = next(lo for lo, hi, nm in mods if nm == "UnrealEditor-Core.dll")
rip_rva = R["Rip"] - core_base
o = cr2o(rip_rva)
print(f"Instruction at Core+0x{rip_rva:x}: {cd[o-16:o+16].hex()}")

# 栈扫描真实模块返回地址
rsp = R["Rsp"]
stk = read_mem(rsp, 0x1000)
print(f"stack bytes read at rsp: {len(stk) if stk else None}")
if stk:
    for i in range(0, 0x600, 8):
        v = struct.unpack_from("<Q", stk, i)[0]
        mn = modname(v)
        if mn and not mn.startswith("UnrealEditor-Core.dll+0x669"):
            print(f"  rsp+0x{i:03x}: {mn}")
