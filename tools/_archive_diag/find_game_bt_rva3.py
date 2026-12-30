import struct

def pe_sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    num_sec = struct.unpack_from("<H", data, pe + 6)[0]
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    sec_off = pe + 24 + opt_size
    secs = []
    for i in range(num_sec):
        b = sec_off + i * 40
        name = data[b:b+8].rstrip(b"\x00").decode("ascii", errors="ignore")
        vsize, vaddr, rsize, rptr = struct.unpack_from("<IIII", data, b + 8)
        secs.append((name, vaddr, max(vsize, rsize), rptr, rsize))
    return secs

def rva_to_off(secs, rva):
    for name, vaddr, span, rptr, rsize in secs:
        if vaddr <= rva < vaddr + span:
            return rptr + (rva - vaddr)
    return None

def off_to_rva(secs, off):
    for name, vaddr, span, rptr, rsize in secs:
        if rptr <= off < rptr + rsize:
            return vaddr + (off - rptr)
    return None

ed = open(r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Core.dll", "rb").read()
ed_secs = pe_sections(ed)
off = rva_to_off(ed_secs, 0x669100)
sig = ed[off:off+200]

def build_mask(seg):
    mask = [True] * len(seg)
    i = 0
    while i < len(seg):
        b = seg[i]
        if b in (0xE8, 0xE9) and i + 4 < len(seg):
            for k in range(1, 5): mask[i+k] = False
            i += 5; continue
        if b == 0xEB and i + 1 < len(seg):
            mask[i+1] = False
            i += 2; continue
        # REX + opcode + ModRM (mod=00, rm=101)
        if 0x40 <= b <= 0x4F and i + 6 < len(seg) and seg[i+1] in (0x8B,0x89,0x8D,0x8A,0x88,0x3B,0x39,0x80,0x83,0x38,0x84) and (seg[i+2] & 0xC7) == 0x05:
            for k in range(3, 7): mask[i+k] = False
            i += 7; continue
        if b in (0x8B,0x89,0x8D,0x8A,0x88,0x3B,0x39) and i + 5 < len(seg) and (seg[i+1] & 0xC7) == 0x05:
            for k in range(2, 6): mask[i+k] = False
            i += 6; continue
        # 0F 84/85 jcc rel32
        if b == 0x0F and i + 5 < len(seg) and seg[i+1] in range(0x80, 0x90):
            for k in range(2, 6): mask[i+k] = False
            i += 6; continue
        # 74/75 jz/jnz rel8 或 83/80 imm 不改长度但 imm 差异保留（不屏蔽）
        i += 1
    return mask

game = open(r"C:\project\engine\greyline\Binaries\Win64\Greyline.exe", "rb").read()
g_secs = pe_sections(game)
text_sec = next(s for s in g_secs if s[0] == ".text")
_, tvaddr, tspan, trptr, trsize = text_sec

# 遍历 sig 的几个窗口位置（10..120），每个窗口 40 字节做掩码匹配
for start_off in (0, 20, 40, 60, 80, 100):
    win = sig[start_off:start_off+40]
    m = build_mask(win)
    # 跳过含 83 ec / 81 ec imm16 的栈大小字节
    # 用最长纯字节段作锚点
    best_l, best_s, cur_l, cur_s = 0, 0, 0, 0
    for idx, mm in enumerate(m):
        if mm:
            if cur_l == 0: cur_s = idx
            cur_l += 1
            if cur_l > best_l: best_l, best_s = cur_l, cur_s
        else:
            cur_l = 0
    if best_l < 8:
        print(f"win@{start_off} anchor too short ({best_l}), skip")
        continue
    anchor = win[best_s:best_s+best_l]
    hits = []
    p = game.find(anchor, trptr, trptr + trsize)
    while p != -1:
        s = p - best_s
        if trptr <= s and s + 40 <= trptr + trsize:
            seg = game[s:s+40]
            if all(seg[j] == win[j] for j in range(40) if m[j]):
                hits.append(s)
        p = game.find(anchor, p + 1, trptr + trsize)
    print(f"win@{start_off} anchor_len={best_l} hits={len(hits)}")
    if 0 < len(hits) <= 15:
        for h in hits:
            rva = off_to_rva(g_secs, h) - start_off
            f_off = rva_to_off(g_secs, rva)
            head = game[f_off:f_off+32].hex(' ')
            # 计算整段160字节与sig的相同字节率（只算掩码后True位置）
            fm = build_mask(sig)
            same = sum(1 for j in range(200) if fm[j] and game[f_off+j] == sig[j])
            mtot = sum(1 for j in range(200) if fm[j])
            print(f"   fn RVA=0x{rva:X} match={same}/{mtot} head32={head}")
