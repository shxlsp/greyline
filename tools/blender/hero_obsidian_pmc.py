# -*- coding: utf-8 -*-
"""WO-1052 样板英雄敌军「黑曜石 PMC」高工艺装甲部件（Socket 刚性零畸变套件，兼容 UE5 SKM_Manny_Simple 骨骼！）。
导出：
- SM_Armor_Obsidian_Helmet (挂 head Socket)
- SM_Armor_Obsidian_Chest  (挂 spine_03 Socket)
- SM_Armor_Obsidian_Pauldron (挂 upperarm_l / upperarm_r Socket)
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


def build_helmet(col):
    m_obs = apex_lib.make_pbr_mat("M_ObsMatte", (0.045, 0.052, 0.062, 1.0), metallic=0.65, roughness=0.42)
    m_steel = apex_lib.make_pbr_mat("M_ObsSteel", (0.14, 0.16, 0.20, 1.0), metallic=0.88, roughness=0.28)
    m_visor = apex_lib.make_pbr_mat("M_ObsVisorRed", (1.0, 0.12, 0.18, 1.0), metallic=0.1, roughness=0.15, emission=(1.0, 0.10, 0.16), emission_strength=6.0)
    parts = [
        apex_lib.add_box("ShellMain", (0.0, 0.0, 0.08), (0.24, 0.22, 0.20), mat=m_obs, bevel_w=0.045, bevel_seg=3, col=col),
        apex_lib.add_box("BrowPlate", (0.10, 0.0, 0.12), (0.09, 0.20, 0.08), mat=m_steel, rot_deg=(0, 16, 0), bevel_w=0.015, col=col),
        apex_lib.add_box("VisorSlit", (0.132, 0.0, 0.065), (0.02, 0.14, 0.032), mat=m_visor, bevel_w=0.004, col=col),
        apex_lib.add_box("EarL", (-0.01, -0.118, 0.05), (0.085, 0.036, 0.095), mat=m_steel, bevel_w=0.012, col=col),
        apex_lib.add_box("EarR", (-0.01, 0.118, 0.05), (0.085, 0.036, 0.095), mat=m_steel, bevel_w=0.012, col=col),
        apex_lib.add_box("Mandible", (0.085, 0.0, -0.01), (0.11, 0.17, 0.075), mat=m_obs, rot_deg=(0, -10, 0), bevel_w=0.016, col=col),
        apex_lib.add_box("CommsAnt", (-0.08, -0.11, 0.22), (0.014, 0.014, 0.19), mat=m_steel, rot_deg=(0, -12, 0), bevel_w=0.003, col=col),
    ]
    res = apex_lib.join_objects(parts, "SM_Armor_Obsidian_Helmet")
    apex_lib.smart_uv_box(res)
    return res


def build_chest(col):
    m_obs = apex_lib.make_pbr_mat("M_ObsMatte", (0.045, 0.052, 0.062, 1.0), metallic=0.65, roughness=0.42)
    m_teal = apex_lib.make_pbr_mat("M_ObsTeal", (0.12, 0.72, 0.80, 1.0), metallic=0.25, roughness=0.35)
    m_steel = apex_lib.make_pbr_mat("M_ObsSteel", (0.14, 0.16, 0.20, 1.0), metallic=0.88, roughness=0.28)
    parts = [
        apex_lib.add_box("FrontPlate", (0.135, 0.0, 0.04), (0.075, 0.30, 0.34), mat=m_obs, bevel_w=0.018, col=col),
        apex_lib.add_box("UpperChest", (0.155, 0.0, 0.14), (0.055, 0.26, 0.13), mat=m_steel, rot_deg=(0, -14, 0), bevel_w=0.012, col=col),
        apex_lib.add_box("BackPack", (-0.17, 0.0, 0.06), (0.14, 0.28, 0.34), mat=m_obs, bevel_w=0.022, col=col),
        apex_lib.add_box("AccentStripe", (0.178, 0.0, 0.11), (0.015, 0.18, 0.025), mat=m_teal, bevel_w=0.003, col=col),
        apex_lib.add_box("MagPouchL", (0.178, -0.078, -0.05), (0.042, 0.062, 0.13), mat=m_steel, bevel_w=0.008, col=col),
        apex_lib.add_box("MagPouchC", (0.182, 0.0, -0.05), (0.042, 0.062, 0.13), mat=m_steel, bevel_w=0.008, col=col),
        apex_lib.add_box("MagPouchR", (0.178, 0.078, -0.05), (0.042, 0.062, 0.13), mat=m_steel, bevel_w=0.008, col=col),
    ]
    res = apex_lib.join_objects(parts, "SM_Armor_Obsidian_Chest")
    apex_lib.smart_uv_box(res)
    return res


def build_pauldron(col):
    m_obs = apex_lib.make_pbr_mat("M_ObsMatte", (0.045, 0.052, 0.062, 1.0), metallic=0.65, roughness=0.42)
    m_teal = apex_lib.make_pbr_mat("M_ObsTeal", (0.12, 0.72, 0.80, 1.0), metallic=0.25, roughness=0.35)
    parts = [
        apex_lib.add_box("ShieldMain", (0.0, 0.0, 0.0), (0.17, 0.11, 0.15), mat=m_obs, rot_deg=(12, 0, 0), bevel_w=0.022, col=col),
        apex_lib.add_box("Trim", (0.0, 0.058, 0.03), (0.14, 0.015, 0.025), mat=m_teal, rot_deg=(12, 0, 0), bevel_w=0.004, col=col),
    ]
    res = apex_lib.join_objects(parts, "SM_Armor_Obsidian_Pauldron")
    apex_lib.smart_uv_box(res)
    return res


def main():
    for name, fn in (("SM_Armor_Obsidian_Helmet", build_helmet),
                     ("SM_Armor_Obsidian_Chest", build_chest),
                     ("SM_Armor_Obsidian_Pauldron", build_pauldron)):
        apex_lib.reset_scene()
        c = apex_lib.get_or_create_collection(name)
        fn(c)
        apex_lib.export_fbx_ue(os.path.join(FBX_DIR, f"{name}.fbx"), list(c.objects))
    apex_lib.reset_scene()
    cp = apex_lib.get_or_create_collection("Preview")
    h = build_helmet(cp); h.location = (0.0, 0.0, 0.56)
    ch = build_chest(cp); ch.location = (0.0, 0.0, 0.18)
    pl = build_pauldron(cp); pl.location = (0.0, -0.26, 0.30)
    pr = build_pauldron(cp); pr.location = (0.0, 0.26, 0.30); pr.scale = (1, -1, 1)
    qa_turntable.render_qa_sheet(os.path.join(QA_DIR, "hero_obsidian_armor.png"), res_x=1024, res_y=720)


if __name__ == "__main__":
    main()
