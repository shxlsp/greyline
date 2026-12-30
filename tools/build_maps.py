# -*- coding: utf-8 -*-
import math, random
import unreal

TAG = "GREYLINE_MAPS"
unreal.log(TAG + " start")
random.seed(20261227)

el = unreal.EditorLevelLibrary
eal = unreal.EditorAssetLibrary
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eal.make_directory("/Game/Maps")


import math
CUBE_CLS = unreal.StaticMeshActor
CUBE = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube.Cube")
CYL = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
_MAT_CACHE = {}
def M(name):
    if name not in _MAT_CACHE:
        m = unreal.EditorAssetLibrary.load_asset("/Game/Materials/" + name + "." + name)
        assert m is not None, "missing material " + name
        _MAT_CACHE[name] = m
    return _MAT_CACHE[name]

def box(x, y, z, sx_m, sy_m, sz_m, mat_name, yaw=0.0, label="box", collide=True, mesh=None):
    a = el.spawn_actor_from_class(CUBE_CLS, unreal.Vector(x, y, z), unreal.Rotator(pitch=0.0, yaw=yaw, roll=0.0))
    comp = a.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(mesh if mesh is not None else CUBE)
    comp.set_material(0, M(mat_name))
    comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collide else unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(sx_m, sy_m, sz_m))
    a.set_actor_label(label)
    return a

def slab(x0, x1, y0, y1, top_z, thick_cm, mat="M_Concrete", label="slab", collide=True):
    return box((x0+x1)/2.0, (y0+y1)/2.0, top_z - thick_cm/2.0, (x1-x0)/100.0, (y1-y0)/100.0, thick_cm/100.0, mat, yaw=0.0, label=label, collide=collide)

def slab_with_stair_hole(top_z, label):
    # 楼板范围 X[AX0,AX1], Y[AY0,AY1]，楼梯井洞 X[9750..10620], Y[2200..2820]
    slab(AX0, 9750.0, AY0, AY1, top_z, 20.0, "M_Concrete", label=label)
    slab(10620.0, AX1, AY0, AY1, top_z, 20.0, "M_Concrete", label=label)
    slab(9750.0, 10620.0, AY0, 2200.0, top_z, 20.0, "M_Concrete", label=label)
    slab(9750.0, 10620.0, 2820.0, AY1, top_z, 20.0, "M_Concrete", label=label)

def point_light(x, y, z, intensity=6500.0, radius=2000.0, warm=True):
    pl = el.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z), unreal.Rotator())
    try:
        pc = pl.get_component_by_class(unreal.PointLightComponent)
        pc.set_mobility(unreal.ComponentMobility.MOVABLE)
        pc.set_editor_property("intensity", intensity)
        pc.set_editor_property("attenuation_radius", radius)
        if warm: pc.set_editor_property("light_color", unreal.Color(r=255, g=226, b=185, a=255))
    except Exception:
        pass

def add_lighting(golden=True, sun_pitch=-26.0):
    sun = el.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 8000), unreal.Rotator(pitch=sun_pitch, yaw=38.0, roll=0.0))
    dc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    dc.set_mobility(unreal.ComponentMobility.MOVABLE)
    dc.set_editor_property("intensity", 7.5 if golden else 9.0)
    col = unreal.Color(r=255, g=210, b=156, a=255) if golden else unreal.Color(r=250, g=250, b=255, a=255)
    dc.set_editor_property("light_color", col)
    try:
        dc.set_editor_property("dynamic_shadow_distance_movable_light", 55000.0)
    except Exception:
        pass
    sun.set_actor_label("GoldenHourSun")

    sky_atm = el.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator())
    sky_l = el.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500), unreal.Rotator())
    try:
        slc = sky_l.get_component_by_class(unreal.SkyLightComponent)
        slc.set_mobility(unreal.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", True)
        slc.set_editor_property("intensity", 1.15)
        slc.recapture_sky()
    except Exception as ex:
        unreal.log_warning(TAG + " skylight warn: " + str(ex))

    fog = el.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0), unreal.Rotator())
    try:
        fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fc.set_editor_property("fog_density", 0.0065)
        fc.set_editor_property("start_distance", 1800.0)
        fc.set_editor_property("fog_height_falloff", 0.06)
    except Exception as ex:
        unreal.log_warning(TAG + " fog warn: " + str(ex))

def world_settings_gamemode():
    try:
        ws = el.get_editor_world().get_world_settings()
        gm_cls = unreal.load_class(None, "/Script/Greyline.GreylineGameMode")
        ws.set_editor_property("default_game_mode", gm_cls)
    except Exception as ex:
        unreal.log_warning(TAG + " ws warn: " + str(ex))

def wall_seg(x0, y0, x1, y1, z_base, h, thick, openings, mat, label="wall"):
    """沿 (x0,y0)->(x1,y1) 的墙，openings 为 [(start_cm, end_cm, bottom_h, top_h), ...]"""
    dx, dy = x1-x0, y1-y0
    L = math.hypot(dx, dy)
    if L < 1: return
    ux, uy = dx/L, dy/L
    yaw = math.degrees(math.atan2(dy, dx))
    ops = sorted(openings, key=lambda o: o[0])
    cur = 0.0
    def add_part(a, b, zlo, zhi):
        if b - a < 2.0 or zhi - zlo < 2.0: return
        mid = (a+b)/2.0
        box(x0+ux*mid, y0+uy*mid, z_base+(zlo+zhi)/2.0, (b-a)/100.0, thick/100.0, (zhi-zlo)/100.0, mat, yaw=yaw, label=label)
    for s, e, b, t in ops:
        raw_s, raw_e = s, e
        s = max(0.0, min(L, float(s)))
        e = max(0.0, min(L, float(e)))
        if raw_s > L or raw_e > L:
            unreal.log_warning(f"{TAG} WALL_CLAMP {label} L={L:.0f} opening=({raw_s},{raw_e})")
        if e <= cur or e <= s: continue
        if s > cur: add_part(cur, s, 0, h)
        if b > 0: add_part(s, e, 0, b)
        if t < h: add_part(s, e, t, h)
        cur = max(cur, e)
    if cur < L: add_part(cur, L, 0, h)

