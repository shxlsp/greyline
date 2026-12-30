import sys, time, json, subprocess
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

res = {}
def rp(code):
    return q.run_py(code)

try:
    q.stop_pie()
except Exception:
    pass
time.sleep(1.5)
q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
time.sleep(6.0)
pid = int(subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor | Select-Object -First 1).Id"]).decode().strip())
wins = [w for w in wu.enum_top_windows(pid) if "预览" in w["title"]]
if wins:
    wu.resize_client(wins[0]["hwnd"], 1920, 1080)
    time.sleep(0.5)

W = "import unreal, json\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\ngm=unreal.GameplayStatics.get_game_mode(w)\nhud=unreal.GameplayStatics.get_player_controller(w,0).get_hud()\n"

rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nprof=unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)\nprof.reset_profile_to_defaults()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','loadout')\n'ok'")
time.sleep(0.5)
q.shot("01_lobby_loadout")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','stash')\n'ok'")
time.sleep(0.4)
q.shot("04_lobby_stash")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','loadout')\n'ok'")
time.sleep(0.3)

res["deploy"] = rp(W + """
hud.test_click_button('kit_preset', '1')
await asyncio.sleep(0.3)
hud.test_click_button('deploy', '')
await asyncio.sleep(2.5)
{'raid_started': gm.raid_started, 'lobby': p.lobby_pre_raid, 'ui_mode': p.ui_mode, 'weight': round(p.get_carried_weight_kg(),2)}
""")
print("DEPLOY:", res["deploy"], flush=True)
rp(W + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\n'frozen'")
time.sleep(0.4)
q.shot("10_raid_deploy_fp")

# ADS：开启后轮询到 alpha >= 0.95 再抓图
rp(W + "p.debug_set_ads_for_test(True)\n'set_ads'")
alphas = []
t0 = time.time()
while time.time() - t0 < 8.0:
    time.sleep(0.4)
    a = rp(W + "round(p.debug_get_ads_alpha(), 3)")
    alphas.append(a)
    if isinstance(a, (int, float)) and a >= 0.95:
        break
res["ads_alphas_to_max"] = alphas
q.shot("11_ads_m4a1")
res["ads_fire"] = rp(W + """
m0 = p.debug_get_ammo_in_mag()
p.debug_fire_single_shot()
await asyncio.sleep(0.3)
p.debug_fire_single_shot()
await asyncio.sleep(0.3)
p.debug_fire_single_shot()
await asyncio.sleep(0.3)
m1 = p.debug_get_ammo_in_mag()
{'mag_before': m0, 'mag_after_3_shots': m1, 'ads_alpha_during': round(p.debug_get_ads_alpha(), 3)}
""")
print("ADS ALPHAS & FIRE:", res["ads_alphas_to_max"], res["ads_fire"], flush=True)
res["ads_release"] = rp(W + """
p.debug_set_ads_for_test(False)
await asyncio.sleep(1.5)
round(p.debug_get_ads_alpha(), 3)
""")
print("ADS after release:", res["ads_release"], flush=True)

# 背包/地图/菜单
rp(W + "p.toggle_inventory_ui()\n'ui:' + str(p.ui_mode)")
time.sleep(0.4)
q.shot("15_inventory_bag")
rp(W + "p.close_all_ui()\np.toggle_map_ui()\n'ui:' + str(p.ui_mode)")
time.sleep(0.4)
q.shot("16_tactical_map")
rp(W + "p.close_all_ui()\np.toggle_pause_ui()\n'ui:' + str(p.ui_mode)")
time.sleep(0.4)
q.shot("17_pause_menu")
rp(W + "p.close_all_ui()\n'ui:' + str(p.ui_mode)")

# 击杀外景 + TTK横幅与悬浮标签错位
res["kill"] = rp(W + """
import math
ai_list = []
pl = p.get_actor_location()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    if not a.is_dead_flag() and '铁砧' not in a.display_name:
        l = a.get_actor_location()
        ai_list.append((math.hypot(l.x-pl.x, l.y-pl.y), a))
ai_list.sort(key=lambda x: x[0])
ai = ai_list[0][1]
for ang in range(0, 360, 20):
    rad = math.radians(ang)
    p.debug_teleport(ai.get_actor_location().x + math.cos(rad)*650.0, ai.get_actor_location().y + math.sin(rad)*650.0, ai.get_actor_location().z + 10.0)
    await asyncio.sleep(0.12)
    l1 = p.get_actor_location(); l2 = ai.get_actor_location()
    ad = math.hypot(l1.x-l2.x, l1.y-l2.y)
    if 450.0 < ad < 900.0 and abs(l1.z-l2.z) < 200.0:
        break
shots = 0
for i in range(40):
    if ai.is_dead_flag(): break
    al = ai.get_actor_location()
    p.debug_aim_at(al.x, al.y, al.z + 52.0)
    p.debug_fire_single_shot()
    shots += 1
    await asyncio.sleep(0.16)
ai_dead = ai.is_dead_flag()
al = ai.get_actor_location()
best_c, best_d = None, 1e9
for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer):
    cl = c.get_actor_location(); d = math.hypot(cl.x-al.x, cl.y-al.y)
    if d < best_d: best_d, best_c = d, c
cpos = best_c.get_actor_location()
for ang in range(0, 360, 30):
    rad = math.radians(ang)
    p.debug_teleport(cpos.x + math.cos(rad)*360.0, cpos.y + math.sin(rad)*360.0, cpos.z + 30.0)
    await asyncio.sleep(0.1)
    pl2 = p.get_actor_location()
    if math.hypot(pl2.x-cpos.x, pl2.y-cpos.y) > 200.0 and abs(pl2.z-cpos.z) < 150.0:
        break
p.debug_aim_at(cpos.x, cpos.y, cpos.z + 5.0)
p.close_all_ui()
# 为了抓图能同时看到 TTK 横幅，刚击杀完 1.5s 内；再补等 0.2s 让视角稳定
await asyncio.sleep(0.2)
{'ai_dead': ai_dead, 'shots': shots, 'p_hp': round(p.get_health(),1)}
""")
print("KILL2:", res["kill"], flush=True)
q.shot("12_ai_kill_site")

res["loot_ui"] = rp(W + """
import math
pl = p.get_actor_location()
near, nd = None, 1e9
for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer):
    cl = c.get_actor_location(); d = math.hypot(cl.x-pl.x, cl.y-pl.y)
    if d < nd: nd, near = d, c
p.open_loot_ui_for(near)
await asyncio.sleep(0.4)
{'ui_mode': p.ui_mode, 'title': near.get_container_title()}
""")
q.shot("13_loot_modal_open")
rp(W + "p.close_all_ui()\n'closed'")

with open(r"C:\project\engine\greyline\reports\qa_final_batch2a.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("BATCH2A_DONE", flush=True)
