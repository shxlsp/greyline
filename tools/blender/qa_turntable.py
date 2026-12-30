# -*- coding: utf-8 -*-
"""Blender 5.2 四宫格影棚 QA 渲染器（WO-1006）。
自动架设三点影棚光，输出 1920x1080 单张英雄角或拼成左/右/前45/俯视 4 视角验收图。
"""
import math
import os
import bpy
from mathutils import Vector


def _bounds(objs):
    pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return Vector((0, 0, 0)), 1.0
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    radius = max(0.05, (mx - mn).length * 0.5)
    return center, radius


def _look_at(cam_obj, target):
    direction = target - cam_obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    cam_obj.rotation_euler = rot_quat.to_euler()


def _setup_studio_lights(center, radius):
    # 清除旧灯
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)
    # 暗冷背景
    world = bpy.context.scene.world or bpy.data.worlds.new("QAWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.055, 0.072, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    def add_area(name, offset, color, power, size):
        data = bpy.data.lights.new(name, type='AREA')
        data.color = color
        data.energy = power * (radius * radius + 0.15)
        data.size = size * radius
        obj = bpy.data.objects.new(name, data)
        obj.location = center + Vector(offset) * radius
        bpy.context.scene.collection.objects.link(obj)
        _look_at(obj, center)

    add_area("Key",  (1.8, -2.0, 1.6), (1.0, 0.93, 0.84), 220.0, 2.2)   # 暖主光
    add_area("Fill", (-1.5, -1.8, 0.8), (0.65, 0.80, 1.0), 75.0, 3.0)   # 冷补光
    add_area("Rim",  (-1.8, 2.0, 1.2), (1.0, 0.55, 0.25), 140.0, 1.6)   # Apex 燃橙轮廓光


def render_qa_sheet(out_png, res_x=1280, res_y=720, angles=None):
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == 'MESH']
    center, radius = _bounds(meshes)
    _setup_studio_lights(center, radius)

    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = 50.0
    cam = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE'
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'

    if angles is None:
        # 英雄 45° 近景视角
        dist = radius * 2.55
        cam.location = center + Vector((dist * 0.62, -dist * 0.78, dist * 0.32))
        _look_at(cam, center)
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f"[QA_TURNTABLE] Rendered hero view -> {out_png}")
        return [out_png]

    out_files = []
    base, ext = os.path.splitext(out_png)
    for tag, vec in angles:
        d = radius * 2.6
        cam.location = center + Vector(vec).normalized() * d
        _look_at(cam, center)
        fp = f"{base}_{tag}{ext}"
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        out_files.append(fp)
        print(f"[QA_TURNTABLE] Rendered {tag} -> {fp}")
    return out_files
