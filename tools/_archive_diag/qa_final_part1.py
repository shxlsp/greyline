import sys, json, time, ctypes
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

UE_PID = 56936
user32 = ctypes.windll.user32

def rp(code):
    r = q.run_py(code)
    return json.loads(r) if isinstance(r, str) and r.strip().startswith(("{", "[")) else r

# 启动浮动 PIE
q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
rp("import asyncio\nawait asyncio.sleep(3.5)\n\"ok\"")

wins = [w for w in wu.enum_top_windows(UE_PID) if "预览" in w["title"]]
print("PIE wins:", wins, flush=True)
if wins:
    wu.resize_client(wins[0]["hwnd"], 1920, 1080)
    time.sleep(0.5)

res = {}

# 1. 干净默认档 + 大厅四页截图
res["lobby"] = rp("""
import unreal, json, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
prof.reset_profile_to_defaults()
hud.test_click_button("lobby_tab", "loadout")
await asyncio.sleep(0.3)
{"ui_mode": p.ui_mode, "lobby_pre_raid": p.lobby_pre_raid, "summary": json.loads(prof.get_summary_json())}
""")
time.sleep(0.4)
q.shot("01_lobby_loadout")
for tab, name in [("shop", "02_lobby_shop"), ("upgrade", "03_lobby_upgrade"), ("stash", "04_lobby_stash")]:
    rp(f'import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nhud=unreal.GameplayStatics.get_player_controller(w,0).get_hud()\nhud.test_click_button("lobby_tab", "{tab}")\n"ok"')
    time.sleep(0.4)
    q.shot(name)
rp('import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nhud=unreal.GameplayStatics.get_player_controller(w,0).get_hud()\nhud.test_click_button("lobby_tab", "loadout")\n"ok"')

# 2. 买精英特战预设1并潜入，检查背包物品数与弹药量（验证不翻倍 bug 已修）
res["deploy"] = rp("""
import re, json, unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
bought = prof.apply_kit_preset(1)
prof.save_profile()
hud.test_click_button("deploy", "")
await asyncio.sleep(2.5)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
gm = unreal.GameplayStatics.get_game_mode(w)
def ids_of(bag):
    return re.findall(r'ItemId="([^"]+)"', bag.export_text())
mi = ids_of(p.main_bag)
ri = ids_of(p.rig_bag)
{"bought": bought, "ui_mode": p.ui_mode, "lobby_pre_raid": p.lobby_pre_raid, "raid_started": gm.raid_started,
 "hp": p.get_health(), "main_count": len(mi), "rig_count": len(ri), "main_ids": mi, "rig_ids": ri,
 "ammo_in_mag": p.debug_get_ammo_in_mag(), "weight_kg": round(p.get_carried_weight_kg(), 2)}
""")
print("DEPLOY:", res["deploy"], flush=True)
time.sleep(0.3)
q.shot("10_raid_deploy_fp")

# 3. ADS 居中测试
res["ads"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
# 面朝中心稍微抬平视线
loc = p.get_actor_location()
p.debug_set_yaw_pitch(-45.0 if loc.x > 0 else 135.0, -3.0)
p.debug_set_ads_for_test(True)
await asyncio.sleep(1.0)
{"ads_alpha": round(p.debug_get_ads_alpha(), 3), "mag_before": p.debug_get_ammo_in_mag()}
""")
print("ADS ALPHA:", res["ads"], flush=True)
q.shot("11_ads_m4a1")
# ADS 中真实射击 3 发验证弹药数扣减
res["ads_fire"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
m0 = p.debug_get_ammo_in_mag()
for i in range(3):
    p.debug_fire_single_shot()
    await asyncio.sleep(0.2)
m1 = p.debug_get_ammo_in_mag()
p.debug_set_ads_for_test(False)
await asyncio.sleep(0.4)
{"mag_before": m0, "mag_after_3shots": m1, "ads_alpha_after_release": round(p.debug_get_ads_alpha(), 3)}
""")
print("ADS FIRE:", res["ads_fire"], flush=True)

with open(r"C:\project\engine\greyline\reports\qa_final_part1.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("PART1_DONE", flush=True)
