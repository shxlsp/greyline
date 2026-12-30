import struct

def pe_rva_to_off(path, rva):
    with open(path, "rb") as f:
        data = f.read()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    num_sec = struct.unpack_from("<H", data, pe + 6)[0]
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    sec_off = pe + 24 + opt_size
    for i in range(num_sec):
        base = sec_off + i * 40
        vsize, vaddr, rsize, rptr = struct.unpack_from("<IIII", data, base + 8)
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return rptr + (rva - vaddr), rptr, vaddr
    raise RuntimeError(f"RVA {rva:x} not in any section")

ed_core = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Core.dll"
game_exe = r"C:\project\engine\greyline\Binaries\Win64\Greyline.exe"

off_ed, _, _ = pe_rva_to_off(ed_core, 0x669100)
with open(ed_core, "rb") as f:
    f.seek(off_ed)
    sig_raw = f.read(96)

# 生成掩码：E8/E9 后 4 字节 call/jmp 相对偏移掩掉；48 8D (lea) 或 4C 8D 后若是 ModRM mod=0 rm=5（RIP相对）掩掉后4字节 disp32
# 以及通用 REX+8B/89/8D 等 RIP 相对指令
mask = [True] * len(sig_raw)
i = 0
while i < len(sig_raw):
    b = sig_raw[i]
    if b in (0xE8, 0xE9) and i + 4 < len(sig_raw):
        for k in range(1, 5): mask[i + k] = False
        i += 5
        continue
    # REX (40-4F) + opcode (8B,89,8D,8A,88) + ModRM (mod==0 and rm==101)
    if 0x40 <= b <= 0x4F and i + 6 < len(sig_raw) and sig_raw[i+1] in (0x8B, 0x89, 0x8D, 0x8A, 0x88) and (sig_raw[i+2] & 0xC7) == 0x05:
        for k in range(3, 7): mask[i + k] = False
        i += 7
        continue
    # 无REX的 8D/8B RIP相对
    if b in (0x8B, 0x8D) and i + 5 < len(sig_raw) and (sig_raw[i+1] & 0xC7) == 0x05:
        for k in range(2, 6): mask[i + k] = False
        i += 6
        continue
    i += 1

# 把掩码展开成字节与掩码字节的列表，找在 sig_raw 中最有区分度的连续未掩码段分3段搜索候选再整段验证
gdata = open(game_exe, "rb").read()

# 用滑动窗口 + 锚点加速：取最长连续未掩码段作锚点
best_len, best_s = 0, 0
cur_l, cur_s = 0, 0
for idx, m in enumerate(mask):
    if m:
        if cur_l == 0: cur_s = idx
        cur_l += 1
        if cur_l > best_len: best_len, best_s = cur_l, cur_s
    else:
        cur_l = 0
print("Longest literal anchor:", best_len, "at", best_s, "prolog:", sig_raw[:8].hex())

anchor = sig_raw[best_s:best_s+best_len]
cands = []
pos = 0
while True:
    p = gdata.find(anchor, pos)
    if p == -1: break
    start = p - best_s
    if start >= 0 and start + len(sig_raw) <= len(gdata):
        seg = gdata[start:start+len(sig_raw)]
        if all(seg[j] == sig_raw[j] for j in range(len(sig_raw)) if mask[j]):
            cands.append(start)
    pos = p + 1

# 文件偏移转 RVA
pe = struct.unpack_from("<I", gdata, 0x3C)[0]
num_sec = struct.unpack_from("<H", gdata, pe + 6)[0]
opt_size = struct.unpack_from("<H", gdata, pe + 20)[0]
sec_off = pe + 24 + opt_size
def off_to_rva(off):
    for i in range(num_sec):
        b = sec_off + i * 40
        vsize, vaddr, rsize, rptr = struct.unpack_from("<IIII", gdata, b + 8)
        if rptr <= off < rptr + rsize:
            return vaddr + (off - rptr)
    return None

print("Candidate count:", len(cands))
for c in cands:
    rva = off_to_rva(c)
    print(f"  off=0x{c:X} RVA=0x{rva:X} prolog={gdata[c:c+8].hex(' ')}")
