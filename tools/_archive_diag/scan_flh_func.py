import struct

data = open(r"C:\Windows\System32\flhhlp.dll", "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
osize = struct.unpack_from("<H", data, pe + 20)[0]
imgbase = struct.unpack_from("<Q", data, pe + 24 + 24)[0]
sec_off = pe + 24 + osize

def rva2off(rva):
    for i in range(nsec):
        s = sec_off + i * 40
        vsz, va, rsz, rptr = struct.unpack_from("<IIII", data, s + 8)
        if va <= rva < va + max(vsz, rsz):
            return rptr + (rva - va)
    return None

# 导出表
exp_rva, exp_sz = struct.unpack_from("<II", data, pe + 24 + 112)
exp_off = rva2off(exp_rva)
name_cnt, ord_base, func_rva_arr, name_rva_arr, ord_arr = struct.unpack_from("<IxxxxxII", data, 0) if False else (0,0,0,0,0)
# 标准 EXPORT_DIRECTORY 偏移: Characteristics(0) TimeDateStamp(4) Major(8) Minor(10) Name(12) Base(16) NumberOfFunctions(20) NumberOfNames(24) AddressOfFunctions(28) AddressOfNames(32) AddressOfNameOrdinals(36)
base_ord, nfunc, nnames, addr_funcs, addr_names, addr_ords = struct.unpack_from("<IIIIII", data, exp_off + 16)
names = []
for i in range(nnames):
    no = rva2off(struct.unpack_from("<I", data, rva2off(addr_names) + i*4)[0])
    end = data.find(b"\x00", no)
    nm = data[no:end].decode("ascii", errors="ignore")
    fo = rva2off(struct.unpack_from("<I", data, rva2off(addr_funcs) + i*4)[0]) if False else None
    fidx = struct.unpack_from("<H", data, rva2off(addr_ords) + i*2)[0]
    frva = struct.unpack_from("<I", data, rva2off(addr_funcs) + fidx*4)[0]
    names.append((frva, nm))
names.sort()
print("Exports near 0x9070f:")
prev = [x for x in names if x[0] <= 0x9070f][-8:]
nxt = [x for x in names if x[0] > 0x9070f][:8]
for rva, nm in prev + nxt:
    print(f"  0x{rva:06x}  {nm}")

# 扫 0x9070f 前后 ±0x800 引用的字符串（lea [rip+disp] 宽字符或窄字符）
start = 0x9070f - 0x1000
end_r = 0x9070f + 0x600
print("\nString refs near 0x9070f:")
for rva in range(start, end_r):
    off = rva2off(rva)
    if off is None: continue
    b0, b1, b2 = data[off], data[off+1], data[off+2]
    if b0 in (0x48, 0x4c) and b1 == 0x8d and (b2 & 0xc7) == 0x05:
        disp = struct.unpack_from("<i", data, off + 3)[0]
        s_rva = rva + 7 + disp
        so = rva2off(s_rva)
        if so is not None:
            # utf16
            e = data.find(b"\x00\x00", so, so + 300)
            if e != -1 and e - so >= 6 and (e - so) % 2 == 0:
                try:
                    s = data[so:e].decode("utf-16le")
                    if s.isprintable():
                        print(f"  code 0x{rva:06x} -> WSTR @0x{s_rva:06x}: {s[:140]}")
                except Exception: pass
            else:
                e2 = data.find(b"\x00", so, so + 200)
                if e2 != -1 and e2 - so >= 5:
                    s = data[so:e2].decode("ascii", errors="ignore")
                    if s.isprintable() and all(32 <= ord(c) < 127 for c in s):
                        print(f"  code 0x{rva:06x} -> STR @0x{s_rva:06x}: {s[:140]}")
