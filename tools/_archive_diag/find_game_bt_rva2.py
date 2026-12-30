import struct

def pe_sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    num_sec = struct.unpack_from("<H", data, pe + 6)[0]
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    sec_off = pe + 24 + opt_size
    secs = []
    for i in range(num_sec):
        b = sec_off + i * 40
        vsize, vaddr, rsize, rptr = struct.unpack_from("<IIII", data, b + 8)
        secs.append((vaddr, max(vsize, rsize), rptr, rsize))
    return secs

def rva_to_off(secs, rva):
    for vaddr, span, rptr, rsize in secs:
        if vaddr <= rva < vaddr + span:
            return rptr + (rva - vaddr)
    return None

def off_to_rva(secs, off):
    for vaddr, span, rptr, rsize in secs:
        if rptr <= off < rptr + rsize:
            return vaddr + (off - rptr)
    return None

ed = open(r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Core.dll", "rb").read()
ed_secs = pe_sections(ed)
off = rva_to_off(ed_secs, 0x669100)
sig = ed[off:off+160]
print("sig160 hex:", sig.hex())

game = open(r"C:\project\engine\greyline\Binaries\Win64\Greyline.exe", "rb").read()
g_secs = pe_sections(game)

# 找出 sig 里所有长度 10~24 的不含 E8/E9/call 的长纯片段，用多个短片段都匹配到同一个函数起点来消歧
frags = []
cur = []
for i, b in enumerate(sig):
    if b in (0xE8, 0xE9):
        if len(cur) >= 10: frags.append((i - len(cur), bytes(cur)))
        cur = []
        continue
    cur.append(b)
if len(cur) >= 10: frags.append((len(sig)-len(cur), bytes(cur)))
frags.sort(key=lambda x: -len(x[1]))
print("top frags:", [(o, len(f)) for o, f in frags[:6]])

# 直接用函数固定序言字节找所有候选函数起点，再比对前120字节掩码重合度打分
prolog = bytes.fromhex("48895c2408488974")
pos = 0
scored = []
while True:
    p = game.find(prolog, pos)
    if p == -1: break
    seg = game[p:p+160]
    # 与 sig 比对：允许偏移-32..+32 或者同位置比对差异字节比例（排除 E8/E9 后4字节和 RIP disp 字节）
    diff = 0
    total = 0
    for j in range(0, 120):
        if sig[j] in (0xE8, 0xE9):
            total += 1; j += 4; continue
        total += 1
        if seg[j] != sig[j]:
            diff += 1
    # 简单逐位比对分数：找出差异最少的
    same = sum(1 for j in range(0, 120) if seg[j] == sig[j])
    if same >= 70:
        scored.append((same, off_to_rva(g_secs, p), p))
    pos = p + 1

scored.sort(reverse=True)
print("Best same-position matches:", len(scored))
for same, rva, p in scored[:10]:
    print(f"same={same}/120 RVA=0x{rva:X} prolog={game[p:p+8].hex(' ')}")
