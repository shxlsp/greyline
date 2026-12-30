import io
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

# 1. clean ramp helper
r_start = s.index("def ramp(")
r_end = s.index("def loot(")
r_new = '''def ramp(x0, y0, z0, x1, y1, z1, width, mat="M_Concrete", label="ramp"):
    dx, dy, dz = x1-x0, y1-y0, z1-z0
    L = math.sqrt(dx*dx + dy*dy + dz*dz)
    rot = unreal.Vector(dx, dy, dz).rotation()
    r = el.spawn_actor_from_class(CUBE_CLS, unreal.Vector((x0+x1)/2, (y0+y1)/2, (z0+z1)/2 - 11.0), rot)
    comp = r.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(CUBE); comp.set_material(0, M(mat))
    comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    r.set_actor_scale3d(unreal.Vector(L/100.0, width/100.0, 0.24))
    r.set_actor_label(label)
    return r

'''
s = s[:r_start] + r_new + s[r_end:]

# 2. loot component access by component name
l_start = s.index("    body = lc.get_editor_property")
l_end = s.index("    lc.set_actor_label(\"Loot_\" + title)")
l_new = '''    sm_comps = {c.get_name(): c for c in lc.get_components_by_class(unreal.StaticMeshComponent)}
    body = sm_comps.get("Body"); lid = sm_comps.get("Lid"); acc = sm_comps.get("Accent")
    if body:
        body.set_material(0, M(mat_name))
        body.set_relative_location(unreal.Vector(0,0,bs[2]*50.0))
        body.set_relative_scale3d(unreal.Vector(bs[0], bs[1], bs[2]))
    if lid:
        lid.set_material(0, M(mat_name))
        # Lid/Accent 在 C++ 中 SetupAttachment(BodyComp)，父缩放非均匀，因此用世界补偿或直接保持简洁顶盖
        lid.set_relative_location(unreal.Vector(0, 0, 0.48))
        lid.set_relative_scale3d(unreal.Vector(0.94/bs[0], 0.94/bs[1], 0.12/bs[2]))
    if acc:
        acc.set_relative_location(unreal.Vector(0, -0.46/bs[1], 0.36/bs[2]))
        acc.set_relative_scale3d(unreal.Vector(0.45/bs[0], 0.12/bs[1], 0.18/bs[2]))
        acc.set_material(0, M("M_RangeAccent" if tier < 3 else "M_ExtractGreen"))
'''
s = s[:l_start] + l_new + s[l_end:]

# 3. TargetDummy property name fix
s = s.replace('d.set_editor_property("b_can_strafe", move)',
              'try:\n        d.set_editor_property("can_strafe", move)\n    except Exception:\n        d.set_editor_property("b_can_strafe", move)')

# 4. delete pre-existing maps if any before new_level
s = s.replace('level_sub.new_level("/Game/Maps/L_GreylinePort")',
              'if eal.does_asset_exist("/Game/Maps/L_GreylinePort"): eal.delete_asset("/Game/Maps/L_GreylinePort")\nlevel_sub.new_level("/Game/Maps/L_GreylinePort")')
s = s.replace('level_sub.new_level("/Game/Maps/L_Range")',
              'if eal.does_asset_exist("/Game/Maps/L_Range"): eal.delete_asset("/Game/Maps/L_Range")\nlevel_sub.new_level("/Game/Maps/L_Range")')

io.open(p, "w", encoding="utf-8").write(s)
print("build_maps patched OK")
