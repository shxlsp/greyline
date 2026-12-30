# -*- coding: utf-8 -*-
"""在 UE 编辑器内直接执行：用官方 delete_all_material_expressions 彻底重建材质节点图。
确保 Color/Metallic/Roughness/EmissiveColor 各只有一份参数节点且连到对应引脚，金属度粗糙度自发光真正生效。
"""
import unreal

el = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
ml = unreal.MaterialEditingLibrary
TAGLOG = "CLEAN_MAT"


def L(s):
    unreal.log(TAGLOG + " " + str(s))


def link(a, b, inp=""):
    ok = ml.connect_material_expressions(a, "", b, inp)
    return bool(ok)


def mul_c(a, c, x, y, mat):
    m = ml.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
    m.set_editor_property("const_b", float(c))
    link(a, m, "A")
    return m


def tri(mat, axis_node, period_cm, x, y):
    u = mul_c(axis_node, 1.0 / period_cm, x, y, mat)
    fr = ml.create_material_expression(mat, unreal.MaterialExpressionFrac, x + 140, y)
    link(u, fr, "")
    m2 = mul_c(fr, 2.0, x + 280, y, mat)
    sub = ml.create_material_expression(mat, unreal.MaterialExpressionSubtract, x + 420, y)
    sub.set_editor_property("const_b", 1.0)
    link(m2, sub, "A")
    ab = ml.create_material_expression(mat, unreal.MaterialExpressionAbs, x + 560, y)
    link(sub, ab, "")
    return ab


def sat(mat, a, x, y):
    s = ml.create_material_expression(mat, unreal.MaterialExpressionSaturate, x, y)
    link(a, s, "")
    return s


def lerp(mat, a, b, al, x, y):
    lp = ml.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, x, y)
    link(a, lp, "A")
    link(b, lp, "B")
    link(al, lp, "Alpha")
    return lp


