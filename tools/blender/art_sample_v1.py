# -*- coding: utf-8 -*-
"""美术样板 v1（feat/art-sample）：干员装甲套件 + 检查站 POI 模块组。

设计要点（原创实现，参考 Apex 形体语言而非素材）：
- 大色块分区：瓷白主壳 / 石墨结构 / 安全橙识别带 / 青色小面积自发光；
- 形体靠斜切面、层叠甲片与不对称识别件读轮廓，拒绝素面方块堆叠；
- 干员件为 Socket 刚性套件（骨架+皮肤分离），POI 为 2m/4m 网格模块组件。

运行：blender.exe -b --factory-startup -P tools/blender/art_sample_v1.py
产物：ArtGen/Blend/ArtSample/*.blend、ArtGen/FBX/ArtSample/*.fbx、
      reports/art_sample/qa/*.png、reports/art_sample/manifest.json
"""
import json
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
# worktree 内运行时以脚本位置推导工程根，避免写死主仓路径
PROJ = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))

import bpy
from mathutils import Vector

import apex_lib
import qa_turntable

BLEND_DIR = os.path.join(PROJ, "ArtGen", "Blend", "ArtSample")
FBX_DIR = os.path.join(PROJ, "ArtGen", "FBX", "ArtSample")
QA_DIR = os.path.join(PROJ, "reports", "art_sample", "qa")
for d in (BLEND_DIR, FBX_DIR, QA_DIR):
    os.makedirs(d, exist_ok=True)

# ---- 调色板：材质名即 UE 材质槽名，导入脚本按名映射到现有 MI ----
def mats():
    return {
        "porcelain": apex_lib.make_pbr_mat("MI_Art_Porcelain", (0.85, 0.88, 0.90, 1), metallic=0.12, roughness=0.42),
        "graphite": apex_lib.make_pbr_mat("MI_Art_Graphite", (0.055, 0.065, 0.08, 1), metallic=0.78, roughness=0.40),
        "steel": apex_lib.make_pbr_mat("MI_Art_Steel", (0.32, 0.36, 0.41, 1), metallic=0.90, roughness=0.30),
        "orange": apex_lib.make_pbr_mat("MI_Art_Orange", (1.0, 0.24, 0.04, 1), metallic=0.15, roughness=0.38),
        "hazard": apex_lib.make_pbr_mat("MI_Art_Hazard", (0.92, 0.68, 0.14, 1), metallic=0.18, roughness=0.46),
        "fabric": apex_lib.make_pbr_mat("MI_Art_Fabric", (0.075, 0.09, 0.08, 1), metallic=0.0, roughness=0.92),
        "visor": apex_lib.make_pbr_mat("MI_Art_VisorCyan", (0.05, 0.55, 0.65, 1), metallic=0.1, roughness=0.12,
                                       emission=(0.10, 0.80, 0.92), emission_strength=2.6),
        "lamp": apex_lib.make_pbr_mat("MI_Art_LampWarm", (1.0, 0.82, 0.55, 1), metallic=0.0, roughness=0.3,
                                      emission=(1.0, 0.75, 0.42), emission_strength=3.2),
    }


def box(parts, name, center, size, mat, rot=(0, 0, 0), bevel=0.008, col=None):
    parts.append(apex_lib.add_box(name, center, size, mat=mat, rot_deg=rot,
                                  bevel_w=min(bevel, min(size) * 0.42), bevel_seg=2, col=col))


def cyl_z(parts, name, center, radius, depth, mat, col=None, segs=28, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth,
                                        location=center,
                                        rotation=tuple(math.radians(a) for a in rot))
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if mat:
        o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    bev = o.modifiers.new("CylBevel", 'BEVEL')
    bev.width = min(0.004, radius * 0.15)
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(40)
    if col:
        apex_lib.link_to_col(o, col)
    parts.append(o)
    return o


