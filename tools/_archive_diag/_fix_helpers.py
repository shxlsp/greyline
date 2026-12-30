import ast, builtins, io

p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

tree = ast.parse(s)
assigned = set(dir(builtins))
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store,)):
        assigned.add(node.id)
    elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        assigned.add(node.name)
    elif isinstance(node, ast.arg):
        assigned.add(node.arg)
    elif isinstance(node, ast.alias):
        assigned.add((node.asname or node.name).split(".")[0])
loads = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} - assigned)
print("UNDEFINED_NAMES:", loads)

helpers = '''
import math
CUBE_CLS = unreal.StaticMeshActor
CUBE = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube.Cube")
_MAT_CACHE = {}
def M(name):
    if name not in _MAT_CACHE:
        m = unreal.EditorAssetLibrary.load_asset("/Game/Materials/" + name + "." + name)
        assert m is not None, "missing material " + name
        _MAT_CACHE[name] = m
    return _MAT_CACHE[name]

def box(x, y, z, sx_m, sy_m, sz_m, mat_name, yaw=0.0, label="box", collide=True):
    a = el.spawn_actor_from_class(CUBE_CLS, unreal.Vector(x, y, z), unreal.Rotator(pitch=0.0, yaw=yaw, roll=0.0))
    comp = a.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(CUBE)
    comp.set_material(0, M(mat_name))
    comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collide else unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(sx_m, sy_m, sz_m))
    a.set_actor_label(label)
    return a

def slab(x0, x1, y0, y1, top_z, thick_cm, mat="M_Concrete", label="slab", collide=True):
    return box((x0+x1)/2.0, (y0+y1)/2.0, top_z - thick_cm/2.0, (x1-x0)/100.0, (y1-y0)/100.0, thick_cm/100.0, mat, yaw=0.0, label=label, collide=collide)

def slab_with_stair_hole(top_z, label):
    # 楼板范围 X[AX0,AX1], Y[AY0,AY1]，楼梯井洞 X[9750..10620], Y[2200..2820]
    slab(AX0, 9750.0, AY0, AY1, top_z, 20.0, "M_Concrete", label=label)
    slab(10620.0, AX1, AY0, AY1, top_z, 20.0, "M_Concrete", label=label)
    slab(9750.0, 10620.0, AY0, 2200.0, top_z, 20.0, "M_Concrete", label=label)
    slab(9750.0, 10620.0, 2820.0, AY1, top_z, 20.0, "M_Concrete", label=label)

def point_light(x, y, z, intensity=6500.0, radius=2000.0, warm=True):
    pl = el.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z), unreal.Rotator())
    try:
        pc = pl.get_component_by_class(unreal.PointLightComponent)
        pc.set_mobility(unreal.ComponentMobility.MOVABLE)
        pc.set_editor_property("intensity", intensity)
        pc.set_editor_property("attenuation_radius", radius)
        if warm: pc.set_editor_property("light_color", unreal.Color(r=255, g=226, b=185, a=255))
    except Exception:
        pass

def add_lighting(golden=True, sun_pitch=-26.0):
    sun = el.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 8000), unreal.Rotator(pitch=sun_pitch, yaw=38.0, roll=0.0))
    dc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    dc.set_mobility(unreal.ComponentMobility.MOVABLE)
    dc.set_editor_property("intensity", 7.5 if golden else 9.0)
    col = unreal.Color(r=255, g=210, b=156, a=255) if golden else unreal.Color(r=250, g=250, b=255, a=255)
    dc.set_editor_property("light_color", col)
    try:
        dc.set_editor_property("dynamic_shadow_distance_movable_light", 55000.0)
    except Exception:
        pass
    sun.set_actor_label("GoldenHourSun")

    sky_atm = el.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator())
    sky_l = el.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500), unreal.Rotator())
    try:
        slc = sky_l.get_component_by_class(unreal.SkyLightComponent)
        slc.set_mobility(unreal.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", True)
        slc.set_editor_property("intensity", 1.15)
        slc.recapture_sky()
    except Exception as ex:
        unreal.log_warning(TAG + " skylight warn: " + str(ex))

    fog = el.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0), unreal.Rotator())
    try:
        fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fc.set_editor_property("fog_density", 0.0065)
        fc.set_editor_property("start_distance", 1800.0)
        fc.set_editor_property("fog_height_falloff", 0.06)
    except Exception as ex:
        unreal.log_warning(TAG + " fog warn: " + str(ex))

def world_settings_gamemode():
    try:
        ws = el.get_editor_world().get_world_settings()
        gm_cls = unreal.load_class(None, "/Script/Greyline.GreylineGameMode")
        ws.set_editor_property("default_game_mode", gm_cls)
    except Exception as ex:
        unreal.log_warning(TAG + " ws warn: " + str(ex))
'''
s = s.replace("def wall_seg(", helpers + "\ndef wall_seg(", 1)

# setup_clean_world 永远先 load_level（磁盘已有 .umap）
s = s.replace('''    ew = el.get_editor_world()
    if ew.get_name() != name:
        sub.load_level("/Game/Maps/" + name)
        ew = el.get_editor_world()''',
'''    ok = sub.load_level("/Game/Maps/" + name)
    assert ok, "load_level failed for " + name
    ew = el.get_editor_world()''')
# save_clean_map 用 save_current_level()（已加载有文件名关卡）并双保险 save_map
s = s.replace('''    ok = unreal.EditorLoadingAndSavingUtils.save_map(ew, f"C:/project/engine/greyline/Content/Maps/{name}.umap")''',
'''    ok = level_sub.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_map(ew, f"C:/project/engine/greyline/Content/Maps/{name}.umap")''')
io.open(p, "w", encoding="utf-8").write(s)

# 再 AST 查一次确认零未定义（除 unreal/math/os/random 导入名与函数参数）
tree = ast.parse(s)
assigned = set(dir(builtins))
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store): assigned.add(node.id)
    elif isinstance(node, (ast.FunctionDef, ast.ClassDef)): assigned.add(node.name)
    elif isinstance(node, ast.arg): assigned.add(node.arg)
    elif isinstance(node, ast.alias): assigned.add((node.asname or node.name).split(".")[0])
loads = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} - assigned)
print("AFTER_PATCH_UNDEFINED_NAMES:", loads)
assert not loads, loads