def rebuild(name, rgb, metallic, roughness, mode="none", cell_u=240.0, cell_v=130.0, emissive=(0.0, 0.0, 0.0)):
    full = "/Game/Materials/" + name
    if not el.does_asset_exist(full):
        mat = at.create_asset(name, "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    else:
        mat = el.load_asset(full)
    ml.delete_all_material_expressions(mat)

    vc = ml.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1100, 0)
    vc.set_editor_property("parameter_name", "Color")
    vc.set_editor_property("default_value", unreal.LinearColor(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0))

    me = ml.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1100, 240)
    me.set_editor_property("parameter_name", "Metallic")
    me.set_editor_property("default_value", float(metallic))
    ml.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC)

    re = ml.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1100, 380)
    re.set_editor_property("parameter_name", "Roughness")
    re.set_editor_property("default_value", float(roughness))
    ml.connect_material_property(re, "", unreal.MaterialProperty.MP_ROUGHNESS)

    ee = ml.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1100, -260)
    ee.set_editor_property("parameter_name", "EmissiveColor")
    ee.set_editor_property("default_value", unreal.LinearColor(float(emissive[0]), float(emissive[1]), float(emissive[2]), 1.0))
    ml.connect_material_property(ee, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    col_out = vc
    if mode in ("wall", "floor"):
        wp = ml.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -2100, 700)
        cmx = ml.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1900, 620)
        cmx.set_editor_property("r", True)
        link(wp, cmx, "")
        cmy = ml.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1900, 800)
        cmy.set_editor_property("g", True)
        link(wp, cmy, "")
        cmz = ml.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1900, 980)
        cmz.set_editor_property("b", True)
        link(wp, cmz, "")
        a1 = ml.create_material_expression(mat, unreal.MaterialExpressionAdd, -1700, 700)
        link(cmx, a1, "A")
        link(cmy, a1, "B")
        if mode == "wall":
            u_expr, v_expr = a1, cmz
        else:
            u_expr, v_expr = cmx, cmy
        su = sat(mat, mul_c(tri(mat, u_expr, cell_u, -1500, 0), 24.0, -980, 0, mat), -840, 0)
        sv = sat(mat, mul_c(tri(mat, v_expr, cell_v, -1500, 260), 24.0, -980, 260, mat), -840, 260)
        seam = ml.create_material_expression(mat, unreal.MaterialExpressionMultiply, -680, 120)
        link(su, seam, "A")
        link(sv, seam, "B")
        dark = mul_c(vc, 0.45, -680, -120, mat)
        col_out = lerp(mat, dark, vc, seam, -480, 40)
    elif mode == "corrugated":
        a1 = ml.create_material_expression(mat, unreal.MaterialExpressionAdd, -1800, 700)
        wp = ml.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -2100, 700)
        cmx = ml.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1950, 660)
        cmx.set_editor_property("r", True)
        link(wp, cmx, "")
        cmy = ml.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -1950, 820)
        cmy.set_editor_property("g", True)
        link(wp, cmy, "")
        link(cmx, a1, "A")
        link(cmy, a1, "B")
        rib = tri(mat, a1, 32.0, -1500, 0)
        col_out = lerp(mat, mul_c(vc, 0.64, -600, -60, mat), vc, rib, -420, 20)

    # 微弱 3D 噪点（float3 WorldPosition 接 Noise Position，保证签名匹配）
    try:
        wp2 = ml.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1200, 720)
        n = ml.create_material_expression(mat, unreal.MaterialExpressionNoise, -960, 720)
        link(wp2, n, "")
        try:
            n.set_editor_property("scale", 0.008)
        except Exception:
            pass
        nf = ml.create_material_expression(mat, unreal.MaterialExpressionAdd, -560, 720)
        nf.set_editor_property("const_b", 1.0)
        link(mul_c(n, 0.09, -760, 720, mat), nf, "A")
        cmul = ml.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, 60)
        link(col_out, cmul, "A")
        link(nf, cmul, "B")
        col_out = cmul
    except Exception as ex:
        L("noise skip " + name + ": " + str(ex))

    ml.connect_material_property(col_out, "", unreal.MaterialProperty.MP_BASE_COLOR)
    ml.recompile_material(mat)
    el.save_asset(full)

    # 读回校验
    got_m = float(ml.get_material_default_scalar_parameter_value(mat, "Metallic"))
    got_r = float(ml.get_material_default_scalar_parameter_value(mat, "Roughness"))
    return (name, round(got_m, 3), round(got_r, 3), abs(got_m - metallic) < 0.01 and abs(got_r - roughness) < 0.01)


results = []
# 新建参数材质/发光材质保持原函数逻辑（M_ApexGlow 等已是干净的独立参数）
results.append(rebuild("M_ApexTintMetal", (0.35, 0.42, 0.50), 0.60, 0.32))
results.append(rebuild("M_ApexWhiteShell", (0.74, 0.79, 0.84), 0.22, 0.34))
results.append(rebuild("M_ApexDarkCarbon", (0.06, 0.08, 0.11), 0.50, 0.34, mode="wall", cell_u=140.0, cell_v=90.0))
results.append(rebuild("M_ApexRedShell", (0.86, 0.20, 0.12), 0.35, 0.32))
results.append(rebuild("M_ApexDeathbox", (0.92, 0.24, 0.10), 0.42, 0.34))
results.append(rebuild("M_ApexGoldMetal", (0.86, 0.62, 0.20), 0.88, 0.26))
results.append(rebuild("M_ApexOpticLens", (0.06, 0.30, 0.42), 0.60, 0.14, emissive=(0.02, 0.22, 0.32)))

