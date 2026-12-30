import sys, time, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

# 找编辑器 PID
ed = [w for w in wu.enum_top_windows() if "Unreal Editor" in w["title"] or ("Greyline" in w["title"] and w["cls"] != "UnrealWindow" and "ue" in w["cls"].lower())]
if not ed:
    ed = [w for w in wu.enum_top_windows() if w["cls"] == "UnrealWindow"]
print("EDITOR WINDOWS:", ed)
pid = ed[0]["pid"] if ed else None
before = {w["hwnd"] for w in wu.enum_top_windows(pid)}

q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
time.sleep(4.0)

after = [w for w in wu.enum_top_windows(pid) if w["hwnd"] not in before]
print("NEW FLOATING WINDOWS:", after)
if after:
    hwnd = after[0]["hwnd"]
    sz = wu.resize_client(hwnd, 1920, 1080)
    print("RESIZED CLIENT:", sz)

q.run_py("""
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
gi = unreal.GameplayStatics.get_game_instance(w)
prof = unreal.get_game_instance_subsystem(gi, unreal.GreylineProfileSubsystem)
prof.reset_profile_to_defaults()
prof.save_profile()
await asyncio.sleep(0.3)
"reset"
""")

info = q.run_py("""
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
{"loc": [round(v,1) for v in [p.get_actor_location().x, p.get_actor_location().y, p.get_actor_location().z]], "ui_mode": p.ui_mode}
""")
print("INFO:", info)
q.shot("01_lobby_loadout")
for tab, name in [("shop", "02_lobby_shop"), ("upgrade", "03_lobby_upgrade"), ("stash", "04_lobby_stash")]:
    q.run_py(f"""
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
pc.get_hud().test_click_button("lobby_tab", "{tab}")
import asyncio
await asyncio.sleep(0.4)
'ok'
""")
    q.shot(name)
