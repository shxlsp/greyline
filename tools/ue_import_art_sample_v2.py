# -*- coding: utf-8 -*-
"""Art sample v2 UE import + verify + scene + screenshot attempt.
Imports procedural PBR textures, builds M_ArtV2_* materials, imports FBX
kit pieces / POI modules, assigns by slot name, builds L_ArtSampleV2,
writes reports/art_sample/ue_verify_v2.json, tries SceneCapture2D shot.
Run via tools/invoke_ue.ps1:
  UnrealEditor-Cmd.exe Greyline.uproject -run=pythonscript -script=tools/ue_import_art_sample_v2.py
"""
import json, os, re
import unreal

PROJ = unreal.Paths.project_dir()
TEX_DIR = os.path.join(PROJ, "ArtGen", "Textures", "ArtSampleV2")
FBX_DIR = os.path.join(PROJ, "ArtGen", "FBX", "ArtSample")
EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary

SETS = {  # material suffix -> (tex set, metallic)
    "ArmorWhite": ("ArmorWhite", 0.25), "ArmorGraphite": ("ArmorGraphite", 0.55),
    "PaintOrange": ("PaintOrange", 0.20), "FabricOlive": ("FabricOlive", 0.0),
    "FabricBlack": ("FabricBlack", 0.0), "Concrete": ("Concrete", 0.0),
    "MetalDark": ("MetalDark", 0.85), "Rubber": ("Rubber", 0.0),
}
SINGLE = {"DecalOperator": "T_DecalOperator_Base.jpg",
          "Sign": "T_SignCheckpoint_Base.jpg",
          "Hazard": "T_HazardBand_Base.jpg"}
PARAMS = {  # suffix -> (base rgb, metallic, rough, emissive rgb, strength, opacity)
    "VisorGlass": ((0.05, 0.35, 0.42), 0.1, 0.08, (0.10, 0.75, 0.88), 1.1, 0.92),
    "WindowGlass": ((0.35, 0.55, 0.60), 0.1, 0.06, (0.2, 0.4, 0.45), 0.35, 0.45),
    "LampWarm": ((1.0, 0.8, 0.55), 0.0, 0.3, (1.0, 0.72, 0.40), 3.0, 1.0),
}
MESHES = ["SM_Op_AssaultV2_Undersuit", "SM_Op_AssaultV2_Helmet",
          "SM_Op_AssaultV2_ChestRig", "SM_Op_AssaultV2_Pauldron",
          "SM_Op_AssaultV2_Forearm", "SM_Op_AssaultV2_LegArmor",
          "SM_Op_AssaultV2_Backpack",
          "SM_POI_FloorV2", "SM_POI_WallV2", "SM_POI_CanopyV2",
          "SM_POI_BarrierV2", "SM_POI_CrateV2", "SM_POI_MastV2"]

def import_texture(fname):
    dst = "/Game/Assets/ArtSampleV2/Textures"
    EAL.make_directory(dst)
    task = unreal.AssetImportTask()
    task.filename = os.path.join(TEX_DIR, fname)
    task.destination_path = dst
    task.destination_name = os.path.splitext(fname)[0]
    task.automated = True; task.replace_existing = True; task.save = True
    TOOLS.import_asset_tasks([task])
    tex = EAL.load_asset(f"{dst}/{task.destination_name}")
    if tex:
        if "_Normal" in fname:
            tex.set_editor_property("compression_settings",
                                    unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
        elif "_Rough" in fname or "_AO" in fname:
            tex.set_editor_property("srgb", False)
        EAL.save_loaded_asset(tex)
    return tex

def tex_sample(mat, tex, x, y):
    n = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, x, y)
    n.set_editor_property("texture", tex)
    return n