results.append(rebuild("M_BuildingWall", (0.58, 0.64, 0.71), 0.14, 0.56, mode="wall", cell_u=260.0, cell_v=135.0))
results.append(rebuild("M_BuildingDark", (0.09, 0.13, 0.19), 0.55, 0.38, mode="wall", cell_u=220.0, cell_v=110.0))
results.append(rebuild("M_Concrete", (0.37, 0.41, 0.46), 0.08, 0.72, mode="floor", cell_u=260.0, cell_v=260.0))
results.append(rebuild("M_Asphalt", (0.07, 0.085, 0.11), 0.12, 0.72, mode="floor", cell_u=420.0, cell_v=420.0))
results.append(rebuild("M_RangeFloor", (0.10, 0.12, 0.15), 0.25, 0.55, mode="floor", cell_u=250.0, cell_v=250.0))
results.append(rebuild("M_RangeWall", (0.25, 0.30, 0.37), 0.35, 0.46, mode="wall", cell_u=220.0, cell_v=120.0))
results.append(rebuild("M_SteelDark", (0.10, 0.13, 0.17), 0.75, 0.32))
results.append(rebuild("M_SteelRust", (0.28, 0.18, 0.13), 0.55, 0.46, mode="wall", cell_u=180.0, cell_v=100.0))
results.append(rebuild("M_TankOlive", (0.18, 0.25, 0.24), 0.45, 0.42, mode="wall", cell_u=200.0, cell_v=120.0))
results.append(rebuild("M_Sandbag", (0.27, 0.30, 0.31), 0.05, 0.85))

results.append(rebuild("M_ContainerRed", (0.66, 0.14, 0.11), 0.45, 0.42, mode="corrugated"))
results.append(rebuild("M_ContainerBlue", (0.09, 0.28, 0.58), 0.45, 0.42, mode="corrugated"))
results.append(rebuild("M_ContainerTeal", (0.06, 0.43, 0.45), 0.45, 0.42, mode="corrugated"))
results.append(rebuild("M_ContainerYellow", (0.85, 0.52, 0.09), 0.42, 0.44, mode="corrugated"))
results.append(rebuild("M_ContainerOlive", (0.22, 0.31, 0.23), 0.45, 0.44, mode="corrugated"))
results.append(rebuild("M_ContainerWhite", (0.74, 0.78, 0.81), 0.40, 0.44, mode="corrugated"))

results.append(rebuild("M_GunMetal", (0.10, 0.12, 0.15), 0.70, 0.34))
results.append(rebuild("M_Polymer", (0.065, 0.075, 0.09), 0.12, 0.48))
results.append(rebuild("M_RailAccent", (0.30, 0.34, 0.40), 0.80, 0.28))
results.append(rebuild("M_RangeAccent", (0.18, 0.80, 0.96), 0.50, 0.30))
results.append(rebuild("M_WoodAccent", (0.38, 0.20, 0.09), 0.12, 0.48))

results.append(rebuild("M_CrateTool", (0.18, 0.23, 0.29), 0.48, 0.40))
results.append(rebuild("M_CrateWeapon", (0.15, 0.22, 0.18), 0.42, 0.42))
results.append(rebuild("M_CrateMed", (0.82, 0.86, 0.88), 0.15, 0.38))
results.append(rebuild("M_CrateFile", (0.25, 0.29, 0.36), 0.60, 0.36))
results.append(rebuild("M_CrateSafe", (0.11, 0.14, 0.20), 0.78, 0.30))
# 深海蓝低反光玻璃（金属度 0.35、粗糙度 0.26、自发光微弱冷蓝——绝不发白）
results.append(rebuild("M_GlassBlue", (0.035, 0.09, 0.15), 0.35, 0.26, emissive=(0.006, 0.025, 0.045)))
results.append(rebuild("M_RoadWhite", (0.84, 0.88, 0.92), 0.1, 0.55))
results.append(rebuild("M_PropColor", (0.35, 0.38, 0.34), 0.15, 0.55))

bad = [r for r in results if not r[3]]
unreal.log(TAGLOG + " rebuilt count=" + str(len(results)) + " mismatch_count=" + str(len(bad)) + " bad=" + str(bad))
unreal.log(TAGLOG + " CLEAN_REBUILD_OK")
'CLEAN_REBUILD_OK:' + str(len(results)) + ' mismatch=' + str(len(bad))