def ramp(x0, y0, z0, x1, y1, z1, width, mat="M_Concrete", label="ramp"):
    dx, dy, dz = x1-x0, y1-y0, z1-z0
    L = math.sqrt(dx*dx + dy*dy + dz*dz)
    rot = unreal.Vector(dx, dy, dz).rotator()
    r = el.spawn_actor_from_class(CUBE_CLS, unreal.Vector((x0+x1)/2, (y0+y1)/2, (z0+z1)/2 - 11.0), rot)
    comp = r.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(CUBE); comp.set_material(0, M(mat))
    comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    r.set_actor_scale3d(unreal.Vector(L/100.0, width/100.0, 0.24))
    r.set_actor_label(label)
    return r

def loot(x, y, z, table, title, tier, yaw=0.0, size_override=None):
    cls = unreal.load_class(None, "/Script/Greyline.GreylineLootContainer")
    lc = el.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(yaw=yaw, pitch=0.0, roll=0.0))
    lc.set_editor_property("loot_table_id", table)
    lc.set_editor_property("container_title", title)
    lc.set_editor_property("loot_tier", tier)
    lc.set_editor_property("search_time_sec", 1.3 if tier == 1 else (1.9 if tier == 2 else 2.4))
    # 同步静态网格材质外观与箱体尺寸（与 C++ BuildVisual 一致）
    mat_name = "M_CrateTool"
    bs = (0.76, 0.52, 0.52)
    if table == "LT_WEAPON_CASE": mat_name = "M_CrateWeapon"; bs = (1.12, 0.44, 0.38)
    elif table == "LT_MEDBOX": mat_name = "M_CrateMed"; bs = (0.76, 0.52, 0.52)
    elif table == "LT_FILECAB": mat_name = "M_CrateFile"; bs = (0.58, 0.58, 1.25)
    elif table == "LT_SAFE": mat_name = "M_CrateSafe"; bs = (0.56, 0.56, 0.62)
    elif table == "LT_SHELF": mat_name = "M_Polymer"; bs = (0.76, 0.52, 0.52)
    sm_comps = {c.get_name(): c for c in lc.get_components_by_class(unreal.StaticMeshComponent)}
    body = sm_comps.get("Body"); lid = sm_comps.get("Lid"); acc = sm_comps.get("Accent")
    mat_body = M(mat_name)
    mat_acc = M("M_RangeAccent")
    if body:
        body.set_material(0, mat_body)
        body.set_relative_location(unreal.Vector(0, 0, bs[2]*50.0), False, True)
        body.set_relative_scale3d(unreal.Vector(bs[0], bs[1], bs[2]))
    if lid:
        lid.set_material(0, mat_body)
        lid.set_relative_location(unreal.Vector(0, 0, bs[2]*100.0 + 2.0), False, True)
        lid.set_relative_scale3d(unreal.Vector(bs[0]*1.02, bs[1]*1.02, 0.035))
    if acc:
        acc.set_material(0, mat_acc)
        acc.set_relative_location(unreal.Vector(bs[0]*30.0, 0, bs[2]*100.0 + 4.0), False, True)
        acc.set_relative_scale3d(unreal.Vector(0.06, bs[1]*0.55, 0.025))
    lc.set_actor_label("Loot_" + title)
    return lc

def ai_soldier(x, y, z, archetype, yaw=0.0):
    cls = unreal.load_class(None, "/Script/Greyline.GreylineEnemyAI")
    a = el.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(yaw=yaw, pitch=0.0, roll=0.0))
    a.set_editor_property("archetype", archetype)
    return a


import os
tf = r"C:\project\engine\greyline\Saved\build_target.txt"
TARGET = (open(tf).read().strip() if os.path.exists(tf) else "L_GreylinePort")

def setup_clean_world(name):
    ok = level_sub.load_level("/Game/Maps/" + name)
    assert ok, "load_level failed for " + name
    ew = el.get_editor_world()
    assert ew.get_name() == name, f"expected {name}, got {ew.get_path_name()}"
    old = list(el.get_all_level_actors())
    for a in old:
        el.destroy_actor(a)
    unreal.log(f"{TAG} cleaned {name}: removed {len(old)} old actors, remain={len(el.get_all_level_actors())}")
    return ew

def save_clean_map(name, expect):
    ew = el.get_editor_world()
    assert ew.get_name() == name
    actors = el.get_all_level_actors()
    by_cls = {}
    for a in actors:
        cn = a.get_class().get_name()
        by_cls[cn] = by_cls.get(cn, 0) + 1
    for k, v in expect.items():
        got = by_cls.get(k, 0)
        assert got == v, f"{name} expected {k}={v}, got {got} (all={by_cls})"
    ok = level_sub.save_current_level()
    assert ok, "save_current_level returned False"
    unreal.log(f"{TAG} SAVE_MAP {name} ok={ok} total={len(actors)} counts={by_cls}")
    assert ok, f"save_map failed for {name}"

