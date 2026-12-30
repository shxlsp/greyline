# -*- coding: utf-8 -*-
"""UE 内执行：只原地改参数默认值+连接引脚，绝不 delete 节点，杜绝 IsRooted 崩溃。处理崩溃前未保存的 14 个材质，并复核 M_ApexTintMetal。"""
import unreal

el = unreal.EditorAssetLibrary
ml = unreal.MaterialEditingLibrary

# (name, Color默认, Metallic, Roughness, Emissive默认)
SPECS = [
    ("M_ContainerWhite", (0.74, 0.78, 0.81), 0.40, 0.44, (0.0, 0.0, 0.0)),
    ("M_GunMetal", (0.10, 0.12, 0.15), 0.70, 0.34, (0.0, 0.0, 0.0)),
    ("M_Polymer", (0.065, 0.075, 0.09), 0.12, 0.48, (0.0, 0.0, 0.0)),
    ("M_RailAccent", (0.30, 0.34, 0.40), 0.80, 0.28, (0.0, 0.0, 0.0)),
    ("M_RangeAccent", (0.18, 0.80, 0.96), 0.50, 0.30, (0.0, 0.0, 0.0)),
    ("M_WoodAccent", (0.38, 0.20, 0.09), 0.12, 0.48, (0.0, 0.0, 0.0)),
    ("M_CrateTool", (0.18, 0.23, 0.29), 0.48, 0.40, (0.0, 0.0, 0.0)),
    ("M_CrateWeapon", (0.15, 0.22, 0.18), 0.42, 0.42, (0.0, 0.0, 0.0)),
    ("M_CrateMed", (0.82, 0.86, 0.88), 0.15, 0.38, (0.0, 0.0, 0.0)),
    ("M_CrateFile", (0.25, 0.29, 0.36), 0.60, 0.36, (0.0, 0.0, 0.0)),
    ("M_CrateSafe", (0.11, 0.14, 0.20), 0.78, 0.30, (0.0, 0.0, 0.0)),
    ("M_GlassBlue", (0.035, 0.09, 0.15), 0.35, 0.26, (0.006, 0.025, 0.045)),
    ("M_RoadWhite", (0.84, 0.88, 0.92), 0.1, 0.55, (0.0, 0.0, 0.0)),
    ("M_PropColor", (0.35, 0.38, 0.34), 0.15, 0.55, (0.0, 0.0, 0.0)),
]


def apply_batch(specs):
    out = []
    for name, rgb, mv, rv, em in specs:
        mat = el.load_asset("/Game/Materials/" + name)
        exprs = ml.get_material_expressions(mat)
        scolor, sp_m, sp_r, sp_e = [], None, None, None
        for e in exprs:
            cls = e.get_class().get_name()
            if cls == "MaterialExpressionVectorParameter":
                pn = str(e.get_editor_property("parameter_name"))
                if pn == "Color":
                    scolor.append(e)
                elif pn == "EmissiveColor":
                    sp_e = e
            elif cls == "MaterialExpressionScalarParameter":
                pn = str(e.get_editor_property("parameter_name"))
                if pn == "Metallic":
                    sp_m = e
                elif pn == "Roughness":
                    sp_r = e

        col_l = unreal.LinearColor(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
        em_l = unreal.LinearColor(float(em[0]), float(em[1]), float(em[2]), 1.0)
        if not scolor:
            c = ml.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -900, 0)
            c.set_editor_property("parameter_name", "Color")
            scolor.append(c)
        for c in scolor:
            c.set_editor_property("default_value", col_l)

        if sp_m is None:
            sp_m = ml.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 200)
            sp_m.set_editor_property("parameter_name", "Metallic")
        sp_m.set_editor_property("default_value", float(mv))
        ml.connect_material_property(sp_m, "", unreal.MaterialProperty.MP_METALLIC)

        if sp_r is None:
            sp_r = ml.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 360)
            sp_r.set_editor_property("parameter_name", "Roughness")
        sp_r.set_editor_property("default_value", float(rv))
        ml.connect_material_property(sp_r, "", unreal.MaterialProperty.MP_ROUGHNESS)

        if sp_e is None:
            sp_e = ml.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -900, -200)
            sp_e.set_editor_property("parameter_name", "EmissiveColor")
        sp_e.set_editor_property("default_value", em_l)
        ml.connect_material_property(sp_e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        # M_PropColor 等原先可能没接 BaseColor 的 Color 参数确保连上（若输入节点已是 Color 参数链就不动）
        if name == "M_PropColor":
            ml.connect_material_property(scolor[0], "", unreal.MaterialProperty.MP_BASE_COLOR)

        ml.recompile_material(mat)
        el.save_asset("/Game/Materials/" + name)
        gm = float(ml.get_material_default_scalar_parameter_value(mat, "Metallic"))
        gr = float(ml.get_material_default_scalar_parameter_value(mat, "Roughness"))
        out.append((name, round(gm, 3), round(gr, 3), round(mv, 3), abs(gm - mv) < 0.01 and abs(gr - rv) < 0.01))
    return out


import time
r1 = apply_batch(SPECS[:5])
await asyncio.sleep(1.5)
r2 = apply_batch(SPECS[5:10])
await asyncio.sleep(1.5)
r3 = apply_batch(SPECS[10:])

# 复核 M_ApexTintMetal 与 M_GlassBlue 关键参数
tm = el.load_asset("/Game/Materials/M_ApexTintMetal.M_ApexTintMetal")
gb = el.load_asset("/Game/Materials/M_GlassBlue.M_GlassBlue")
info = {
    "apex_tint_metal_params": [str(n) for n in ml.get_vector_parameter_names(tm)] if hasattr(ml, 'get_vector_parameter_names') else 'n/a',
    "tint_m": float(ml.get_material_default_scalar_parameter_value(tm, "Metallic")),
    "tint_r": float(ml.get_material_default_scalar_parameter_value(tm, "Roughness")),
    "glass_m": float(ml.get_material_default_scalar_parameter_value(gb, "Metallic")),
    "glass_r": float(ml.get_material_default_scalar_parameter_value(gb, "Roughness")),
    "glass_em_node": ml.get_material_property_input_node(gb, unreal.MaterialProperty.MP_EMISSIVE_COLOR).get_class().get_name(),
}
unreal.log("SAFE_MAT_DONE bad=" + str([r for r in (r1 + r2 + r3) if not r[4]]) + " info=" + str(info))
{"r1": r1, "r2": r2, "r3": r3, "info": info}
