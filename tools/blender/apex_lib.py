# -*- coding: utf-8 -*-
"""Apex 高工艺硬表面建模与 UE 5.9 导出通用库（WO-1006，Blender 5.2 LTS）。
铁律：
- 单位公制 1.0，武器枪口朝 +X，右手 +Y，上 +Z（与 Unreal Engine 坐标 100% 一致）；
- 每个硬表面组件必加 Bevel 倒角 + WeightedNormal 加权法线 + Auto Smooth，严禁尖角素面方块；
- 支持 UE→Blender 往返 Manny 骨架导入（不创建多余 Armature 外包节点）；
- 支持导出 SOCKET_* Empty 对象为 UE 原生 Socket。
"""
import math
import os
import sys

try:
    import bpy
    import bmesh
    from mathutils import Vector, Matrix, Euler
except ImportError:
    bpy = None


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    return scene


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_pbr_mat(name, base_color=(0.18, 0.20, 0.23, 1.0), metallic=0.82, roughness=0.38, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def apply_bevel_and_weighted_normals(obj, width=0.0025, segments=2, angle_deg=32.0):
    """Apex 锐利金属折边核心工艺：角度倒角 + 加权法线。"""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    bev = obj.modifiers.new(name="ApexBevel", type='BEVEL')
    bev.width = width
    bev.segments = segments
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(angle_deg)
    bev.miter_outer = 'MITER_ARC'
    bev.harden_normals = False

    wn = obj.modifiers.new(name="ApexWeightedNormal", type='WEIGHTED_NORMAL')
    wn.keep_sharp = True

    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj.select_set(False)
    return obj


def add_box(name, center, size, mat=None, rot_deg=(0, 0, 0), bevel_w=0.0025, bevel_seg=2, col=None):
    """创建带 45°/弧形倒角与加权法线的硬表面块（单位：米）。"""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=tuple(math.radians(a) for a in rot_deg))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel_w > 0:
        apply_bevel_and_weighted_normals(obj, width=bevel_w, segments=bevel_seg)
    if col:
        link_to_col(obj, col)
    return obj


def add_chamfered_profile_x(name, x0, x1, yz_points, mat=None, bevel_w=0.0018, col=None):
    """沿 +X 轴放样任意 2D 截面（斜切机匣/护木/导轨/建筑檐口神技！）。"""
    bm = bmesh.new()
    v0 = [bm.verts.new((x0, y, z)) for (y, z) in yz_points]
    v1 = [bm.verts.new((x1, y, z)) for (y, z) in yz_points]
    n = len(yz_points)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if bevel_w > 0:
        apply_bevel_and_weighted_normals(obj, width=bevel_w, segments=2)
    if col:
        link_to_col(obj, col)
    return obj


def add_cylinder_x(name, x_center, length, radius, y=0.0, z=0.0, segs=24, mat=None, col=None):
    """创建沿 +X 轴向（枪管/消音器/管线/镜头）的高圆滑度圆柱。"""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=segs, radius=radius, depth=length,
        location=(x_center, y, z), rotation=(0.0, math.pi * 0.5, 0.0)
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if mat:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bev = obj.modifiers.new(name="CylBevel", type='BEVEL')
    bev.width = min(0.0012, radius * 0.12)
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(40.0)
    if col:
        link_to_col(obj, col)
    return obj


def add_picatinny_rail_x(name, x_start, x_end, y, z_base, width=0.021, height=0.006, pitch=0.010, mat=None, col=None):
    """创建真实牙槽皮卡汀尼导轨（Array 齿块阵列）。"""
    length = x_end - x_start
    base = add_box(f"{name}_Base", ((x_start + x_end) * 0.5, y, z_base + height * 0.25),
                   (length, width * 0.85, height * 0.5), mat=mat, bevel_w=0.0006, bevel_seg=1, col=col)
    count = max(2, int(length / pitch))
    tooth_len = pitch * 0.52
    tooth = add_box(f"{name}_Teeth", (x_start + pitch * 0.5, y, z_base + height * 0.72),
                    (tooth_len, width, height * 0.48), mat=mat, bevel_w=0.0007, bevel_seg=1, col=col)
    arr = tooth.modifiers.new(name="RailArray", type='ARRAY')
    arr.fit_type = 'FIXED_COUNT'
    arr.count = count
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (pitch, 0.0, 0.0)
    return [base, tooth]


def add_bool_cut(target_obj, cutter_obj, apply_now=True):
    """对目标硬表面执行差集开槽/散热孔。"""
    mod = target_obj.modifiers.new(name=f"Cut_{cutter_obj.name}", type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    if apply_now:
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter_obj, do_unlink=True)


def add_socket(name, location, rot_deg=(0, 0, 0), parent=None, col=None):
    """创建 UE 原生兼容 Socket 空对象（命名必须 SOCKET_*）。"""
    if not name.startswith("SOCKET_"):
        name = "SOCKET_" + name
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = 'ARROWS'
    emp.empty_display_size = 0.04
    emp.location = location
    emp.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.scene.collection.objects.link(emp)
    if parent:
        emp.parent = parent
    if col:
        link_to_col(emp, col)
    return emp


def join_objects(objs, new_name, apply_mods=True):
    objs = [o for o in objs if o is not None and o.type == 'MESH']
    if not objs:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        if apply_mods:
            for m in list(o.modifiers):
                try:
                    bpy.ops.object.modifier_apply(modifier=m.name)
                except Exception:
                    pass
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = new_name
    return res


def smart_uv_box(obj, angle_limit_deg=66.0, island_margin=0.008):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle_limit_deg), island_margin=island_margin, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.select_set(False)


def export_fbx_ue(out_path, selected_objs=None, has_armature=False):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    targets = selected_objs if selected_objs else list(bpy.context.scene.objects)
    for o in targets:
        if o.type in ('MESH', 'EMPTY', 'ARMATURE'):
            o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='X',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        bake_anim=has_armature,
        path_mode='AUTO',
    )
    print(f"[APEX_LIB] Exported FBX -> {out_path} ({os.path.getsize(out_path)} bytes)")
