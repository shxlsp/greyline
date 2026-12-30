# -*- coding: utf-8 -*-
"""零外部依赖（纯 stdlib struct+zlib）生成 1024x1024 / 2048x2048 Apex 工业 TrimSheet、Detail Normal 与 Decal PBR 贴图（WO-1003）。
输出到 ArtGen/Textures/TrimSheets/，严禁依赖 PIL/Pillow！
"""
import math
import os
import struct
import zlib

OUT_DIR = r"C:\project\engine\greyline\ArtGen\Textures\TrimSheets"
os.makedirs(OUT_DIR, exist_ok=True)


def write_png_rgb(path, w, h, buf_rgb):
    """buf_rgb: bytearray length w*h*3 (row-major RGB uint8)."""
    raw = bytearray((w * 3 + 1) * h)
    stride = w * 3
    for y in range(h):
        raw[y * (stride + 1)] = 0  # filter type None
        raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)] = buf_rgb[y * stride : (y + 1) * stride]

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), level=6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print(f"[TRIM_GEN] Wrote {path} ({w}x{h}, {len(png)} bytes)")


def _hash2(x, y):
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def build_normal_from_height(hmap, w, h, strength=4.0):
    out = bytearray(w * h * 3)
    for y in range(h):
        ym = (y - 1) % h
        yp = (y + 1) % h
        for x in range(w):
            xm = (x - 1) % w
            xp = (x + 1) % w
            dx = (hmap[y * w + xp] - hmap[y * w + xm]) * strength
            dy = (hmap[yp * w + x] - hmap[ym * w + x]) * strength
            nx, ny, nz = -dx, -dy, 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            i = (y * w + x) * 3
            out[i] = max(0, min(255, int((nx * inv * 0.5 + 0.5) * 255)))
            out[i + 1] = max(0, min(255, int((ny * inv * 0.5 + 0.5) * 255)))
            out[i + 2] = max(0, min(255, int((nz * inv * 0.5 + 0.5) * 255)))
    return out


