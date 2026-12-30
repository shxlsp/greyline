import io
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()
l_start = s.index("    sm_comps = {c.get_name()")
l_end = s.index("    lc.set_actor_label(\"Loot_\" + title)")
l_new = '''    sm_comps = {c.get_name(): c for c in lc.get_components_by_class(unreal.StaticMeshComponent)}
    body = sm_comps.get("Body"); lid = sm_comps.get("Lid"); acc = sm_comps.get("Accent")
    mat_body = M(mat_name)
    mat_acc = M("M_RangeAccent")
    if body:
        body.set_material(0, mat_body)
        body.set_relative_location(unreal.Vector(0, 0, bs[2]*50.0), False, True)
        body.set_relative_scale3d(unreal.Vector(bs[0], bs[1], bs[2]))
    if lid:
        lid.set_material(0, mat_body)
        lid.set_relative_location(unreal.Vector(0, 0, bs[2]*100.0 + 2.0), False, True)
        lid.set_relative_scale3d(unreal.Vector(bs[0]*1.02, bs[1]*1.02, 0.035))
    if acc:
        acc.set_material(0, mat_acc)
        acc.set_relative_location(unreal.Vector(bs[0]*30.0, 0, bs[2]*100.0 + 4.0), False, True)
        acc.set_relative_scale3d(unreal.Vector(0.06, bs[1]*0.55, 0.025))
'''
s = s[:l_start] + l_new + s[l_end:]
io.open(p, "w", encoding="utf-8").write(s)
print("loot() exact C++ sync patched")
