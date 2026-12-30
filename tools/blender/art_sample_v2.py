# Greyline art sample v2 - detailed operator kit + checkpoint POI.
# Joshua rejected v1: too little detail, toy-like flat materials.
# v2 = procedural PBR texture sets (chipped paint, wear, grime, weave,
# concrete) + high-detail geometry (panel lines, bolts, straps, louvers,
# pipes, signage). Original work, Apex-referenced form/material language.
# Run: blender.exe -b --factory-startup -P tools/blender/art_sample_v2.py
import bpy, bmesh, math, os, json, random, struct, zlib
from mathutils import Vector, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEXDIR = os.path.join(ROOT, "ArtGen", "Textures", "ArtSampleV2")
BLENDDIR = os.path.join(ROOT, "ArtGen", "Blend", "ArtSample")
FBXDIR = os.path.join(ROOT, "ArtGen", "FBX", "ArtSample")
QADIR = os.path.join(ROOT, "reports", "art_sample", "qa_v2")
for d in (TEXDIR, BLENDDIR, FBXDIR, QADIR):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- textures
# Pure numpy procedural PBR sets. Each set: Base / Rough / Normal / AO.
import numpy as np

def save_png(path, arr):
    """arr: uint8 HxWx3 or HxW. Minimal PNG writer (no PIL dependency)."""
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)

def save_jpg(path, arr):
    """arr float 0-1 HxWx3 or HxW; save via Blender image (JPEG q88)."""
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    h, w, _ = arr.shape
    img = bpy.data.images.new("tmp_tex", w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[:, :, :3] = np.flipud(arr)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'JPEG'
    img.save()
    bpy.data.images.remove(img)

def vnoise(rng, h, w, cells):
    small = rng.random((cells + 1, cells + 1)).astype(np.float32)
    ys = np.linspace(0, cells, h); xs = np.linspace(0, cells, w)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    y1 = np.minimum(y0 + 1, cells); x1 = np.minimum(x0 + 1, cells)
    a = small[np.ix_(y0, x0)]; b = small[np.ix_(y0, x1)]
    c = small[np.ix_(y1, x0)]; d = small[np.ix_(y1, x1)]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(rng, h, w, base=4, octaves=5):
    out = np.zeros((h, w), np.float32); amp, tot, cells = 1.0, 0.0, base
    for _ in range(octaves):
        out += amp * vnoise(rng, h, w, cells); tot += amp
        amp *= 0.55; cells *= 2
    return out / tot

# 5x7 bitmap font for stencil decals (original markings only)
FONT = {
 'A':[0x7E,0x11,0x11,0x11,0x7E],'B':[0x7F,0x49,0x49,0x49,0x36],
 'C':[0x3E,0x41,0x41,0x41,0x22],'D':[0x7F,0x41,0x41,0x22,0x1C],
 'E':[0x7F,0x49,0x49,0x49,0x41],'F':[0x7F,0x48,0x48,0x48,0x40],
 'G':[0x3E,0x41,0x49,0x49,0x7A],'H':[0x7F,0x08,0x08,0x08,0x7F],
 'I':[0x00,0x41,0x7F,0x41,0x00],'K':[0x7F,0x08,0x14,0x22,0x41],
 'L':[0x7F,0x01,0x01,0x01,0x01],'M':[0x7F,0x20,0x10,0x20,0x7F],
 'N':[0x7F,0x10,0x08,0x04,0x7F],'O':[0x3E,0x41,0x41,0x41,0x3E],
 'P':[0x7F,0x48,0x48,0x48,0x30],'R':[0x7F,0x48,0x4C,0x4A,0x31],
 'S':[0x26,0x49,0x49,0x49,0x32],'T':[0x40,0x40,0x7F,0x40,0x40],
 'U':[0x7E,0x01,0x01,0x01,0x7E],'V':[0x7C,0x02,0x01,0x02,0x7C],
 'W':[0x7F,0x02,0x0C,0x02,0x7F],'X':[0x63,0x14,0x08,0x14,0x63],
 'Y':[0x70,0x08,0x07,0x08,0x70],'Z':[0x61,0x51,0x49,0x45,0x43],
 '0':[0x3E,0x51,0x49,0x45,0x3E],'1':[0x00,0x42,0x7F,0x40,0x00],
 '2':[0x42,0x61,0x51,0x49,0x46],'3':[0x22,0x41,0x49,0x49,0x36],
 '4':[0x18,0x14,0x12,0x7F,0x10],'5':[0x7F,0x45,0x45,0x45,0x39],
 '6':[0x3C,0x4A,0x49,0x49,0x30],'7':[0x40,0x47,0x48,0x50,0x60],
 '8':[0x36,0x49,0x49,0x49,0x36],'9':[0x06,0x49,0x49,0x29,0x1E],
 '-':[0x08,0x08,0x08,0x08,0x08],'/':[0x02,0x04,0x08,0x10,0x20],
 '.':[0x00,0x00,0x01,0x00,0x00],' ':[0,0,0,0,0],
}
def draw_text(img, text, x, y, scale, color, alpha=0.85):
    h, w = img.shape[:2]
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        for gx, col in enumerate(glyph):
            for gy in range(7):
                if col & (1 << (6 - gy)):
                    for dy in range(scale):
                        for dx in range(scale):
                            px, py = cx + gx * scale + dx, y + gy * scale + dy
                            if 0 <= px < w and 0 <= py < h:
                                img[py, px] = img[py, px] * (1 - alpha) + np.array(color) * alpha
        cx += 6 * scale
    return cx

def rect(img, x0, y0, x1, y1, color, alpha=1.0):
    h, w = img.shape[:2]
    x0, x1 = max(0, x0), min(w, x1); y0, y1 = max(0, y0), min(h, y1)
    if x1 > x0 and y1 > y0:
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - alpha) + np.array(color, np.float32) * alpha