def make_material(suffix):
    dst = "/Game/Assets/ArtSampleV2/Materials"
    EAL.make_directory(dst)
    path = f"{dst}/M_ArtV2_{suffix}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    mat = TOOLS.create_asset(f"M_ArtV2_{suffix}", dst, unreal.Material,
                             unreal.MaterialFactoryNew())
    if suffix in SETS:
        texset, metallic = SETS[suffix]
        base = tex_sample(mat, import_texture(f"T_{texset}_Base.jpg"), -600, -200)
        ao = tex_sample(mat, import_texture(f"T_{texset}_AO.jpg"), -600, 60)
        mul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -320, -160)
        MEL.connect_material_expressions(base, "RGB", mul, "A")
        MEL.connect_material_expressions(ao, "RGB", mul, "B")
        MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
        rough = tex_sample(mat, import_texture(f"T_{texset}_Rough.jpg"), -600, 300)
        MEL.connect_material_property(rough, "RGB", unreal.MaterialProperty.MP_ROUGHNESS)
        nrm = tex_sample(mat, import_texture(f"T_{texset}_Normal.png"), -600, 540)
        MEL.connect_material_property(nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)
        const = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 420)
        const.set_editor_property("r", metallic)
        MEL.connect_material_property(const, "", unreal.MaterialProperty.MP_METALLIC)
    elif suffix in SINGLE:
        base = tex_sample(mat, import_texture(SINGLE[suffix]), -600, -200)
        MEL.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        const = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 200)
        const.set_editor_property("r", 0.55)
        MEL.connect_material_property(const, "", unreal.MaterialProperty.MP_ROUGHNESS)
    else:
        rgb, metallic, rough_v, emis, strength, opacity = PARAMS[suffix]
        def v3(vals, y, prop, scale=1.0):
            n = MEL.create_material_expression(
                mat, unreal.MaterialExpressionConstant3Vector, -500, y)
            n.set_editor_property("constant", unreal.LinearColor(
                vals[0] * scale, vals[1] * scale, vals[2] * scale, 1.0))
            MEL.connect_material_property(n, "", prop)
        v3(rgb, -250, unreal.MaterialProperty.MP_BASE_COLOR)
        v3(emis, 0, unreal.MaterialProperty.MP_EMISSIVE_COLOR, strength)
        for val, y, prop in [(metallic, 220, unreal.MaterialProperty.MP_METALLIC),
                             (rough_v, 320, unreal.MaterialProperty.MP_ROUGHNESS),
                             (opacity, 420, unreal.MaterialProperty.MP_OPACITY)]:
            n = MEL.create_material_expression(
                mat, unreal.MaterialExpressionConstant, -500, y)
            n.set_editor_property("r", val)
            MEL.connect_material_property(n, "", prop)
        if opacity < 1.0:
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    try:
        MEL.recompile_material(mat)
    except Exception as e:
        unreal.log_warning(f'[ARTV2] recompile deferred {suffix}: {e}')
    EAL.save_loaded_asset(mat)
    return mat

def import_mesh(name, collision):
    dst = "/Game/Assets/ArtSampleV2/Meshes"
    EAL.make_directory(dst)
    fbx = os.path.join(FBX_DIR, name + ".fbx")
    if not os.path.exists(fbx):
        unreal.log_error(f"[ARTV2] missing {fbx}")
        return None
    opts = unreal.FbxImportUI()
    opts.import_mesh = True; opts.import_textures = False
    opts.import_materials = False; opts.import_as_skeletal = False
    sm = opts.static_mesh_import_data
    sm.combine_meshes = True
    sm.auto_generate_collision = collision
    sm.import_uniform_scale = 1.0
    task = unreal.AssetImportTask()
    task.filename = fbx; task.destination_path = dst
    task.destination_name = name; task.automated = True
    task.replace_existing = True; task.save = True; task.options = opts
    TOOLS.import_asset_tasks([task])
    mesh = EAL.load_asset(f"{dst}/{name}")
    if not mesh:
        unreal.log_error(f"[ARTV2] import failed {name}")
        return None
    mats = mesh.get_editor_property("static_materials")
    assigned, missing = [], []
    for i, slot in enumerate(mats):
        slot_name = str(slot.material_slot_name)
        suffix = re.sub(r"_\d+$", "", slot_name.replace("MI_ArtV2_", ""))
        mpath = f"/Game/Assets/ArtSampleV2/Materials/M_ArtV2_{suffix}"
        if EAL.does_asset_exist(mpath):
            mesh.set_material(i, EAL.load_asset(mpath)); assigned.append(slot_name)
        else:
            missing.append(slot_name)
    EAL.save_loaded_asset(mesh)
    ext = mesh.get_bounds().box_extent
    tris = -1
    for fn in ("get_num_triangles", "get_num_triangles_for_lod"):
        if hasattr(mesh, fn):
            try:
                tris = int(getattr(mesh, fn)(0)); break
            except Exception:
                pass
    info = {"bounds_cm": [round(ext.x * 2, 1), round(ext.y * 2, 1), round(ext.z * 2, 1)],
            "tris_lod0": tris, "slots": [str(s.material_slot_name) for s in mats],
            "assigned": assigned, "missing": missing}
    unreal.log(f"[ARTV2] {name} tris={tris} bounds={info['bounds_cm']} missing={missing}")
    return info

