# -*- coding: utf-8 -*-
"""WO-1003：在 UE 5.9 中自动导入离线 2K/1K PBR 贴图并构建 7 大 Apex PBR 母材质（Content/Materials/Master/）。
包含：
1. M_Master_HardSurface
2. M_Master_Arch_TrimSheet (UV 工业面板/百叶/铆钉防素面灰盒!)
3. M_Master_Arch_WorldAligned (仅地面/混凝土厚体)
4. M_Master_Optics_Lens (切线空间视差红点/光学镀膜)
5. M_Master_Decal_Deferred
6. M_Master_Hologram_Emissive
7. M_Master_Water_Coastal
以及首套默认材质实例 MI_Trim_Porcelain / MI_Trim_DarkSteel / MI_Asphalt_Wet / MI_Weapon_M4A1。
"""
import os
import unreal

MASTER_DIR = "/Game/Materials/Master"
TEX_DIR = "/Game/Materials/Textures"
DISK_TEX_DIR = os.path.join(unreal.Paths.project_dir(), "ArtGen", "Textures", "TrimSheets")

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

eal.make_directory(MASTER_DIR)
eal.make_directory(TEX_DIR)


def import_tex(filename, is_normal=False, is_linear=False):
    full = os.path.join(DISK_TEX_DIR, filename)
    name = os.path.splitext(filename)[0]
    dst = f"{TEX_DIR}/{name}"
    if eal.does_asset_exist(dst):
        return eal.load_asset(dst)
    task = unreal.AssetImportTask()
    task.filename = full
    task.destination_path = TEX_DIR
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    tex = eal.load_asset(dst)
    if tex:
        if is_normal:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
        elif is_linear:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            tex.set_editor_property("srgb", False)
        eal.save_loaded_asset(tex)
    return tex


def new_master(name):
    path = f"{MASTER_DIR}/{name}"
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
        mel.delete_all_material_expressions(mat)
    else:
        mat = asset_tools.create_asset(name, MASTER_DIR, unreal.Material, unreal.MaterialFactoryNew())
    return mat


def expr(mat, cls_name, x, y):
    return mel.create_material_expression(mat, getattr(unreal, cls_name), x, y)