def gen_arch_trimsheet(size=1024):
    """生成 Apex 工业建筑立面 TrimSheet（分水平功能带：大装甲板、接缝铆钉带、百叶散热口、警示斜纹、钢桁肋）。"""
    hmap = [0.5] * (size * size)
    alb = bytearray(size * size * 3)
    orm = bytearray(size * size * 3)  # R=AO, G=Roughness, B=Metallic

    for y in range(size):
        v = y / float(size)
        for x in range(size):
            u = x / float(size)
            noise = (_hash2(x // 4, y // 4) - 0.5) * 0.06 + (_hash2(x, y) - 0.5) * 0.03
            ht = 0.55 + noise * 0.35
            ao = 1.0
            rough = 0.46 + noise * 0.5
            metal = 0.18
            base = (198, 206, 214)  # 洁净工业冷灰白 #C6CED6

            if v < 0.30:
                # 带1：大型复合墙板 + 凹槽接缝 + 边缘微铆钉
                pu = (u * 4.0) % 1.0
                pv = (v / 0.30 * 2.0) % 1.0
                seam = min(pu, 1.0 - pu, pv, 1.0 - pv)
                if seam < 0.025:
                    ht = 0.15
                    ao = 0.48
                    rough = 0.78
                    base = (52, 58, 66)
                elif seam < 0.045:
                    ht = 0.42
                    ao = 0.85
                    rough = 0.34
                    metal = 0.55
                # 面板角部铆钉
                if (0.07 < seam < 0.11) and ((pu < 0.11 or pu > 0.89) and (pv < 0.12 or pv > 0.88)):
                    ht = 0.82
                    metal = 0.85
                    rough = 0.28
                    base = (140, 148, 158)
            elif v < 0.46:
                # 带2：深钢结构横向腰带 + 螺栓凹槽
                base = (42, 48, 56)
                metal = 0.82
                rough = 0.38 + noise * 0.4
                lv = (v - 0.30) / 0.16
                if lv < 0.10 or lv > 0.90:
                    ht = 0.20
                    ao = 0.5
                elif 0.42 < lv < 0.58:
                    ht = 0.35
                    ao = 0.72
                # 重复螺栓
                bu = (u * 16.0) % 1.0
                if (0.20 < lv < 0.34 or 0.66 < lv < 0.80) and abs(bu - 0.5) < 0.12:
                    ht = 0.86
                    rough = 0.26
            elif v < 0.66:
                # 带3：散热百叶格栅（高频光影层次！）
                lv = (v - 0.46) / 0.20
                slat = (lv * 10.0) % 1.0
                ht = 0.18 + 0.70 * slat
                ao = 0.38 + 0.60 * slat
                base = (58, 66, 76)
                metal = 0.78
                rough = 0.42
                if abs((u * 2.0) % 1.0 - 0.0) < 0.04:
                    ht = 0.75
                    ao = 0.9
                    base = (78, 86, 96)
            elif v < 0.76:
                # 带4：Apex 标志性警示斜纹带（工程黄 + 炭黑）
                stripe = ((u * 18.0 + (v - 0.66) * 18.0) % 1.0)
                if stripe < 0.5:
                    base = (232, 175, 42)  # #E8AF2A
                    rough = 0.44
                else:
                    base = (30, 34, 40)
                    rough = 0.52
                metal = 0.22
                ht = 0.58 if stripe < 0.5 else 0.52
                if v < 0.675 or v > 0.745:
                    ht = 0.22
                    ao = 0.55
            else:
                # 带5：垂直加强钢肋 + 底部磨损混凝土裙边
                ru = (u * 12.0) % 1.0
                if ru < 0.26:
                    ht = 0.80
                    ao = 0.95
                    metal = 0.75
                    rough = 0.35
                    base = (72, 80, 92)
                elif ru < 0.34 or ru > 0.92:
                    ht = 0.35
                    ao = 0.65
                    metal = 0.65
                    rough = 0.48
                    base = (48, 54, 62)
                else:
                    ht = 0.50 + noise * 0.4
                    metal = 0.05
                    rough = 0.76
                    base = (98, 106, 116)

            idx = y * size + x
            hmap[idx] = max(0.0, min(1.0, ht))
            i3 = idx * 3
            shade = 1.0 + noise * 0.8
            alb[i3] = max(0, min(255, int(base[0] * shade)))
            alb[i3 + 1] = max(0, min(255, int(base[1] * shade)))
            alb[i3 + 2] = max(0, min(255, int(base[2] * shade)))
            orm[i3] = max(0, min(255, int(ao * 255)))
            orm[i3 + 1] = max(0, min(255, int(rough * 255)))
            orm[i3 + 2] = max(0, min(255, int(metal * 255)))

    nrm = build_normal_from_height(hmap, size, size, strength=6.5)
    write_png_rgb(os.path.join(OUT_DIR, "T_ApexTrim_D.png"), size, size, alb)
    write_png_rgb(os.path.join(OUT_DIR, "T_ApexTrim_ORM.png"), size, size, orm)
    write_png_rgb(os.path.join(OUT_DIR, "T_ApexTrim_N.png"), size, size, nrm)


def gen_detail_normal(size=512):
    """生成微细拉丝金属/微喷砂 Detail Normal。"""
    hmap = [0.0] * (size * size)
    for y in range(size):
        for x in range(size):
            grain = _hash2(x, y) * 0.55 + _hash2(x // 2, y) * 0.45
            hmap[y * size + x] = grain
    nrm = build_normal_from_height(hmap, size, size, strength=1.6)
    write_png_rgb(os.path.join(OUT_DIR, "T_DetailMicro_N.png"), size, size, nrm)


def _smooth_noise(u, v, freq):
    x = u * freq
    y = v * freq
    x0 = int(math.floor(x))
    y0 = int(math.floor(y))
    fx = x - x0
    fy = y - y0
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)
    p00 = _hash2(x0 % freq, y0 % freq)
    p10 = _hash2((x0 + 1) % freq, y0 % freq)
    p01 = _hash2(x0 % freq, (y0 + 1) % freq)
    p11 = _hash2((x0 + 1) % freq, (y0 + 1) % freq)
    a = p00 + (p10 - p00) * sx
    b = p01 + (p11 - p01) * sx
    return a + (b - a) * sy


def gen_asphalt_clean(size=1024):
    """生成无缝多八度 FBM 细颗粒湿润深色港口沥青贴图（彻底消除周期斑点与花岗岩大裂纹！）。"""
    hmap = [0.5] * (size * size)
    alb = bytearray(size * size * 3)
    orm = bytearray(size * size * 3)
    for y in range(size):
        v = y / float(size)
        for x in range(size):
            u = x / float(size)
            n1 = _smooth_noise(u, v, 4) - 0.5
            n2 = _smooth_noise(u, v, 9) - 0.5
            n3 = _smooth_noise(u, v, 21) - 0.5
            fine = _hash2(x, y) - 0.5
            puddle = max(0.0, n1 * 0.9 + n2 * 0.55 - 0.08)
            tone = 36 + n1 * 12 + n2 * 8 + n3 * 9 + fine * 14 - puddle * 15
            rough = 0.76 - puddle * 0.52 + n3 * 0.12 + fine * 0.10
            idx = y * size + x
            hmap[idx] = 0.5 + fine * 0.34 + n3 * 0.24 + n2 * 0.12
            i3 = idx * 3
            alb[i3] = max(16, min(72, int(tone)))
            alb[i3 + 1] = max(18, min(76, int(tone + 2)))
            alb[i3 + 2] = max(21, min(82, int(tone + 5)))
            orm[i3] = 240
            orm[i3 + 1] = max(42, min(232, int(rough * 255)))
            orm[i3 + 2] = 0
    nrm = build_normal_from_height(hmap, size, size, strength=2.4)
    write_png_rgb(os.path.join(OUT_DIR, "T_CleanAsphalt_D.png"), size, size, alb)
    write_png_rgb(os.path.join(OUT_DIR, "T_CleanAsphalt_ORM.png"), size, size, orm)
    write_png_rgb(os.path.join(OUT_DIR, "T_CleanAsphalt_N.png"), size, size, nrm)


if __name__ == "__main__":
    gen_arch_trimsheet(1024)
    gen_detail_normal(512)
    gen_asphalt_clean(1024)
