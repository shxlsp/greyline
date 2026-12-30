import ctypes, struct, subprocess, os

# 从注册表或驱动目录找 nvldumdx.dll
paths = []
for root, dirs, files in os.walk(r"C:\Windows\System32\DriverStore\FileRepository"):
    if "nvldumdx.dll" in files:
        paths.append(os.path.join(root, "nvldumdx.dll"))
        break
if not paths and os.path.exists(r"C:\Windows\System32\nvldumdx.dll"):
    paths.append(r"C:\Windows\System32\nvldumdx.dll")

print("nvldumdx paths:", paths[:2])
p = max(paths, key=lambda x: os.path.getmtime(x))
print("using", p)
data = open(p, "rb").read()

pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
osize = struct.unpack_from("<H", data, pe + 20)[0]
sec_off = pe + 24 + osize

def rva2off(rva):
    for i in range(nsec):
        s = sec_off + i * 40
        vsz, va, rsz, rptr = struct.unpack_from("<IIII", data, s + 8)
        if va <= rva < va + max(vsz, rsz):
            return rptr + (rva - va)
    return None

target_rva = 0x30017
off = rva2off(target_rva)
print("file offset:", hex(off) if off else None)

# 向前找 300 字节内的 lea reg, [rip+disp32] (48 8d 0d / 48 8d 15 / 4c 8d 05 / 4c 8d 0d 等)
for pos in range(max(0, off - 400), off):
    b0, b1, b2 = data[pos], data[pos+1], data[pos+2]
    if b0 in (0x48, 0x4c) and b1 == 0x8d and (b2 & 0xc7) == 0x05:
        disp = struct.unpack_from("<i", data, pos + 3)[0]
        instr_rva = target_rva - 400 + (pos - (off - 400))
        str_rva = instr_rva + 7 + disp
        soff = rva2off(str_rva)
        if soff is not None and soff + 16 < len(data):
            # 读 utf-16 字符串
            end = data.find(b"\x00\x00", soff, soff + 400)
            if end != -1 and (end - soff) % 2 == 0:
                s = data[soff:end].decode("utf-16le", errors="ignore")
                if s.isprintable() and len(s) >= 4:
                    print(f"  RVA 0x{instr_rva:X} (+0x{instr_rva - 0x30017:X} from crash) -> str @0x{str_rva:X}: {s[:160]}")

# 同时导出附近字符串表中的所有 .dll 名字
import re
near = data[off-20000:off+20000]
for m in re.finditer(rb"(?:[\x20-\x7e]\x00){5,}\.dll\x00", near):
    try:
        print("NEAR DLL STR:", m.group().decode("utf-16le"))
    except Exception:
        pass
