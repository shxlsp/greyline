# -*- coding: utf-8 -*-
"""美术样板 v1 UE 导入与验证（编辑器 Python / UnrealEditor-Cmd commandlet）。

- 导入 ArtGen/FBX/ArtSample/*.fbx -> /Game/Assets/ArtSample/{Operator,POI}
- 按材质槽名映射现有 MI（不新造母材质）
- POI 生成简单碰撞；校验 bounds(cm)/三角面/材质槽，写 reports/art_sample/ue_verify.json
- 搭建 /Game/Maps/L_ArtSample 对比场景（新套件装配 + POI 装配 + 旧黑曜石件并排）
运行（经 tools/invoke_ue.ps1）：
  UnrealEditor-Cmd.exe Greyline.uproject -run=pythonscript -script=tools/ue_import_art_sample.py
"""
import json
import os

import unreal

PROJ = unreal.Paths.project_dir()
FBX_DIR = os.path.join(PROJ, "ArtGen", "FBX", "ArtSample")
EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

# 材质槽 -> 现有 MI 资产（复用 M10 母材质体系）
MAT_MAP = {
    "MI_Art_Porcelain": "/Game/Materials/Master/MI_Trim_PorcelainClean",
    "MI_Art_Graphite": "/Game/Materials/Master/MI_Trim_DarkSteel",
    "MI_Art_Steel": "/Game/Materials/Master/MI_Obs_Steel",
    "MI_Art_Orange": "/Game/Materials/Master/MI_Trim_ApexOrange",
    "MI_Art_Hazard": "/Game/Materials/Master/MI_Trim_HazardYel",
    "MI_Art_Fabric": "/Game/Materials/Master/MI_Obs_Matte",
    "MI_Art_VisorCyan": "/Game/Materials/Master/MI_Emissive_BinCyan",
    "MI_Art_LampWarm": "/Game/Materials/Master/MI_Emissive_BinCyan",
}

OPERATOR = ["SM_Op_Greyline_Helmet", "SM_Op_Greyline_Chest", "SM_Op_Greyline_Pauldron",
            "SM_Op_Greyline_Forearm", "SM_Op_Greyline_Thigh", "SM_Op_Greyline_Shin"]
POI = ["SM_POI_Checkpoint_Wall4m", "SM_POI_Checkpoint_Canopy4m", "SM_POI_Checkpoint_Barrier",
       "SM_POI_SupplyCrate_L", "SM_POI_LightMast", "SM_POI_FloorPlate2m"]


def import_one(name, dst_dir, collision):
    fbx = os.path.join(FBX_DIR, name + ".fbx")
    if not os.path.exists(fbx):
        unreal.log_error(f"[ART_SAMPLE] missing FBX {fbx}")
        return None
    EAL.make_directory(dst_dir)
    opts = unreal.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = False
    opts.import_materials = False
    opts.import_as_skeletal = False
    sm = opts.static_mesh_import_data
    sm.combine_meshes = True
    sm.auto_generate_collision = collision
    sm.import_uniform_scale = 1.0
    task = unreal.AssetImportTask()
    task.filename = fbx
    task.destination_path = dst_dir
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = opts
    TOOLS.import_asset_tasks([task])
    mesh = EAL.load_asset(f"{dst_dir}/{name}")
    if not mesh:
        unreal.log_error(f"[ART_SAMPLE] import failed {name}")
        return None
    # 按槽名赋材质
    mats = mesh.get_editor_property("static_materials")
    assigned = []
    for i, slot in enumerate(mats):
        slot_name = str(slot.material_slot_name)
        mi_path = MAT_MAP.get(slot_name)
        if mi_path and EAL.does_asset_exist(mi_path):
            mesh.set_material(i, EAL.load_asset(mi_path))
            assigned.append(slot_name)
        else:
            unreal.log_warning(f"[ART_SAMPLE] {name} slot {slot_name} no MI map ({mi_path})")
    EAL.save_loaded_asset(mesh)
    bb = mesh.get_bounds()
    ext = bb.box_extent
    tris = -1
    for fn in ("get_num_triangles", "get_num_triangles_for_lod"):
        if hasattr(mesh, fn):
            try:
                tris = int(getattr(mesh, fn)(0))
                break
            except Exception:
                pass
    info = {"bounds_cm": [round(ext.x * 2, 1), round(ext.y * 2, 1), round(ext.z * 2, 1)],
            "tris_lod0": tris, "slots": [str(s.material_slot_name) for s in mats],
            "assigned": assigned}
    unreal.log(f"[ART_SAMPLE] {name} bounds_cm={info['bounds_cm']} tris={tris} slots={info['slots']}")
    return info


