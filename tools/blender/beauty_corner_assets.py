# -*- coding: utf-8 -*-
"""WO-1053 黄金样板间（40m×40m 核控塔街角）高工艺硬表面建筑与道具套件。
全部导出 FBX 到 ArtGen/FBX/BeautyCorner/，输出 QA 预览图到 reports/v1_progress/qa_renders/。
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import apex_lib
import qa_turntable

FBX_DIR = r"C:\project\engine\greyline\ArtGen\FBX\BeautyCorner"
QA_DIR = r"C:\project\engine\greyline\reports\v1_progress\qa_renders"
os.makedirs(FBX_DIR, exist_ok=True)
os.makedirs(QA_DIR, exist_ok=True)


def set_trim_uv(obj, u_scale=1.0, v_band=(0.02, 0.28)):
    """将对象 UV 映射到 T_ApexTrim 的指定功能带（避开纯平单调色）。"""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    v0, v1 = v_band
    for poly in mesh.polygons:
        n = poly.normal
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if abs(n.y) > 0.5:
                u = v.x * 0.25 * u_scale
                vv = v0 + (max(0.0, min(1.0, (v.z + 2.25) / 4.5))) * (v1 - v0)
            elif abs(n.x) > 0.5:
                u = v.y * 0.25 * u_scale
                vv = v0 + (max(0.0, min(1.0, (v.z + 2.25) / 4.5))) * (v1 - v0)
            else:
                u = v.x * 0.25 * u_scale
                vv = v0 + (v.y * 0.25 % 1.0) * (v1 - v0)
            uv_layer[li].uv = (u, vv)


def build_wall_4m(col):
    m_panel = apex_lib.make_pbr_mat("M_Porcelain", (0.76, 0.80, 0.84, 1.0), metallic=0.10, roughness=0.44)
    m_steel = apex_lib.make_pbr_mat("M_DarkSteel", (0.12, 0.14, 0.17, 1.0), metallic=0.82, roughness=0.38)
    m_yel = apex_lib.make_pbr_mat("M_HazardYel", (0.91, 0.69, 0.16, 1.0), metallic=0.18, roughness=0.45)

    # 4m宽 x 0.45m厚 x 4.5m高（中心原点在底面中心 z=2.25）
    parts = [
        apex_lib.add_box("WallCore", (0, 0, 2.25), (4.0, 0.36, 4.5), mat=m_panel, bevel_w=0.015, col=col),
        apex_lib.add_box("BasePlinth", (0, 0, 0.32), (4.02, 0.50, 0.64), mat=m_steel, bevel_w=0.025, col=col),
        apex_lib.add_box("TopCornice", (0, 0.04, 4.30), (4.02, 0.56, 0.42), mat=m_steel, bevel_w=0.030, col=col),
        apex_lib.add_box("AccentBand", (0, -0.20, 0.72), (3.85, 0.06, 0.12), mat=m_yel, bevel_w=0.008, col=col),
        apex_lib.add_box("RibL", (-1.82, -0.21, 2.25), (0.30, 0.14, 4.46), mat=m_steel, bevel_w=0.02, col=col),
        apex_lib.add_box("RibR", (1.82, -0.21, 2.25), (0.30, 0.14, 4.46), mat=m_steel, bevel_w=0.02, col=col),
        apex_lib.add_box("MidLouver", (0, -0.20, 2.75), (2.4, 0.08, 0.75), mat=m_steel, bevel_w=0.012, col=col),
    ]
    for i in range(6):
        parts.append(apex_lib.add_box(f"Slat_{i}", (0, -0.24, 2.46 + i * 0.11), (2.25, 0.06, 0.045), mat=m_panel, rot_deg=(24, 0, 0), bevel_w=0.005, col=col))
    res = apex_lib.join_objects(parts, "SM_Kit_Wall_Trim4m")
    set_trim_uv(res, u_scale=1.0, v_band=(0.02, 0.98))
    return res


def build_column_h(col):
    m_steel = apex_lib.make_pbr_mat("M_DarkSteel", (0.12, 0.14, 0.17, 1.0), metallic=0.84, roughness=0.36)
    m_orange = apex_lib.make_pbr_mat("M_ApexOrange", (1.0, 0.35, 0.14, 1.0), metallic=0.15, roughness=0.38)
    parts = [
        apex_lib.add_box("BaseFlange", (0, 0, 0.14), (0.76, 0.76, 0.28), mat=m_steel, bevel_w=0.025, col=col),
        apex_lib.add_box("Web", (0, 0, 2.4), (0.50, 0.18, 4.5), mat=m_steel, bevel_w=0.018, col=col),
        apex_lib.add_box("FlangeF", (0, -0.22, 2.4), (0.54, 0.14, 4.5), mat=m_steel, bevel_w=0.02, col=col),
        apex_lib.add_box("FlangeB", (0, 0.22, 2.4), (0.54, 0.14, 4.5), mat=m_steel, bevel_w=0.02, col=col),
        apex_lib.add_box("Stripe", (0, -0.295, 1.45), (0.50, 0.03, 0.32), mat=m_orange, bevel_w=0.005, col=col),
        apex_lib.add_box("Cap", (0, 0, 4.62), (0.72, 0.72, 0.22), mat=m_steel, bevel_w=0.025, col=col),
    ]
    res = apex_lib.join_objects(parts, "SM_Kit_Column_H")
    set_trim_uv(res, u_scale=1.0, v_band=(0.31, 0.45))
    return res


def build_barrier_apex(col):
    m_conc = apex_lib.make_pbr_mat("M_ConcCool", (0.34, 0.37, 0.41, 1.0), metallic=0.05, roughness=0.80)
    m_steel = apex_lib.make_pbr_mat("M_DarkSteel", (0.14, 0.16, 0.19, 1.0), metallic=0.80, roughness=0.38)
    m_yel = apex_lib.make_pbr_mat("M_HazardYel", (0.91, 0.69, 0.16, 1.0), metallic=0.2, roughness=0.44)
    # 2.6m 长 × 1.12m 高 45° 斜切防撞蹲姿掩体
    prof = [(-0.42, 0.0), (0.42, 0.0), (0.42, 0.26), (0.24, 0.96), (0.14, 1.12), (-0.14, 1.12), (-0.24, 0.96), (-0.42, 0.26)]
    parts = [
        apex_lib.add_chamfered_profile_x("BarrierBody", -1.30, 1.30, prof, mat=m_conc, bevel_w=0.02, col=col),
        apex_lib.add_box("GuardL", (-1.15, 0, 0.56), (0.16, 0.62, 1.08), mat=m_steel, bevel_w=0.015, col=col),
        apex_lib.add_box("GuardR", (1.15, 0, 0.56), (0.16, 0.62, 1.08), mat=m_steel, bevel_w=0.015, col=col),
        apex_lib.add_box("VaultStrip", (0, 0, 1.13), (2.40, 0.22, 0.04), mat=m_yel, bevel_w=0.008, col=col),
    ]
    res = apex_lib.join_objects(parts, "SM_Kit_Barrier_Apex")
    apex_lib.smart_uv_box(res)
    return res


def build_supply_bin(col):
    m_white = apex_lib.make_pbr_mat("M_BinWhite", (0.82, 0.85, 0.88, 1.0), metallic=0.14, roughness=0.38)
    m_dark = apex_lib.make_pbr_mat("M_BinDark", (0.11, 0.13, 0.16, 1.0), metallic=0.78, roughness=0.40)
    m_orange = apex_lib.make_pbr_mat("M_ApexOrange", (1.0, 0.35, 0.14, 1.0), metallic=0.16, roughness=0.34)
    m_cyan = apex_lib.make_pbr_mat("M_BinCyan", (0.12, 0.85, 0.94, 1.0), metallic=0.0, roughness=0.2, emission=(0.12, 0.85, 0.94), emission_strength=3.5)
    parts = [
        apex_lib.add_box("BinBase", (0, 0, 0.24), (2.15, 0.92, 0.48), mat=m_dark, bevel_w=0.035, col=col),
        apex_lib.add_box("BinBody", (0, 0, 0.62), (2.06, 0.86, 0.38), mat=m_white, bevel_w=0.045, col=col),
        apex_lib.add_box("BinLid", (0, 0.04, 0.94), (2.02, 0.78, 0.30), mat=m_white, bevel_w=0.065, col=col),
        apex_lib.add_box("BinBandL", (-0.72, -0.435, 0.62), (0.28, 0.03, 0.30), mat=m_orange, bevel_w=0.008, col=col),
        apex_lib.add_box("BinBandR", (0.72, -0.435, 0.62), (0.28, 0.03, 0.30), mat=m_orange, bevel_w=0.008, col=col),
        apex_lib.add_box("BinLatch", (0, -0.445, 0.76), (0.34, 0.05, 0.08), mat=m_cyan, bevel_w=0.005, col=col),
        apex_lib.add_box("BinHandleL", (-1.06, 0, 0.56), (0.10, 0.52, 0.14), mat=m_dark, bevel_w=0.015, col=col),
        apex_lib.add_box("BinHandleR", (1.06, 0, 0.56), (0.10, 0.52, 0.14), mat=m_dark, bevel_w=0.015, col=col),
    ]
    res = apex_lib.join_objects(parts, "SM_ApexSupplyBin")
    apex_lib.smart_uv_box(res)
    return res


def build_zip_anchor(col):
    m_yel = apex_lib.make_pbr_mat("M_HazardYel", (0.91, 0.69, 0.16, 1.0), metallic=0.25, roughness=0.40)
    m_dark = apex_lib.make_pbr_mat("M_DarkSteel", (0.12, 0.14, 0.17, 1.0), metallic=0.84, roughness=0.34)
    parts = [
        apex_lib.add_box("ZipBase", (0, 0, 0.14), (0.58, 0.58, 0.28), mat=m_dark, bevel_w=0.025, col=col),
        apex_lib.add_cylinder_x("ZipPoleDummy", 0, 0.01, 0.01, col=col),
    ]
    bpy.data.objects.remove(parts.pop(), do_unlink=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.09, depth=3.4, location=(0, 0, 1.85))
    pole = bpy.context.active_object
    pole.name = "ZipPole"
    pole.data.materials.append(m_yel)
    apex_lib.link_to_col(pole, col)
    parts.append(pole)
    parts.append(apex_lib.add_box("ZipHead", (0, 0, 3.55), (0.34, 0.34, 0.24), mat=m_dark, bevel_w=0.02, col=col))
    parts.append(apex_lib.add_box("ZipArm", (0.28, 0, 3.55), (0.42, 0.12, 0.10), mat=m_yel, bevel_w=0.012, col=col))
    res = apex_lib.join_objects(parts, "SM_ZipAnchor")
    apex_lib.smart_uv_box(res)
    return res


def main():
    builders = [
        ("SM_Kit_Wall_Trim4m", build_wall_4m),
        ("SM_Kit_Column_H", build_column_h),
        ("SM_Kit_Barrier_Apex", build_barrier_apex),
        ("SM_ApexSupplyBin", build_supply_bin),
        ("SM_ZipAnchor", build_zip_anchor),
    ]
    for name, fn in builders:
        apex_lib.reset_scene()
        c = apex_lib.get_or_create_collection(name)
        fn(c)
        apex_lib.export_fbx_ue(os.path.join(FBX_DIR, f"{name}.fbx"), list(c.objects))
    # 渲染 Apex 补给箱与掩体组合预览
    apex_lib.reset_scene()
    cs = apex_lib.get_or_create_collection("Preview")
    b1 = build_supply_bin(cs)
    b1.location = (-1.5, 0.0, 0.0)
    b2 = build_barrier_apex(cs)
    b2.location = (1.6, 0.0, 0.0)
    qa_turntable.render_qa_sheet(os.path.join(QA_DIR, "beauty_props_preview.png"), res_x=1280, res_y=720)


if __name__ == "__main__":
    main()
