import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

info = q.run_py("""
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
gi = unreal.GameplayStatics.get_game_instance(w)
cls = unreal.load_class(None, "/Script/Greyline.GreylineProfileSubsystem")
prof = None
err = ""
try:
    prof = gi.get_subsystem(cls)
except Exception as e:
    err = str(e)
{"has_get_subsystem": hasattr(gi, "get_subsystem"), "prof": str(prof) if prof else None, "err": err,
 "cands": [m for m in dir(unreal) if "subsystem" in m.lower()],
 "loc": [round(v,1) for v in [p.get_actor_location().x, p.get_actor_location().y, p.get_actor_location().z]],
 "ui_mode": p.ui_mode, "lobby_pre_raid": p.lobby_pre_raid}
""")
print("PROBE:", json.dumps(info, ensure_ascii=False))

q.shot("01_lobby_loadout")
# 切其余三页截图
for tab, name in [("shop", "02_lobby_shop"), ("upgrade", "03_lobby_upgrade"), ("stash", "04_lobby_stash")]:
    q.run_py(f"""
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
hud = pc.get_hud()
hud.test_click_button("lobby_tab", "{tab}")
import asyncio
await asyncio.sleep(0.4)
'ok'
""")
    q.shot(name)
