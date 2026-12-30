import sys, time, json, ctypes
from ctypes import wintypes
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

# 启动浮动 PIE
q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
time.sleep(8.0)

u = ctypes.windll.user32
pid_target = None
import subprocess
out = subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor | Sort-Object StartTime -Descending | Select-Object -First 1).Id"]).decode().strip()
pid_target = int(out)
import win_util as wu
wins = [w["hwnd"] for w in wu.enum_top_windows(pid_target) if "预览" in w["title"]]
print("PIE hwnds:", wins, "editor pid:", pid_target, flush=True)
if wins:
    wu.resize_client(wins[0], 1920, 1080)

W = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\ngm=unreal.GameplayStatics.get_game_mode(w)\n"

# 重置干净档并拍终版大厅四页
q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nprof=unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)\nprof.reset_profile_to_defaults()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','loadout')\n'ok'")
time.sleep(0.5)
q.shot("01_lobby_loadout")
for tab, name in [("shop", "02_lobby_shop"), ("upgrade", "03_lobby_upgrade"), ("stash", "04_lobby_stash")]:
    q.run_py(f"import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','{tab}')\n'ok'")
    time.sleep(0.4)
    q.shot(name)
q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('kit_preset','1')\n'ok'")
time.sleep(0.3)
r = q.run_py(W + "gm.deploy_from_lobby()\n'ok'")
time.sleep(3.0)
print("deploy state:", q.run_py(W + "(gm.raid_started, p.lobby_pre_raid, p.get_health())\n"), flush=True)

# 冻结 AI Tick 防干扰，调用原生自测
q.run_py(W + """
p.close_all_ui()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    a.set_actor_tick_enabled(False)
p.debug_invoke_action('mobility_start')
'started'
""")

# 轮询直到滑铲 phase 且 eye_rel_z 已降到接近 30
slid_snap = None
t0 = time.time()
while time.time() - t0 < 20:
    time.sleep(0.35)
    js = q.run_py(W + "p.mobility_test_result_json\n")
    if js and '"sliding"' in js and '"eye_rel_z"' in js:
        d = json.loads(js)
        if d.get("eye_rel_z", 99) < 33.0:
            slid_snap = d
            break
print("slide snapshot before shot:", slid_snap, flush=True)
q.shot("18_slide_apex")

# 触发跳铲取消并等最终 JSON（包含 vel_z_after_jump）
q.run_py(W + "p.debug_invoke_action('mobility_next')\n'next'")
final_mob = None
t0 = time.time()
while time.time() - t0 < 25:
    time.sleep(0.4)
    js = q.run_py(W + "p.mobility_test_result_json\n")
    if js and '"vel_z_after_jump"' in js:
        final_mob = json.loads(js)
        break
print("MOBILITY FINAL:", json.dumps(final_mob, ensure_ascii=False), flush=True)
with open(r"C:\project\engine\greyline\reports\qa_mobility_final.json", "w", encoding="utf-8") as f:
    json.dump({"slide_snapshot": slid_snap, "final": final_mob}, f, ensure_ascii=False, indent=2)
