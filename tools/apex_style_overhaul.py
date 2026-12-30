# -*- coding: utf-8 -*-
"""在 UE 编辑器内执行（通过 Unreal MCP execute_python 调用）：
把 Greyline 的纯色平涂材质、昏黄低角度阳光、无细节大方块建筑升级为 APEX 科幻竞技视觉：
- 保留 "Color"/"Metallic"/"Roughness"/"EmissiveColor" 参数名，兼容 C++ 动态 MID 染色
- 墙面/混凝土加世界空间分缝网格与微噪，集装箱加竖向瓦楞条纹与金属高光
- 新建发光材质 M_ApexGlow / M_ApexCyanGlow / M_ApexOrangeGlow 与金属调色材质 M_ApexTintMetal 等
- 关卡光照改冷白晴天 + 蓝色大气雾 + Bloom；大楼外立面自动生成立柱、楼层线、玻璃幕墙窗带、顶沿与全息招牌
幂等：重复执行先清理带 APEX_STYLE 标签的旧装饰。
"""
import math
import unreal

TAG = "APEX_STYLE"
LOG = "APEX_STYLE"
el = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mat_lib = unreal.MaterialEditingLibrary
e_lvl = unreal.EditorLevelLibrary
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

CUBE = el.load_asset("/Engine/BasicShapes/Cube.Cube")
CYL = el.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
SPH = el.load_asset("/Engine/BasicShapes/Sphere.Sphere")


def L(msg):
    unreal.log(LOG + " " + str(msg))


def expr(mat, cls, x, y):
    return mat_lib.create_material_expression(mat, cls, int(x), int(y))


def link(a, b, inp=""):
    try:
        ok = mat_lib.connect_material_expressions(a, "", b, inp)
        if ok:
            return True
    except Exception as ex:
        unreal.log_warning(LOG + " link exc: " + str(ex))
    if inp != "":
        try:
            return bool(mat_lib.connect_material_expressions(a, "", b, ""))
        except Exception:
            pass
    unreal.log_warning(LOG + " link FAILED into " + str(type(b)))
    return False


def prop(mat, e, p):
    mat_lib.connect_material_property(e, "", p)