def make_set(name, size, base_rgb, rough_base, seed, kind):
    """kind: painted / fabric / concrete / metal / rubber"""
    rng = np.random.default_rng(seed)
    h = w = size
    blotch = fbm(rng, h, w, 3, 5)
    grain = fbm(rng, h, w, 64, 3)
    fine = rng.random((h, w)).astype(np.float32)
    base = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        base[:, :, i] = base_rgb[i]
    # large tonal variation + grain: kills flat toy color
    tone = 0.82 + 0.36 * blotch + 0.10 * (grain - 0.5) + 0.05 * (fine - 0.5)
    base *= tone[:, :, None]
    height = 0.5 + 0.25 * (grain - 0.5)
    rough = np.clip(rough_base + 0.35 * (blotch - 0.5) + 0.15 * (grain - 0.5), 0.05, 1.0)
    ao = np.clip(0.78 + 0.30 * blotch, 0, 1)

    if kind in ("painted", "metal"):
        # panel border inset + inner seams (reads per-part at 2-5 m)
        m = int(size * 0.045); lw = max(2, size // 256)
        dark = tuple(c * 0.35 for c in base_rgb)
        for (x0, y0, x1, y1) in [(m, m, w - m, m + lw), (m, h - m - lw, w - m, h - m),
                                 (m, m, m + lw, h - m), (w - m - lw, m, w - m, h - m)]:
            rect(base, x0, y0, x1, y1, dark, 0.75)
            height[y0:y1, x0:x1] -= 0.35
        # secondary seam lines
        for frac in (0.34, 0.67):
            p = int(size * frac)
            rect(base, m, p, w - m, p + lw // 2 + 1, dark, 0.45)
            height[p:p + lw // 2 + 1, m:w - m] -= 0.2
        # rivet dots along border
        step = size // 12
        for i in range(step, size - step // 2, step):
            for (px, py) in [(i, m + lw * 2), (i, h - m - lw * 3),
                             (m + lw * 2, i), (w - m - lw * 3, i)]:
                r = max(2, size // 170)
                rect(base, px - r, py - r, px + r, py + r, (0.16, 0.17, 0.19), 0.9)
                height[py - r:py + r, px - r:px + r] += 0.3
        # paint chips -> primer / bare metal
        nchip = size // 3
        for _ in range(nchip):
            cx, cy = rng.integers(0, w), rng.integers(0, h)
            r = int(rng.integers(1, max(3, size // 90)))
            col = (0.48, 0.50, 0.53) if rng.random() < 0.6 else (0.30, 0.27, 0.23)
            rect(base, cx - r, cy - r // 2, cx + r, cy + r // 2 + 1, col, 0.78)
            height[cy - r // 2:cy + r // 2 + 1, cx - r:cx + r] -= 0.12
            rough[cy - r:cy + r, cx - r:cx + r] = np.clip(
                rough[cy - r:cy + r, cx - r:cx + r] - 0.25, 0.08, 1)
        # scratches
        for _ in range(size // 8):
            x, y = rng.integers(0, w), rng.integers(0, h)
            ln = int(rng.integers(size // 40, size // 6))
            ang = rng.random() * math.pi
            for t in range(ln):
                px = int(x + math.cos(ang) * t); py = int(y + math.sin(ang) * t)
                if 0 <= px < w and 0 <= py < h:
                    base[py, px] = base[py, px] * 0.35 + np.array((0.5, 0.52, 0.55)) * 0.65
                    height[py, px] -= 0.15
        # grime streaks running down + dust at bottom
        for _ in range(size // 10):
            x = int(rng.integers(0, w)); y0 = int(rng.integers(0, h // 2))
            ln = int(rng.integers(h // 8, h // 2)); wd = int(rng.integers(2, size // 60 + 2))
            for t in range(ln):
                a = 0.11 * (1 - t / ln)
                rect(base, x, y0 + t, x + wd, y0 + t + 1, (0.16, 0.14, 0.11), a)
        dust = np.linspace(0, 1, h)[:, None] ** 3
        base = base * (1 - 0.28 * dust[:, :, None]) + np.array((0.36, 0.31, 0.24)) * 0.28 * dust[:, :, None]
        rough = np.clip(rough + 0.25 * dust, 0, 1)
        ao = np.clip(ao - 0.25 * dust, 0, 1)
    elif kind == "fabric":
        # woven normal + stitched seams + faded patches
        yy, xx = np.mgrid[0:h, 0:w]
        weave = ((xx // 3 + yy // 3) % 2).astype(np.float32)
        height = 0.5 + 0.30 * (weave - 0.5) + 0.12 * (grain - 0.5)
        base *= (0.88 + 0.24 * weave)[:, :, None]
        for frac in (0.25, 0.5, 0.75):
            p = int(size * frac)
            for i in range(0, size, size // 64):
                rect(base, i, p, i + size // 128, p + 2, (0.55, 0.52, 0.42), 0.8)
            height[p:p + 2, :] -= 0.2
        dust = np.linspace(0, 1, h)[:, None] ** 2
        base = base * (1 - 0.22 * dust[:, :, None]) + np.array((0.34, 0.30, 0.23)) * 0.22 * dust[:, :, None]
    elif kind == "concrete":
        # formwork seams, tie holes, aggregate speckle, water stains, cracks
        for frac in (0.0, 0.5):
            p = int(size * frac)
            rect(base, 0, p, w, p + 3, (0.20, 0.20, 0.19), 0.7); height[p:p + 3, :] -= 0.3
            rect(base, p, 0, p + 3, h, (0.20, 0.20, 0.19), 0.7); height[:, p:p + 3] -= 0.3
        for fy in (0.25, 0.75):
            for fx in (0.25, 0.75):
                cx, cy = int(size * fx), int(size * fy); r = size // 64
                rect(base, cx - r, cy - r, cx + r, cy + r, (0.24, 0.24, 0.23), 0.75)
                height[cy - r:cy + r, cx - r:cx + r] -= 0.4
        speck = rng.random((h, w)) > 0.997
        base[speck] *= 0.55
        speck2 = rng.random((h, w)) > 0.997
        base[speck2] = np.minimum(base[speck2] * 1.5, 1.0)
        height += 0.35 * (fbm(rng, h, w, 96, 2) - 0.5)
        for _ in range(size // 6):
            x = int(rng.integers(0, w)); y0 = int(rng.integers(0, h // 3))
            ln = int(rng.integers(h // 6, h // 2)); wd = int(rng.integers(3, size // 40))
            for t in range(ln):
                rect(base, x, y0 + t, x + wd, y0 + t + 1, (0.22, 0.21, 0.18), 0.10 * (1 - t / ln))
        for _ in range(14):  # cracks
            x, y = rng.integers(0, w), rng.integers(0, h)
            for t in range(int(rng.integers(60, 300))):
                x += int(rng.integers(-2, 3)); y += int(rng.integers(0, 3))
                if 0 <= x < w and 0 <= y < h:
                    base[y, x] *= 0.45; height[y, x] -= 0.3
        dust = np.linspace(0, 1, h)[:, None] ** 3
        base = base * (1 - 0.30 * dust[:, :, None]) + np.array((0.33, 0.29, 0.22)) * 0.30 * dust[:, :, None]
    elif kind == "rubber":
        yy, xx = np.mgrid[0:h, 0:w]
        tread = (((xx + yy) // (size // 24)) % 2).astype(np.float32)
        height = 0.5 + 0.4 * (tread - 0.5) + 0.1 * (grain - 0.5)
        base *= (0.85 + 0.3 * tread)[:, :, None]

    # normal from height (Sobel)
    gx = np.gradient(height, axis=1); gy = np.gradient(height, axis=0)
    strength = 2.2
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(height)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / ln, ny / ln, nz / ln], axis=-1) * 0.5 + 0.5
    save_jpg(os.path.join(TEXDIR, f"T_{name}_Base.jpg"), np.clip(base, 0, 1))
    save_jpg(os.path.join(TEXDIR, f"T_{name}_Rough.jpg"), np.clip(rough, 0, 1))
    save_png(os.path.join(TEXDIR, f"T_{name}_Normal.png"),
             (np.clip(normal, 0, 1) * 255).astype(np.uint8))
    save_jpg(os.path.join(TEXDIR, f"T_{name}_AO.jpg"), np.clip(ao, 0, 1))
    return name

def decal_textures():
    # Operator stencil sheet applied on chest plate via its own material
    rng = np.random.default_rng(77)
    s = 2048
    img = np.zeros((s, s, 3), np.float32) + np.array((0.80, 0.83, 0.86))
    img *= (0.86 + 0.28 * fbm(rng, s, s, 4, 5))[:, :, None]
    draw_text(img, "GL-07", 180, 240, 52, (0.10, 0.11, 0.13), 0.92)
    draw_text(img, "GREYLINE", 180, 680, 26, (0.10, 0.11, 0.13), 0.85)
    draw_text(img, "ASH SURGE UNIT", 180, 940, 18, (0.75, 0.22, 0.05), 0.9)
    rect(img, 180, 1200, 1400, 1280, (0.85, 0.30, 0.06), 0.95)
    draw_text(img, "NO STEP", 220, 1320, 16, (0.10, 0.11, 0.13), 0.8)
    for i in range(40):  # barcode
        if rng.random() < 0.6:
            rect(img, 180 + i * 24, 1560, 180 + i * 24 + 12, 1800, (0.08, 0.09, 0.10), 0.9)
    for _ in range(500):
        cx, cy = rng.integers(0, s), rng.integers(0, s)
        r = int(rng.integers(1, 9))
        rect(img, cx - r, cy - r // 2, cx + r, cy + r // 2 + 1, (0.40, 0.42, 0.45), 0.9)
    save_jpg(os.path.join(TEXDIR, "T_DecalOperator_Base.jpg"), np.clip(img, 0, 1))
    # Checkpoint sign
    w, h = 2048, 1024
    img = np.zeros((h, w, 3), np.float32) + np.array((0.13, 0.15, 0.17))
    img *= (0.85 + 0.3 * fbm(rng, h, w, 4, 4))[:, :, None]
    rect(img, 0, 0, w, 52, (0.85, 0.32, 0.06), 1.0)
    rect(img, 0, h - 52, w, h, (0.85, 0.32, 0.06), 1.0)
    draw_text(img, "CHECKPOINT", 120, 160, 44, (0.92, 0.93, 0.94), 0.95)
    draw_text(img, "07", 1520, 140, 60, (0.95, 0.45, 0.10), 0.95)
    draw_text(img, "GREYLINE CONTROL", 120, 600, 22, (0.75, 0.80, 0.84), 0.9)
    draw_text(img, "STOP - ID CHECK", 120, 800, 22, (0.95, 0.70, 0.20), 0.92)
    for _ in range(260):
        cx, cy = rng.integers(0, w), rng.integers(0, h)
        r = int(rng.integers(1, 7))
        rect(img, cx - r, cy - r // 2, cx + r, cy + r // 2 + 1, (0.45, 0.46, 0.48), 0.85)
    save_jpg(os.path.join(TEXDIR, "T_SignCheckpoint_Base.jpg"), np.clip(img, 0, 1))
    # Hazard stripe band, worn
    s = 1024
    yy, xx = np.mgrid[0:s, 0:s]
    stripe = (((xx + yy) // 64) % 2).astype(np.float32)
    img = np.zeros((s, s, 3), np.float32)
    img[:] = np.array((0.10, 0.10, 0.11))
    img[stripe > 0.5] = np.array((0.88, 0.62, 0.10))
    img *= (0.75 + 0.45 * fbm(rng, s, s, 6, 5))[:, :, None]
    for _ in range(700):
        cx, cy = rng.integers(0, s), rng.integers(0, s)
        r = int(rng.integers(1, 8))
        rect(img, cx - r, cy - r // 2, cx + r, cy + r // 2 + 1, (0.38, 0.36, 0.33), 0.9)
    save_jpg(os.path.join(TEXDIR, "T_HazardBand_Base.jpg"), np.clip(img, 0, 1))

TEX_SETS = [
    # name, size, base sRGB-ish, rough, seed, kind
    ("ArmorWhite", 2048, (0.78, 0.81, 0.84), 0.46, 11, "painted"),
    ("ArmorGraphite", 2048, (0.16, 0.18, 0.21), 0.48, 12, "painted"),
    ("PaintOrange", 2048, (0.82, 0.30, 0.07), 0.50, 13, "painted"),
    ("FabricOlive", 2048, (0.23, 0.26, 0.20), 0.94, 14, "fabric"),
    ("FabricBlack", 2048, (0.10, 0.11, 0.11), 0.95, 15, "fabric"),
    ("Concrete", 2048, (0.52, 0.51, 0.48), 0.92, 16, "concrete"),
    ("MetalDark", 2048, (0.30, 0.33, 0.37), 0.42, 17, "metal"),
    ("Rubber", 1024, (0.09, 0.09, 0.10), 0.96, 18, "rubber"),
]

# ---------------------------------------------------------------- materials
MATS = {}
def make_material(name, tex=None, color=(0.5, 0.5, 0.5), metallic=0.0,
                  rough=0.6, emission=None, emission_strength=0.0,
                  alpha=1.0, uv_scale=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        m.surface_render_method = 'DITHERED'
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if tex:
        nodes, links = m.node_tree.nodes, m.node_tree.links
        tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
        mp = nodes.new("ShaderNodeMapping"); mp.location = (-720, 0)
        mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        links.new(tc.outputs["UV"], mp.inputs["Vector"])
        def img_node(suffix, y, noncolor=False):
            n = nodes.new("ShaderNodeTexImage"); n.location = (-480, y)
            ext = "png" if suffix == "Normal" else "jpg"
            path = os.path.join(TEXDIR, f"T_{tex}_{suffix}.{ext}")
            n.image = bpy.data.images.load(path)
            if noncolor:
                n.image.colorspace_settings.name = 'Non-Color'
            links.new(mp.outputs["Vector"], n.inputs["Vector"])
            return n
        base = img_node("Base", 300)
        links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
        rgh = img_node("Rough", 40, True)
        links.new(rgh.outputs["Color"], bsdf.inputs["Roughness"])
        nrm_img = img_node("Normal", -220, True)
        nmap = nodes.new("ShaderNodeNormalMap"); nmap.location = (-220, -220)
        nmap.inputs["Strength"].default_value = 0.9
        links.new(nrm_img.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        ao = img_node("AO", -480, True)
        mix = nodes.new("ShaderNodeMixRGB"); mix.location = (-220, 300)
        mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 0.55
        links.new(base.outputs["Color"], mix.inputs[1])
        links.new(ao.outputs["Color"], mix.inputs[2])
        links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    MATS[name] = m
    return m

def build_materials():
    make_material("MI_ArtV2_ArmorWhite", "ArmorWhite", metallic=0.25, rough=0.46)
    make_material("MI_ArtV2_ArmorGraphite", "ArmorGraphite", metallic=0.55, rough=0.48)
    make_material("MI_ArtV2_PaintOrange", "PaintOrange", metallic=0.20, rough=0.50)
    make_material("MI_ArtV2_FabricOlive", "FabricOlive", metallic=0.0, rough=0.94, uv_scale=2.0)
    make_material("MI_ArtV2_FabricBlack", "FabricBlack", metallic=0.0, rough=0.95, uv_scale=2.0)
    make_material("MI_ArtV2_Concrete", "Concrete", metallic=0.0, rough=0.92)
    make_material("MI_ArtV2_MetalDark", "MetalDark", metallic=0.85, rough=0.42)
    make_material("MI_ArtV2_Ground", "Concrete", metallic=0.0, rough=0.95, uv_scale=0.18)
    make_material("MI_ArtV2_Rubber", "Rubber", metallic=0.0, rough=0.96, uv_scale=2.0)
    make_material("MI_ArtV2_DecalOperator", None, color=(0.8, 0.83, 0.86), metallic=0.2, rough=0.5)
    # decal / sign / hazard use single base textures
    for name, fname, rough, metal in [
            ("MI_ArtV2_DecalOperator", "T_DecalOperator_Base.jpg", 0.5, 0.2),
            ("MI_ArtV2_Sign", "T_SignCheckpoint_Base.jpg", 0.45, 0.3),
            ("MI_ArtV2_Hazard", "T_HazardBand_Base.jpg", 0.62, 0.1)]:
        m = MATS.get(name) or make_material(name, None, rough=rough, metallic=metal)
        bsdf = m.node_tree.nodes["Principled BSDF"]
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.location = (-400, 300)
        n.image = bpy.data.images.load(os.path.join(TEXDIR, fname))
        m.node_tree.links.new(n.outputs["Color"], bsdf.inputs["Base Color"])
    make_material("MI_ArtV2_VisorGlass", None, color=(0.05, 0.35, 0.42),
                  metallic=0.1, rough=0.08, emission=(0.10, 0.75, 0.88),
                  emission_strength=1.1, alpha=0.92)
    make_material("MI_ArtV2_WindowGlass", None, color=(0.35, 0.55, 0.60),
                  metallic=0.1, rough=0.06, alpha=0.45)
    make_material("MI_ArtV2_LampWarm", None, color=(1.0, 0.8, 0.55),
                  rough=0.3, emission=(1.0, 0.72, 0.40), emission_strength=3.0)
    make_material("MI_ArtV2_LampWarm", None, color=(0.2, 1.0, 0.4),
                  rough=0.4, emission=(0.2, 1.0, 0.4), emission_strength=2.0)
    make_material("MI_ArtV2_LampWarm", None, color=(1.0, 0.2, 0.15),
                  rough=0.4, emission=(1.0, 0.2, 0.15), emission_strength=2.0)

# ---------------------------------------------------------------- geometry
COLL = {}
PIECES = {}
CURRENT_PIECE = ["Undersuit"]
def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    COLL[name] = c
    return c

def finish(obj, coll, mat=None, bevel=0.0, smooth=False):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COLL[coll].objects.link(obj)
    if mat:
        obj.data.materials.append(MATS[mat])
    if bevel > 0:
        mod = obj.modifiers.new("bev", 'BEVEL')
        mod.width = bevel; mod.segments = 1
        mod.limit_method = 'ANGLE'
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if coll == "Operator":
        PIECES.setdefault(CURRENT_PIECE[0], []).append(obj)
    return obj

_counter = [0]
def nm(prefix):
    _counter[0] += 1
    return f"{prefix}_{_counter[0]:03d}"

def box(coll, mat, loc, dims, rot=(0, 0, 0), bevel=0.004, prefix="Box"):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object; o.name = nm(prefix)
    o.dimensions = dims
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, coll, mat, bevel)

def cyl(coll, mat, loc, radius, depth, rot=(0, 0, 0), verts=20, prefix="Cyl",
        radius2=None):
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius,
                                            depth=depth, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius,
                                        radius2=radius2, depth=depth, location=loc)
    o = bpy.context.active_object; o.name = nm(prefix)
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    return finish(o, coll, mat, 0.0, smooth=True)

def sph(coll, mat, loc, scale, rot=(0, 0, 0), prefix="Sph"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=loc)
    o = bpy.context.active_object; o.name = nm(prefix)
    o.scale = scale
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, coll, mat, 0.0, smooth=True)

def torus(coll, mat, loc, major, minor, rot=(0, 0, 0), prefix="Tor"):
    bpy.ops.mesh.primitive_torus_add(major_segments=18, minor_segments=8,
                                     major_radius=major, minor_radius=minor,
                                     location=loc)
    o = bpy.context.active_object; o.name = nm(prefix)
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    return finish(o, coll, mat, 0.0, smooth=True)

def bolt_row(coll, start, end, spacing=0.12, r=0.011, mat="MI_ArtV2_MetalDark",
             rot=(90, 0, 0)):
    """Hex bolts every 8-15 cm (Aubrey standard v2)."""
    a, b = Vector(start), Vector(end)
    n = max(2, int((b - a).length / spacing) + 1)
    for i in range(n):
        p = a.lerp(b, i / (n - 1))
        cyl(coll, mat, tuple(p), r, r * 1.1, rot=rot, verts=6, prefix="Bolt")

def plate(coll, mat, loc, dims, rot=(0, 0, 0), bevel=0.006, bolts=True,
          bolt_rot=(90, 0, 0)):
    """Armor/panel plate with corner bolts on its front (+X local) face."""
    o = box(coll, mat, loc, dims, rot=rot, bevel=bevel, prefix="Plate")
    if bolts:
        # bolts in plate local frame, transformed manually (rot about Y/Z/X small)
        e = Euler([math.radians(a) for a in rot])
        mtx = e.to_matrix()
        dx, dy, dz = dims[0] / 2 + 0.002, dims[1] / 2 - 0.025, dims[2] / 2 - 0.025
        pts = []
        ny = max(2, int(dims[1] / 0.13) + 1)
        nz = max(2, int(dims[2] / 0.13) + 1)
        for i in range(ny):
            y = -dy + 2 * dy * i / (ny - 1) if ny > 1 else 0
            pts += [(dx, y, dz), (dx, y, -dz)]
        for i in range(1, nz - 1):
            z = -dz + 2 * dz * i / (nz - 1)
            pts += [(dx, dy, z), (dx, -dy, z)]
        for p in pts:
            wp = Vector(loc) + mtx @ Vector(p)
            cyl(coll, "MI_ArtV2_MetalDark", tuple(wp), 0.009, 0.010,
                rot=(rot[0] + bolt_rot[0], rot[1], rot[2]), verts=6, prefix="Bolt")
    return o

def strap(coll, loc, radius, width=0.028, rot=(0, 0, 0), mat="MI_ArtV2_FabricBlack"):
    # flat band around a limb: open cylinder shell approximated by torus squashed
    o = torus(coll, mat, loc, radius, width / 2, rot=rot, prefix="Strap")
    o.scale = (1, 1, 0.55)
    return o

def cable(coll, points, radius=0.012, mat="MI_ArtV2_ArmorGraphite"):
    cu = bpy.data.curves.new(nm("Cable"), 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(cu.name, cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    return finish(o, coll, mat, 0.0, smooth=True)

def text_mesh(coll, text, loc, size, mat, rot=(90, 0, 90)):
    cu = bpy.data.curves.new(nm("Text"), 'FONT')
    cu.body = text; cu.size = size; cu.extrude = 0.004
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(cu.name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    return finish(o, coll, mat, 0.0)

def limb(coll, mat, a, b, r1, r2=None, verts=18, prefix="Limb"):
    a, b = Vector(a), Vector(b)
    mid = (a + b) / 2; d = b - a; length = d.length
    o = cyl(coll, mat, tuple(mid), r1, length, verts=verts, prefix=prefix,
            radius2=r2 if r2 is not None else r1)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o

def build_operator():
    C = "Operator"
    W, G, O = "MI_ArtV2_ArmorWhite", "MI_ArtV2_ArmorGraphite", "MI_ArtV2_PaintOrange"
    FO, FB, MD, RB = ("MI_ArtV2_FabricOlive", "MI_ArtV2_FabricBlack",
                      "MI_ArtV2_MetalDark", "MI_ArtV2_Rubber")
    # ---- soft undersuit (fabric, tapered, joint spheres) ----
    # torso: tapered chest->waist, slight forward lean planes via scaled cones
    torso = cyl(C, FO, (0, 0, 1.28), 0.165, 0.52, verts=24, prefix="Torso", radius2=0.205)
    torso.scale = (0.74, 0.98, 1.0)
    pelvis = sph(C, FO, (0, 0, 1.00), (0.145, 0.175, 0.13), prefix="Pelvis")
    cyl(C, FB, (0, 0, 1.56), 0.062, 0.10, verts=16, prefix="Neck")  # collar
    torus(C, FB, (0, 0, 1.52), 0.085, 0.022, prefix="CollarRing")
    for s in (-1, 1):  # arms: shoulder-elbow-wrist, slight A-pose
        sh = (0, s * 0.235, 1.48); el = (0.01, s * 0.30, 1.20); wr = (0.03, s * 0.33, 0.94)
        sph(C, FO, sh, (0.085, 0.085, 0.085), prefix="ShoulderJ")
        limb(C, FO, sh, el, 0.060, 0.050, prefix="UpperArm")
        sph(C, FB, el, (0.055, 0.055, 0.055), prefix="ElbowJ")
        limb(C, FO, el, wr, 0.050, 0.042, prefix="Forearm")
        # glove: palm + fingers block + thumb
        box(C, FB, (0.035, s * 0.335, 0.875), (0.075, 0.045, 0.11), bevel=0.015, prefix="Glove")
        box(C, RB, (0.045, s * 0.335, 0.815), (0.07, 0.042, 0.035), bevel=0.01, prefix="Fingers")
        box(C, FB, (0.07, s * 0.315, 0.90), (0.03, 0.025, 0.07),
            rot=(0, -15, 0), bevel=0.008, prefix="Thumb")
        strap(C, (0.025, s * 0.328, 0.985), 0.052)  # wrist strap
    for s in (-1, 1):  # legs: hip-knee-ankle
        hip = (0, s * 0.105, 0.97); knee = (0.015, s * 0.115, 0.55); ank = (0, s * 0.12, 0.14)
        limb(C, FO, hip, knee, 0.093, 0.068, prefix="Thigh")
        sph(C, FB, knee, (0.065, 0.065, 0.065), prefix="KneeJ")
        limb(C, FO, knee, ank, 0.066, 0.048, prefix="Shin")
        # boot: sole with tread, toe cap, heel, upper, ankle strap
        box(C, RB, (0.035, s * 0.12, 0.026), (0.27, 0.10, 0.05), bevel=0.012, prefix="Sole")
        for i in range(6):
            box(C, RB, (-0.07 + i * 0.045, s * 0.12, 0.006), (0.03, 0.11, 0.014),
                bevel=0.003, prefix="Tread")
        box(C, FB, (0.02, s * 0.12, 0.088), (0.23, 0.09, 0.08), bevel=0.02, prefix="Boot")
        sph(C, G, (0.13, s * 0.12, 0.07), (0.045, 0.047, 0.038), prefix="ToeCap")
        box(C, G, (-0.085, s * 0.12, 0.10), (0.05, 0.09, 0.13), bevel=0.01, prefix="Heel")
        strap(C, (0, s * 0.12, 0.165), 0.058)
        box(C, MD, (0.06, s * 0.12, 0.165), (0.03, 0.05, 0.035), bevel=0.004, prefix="Buckle")
    CURRENT_PIECE[0] = "Helmet"
    # ---- helmet ----
    sph(C, W, (-0.01, 0, 1.705), (0.125, 0.115, 0.135), prefix="HelmetShell")
    plate(C, W, (0.085, 0, 1.76), (0.07, 0.17, 0.10), rot=(0, -18, 0), bevel=0.015)  # brow
    box(C, "MI_ArtV2_VisorGlass", (0.105, 0, 1.705), (0.045, 0.165, 0.055),
        rot=(0, -8, 0), bevel=0.012, prefix="Visor")
    box(C, MD, (0.115, 0, 1.742), (0.03, 0.175, 0.016), bevel=0.004, prefix="VisorFrameT")
    box(C, MD, (0.115, 0, 1.668), (0.03, 0.175, 0.016), bevel=0.004, prefix="VisorFrameB")
    plate(C, G, (0.09, 0, 1.615), (0.08, 0.15, 0.075), rot=(0, 14, 0), bevel=0.012)  # chin guard
    for i in range(4):  # chin vents
        box(C, G, (0.132, -0.045 + i * 0.03, 1.615), (0.012, 0.016, 0.045),
            rot=(0, 14, 0), bevel=0.002, prefix="Vent")
    for s in (-1, 1):  # side pods, ear covers, lamps
        cyl(C, G, (0, s * 0.115, 1.69), 0.052, 0.035, rot=(90, 0, 0), verts=20, prefix="EarPod")
        cyl(C, MD, (0, s * 0.135, 1.69), 0.032, 0.012, rot=(90, 0, 0), verts=16, prefix="EarCap")
        box(C, O if s > 0 else G, (0.075, s * 0.105, 1.775), (0.09, 0.03, 0.035),
            rot=(0, -10, s * 6), bevel=0.006, prefix="HelmetLamp")
        box(C, "MI_ArtV2_LampWarm", (0.122, s * 0.105, 1.775), (0.008, 0.02, 0.024),
            bevel=0.002, prefix="LampLens")
    box(C, O, (-0.03, 0, 1.845), (0.16, 0.018, 0.035), rot=(0, 6, 0),
        bevel=0.006, prefix="HelmetFin")  # asymmetric ID fin
    cyl(C, MD, (-0.115, -0.07, 1.86), 0.004, 0.24, rot=(8, 6, 0), verts=8, prefix="Antenna")
    sph(C, "MI_ArtV2_LampWarm", (-0.13, -0.085, 1.975), (0.009, 0.009, 0.009), prefix="AntTip")
    cable(C, [(-0.10, 0.08, 1.66), (-0.16, 0.13, 1.52), (-0.17, 0.10, 1.40)], 0.011)
    CURRENT_PIECE[0] = "ChestRig"
    # ---- chest rig: layered plates, decal plate, pouches ----
    plate(C, W, (0.135, 0, 1.415), (0.055, 0.34, 0.20), rot=(0, -7, 0), bevel=0.014)
    plate(C, W, (0.168, -0.055, 1.43), (0.012, 0.20, 0.16),
          rot=(0, -7, 0), bevel=0.004, bolts=False)
    decal_plane(C, "MI_ArtV2_DecalOperator", (0.176, -0.055, 1.43), 0.19, 0.15)
    plate(C, G, (0.145, 0.115, 1.42), (0.04, 0.10, 0.17), rot=(0, -7, 0), bevel=0.01)
    plate(C, W, (0.125, 0, 1.27), (0.05, 0.30, 0.11), rot=(0, 5, 0), bevel=0.012)
    plate(C, G, (0.11, 0, 1.175), (0.045, 0.26, 0.09), rot=(0, 10, 0), bevel=0.01)
    box(C, O, (0.165, 0, 1.335), (0.02, 0.30, 0.028), rot=(0, -3, 0), bevel=0.004, prefix="ChestStripe")
    for i, y in enumerate((-0.105, 0.0, 0.105)):  # mag pouches with flap+strap
        box(C, FO, (0.175, y, 1.205), (0.075, 0.085, 0.15), bevel=0.012, prefix="MagPouch")
        box(C, FO, (0.185, y, 1.265), (0.06, 0.09, 0.045), rot=(0, -12, 0),
            bevel=0.008, prefix="PouchFlap")
        box(C, MD, (0.215, y, 1.21), (0.012, 0.03, 0.09), bevel=0.003, prefix="PouchStrap")
        box(C, MD, (0.20, y, 1.285), (0.035, 0.045, 0.02), bevel=0.003, prefix="MagTop")
    for s in (-1, 1):  # side pouches, radio, grenades
        box(C, FO, (0.02, s * 0.215, 1.24), (0.16, 0.07, 0.17), bevel=0.014, prefix="SidePouch")
        box(C, FO, (0.02, s * 0.255, 1.30), (0.13, 0.02, 0.06), bevel=0.006, prefix="SideFlap")
    box(C, G, (0.10, -0.20, 1.44), (0.05, 0.07, 0.13), bevel=0.008, prefix="Radio")
    cyl(C, MD, (0.10, -0.20, 1.56), 0.005, 0.14, verts=8, prefix="RadioAnt")
    box(C, O, (0.128, -0.20, 1.48), (0.006, 0.02, 0.02), prefix="RadioLED")
    for i in range(2):
        cyl(C, G, (0.13, 0.185, 1.13 - i * 0.085), 0.028, 0.075, verts=14, prefix="Grenade")
        cyl(C, O, (0.13, 0.185, 1.172 - i * 0.085), 0.030, 0.014, verts=14, prefix="GrenBand")
    # belt + buckle + hip pouches
    belt = cyl(C, FO, (0, 0, 1.075), 0.175, 0.055, verts=24, prefix="Belt")
    belt.scale = (0.80, 1.08, 1.0)
    box(C, MD, (0.145, 0, 1.075), (0.025, 0.09, 0.045), bevel=0.005, prefix="BeltBuckle")
    for s in (-1, 1):
        box(C, FO, (-0.02, s * 0.20, 1.03), (0.13, 0.06, 0.13), bevel=0.012, prefix="HipPouch")
    CURRENT_PIECE[0] = "Pauldron"
    # ---- pauldrons: 3 layered shells + trim + bolts ----
    for s in (-1, 1):
        for i, (dy, dz, sc) in enumerate([(0.235, 1.525, 1.0), (0.255, 1.482, 0.92), (0.27, 1.44, 0.82)]):
            sh = sph(C, W if i < 2 else G, (0, s * dy, dz),
                     (0.105 * sc, 0.068 * sc, 0.042 * sc), prefix="Pauldron")
        box(C, O, (0.0, s * 0.305, 1.50), (0.09, 0.018, 0.030),
            rot=(0, 0, s * -8), bevel=0.005, prefix="PauldronTrim")
        bolt_row(C, (0.085, s * 0.30, 1.545), (0.085, s * 0.30, 1.455),
                 spacing=0.09, r=0.008, rot=(0, 90, 0))
        if s > 0:  # unit patch
            box(C, O, (0.055, s * 0.325, 1.545), (0.07, 0.008, 0.055),
                rot=(18, 0, 0), bevel=0.003, prefix="Patch")
    CURRENT_PIECE[0] = "Forearm"
    # ---- forearm guards + elbow pads ----
    for s in (-1, 1):
        plate(C, W, (0.055, s * 0.315, 1.07), (0.045, 0.105, 0.21),
              rot=(0, -4, s * 4), bevel=0.012)
        box(C, O, (0.082, s * 0.315, 1.07), (0.012, 0.03, 0.16), bevel=0.003, prefix="ForeStripe")
        sph(C, G, (-0.035, s * 0.305, 1.20), (0.05, 0.058, 0.06), prefix="ElbowPad")
        strap(C, (0.02, s * 0.305, 1.14), 0.052)
        strap(C, (0.028, s * 0.325, 1.00), 0.048)
    CURRENT_PIECE[0] = "LegArmor"
    # ---- thigh / knee / shin armor ----
    for s in (-1, 1):
        plate(C, W, (0.085, s * 0.11, 0.80), (0.05, 0.15, 0.30),
              rot=(0, -4, s * 2), bevel=0.014)
        box(C, O, (0.112, s * 0.11, 0.70), (0.014, 0.15, 0.03), bevel=0.004, prefix="ThighStripe")
        plate(C, G, (0.02, s * 0.205, 0.82), (0.13, 0.035, 0.22),
              rot=(0, 0, 0), bevel=0.01, bolts=False)  # outer thigh plate
        box(C, FO, (0.03, s * 0.225, 0.68), (0.11, 0.045, 0.14), bevel=0.01, prefix="ThighPouch")
        strap(C, (0.008, s * 0.112, 0.90), 0.090)
        strap(C, (0.012, s * 0.114, 0.66), 0.075)
        sph(C, G, (0.05, s * 0.115, 0.55), (0.042, 0.062, 0.064), prefix="KneePad")
        box(C, O, (0.105, s * 0.115, 0.55), (0.018, 0.07, 0.035), bevel=0.005, prefix="KneeTrim")
        plate(C, G, (0.062, s * 0.118, 0.34), (0.045, 0.125, 0.30),
              rot=(0, 3, 0), bevel=0.012)
        box(C, O, (0.088, s * 0.118, 0.34), (0.012, 0.032, 0.20), bevel=0.003, prefix="ShinStripe")
        strap(C, (0.005, s * 0.119, 0.44), 0.062)
        strap(C, (0.002, s * 0.12, 0.24), 0.053)
    CURRENT_PIECE[0] = "Backpack"
    # ---- backpack: frame, pack, canisters, antenna, cables, bedroll ----
    plate(C, G, (-0.155, 0, 1.36), (0.05, 0.30, 0.38), rot=(0, 4, 0), bevel=0.014,
          bolt_rot=(-90, 0, 0))
    box(C, FO, (-0.225, 0, 1.33), (0.13, 0.30, 0.40), bevel=0.03, prefix="Backpack")
    box(C, FB, (-0.295, 0, 1.42), (0.03, 0.24, 0.20), bevel=0.012, prefix="PackFlap")
    for i, y in enumerate((-0.09, 0.0, 0.09)):
        box(C, MD, (-0.30, y, 1.33), (0.015, 0.035, 0.30), bevel=0.003, prefix="PackStrap")
    for s in (-1, 1):
        cyl(C, MD, (-0.21, s * 0.185, 1.38), 0.045, 0.34, verts=18, prefix="Canister")
        cyl(C, O, (-0.21, s * 0.185, 1.50), 0.047, 0.035, verts=18, prefix="CanBand")
        cyl(C, G, (-0.21, s * 0.185, 1.575), 0.02, 0.05, verts=12, prefix="CanValve")
        torus(C, MD, (-0.21, s * 0.185, 1.30), 0.047, 0.008, prefix="CanRing")
    cyl(C, FO, (-0.23, 0, 1.585), 0.065, 0.32, rot=(90, 0, 0), verts=18, prefix="Bedroll")
    strap(C, (-0.23, -0.09, 1.585), 0.068, rot=(0, 90, 0))
    strap(C, (-0.23, 0.09, 1.585), 0.068, rot=(0, 90, 0))
    cable(C, [(-0.21, 0.185, 1.56), (-0.26, 0.22, 1.44), (-0.20, 0.16, 1.30)], 0.010)
    cable(C, [(-0.18, -0.14, 1.52), (-0.24, -0.20, 1.38), (-0.19, -0.15, 1.22)], 0.009)
    box(C, "MI_ArtV2_LampWarm", (-0.315, 0.10, 1.50), (0.01, 0.025, 0.025), prefix="PackLED")
    text_mesh(C, "07", (-0.318, -0.06, 1.40), 0.09, O, rot=(90, 0, -90))

def build_poi():
    W, G, O = "MI_ArtV2_ArmorWhite", "MI_ArtV2_ArmorGraphite", "MI_ArtV2_PaintOrange"
    FO, FB, MD, RB, CO = ("MI_ArtV2_FabricOlive", "MI_ArtV2_FabricBlack",
                          "MI_ArtV2_MetalDark", "MI_ArtV2_Rubber", "MI_ArtV2_Concrete")
    # ---- FloorPlate2m x4 (module: one plate design, tiled) ----
    C = "POI_Floor"
    for ix in range(2):
        for iy in range(2):
            cx, cy = -0.4 + ix * 2.02, -1.01 + iy * 2.02
            box(C, MD, (cx, cy, 0.035), (2.0, 2.0, 0.07), bevel=0.008, prefix="FloorPlate")
            for i in range(5):  # anti-slip ribs
                box(C, G, (cx - 0.8 + i * 0.4, cy, 0.078), (0.16, 1.84, 0.018),
                    bevel=0.004, prefix="FloorRib")
            bolt_row(C, (cx - 0.9, cy - 0.9, 0.075), (cx + 0.9, cy - 0.9, 0.075),
                     spacing=0.30, r=0.02, rot=(0, 0, 0))
            bolt_row(C, (cx - 0.9, cy + 0.9, 0.075), (cx + 0.9, cy + 0.9, 0.075),
                     spacing=0.30, r=0.02, rot=(0, 0, 0))
    box(C, O, (0.62, 0, 0.082), (0.10, 3.9, 0.012), bevel=0.002, prefix="FloorLine")
    for i in range(8):  # drain grate
        box(C, RB, (1.35, -0.7 + i * 0.2, 0.075), (0.5, 0.09, 0.02),
            bevel=0.003, prefix="DrainSlat")
    # ---- Wall4m: concrete panels, window, louver, pipes, sign ----
    C = "POI_Wall"
    wx = -1.55
    box(C, CO, (wx, 0, 1.6), (0.28, 4.0, 3.2), bevel=0.01, prefix="WallSlab")
    box(C, G, (wx + 0.02, 0, 0.22), (0.34, 4.05, 0.44), bevel=0.01, prefix="WallSkirt")
    box(C, G, (wx, 0, 3.28), (0.40, 4.12, 0.16), bevel=0.01, prefix="WallCap")
    box(C, O, (wx + 0.16, 0, 3.16), (0.03, 4.0, 0.07), bevel=0.004, prefix="WallTrim")
    for i in range(5):  # vertical panel seams (geometry grooves)
        y = -1.6 + i * 0.8
        box(C, G, (wx + 0.145, y, 1.85), (0.012, 0.025, 2.5), bevel=0.002, prefix="SeamV")
    box(C, G, (wx + 0.145, 0, 1.05), (0.012, 3.9, 0.025), bevel=0.002, prefix="SeamH")
    bolt_row(C, (wx + 0.16, -1.85, 2.95), (wx + 0.16, 1.85, 2.95), spacing=0.13, r=0.013)
    bolt_row(C, (wx + 0.16, -1.85, 0.55), (wx + 0.16, 1.85, 0.55), spacing=0.13, r=0.013)
    # window: frame, mullions, glass, sill, interior glow plane
    wy, wz = -0.55, 1.95
    for dy, dz, dims in [(0, 0.60, (0.10, 1.55, 0.09)), (0, -0.60, (0.10, 1.55, 0.09)),
                         (-0.735, 0, (0.10, 0.09, 1.28)), (0.735, 0, (0.10, 0.09, 1.28))]:
        box(C, G, (wx + 0.15, wy + dy, wz + dz), dims, bevel=0.008, prefix="WinFrame")
    box(C, "MI_ArtV2_WindowGlass", (wx + 0.17, wy, wz), (0.03, 1.38, 1.08),
        bevel=0.004, prefix="WinGlass")
    box(C, "MI_ArtV2_WindowGlass", (wx + 0.10, wy, wz), (0.02, 1.30, 1.0),
        bevel=0.002, prefix="WinGlow")
    for i in (-1, 0, 1):
        box(C, MD, (wx + 0.20, wy + i * 0.46, wz), (0.035, 0.05, 1.12),
            bevel=0.004, prefix="MullionV")
    box(C, MD, (wx + 0.20, wy, wz), (0.035, 1.42, 0.05), bevel=0.004, prefix="MullionH")
    box(C, MD, (wx + 0.22, wy, wz - 0.68), (0.22, 1.65, 0.06), bevel=0.008, prefix="Sill")
    bolt_row(C, (wx + 0.21, wy - 0.72, wz + 0.58), (wx + 0.21, wy + 0.72, wz + 0.58),
             spacing=0.12, r=0.010)
    # louver vent with slats + frame
    ly, lz = 1.25, 2.25
    box(C, G, (wx + 0.15, ly, lz), (0.09, 0.85, 0.95), bevel=0.008, prefix="LouverFrame")
    for i in range(7):
        box(C, MD, (wx + 0.20, ly, lz - 0.36 + i * 0.12), (0.03, 0.72, 0.075),
            rot=(0, 38, 0), bevel=0.004, prefix="LouverSlat")
    # pipes: vertical runs, elbows, valves, clamps
    for i, (py, r) in enumerate([(1.78, 0.045), (1.92, 0.03)]):
        cyl(C, MD if i == 0 else O, (wx + 0.24, py, 1.55), r, 3.1, verts=16, prefix="Pipe")
        for z in (0.5, 1.5, 2.5):
            torus(C, G, (wx + 0.24, py, z), r + 0.008, 0.010, prefix="PipeClamp")
        sph(C, MD, (wx + 0.24, py, 3.08), (r + 0.012,) * 3, prefix="PipeElbow")
        cyl(C, MD, (wx + 0.45, py, 3.08), r, 0.45, rot=(0, 90, 0), verts=14, prefix="PipeRun")
    cyl(C, O, (wx + 0.30, 1.78, 1.05), 0.075, 0.025, rot=(0, 90, 0), verts=18, prefix="ValveWheel")
    for a in (0, 60, 120):
        box(C, O, (wx + 0.315, 1.78, 1.05), (0.012, 0.14, 0.018),
            rot=(a, 0, 0), bevel=0.003, prefix="ValveSpoke")
    # junction box, conduit, small lights, sign
    box(C, G, (wx + 0.20, 0.62, 1.35), (0.14, 0.42, 0.58), bevel=0.01, prefix="JunctionBox")
    box(C, MD, (wx + 0.28, 0.62, 1.35), (0.02, 0.34, 0.48), bevel=0.004, prefix="JBoxDoor")
    bolt_row(C, (wx + 0.30, 0.47, 1.58), (wx + 0.30, 0.77, 1.58), spacing=0.10, r=0.008)
    box(C, O, (wx + 0.295, 0.52, 1.52), (0.012, 0.03, 0.03), prefix="JBoxLED")
    box(C, O, (wx + 0.295, 0.62, 1.52), (0.012, 0.03, 0.03), prefix="JBoxLED")
    cable(C, [(wx + 0.20, 0.62, 1.06), (wx + 0.30, 0.85, 0.75), (wx + 0.26, 1.30, 0.45)],
          0.016)
    box(C, G, (wx + 0.17, 0.35, 2.72), (0.035, 1.90, 0.62),
        bevel=0.006, prefix="SignBoard")
    decal_plane(C, "MI_ArtV2_Sign", (wx + 0.19, 0.35, 2.72), 1.86, 0.58)
    bolt_row(C, (wx + 0.20, -0.5, 2.98), (wx + 0.20, 1.2, 2.98), spacing=0.14, r=0.009)
    box(C, O, (wx + 0.155, -1.55, 0.85), (0.02, 0.55, 0.16), bevel=0.003, prefix="WallStripe")
    text_mesh(C, "07", (wx + 0.17, -1.55, 1.45), 0.34, O, rot=(90, 0, 90))
    # ---- Canopy4m: columns, beams, corrugated roof, braces, lights ----
    C = "POI_Canopy"
    for s in (-1, 1):
        cx, cy = 0.55, s * 1.75
        box(C, G, (cx, cy, 1.35), (0.16, 0.16, 2.7), bevel=0.01, prefix="Column")
        box(C, MD, (cx, cy, 0.06), (0.42, 0.42, 0.05), bevel=0.006, prefix="BasePlate")
        for dx in (-0.16, 0.16):
            for dy in (-0.16, 0.16):
                cyl(C, MD, (cx + dx, cy + dy, 0.10), 0.022, 0.05, verts=6, prefix="AnchorBolt")
        box(C, O, (cx, cy, 0.55), (0.175, 0.175, 0.30), bevel=0.006, prefix="ColumnBand")
        # diagonal brace column->roof
        limb(C, MD, (cx, cy, 1.95), (cx - 0.75, cy, 2.62), 0.035, 0.035, verts=12,
             prefix="Brace")
        limb(C, MD, (cx, cy, 1.95), (cx + 0.45, cy, 2.62), 0.035, 0.035, verts=12,
             prefix="Brace")
    box(C, G, (0.55, 0, 2.68), (0.14, 3.75, 0.16), bevel=0.008, prefix="FrontBeam")
    box(C, G, (-1.25, 0, 2.86), (0.14, 3.75, 0.16), bevel=0.008, prefix="BackBeam")
    for i in range(7):  # purlins
        y = -1.8 + i * 0.6
        box(C, MD, (-0.35, y, 2.80), (2.05, 0.07, 0.09), rot=(0, 5.2, 0),
            bevel=0.005, prefix="Purlin")
    roof = box(C, W, (-0.35, 0, 2.90), (2.15, 3.95, 0.055), rot=(0, 5.2, 0),
               bevel=0.008, prefix="RoofSlab")
    for i in range(13):  # corrugation ribs
        y = -1.86 + i * 0.31
        box(C, G, (-0.35, y, 2.945), (2.12, 0.09, 0.045), rot=(0, 5.2, 0),
            bevel=0.006, prefix="RoofRib")
    box(C, G, (0.72, 0, 2.82), (0.06, 3.95, 0.13), bevel=0.008, prefix="Fascia")
    box(C, O, (0.72, 0, 2.73), (0.065, 3.95, 0.045), bevel=0.004, prefix="FasciaStripe")
    box(C, "MI_ArtV2_LampWarm", (0.70, 0, 2.70), (0.03, 3.6, 0.035),
        bevel=0.004, prefix="LightStrip")
    for i, y in enumerate((-1.2, 0.0, 1.2)):  # hanging work lights + cables
        cable(C, [(-0.2, y, 2.82), (-0.18, y, 2.58)], 0.008)
        cyl(C, G, (-0.18, y, 2.52), 0.09, 0.09, verts=18, prefix="LampShade", radius2=0.045)
        sph(C, "MI_ArtV2_LampWarm", (-0.18, y, 2.47), (0.045, 0.045, 0.035), prefix="LampBulb")
    # ---- Barrier: jersey profile, hazard band, reflectors, lifting eyes ----
    C = "POI_Barrier"
    bx, by = 0.95, -0.85
    box(C, CO, (bx, by, 0.16), (0.62, 2.2, 0.32), bevel=0.02, prefix="BarrierBase")
    box(C, CO, (bx, by, 0.52), (0.42, 2.2, 0.42), rot=(0, 0, 0), bevel=0.02, prefix="BarrierMid")
    box(C, CO, (bx - 0.10, by, 0.52), (0.30, 2.2, 0.46), rot=(0, 24, 0), bevel=0.015,
        prefix="BarrierSlopeF")
    box(C, CO, (bx + 0.10, by, 0.52), (0.30, 2.2, 0.46), rot=(0, -24, 0), bevel=0.015,
        prefix="BarrierSlopeB")
    box(C, CO, (bx, by, 0.88), (0.24, 2.2, 0.34), bevel=0.015, prefix="BarrierTop")
    box(C, "MI_ArtV2_Hazard", (bx + 0.135, by, 0.90), (0.02, 2.14, 0.26),
        bevel=0.003, prefix="HazardBand")
    box(C, MD, (bx, by, 1.07), (0.28, 2.24, 0.045), bevel=0.006, prefix="BarrierCap")
    for s in (-1, 1):
        torus(C, MD, (bx, by + s * 0.8, 1.13), 0.055, 0.014, rot=(0, 0, 90),
              prefix="LiftEye")
        box(C, O, (bx + 0.16, by + s * 0.95, 0.62), (0.02, 0.12, 0.07),
            bevel=0.004, prefix="Reflector")
    bolt_row(C, (bx + 0.15, by - 1.0, 1.02), (bx + 0.15, by + 1.0, 1.02),
             spacing=0.14, r=0.010)
    text_mesh(C, "GL-07", (bx + 0.15, by, 0.42), 0.13, G, rot=(90, 0, 90))
    # ---- SupplyCrate_L x2 stacked: ribs, lid, latches, handles ----
    C = "POI_Crate"
    def crate(cx, cy, cz, rotz=0):
        box(C, G, (cx, cy, cz), (0.78, 1.05, 0.62), rot=(0, 0, rotz),
            bevel=0.02, prefix="CrateBody")
        box(C, W, (cx, cy, cz + 0.35), (0.84, 1.11, 0.10), rot=(0, 0, rotz),
            bevel=0.015, prefix="CrateLid")
        box(C, O, (cx, cy, cz + 0.29), (0.85, 1.12, 0.035), rot=(0, 0, rotz),
            bevel=0.005, prefix="CrateSeal")
        for i in range(5):
            y = cy - 0.44 + i * 0.22
            box(C, MD, (cx + 0.40, y, cz), (0.025, 0.07, 0.52), bevel=0.004, prefix="CrateRib")
            box(C, MD, (cx - 0.40, y, cz), (0.025, 0.07, 0.52), bevel=0.004, prefix="CrateRib")
        for s in (-1, 1):
            for i in range(3):
                box(C, MD, (cx - 0.26 + i * 0.26, cy + s * 0.535, cz),
                    (0.07, 0.025, 0.52), bevel=0.004, prefix="CrateRibS")
            box(C, MD, (cx, cy + s * 0.56, cz + 0.18), (0.30, 0.03, 0.06),
                bevel=0.006, prefix="CrateHandle")
            box(C, O, (cx + 0.30, cy + s * 0.545, cz + 0.28), (0.09, 0.03, 0.14),
                bevel=0.005, prefix="Latch")
            box(C, O, (cx - 0.30, cy + s * 0.545, cz + 0.28), (0.09, 0.03, 0.14),
                bevel=0.005, prefix="Latch")
        decal_plane(C, "MI_ArtV2_DecalOperator", (cx + 0.42, cy, cz + 0.02), 0.52, 0.38)
    crate(0.55, 1.05, 0.42)
    crate(0.50, 1.02, 1.14, rotz=4)
    # ---- LightMast: segmented pole, ladder, head, junction ----
    C = "POI_Mast"
    mx, my = 0.95, -1.95
    box(C, CO, (mx, my, 0.25), (0.55, 0.55, 0.5), bevel=0.02, prefix="MastBase")
    box(C, MD, (mx, my, 0.53), (0.40, 0.40, 0.05), bevel=0.006, prefix="MastPlate")
    for dx in (-0.15, 0.15):
        for dy in (-0.15, 0.15):
            cyl(C, MD, (mx + dx, my + dy, 0.58), 0.02, 0.06, verts=6, prefix="MastBolt")
    cyl(C, MD, (mx, my, 2.1), 0.055, 3.1, verts=16, prefix="MastPole", radius2=0.040)
    for z in (1.1, 2.1, 3.1):
        torus(C, G, (mx, my, z), 0.058, 0.012, prefix="MastCollar")
    box(C, O, (mx, my, 1.55), (0.125, 0.125, 0.22), bevel=0.008, prefix="MastBand")
    for i in range(9):  # ladder rungs
        cyl(C, MD, (mx - 0.11, my, 0.75 + i * 0.32), 0.011, 0.26,
            rot=(90, 0, 0), verts=8, prefix="Rung")
    for s in (-1, 1):
        cyl(C, MD, (mx - 0.11, my + s * 0.14, 2.0), 0.011, 2.9, verts=8, prefix="LadderRail")
    box(C, G, (mx - 0.16, my + 0.22, 1.15), (0.10, 0.26, 0.40), bevel=0.01, prefix="MastBox")
    cable(C, [(mx - 0.05, my + 0.05, 3.55), (mx - 0.14, my + 0.18, 2.4),
              (mx - 0.16, my + 0.22, 1.38)], 0.012)
    box(C, G, (mx + 0.10, my, 3.72), (0.34, 0.85, 0.10), rot=(0, -18, 0),
        bevel=0.01, prefix="MastHead")
    for i, y in enumerate((-0.28, 0.0, 0.28)):
        cyl(C, MD, (mx + 0.22, my + y, 3.68), 0.085, 0.12, rot=(0, 72, 0),
            verts=18, prefix="FloodHousing", radius2=0.065)
        cyl(C, "MI_ArtV2_LampWarm", (mx + 0.27, my + y, 3.65), 0.068, 0.02,
            rot=(0, 72, 0), verts=18, prefix="FloodLens")
    box(C, "MI_ArtV2_LampWarm", (mx, my, 3.92), (0.05, 0.05, 0.05), bevel=0.01,
        prefix="Beacon")
    cyl(C, MD, (mx, my, 4.12), 0.004, 0.35, verts=8, prefix="MastAnt")

def decal_plane(coll, mat, loc, width_y, height_z, rot_y=0):
    """Quad facing +X with explicit UVs so stencil text reads correctly."""
    x, y, z = loc
    hw, hh = width_y / 2, height_z / 2
    verts = [(x, y + hw, z - hh), (x, y - hw, z - hh),
             (x, y - hw, z + hh), (x, y + hw, z + hh)]
    me = bpy.data.meshes.new(nm("DecalPlane"))
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for loop, co in zip(me.loops, [(1, 0), (0, 0), (0, 1), (1, 1)]):
        uv.data[loop.index].uv = co
    me.update()
    o = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(o)
    if rot_y:
        o.rotation_euler = Euler((0, math.radians(rot_y), 0))
    return finish(o, coll, mat, 0.0)

# ---------------------------------------------------------------- scene/QA
def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("Operator", "POI_Floor", "POI_Wall", "POI_Canopy",
                 "POI_Barrier", "POI_Crate", "POI_Mast", "QA"):
        collection(name)
    build_materials()
    # ground + backdrop for QA only (not exported)
    g = box("QA", "MI_ArtV2_Ground", (2.0, 0, -0.06), (30, 30, 0.12),
            bevel=0.0, prefix="Ground")
    for o in COLL["QA"].objects:
        pass
    build_operator()
    # move operator to stand in front of POI for combined shots? Keep at origin;
    # POI built around origin too -> shift operator +X for hero, render separate
    # by toggling visibility per shot instead.
    build_poi()
    # lighting: warm sun low angle + cool sky fill + rim
    world = bpy.data.worlds.new("World"); bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.32, 0.40, 0.48, 1.0)
    bg.inputs[1].default_value = 0.85
    def light(name, typ, loc, energy, color, rot=(0, 0, 0), size=3.0):
        ld = bpy.data.lights.new(name, typ)
        ld.energy = energy; ld.color = color
        if typ == 'AREA':
            ld.size = size
        o = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = Euler([math.radians(a) for a in rot])
        return o
    light("Sun", 'SUN', (6, -4, 8), 3.2, (1.0, 0.86, 0.70), rot=(52, 18, 38))
    light("Fill", 'AREA', (5, 5, 4), 420, (0.65, 0.78, 0.95), rot=(65, 0, 135), size=6)
    light("Rim", 'AREA', (-5, -3, 4.5), 420, (1.0, 0.62, 0.35), rot=(70, 0, -55), size=4)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 64
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'

def render_shot(name, cam_loc, target, res, hide=(), lens=50):
    sc = bpy.context.scene
    for cname, coll in COLL.items():
        coll.hide_render = cname in hide
    cam_data = bpy.data.cameras.new(name); cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    sc.collection.objects.link(cam)
    cam.location = cam_loc
    direction = Vector(target) - Vector(cam_loc)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(QADIR, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print("QA", name)

POI_COLLS = ("POI_Floor", "POI_Wall", "POI_Canopy", "POI_Barrier", "POI_Crate", "POI_Mast")
def render_all():
    # operator alone on ground: 45 / front / side / back / 1m closeup
    render_shot("operator_v2_hero45", (2.6, -2.2, 1.45), (0, 0, 0.95),
                (1100, 1400), hide=POI_COLLS, lens=55)
    render_shot("operator_v2_front", (3.4, 0, 1.05), (0, 0, 0.95),
                (1000, 1400), hide=POI_COLLS, lens=55)
    render_shot("operator_v2_side", (0.15, -3.4, 1.05), (0, 0, 0.95),
                (1000, 1400), hide=POI_COLLS, lens=55)
    render_shot("operator_v2_back", (-2.7, 1.6, 1.5), (0, 0, 1.0),
                (1100, 1400), hide=POI_COLLS, lens=55)
    render_shot("operator_v2_closeup_1m", (1.05, -0.55, 1.62), (0.05, 0, 1.42),
                (1300, 1000), hide=POI_COLLS, lens=60)
    # POI alone
    render_shot("poi_v2_wide_10m", (7.5, -6.5, 3.6), (-0.4, 0, 1.4),
                (1600, 1000), hide=("Operator",), lens=42)
    render_shot("poi_v2_mid_3m", (3.6, -2.6, 2.0), (-0.7, 0.1, 1.5),
                (1500, 1050), hide=("Operator",), lens=48)
    render_shot("poi_v2_closeup_1m", (0.9, -1.1, 2.3), (-1.35, 0.45, 2.2),
                (1400, 1000), hide=("Operator",), lens=55)
    # combined scale shot: operator in POI
    for o in COLL["Operator"].objects:
        o.location.x += 1.15; o.location.y -= 0.15
    render_shot("combined_v2", (5.6, -4.6, 2.6), (0, 0, 1.25),
                (1600, 1050), hide=(), lens=45)
    for o in COLL["Operator"].objects:
        o.location.x -= 1.15; o.location.y += 0.15

# ---------------------------------------------------------------- export
def tris_of(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    ev.to_mesh_clear()
    return n

def export_all():
    manifest = {"pieces": {}, "textures": sorted(os.listdir(TEXDIR))}
    groups = {}
    for piece, objs in PIECES.items():
        groups["SM_Op_AssaultV2_" + piece] = [o for o in objs if o.type == 'MESH']
    for c in POI_COLLS:
        groups["SM_" + c + "V2"] = [o for o in COLL[c].objects if o.type == 'MESH']
    for gname, objs in groups.items():
        tris = sum(tris_of(o) for o in objs)
        mats = sorted({s.material.name for o in objs for s in o.material_slots
                       if s.material})
        mins = [min((o.matrix_world @ Vector(c))[i] for o in objs
                    for c in o.bound_box) for i in range(3)]
        maxs = [max((o.matrix_world @ Vector(c))[i] for o in objs
                    for c in o.bound_box) for i in range(3)]
        manifest["pieces"][gname] = {
            "objects": len(objs), "tris": tris, "materials": mats,
            "bounds_m": [round(maxs[i] - mins[i], 3) for i in range(3)]}
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(FBXDIR, gname + ".fbx"),
            use_selection=True, apply_unit_scale=True,
            axis_forward='X', axis_up='Z', bake_space_transform=True,
            object_types={'MESH'}, mesh_smooth_type='FACE',
            use_mesh_modifiers=True, path_mode='COPY', embed_textures=False)
    with open(os.path.join(QADIR, "manifest_v2.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(json.dumps(manifest, indent=1))
    return manifest

def main():
    for name, size, rgb, rough, seed, kind in TEX_SETS:
        make_set(name, size, rgb, rough, seed, kind)
        print("TEX", name)
    decal_textures()
    setup_scene()
    render_all()
    manifest = export_all()
    bpy.ops.wm.save_as_mainfile(
        filepath=os.path.join(BLENDDIR, "art_sample_v2.blend"))
    print("DONE v2")

if __name__ == "__main__":
    main()