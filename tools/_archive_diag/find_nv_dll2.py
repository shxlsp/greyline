import struct, re, glob

paths = glob.glob(r"C:\Windows\System32\DriverStore\FileRepository\nvdd.inf_amd64_*\nvldumdx.dll")
p = paths[0]
data = open(p, "rb").read()
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
osize = struct.unpack_from("<H", data, pe + 20)[0]
sec_off = pe + 24 + osize

def rva2off(rva):
    for i in range(nsec):
        s = sec_off + i * 40
        vsz, va, rsz, rp = struct.unpack_from("<IIII", data, s + 8)
        if va <= rva < va + max(vsz, rsz): return rp + (rva - va)
    return None

print("=== ALL DLL strings in nvldumdx ===")
dlls = set()
for m in re.finditer(rb"(?:[\x20-\x7e]\x00){4,}\.dll\x00", data):
    s = m.group().decode("utf-16le", errors="ignore")
    dlls.add(s)
for m in re.finditer(rb"[A-Za-z0-9_\\.\-]{4,}\.dll\x00", data):
    dlls.add(m.group()[:-1].decode("ascii", errors="ignore"))
for s in sorted(dlls):
    if len(s) < 120:
        print(" ", s)

print("=== disasm context near RVA 0x3601f ===")
for delta in range(-0x80, 0x08):
    rva = 0x3601f + delta
    off = rva2off(rva)
    if off is None: continue
    b0, b1, b2 = data[off], data[off+1], data[off+2]
    if b0 in (0x48, 0x4c) and b1 == 0x8d and (b2 & 0xc7) == 0x05:
        disp = struct.unpack_from("<i", data, off+3)[0]
        srva = rva + 7 + disp
        so = rva2off(srva)
        if so is not None:
            e2 = data.find(b"\x00\x00", so, so + 300)
            if e2 != -1 and (e2-so)%2 == 0 and e2-so >= 4:
                s = data[so:e2].decode("utf-16le", errors="ignore")
                if s.isprintable():
                    print(f"  lea @0x{rva:x} (delta {delta}) -> WSTR {s[:120]}")

off = rva2off(0x3601f)
print("raw bytes around 0x3601f:", data[off-48:off+16].hex())