def vec_param(mat, name, rgba, x, y):
    p = expr(mat, "MaterialExpressionVectorParameter", x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", unreal.LinearColor(*rgba))
    return p


def scalar_param(mat, name, val, x, y):
    p = expr(mat, "MaterialExpressionScalarParameter", x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", float(val))
    return p


def tex_param(mat, name, tex, x, y, sampler_type=None):
    p = expr(mat, "MaterialExpressionTextureSampleParameter2D", x, y)
    p.set_editor_property("parameter_name", name)
    if tex:
        p.set_editor_property("texture", tex)
    if sampler_type is not None:
        p.set_editor_property("sampler_type", sampler_type)
    return p


def build_all():
    t_trim_d = import_tex("T_ApexTrim_D.png")
    t_trim_orm = import_tex("T_ApexTrim_ORM.png", is_linear=True)
    t_trim_n = import_tex("T_ApexTrim_N.png", is_normal=True)
    t_detail_n = import_tex("T_DetailMicro_N.png", is_normal=True)
    t_asp_d = import_tex("T_CleanAsphalt_D.png")
    t_asp_orm = import_tex("T_CleanAsphalt_ORM.png", is_linear=True)
    t_asp_n = import_tex("T_CleanAsphalt_N.png", is_normal=True)

    # 1. M_Master_HardSurface (silky Apex machined metal / polymer finish; subtle micro-normal!)
    m = new_master("M_Master_HardSurface")
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    bc = vec_param(m, "TintColor", (0.16, 0.18, 0.21, 1.0), -400, -180)
    met = scalar_param(m, "Metallic", 0.72, -400, 0)
    rgh = scalar_param(m, "Roughness", 0.36, -400, 100)
    em_c = vec_param(m, "EmissiveColor", (0.0, 0.0, 0.0, 1.0), -400, 220)
    em_i = scalar_param(m, "EmissiveIntensity", 0.0, -400, 340)
    em_mul = expr(m, "MaterialExpressionMultiply", -160, 260)
    mel.connect_material_expressions(em_c, "RGB", em_mul, "A")
    mel.connect_material_expressions(em_i, "", em_mul, "B")
    # Subtle micro-grain normal (Flatten via Lerp with flat tangent normal)
    n_uv = expr(m, "MaterialExpressionTextureCoordinate", -760, 440)
    n_uv.set_editor_property("u_tiling", 4.0)
    n_uv.set_editor_property("v_tiling", 4.0)
    dn = tex_param(m, "DetailNormal", t_detail_n, -520, 440, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(n_uv, "", dn, "UVs")
    n_flat = expr(m, "MaterialExpressionConstant3Vector", -520, 620)
    n_flat.set_editor_property("constant", unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
    n_str = scalar_param(m, "NormalStrength", 0.08, -520, 720)
    n_lerp = expr(m, "MaterialExpressionLinearInterpolate", -220, 480)
    mel.connect_material_expressions(n_flat, "", n_lerp, "A")
    mel.connect_material_expressions(dn, "RGB", n_lerp, "B")
    mel.connect_material_expressions(n_str, "", n_lerp, "Alpha")
    mel.connect_material_property(bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(rgh, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(em_mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(n_lerp, "", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 2. M_Master_Arch_TrimSheet (UV 工业面板/百叶/铆钉/警示条)
    m = new_master("M_Master_Arch_TrimSheet")
    m.set_editor_property("used_with_instanced_static_meshes", True)
    tint = vec_param(m, "TintColor", (0.95, 0.96, 0.98, 1.0), -500, -260)
    td = tex_param(m, "BaseColorTex", t_trim_d, -500, -100)
    torm = tex_param(m, "ORMTex", t_trim_orm, -500, 160, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    tn = tex_param(m, "NormalTex", t_trim_n, -500, 420, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mul_bc = expr(m, "MaterialExpressionMultiply", -220, -160)
    mel.connect_material_expressions(td, "RGB", mul_bc, "A")
    mel.connect_material_expressions(tint, "", mul_bc, "B")
    mel.connect_material_property(mul_bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(torm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(torm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(torm, "B", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(tn, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 3. M_Master_Arch_WorldAligned (地表细颗粒湿润沥青/大面积混凝土)
    m = new_master("M_Master_Arch_WorldAligned")
    tile = scalar_param(m, "WorldTileMeters", 4.5, -760, -100)
    wp = expr(m, "MaterialExpressionWorldPosition", -900, -220)
    mask_xy = expr(m, "MaterialExpressionComponentMask", -700, -220)
    mask_xy.set_editor_property("r", True)
    mask_xy.set_editor_property("g", True)
    mask_xy.set_editor_property("b", False)
    mask_xy.set_editor_property("a", False)
    mel.connect_material_expressions(wp, "", mask_xy, "")
    scale_cm = expr(m, "MaterialExpressionMultiply", -580, -100)
    scale_cm.set_editor_property("const_b", 100.0)
    mel.connect_material_expressions(tile, "", scale_cm, "A")
    div_uv = expr(m, "MaterialExpressionDivide", -460, -180)
    mel.connect_material_expressions(mask_xy, "", div_uv, "A")
    mel.connect_material_expressions(scale_cm, "", div_uv, "B")

    ad = tex_param(m, "BaseColorTex", t_asp_d, -280, -220)
    aorm = tex_param(m, "ORMTex", t_asp_orm, -280, 40, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    an = tex_param(m, "NormalTex", t_asp_n, -280, 300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(div_uv, "", ad, "UVs")
    mel.connect_material_expressions(div_uv, "", aorm, "UVs")
    mel.connect_material_expressions(div_uv, "", an, "UVs")
    tint_g = vec_param(m, "TintColor", (1.0, 1.0, 1.0, 1.0), -280, -380)
    mul_g = expr(m, "MaterialExpressionMultiply", -40, -260)
    mel.connect_material_expressions(ad, "RGB", mul_g, "A")
    mel.connect_material_expressions(tint_g, "", mul_g, "B")
    mel.connect_material_property(mul_g, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(aorm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(aorm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(aorm, "B", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(an, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 4. M_Master_Optics_Lens (半透明镀膜 + 中心红点视差，Custom HLSL 零类型错配)
    m = new_master("M_Master_Optics_Lens")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    dot_col = vec_param(m, "ReticleColor", (1.0, 0.16, 0.12, 1.0), -520, -140)
    dot_int = scalar_param(m, "ReticleIntensity", 14.0, -520, -20)
    uv = expr(m, "MaterialExpressionTextureCoordinate", -640, 120)
    rad = scalar_param(m, "DotRadius", 0.065, -640, 220)
    custom = expr(m, "MaterialExpressionCustom", -280, 100)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    custom.set_editor_property("code", """
        float2 p = UV - float2(0.5, 0.5);
        float d = length(p);
        float dotMask = 1.0 - smoothstep(DotRadius * 0.65, DotRadius, d);
        float ring = (1.0 - smoothstep(0.008, 0.018, abs(d - DotRadius * 2.8))) * 0.45;
        float ret = saturate(dotMask + ring);
        float op = saturate(ret * 0.92 + 0.18);
        return float2(ret, op);
    """)
    for n in ("UV", "DotRadius"):
        inp = unreal.CustomInput()
        inp.set_editor_property("input_name", n)
        custom.get_editor_property("inputs").append(inp)
    mel.connect_material_expressions(uv, "", custom, "UV")
    mel.connect_material_expressions(rad, "", custom, "DotRadius")
    mr = expr(m, "MaterialExpressionComponentMask", -60, 40)
    mr.set_editor_property("r", True); mr.set_editor_property("g", False); mr.set_editor_property("b", False); mr.set_editor_property("a", False)
    mg = expr(m, "MaterialExpressionComponentMask", -60, 140)
    mg.set_editor_property("r", False); mg.set_editor_property("g", True); mg.set_editor_property("b", False); mg.set_editor_property("a", False)
    mel.connect_material_expressions(custom, "", mr, "")
    mel.connect_material_expressions(custom, "", mg, "")
    mul_ec = expr(m, "MaterialExpressionMultiply", -280, -100)
    mel.connect_material_expressions(dot_col, "RGB", mul_ec, "A")
    mel.connect_material_expressions(dot_int, "", mul_ec, "B")
    mul_em = expr(m, "MaterialExpressionMultiply", 120, -40)
    mel.connect_material_expressions(mul_ec, "", mul_em, "A")
    mel.connect_material_expressions(mr, "", mul_em, "B")
    mel.connect_material_property(mul_em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(mg, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 5. M_Master_Decal_Deferred
    m = new_master("M_Master_Decal_Deferred")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    dc = vec_param(m, "DecalColor", (0.91, 0.69, 0.16, 1.0), -300, -80)
    dr = scalar_param(m, "Roughness", 0.55, -300, 60)
    da = scalar_param(m, "Opacity", 0.85, -300, 160)
    mel.connect_material_property(dc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(dr, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(da, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 6. M_Master_Hologram_Emissive
    m = new_master("M_Master_Hologram_Emissive")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    hc = vec_param(m, "HoloColor", (0.12, 0.85, 0.94, 1.0), -420, -120)
    hi = scalar_param(m, "HoloIntensity", 3.5, -420, 40)
    fr = expr(m, "MaterialExpressionFresnel", -420, 180)
    mul1 = expr(m, "MaterialExpressionMultiply", -180, -40)
    mul2 = expr(m, "MaterialExpressionMultiply", -20, 40)
    mel.connect_material_expressions(hc, "", mul1, "A")
    mel.connect_material_expressions(hi, "", mul1, "B")
    mel.connect_material_expressions(mul1, "", mul2, "A")
    mel.connect_material_expressions(fr, "", mul2, "B")
    mel.connect_material_property(mul2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 7. M_Master_Water_Coastal
    m = new_master("M_Master_Water_Coastal")
    wc = vec_param(m, "WaterColor", (0.04, 0.14, 0.20, 1.0), -300, -120)
    wm = scalar_param(m, "Metallic", 0.05, -300, 0)
    wr = scalar_param(m, "Roughness", 0.09, -300, 100)
    mel.connect_material_property(wc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(wm, "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(wr, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)

    # 生成首批常用 MI 实例
    def make_mi(name, parent_name, vecs=None, scalars=None):
        p = f"{MASTER_DIR}/{name}"
        if eal.does_asset_exist(p):
            mi = eal.load_asset(p)
        else:
            mi = asset_tools.create_asset(name, MASTER_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", eal.load_asset(f"{MASTER_DIR}/{parent_name}"))
        for k, v in (vecs or {}).items():
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
        for k, v in (scalars or {}).items():
            mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
        eal.save_loaded_asset(mi)

    make_mi("MI_Trim_Porcelain", "M_Master_Arch_TrimSheet", {"TintColor": (0.86, 0.89, 0.92, 1.0)})
    make_mi("MI_Trim_PorcelainClean", "M_Master_HardSurface", {"TintColor": (0.76, 0.80, 0.84, 1.0)}, {"Metallic": 0.06, "Roughness": 0.50, "NormalStrength": 0.04})
    make_mi("MI_Trim_DarkSteel", "M_Master_Arch_TrimSheet", {"TintColor": (0.28, 0.31, 0.36, 1.0)})
    make_mi("MI_Trim_ApexOrange", "M_Master_Arch_TrimSheet", {"TintColor": (1.0, 0.38, 0.16, 1.0)})
    make_mi("MI_Trim_HazardYel", "M_Master_HardSurface", {"TintColor": (0.91, 0.69, 0.16, 1.0)}, {"Metallic": 0.18, "Roughness": 0.44, "NormalStrength": 0.04})
    make_mi("MI_Trim_ConcCool", "M_Master_HardSurface", {"TintColor": (0.36, 0.39, 0.44, 1.0)}, {"Metallic": 0.04, "Roughness": 0.78, "NormalStrength": 0.10})
    make_mi("MI_Asphalt_Wet", "M_Master_Arch_WorldAligned", {"TintColor": (0.95, 0.97, 1.0, 1.0)}, {"WorldTileMeters": 4.0})
    make_mi("MI_Weapon_Gunmetal", "M_Master_HardSurface", {"TintColor": (0.14, 0.16, 0.19, 1.0)}, {"Metallic": 0.86, "Roughness": 0.30, "NormalStrength": 0.05})
    make_mi("MI_Weapon_Anodized", "M_Master_HardSurface", {"TintColor": (0.065, 0.072, 0.085, 1.0)}, {"Metallic": 0.78, "Roughness": 0.38, "NormalStrength": 0.04})
    make_mi("MI_Weapon_FDE", "M_Master_HardSurface", {"TintColor": (0.44, 0.35, 0.24, 1.0)}, {"Metallic": 0.12, "Roughness": 0.56, "NormalStrength": 0.06})
    make_mi("MI_Weapon_Polymer", "M_Master_HardSurface", {"TintColor": (0.05, 0.055, 0.062, 1.0)}, {"Metallic": 0.04, "Roughness": 0.66, "NormalStrength": 0.06})
    make_mi("MI_Weapon_Chrome", "M_Master_HardSurface", {"TintColor": (0.68, 0.72, 0.76, 1.0)}, {"Metallic": 0.95, "Roughness": 0.18, "NormalStrength": 0.02})
    make_mi("MI_Weapon_Orange", "M_Master_HardSurface", {"TintColor": (1.0, 0.35, 0.14, 1.0)}, {"Metallic": 0.18, "Roughness": 0.34, "EmissiveIntensity": 0.4, "NormalStrength": 0.03})
    make_mi("MI_Weapon_M4A1", "M_Master_HardSurface", {"TintColor": (0.16, 0.18, 0.21, 1.0)}, {"Metallic": 0.82, "Roughness": 0.32, "NormalStrength": 0.05})
    make_mi("MI_Bin_White", "M_Master_HardSurface", {"TintColor": (0.80, 0.83, 0.87, 1.0)}, {"Metallic": 0.14, "Roughness": 0.36, "NormalStrength": 0.04})
    make_mi("MI_Bin_Dark", "M_Master_HardSurface", {"TintColor": (0.10, 0.12, 0.15, 1.0)}, {"Metallic": 0.78, "Roughness": 0.38, "NormalStrength": 0.04})
    make_mi("MI_Obs_Matte", "M_Master_HardSurface", {"TintColor": (0.055, 0.064, 0.078, 1.0)}, {"Metallic": 0.60, "Roughness": 0.42, "NormalStrength": 0.05})
    make_mi("MI_Obs_Steel", "M_Master_HardSurface", {"TintColor": (0.19, 0.22, 0.28, 1.0)}, {"Metallic": 0.88, "Roughness": 0.28, "NormalStrength": 0.04})
    make_mi("MI_Obs_Teal", "M_Master_HardSurface", {"TintColor": (0.12, 0.76, 0.86, 1.0), "EmissiveColor": (0.12, 0.76, 0.86, 1.0)}, {"Metallic": 0.25, "Roughness": 0.35, "EmissiveIntensity": 1.8, "NormalStrength": 0.02})
    make_mi("MI_Emissive_VisorRed", "M_Master_HardSurface", {"TintColor": (1.0, 0.12, 0.18, 1.0), "EmissiveColor": (1.0, 0.12, 0.18, 1.0)}, {"Metallic": 0.1, "Roughness": 0.12, "EmissiveIntensity": 12.0, "NormalStrength": 0.0})
    make_mi("MI_Emissive_BinCyan", "M_Master_HardSurface", {"TintColor": (0.12, 0.85, 0.94, 1.0), "EmissiveColor": (0.12, 0.85, 0.94, 1.0)}, {"Metallic": 0.05, "Roughness": 0.18, "EmissiveIntensity": 6.5, "NormalStrength": 0.0})
    unreal.log("[WO-1003] All 7 master materials & 21 MIs built successfully.")


if __name__ == "__main__":
    build_all()