def scalar_param(mat, name, val, x, y):
    p = expr(mat, unreal.MaterialExpressionScalarParameter, x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", float(val))
    return p


def vec_param(mat, name, rgb, x, y):
    p = expr(mat, unreal.MaterialExpressionVectorParameter, x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", unreal.LinearColor(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0))
    return p


def mul_const(mat, a, c, x, y):
    m = expr(mat, unreal.MaterialExpressionMultiply, x, y)
    m.set_editor_property("const_b", float(c))
    link(a, m, "A")
    return m


def add_const(mat, a, c, x, y):
    m = expr(mat, unreal.MaterialExpressionAdd, x, y)
    m.set_editor_property("const_b", float(c))
    link(a, m, "A")
    return m


def tri_wave(mat, axis_expr, period_cm, x, y):
    """三角波：边界为0，格子中心为1，只用 Multiply/Frac/Subtract/Abs 单输入链，节点连接极稳。"""
    u = mul_const(mat, axis_expr, 1.0 / float(period_cm), x, y + 0)
    fr = expr(mat, unreal.MaterialExpressionFrac, x + 160, y)
    link(u, fr, "")
    m2 = mul_const(mat, fr, 2.0, x + 320, y)
    sub = expr(mat, unreal.MaterialExpressionSubtract, x + 480, y)
    sub.set_editor_property("const_b", 1.0)
    link(m2, sub, "A")
    ab = expr(mat, unreal.MaterialExpressionAbs, x + 640, y)
    link(sub, ab, "")
    return ab


def saturate_expr(mat, a, x, y):
    s = expr(mat, unreal.MaterialExpressionSaturate, x, y)
    link(a, s, "")
    return s


def lerp_nodes(mat, a, b, alpha, x, y):
    lp = expr(mat, unreal.MaterialExpressionLinearInterpolate, x, y)
    link(a, lp, "A")
    link(b, lp, "B")
    link(alpha, lp, "Alpha")
    return lp


def world_axes(mat):
    wp = expr(mat, unreal.MaterialExpressionWorldPosition, -1600, 600)
    axes_wp = wp
    out = {}
    for idx, (k, r, g, b) in enumerate([("x", True, False, False), ("y", False, True, False), ("z", False, False, True)]):
        cm = expr(mat, unreal.MaterialExpressionComponentMask, -1360, 480 + idx * 140)
        cm.set_editor_property("r", r)
        cm.set_editor_property("g", g)
        cm.set_editor_property("b", b)
        link(wp, cm, "")
        out[k] = cm
    xy = expr(mat, unreal.MaterialExpressionAdd, -1180, 500)
    link(out["x"], xy, "A")
    link(out["y"], xy, "B")
    out["xy"] = xy
    out["wp"] = axes_wp
    return out


def find_param(mat, name):
    try:
        exprs = mat.get_editor_property("expressions") or []
    except Exception:
        exprs = []
    for e in exprs:
        try:
            if e.get_editor_property("parameter_name") == name:
                return e
        except Exception:
            continue
    return None


def apply_base_pattern(name, rgb, metallic, roughness, mode="wall", cell_u=240.0, cell_v=130.0, emissive=None):
    """在已存在材质上重接 BaseColor（保留已有 Color/Metallic/Roughness/EmissiveColor 参数与混合模式）。"""
    full = "/Game/Materials/" + name
    if not el.does_asset_exist(full):
        mat = at.create_asset(name, "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
        vc = vec_param(mat, "Color", rgb, -800, 0)
        me = scalar_param(mat, "Metallic", metallic, -800, 180)
        re = scalar_param(mat, "Roughness", roughness, -800, 340)
        ee = scalar_param(mat, "EmissiveColor", 0, -800, -180) if False else vec_param(mat, "EmissiveColor", (0, 0, 0), -800, -220)
        prop(mat, me, unreal.MaterialProperty.MP_METALLIC)
        prop(mat, re, unreal.MaterialProperty.MP_ROUGHNESS)
        prop(mat, ee, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        mat = el.load_asset(full)
        vc = find_param(mat, "Color")
        if vc is None:
            vc = vec_param(mat, "Color", rgb, -800, 0)
        else:
            vc.set_editor_property("default_value", unreal.LinearColor(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0))
        me = find_param(mat, "Metallic")
        if me is not None:
            me.set_editor_property("default_value", float(metallic))
        re = find_param(mat, "Roughness")
        if re is not None:
            re.set_editor_property("default_value", float(roughness))
        if emissive is not None:
            ee = find_param(mat, "EmissiveColor")
            if ee is not None:
                ee.set_editor_property("default_value", unreal.LinearColor(float(emissive[0]), float(emissive[1]), float(emissive[2]), 1.0))
    try:
        shading = mat.get_editor_property("shading_model")
        unlit = (shading == unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        unlit = False
    blend = None
    try:
        blend = mat.get_editor_property("blend_mode")
    except Exception:
        pass

    axes = world_axes(mat)
    seam_alpha = None
    if mode == "wall":
        su = saturate_expr(mat, mul_const(mat, tri_wave(mat, axes["xy"], cell_u, -1100, 0), 24.0, -720, 0), -560, 0)
        sv = saturate_expr(mat, mul_const(mat, tri_wave(mat, axes["z"], cell_v, -1100, 220), 24.0, -720, 220), -560, 220)
        mul = expr(mat, unreal.MaterialExpressionMultiply, -400, 120)
        link(su, mul, "A")
        link(sv, mul, "B")
        seam_alpha = mul
    elif mode == "floor":
        su = saturate_expr(mat, mul_const(mat, tri_wave(mat, axes["x"], cell_u, -1100, 0), 26.0, -720, 0), -560, 0)
        sv = saturate_expr(mat, mul_const(mat, tri_wave(mat, axes["y"], cell_v, -1100, 220), 26.0, -720, 220), -560, 220)
        mul = expr(mat, unreal.MaterialExpressionMultiply, -400, 120)
        link(su, mul, "A")
        link(sv, mul, "B")
        seam_alpha = mul

    col_expr = vc
    if mode in ("wall", "floor"):
        dark = mul_const(mat, vc, 0.42, -260, -40)
        col_expr = lerp_nodes(mat, dark, vc, seam_alpha, -40, 0)
    elif mode == "corrugated":
        rib = tri_wave(mat, axes["xy"], 0.34 * 100.0 / 100.0 if False else 32.0, -1100, 0)  # 32cm 瓦楞间距
        base_rib = lerp_nodes(mat, mul_const(mat, vc, 0.66, -260, -60), vc, rib, -40, 0)
        col_expr = base_rib

    # 微噪纹理破折（WorldPosition 接 Noise 第一输入，输出缩放 ±7% 叠加）
    try:
        n = expr(mat, unreal.MaterialExpressionNoise, -600, 520)
        link(axes["wp"], n, "")
        try:
            n.set_editor_property("scale", 0.012)
        except Exception:
            pass
        nf = add_const(mat, mul_const(mat, n, 0.10, -380, 520), 1.02, -220, 520)
        cmul = expr(mat, unreal.MaterialExpressionMultiply, 180, 60)
        link(col_expr, cmul, "A")
        link(nf, cmul, "B")
        col_expr = cmul
    except Exception as ex:
        unreal.log_warning(LOG + " noise skip on " + name + ": " + str(ex))

    if not unlit or mode in ("wall", "floor", "corrugated"):
        prop(mat, col_expr, unreal.MaterialProperty.MP_BASE_COLOR)
    mat_lib.recompile_material(mat)
    el.save_asset(full)
    return mat


def make_glow(name, rgb):
    full = "/Game/Materials/" + name
    if el.does_asset_exist(full):
        el.delete_asset(full)
    mat = at.create_asset(name, "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    try:
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        pass
    vc = vec_param(mat, "Color", rgb, -400, 0)
    prop(mat, vc, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    prop(mat, vc, unreal.MaterialProperty.MP_BASE_COLOR)
    mat_lib.recompile_material(mat)
    el.save_asset(full)
    return mat


def make_tint_metal():
    full = "/Game/Materials/M_ApexTintMetal"
    if el.does_asset_exist(full):
        el.delete_asset(full)
    mat = at.create_asset("M_ApexTintMetal", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    vc = vec_param(mat, "Color", (0.35, 0.42, 0.50), -420, 0)
    me = scalar_param(mat, "Metallic", 0.6, -420, 180)
    re = scalar_param(mat, "Roughness", 0.32, -420, 340)
    prop(mat, vc, unreal.MaterialProperty.MP_BASE_COLOR)
    prop(mat, me, unreal.MaterialProperty.MP_METALLIC)
    prop(mat, re, unreal.MaterialProperty.MP_ROUGHNESS)
    mat_lib.recompile_material(mat)
    el.save_asset(full)
    return mat


def upgrade_materials():
    make_tint_metal()
    make_glow("M_ApexGlow", (0.20, 1.40, 2.0))
    make_glow("M_ApexCyanGlow", (0.14, 1.85, 2.6))
    make_glow("M_ApexOrangeGlow", (3.2, 0.78, 0.12))
    make_glow("M_ApexRedGlow", (3.4, 0.22, 0.14))

    apply_base_pattern("M_ApexWhiteShell", (0.80, 0.84, 0.88), 0.18, 0.32, mode="none")
    apply_base_pattern("M_ApexDarkCarbon", (0.06, 0.08, 0.11), 0.5, 0.34, mode="wall", cell_u=140.0, cell_v=90.0)
    apply_base_pattern("M_ApexRedShell", (0.86, 0.20, 0.12), 0.35, 0.32, mode="none")
    apply_base_pattern("M_ApexDeathbox", (0.92, 0.24, 0.10), 0.42, 0.34, mode="none")
    apply_base_pattern("M_ApexGoldMetal", (0.86, 0.62, 0.20), 0.9, 0.24, mode="none")
    apply_base_pattern("M_ApexOpticLens", (0.06, 0.34, 0.44), 0.95, 0.06, mode="none", emissive=(0.03, 0.28, 0.38))

    # 建筑与混凝土：冷色浅灰铝板墙 + 深海军蓝钢构 + 混凝土分缝
    apply_base_pattern("M_BuildingWall", (0.62, 0.67, 0.72), 0.12, 0.58, mode="wall", cell_u=260.0, cell_v=135.0)
    apply_base_pattern("M_BuildingDark", (0.10, 0.14, 0.20), 0.58, 0.36, mode="wall", cell_u=220.0, cell_v=110.0)
    apply_base_pattern("M_Concrete", (0.40, 0.44, 0.49), 0.06, 0.70, mode="floor", cell_u=260.0, cell_v=260.0)
    apply_base_pattern("M_Asphalt", (0.075, 0.09, 0.115), 0.10, 0.72, mode="floor", cell_u=420.0, cell_v=420.0)
    apply_base_pattern("M_RangeFloor", (0.10, 0.12, 0.15), 0.25, 0.55, mode="floor", cell_u=250.0, cell_v=250.0)
    apply_base_pattern("M_RangeWall", (0.26, 0.31, 0.38), 0.35, 0.45, mode="wall", cell_u=220.0, cell_v=120.0)
    apply_base_pattern("M_SteelDark", (0.11, 0.14, 0.18), 0.80, 0.30, mode="none")
    apply_base_pattern("M_SteelRust", (0.30, 0.19, 0.14), 0.55, 0.46, mode="wall", cell_u=180.0, cell_v=100.0)
    apply_base_pattern("M_TankOlive", (0.18, 0.25, 0.24), 0.45, 0.40, mode="wall", cell_u=200.0, cell_v=120.0)
    apply_base_pattern("M_Sandbag", (0.28, 0.31, 0.32), 0.05, 0.85, mode="none")

    # 集装箱：竖向瓦楞钢板 + 金属高光（去掉土黄，换成饱和海湾蓝/青/白/红/橙）
    apply_base_pattern("M_ContainerRed", (0.68, 0.15, 0.11), 0.58, 0.34, mode="corrugated")
    apply_base_pattern("M_ContainerBlue", (0.10, 0.30, 0.62), 0.58, 0.34, mode="corrugated")
    apply_base_pattern("M_ContainerTeal", (0.06, 0.46, 0.48), 0.58, 0.34, mode="corrugated")
    apply_base_pattern("M_ContainerYellow", (0.92, 0.56, 0.09), 0.55, 0.36, mode="corrugated")
    apply_base_pattern("M_ContainerOlive", (0.24, 0.33, 0.25), 0.58, 0.36, mode="corrugated")
    apply_base_pattern("M_ContainerWhite", (0.78, 0.82, 0.85), 0.50, 0.34, mode="corrugated")

    # 枪械与配件金属质感
    apply_base_pattern("M_GunMetal", (0.12, 0.14, 0.17), 0.88, 0.28, mode="none")
    apply_base_pattern("M_Polymer", (0.07, 0.08, 0.10), 0.12, 0.44, mode="none")
    apply_base_pattern("M_RailAccent", (0.95, 0.32, 0.10), 0.52, 0.30, mode="none")
    apply_base_pattern("M_RangeAccent", (0.18, 0.80, 0.96), 0.50, 0.30, mode="none")
    apply_base_pattern("M_WoodAccent", (0.40, 0.21, 0.09), 0.15, 0.44, mode="none")

    # 箱体与玻璃
    apply_base_pattern("M_CrateTool", (0.19, 0.24, 0.30), 0.48, 0.40, mode="none")
    apply_base_pattern("M_CrateWeapon", (0.16, 0.23, 0.19), 0.42, 0.42, mode="none")
    apply_base_pattern("M_CrateMed", (0.84, 0.88, 0.90), 0.12, 0.38, mode="none")
    apply_base_pattern("M_CrateFile", (0.26, 0.30, 0.37), 0.62, 0.36, mode="none")
    apply_base_pattern("M_CrateSafe", (0.12, 0.15, 0.21), 0.82, 0.28, mode="none")
    apply_base_pattern("M_GlassBlue", (0.04, 0.11, 0.18), 0.90, 0.07, mode="none", emissive=(0.02, 0.09, 0.14))
    apply_base_pattern("M_RoadWhite", (0.86, 0.90, 0.94), 0.1, 0.55, mode="none")

    # AI 动态染色底材质保持干净色调（只加 3% 微噪），保证等级甲颜色辨识准确
    apply_base_pattern("M_PropColor", (0.35, 0.38, 0.34), 0.15, 0.55, mode="none")
    L("materials upgraded OK")


# ---------------- 关卡光照与外立面装饰 ----------------

def mat(name):
    return el.load_asset("/Game/Materials/" + name + "." + name)


def decor_box(loc, scl_m, material, yaw=0.0, label="decor", collide=False, shadow=False):
    a = e_lvl.spawn_actor_from_class(unreal.StaticMeshActor, loc, unreal.Rotator(pitch=0.0, yaw=yaw, roll=0.0))
    if a is None:
        return None
    comp = a.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(CUBE)
    comp.set_material(0, material)
    comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collide else unreal.CollisionEnabled.NO_COLLISION)
    try:
        comp.set_editor_property("cast_shadow", bool(shadow))
    except Exception:
        pass
    a.set_actor_scale3d(unreal.Vector(scl_m[0], scl_m[1], scl_m[2]))
    if label and label != "decor":
        pass  # 默认标签由 UE 分配即可，避免几千次 set_actor_label 触发编辑器刷新
    a.set_editor_property("tags", [unreal.Name(TAG)])
    return a


def decor_cyl(loc, rad_m, h_m, material, label="pylon"):
    a = e_lvl.spawn_actor_from_class(unreal.StaticMeshActor, loc, unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
    if a is None:
        return None
    comp = a.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(CYL)
    comp.set_material(0, material)
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    try:
        comp.set_editor_property("cast_shadow", False)
    except Exception:
        pass
    a.set_actor_scale3d(unreal.Vector(rad_m * 2.0, rad_m * 2.0, h_m))
    a.set_actor_label("GLStyle_" + label)
    a.set_editor_property("tags", [unreal.Name(TAG)])
    return a


def spawn_text(loc, rot, text, world_size, color_rgb, font_obj, text_mat):
    a = e_lvl.spawn_actor_from_class(unreal.TextRenderActor, loc, rot)
    if a is None:
        return None
    tc = a.get_component_by_class(unreal.TextRenderComponent)
    try:
        tc.set_text(text)
    except Exception:
        tc.set_editor_property("text", text)
    try:
        tc.set_editor_property("world_size", float(world_size))
    except Exception:
        pass
    try:
        tc.set_editor_property("text_color", unreal.Color(r=int(color_rgb[0] * 255), g=int(color_rgb[1] * 255), b=int(color_rgb[2] * 255), a=255))
    except Exception:
        pass
    try:
        tc.set_editor_property("font", font_obj)
    except Exception:
        pass
    if text_mat is not None:
        try:
            tc.set_editor_property("text_material", text_mat)
        except Exception:
            pass
    try:
        tc.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_Center)
        tc.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TextCenter)
    except Exception:
        pass
    try:
        a.get_component_by_class(unreal.TextRenderComponent).set_editor_property("cast_shadow", False)
    except Exception:
        pass
    a.set_actor_label("GLStyleSign_" + text[:14])
    a.set_editor_property("tags", [unreal.Name(TAG)])
    return a


def clean_old_style():
    actors = e_lvl.get_all_level_actors()
    n = 0
    for a in actors:
        try:
            tags = a.get_editor_property("tags") or []
            if any(str(t) == TAG for t in tags):
                e_lvl.destroy_actor(a)
                n += 1
        except Exception:
            pass
    return n


def update_lighting(map_label):
    actors = e_lvl.get_all_level_actors()
    sun_n = sky_n = fog_n = 0
    for a in actors:
        cls = a.get_class().get_name()
        if cls == "DirectionalLight":
            a.set_actor_rotation(unreal.Rotator(pitch=-44.0, yaw=132.0, roll=0.0), False)
            dc = a.get_component_by_class(unreal.DirectionalLightComponent)
            dc.set_editor_property("intensity", 6.2)
            dc.set_editor_property("light_color", unreal.Color(r=238, g=246, b=255, a=255))
            try:
                dc.set_editor_property("dynamic_shadow_distance_movable_light", 65000.0)
            except Exception:
                pass
            sun_n += 1
        elif cls == "SkyLight":
            slc = a.get_component_by_class(unreal.SkyLightComponent)
            slc.set_editor_property("real_time_capture", True)
            slc.set_editor_property("intensity", 1.55)
            try:
                slc.set_editor_property("light_color", unreal.Color(r=210, g=228, b=255, a=255))
            except Exception:
                pass
            slc.recapture_sky()
            sky_n += 1
        elif cls == "ExponentialHeightFog":
            fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            fc.set_editor_property("fog_density", 0.0030)
            fc.set_editor_property("start_distance", 1400.0)
            try:
                fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.24, 0.36, 0.54, 1.0))
            except Exception:
                try:
                    fc.set_editor_property("fog_inscattering_color", unreal.Color(r=120, g=158, b=205, a=255))
                except Exception:
                    pass
            fog_n += 1
    # PostProcessVolume（无限范围）：适度 Bloom 与暗角，让霓虹灯带有辉光
    pp = None
    for a in e_lvl.get_all_level_actors():
        if a.get_class().get_name() == "PostProcessVolume":
            pp = a
            break
    if pp is None:
        pp = e_lvl.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator())
    if pp is not None:
        for pname in ("infinite_extent", "b_unbound"):
            try:
                pp.set_editor_property(pname, True)
            except Exception:
                pass
        try:
            s = pp.get_editor_property("settings")
            for ov, val in [("override_bloom_intensity", True), ("bloom_intensity", 0.45),
                            ("override_vignette_intensity", True), ("vignette_intensity", 0.16)]:
                try:
                    s.set_editor_property(ov, val)
                except Exception:
                    pass
            pp.set_editor_property("settings", s)
        except Exception as ex:
            L("pp settings warn: " + str(ex))
    L(map_label + " lighting updated: sun=" + str(sun_n) + " sky=" + str(sky_n) + " fog=" + str(fog_n))


def actor_aabb(a):
    try:
        orig, ext = a.get_actor_bounds(False)
        return float(orig.x), float(orig.y), float(orig.z), float(ext.x), float(ext.y), float(ext.z)
    except Exception:
        loc = a.get_actor_location()
        s = a.get_actor_scale3d()
        return float(loc.x), float(loc.y), float(loc.z), abs(float(s.x)) * 50.0, abs(float(s.y)) * 50.0, abs(float(s.z)) * 50.0


def dress_port_map():
    load_ok = level_sub.load_level("/Game/Maps/L_GreylinePort")
    L("load L_GreylinePort: " + str(load_ok))
    removed = clean_old_style()
    L("cleaned old decor: " + str(removed))
    update_lighting("L_GreylinePort")

    m_dark = mat("M_SteelDark")
    m_glass = mat("M_GlassBlue")
    m_cyan = mat("M_ApexCyanGlow")
    m_orange = mat("M_ApexOrangeGlow")
    m_red = mat("M_ApexRedGlow")
    m_white = mat("M_ApexWhiteShell")
    m_conc = mat("M_Concrete")

    font_obj = el.load_asset("/Engine/EngineFonts/Roboto.Roboto")
    text_mat = el.load_asset("/Engine/EngineMaterials/DefaultTextMaterialOpaque.DefaultTextMaterialOpaque")

    # 统计地面高度：面积最大的水平板作为地面参考 Z
    blocks = []
    ground_z = 0.0
    best_area = 0.0
    for a in e_lvl.get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        if comp is None or comp.get_editor_property("static_mesh") != CUBE:
            continue
        ox, oy, oz, ex, ey, ez = actor_aabb(a)
        area = ex * ey
        if ez < 150.0 and area > best_area:
            best_area = area
            ground_z = oz + ez
        # 大楼体块：底面至少 3m x 3m，高度 3.4m~55m，排除超大边界围墙
        if ez > 170.0 and ez < 5500.0 and ex > 150.0 and ey > 150.0 and ex < 20000.0 and ey < 20000.0:
            rot = a.get_actor_rotation()
            if abs(rot.pitch) < 3.0 and abs(rot.roll) < 3.0:
                blocks.append((a, ox, oy, oz, ex, ey, ez))

    L("building blocks found: " + str(len(blocks)) + " ground_z=" + str(ground_z))
    # 优先处理体量最大的 75 栋楼，控制装饰 Actor 总量
    blocks.sort(key=lambda b: b[4] * b[5] * b[6], reverse=True)
    blocks = blocks[:75]
    names = ["GREYLINE", "SECTOR-04", "HAVOC", "HARBOR 09", "DROPZONE", "VANGUARD", "APEX-7", "HELIOS", "TIDAL", "QUAY 12", "BASTION", "NEXUS"]
    sign_count = 0
    spawned = 0

    for bi, (a, ox, oy, oz, ex, ey, ez) in enumerate(blocks):
        x0, x1 = ox - ex, ox + ex
        y0, y1 = oy - ey, oy + ey
        z0, z1 = oz - ez, oz + ez
        H = z1 - z0
        if min(ex, ey) >= 230.0 and H >= 360.0:
            # 1) 四角深钢立柱（外挑 12cm）
            for cx in (x0, x1):
                for cy in (y0, y1):
                    decor_box(unreal.Vector(cx, cy, (z0 + z1) * 0.5), (0.46, 0.46, (H + 20.0) / 100.0), m_dark, label="pillar")
                    spawned += 1
            # 2) 楼层水平腰线 + 玻璃幕墙带 + 竖向窗棂（一楼地面以上留空避免挡门）
            floor_h = 360.0
            f = 1
            while f * floor_h + 160.0 < H:
                zb = z0 + f * floor_h
                # 层间金属腰线（四圈细条）
                for (lx, ly, sx, sy) in [(ox, y0, 2 * ex / 100.0 + 0.3, 0.18), (ox, y1, 2 * ex / 100.0 + 0.3, 0.18),
                                         (x0, oy, 0.18, 2 * ey / 100.0 + 0.3), (x1, oy, 0.18, 2 * ey / 100.0 + 0.3)]:
                    decor_box(unreal.Vector(lx, ly, zb), (sx, sy, 0.20), m_dark, label="ledge")
                    spawned += 1
                wz = zb + 165.0
                wh_m = 1.45
                # 四面玻璃带
                faces = [
                    (ox, y0 - 4.0, (2 * ex - 60.0) / 100.0, 0.06, True),
                    (ox, y1 + 4.0, (2 * ex - 60.0) / 100.0, 0.06, True),
                    (x0 - 4.0, oy, 0.06, (2 * ey - 60.0) / 100.0, False),
                    (x1 + 4.0, oy, 0.06, (2 * ey - 60.0) / 100.0, False),
                ]
                for (fx, fy, sx, sy, along_x) in faces:
                    span_cm = (2 * ex - 60.0) if along_x else (2 * ey - 60.0)
                    if span_cm < 260.0:
                        continue
                    decor_box(unreal.Vector(fx, fy, wz), (sx, sy, wh_m), m_glass, label="glass", shadow=False)
                    spawned += 1
                    # 窗棂竖条（约 3.5m 一根）
                    n_mull = max(1, int(span_cm // 350.0))
                    for mi in range(1, n_mull + 1):
                        tpos = -span_cm * 0.5 + mi * (span_cm / (n_mull + 1))
                        mx = fx + tpos if along_x else fx
                        my = fy if along_x else fy + tpos
                        decor_box(unreal.Vector(mx, my, wz), (0.10, 0.10, wh_m), m_dark, label="mullion")
                        spawned += 1
                    # 每隔一层在玻璃带下沿加一条青色发光灯槽（APEX 建筑灯带感）
                    if (f % 2 == 1) or bi % 3 == 0:
                        lx = fx if along_x else fx + (7.0 if fx < ox else -7.0)
                        ly = fy + (7.0 if fy < oy else -7.0) if not along_x else fy + (7.0 if fy < oy else -7.0)
                        # 发光灯带贴在立面外侧（x0/y0 外侧减偏移，x1/y1 外侧加偏移）
                        if along_x:
                            lx, ly = ox, fy - 6.0 if fy < oy else fy + 6.0
                            lsx, lsy = (span_cm - 80.0) / 100.0, 0.025
                        else:
                            lx, ly = fx - 6.0 if fx < ox else fx + 6.0, oy
                            lsx, lsy = 0.025, (span_cm - 80.0) / 100.0
                        gmat = m_cyan if bi % 3 != 2 else m_orange
                        decor_box(unreal.Vector(lx, ly, wz - 88.0), (lsx, lsy, 0.045), gmat, label="neon", shadow=False)
                        spawned += 1
                f += 1

            # 3) 楼顶护栏压顶圈
            for (lx, ly, sx, sy) in [(ox, y0, 2 * ex / 100.0 + 0.5, 0.35), (ox, y1, 2 * ex / 100.0 + 0.5, 0.35),
                                     (x0, oy, 0.35, 2 * ey / 100.0 + 0.5), (x1, oy, 0.35, 2 * ey / 100.0 + 0.5)]:
                decor_box(unreal.Vector(lx, ly, z1 + 14.0), (sx, sy, 0.32), m_dark, label="roofrim")
                spawned += 1

            # 4) 外墙大幅全息英文标牌（TextRenderActor，纯 ASCII 引擎默认字体清晰锐利）
            if bi % 2 == 0 and sign_count < 36:
                sign_text = names[sign_count % len(names)]
                s_rgb = (0.35, 0.92, 1.0) if sign_count % 3 != 1 else (1.0, 0.45, 0.16)
                # 放在 -Y 外立面（多数镜头可见）+ 略外挑底板
                bx, by, bz = ox, y0 - 16.0, z0 + min(H - 90.0, 310.0)
                decor_box(unreal.Vector(bx, by + 8.0, bz), (min(2 * ex * 0.72, 1100.0) / 100.0, 0.16, 1.35), m_dark, label="signboard")
                # TextRender 面向 -Y：默认文字法向为 +X，绕 Z 转 -90 度使其朝向 -Y
                spawn_text(unreal.Vector(bx, by - 2.0, bz), unreal.Rotator(pitch=0.0, yaw=-90.0, roll=0.0),
                           sign_text, 58.0, s_rgb, font_obj, text_mat)
                sign_count += 1
        else:
            # 细高墙段也加顶压顶盖与两端立柱，弱化光秃长墙
            for (lx, ly, sx, sy) in [(ox, y0, 2 * ex / 100.0 + 0.2, 0.24), (ox, y1, 2 * ex / 100.0 + 0.2, 0.24)]:
                decor_box(unreal.Vector(lx, ly, z1 + 8.0), (sx, sy, 0.18), m_dark, label="wallcap")
                spawned += 1

    # 5) 地面科幻导引标线 / 停机坪 H 标 / 警戒斜纹（贴地无碰撞，避开建筑占地）
    def overlaps_building(x, y, pad=60.0):
        for (_, bx0, by0, bz0, bex, bey, bez) in blocks:
            if bx0 - bex - pad < x < bx0 + bex + pad and by0 - bey - pad < y < by0 + bey + pad:
                if bz0 - bez < ground_z + 150.0:
                    return True
        return False

    gz = ground_z + 2.2
    # 地面长导向线（纵横道路）
    for gy in range(-15000, 16000, 900):
        gx = 0.0
        if not overlaps_building(gx, gy, 80.0):
            decor_box(unreal.Vector(gx, gy, gz), (0.28, 4.6, 0.02), m_white, label="roadline")
    for gx in range(-15000, 16000, 900):
        if not overlaps_building(gx, -600.0, 80.0):
            decor_box(unreal.Vector(gx, -600.0, gz), (4.6, 0.28, 0.02), m_orange, label="guideline")

    # 6) 主要道路两侧的科幻路灯信标柱（避开建筑与主路中线）
    lamp_pts = []
    for gy in range(-12000, 13000, 2600):
        for gx in (-2200.0, 2200.0):
            if not overlaps_building(gx, gy, 150.0):
                lamp_pts.append((gx, gy))
    for (lx, ly) in lamp_pts[:32]:
        decor_cyl(unreal.Vector(lx, ly, ground_z + 330.0), 0.14, 6.6, m_dark, label="lamp_pole")
        decor_box(unreal.Vector(lx, ly, ground_z + 670.0), (0.6, 0.6, 0.16), m_cyan, label="lamp_head")
        decor_box(unreal.Vector(lx, ly, ground_z + 540.0), (0.30, 0.30, 0.03), m_cyan, label="lamp_ring")

    level_sub.save_current_level()
    L("port map saved. spawned decor approx=" + str(spawned) + " signs=" + str(sign_count))


def dress_range_map():
    load_ok = level_sub.load_level("/Game/Maps/L_Range")
    L("load L_Range: " + str(load_ok))
    clean_old_style()
    update_lighting("L_Range")
    m_dark = mat("M_SteelDark")
    m_cyan = mat("M_ApexCyanGlow")
    m_orange = mat("M_ApexOrangeGlow")
    font_obj = el.load_asset("/Engine/EngineFonts/Roboto.Roboto")
    text_mat = el.load_asset("/Engine/EngineMaterials/DefaultTextMaterialOpaque.DefaultTextMaterialOpaque")

    # 靶场射击位地面的分区色线与发光侧栏（无碰撞）
    for i in range(-6, 7):
        x = i * 450.0
        decor_box(unreal.Vector(x, -900.0, 3.0), (0.22, 12.0, 0.02), m_cyan if i % 3 == 0 else m_dark, label="lane")
    # 射击位后方/上方醒目的英文灯牌（面向 +Y 的靶场方向，文字朝向 -Y 便于射手看到）
    spawn_text(unreal.Vector(0.0, -1200.0, 520.0), unreal.Rotator(pitch=0.0, yaw=90.0, roll=0.0), "GREYLINE // GUN LAB", 78.0, (0.35, 0.92, 1.0), font_obj, text_mat)
    level_sub.save_current_level()
    L("range map saved")


upgrade_materials()
dress_port_map()
dress_range_map()
# 完成后切回主地图，保持编辑器当前关卡为港口图
level_sub.load_level("/Game/Maps/L_GreylinePort")
L("ALL DONE")
