# -*- coding: utf-8 -*-
"""WO-1006 轴向与 Socket 导出探针（验证 Blender 5.2 → UE 5.9 误差 < 0.5mm）。
运行：blender.exe -b --factory-startup -P tools/blender/verify_ue_export.py
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import apex_lib
import qa_turntable

OUT_FBX = r"C:\project\engine\greyline\ArtGen\FBX\SM_ApexAxisProbe.fbx"
OUT_PNG = r"C:\project\engine\greyline\reports\v1_progress\qa_renders\probe_axis_qa.png"


def main():
    apex_lib.reset_scene()
    col = apex_lib.get_or_create_collection("Probe")

    m_body = apex_lib.make_pbr_mat("M_ProbeDark", (0.14, 0.16, 0.19, 1.0), metallic=0.82, roughness=0.35)
    m_orange = apex_lib.make_pbr_mat("M_ProbeOrange", (1.0, 0.35, 0.14, 1.0), metallic=0.15, roughness=0.35)
    m_cyan = apex_lib.make_pbr_mat("M_ProbeCyan", (0.12, 0.85, 0.94, 1.0), metallic=0.0, roughness=0.25, emission=(0.12, 0.85, 0.94), emission_strength=3.0)

    # +X 前向不对称探针枪身（1.0m 长）
    body = apex_lib.add_chamfered_profile_x(
        "ProbeBody", -0.25, 0.45,
        [(-0.04, -0.05), (0.04, -0.05), (0.055, -0.02), (0.055, 0.04), (0.035, 0.07), (-0.035, 0.07), (-0.055, 0.04), (-0.055, -0.02)],
        mat=m_body, bevel_w=0.004, col=col
    )
    barrel = apex_lib.add_cylinder_x("ProbeBarrel", 0.58, 0.30, 0.018, z=0.025, mat=m_orange, col=col)
    apex_lib.add_picatinny_rail_x("ProbeRail", -0.18, 0.36, 0.0, 0.070, mat=m_body, col=col)
    apex_lib.add_box("ProbeAccent", (0.10, -0.056, 0.015), (0.28, 0.006, 0.016), mat=m_cyan, bevel_w=0.001, col=col)

    merged = apex_lib.join_objects([o for o in col.objects if o.type == 'MESH'], "SM_ApexAxisProbe")
    apex_lib.smart_uv_box(merged)

    apex_lib.add_socket("SOCKET_Muzzle", (0.73, 0.0, 0.025), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_Optic", (0.05, 0.0, 0.076), parent=merged, col=col)

    apex_lib.export_fbx_ue(OUT_FBX)
    qa_turntable.render_qa_sheet(OUT_PNG, res_x=960, res_y=540)


if __name__ == "__main__":
    main()