if TARGET == "L_GreylinePort":
    ew = setup_clean_world("L_GreylinePort")


    # --- 基础地面（顶面 Z=0）与路网 ---
    slab(-24000, 24000, -24000, 24000, 0, 80, "M_Asphalt", "GroundBase")
    # 四区水泥地坪（略高于沥青 2cm 视觉区分）
    slab(-16600, -5200, -5500, 9500, 2, 4, "M_Concrete", "WestDockApron", collide=False)
    slab(3500, 14600, -5500, 5500, 2, 4, "M_Concrete", "EastAdminApron", collide=False)
    slab(-4800, 3300, -3500, 9500, 2, 4, "M_Concrete", "CenterStorageApron", collide=False)
    slab(-11000, 10000, -15500, -8200, 2, 4, "M_Concrete", "NorthSubstationApron", collide=False)

    # 主干道标线（不挡碰撞，贴地）
    for x in range(-14000, 14001, 900):
        slab(x-220, x+220, -7300, -7240, 3.5, 0.5, "M_RoadWhite", collide=False)
        slab(x-220, x+220, 11300, 11360, 3.5, 0.5, "M_RoadWhite", collide=False)
    for y in range(-14000, 11001, 900):
        slab(-4700, -4640, y-220, y+220, 3.5, 0.5, "M_RoadWhite", collide=False)
        slab(3300, 3360, y-220, y+220, 3.5, 0.5, "M_RoadWhite", collide=False)

    # 外围混凝土隔离墙（防止跑出边界，顶高 5m）
    wall_seg(-17200, -17200, 17200, -17200, 0, 500, 80, [], "M_Concrete", "PerimeterWall")
    wall_seg(-17200, 17200, 17200, 17200, 0, 500, 80, [], "M_Concrete", "PerimeterWall")
    wall_seg(-17200, -17200, -17200, 17200, 0, 500, 80, [], "M_Concrete", "PerimeterWall")
    wall_seg(17200, -17200, 17200, 17200, 0, 500, 80, [], "M_Concrete", "PerimeterWall")

    # --- 高空观景平台（大厅背景俯瞰点）：顶面 Z=3360，支撑四柱，不挡向北（+Y）视线 ---
    slab(-950, 950, -17400, -15800, 3360, 60, "M_BuildingDark", "SkyDeckPlatform")
    for cx in (-820, 820):
        for cy in (-17250, -15950):
            box(cx, cy, 1650, 0.9, 0.9, 33.0, "M_SteelDark", label="SkyDeckPillar")
    # 后侧与两侧矮护栏（远离前方 +Y 视野）
    wall_seg(-950, -17400, 950, -17400, 3360, 105, 24, [], "M_GlassBlue", "SkyDeckRail")
    wall_seg(-950, -17400, -950, -15800, 3360, 90, 24, [], "M_GlassBlue", "SkyDeckRail")
    wall_seg(950, -17400, 950, -15800, 3360, 90, 24, [], "M_GlassBlue", "SkyDeckRail")
    slab(-800, 800, -15890, -15860, 3362, 2, "M_SafetyYellow", collide=False)

    # --- 4 个地面出生点（四角，半径 5m 内无障碍物） ---
    for idx, (px, py) in enumerate([(-14800, -12200), (14800, -12200), (-14800, 12200), (14800, 12200)]):
        ps = el.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(px, py, 120), unreal.Rotator(yaw=90.0 if py < 0 else -90.0, pitch=0.0, roll=0.0))
        ps.set_actor_label(f"RaidSpawn_{idx+1}")
        slab(px-450, px+450, py-450, py+450, 1, 1, "M_Asphalt", label="SpawnPad", collide=False)

    # --- 西集装箱码头区 X[-16500,-5200], Y[-5500,9500] ---
    cont_mats = ["M_ContainerRed", "M_ContainerBlue", "M_ContainerTeal", "M_ContainerYellow", "M_ContainerOlive", "M_ContainerWhite"]
    # 集装箱列阵：6 列 x 每列 3 组，沿 Y 排布（箱长 12m 沿 X，宽 2.44m 沿 Y；间距留 7m 巷道）
    rows_y = [-4400, -1000, 4400]
    cols_x = [-14800, -12600, -10400, -8200, -6400]
    idx_c = 0
    for ry in rows_y:
        for cx in cols_x:
            n_stack = 2 if (idx_c % 3 != 1) else 1
            if idx_c % 7 == 3:
                # 横置集装箱形成交叉遮挡
                for lvl in range(n_stack):
                    box(cx, ry, 122 + lvl*244, 2.44, 12.0, 2.44, cont_mats[idx_c % 6], label=f"Container_{idx_c}_{lvl}")
            else:
                for lvl in range(n_stack):
                    yaw_off = (idx_c % 2) * 4.0 if lvl == 1 else 0.0
                    box(cx, ry + (idx_c % 2)*60, 122 + lvl*244, 12.0, 2.44, 2.44, cont_mats[(idx_c+lvl) % 6], yaw=yaw_off, label=f"Container_{idx_c}_{lvl}")
                # 给部分双层箱旁摆攀爬木箱台阶，玩家可跳上集装箱顶
                if n_stack == 2 and idx_c % 2 == 0:
                    bx = cx - 680
                    box(bx, ry, 60, 1.2, 1.2, 1.2, "M_WoodCrate", label="ClimbCrate1")
                    box(bx + 130, ry, 122, 1.2, 1.2, 2.44, "M_WoodCrate", label="ClimbCrate2")
            idx_c += 1

    # 码头龙门吊 2 台（高大气势轮廓）
    for gx in (-13500, -8500):
        for ly in (-5300, 9600):
            box(gx, ly, 1550, 1.4, 1.4, 31.0, "M_ContainerYellow", label="CraneLeg")
        box(gx, 2150, 3050, 2.6, 162.0, 2.2, "M_ContainerYellow", label="CraneGirder")
        box(gx, 1200, 2860, 4.5, 5.5, 2.6, "M_SteelDark", label="CraneTrolley")

    # 码头沙袋掩体与路障
    for (sx, sy) in [(-14200, 1800), (-11800, -2800), (-9500, 1600), (-7000, -1600), (-15400, 7400), (-5900, 7600)]:
        box(sx, sy, 60, 3.2, 0.9, 1.2, "M_Sandbag", yaw=15.0, label="SandbagCover")

    # 码头物资箱 18 个
    port_loots = [
        (-14200, -3600, "LT_WEAPON_CASE", "武器弹药箱", 2), (-12300, -1800, "LT_TOOLBOX", "工具箱", 1),
        (-11000, 1200, "LT_MEDBOX", "医疗物资箱", 1), (-9600, -3400, "LT_WEAPON_CASE", "武器弹药箱", 2),
        (-7800, 1600, "LT_SHELF", "货架物资", 1), (-6800, -3600, "LT_SAFE", "加密保险箱", 2),
        (-14600, 3400, "LT_TOOLBOX", "工具箱", 1), (-13200, 6800, "LT_SHELF", "货架物资", 1),
        (-11500, 5800, "LT_FILECAB", "文件柜", 2), (-10200, 3400, "LT_MEDBOX", "医疗物资箱", 1),
        (-9000, 6800, "LT_SAFE", "加密保险箱", 3), (-7200, 5400, "LT_WEAPON_CASE", "武器弹药箱", 2),
        (-6200, 3400, "LT_TOOLBOX", "工具箱", 1), (-15400, -2400, "LT_TOOLBOX", "工具箱", 1),
        (-15400, 5400, "LT_WEAPON_CASE", "武器弹药箱", 2), (-10800, 8600, "LT_SHELF", "货架物资", 1),
        (-8600, -1800, "LT_TOOLBOX", "工具箱", 1), (-6800, 8800, "LT_MEDBOX", "医疗物资箱", 1),
    ]
    for x, y, t, name, tier in port_loots:
        loot(x, y, 2.0, t, name, tier, yaw=random.choice([0, 90, -90]))

    # --- 中央仓储车间 X[-4000,2000], Y[400,7600] ---
    WX0, WX1, WY0, WY1 = -4000.0, 2000.0, 400.0, 7600.0
    WH = 1150.0
    # 四面外墙开大卷闸门洞（高 620 宽 650）+ 侧小门
    wall_seg(WX0, WY1, WX1, WY1, 0, WH, 45, [(2400, 3050, 0, 620), (5200, 5850, 0, 620)], "M_SteelDark", "WhSouth")
    wall_seg(WX0, WY0, WX1, WY0, 0, WH, 45, [(2400, 3050, 0, 620), (5200, 5850, 0, 620)], "M_SteelDark", "WhNorth")
    wall_seg(WX0, WY0, WX0, WY1, 0, WH, 45, [(2600, 3450, 0, 620)], "M_SteelDark", "WhWest")
    wall_seg(WX1, WY0, WX1, WY1, 0, WH, 45, [(2600, 3450, 0, 620), (6000, 6240, 0, 260)], "M_SteelDark", "WhEast")
    # 屋顶与天窗采光带（天窗位置放半透明蓝灰玻璃，室内配点光源）
    slab(WX0-30, -2500, WY0-30, WY1+30, WH+30, 30, "M_SteelRust", "WhRoof1")
    slab(-2500, -1800, WY0-30, WY1+30, WH+30, 10, "M_GlassBlue", "WhSkylight1", collide=True)
    slab(-1800, -200, WY0-30, WY1+30, WH+30, 30, "M_SteelRust", "WhRoof2")
    slab(-200, 500, WY0-30, WY1+30, WH+30, 10, "M_GlassBlue", "WhSkylight2", collide=True)
    slab(500, WX1+30, WY0-30, WY1+30, WH+30, 30, "M_SteelRust", "WhRoof3")
    # 钢柱阵列
    for cx in (-2600, -1200, 200):
        for cy in (1800, 4000, 6200):
            box(cx, cy, WH/2, 0.7, 0.7, WH/100.0, "M_SteelDark", label="WhColumn")
    # 高层货架 6 排（每排 3 层货架，巷道宽 7m）
    shelf_rows = [-3200, -2100, -1000, 100, 1200]
    for ri, sx in enumerate(shelf_rows):
        sy = 2600.0
        for bay in range(5):
            by = 1300 + bay*1200
            for lvl_z in (35, 330, 625):
                box(sx, by, lvl_z, 1.6, 11.4, 0.12, "M_SafetyYellow", label="RackShelf")
            for post_y in (by-560, by+560):
                box(sx-75, post_y, 420, 0.18, 0.18, 8.4, "M_SteelDark", label="RackPost")
                box(sx+75, post_y, 420, 0.18, 0.18, 8.4, "M_SteelDark", label="RackPost")
            # 货箱点缀
            if (ri + bay) % 2 == 0:
                box(sx, by-200, 145, 1.2, 2.2, 1.2, "M_WoodCrate", label="PalletBox")
                box(sx, by+220, 440, 1.2, 2.0, 1.1, "M_ContainerOlive", label="RackCargo")
    # 地面与货架上的仓库物资（含货架中层）18 个
    wh_loots = [
        (-3200, 1800, 41, "LT_SHELF", "货架物资"), (-2100, 3000, 41, "LT_SHELF", "货架物资"),
        (-1000, 2200, 41, "LT_SHELF", "货架物资"), (100, 4600, 41, "LT_SHELF", "货架物资"),
        (1200, 2400, 41, "LT_SHELF", "货架物资"), (-3200, 5600, 41, "LT_SHELF", "货架物资"),
        (-2100, 6500, 41, "LT_SHELF", "货架物资"), (-1000, 5800, 41, "LT_SHELF", "货架物资"),
        (1200, 6200, 41, "LT_SHELF", "货架物资"), (-2650, 2400, 2, "LT_TOOLBOX", "工具箱"),
        (-1550, 5000, 2, "LT_TOOLBOX", "工具箱"), (650, 2200, 2, "LT_TOOLBOX", "工具箱"),
        (-2650, 6400, 2, "LT_MEDBOX", "医疗物资箱"), (650, 6000, 2, "LT_MEDBOX", "医疗物资箱"),
        (-3700, 4000, 2, "LT_WEAPON_CASE", "武器弹药箱"), (1700, 4000, 2, "LT_WEAPON_CASE", "武器弹药箱"),
        (-1000, 3600, 336, "LT_SAFE", "货架顶层保险箱"), (-2100, 4800, 631, "LT_SAFE", "高层加密箱"),
    ]
    for x, y, z, t, name in wh_loots:
        tier = 3 if "保险箱" in name or "加密" in name else (2 if "武器" in name or "顶层" in name else 1)
        loot(x, y, z, t, name, tier)
    point_light(-2000, 2400, 950, 11000, 3400)
    point_light(-2000, 6200, 950, 11000, 3400)
    point_light(800, 4200, 950, 9000, 3000)

    # 首领·铁砧 + 2 精英贴身护卫 + 仓库 5 普通兵（全部地面生成）
    ai_soldier(-600, 3800, 105, 2, 90)     # 首领
    ai_soldier(-1400, 3500, 105, 1, 45)    # 精英
    ai_soldier(300, 4500, 105, 1, 135)     # 精英
    for (ax, ay, ayaw) in [(-3000, 1500, 0), (-1500, 2200, 90), (-500, 6800, -90), (1400, 1600, 180), (1500, 7000, -135)]:
        ai_soldier(ax, ay, 105, 0, ayaw)
    # 码头 6 普通兵
    for (ax, ay, ayaw) in [(-13800, -2200, 45), (-11000, -800, 90), (-9400, 2600, -60), (-7400, -2200, 180), (-13200, 6400, -90), (-6200, 6000, 0)]:
        ai_soldier(ax, ay, 105, 0, ayaw)

    # --- 东行政科研楼 X[5600,11400], Y[-3400,3400]，3 层（Z=0 / 400 / 800）+ 屋顶 1200 ---
    AX0, AX1, AY0, AY1 = 5600.0, 11400.0, -3400.0, 3400.0
    floor_zs = [0.0, 400.0, 800.0, 1200.0]
    # 楼板：开楼梯井洞 X[9750..10620], Y[2200..2820]，以及 3F->屋顶同样洞口
    def slab_with_stair_hole(z_top, label):
        th = 20.0
        # 左大块（含主办公区）
        slab(AX0, 9750, AY0, AY1, z_top, th, "M_Concrete", label)
        # 楼梯井上方细条（Y 2200..2820 之外区域）
        slab(9750, 10620, AY0, 2200, z_top, th, "M_Concrete", label)
        slab(9750, 10620, 2820, AY1, z_top, th, "M_Concrete", label)
        slab(10620, AX1, AY0, AY1, z_top, th, "M_Concrete", label)

    # 1F 地面即是基础地坪，2F/3F/屋顶楼板
    slab_with_stair_hole(400.0, "Admin2FSlab")
    slab_with_stair_hole(800.0, "Admin3FSlab")
    slab_with_stair_hole(1200.0, "AdminRoofSlab")

    # 三段坡道楼梯（直跑 95cm 宽? 宽度 5.4m 舒适跑上，坡度 22.8°）
    for f in range(3):
        z0 = f * 400.0
        z1 = (f+1) * 400.0
        ramp(10680, 2510, z0, 9750, 2510, z1, 5.2, "M_Concrete", f"AdminRamp_{f+1}")
        # 楼梯间暖色照明
        point_light(10100, 2510, z0 + 330, 4200, 1400)
        # 每层楼梯护栏提示（黄色防撞边）
        box(9750, 2200, z0+50, 0.3, 0.3, 1.0, "M_SafetyYellow", label="StairPost")

    # 外墙（1F 门窗、2F/3F 大开窗射击位、屋顶护栏带缺口）
    for fi, fz in enumerate(floor_zs[:3]):
        Ln = AX1 - AX0
        hh = 400.0
        # 北墙 Y=AY0：两侧窗户 + 门洞
        if fi == 0:
            Ln = AX1 - AX0
            wall_seg(AX0, AY0, AX1, AY0, fz, hh, 32, [(0.08*Ln, 0.22*Ln, 0, 260), (0.36*Ln, 0.50*Ln, 110, 290), (0.64*Ln, 0.78*Ln, 0, 260)], "M_BuildingWall", "AdminNorth1F")
            wall_seg(AX0, AY1, AX1, AY1, fz, hh, 32, [(0.12*Ln, 0.28*Ln, 0, 260), (0.42*Ln, 0.58*Ln, 0, 260), (0.72*Ln, 0.88*Ln, 0, 260)], "M_BuildingWall", "AdminSouth1F")
        else:
            Ln = AX1 - AX0
            wall_seg(AX0, AY0, AX1, AY0, fz, hh, 32, [(0.08*Ln, 0.26*Ln, 110, 290), (0.38*Ln, 0.62*Ln, 110, 290), (0.74*Ln, 0.92*Ln, 110, 290)], "M_BuildingWall", "AdminNorthF")
            wall_seg(AX0, AY1, AX1, AY1, fz, hh, 32, [(0.08*Ln, 0.26*Ln, 110, 290), (0.38*Ln, 0.62*Ln, 110, 290), (0.74*Ln, 0.92*Ln, 110, 290)], "M_BuildingWall", "AdminSouthF")
        # 东西山墙
        wall_seg(AX0, AY0, AX0, AY1, fz, hh, 32, [(2600, 3200, 0, 260) if fi == 0 else (2200, 3600, 110, 290), (4600, 5600, 110, 290)], "M_BuildingWall", "AdminWest")
        wall_seg(AX1, AY0, AX1, AY1, fz, hh, 32, [(2600, 3200, 0, 260) if fi == 0 else (2200, 3600, 110, 290), (4600, 5600, 110, 290)], "M_BuildingWall", "AdminEast")

    # 屋顶女儿墙（高 105cm 可据枪射击）
    wall_seg(AX0, AY0, AX1, AY0, 1200, 105, 30, [(2600, 3400, 0, 105)], "M_BuildingDark", "RoofParapet")
    wall_seg(AX0, AY1, AX1, AY1, 1200, 105, 30, [(2600, 3400, 0, 105)], "M_BuildingDark", "RoofParapet")
    wall_seg(AX0, AY0, AX0, AY1, 1200, 105, 30, [], "M_BuildingDark", "RoofParapet")
    wall_seg(AX1, AY0, AX1, AY1, 1200, 105, 30, [], "M_BuildingDark", "RoofParapet")
    # 屋顶设备箱与停机坪标识 H
    box(7200, -1500, 1260, 4.0, 3.0, 1.2, "M_SteelDark", label="RoofAC")
    box(7200, 200, 1260, 3.5, 2.5, 1.2, "M_SteelDark", label="RoofAC")
    box(8300, -300, 1202, 7.0, 0.9, 0.02, "M_RoadWhite", label="HelipadH1", collide=False)
    box(8300, -300, 1202, 0.9, 5.0, 0.02, "M_RoadWhite", label="HelipadH2", collide=False)

    # 楼层内隔断墙（留走廊门洞）与室内办公桌/机柜
    for fi, fz in enumerate(floor_zs[:3]):
        Ln = AX1 - AX0
        # 南北走廊在 Y=-700..+700，南北两翼房间隔墙在 Y=±700，留门洞
        wall_seg(AX0, -700, AX1, -700, fz, 400, 18, [(int(0.16*Ln), int(0.26*Ln), 0, 250), (int(0.45*Ln), int(0.55*Ln), 0, 250), (int(0.78*Ln), int(0.88*Ln), 0, 250)], "M_BuildingWall", "CorridorWall")
        wall_seg(AX0, 700, AX1, 700, fz, 400, 18, [(int(0.16*Ln), int(0.26*Ln), 0, 250), (int(0.45*Ln), int(0.55*Ln), 0, 250), (int(0.78*Ln), int(0.88*Ln), 0, 250)], "M_BuildingWall", "CorridorWall")
        wall_seg(7600, -3400, 7600, 2200, fz, 400, 18, [(900, 1200, 0, 250), (3800, 4100, 0, 250)], "M_BuildingWall", "RoomDivider")
        # 办公桌组（胸高掩体 85cm）与机柜
        for dx in (6500, 7400, 9000):
            for dy in (-2300, -1500, 1500):
                box(dx, dy, fz+85, 2.0, 1.0, 0.08, "M_RailAccent", label="DeskTop")
                box(dx, dy, fz+42, 1.8, 0.8, 0.84, "M_SteelDark", label="DeskBody")
        for sx, sy in [(5900, -3000), (6000, -3000), (11000, -3000), (10800, 2900)]:
            box(sx, sy, fz+95, 0.8, 0.8, 1.9, "M_SteelDark", label="ServerRack")

    # 行政楼室内照明点光源
    for fz in (280, 680, 1080, 1480):
        for lx in (6500, 8800, 10600):
            for ly in (-1900, 1900):
                point_light(lx, ly, fz, 5200, 1700)

    # 行政楼物资：高价值保险箱（3F 与 2F 重点区域）、文件柜、医疗、武器箱（24 个）
    admin_loots = [
        # 3F 高级区
        (6400, -2600, 800, "LT_SAFE", "行政顶层保险柜", 3), (7050, -2600, 800, "LT_SAFE", "行政顶层保险柜", 3),
        (10500, -2600, 800, "LT_SAFE", "行政顶层保险柜", 3), (6400, 2700, 800, "LT_SAFE", "行政顶层保险柜", 3),
        (9400, -2200, 800, "LT_FILECAB", "保密文件柜", 2), (8200, 2700, 800, "LT_WEAPON_CASE", "特勤武器箱", 2),
        (7000, 0, 800, "LT_MEDBOX", "特勤医疗箱", 2),
        # 2F
        (6400, -2600, 400, "LT_SAFE", "行政保险柜", 3), (9400, -2400, 400, "LT_FILECAB", "文件柜", 2),
        (10400, -2400, 400, "LT_FILECAB", "文件柜", 2), (6600, 2600, 400, "LT_FILECAB", "文件柜", 2),
        (8700, 2600, 400, "LT_WEAPON_CASE", "武器箱", 2), (8000, 0, 400, "LT_MEDBOX", "医疗箱", 1),
        (6100, 0, 400, "LT_FILECAB", "文件柜", 2),
        # 1F
        (6300, -2600, 0, "LT_FILECAB", "大厅文件柜", 1), (9200, -2600, 0, "LT_MEDBOX", "一层医疗箱", 1),
        (7000, 2200, 0, "LT_WEAPON_CASE", "警卫武器箱", 2), (10600, -2800, 0, "LT_SAFE", "泵控室保险柜", 2),
        (6300, 2600, 0, "LT_FILECAB", "大厅文件柜", 1), (7800, 0, 0, "LT_TOOLBOX", "检修工具箱", 1),
        # 屋顶狙击位补给
        (9000, 1200, 1200, "LT_WEAPON_CASE", "屋顶战备箱", 2), (7000, -2400, 1200, "LT_MEDBOX", "屋顶医疗箱", 1),
    ]
    for x, y, z, t, name, tier in admin_loots:
        loot(x, y, z, t, name, tier, yaw=90 if abs(y) > 2000 else 0)

    # 行政楼防守兵力：1F 4 普通，2F 1 普通 + 2 精英，3F 2 精英，屋顶 1 精英狙击
    for (x, y, z, arch, yaw) in [
        (7000, -1800, 100, 0, 0), (8800, 1800, 100, 0, 180), (6200, 0, 100, 0, 0), (10200, -1200, 100, 0, -90),
        (6800, -1500, 500, 0, 0), (7000, 2000, 500, 1, -90), (10000, 1200, 500, 1, 90),
        (7200, -2000, 900, 1, 0), (9200, 2400, 900, 1, 180),
        (8600, 0, 1300, 1, 180),
    ]:
        ai_soldier(x, y, z, arch, yaw)

    # 中央南广场泵房拉闸室（中央仓储南门外，南北双门连通，拉闸后 12 米即达拉闸撤离圈）
    PX0, PX1, PY0, PY1 = -420.0, 420.0, 8850.0, 9550.0
    slab(PX0-60, PX1+60, PY0-60, PY1+60, 0, 20, "M_Concrete", "PumpHouseSlab")
    wall_seg(PX0, PY0, PX1, PY0, 0, 360, 25, [(220, 620, 0, 265)], "M_BuildingDark", "PumpWallNorth")  # 北门通往仓库方向
    wall_seg(PX0, PY1, PX1, PY1, 0, 360, 25, [(220, 620, 0, 265)], "M_BuildingDark", "PumpWallSouth")  # 南门通往拉闸撤离圈
    wall_seg(PX0, PY0, PX0, PY1, 0, 360, 25, [], "M_BuildingDark", "PumpWallW")
    wall_seg(PX1, PY0, PX1, PY1, 0, 360, 25, [(250, 450, 110, 270)], "M_BuildingDark", "PumpWallE")
    slab(PX0-30, PX1+30, PY0-30, PY1+30, 390, 30, "M_SteelDark", "PumpRoof")
    sw_cls = unreal.load_class(None, "/Script/Greyline.GreylineSwitch")
    sw = el.spawn_actor_from_class(sw_cls, unreal.Vector(0, 9250, 0), unreal.Rotator(yaw=0, pitch=0, roll=0))
    sw.set_editor_property("extract_id", "E_SWITCH")
    sw.set_editor_property("switch_label", "中央泵房撤离总闸")
    sw.set_actor_label("Switch_E_SWITCH")
    slab(-180, 180, 9620, 9920, 4, 2, "M_SafetyYellow", label="SwitchFloorSign", collide=False)
    point_light(0, 9200, 310, 4500, 1000)

    # --- 北变电站与公路区 X[-11000,10000], Y[-15500,-8200] ---
    # 变电站设备组 X[-9800,-2800], Y[-14800,-12600]
    for i in range(4):
        tx = -9200 + i*1800
        for ty in (-14200, -13000):
            box(tx, ty, 110, 2.6, 2.2, 2.2, "M_TankOlive", label="Transformer")
            # 顶部瓷套管圆柱（直径 28cm 高 1.3m）
            for off in (-0.7, 0, 0.7):
                box(tx + off*100, ty, 285, 0.28, 0.28, 1.3, "M_ContainerWhite", label="Insulator", mesh=CYL)
            box(tx, ty + 125, 110, 2.4, 0.25, 1.8, "M_SteelDark", label="CoolerFins")
    # 变电站钢构门型架
    for gx in (-9000, -5200):
        box(gx, -14500, 420, 0.5, 0.5, 8.4, "M_SteelRust", label="SubGantryLeg")
        box(gx, -12700, 420, 0.5, 0.5, 8.4, "M_SteelRust", label="SubGantryLeg")
        box(gx, -13600, 840, 0.5, 18.5, 0.5, "M_SteelRust", label="SubGantryBeam")
    # 岗亭房（带门）
    for (hx, hy) in [(2400, -13600), (-1600, -13600)]:
        wall_seg(hx-350, hy-300, hx+350, hy-300, 0, 300, 20, [], "M_BuildingWall", "BoothWall")
        wall_seg(hx-350, hy+300, hx+350, hy+300, 0, 300, 20, [(260, 440, 0, 260)], "M_BuildingWall", "BoothWall")
        wall_seg(hx-350, hy-300, hx-350, hy+300, 0, 300, 20, [(180, 420, 95, 235)], "M_BuildingWall", "BoothWall")
        wall_seg(hx+350, hy-300, hx+350, hy+300, 0, 300, 20, [(180, 420, 95, 235)], "M_BuildingWall", "BoothWall")
        slab(hx-380, hx+380, hy-330, hy+330, 330, 30, "M_BuildingDark", "BoothRoof")
    # 军用卡车掩体（车头+货厢+6 轮）放在公路边
    for (tx, ty, tyaw) in [(-6200, -11500, 0), (1800, -11500, 180), (6800, -10600, 0), (-3600, 10800, 90), (14800, -6800, 0)]:
        a1 = box(tx, ty, 210, 6.8, 2.5, 2.6, "M_TankOlive", yaw=tyaw, label="TruckCargo")
        rad = math.radians(tyaw)
        cabx = tx + math.cos(rad)*430; caby = ty + math.sin(rad)*430
        box(cabx, caby, 165, 2.0, 2.4, 1.7, "M_TankOlive", yaw=tyaw, label="TruckCab")

    # 北部物资箱 10 个
    north_loots = [
        (-9200, -13500, "LT_TOOLBOX", "变电工具箱", 1), (-7400, -13500, "LT_TOOLBOX", "变电工具箱", 1),
        (-5600, -13500, "LT_WEAPON_CASE", "变电武器箱", 2), (-4000, -13800, "LT_MEDBOX", "变电医疗箱", 1),
        (-8600, -12400, "LT_SHELF", "检修货架", 1), (-4400, -12400, "LT_TOOLBOX", "检修工具箱", 1),
        (2400, -13600, "LT_FILECAB", "岗亭文件柜", 1), (-1600, -13600, "LT_MEDBOX", "岗亭医疗箱", 1),
        (5800, -14200, "LT_WEAPON_CASE", "检查站武器箱", 2), (8600, -13000, "LT_TOOLBOX", "路边工具箱", 1),
    ]
    for x, y, t, name, tier in north_loots:
        loot(x, y, 2.0, t, name, tier)

    # 北部守备 AI 4 名（避开公路正中间与大门口）
    for (x, y, yaw) in [(-8800, -12200, -90), (-5800, -12100, -90), (-1000, -12800, 90), (4200, -13900, 180)]:
        ai_soldier(x, y, 105, 0, yaw)

    # 路灯（沿主路两侧，避免站在观景平台正前方视线正轴 X∈[-250,250]）
    for lx in (-12000, -7000, -2500, 2500, 7000, 12000):
        for ly in (-7450, 11450):
            box(lx, ly, 480, 0.28, 0.28, 9.6, "M_SteelDark", label="LampPost")
            box(lx, ly + (60 if ly < 0 else -60), 950, 0.6, 1.2, 0.2, "M_LampWarm", label="LampHead", collide=False)

    # --- 4 个撤离点（与 extraction_points.csv 启用 ID 对齐） ---
    ep_cls = unreal.load_class(None, "/Script/Greyline.GreylineExtractionPoint")
    extract_positions = [
        ("E_REG_EAST", 15600, 0, 2),       # 东侧公路常驻撤离
        ("E_REG_WEST", -15600, 3500, 2),   # 西侧码头常驻撤离
        ("E_SWITCH", 0, 10900, 2),      # 南侧物流园拉闸撤离（开关在行政楼南泵房）
        ("E_LIGHT", 13200, -15800, 2),     # 东北公路轻载撤离
    ]
    for eid, ex, ey, ez in extract_positions:
        ep = el.spawn_actor_from_class(ep_cls, unreal.Vector(ex, ey, ez), unreal.Rotator())
        ep.set_editor_property("extract_id", eid)
        ep.set_actor_label("Extract_" + eid)
        # 安全区地面标线方框提示
        slab(ex-680, ex+680, ey-680, ey+680, 3.2, 0.5, "M_Concrete", label="ExtractPad_" + eid, collide=False)

    # RaidState 预置一枚
    el.spawn_actor_from_class(unreal.load_class(None, "/Script/Greyline.GreylineRaidState"), unreal.Vector(0,0,0), unreal.Rotator())
    add_lighting(golden=True, sun_pitch=-26.0)
    world_settings_gamemode()
    save_clean_map("L_GreylinePort", {
        "PlayerStart": 4, "GreylineExtractionPoint": 4, "GreylineSwitch": 1,
        "DirectionalLight": 1, "SkyAtmosphere": 1, "SkyLight": 1, "GreylineRaidState": 1,
        "GreylineEnemyAI": 28,
    })
