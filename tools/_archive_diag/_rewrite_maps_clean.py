import io, re

p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

# 1) 在 add_lighting 里让太阳 MOVABLE（免烘焙直接受光投影）
s = s.replace("    dc.set_editor_property(\"intensity\", 7.5 if golden else 9.0)",
              "    dc.set_mobility(unreal.ComponentMobility.MOVABLE)\n    dc.set_editor_property(\"intensity\", 7.5 if golden else 9.0)")

# 2) CorridorWall 门窗偏移按墙长比例写
s = s.replace("[(1400, 1700, 0, 250), (4400, 4700, 0, 250), (7600, 7900, 0, 250)]",
              "[(int(0.16*L), int(0.26*L), 0, 250), (int(0.45*L), int(0.55*L), 0, 250), (int(0.78*L), int(0.88*L), 0, 250)]")

lines = s.splitlines(True)
# 找到函数定义结束位置（add_lighting 定义之前），取前半辅助函数段（去掉 begin/finish_map）
def_add_light = next(i for i, l in enumerate(lines) if l.startswith("def add_lighting"))
helper_lines = []
skip = False
for l in lines[:def_add_light]:
    if l.startswith("asset_tools = "):
        skip = True
        continue
    if skip:
        if l.startswith("def finish_map") or l.startswith("asset_tools = "):
            continue
        if l.strip().startswith("return w") or l.startswith("def finish_map") or l.startswith("    "):
            # 只跳过 begin_map / finish_map 函数块
            if not (l.startswith("def ") and not l.startswith("def begin_map") and not l.startswith("def finish_map")):
                if l.startswith("    ") or l.startswith("def finish_map"):
                    continue
    helper_lines.append(l)
# 上面过滤略绕，直接用显式切片：asset_tools 在 line 14..30，找 def CUBE/box
txt_head = s[:s.index("def add_lighting")]
idx_cut = txt_head.index("asset_tools = ")
txt_head = txt_head[:idx_cut] + "\n" + txt_head[txt_head.index("def wall_seg"):]

start_port = s.index('begin_map("L_GreylinePort")') + len('begin_map("L_GreylinePort")')
end_port = s.index("world_settings_gamemode()", start_port)
body_port = s[start_port:end_port]

start_range = s.index('begin_map("L_Range")') + len('begin_map("L_Range")')
end_range = s.index('finish_map("L_Range", 100)', start_range)
body_range = s[start_range:end_range]

# 给两段顶层代码统一缩进 4 空格放进 if 块
def indent_block(b):
    return "".join(("    " + ln if ln.strip() else ln) for ln in b.splitlines(True))

new_script = txt_head + '''
import os
TARGET = os.environ.get("GREYLINE_MAP_TARGET", "L_GreylinePort").strip()

def setup_clean_world(name):
    sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ew = el.get_editor_world()
    if ew.get_name() != name:
        sub.load_level("/Game/Maps/" + name)
        ew = el.get_editor_world()
    assert ew.get_name() == name, f"expected world {name}, got {ew.get_path_name()}"
    old = list(el.get_all_level_actors())
    for a in old:
        el.destroy_actor(a)
    remain = len(el.get_all_level_actors())
    unreal.log(f"{TAG} cleaned {name}: removed {len(old)} old actors, remain={remain}")
    return ew

def save_clean_map(name, expect):
    ew = el.get_editor_world()
    assert ew.get_name() == name
    actors = el.get_all_level_actors()
    by_cls = {}
    for a in actors:
        cn = a.get_class().get_name()
        by_cls[cn] = by_cls.get(cn, 0) + 1
    for k, v in expect.items():
        got = by_cls.get(k, 0)
        assert got == v, f"{name} expected {k}={v}, got {got} (all={by_cls})"
    ok = unreal.EditorLoadingAndSavingUtils.save_map(ew, f"C:/project/engine/greyline/Content/Maps/{name}.umap")
    unreal.log(f"{TAG} SAVE_MAP {name} ok={ok} total={len(actors)} counts={by_cls}")
    assert ok, f"save_map failed for {name}"

if TARGET == "L_GreylinePort":
    ew = setup_clean_world("L_GreylinePort")
''' + indent_block(body_port) + '''    add_lighting(golden=True, sun_pitch=-26.0)
    world_settings_gamemode()
    save_clean_map("L_GreylinePort", {
        "PlayerStart": 4, "GreylineExtractionPoint": 4, "GreylineSwitch": 1,
        "DirectionalLight": 1, "SkyAtmosphere": 1, "SkyLight": 1, "GreylineRaidState": 1,
        "GreylineEnemyAI": 32,
    })
elif TARGET == "L_Range":
    ew = setup_clean_world("L_Range")
''' + indent_block(body_range) + '''    world_settings_gamemode()
    save_clean_map("L_Range", {
        "PlayerStart": 1, "DirectionalLight": 1, "SkyAtmosphere": 1, "SkyLight": 1,
        "GreylineTargetDummy": 18,
    })
else:
    raise RuntimeError("unknown GREYLINE_MAP_TARGET=" + TARGET)
unreal.log(TAG + " SINGLE MAP DONE OK: " + TARGET)
'''
io.open(p, "w", encoding="utf-8").write(new_script)
print("rewrote build_maps.py for clean single-map builds, len=", len(new_script))
