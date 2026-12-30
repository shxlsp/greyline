import io
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

s = s.replace("body.set_relative_location(unreal.Vector(0,0,bs[2]*50.0))", "body.relative_location = unreal.Vector(0,0,bs[2]*50.0)")
s = s.replace("body.set_relative_scale3d(unreal.Vector(bs[0], bs[1], bs[2]))", "body.relative_scale3d = unreal.Vector(bs[0], bs[1], bs[2])")
s = s.replace("lid.set_relative_location(unreal.Vector(0, 0, 0.48))", "lid.relative_location = unreal.Vector(0, 0, 0.48)")
s = s.replace("lid.set_relative_scale3d(unreal.Vector(0.94/bs[0], 0.94/bs[1], 0.12/bs[2]))", "lid.relative_scale3d = unreal.Vector(0.94/bs[0], 0.94/bs[1], 0.12/bs[2])")
s = s.replace("acc.set_relative_location(unreal.Vector(0, -0.46/bs[1], 0.36/bs[2]))", "acc.relative_location = unreal.Vector(0, -0.46/bs[1], 0.36/bs[2])")
s = s.replace("acc.set_relative_scale3d(unreal.Vector(0.45/bs[0], 0.12/bs[1], 0.18/bs[2]))", "acc.relative_scale3d = unreal.Vector(0.45/bs[0], 0.12/bs[1], 0.18/bs[2])")

# relocate pump house to central south plaza X[-420,420], Y[8850,9550], switch at (0,9200), E_SWITCH extract at (0,10800)
ps = s.index("# 南泵房拉闸室")
pe = s.index("# --- 北变电站与公路区")
pump_new = '''# 中央南广场泵房拉闸室（中央仓储南门外，南北双门连通，拉闸后 12 米即达拉闸撤离圈）
PX0, PX1, PY0, PY1 = -420.0, 420.0, 8850.0, 9550.0
slab(PX0-60, PX1+60, PY0-60, PY1+60, 0, 20, "M_Concrete", "PumpHouseSlab")
wall_seg(PX0, PY0, PX1, PY0, 0, 360, 25, [(220, 620, 0, 265)], "M_BuildingDark", "PumpWallNorth")  # 北门通往仓库方向
wall_seg(PX0, PY1, PX1, PY1, 0, 360, 25, [(220, 620, 0, 265)], "M_BuildingDark", "PumpWallSouth")  # 南门通往拉闸撤离圈
wall_seg(PX0, PY0, PX0, PY1, 0, 360, 25, [], "M_BuildingDark", "PumpWallW")
wall_seg(PX1, PY0, PX1, PY1, 0, 360, 25, [(250, 450, 110, 270)], "M_BuildingDark", "PumpWallE")
slab(PX0-30, PX1+30, PY0-30, PY1+30, 390, 30, "M_SteelDark", "PumpRoof")
sw_cls = unreal.load_class(None, "/Script/Greyline.GreylineSwitch")
sw = el.spawn_actor_from_class(sw_cls, unreal.Vector(0, 9250, 0), unreal.Rotator(yaw=0, pitch=0, roll=0))
sw.set_editor_property("extract_id", "E_SWITCH")
sw.set_editor_property("switch_label", "中央泵房撤离总闸")
sw.set_actor_label("Switch_E_SWITCH")
slab(-180, 180, 9620, 9920, 4, 2, "M_SafetyYellow", label="SwitchFloorSign", collide=False)
point_light(0, 9200, 310, 4500, 1000)

'''
s = s[:ps] + pump_new + s[pe:]
s = s.replace('("E_SWITCH", -900, 13200, 2),', '("E_SWITCH", 0, 10900, 2),')
io.open(p, "w", encoding="utf-8").write(s)
print("patched pump & component props")
