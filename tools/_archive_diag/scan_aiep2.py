import struct, ctypes
from ctypes import wintypes

data = open(r"C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\Application\app\sbox\x64\aiep_sbox.dll", "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
osize = struct.unpack_from("<H", data, pe + 20)[0]
sec_off = pe + 24 + osize
imgbase = struct.unpack_from("<Q", data, pe + 24 + 24)[0]

def rva2off(rva):
    for i in range(nsec):
        s = sec_off + i*40
        vsz, va, rsz, rp = struct.unpack_from("<IIII", data, s + 8)
        if va <= rva < va + max(vsz, rsz): return rp + (rva - va)
    return None

print("imagebase on disk:", hex(imgbase))
# 导出函数附近
exp_off = rva2off(struct.unpack_from("<I", data, pe + 24 + 112)[0])
nfunc, nnames, af, an, ao = struct.unpack_from("<IIIII", data, exp_off + 20)
syms = []
for i in range(nnames):
    no = rva2off(struct.unpack_from("<I", data, rva2off(an) + i*4)[0])
    nm = data[no:data.find(b"\x00", no)].decode(errors="ignore")
    idx = struct.unpack_from("<H", data, rva2off(ao) + i*2)[0]
    fr = struct.unpack_from("<I", data, rva2off(af) + idx*4)[0]
    syms.append((fr, nm))
syms.sort()
for t in [0x8390, 0x2d132]:
    prev = [x for x in syms if x[0] <= t][-3:]
    print(f"near 0x{t:x}:", [(hex(r), n) for r, n in prev])

# 字符串引用扫描在 0x8390 与 0x2d132 前后 ±0x600
for target in [0x8390, 0x2d132]:
    print(f"--- strings near 0x{target:x} ---")
    off0 = rva2off(target - 0x600)
    off1 = rva2off(target + 0x600)
    for pos in range(off0, off1):
        if data[pos] in (0x48, 0x4c) and data[pos+1] == 0x8d and (data[pos+2] & 0xc7) == 0x05:
            disp = struct.unpack_from("<i", data, pos+3)[0]
            instr_rva = None
            # 找对应 rva
            for i in range(nsec):
                s = sec_off + i*40
                vsz, va, rsz, rp = struct.unpack_from("<IIII", data, s + 8)
                if rp <= pos < rp + rsz:
                    instr_rva = va + (pos - rp); break
            if instr_rva is None: continue
            srva = instr_rva + 7 + disp
            so = rva2off(srva)
            if so is None: continue
            e = data.find(b"\x00", so, so + 200)
            if e != -1 and 4 <= e - so < 150:
                s = data[so:e].decode("ascii", errors="ignore")
                if s.isprintable() and all(32 <= ord(c) < 127 for c in s):
                    print(f"  code 0x{instr_rva:x} -> {s[:120]}")
            e2 = data.find(b"\x00\x00", so, so + 300)
            if e2 != -1 and 8 <= e2 - so < 200 and (e2 - so) % 2 == 0:
                try:
                    s = data[so:e2].decode("utf-16le")
                    if s.isprintable():
                        print(f"  code 0x{instr_rva:x} -> W {s[:120]}")
                except Exception: pass

# 当前进程里 0x7ff8b67b0730 落在哪个模块区间？
k32 = ctypes.windll.kernel32
k32.GetModuleHandleExW.argtypes = [wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.HMODULE)]
hm = wintypes.HMODULE()
ok = k32.GetModuleHandleExW(4, ctypes.c_void_p(0x7ff8b67b0730), ctypes.byref(hm))
print("bad addr module handle:", ok, hm.value)
if ok:
    buf = ctypes.create_unicode_buffer(260)
    k32.GetModuleFileNameW(hm, buf, 260)
    print("module path:", buf.value)
