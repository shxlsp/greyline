# -*- coding: utf-8 -*-
"""WO-1051 样板 S 级英雄枪：W_M4A1（含独立视差红点瞄具 AT_OPT_RED + 战术消音抑制器 AT_MUZ_SUPP）
设计标准：对标《Apex 英雄》R-301 / Flatline 高工艺工业科幻硬表面。
- 全枪带 Bevel 倒角 + WeightedNormal + 散热槽 Boolean 镂空 + 完整皮卡汀尼导轨阵列
- 双色工业涂装：深枪钢机匣（#232830 M=0.84 R=0.32）+ 哑光沙色/橄榄护木与握把（#6B5A42 M=0.14 R=0.58）+ 克制燃橙小徽标（#FF5A24）
- 导出 7 个标准 UE SOCKET_*：Muzzle/Optic/Grip/Mag/Stock/ShellEject/LeftHandIK
运行：blender.exe -b --factory-startup -P tools/blender/hero_m4a1_and_optics.py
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

FBX_DIR = r"C:\project\engine\greyline\ArtGen\FBX"
QA_DIR = r"C:\project\engine\greyline\reports\v1_progress\qa_renders"
os.makedirs(FBX_DIR, exist_ok=True)
os.makedirs(QA_DIR, exist_ok=True)


def build_m4a1(col):
    m_steel = apex_lib.make_pbr_mat("M_Gunmetal", (0.09, 0.105, 0.125, 1.0), metallic=0.86, roughness=0.30)
    m_anod = apex_lib.make_pbr_mat("M_AnodizedDark", (0.055, 0.062, 0.072, 1.0), metallic=0.78, roughness=0.38)
    m_fde = apex_lib.make_pbr_mat("M_TacFDE", (0.36, 0.29, 0.20, 1.0), metallic=0.12, roughness=0.58)
    m_poly = apex_lib.make_pbr_mat("M_GripPolymer", (0.045, 0.048, 0.052, 1.0), metallic=0.05, roughness=0.68)
    m_orange = apex_lib.make_pbr_mat("M_ApexOrange", (1.0, 0.35, 0.14, 1.0), metallic=0.18, roughness=0.34)
    m_bolt = apex_lib.make_pbr_mat("M_ChromeBolt", (0.58, 0.62, 0.66, 1.0), metallic=0.95, roughness=0.22)

    parts = []
    # 上机匣（斜切战术几何轮廓，沿 +X 从 -0.11 至 +0.11）
    upper_yz = [(-0.017, -0.004), (0.017, -0.004), (0.020, 0.008), (0.019, 0.032),
                (0.013, 0.042), (-0.013, 0.042), (-0.019, 0.032), (-0.020, 0.008)]
    parts.append(apex_lib.add_chamfered_profile_x("UpperReceiver", -0.11, 0.11, upper_yz, mat=m_steel, bevel_w=0.0018, col=col))

    # 机匣顶部全长皮卡汀尼导轨（Z=0.042）
    parts.extend(apex_lib.add_picatinny_rail_x("TopRail_Upper", -0.105, 0.108, 0.0, 0.042, width=0.021, height=0.006, pitch=0.010, mat=m_anod, col=col))

    # 下机匣 + 弹匣井裙边
    lower_yz = [(-0.016, -0.036), (0.016, -0.036), (0.019, -0.018), (0.018, -0.002),
                (-0.018, -0.002), (-0.019, -0.018)]
    parts.append(apex_lib.add_chamfered_profile_x("LowerReceiver", -0.105, 0.088, lower_yz, mat=m_anod, bevel_w=0.0016, col=col))
    parts.append(apex_lib.add_box("MagwellFlare", (0.045, 0.0, -0.048), (0.072, 0.038, 0.038), mat=m_anod, bevel_w=0.0025, col=col))
    # 抛壳窗与银色枪机片（右侧 -Y/+Y：UE 右手为 +Y）
    parts.append(apex_lib.add_box("EjectionPort", (0.018, 0.0195, 0.022), (0.068, 0.004, 0.018), mat=m_bolt, bevel_w=0.0006, col=col))
    parts.append(apex_lib.add_box("ShellDeflector", (-0.026, 0.023, 0.020), (0.018, 0.012, 0.020), mat=m_steel, rot_deg=(0, 0, 22), bevel_w=0.0015, col=col))
    # 机匣侧面小面积 Apex 燃橙识别徽标条
    parts.append(apex_lib.add_box("BrandStripeL", (-0.045, -0.0202, 0.014), (0.036, 0.002, 0.0055), mat=m_orange, bevel_w=0.0004, col=col))
    parts.append(apex_lib.add_box("BrandStripeR", (-0.045, 0.0202, 0.014), (0.036, 0.002, 0.0055), mat=m_orange, bevel_w=0.0004, col=col))

    # M-LOK 八角形镂空战术护木（FDE 双色质感，+0.11 至 +0.34）
    hg_yz = [(-0.014, -0.016), (0.014, -0.016), (0.022, -0.004), (0.022, 0.028),
             (0.014, 0.040), (-0.014, 0.040), (-0.022, 0.028), (-0.022, -0.004)]
    hg = apex_lib.add_chamfered_profile_x("Handguard", 0.11, 0.34, hg_yz, mat=m_fde, bevel_w=0.0022, col=col)
    # 侧面散热孔切槽（Boolean）
    for i in range(4):
        cx = 0.155 + i * 0.044
        cutter = apex_lib.add_box(f"SlotCut_{i}", (cx, 0.0, 0.012), (0.026, 0.080, 0.013), bevel_w=0.0, col=col)
        apex_lib.add_bool_cut(hg, cutter, apply_now=True)
    parts.append(hg)
    parts.append(apex_lib.add_box("BarrelNut", (0.112, 0.0, 0.014), (0.032, 0.046, 0.046), mat=m_steel, bevel_w=0.002, col=col))
    parts.extend(apex_lib.add_picatinny_rail_x("TopRail_HG", 0.115, 0.335, 0.0, 0.040, width=0.021, height=0.006, pitch=0.010, mat=m_anod, col=col))
    parts.extend(apex_lib.add_picatinny_rail_x("BotRail_HG", 0.175, 0.305, 0.0, -0.022, width=0.019, height=0.005, pitch=0.012, mat=m_anod, col=col))

    # 重型浮置枪管 + 导气箍 + 三叉消焰头
    parts.append(apex_lib.add_cylinder_x("Barrel", 0.345, 0.28, 0.0105, y=0.0, z=0.015, segs=24, mat=m_steel, col=col))
    parts.append(apex_lib.add_box("GasBlock", (0.315, 0.0, 0.024), (0.028, 0.022, 0.028), mat=m_anod, bevel_w=0.0015, col=col))
    parts.append(apex_lib.add_cylinder_x("FlashHider", 0.495, 0.048, 0.014, y=0.0, z=0.015, segs=20, mat=m_anod, col=col))

    # 30 发弧形双色战术弹匣（精确连续放样曲面弧形弹匣，杜绝两节拼错方向！）
    mag_pts = [
        (0.015, -0.042, 0.068, -0.042),
        (0.019, -0.095, 0.072, -0.095),
        (0.030, -0.148, 0.082, -0.144),
        (0.048, -0.194, 0.098, -0.186),
    ]
    bm_mag = bpy.data.meshes.new("CurvedMagMesh")
    import bmesh as _bm
    bm = _bm.new()
    rings = []
    for (x0, z0, x1, z1) in mag_pts:
        hw = 0.0125
        rings.append([
            bm.verts.new((x0, -hw, z0)), bm.verts.new((x1, -hw, z1)),
            bm.verts.new((x1, hw, z1)), bm.verts.new((x0, hw, z0)),
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            j2 = (j + 1) % 4
            bm.faces.new((r0[j], r0[j2], r1[j2], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(bm_mag)
    bm.free()
    mag_obj = bpy.data.objects.new("CurvedMag", bm_mag)
    bpy.context.scene.collection.objects.link(mag_obj)
    mag_obj.data.materials.append(m_poly)
    apex_lib.apply_bevel_and_weighted_normals(mag_obj, width=0.0020, segments=2)
    apex_lib.link_to_col(mag_obj, col)
    parts.append(mag_obj)
    # 弹匣底座保护盖（贴合底部倾斜方向）
    parts.append(apex_lib.add_box("MagBaseplate", (0.074, 0.0, -0.194), (0.062, 0.029, 0.016), mat=m_fde, rot_deg=(0, -18, 0), bevel_w=0.0018, col=col))
    # 弹匣侧面防滑加强肋条
    for rz, rx in ((-0.080, 0.045), (-0.118, 0.052), (-0.155, 0.062)):
        parts.append(apex_lib.add_box(f"MagRib_{rz:.2f}", (rx, 0.0, rz), (0.054, 0.0285, 0.006), mat=m_anod, rot_deg=(0, -14, 0), bevel_w=0.0008, col=col))

    # 扳机护圈 + 扳机 + 人体工学握把（正确向后下方倾斜 rot_y=+22°）
    parts.append(apex_lib.add_box("TriggerGuard", (-0.012, 0.0, -0.056), (0.068, 0.014, 0.007), mat=m_anod, bevel_w=0.0012, col=col))
    parts.append(apex_lib.add_box("TriggerGuardFront", (0.018, 0.0, -0.046), (0.008, 0.014, 0.022), mat=m_anod, bevel_w=0.001, col=col))
    parts.append(apex_lib.add_box("Trigger", (-0.018, 0.0, -0.041), (0.008, 0.006, 0.022), mat=m_bolt, rot_deg=(0, 14, 0), bevel_w=0.0008, col=col))
    parts.append(apex_lib.add_box("PistolGrip", (-0.072, 0.0, -0.088), (0.042, 0.030, 0.116), mat=m_poly, rot_deg=(0, 22, 0), bevel_w=0.0040, col=col))
    parts.append(apex_lib.add_box("PistolGripInlay", (-0.075, 0.0, -0.092), (0.028, 0.0315, 0.078), mat=m_fde, rot_deg=(0, 22, 0), bevel_w=0.0015, col=col))
    parts.append(apex_lib.add_box("PistolGripCap", (-0.092, 0.0, -0.142), (0.046, 0.032, 0.012), mat=m_anod, rot_deg=(0, 22, 0), bevel_w=0.0015, col=col))

    # 缓冲管 + 模块化伸缩枪托（FDE 贴腮面 + 正确连接的三角形下斜撑 + 黑色橡胶底垫）
    parts.append(apex_lib.add_cylinder_x("BufferTube", -0.215, 0.21, 0.016, y=0.0, z=0.014, segs=24, mat=m_steel, col=col))
    parts.append(apex_lib.add_box("StockBody", (-0.285, 0.0, 0.012), (0.128, 0.036, 0.056), mat=m_fde, bevel_w=0.0035, col=col))
    parts.append(apex_lib.add_box("StockStrut", (-0.278, 0.0, -0.036), (0.132, 0.024, 0.022), mat=m_anod, rot_deg=(0, -24, 0), bevel_w=0.0022, col=col))
    parts.append(apex_lib.add_box("StockButtpad", (-0.352, 0.0, -0.014), (0.020, 0.040, 0.126), mat=m_poly, bevel_w=0.003, col=col))
    parts.append(apex_lib.add_box("ChargingHandle", (-0.095, 0.0, 0.034), (0.026, 0.048, 0.010), mat=m_steel, bevel_w=0.001, col=col))

    merged = apex_lib.join_objects(parts, "SM_W_M4A1")
    apex_lib.smart_uv_box(merged)

    # 7 个必选标准 UE Socket
    apex_lib.add_socket("SOCKET_Muzzle", (0.520, 0.0, 0.015), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_Optic", (0.020, 0.0, 0.049), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_Grip", (0.240, 0.0, -0.024), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_Mag", (0.048, 0.0, -0.055), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_Stock", (-0.112, 0.0, 0.014), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_ShellEject", (0.020, 0.028, 0.022), parent=merged, col=col)
    apex_lib.add_socket("SOCKET_LeftHandIK", (0.235, -0.018, -0.010), parent=merged, col=col)
    return merged


def build_optic_red_dot(col):
    m_body = apex_lib.make_pbr_mat("M_OpticDark", (0.06, 0.068, 0.078, 1.0), metallic=0.80, roughness=0.34)
    m_lens = apex_lib.make_pbr_mat("M_OpticLensRed", (0.95, 0.14, 0.10, 0.35), metallic=0.1, roughness=0.05, emission=(1.0, 0.12, 0.08), emission_strength=8.0)

    parts = [
        apex_lib.add_box("RiserBase", (0.0, 0.0, 0.011), (0.052, 0.028, 0.022), mat=m_body, bevel_w=0.0018, col=col),
        apex_lib.add_box("HoodBot", (0.0, 0.0, 0.024), (0.058, 0.036, 0.006), mat=m_body, bevel_w=0.001, col=col),
        apex_lib.add_box("HoodTop", (0.0, 0.0, 0.056), (0.056, 0.034, 0.006), mat=m_body, bevel_w=0.0015, col=col),
        apex_lib.add_box("HoodL", (0.0, -0.017, 0.040), (0.054, 0.0055, 0.030), mat=m_body, bevel_w=0.001, col=col),
        apex_lib.add_box("HoodR", (0.0, 0.017, 0.040), (0.054, 0.0055, 0.030), mat=m_body, bevel_w=0.001, col=col),
        apex_lib.add_cylinder_x("KnobR", 0.0, 0.012, 0.006, y=0.022, z=0.040, segs=16, mat=m_body, col=col),
        apex_lib.add_box("LensPlane", (0.004, 0.0, 0.040), (0.002, 0.028, 0.026), mat=m_lens, bevel_w=0.0, col=col),
    ]
    merged = apex_lib.join_objects(parts, "SM_AT_OPT_RED")
    apex_lib.smart_uv_box(merged)
    return merged


def build_suppressor(col):
    m_dark = apex_lib.make_pbr_mat("M_SuppBody", (0.065, 0.072, 0.082, 1.0), metallic=0.84, roughness=0.36)
    m_ring = apex_lib.make_pbr_mat("M_SuppRing", (0.14, 0.15, 0.17, 1.0), metallic=0.90, roughness=0.28)
    parts = [
        apex_lib.add_cylinder_x("SuppMount", 0.012, 0.024, 0.0185, segs=24, mat=m_ring, col=col),
        apex_lib.add_cylinder_x("SuppCollar", 0.032, 0.016, 0.021, segs=24, mat=m_ring, col=col),
        apex_lib.add_cylinder_x("SuppTube", 0.108, 0.140, 0.0195, segs=28, mat=m_dark, col=col),
        apex_lib.add_cylinder_x("SuppCap", 0.180, 0.012, 0.018, segs=24, mat=m_ring, col=col),
    ]
    merged = apex_lib.join_objects(parts, "SM_AT_MUZ_SUPP")
    apex_lib.smart_uv_box(merged)
    return merged


def main():
    # 1. 导出并渲染裸枪 W_M4A1
    apex_lib.reset_scene()
    c1 = apex_lib.get_or_create_collection("M4A1")
    gun = build_m4a1(c1)
    apex_lib.export_fbx_ue(os.path.join(FBX_DIR, "SM_W_M4A1.fbx"), list(c1.objects))
    qa_turntable.render_qa_sheet(os.path.join(QA_DIR, "hero_m4a1_bare.png"), res_x=1280, res_y=720)

    # 2. 单独导出红点 & 消音器 FBX
    apex_lib.reset_scene()
    c2 = apex_lib.get_or_create_collection("OptRed")
    opt = build_optic_red_dot(c2)
    apex_lib.export_fbx_ue(os.path.join(FBX_DIR, "SM_AT_OPT_RED.fbx"), list(c2.objects))

    apex_lib.reset_scene()
    c3 = apex_lib.get_or_create_collection("Supp")
    supp = build_suppressor(c3)
    apex_lib.export_fbx_ue(os.path.join(FBX_DIR, "SM_AT_MUZ_SUPP.fbx"), list(c3.objects))

    # 3. 合体装配预览图（验证 SOCKET_Optic & SOCKET_Muzzle 零错位）
    apex_lib.reset_scene()
    ca = apex_lib.get_or_create_collection("Assembly")
    g = build_m4a1(ca)
    o = build_optic_red_dot(ca)
    o.location = (0.020, 0.0, 0.049)
    s = build_suppressor(ca)
    s.location = (0.500, 0.0, 0.015)
    qa_turntable.render_qa_sheet(os.path.join(QA_DIR, "hero_m4a1_kitted.png"), res_x=1280, res_y=720)


if __name__ == "__main__":
    main()
