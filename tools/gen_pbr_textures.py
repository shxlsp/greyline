# -*- coding: utf-8 -*-
"""纯标准库生成无缝平铺 PBR 贴图（Albedo sRGB PNG + Roughness 线性 PNG + Normal OpenGL PNG）。
不依赖 numpy/PIL。输出到 ArtGen/Textures/。
"""
import math, os, random, struct, time, zlib

OUT_DIR = r"C:\project\engine\greyline\ArtGen\Textures"
os.makedirs(OUT_DIR, exist_ok=True)
W = 256
H = 256


def write_png_rgb(path, data):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(data[y * stride:(y + 1) * stride])
    def chunk(tag, payload):
        c = struct.pack(">I", len(payload)) + tag + payload
        crc = struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        return c + crc
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def hash_val(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return (h & 0xFFFFFF) / 16777216.0


def vnoise(x, y, period, seed):
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    x0 = int(ix) % period
    x1 = (x0 + 1) % period
    y0 = int(iy) % period
    y1 = (y0 + 1) % period
    a = hash_val(x0, y0, seed)
    b = hash_val(x1, y0, seed)
    c = hash_val(x0, y1, seed)
    d = hash_val(x1, y1, seed)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy


def fbm(u, v, base_p, octaves, seed):
    val = 0.0
    amp = 0.5
    tot = 0.0
    p = base_p
    for o in range(octaves):
        val += amp * vnoise(u * p, v * p, p, seed + o * 37)
        tot += amp
        amp *= 0.5
        p *= 2
    return val / tot


def smooth(a, b, x):
    if x <= a: return 0.0
    if x >= b: return 1.0
    t = (x - a) / (b - a)
    return t * t * (3 - 2 * t)


def build_maps(name, fn, nrm_strength=2.4):
    t0 = time.time()
    albedo = bytearray(W * H * 3)
    rough = bytearray(W * H * 3)
    height = [0.0] * (W * H)
    for y in range(H):
        v = y / H
        for x in range(W):
            u = x / W
            r, g, b, ro, ht = fn(u, v, x, y)
            i = y * W + x
            albedo[i * 3] = max(0, min(255, int(r * 255)))
            albedo[i * 3 + 1] = max(0, min(255, int(g * 255)))
            albedo[i * 3 + 2] = max(0, min(255, int(b * 255)))
            rv = max(0, min(255, int(ro * 255)))
            rough[i * 3] = rough[i * 3 + 1] = rough[i * 3 + 2] = rv
            height[i] = ht
    nrm = bytearray(W * H * 3)
    for y in range(H):
        yu = (y - 1) % H
        yd = (y + 1) % H
        for x in range(W):
            xl = (x - 1) % W
            xr = (x + 1) % W
            dx = (height[y * W + xr] - height[y * W + xl]) * nrm_strength
            # OpenGL 法线：Y+ 向上（图像行号向下增大，因此取 yu - yd）
            dy = (height[yu * W + x] - height[yd * W + x]) * nrm_strength
            nx = -dx
            ny = dy
            nz = 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            i = (y * W + x) * 3
            nrm[i] = int((nx * inv * 0.5 + 0.5) * 255)
            nrm[i + 1] = int((ny * inv * 0.5 + 0.5) * 255)
            nrm[i + 2] = int((nz * inv * 0.5 + 0.5) * 255)
    write_png_rgb(os.path.join(OUT_DIR, name + "_D.png"), albedo)
    write_png_rgb(os.path.join(OUT_DIR, name + "_R.png"), rough)
    write_png_rgb(os.path.join(OUT_DIR, name + "_N.png"), nrm)
    print("built %-16s %.1fs" % (name, time.time() - t0), flush=True)


def concrete_fn(u, v, x, y):
    n1 = fbm(u, v, 4, 5, 11)
    n2 = fbm(u, v, 32, 3, 71)
    speck = hash_val(x, y, 991)
    # 水渍流痕
    drip = vnoise(u * 24.0, v * 2.0, 24, 331)
    # 气孔
    pore = smooth(0.82, 0.95, speck)
    val = 0.50 + (n1 - 0.5) * 0.20 + (n2 - 0.5) * 0.10 - (drip - 0.5) * 0.12 - pore * 0.22
    # 极浅施工模板缝（只占 1px 且颜色很淡，绝不是网格线）
    seam = (y % 128 == 0)
    if seam:
        val -= 0.045
    ro = 0.80 + (n2 - 0.5) * 0.18 + pore * 0.1
    ht = n2 * 0.5 + n1 * 0.5 - pore * 0.8
    return val * 1.02, val * 1.01, val * 0.99, ro, ht


def asphalt_fn(u, v, x, y):
    n1 = fbm(u, v, 6, 4, 51)
    grain = hash_val(x, y, 777)
    fine = vnoise(u * 128.0, v * 128.0, 128, 81)
    crack = abs(fbm(u, v, 8, 3, 201) - 0.5)
    crack_dark = smooth(0.012, 0.0, crack)
    # 骨料石子亮点
    peb = smooth(0.80, 0.96, grain)
    val = 0.235 + (n1 - 0.5) * 0.07 + (fine - 0.5) * 0.08 + peb * 0.11 - crack_dark * 0.10
    ro = 0.84 + (n1 - 0.5) * 0.12 - peb * 0.12
    ht = grain * 0.45 + fine * 0.35 - crack_dark * 1.4
    return val, val * 1.01, val * 1.03, ro, ht


def metal_fn(u, v, x, y):
    # 横向拉丝纹 + 磨痕 + 油污
    brush = hash_val(x, y // 1, 421) * 0.6 + hash_val(x, max(0, y - 1), 421) * 0.4
    grime = fbm(u, v, 5, 4, 301)
    scratch = smooth(0.86, 0.98, vnoise(u * 96.0, v * 5.0, 96, 509))
    stain = smooth(0.62, 0.85, grime)
    val = 0.68 + (brush - 0.5) * 0.12 - stain * 0.20 + scratch * 0.16
    ro = 0.36 + stain * 0.25 + (brush - 0.5) * 0.08 - scratch * 0.10
    ht = brush * 0.08 + scratch * 0.5 - stain * 0.15
    return val, val * 1.0, val * 1.01, ro, ht


def fabric_fn(u, v, x, y):
    # 考杜拉尼龙编织：经纬交叠
    wx = (x % 4)
    wy = (y % 4)
    over = 1.0 if ((x // 4 + y // 4) % 2 == 0) else -1.0
    weave = 0.5 + 0.5 * over * math.cos((wx - 1.5) * 1.2) * math.cos((wy - 1.5) * 1.2)
    mott = fbm(u, v, 8, 4, 601)
    crease = smooth(0.46, 0.5, fbm(u, v, 3, 3, 633)) * smooth(0.54, 0.5, fbm(u, v, 3, 3, 633))
    val = 0.76 + (weave - 0.5) * 0.16 + (mott - 0.5) * 0.14 - crease * 0.08
    ro = 0.90 + (weave - 0.5) * 0.06
    ht = weave * 0.6 + mott * 0.25
    return val, val * 1.0, val * 0.98, ro, ht


def paint_fn(u, v, x, y):
    # 工业漆面中性灰底 + 掉漆划痕 + 竖向流挂污渍 + 铆钉
    grime = fbm(u, v, 4, 4, 801)
    drip = smooth(0.62, 0.9, vnoise(u * 32.0, v * 3.0, 32, 811)) * (1.0 - v * 0.5)
    chip_n = vnoise(u * 48.0, v * 48.0, 48, 821) * 0.65 + fbm(u, v, 16, 2, 823) * 0.35
    chip = smooth(0.76, 0.80, chip_n)
    val = 0.86 - (grime - 0.5) * 0.12 - drip * 0.14 - chip * 0.42
    # 铆钉点（周期 64px）
    rx, ry = x % 64 - 32, y % 64 - 32
    rd2 = rx * rx + ry * ry
    riv = 1.0 if rd2 < 9 else 0.0
    val += riv * 0.05
    ro = 0.50 + grime * 0.22 + drip * 0.15 + chip * 0.12
    ht = (grime - 0.5) * 0.1 - chip * 0.6 + riv * 0.9
    return val, val * 0.995, val * 0.99, ro, ht


def carbon_fn(u, v, x, y):
    # 斜纹碳纤维：2x2 斜纹周期
    p = (x + y) % 8
    band = 1.0 if p < 4 else 0.0
    th = math.cos(((x - y) % 8) / 8.0 * 3.14159)
    val = 0.72 + band * 0.16 + th * 0.06
    ro = 0.30 + (1 - band) * 0.08
    ht = band * 0.4 + th * 0.2
    return val, val, val, ro, ht


if __name__ == "__main__":
    build_maps("T_Concrete", concrete_fn, 2.2)
    build_maps("T_Asphalt", asphalt_fn, 3.0)
    build_maps("T_MetalWorn", metal_fn, 1.8)
    build_maps("T_Fabric", fabric_fn, 2.4)
    build_maps("T_PaintMetal", paint_fn, 2.2)
    build_maps("T_CarbonWeave", carbon_fn, 1.6)
    print("ALL_PBR_TEXTURES_DONE", flush=True)
