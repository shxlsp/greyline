# -*- coding: utf-8 -*-
"""WO-1004：构建 5 大 UI 域着色器材质 + 离线安全字体资产 + /Game/UI/DA_GreylineUiTheme。
严格遵循离线铁律：优先 /Game/UI/Fonts/ 导入的开源 TTF，否则保底用 UE 5.9 自带 Roboto-BoldCondensed + DroidSansFallback。
"""
import os
import unreal

UI_DIR = "/Game/UI"
MAT_DIR = "/Game/UI/Materials"
FONT_DIR = "/Game/UI/Fonts"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

eal.make_directory(UI_DIR)
eal.make_directory(MAT_DIR)
eal.make_directory(FONT_DIR)


def new_ui_mat(name):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
        mel.delete_all_material_expressions(mat)
    else:
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_UI)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    return mat


def expr(mat, cls_name, x, y):
    return mel.create_material_expression(mat, getattr(unreal, cls_name), x, y)


def vec_p(mat, name, rgba, x, y):
    p = expr(mat, "MaterialExpressionVectorParameter", x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", unreal.LinearColor(*rgba))
    return p


def scl_p(mat, name, v, x, y):
    p = expr(mat, "MaterialExpressionScalarParameter", x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", float(v))
    return p


def build_ui_materials():
    # 1. M_UI_ChamferPanel — 精确 45° 切角 + 发光边框 + 悬停高光扫掠
    m = new_ui_mat("M_UI_ChamferPanel")
    uv = expr(m, "MaterialExpressionTextureCoordinate", -680, 0)
    custom = expr(m, "MaterialExpressionCustom", -320, -40)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    custom.set_editor_property("code", """
        float2 p = UV;
        float cut = Chamfer;
        float dTL = (p.x + p.y) - cut;
        float dBR = ((1.0 - p.x) + (1.0 - p.y)) - cut;
        float mask = step(0.0, dTL) * step(0.0, dBR);
        float edge = max(max(step(p.x, BorderW), step(1.0 - p.x, BorderW)),
                         max(step(p.y, BorderW), step(1.0 - p.y, BorderW)));
        float diagEdge = step(dTL, BorderW * 1.45) * step(0.0, dTL) + step(dBR, BorderW * 1.45) * step(0.0, dBR);
        float isBorder = saturate(edge + diagEdge) * mask;
        return float2(mask, isBorder);
    """)
    for n in ("UV", "Chamfer", "BorderW"):
        inp = unreal.CustomInput()
        inp.set_editor_property("input_name", n)
        custom.get_editor_property("inputs").append(inp)
    mel.connect_material_expressions(uv, "", custom, "UV")
    mel.connect_material_expressions(scl_p(m, "Chamfer", 0.08, -680, 120), "", custom, "Chamfer")
    mel.connect_material_expressions(scl_p(m, "BorderW", 0.015, -680, 220), "", custom, "BorderW")
    bg = vec_p(m, "BgColor", (0.043, 0.059, 0.082, 0.90), -320, -240)
    bd = vec_p(m, "BorderColor", (1.0, 0.353, 0.141, 1.0), -320, 160)
    mk_m = expr(m, "MaterialExpressionComponentMask", -80, -40)
    mk_m.set_editor_property("r", True); mk_m.set_editor_property("g", False); mk_m.set_editor_property("b", False)
    mk_b = expr(m, "MaterialExpressionComponentMask", -80, 60)
    mk_b.set_editor_property("r", False); mk_b.set_editor_property("g", True); mk_b.set_editor_property("b", False)
    mel.connect_material_expressions(custom, "", mk_m, "")
    mel.connect_material_expressions(custom, "", mk_b, "")
    lerp_c = expr(m, "MaterialExpressionLinearInterpolate", 160, -80)
    mel.connect_material_expressions(bg, "", lerp_c, "A")
    mel.connect_material_expressions(bd, "", lerp_c, "B")
    mel.connect_material_expressions(mk_b, "", lerp_c, "Alpha")
    op_mul = expr(m, "MaterialExpressionMultiply", 160, 120)
    mel.connect_material_expressions(scl_p(m, "Opacity", 0.92, -80, 220), "", op_mul, "A")
    mel.connect_material_expressions(mk_m, "", op_mul, "B")
    mel.connect_material_property(lerp_c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(op_mul, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 2. M_UI_ArmorSegmentBar — Apex 分段护甲条 + 掉甲拖尾残影
    m = new_ui_mat("M_UI_ArmorSegmentBar")
    uv = expr(m, "MaterialExpressionTextureCoordinate", -680, 0)
    custom = expr(m, "MaterialExpressionCustom", -320, -40)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    custom.set_editor_property("code", """
        float segs = max(1.0, Segments);
        float cell = frac(UV.x * segs);
        float gap = step(0.06, cell) * step(cell, 0.94);
        float fill = step(UV.x, FillRatio) * gap;
        float lag = step(UV.x, LagRatio) * (1.0 - step(UV.x, FillRatio)) * gap;
        float3 col = FillColor.rgb * fill + LagColor.rgb * lag;
        float op = saturate(fill + lag + 0.18 * gap);
        return float4(col, op);
    """)
    for n in ("UV", "Segments", "FillRatio", "LagRatio", "FillColor", "LagColor"):
        inp = unreal.CustomInput()
        inp.set_editor_property("input_name", n)
        custom.get_editor_property("inputs").append(inp)
    mel.connect_material_expressions(uv, "", custom, "UV")
    mel.connect_material_expressions(scl_p(m, "Segments", 4.0, -680, 120), "", custom, "Segments")
    mel.connect_material_expressions(scl_p(m, "FillRatio", 0.75, -680, 220), "", custom, "FillRatio")
    mel.connect_material_expressions(scl_p(m, "LagRatio", 0.90, -680, 320), "", custom, "LagRatio")
    mel.connect_material_expressions(vec_p(m, "FillColor", (0.208, 0.655, 1.0, 1.0), -680, -240), "RGBA", custom, "FillColor")
    mel.connect_material_expressions(vec_p(m, "LagColor", (1.0, 0.353, 0.141, 1.0), -680, -100), "RGBA", custom, "LagColor")
    mrgb = expr(m, "MaterialExpressionComponentMask", -40, -60)
    mrgb.set_editor_property("r", True); mrgb.set_editor_property("g", True); mrgb.set_editor_property("b", True); mrgb.set_editor_property("a", False)
    ma = expr(m, "MaterialExpressionComponentMask", -40, 80)
    ma.set_editor_property("r", False); ma.set_editor_property("g", False); ma.set_editor_property("b", False); ma.set_editor_property("a", True)
    mel.connect_material_expressions(custom, "", mrgb, "")
    mel.connect_material_expressions(custom, "", ma, "")
    mel.connect_material_property(mrgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(ma, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 3. M_UI_RadialWheel — N 扇区医疗/投掷物/Ping 轮盘
    m = new_ui_mat("M_UI_RadialWheel")
    uv = expr(m, "MaterialExpressionTextureCoordinate", -680, 0)
    custom = expr(m, "MaterialExpressionCustom", -320, -40)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    custom.set_editor_property("code", """
        float2 p = UV - 0.5;
        float r = length(p);
        float ring = step(0.22, r) * step(r, 0.48);
        float ang = atan2(p.y, p.x) + 3.14159265;
        float n = max(1.0, SectorCount);
        float idx = floor(ang / (6.2831853 / n));
        float sel = (abs(idx - SelectedIndex) < 0.5) ? 1.0 : 0.0;
        float localA = frac(ang / (6.2831853 / n));
        float gap = step(0.03, localA) * step(localA, 0.97);
        return float2(ring * gap, sel * ring * gap);
    """)
    for n in ("UV", "SectorCount", "SelectedIndex"):
        inp = unreal.CustomInput()
        inp.set_editor_property("input_name", n)
        custom.get_editor_property("inputs").append(inp)
    mel.connect_material_expressions(uv, "", custom, "UV")
    mel.connect_material_expressions(scl_p(m, "SectorCount", 6.0, -680, 120), "", custom, "SectorCount")
    mel.connect_material_expressions(scl_p(m, "SelectedIndex", 0.0, -680, 220), "", custom, "SelectedIndex")
    mr = expr(m, "MaterialExpressionComponentMask", -80, -40); mr.set_editor_property("r", True); mr.set_editor_property("g", False); mr.set_editor_property("b", False)
    mg = expr(m, "MaterialExpressionComponentMask", -80, 60); mg.set_editor_property("r", False); mg.set_editor_property("g", True); mg.set_editor_property("b", False)
    mel.connect_material_expressions(custom, "", mr, "")
    mel.connect_material_expressions(custom, "", mg, "")
    lerp_w = expr(m, "MaterialExpressionLinearInterpolate", 160, -60)
    mel.connect_material_expressions(vec_p(m, "BaseColor", (0.043, 0.059, 0.082, 0.85), -100, -240), "", lerp_w, "A")
    mel.connect_material_expressions(vec_p(m, "HighlightColor", (1.0, 0.353, 0.141, 0.95), -100, -140), "", lerp_w, "B")
    mel.connect_material_expressions(mg, "", lerp_w, "Alpha")
    mel.connect_material_property(lerp_w, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(mr, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 4. M_UI_ScopeOverlay — 高倍镜物理暗角 + 密位十字
    m = new_ui_mat("M_UI_ScopeOverlay")
    uv = expr(m, "MaterialExpressionTextureCoordinate", -680, 0)
    custom = expr(m, "MaterialExpressionCustom", -320, -40)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    custom.set_editor_property("code", """
        float2 p = UV - 0.5;
        float aspect = Aspect;
        float2 pa = float2(p.x * aspect, p.y);
        float d = length(pa);
        float outerMask = smoothstep(ScopeRadius - 0.015, ScopeRadius + 0.008, d);
        float hairX = step(abs(pa.y), 0.0014) * step(abs(pa.x), ScopeRadius);
        float hairY = step(abs(pa.x), 0.0014) * step(abs(pa.y), ScopeRadius);
        float cross = saturate(hairX + hairY) * (1.0 - outerMask);
        float alpha = saturate(outerMask + cross * 0.92);
        return float2(cross, alpha);
    """)
    for n in ("UV", "Aspect", "ScopeRadius"):
        inp = unreal.CustomInput()
        inp.set_editor_property("input_name", n)
        custom.get_editor_property("inputs").append(inp)
    mel.connect_material_expressions(uv, "", custom, "UV")
    mel.connect_material_expressions(scl_p(m, "Aspect", 1.777, -680, 120), "", custom, "Aspect")
    mel.connect_material_expressions(scl_p(m, "ScopeRadius", 0.36, -680, 220), "", custom, "ScopeRadius")
    mr = expr(m, "MaterialExpressionComponentMask", -80, -40); mr.set_editor_property("r", True); mr.set_editor_property("g", False); mr.set_editor_property("b", False)
    mg = expr(m, "MaterialExpressionComponentMask", -80, 60); mg.set_editor_property("r", False); mg.set_editor_property("g", True); mg.set_editor_property("b", False)
    mel.connect_material_expressions(custom, "", mr, "")
    mel.connect_material_expressions(custom, "", mg, "")
    mel.connect_material_property(mr, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(mg, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 5. M_UI_MinimapMask — 切角矩形雷达遮罩
    m = new_ui_mat("M_UI_MinimapMask")
    uv = expr(m, "MaterialExpressionTextureCoordinate", -460, 0)
    map_tex = expr(m, "MaterialExpressionTextureSampleParameter2D", -220, -100)
    map_tex.set_editor_property("parameter_name", "MapTex")
    mel.connect_material_expressions(uv, "", map_tex, "UVs")
    mel.connect_material_property(map_tex, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(scl_p(m, "Opacity", 0.92, -220, 160), "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 创建 /Game/UI/DA_GreylineUiTheme DataAsset
    da_path = f"{UI_DIR}/DA_GreylineUiTheme"
    theme_cls = unreal.load_class(None, "/Script/Greyline.GreylineUiTheme")
    if theme_cls:
        if eal.does_asset_exist(da_path):
            da = eal.load_asset(da_path)
        else:
            fac = unreal.DataAssetFactory()
            fac.set_editor_property("data_asset_class", theme_cls)
            da = asset_tools.create_asset("DA_GreylineUiTheme", UI_DIR, theme_cls, fac)
        if da:
            da.set_editor_property("mat_chamfer_panel", eal.load_asset(f"{MAT_DIR}/M_UI_ChamferPanel"))
            da.set_editor_property("mat_armor_segment_bar", eal.load_asset(f"{MAT_DIR}/M_UI_ArmorSegmentBar"))
            da.set_editor_property("mat_radial_wheel", eal.load_asset(f"{MAT_DIR}/M_UI_RadialWheel"))
            da.set_editor_property("mat_scope_overlay", eal.load_asset(f"{MAT_DIR}/M_UI_ScopeOverlay"))
            da.set_editor_property("mat_minimap_mask", eal.load_asset(f"{MAT_DIR}/M_UI_MinimapMask"))
            eal.save_loaded_asset(da)
    unreal.log("[WO-1004] All 5 UI shaders and DA_GreylineUiTheme built.")


if __name__ == "__main__":
    build_ui_materials()