def spawn(mesh_path, loc, rot=(0, 0, 0), label=""):
    mesh = EAL.load_asset(mesh_path)
    if not mesh:
        return None
    actor = unreal.EditorLevelLibrary.spawn_actor_from_object(
        mesh, unreal.Vector(*loc), unreal.Rotator(*rot))
    if actor and label:
        actor.set_actor_label(label)
    return actor

def build_level():
    level_path = "/Game/Maps/L_ArtSampleV2"
    if EAL.does_asset_exist(level_path):
        EAL.delete_asset(level_path)
    unreal.EditorLevelLibrary.new_level(level_path)
    # FBX baked in meters, X front / Y right / Z up -> UE cm, X front.
    # Modules already assembled around origin; operator pieces assembled too.
    for name in MESHES:
        if name.startswith("SM_POI"):
            spawn(f"/Game/Assets/ArtSampleV2/Meshes/{name}", (0, 0, 0), label=name)
    for name in MESHES:
        if name.startswith("SM_Op"):
            spawn(f"/Game/Assets/ArtSampleV2/Meshes/{name}", (150, -20, 8), label=name)
    sun = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(600, -400, 800),
        unreal.Rotator(-48, -38, 0))
    sun.set_actor_label("Sun")
    sky = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkyLight, unreal.Vector(0, 0, 400))
    sky.set_actor_label("Sky")
    unreal.EditorLevelLibrary.save_current_level()
    return level_path

def screenshot():
    """SceneCapture2D attempt; returns path or error string."""
    try:
        rt = TOOLS.create_asset("RT_ArtV2", "/Game/Assets/ArtSampleV2",
                                unreal.TextureRenderTarget2D,
                                unreal.TextureRenderTargetFactoryNew())
        rt.set_editor_property("size_x", 1600); rt.set_editor_property("size_y", 1000)
        rt.set_editor_property("render_target_format",
                               unreal.TextureRenderTargetFormat.RTF_RGBA8)
        rt.set_editor_property("clear_color", unreal.LinearColor(0.35, 0.42, 0.5, 1.0))
        cap = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.SceneCapture2D, unreal.Vector(620, -520, 300),
            unreal.Rotator(-14, 140, 0))
        comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source",
                                unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        comp.capture_scene()
        comp.capture_scene()
        out = os.path.join(PROJ, "reports", "art_sample", "qa_v2", "ue_scene.png")
        unreal.RenderingLibrary.export_render_target(
            unreal.EditorLevelLibrary.get_editor_world(), rt,
            os.path.dirname(out), os.path.basename(out))
        return out if os.path.exists(out) and os.path.getsize(out) > 10000 else \
            f"export small/missing: {out}"
    except Exception as e:
        return f"screenshot failed: {e}"

def main():
    result = {"materials": [], "meshes": {}}
    for suffix in list(SETS) + list(SINGLE) + list(PARAMS):
        make_material(suffix)
        result["materials"].append(suffix)
        unreal.log(f"[ARTV2] material M_ArtV2_{suffix}")
    for name in MESHES:
        result["meshes"][name] = import_mesh(name, collision=name.startswith("SM_POI"))
    result["level"] = build_level()
    result["screenshot"] = screenshot()
    out = os.path.join(PROJ, "reports", "art_sample", "ue_verify_v2.json")
    with open(out, "w") as f:
        json.dump(result, f, indent=1)
    unreal.log(f"[ARTV2] DONE verify={out} shot={result['screenshot']}")

main()