def spawn(mesh_path, loc, rot=(0, 0, 0), label=""):
    mesh = EAL.load_asset(mesh_path)
    if not mesh:
        unreal.log_warning(f"[ART_SAMPLE] spawn missing {mesh_path}")
        return None
    actor = unreal.EditorLevelLibrary.spawn_actor_from_object(mesh, unreal.Vector(*loc),
                                                               unreal.Rotator(*rot))
    if actor and label:
        actor.set_actor_label(label)
    return actor


def build_level():
    level_path = "/Game/Maps/L_ArtSample"
    if EAL.does_asset_exist(level_path):
        EAL.delete_asset(level_path)
    unreal.EditorLevelLibrary.new_level(level_path)
    # 地面与灯光
    floor = spawn("/Game/Assets/ArtSample/POI/SM_POI_FloorPlate2m", (0, 0, -10), label="FloorCenter")
    for x in (-200, 0, 200):
        for y in (-200, 0, 200):
            if x or y:
                spawn("/Game/Assets/ArtSample/POI/SM_POI_FloorPlate2m", (x, y, -10), label=f"Floor_{x}_{y}")
    sun = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 600),
                                                           unreal.Rotator(-50, -35, 0))
    sun.set_actor_label("Sun")
    sky = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 400))
    sky.set_actor_label("Sky")
    # POI 装配（墙在 +Y 后方，面向 -Y 观察者）
    spawn("/Game/Assets/ArtSample/POI/SM_POI_Checkpoint_Wall4m", (0, 160, 0), label="POI_Wall")
    spawn("/Game/Assets/ArtSample/POI/SM_POI_Checkpoint_Canopy4m", (0, 40, 0), label="POI_Canopy")
    spawn("/Game/Assets/ArtSample/POI/SM_POI_Checkpoint_Barrier", (-60, -150, 0), label="POI_Barrier")
    spawn("/Game/Assets/ArtSample/POI/SM_POI_SupplyCrate_L", (185, -90, 0), rot=(0, -14, 0), label="POI_Crate")
    spawn("/Game/Assets/ArtSample/POI/SM_POI_SupplyCrate_L", (180, -85, 92), rot=(0, 6, 0), label="POI_CrateTop")
    spawn("/Game/Assets/ArtSample/POI/SM_POI_LightMast", (-260, -60, 0), label="POI_Mast")
    # 新干员套件展示（左侧，站立装配近似 Socket 位）
    op = "/Game/Assets/ArtSample/Operator/"
    spawn(op + "SM_Op_Greyline_Helmet", (-320, -160, 163), label="Op_Helmet")
    spawn(op + "SM_Op_Greyline_Chest", (-320, -160, 124), label="Op_Chest")
    spawn(op + "SM_Op_Greyline_Pauldron", (-320, -187, 147), label="Op_PauldronL")
    spawn(op + "SM_Op_Greyline_Pauldron", (-320, -133, 147), rot=(0, 0, 180), label="Op_PauldronR")
    spawn(op + "SM_Op_Greyline_Forearm", (-320, -193, 98), label="Op_ForearmL")
    spawn(op + "SM_Op_Greyline_Thigh", (-320, -172, 70), label="Op_ThighL")
    spawn(op + "SM_Op_Greyline_Shin", (-320, -172, 32), label="Op_ShinL")
    # 旧黑曜石件并排对比（右侧）
    old = "/Game/Assets/Characters/Armor/"
    spawn(old + "SM_Armor_Obsidian_Helmet", (330, -160, 163), label="Old_Helmet")
    spawn(old + "SM_Armor_Obsidian_Chest", (330, -160, 124), label="Old_Chest")
    spawn(old + "SM_Armor_Obsidian_Pauldron", (330, -187, 147), label="Old_PauldronL")
    unreal.EditorLevelLibrary.save_current_level()
    unreal.log("[ART_SAMPLE] level L_ArtSample saved")


def main():
    result = {}
    for name in OPERATOR:
        result[name] = import_one(name, "/Game/Assets/ArtSample/Operator", collision=False)
    for name in POI:
        result[name] = import_one(name, "/Game/Assets/ArtSample/POI", collision=True)
    build_level()
    out_dir = os.path.join(PROJ, "reports", "art_sample")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "ue_verify.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    ok = all(v for v in result.values())
    unreal.log(f"[ART_SAMPLE] ALL DONE ok={ok} assets={len(result)}")


if __name__ == "__main__":
    main()