def sphere(parts, name, center, scale, mat, col=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=1.0, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if col:
        apex_lib.link_to_col(o, col)
    parts.append(o)
    return o


def finish(parts, name):
    res = apex_lib.join_objects(parts, name)
    # 原点统一回世界原点（干员件=Socket，POI=底面中心），否则 join 后原点漂移
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = res
    res.select_set(True)
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    # 清理空材质槽（布尔 cutter 等无材质面并入时产生）：面改指首槽后删槽
    for idx in range(len(res.material_slots) - 1, -1, -1):
        if res.material_slots[idx].material is None:
            for poly in res.data.polygons:
                if poly.material_index == idx:
                    poly.material_index = 0
                elif poly.material_index > idx:
                    poly.material_index -= 1
            res.data.materials.pop(index=idx)
    apex_lib.smart_uv_box(res)
    return res


def tri_count(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    tris = sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
    ev.to_mesh_clear()
    return tris


# ================= 干员套件（原点 = 对应 Socket） =================
def build_helmet(col):
    m = mats(); p = []
    # 主壳：椭球切底，瓷白；后脑石墨护板形成色块分区
    shell = sphere(p, "Shell", (0, 0, 0.045), (0.128, 0.112, 0.138), m["porcelain"], col)
    # cutter 带瓷白材质：布尔切面继承 cutter 材质，无材质 cutter 会留空材质槽
    cutter = apex_lib.add_box("CutBottom", (0, 0, -0.16), (0.4, 0.4, 0.22), mat=m["porcelain"], col=col)
    apex_lib.add_bool_cut(shell, cutter)
    box(p, "RearGuard", (-0.095, 0, 0.02), (0.07, 0.17, 0.17), m["graphite"], rot=(0, 10, 0), bevel=0.02, col=col)
    # 眉檐 + 三段式环绕面甲（斜切面读轮廓）
    box(p, "Brow", (0.118, 0, 0.118), (0.075, 0.20, 0.045), m["graphite"], rot=(0, 18, 0), bevel=0.012, col=col)
    box(p, "VisorC", (0.140, 0, 0.055), (0.028, 0.115, 0.052), m["visor"], rot=(0, 8, 0), bevel=0.008, col=col)
    box(p, "VisorL", (0.122, -0.088, 0.055), (0.028, 0.07, 0.05), m["visor"], rot=(0, 8, -38), bevel=0.008, col=col)
    box(p, "VisorR", (0.122, 0.088, 0.055), (0.028, 0.07, 0.05), m["visor"], rot=(0, 8, 38), bevel=0.008, col=col)
    box(p, "CheekL", (0.085, -0.085, -0.035), (0.09, 0.045, 0.10), m["porcelain"], rot=(0, -6, -14), bevel=0.014, col=col)
    box(p, "CheekR", (0.085, 0.085, -0.035), (0.09, 0.045, 0.10), m["porcelain"], rot=(0, -6, 14), bevel=0.014, col=col)
    box(p, "Jaw", (0.095, 0, -0.075), (0.08, 0.13, 0.055), m["graphite"], rot=(0, -12, 0), bevel=0.014, col=col)
    # 不对称识别件：左侧橙色通讯鳍 + 右侧耳罩（Apex 式单侧标识）
    box(p, "CommsFin", (-0.03, -0.125, 0.13), (0.13, 0.014, 0.075), m["orange"], rot=(0, -14, 0), bevel=0.005, col=col)
    cyl_z(p, "EarCupR", (0, 0.112, 0.01), 0.045, 0.03, m["graphite"], col=col, rot=(90, 0, 0))
    cyl_z(p, "EarRingR", (0, 0.128, 0.01), 0.028, 0.012, m["orange"], col=col, rot=(90, 0, 0))
    box(p, "CrownStripe", (0.01, 0, 0.178), (0.16, 0.035, 0.018), m["orange"], rot=(0, -4, 0), bevel=0.006, col=col)
    return finish(p, "SM_Op_Greyline_Helmet")


def build_chest(col):
    m = mats(); p = []
    # 主胸甲：双 pec 斜面 + 中央龙骨，瓷白/石墨分区
    box(p, "PecL", (0.152, -0.082, 0.10), (0.07, 0.155, 0.20), m["porcelain"], rot=(0, -10, 6), bevel=0.02, col=col)
    box(p, "PecR", (0.152, 0.082, 0.10), (0.07, 0.155, 0.20), m["porcelain"], rot=(0, -10, -6), bevel=0.02, col=col)
    box(p, "Keel", (0.188, 0, 0.06), (0.045, 0.055, 0.30), m["graphite"], rot=(0, -6, 0), bevel=0.012, col=col)
    box(p, "Collar", (0.06, 0, 0.225), (0.16, 0.24, 0.055), m["graphite"], rot=(0, 10, 0), bevel=0.016, col=col)
    box(p, "AccentBar", (0.205, -0.082, 0.165), (0.018, 0.13, 0.028), m["orange"], rot=(0, -10, 6), bevel=0.005, col=col)
    # 腹甲三层叠片
    for i, z in enumerate((-0.045, -0.115, -0.18)):
        box(p, f"Abs{i}", (0.125 - i * 0.012, 0, z), (0.055, 0.24 - i * 0.02, 0.062),
            m["graphite"] if i % 2 else m["porcelain"], rot=(0, 8 + i * 4, 0), bevel=0.014, col=col)
    # 侧肋 + 肩带
    box(p, "RibL", (0.02, -0.175, 0.02), (0.20, 0.045, 0.30), m["fabric"], bevel=0.016, col=col)
    box(p, "RibR", (0.02, 0.175, 0.02), (0.20, 0.045, 0.30), m["fabric"], bevel=0.016, col=col)
    box(p, "StrapL", (0.02, -0.11, 0.235), (0.22, 0.07, 0.035), m["fabric"], bevel=0.01, col=col)
    box(p, "StrapR", (0.02, 0.11, 0.235), (0.22, 0.07, 0.035), m["fabric"], bevel=0.01, col=col)
    # 弹匣包 x3（带翻盖线）+ 工具包
    for i, y in enumerate((-0.085, 0.0, 0.085)):
        box(p, f"Mag{i}", (0.20, y, -0.085), (0.05, 0.068, 0.135), m["fabric"], bevel=0.01, col=col)
        box(p, f"MagFlap{i}", (0.213, y, -0.035), (0.028, 0.07, 0.035), m["graphite"], bevel=0.008, col=col)
    # 背包：主体 + 双气瓶 + 橙色识别面 + 天线
    box(p, "Pack", (-0.175, 0, 0.03), (0.15, 0.29, 0.38), m["graphite"], bevel=0.028, col=col)
    box(p, "PackFace", (-0.255, 0, 0.10), (0.02, 0.20, 0.20), m["porcelain"], bevel=0.008, col=col)
    box(p, "PackStripe", (-0.268, 0, 0.10), (0.012, 0.20, 0.045), m["orange"], bevel=0.004, col=col)
    cyl_z(p, "TankL", (-0.19, -0.085, -0.16), 0.042, 0.20, m["steel"], col=col)
    cyl_z(p, "TankR", (-0.19, 0.085, -0.16), 0.042, 0.20, m["steel"], col=col)
    cyl_z(p, "Antenna", (-0.22, -0.13, 0.36), 0.006, 0.34, m["steel"], col=col, segs=10)
    return finish(p, "SM_Op_Greyline_Chest")


def build_pauldron(col):
    m = mats(); p = []
    # 三层叠甲，逐层外扩下沉；顶层瓷白、底层石墨、橙色下沿
    box(p, "PlateTop", (0, 0.01, 0.055), (0.19, 0.13, 0.055), m["porcelain"], rot=(10, 0, 0), bevel=0.02, col=col)
    box(p, "PlateMid", (0, 0.035, 0.0), (0.20, 0.14, 0.05), m["graphite"], rot=(16, 0, 0), bevel=0.018, col=col)
    box(p, "PlateLow", (0, 0.055, -0.055), (0.19, 0.13, 0.045), m["porcelain"], rot=(22, 0, 0), bevel=0.016, col=col)
    box(p, "EdgeTrim", (0, 0.085, -0.085), (0.19, 0.02, 0.022), m["orange"], rot=(22, 0, 0), bevel=0.006, col=col)
    cyl_z(p, "Pivot", (0, -0.045, 0.02), 0.035, 0.04, m["steel"], col=col, rot=(90, 0, 0))
    return finish(p, "SM_Op_Greyline_Pauldron")


def build_forearm(col):
    m = mats(); p = []
    cyl_z(p, "Sleeve", (0, 0, 0), 0.052, 0.26, m["fabric"], col=col)
    box(p, "Guard", (0.045, 0, 0.01), (0.045, 0.105, 0.24), m["porcelain"], rot=(0, 4, 0), bevel=0.016, col=col)
    box(p, "GuardStripe", (0.07, 0, 0.07), (0.014, 0.105, 0.03), m["orange"], bevel=0.005, col=col)
    box(p, "WristUnit", (0.055, 0, -0.115), (0.05, 0.085, 0.055), m["graphite"], bevel=0.012, col=col)
    box(p, "WristScreen", (0.082, 0, -0.115), (0.008, 0.055, 0.035), m["visor"], bevel=0.003, col=col)
    return finish(p, "SM_Op_Greyline_Forearm")


def build_thigh(col):
    m = mats(); p = []
    box(p, "ThighPlate", (0.075, 0, 0.02), (0.06, 0.16, 0.34), m["porcelain"], rot=(0, 5, 0), bevel=0.022, col=col)
    box(p, "ThighTrim", (0.108, 0, -0.10), (0.014, 0.16, 0.035), m["orange"], bevel=0.005, col=col)
    box(p, "Holster", (0.01, 0.105, -0.02), (0.13, 0.055, 0.24), m["fabric"], bevel=0.014, col=col)
    box(p, "StrapTop", (0, 0, 0.16), (0.17, 0.19, 0.04), m["fabric"], bevel=0.012, col=col)
    box(p, "StrapLow", (0, 0, -0.14), (0.16, 0.18, 0.035), m["fabric"], bevel=0.012, col=col)
    return finish(p, "SM_Op_Greyline_Thigh")


def build_shin(col):
    m = mats(); p = []
    box(p, "ShinPlate", (0.06, 0, 0.0), (0.055, 0.135, 0.36), m["graphite"], rot=(0, -4, 0), bevel=0.02, col=col)
    box(p, "KneePad", (0.075, 0, 0.20), (0.065, 0.14, 0.11), m["porcelain"], rot=(0, -14, 0), bevel=0.02, col=col)
    box(p, "ShinStripe", (0.09, 0, -0.06), (0.012, 0.035, 0.22), m["orange"], bevel=0.004, col=col)
    box(p, "CalfPack", (-0.075, 0, -0.02), (0.07, 0.12, 0.24), m["fabric"], bevel=0.016, col=col)
    return finish(p, "SM_Op_Greyline_Shin")


# ================= POI 模块（原点 = 底面中心，2m/4m 网格） =================
def build_poi_wall(col):
    m = mats(); p = []
    # 4m 墙段带观察窗：框体拼窗洞，窗框石墨、墙面瓷白、橙色腰线
    box(p, "WallL", (-1.45, 0, 2.0), (1.1, 0.32, 4.0), m["porcelain"], bevel=0.02, col=col)
    box(p, "WallR", (1.45, 0, 2.0), (1.1, 0.32, 4.0), m["porcelain"], bevel=0.02, col=col)
    box(p, "WallSill", (0, 0, 0.65), (1.8, 0.32, 1.3), m["porcelain"], bevel=0.02, col=col)
    box(p, "WallHead", (0, 0, 3.45), (1.8, 0.32, 1.1), m["porcelain"], bevel=0.02, col=col)
    box(p, "WinFrameT", (0, -0.02, 2.92), (1.86, 0.38, 0.09), m["graphite"], bevel=0.02, col=col)
    box(p, "WinFrameB", (0, -0.02, 1.28), (1.86, 0.38, 0.09), m["graphite"], bevel=0.02, col=col)
    box(p, "WinMullion", (0, -0.02, 2.10), (0.07, 0.36, 1.6), m["graphite"], bevel=0.015, col=col)
    box(p, "Glass", (0, 0.03, 2.10), (1.74, 0.03, 1.54), m["visor"], bevel=0.005, col=col)
    box(p, "Plinth", (0, -0.03, 0.22), (4.04, 0.46, 0.44), m["graphite"], bevel=0.03, col=col)
    box(p, "Cornice", (0, -0.03, 4.08), (4.04, 0.50, 0.26), m["graphite"], bevel=0.03, col=col)
    box(p, "WaistLine", (0, -0.185, 1.02), (4.0, 0.05, 0.13), m["orange"], bevel=0.01, col=col)
    box(p, "SignPanel", (-1.45, -0.20, 3.35), (0.95, 0.05, 0.5), m["graphite"], bevel=0.015, col=col)
    box(p, "SignGlow", (-1.45, -0.235, 3.35), (0.82, 0.02, 0.34), m["visor"], bevel=0.005, col=col)
    for i in range(5):  # 右侧百叶
        box(p, f"Louver{i}", (1.45, -0.20, 2.45 + i * 0.17), (0.8, 0.05, 0.07),
            m["steel"], rot=(28, 0, 0), bevel=0.012, col=col)
    return finish(p, "SM_POI_Checkpoint_Wall4m")


def build_poi_canopy(col):
    m = mats(); p = []
    for sx in (-1.7, 1.7):
        box(p, f"Column{sx}", (sx, 0, 1.6), (0.22, 0.22, 3.2), m["graphite"], bevel=0.025, col=col)
        box(p, f"ColBase{sx}", (sx, 0, 0.14), (0.44, 0.44, 0.28), m["steel"], bevel=0.03, col=col)
        box(p, f"ColStripe{sx}", (sx, -0.125, 1.15), (0.22, 0.03, 0.5), m["orange"], bevel=0.008, col=col)
    box(p, "Roof", (0, -0.25, 3.32), (4.2, 2.3, 0.16), m["porcelain"], rot=(7, 0, 0), bevel=0.035, col=col)
    box(p, "RoofEdge", (0, -1.38, 3.18), (4.2, 0.09, 0.30), m["graphite"], rot=(7, 0, 0), bevel=0.025, col=col)
    box(p, "EdgeGlow", (0, -1.43, 3.06), (4.0, 0.03, 0.05), m["visor"], bevel=0.008, col=col)
    box(p, "Beam", (0, 0, 3.12), (3.8, 0.18, 0.22), m["steel"], bevel=0.025, col=col)
    return finish(p, "SM_POI_Checkpoint_Canopy4m")


def build_poi_barrier(col):
    m = mats(); p = []
    prof = [(-0.40, 0.0), (0.40, 0.0), (0.40, 0.24), (0.22, 0.92), (0.13, 1.08),
            (-0.13, 1.08), (-0.22, 0.92), (-0.40, 0.24)]
    body = apex_lib.add_chamfered_profile_x("BarrierBody", -1.3, 1.3, prof, mat=m["porcelain"], bevel_w=0.02, col=col)
    p.append(body)
    for sx in (-1.12, 1.12):
        box(p, f"Guard{sx}", (sx, 0, 0.54), (0.17, 0.62, 1.08), m["graphite"], bevel=0.025, col=col)
    box(p, "TopPad", (0, 0, 1.10), (2.45, 0.24, 0.05), m["graphite"], bevel=0.012, col=col)
    for i, x in enumerate((-0.78, -0.26, 0.26, 0.78)):  # 警示斜纹
        box(p, f"Chevron{i}", (x, -0.335, 0.52), (0.30, 0.03, 0.16), m["hazard"], rot=(0, 0, 32), bevel=0.008, col=col)
    box(p, "Reflector", (0, -0.30, 0.90), (0.5, 0.03, 0.06), m["visor"], bevel=0.008, col=col)
    return finish(p, "SM_POI_Checkpoint_Barrier")


def build_poi_crate(col):
    m = mats(); p = []
    box(p, "Body", (0, 0, 0.40), (1.15, 0.78, 0.80), m["graphite"], bevel=0.035, col=col)
    box(p, "Lid", (0, 0, 0.85), (1.20, 0.82, 0.13), m["porcelain"], bevel=0.03, col=col)
    box(p, "LidStripe", (0, -0.42, 0.85), (1.20, 0.03, 0.07), m["orange"], bevel=0.008, col=col)
    for sx in (-0.42, 0.42):
        box(p, f"Rib{sx}", (sx, -0.405, 0.40), (0.09, 0.035, 0.68), m["steel"], bevel=0.012, col=col)
        box(p, f"Latch{sx}", (sx, -0.43, 0.74), (0.11, 0.04, 0.14), m["orange"], bevel=0.012, col=col)
    box(p, "Label", (0, -0.41, 0.48), (0.42, 0.025, 0.24), m["porcelain"], bevel=0.006, col=col)
    box(p, "LabelGlow", (0, -0.425, 0.48), (0.34, 0.012, 0.07), m["visor"], bevel=0.004, col=col)
    return finish(p, "SM_POI_SupplyCrate_L")


def build_poi_mast(col):
    m = mats(); p = []
    cyl_z(p, "Pole", (0, 0, 2.4), 0.055, 4.8, m["steel"], col=col)
    cyl_z(p, "Base", (0, 0, 0.22), 0.24, 0.44, m["graphite"], col=col)
    box(p, "Head", (0.16, 0, 4.72), (0.62, 0.20, 0.26), m["graphite"], rot=(0, -16, 0), bevel=0.03, col=col)
    box(p, "LampFace", (0.30, 0, 4.64), (0.40, 0.15, 0.05), m["lamp"], rot=(0, -16, 0), bevel=0.012, col=col)
    box(p, "Fin", (-0.10, 0, 4.95), (0.30, 0.025, 0.20), m["orange"], rot=(0, -10, 0), bevel=0.008, col=col)
    box(p, "JunctionBox", (0.10, 0, 1.15), (0.16, 0.24, 0.36), m["porcelain"], bevel=0.02, col=col)
    return finish(p, "SM_POI_LightMast")


def build_poi_floor(col):
    m = mats(); p = []
    box(p, "Plate", (0, 0, 0.05), (2.0, 2.0, 0.10), m["graphite"], bevel=0.025, col=col)
    box(p, "Inset", (0, 0, 0.105), (1.7, 1.7, 0.02), m["steel"], bevel=0.008, col=col)
    for sx in (-0.88, 0.88):
        for sy in (-0.88, 0.88):
            box(p, f"Corner{sx}_{sy}", (sx, sy, 0.11), (0.20, 0.20, 0.025), m["hazard"], bevel=0.008, col=col)
    for i in range(4):
        box(p, f"Slot{i}", (-0.6 + i * 0.4, 0, 0.118), (0.16, 1.2, 0.012), m["graphite"], bevel=0.004, col=col)
    return finish(p, "SM_POI_FloorPlate2m")


OPERATOR = [build_helmet, build_chest, build_pauldron, build_forearm, build_thigh, build_shin]
POI = [build_poi_wall, build_poi_canopy, build_poi_barrier, build_poi_crate, build_poi_mast, build_poi_floor]


def build_all():
    """每件独立 collection 建于原点，导出 FBX，返回 {name: obj}。"""
    apex_lib.reset_scene()
    objs = {}
    for fn in OPERATOR + POI:
        col = apex_lib.get_or_create_collection(fn.__name__)
        obj = fn(col)
        objs[obj.name] = obj
        apex_lib.export_fbx_ue(os.path.join(FBX_DIR, obj.name + ".fbx"), [obj])
    return objs


def manifest(objs):
    data = {}
    for name, o in objs.items():
        dims = o.dimensions
        data[name] = {"tris": tri_count(o),
                      "dims_m": [round(float(dims.x), 3), round(float(dims.y), 3), round(float(dims.z), 3)],
                      "materials": [s.material.name if s.material else None for s in o.material_slots]}
    out = os.path.join(PROJ, "reports", "art_sample", "manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("[ART_SAMPLE] manifest ->", out)
    return data


def undersuit(col):
    """预览用深色内衬躯干（不导出），判断套件轮廓比例。"""
    m = mats(); p = []
    sphere(p, "Head", (0, 0, 1.63), (0.105, 0.095, 0.125), m["fabric"], col)
    cyl_z(p, "Neck", (0, 0, 1.50), 0.055, 0.12, m["fabric"], col=col)
    box(p, "Torso", (0, 0, 1.22), (0.26, 0.40, 0.55), m["fabric"], bevel=0.07, col=col)
    box(p, "Pelvis", (0, 0, 0.92), (0.24, 0.34, 0.22), m["fabric"], bevel=0.06, col=col)
    for s in (-1, 1):
        cyl_z(p, f"UpperArm{s}", (0, s * 0.28, 1.28), 0.065, 0.34, m["fabric"], col=col, rot=(s * 7, 0, 0))
        cyl_z(p, f"Forearm{s}", (0, s * 0.33, 0.98), 0.052, 0.30, m["fabric"], col=col, rot=(s * 5, 0, 0))
        cyl_z(p, f"Thigh{s}", (0, s * 0.115, 0.68), 0.085, 0.42, m["fabric"], col=col)
        cyl_z(p, f"Shin{s}", (0, s * 0.115, 0.30), 0.062, 0.42, m["fabric"], col=col)
        box(p, f"Boot{s}", (0.05, s * 0.115, 0.05), (0.30, 0.11, 0.10), m["graphite"], bevel=0.03, col=col)
    return p



def render_custom(out_png, direction, dist_factor, res_x, res_y, target_z=None):
    scene = bpy.context.scene
    scene.view_settings.view_transform = 'Standard'
    meshes = [o for o in scene.objects if o.type == 'MESH']
    center, radius = qa_turntable._bounds(meshes)
    if target_z is not None:
        center = Vector((center.x, center.y, target_z))
    qa_turntable._setup_studio_lights(center, radius)
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = 45.0
    cam = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = center + Vector(direction).normalized() * radius * dist_factor
    qa_turntable._look_at(cam, center)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"[ART_SAMPLE] rendered {out_png}")

def render_previews(objs):
    # --- 干员装配预览 ---
    apex_lib.reset_scene()
    col = apex_lib.get_or_create_collection("OperatorPreview")
    undersuit(col)
    place = {
        "SM_Op_Greyline_Helmet": ((0, 0, 1.63), (0, 0, 0)),
        "SM_Op_Greyline_Chest": ((0, 0, 1.24), (0, 0, 0)),
    }
    # 重新构建套件件并摆位（与导出件同源函数）
    built = {}
    for fn in OPERATOR:
        o = fn(col)
        built[o.name] = o
    for name, (loc, rot) in place.items():
        built[name].location = loc
    for name, loc, mirror in (
        ("SM_Op_Greyline_Pauldron", (0, -0.27, 1.47), False),
        ("SM_Op_Greyline_Forearm", (0, -0.33, 0.98), False),
        ("SM_Op_Greyline_Thigh", (0, -0.115, 0.70), False),
        ("SM_Op_Greyline_Shin", (0, -0.115, 0.32), False),
    ):
        built[name].location = loc
        dup = built[name].copy()
        dup.data = built[name].data
        col.objects.link(dup)
        dup.location = (loc[0], -loc[1], loc[2])
        dup.scale = (1, -1, 1)
    render_custom(os.path.join(QA_DIR, "operator_v1_hero.png"), (1.0, -0.55, 0.22), 3.4, 1100, 1300, target_z=0.95)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "operator_preview.blend"))

    # --- POI 装配预览 ---
    apex_lib.reset_scene()
    col = apex_lib.get_or_create_collection("PoiPreview")
    built = {}
    for fn in POI:
        o = fn(col)
        built[o.name] = o
    built["SM_POI_Checkpoint_Wall4m"].location = (0, 1.6, 0)
    built["SM_POI_Checkpoint_Canopy4m"].location = (0, 0.4, 0)
    built["SM_POI_Checkpoint_Barrier"].location = (-0.6, -1.5, 0)
    built["SM_POI_SupplyCrate_L"].location = (1.85, -0.9, 0)
    built["SM_POI_SupplyCrate_L"].rotation_euler = (0, 0, math.radians(-14))
    crate2 = built["SM_POI_SupplyCrate_L"].copy()
    crate2.data = built["SM_POI_SupplyCrate_L"].data
    col.objects.link(crate2)
    crate2.location = (1.8, -0.85, 0.92)
    crate2.rotation_euler = (0, 0, math.radians(6))
    built["SM_POI_LightMast"].location = (-2.6, -0.6, 0)
    for i, x in enumerate((-2, 0, 2)):
        for j, y in enumerate((-2, 0)):
            if i == 0 and j == 0:
                built["SM_POI_FloorPlate2m"].location = (x, y, -0.10)
            else:
                dup = built["SM_POI_FloorPlate2m"].copy()
                dup.data = built["SM_POI_FloorPlate2m"].data
                col.objects.link(dup)
                dup.location = (x, y, -0.10)
    render_custom(os.path.join(QA_DIR, "poi_checkpoint_v1_hero.png"), (0.55, -1.0, 0.20), 3.4, 1500, 950, target_z=1.5)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "poi_checkpoint_preview.blend"))


def main():
    objs = build_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "art_sample_v1_source.blend"))
    data = manifest(objs)
    for name, d in data.items():
        print(f"[ART_SAMPLE] {name} tris={d['tris']} dims={d['dims_m']}")
    render_previews(objs)
    print("[ART_SAMPLE] ALL DONE")


if __name__ == "__main__":
    main()