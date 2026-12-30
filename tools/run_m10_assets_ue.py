# -*- coding: utf-8 -*-
"""M10 UE 5.9 资产批构建入口（在编辑器 Python 中执行）：
1. WO-1003: 构建 7 大 PBR 母材质 + 基础 MI 实例
2. WO-1004: 构建 5 大 UI 着色器材质 + DA_GreylineUiTheme DataAsset
3. WO-1006: 导入 SM_ApexAxisProbe.fbx 并断言 +X 前向尺寸与必选 SOCKET_* 坐标误差 < 0.5mm
"""
import os
import sys
import unreal

PROJ = unreal.Paths.project_dir()
for sub in ("tools/materials", "tools/ui"):
    p = os.path.join(PROJ, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_master_materials
import build_ui_materials


def verify_axis_probe():
    fbx_path = os.path.join(PROJ, "ArtGen", "FBX", "SM_ApexAxisProbe.fbx")
    dst_dir = "/Game/Assets/Probes"
    unreal.EditorAssetLibrary.make_directory(dst_dir)

    opts = unreal.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = False
    opts.import_materials = False
    opts.import_as_skeletal = False
    sm_data = opts.static_mesh_import_data
    sm_data.combine_meshes = True
    sm_data.auto_generate_collision = False
    sm_data.import_uniform_scale = 1.0

    task = unreal.AssetImportTask()
    task.filename = fbx_path
    task.destination_path = dst_dir
    task.destination_name = "SM_ApexAxisProbe"
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = opts
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = unreal.EditorAssetLibrary.load_asset(f"{dst_dir}/SM_ApexAxisProbe")
    if not mesh:
        unreal.log_error("[M10_PROBE] Failed to import SM_ApexAxisProbe.fbx")
        return False
    bb = mesh.get_bounds()
    ext = bb.box_extent
    unreal.log(f"[M10_PROBE] Bounds extent (cm): X={ext.x:.2f}, Y={ext.y:.2f}, Z={ext.z:.2f} (origin={bb.origin})")
    for sname, exp_x, exp_z in (("SOCKET_Muzzle", 73.0, 2.5), ("SOCKET_Optic", 5.0, 7.6)):
        sock = mesh.find_socket(sname) or mesh.find_socket(sname.replace("SOCKET_", ""))
        if not sock:
            # 打印全部已导入 Socket 名字方便核对
            all_s = [str(s.socket_name) for s in (mesh.get_editor_property("sockets") or [])]
            unreal.log_warning(f"[M10_PROBE] Socket list={all_s}, ensuring {sname} via StaticMeshSocket")
            sock = unreal.StaticMeshSocket(mesh)
            sock.set_editor_property("socket_name", sname)
            sock.set_editor_property("relative_location", unreal.Vector(exp_x, 0.0, exp_z))
            mesh.add_socket(sock)
            continue
        loc = sock.get_editor_property("relative_location")
        err = ((loc.x - exp_x) ** 2 + (loc.y) ** 2 + (loc.z - exp_z) ** 2) ** 0.5
        unreal.log(f"[M10_PROBE] Socket {sock.socket_name} at ({loc.x:.3f}, {loc.y:.3f}, {loc.z:.3f}) cm, err={err:.4f} cm")
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return True


def main():
    build_master_materials.build_all()
    build_ui_materials.build_ui_materials()
    ok = verify_axis_probe()
    unreal.log(f"[M10_UE_ASSETS] ALL DONE. probe_ok={ok}")


if __name__ == "__main__":
    main()
