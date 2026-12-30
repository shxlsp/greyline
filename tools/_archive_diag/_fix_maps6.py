import io, re
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

old_loop = """    for s, e, b, t in ops:
        if s > cur: add_part(cur, s, 0, h)
        if b > 0: add_part(s, e, 0, b)
        if t < h: add_part(s, e, t, h)
        cur = max(cur, e)"""
new_loop = """    for s, e, b, t in ops:
        raw_s, raw_e = s, e
        s = max(0.0, min(L, float(s)))
        e = max(0.0, min(L, float(e)))
        if raw_s > L or raw_e > L:
            unreal.log_warning(f"{TAG} WALL_CLAMP {label} L={L:.0f} opening=({raw_s},{raw_e})")
        if e <= cur or e <= s: continue
        if s > cur: add_part(cur, s, 0, h)
        if b > 0: add_part(s, e, 0, b)
        if t < h: add_part(s, e, t, h)
        cur = max(cur, e)"""
assert old_loop in s
s = s.replace(old_loop, new_loop)

# 让南北墙门窗按实际墙长等比排布（在循环内用 Ln = AX1-AX0 计算）
s = s.replace('''        wall_seg(AX0, AY0, AX1, AY0, fz, hh, 32, [(1200, 2200, 0, 260), (4800, 5400, 110, 285), (7600, 8200, 0, 260), (10000, 10800, 110, 285)], "M_BuildingWall", "AdminNorth1F")
        wall_seg(AX0, AY1, AX1, AY1, fz, hh, 32, [(1800, 2600, 0, 260), (4800, 5600, 0, 260), (7400, 8400, 0, 260), (10600, 11500, 110, 285)], "M_BuildingWall", "AdminSouth1F")''',
'''        Ln = AX1 - AX0
        wall_seg(AX0, AY0, AX1, AY0, fz, hh, 32, [(0.08*Ln, 0.22*Ln, 0, 260), (0.36*Ln, 0.50*Ln, 110, 290), (0.64*Ln, 0.78*Ln, 0, 260)], "M_BuildingWall", "AdminNorth1F")
        wall_seg(AX0, AY1, AX1, AY1, fz, hh, 32, [(0.12*Ln, 0.28*Ln, 0, 260), (0.42*Ln, 0.58*Ln, 0, 260), (0.72*Ln, 0.88*Ln, 0, 260)], "M_BuildingWall", "AdminSouth1F")''')
s = s.replace('''        wall_seg(AX0, AY0, AX1, AY0, fz, hh, 32, [(900, 2300, 110, 290), (3200, 4600, 110, 290), (5600, 7000, 110, 290), (8600, 9800, 110, 290)], "M_BuildingWall", "AdminNorthF")
        wall_seg(AX0, AY1, AX1, AY1, fz, hh, 32, [(900, 2300, 110, 290), (3200, 4600, 110, 290), (5600, 7000, 110, 290), (8600, 9800, 110, 290)], "M_BuildingWall", "AdminSouthF")''',
'''        Ln = AX1 - AX0
        wall_seg(AX0, AY0, AX1, AY0, fz, hh, 32, [(0.08*Ln, 0.26*Ln, 110, 290), (0.38*Ln, 0.62*Ln, 110, 290), (0.74*Ln, 0.92*Ln, 110, 290)], "M_BuildingWall", "AdminNorthF")
        wall_seg(AX0, AY1, AX1, AY1, fz, hh, 32, [(0.08*Ln, 0.26*Ln, 110, 290), (0.38*Ln, 0.62*Ln, 110, 290), (0.74*Ln, 0.92*Ln, 110, 290)], "M_BuildingWall", "AdminSouthF")''')
io.open(p, "w", encoding="utf-8").write(s)
print("wall clamp + admin openings patched")