elif TARGET == "L_Range":
    ew = setup_clean_world("L_Range")

    slab(-3200, 25000, -5400, 5400, 0, 80, "M_RangeFloor", "RangeFloor")
    # 四周挡弹高墙（高 14m）
    wall_seg(23000, -5400, 23000, 5400, 0, 1400, 120, [], "M_RangeWall", "BackstopWall")
    wall_seg(-2200, -5400, 23000, -5400, 0, 1400, 120, [], "M_RangeWall", "SideWall")
    wall_seg(-2200, 5400, 23000, 5400, 0, 1400, 120, [], "M_RangeWall", "SideWall")
    wall_seg(-2200, -5400, -2200, 5400, 0, 800, 120, [], "M_RangeWall", "RearWall")

    # 射击棚（X -1200..1800 顶高 5m，立柱放在 Y=±4800 两侧不挡视线）
    slab(-1200, 1800, -4800, 4800, 520, 30, "M_SteelDark", "BoothRoof")
    for cy in (-4500, 4500):
        for cx in (-900, 1500):
            box(cx, cy, 255, 0.4, 0.4, 5.1, "M_SteelDark", label="BoothColumn")
    # 射击台（在 Y=±1800 两侧，正中间 Y∈[-1400,1400] 留宽通道给靶线）
    for by in (-2100, 2100):
        box(500, by, 55, 2.4, 1.2, 1.1, "M_RangeAccent", label="BenchTable")
        box(500, by, 110, 2.5, 1.3, 0.08, "M_WoodCrate", label="BenchTop")

    # PlayerStart 朝向 +X（Yaw=0），位于射击线原点
    ps = el.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 0, 120), unreal.Rotator(yaw=0.0, pitch=0.0, roll=0.0))
    ps.set_actor_label("RangePlayerStart")

    # 靶机：多距离固定靶 + 横移靶
    td_cls = unreal.load_class(None, "/Script/Greyline.GreylineTargetDummy")
    targets = [
        (1800, -600, False, 4.0), (1800, 600, False, 4.0),
        (2500, -1300, True, 3.2), (2500, 0, False, 4.0), (2500, 1300, True, 3.6),
        (3500, -600, False, 4.0), (3500, 600, False, 4.0),
        (4500, -1200, True, 4.2), (4500, 0, False, 4.0), (4500, 1200, True, 3.4),
        (5000, -300, False, 4.0), (5000, 300, False, 4.0),
        (7000, -600, False, 4.0), (7000, 600, True, 4.8),
        (10000, 0, False, 4.0), (10000, 1400, True, 5.0),
        (13500, -400, False, 4.0), (16500, 500, False, 4.0),
    ]
    for tx, ty, move, period in targets:
        d = el.spawn_actor_from_class(td_cls, unreal.Vector(tx, ty, 0), unreal.Rotator(yaw=180.0, pitch=0.0, roll=0.0))
        d.set_editor_property("distance_meters", tx / 100.0)
        try:
            d.set_editor_property("can_strafe", move)
        except Exception:
            d.set_editor_property("b_can_strafe", move)
        d.set_editor_property("strafe_period", period)
        d.set_actor_label(f"Target_{int(tx/100)}m")

    # 地面距离标线 + 距离牌立柱（Y=±2600 两侧）
    for dm in (15, 25, 50, 75, 100, 130, 160):
        xx = dm * 100.0
        slab(xx-20, xx+20, -4800, 4800, 1.2, 0.5, "M_RangeAccent", label=f"Line_{dm}m", collide=False)
        box(xx, 2650, 85, 0.15, 0.15, 1.7, "M_SteelDark", label="SignPost", collide=False)
        box(xx, 2650, 195, 0.12, 1.5, 0.95, "M_DistSign", label=f"Sign_{dm}m", collide=False)
        # 数字色块编码：用黄色块数量代表档位
        for k in range(min(6, max(1, dm // 25 + 1))):
            box(xx - 8, 2650 - 50 + k*20, 195, 0.06, 0.10, 0.55, "M_RangeAccent", label="SignTick", collide=False)

    # 侧边弹药箱装饰与照明
    add_lighting(golden=False, sun_pitch=-42.0)
    world_settings_gamemode()
    world_settings_gamemode()
    save_clean_map("L_Range", {
        "PlayerStart": 1, "DirectionalLight": 1, "SkyAtmosphere": 1, "SkyLight": 1,
        "GreylineTargetDummy": 18,
    })
else:
    raise RuntimeError("unknown GREYLINE_MAP_TARGET=" + TARGET)
unreal.log(TAG + " SINGLE MAP DONE OK: " + TARGET)
