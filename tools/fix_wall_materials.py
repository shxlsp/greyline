# -*- coding: utf-8 -*-
"""UE 内执行：修复 4 个 mode=wall 材质的 ComponentMask float2 问题（不删旧节点，直接重连 MP_BASE_COLOR），并用 get_material_error_expressions 全量扫描材质错误。"""
import unreal

el = unreal.EditorAssetLibrary
ml = unreal.MaterialEditingLibrary


def link(a, b, inp=""):
    return ml.connect_material_expressions(a, "", b, inp)


def mask_c(mat, wp, r, g, b, x, y):
    m = ml.create_material_expression(mat, unreal.MaterialExpressionComponentMask, x, y)
    m.set_editor_property("r", bool(r))
    m.set_editor_property("g", bool(g))
    m.set_editor_property("b", bool(b))
    m.set_editor_property("a", False)
    link(wp, m, "")
    return m


def mul_c(mat, a, c, x, y):
    m = ml.create_material_expression(mat, unreal.MaterialExpressionMultiply, x, y)
    m.set_editor_property("const_b", float(c))
    link(a, m, "A")
    return m


def tri(mat, src, period_cm, x, y):
    u = mul_c(mat, src, 1.0 / period_cm, x, y)
    fr = ml.create_material_expression(mat, unreal.MaterialExpressionFrac, x + 120, y)
    link(u, fr, "")
    m2 = mul_c(mat, fr, 2.0, x + 240, y)
    sub = ml.create_material_expression(mat, unreal.MaterialExpressionSubtract, x + 360, y)
    sub.set_editor_property("const_b", 1.0)
    link(m2, sub, "A")
    ab = ml.create_material_expression(mat, unreal.MaterialExpressionAbs, x + 480, y)
    link(sub, ab, "")
    return ab


def sat(mat, a, x, y):
    s = ml.create_material_expression(mat, unreal.MaterialExpressionSaturate, x, y)
    link(a, s, "")
    return s


wall_specs = [
    ("M_BuildingWall", 260.0, 135.0),
    ("M_BuildingDark", 220.0, 110.0),
    ("M_SteelRust", 180.0, 100.0),
    ("M_TankOlive", 200.0, 120.0),
    ("M_ApexDarkCarbon", 140.0, 90.0),
    ("M_RangeWall", 220.0, 120.0),
]

wall_results = []
for name, cu, cv in wall_specs:
    path = "/Game/Materials/" + name
    mat = el.load_asset(path)
    vc = None
    for e in ml.get_material_expressions(mat):
        if e.get_class().get_name() == "MaterialExpressionVectorParameter" and str(e.get_editor_property("parameter_name")) == "Color":
            vc = e
            break
    if vc is None:
        vc = ml.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1000, 0)
        vc.set_editor_property("parameter_name", "Color")

    wp = ml.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -2400, 700)
    mx = mask_c(mat, wp, True, False, False, -2200, 600)
    my = mask_c(mat, wp, False, True, False, -2200, 760)
    mz = mask_c(mat, wp, False, False, True, -2200, 920)
    a1 = ml.create_material_expression(mat, unreal.MaterialExpressionAdd, -2000, 680)
    link(mx, a1, "A")
    link(my, a1, "B")

    su = sat(mat, mul_c(mat, tri(mat, a1, cu, -1800, 0), 24.0, -1280, 0), -1120, 0)
    sv = sat(mat, mul_c(mat, tri(mat, mz, cv, -1800, 260), 24.0, -1280, 260), -1120, 260)
    seam = ml.create_material_expression(mat, unreal.MaterialExpressionMultiply, -900, 120)
    link(su, seam, "A")
    link(sv, seam, "B")

    dark = mul_c(mat, vc, 0.52, -900, -80)
    lp = ml.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -700, 40)
    link(dark, lp, "A")
    link(vc, lp, "B")
    link(seam, lp, "Alpha")
    ml.connect_material_property(lp, "", unreal.MaterialProperty.MP_BASE_COLOR)

    ml.recompile_material(mat)
    el.save_asset(path)
    errs = ml.get_material_error_expressions(mat)
    gm = float(ml.get_material_default_scalar_parameter_value(mat, "Metallic"))
    gr = float(ml.get_material_default_scalar_parameter_value(mat, "Roughness"))
    wall_results.append((name, len(errs), round(gm, 2), round(gr, 2)))

# 全量扫描 /Game/Materials 下所有材质的编译错误表达式
all_paths = el.list_assets("/Game/Materials")
mat_error_names = []
checked = 0
for p in all_paths:
    ap = p.split(".")[0] if "." in p else p
    obj = el.load_asset(ap)
    if isinstance(obj, unreal.Material):
        checked += 1
        try:
            errs = ml.get_material_error_expressions(obj)
            if errs and len(errs) > 0:
                mat_error_names.append(ap)
        except Exception:
            pass

unreal.log("WALL_FIX_RESULTS=" + str(wall_results) + " checked=" + str(checked) + " mat_error_names=" + str(mat_error_names))
{"wall": wall_results, "checked": checked, "mat_error_names": mat_error_names}
