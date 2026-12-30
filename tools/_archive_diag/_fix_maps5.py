import io
p = r"C:\project\engine\greyline\tools\build_maps.py"
s = io.open(p, encoding="utf-8-sig").read()

helper = '''asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
def begin_map(name):
    full = f"/Game/Maps/{name}"
    if eal.does_asset_exist(full):
        eal.delete_asset(full)
    w = asset_tools.create_asset(name, "/Game/Maps", unreal.World, unreal.WorldFactoryNew())
    eal.save_asset(full)
    ok = level_sub.load_level(full)
    ew = el.get_editor_world()
    unreal.log(f"{TAG} begin_map {name} ok={ok} world={ew.get_path_name()}")
    return w

def finish_map(name, min_actors):
    actors = el.get_all_level_actors()
    unreal.log(f"{TAG} finish_map {name} actor_count={len(actors)}")
    assert len(actors) >= min_actors, f"too few actors in {name}: {len(actors)}"
    level_sub.save_current_level()
    eal.save_asset(f"/Game/Maps/{name}")

'''
s = s.replace('eal.make_directory("/Game/Maps")', 'eal.make_directory("/Game/Maps")\n' + helper)
s = s.replace('if eal.does_asset_exist("/Game/Maps/L_GreylinePort"): eal.delete_asset("/Game/Maps/L_GreylinePort")\nlevel_sub.new_level("/Game/Maps/L_GreylinePort")',
              'begin_map("L_GreylinePort")')
s = s.replace('if eal.does_asset_exist("/Game/Maps/L_Range"): eal.delete_asset("/Game/Maps/L_Range")\nlevel_sub.new_level("/Game/Maps/L_Range")',
              'finish_map("L_GreylinePort", 700)\nbegin_map("L_Range")')
s = s.replace('world_settings_gamemode()\nlevel_sub.save_current_level()\nunreal.log(TAG + " L_Range saved OK")\n\n# 切回主图保存为默认打开状态\nlevel_sub.load_level("/Game/Maps/L_GreylinePort")\nlevel_sub.save_current_level()',
              'world_settings_gamemode()\nfinish_map("L_Range", 100)')
io.open(p, "w", encoding="utf-8").write(s)
print("patched begin/finish map logic")
