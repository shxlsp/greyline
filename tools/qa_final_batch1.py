import sys, time, json, subprocess
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

res = {}

def rp(code):
    r = q.run_py(code)
    return r

# 启动浮动 PIE（先停掉可能残留的 PIE）
try:
    q.stop_pie()
except Exception as e:
    print("stop_pie pre-clean:", str(e)[:80], flush=True)
time.sleep(1.5)
q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
time.sleep(6.0)
pid = int(subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor | Select-Object -First 1).Id"]).decode().strip())
wins = [w for w in wu.enum_top_windows(pid) if "预览" in w["title"]]
print("PIE wins:", wins, "pid:", pid, flush=True)
if wins:
    wu.resize_client(wins[0]["hwnd"], 1920, 1080)
    time.sleep(0.5)

W = "import unreal, json\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\ngm=unreal.GameplayStatics.get_game_mode(w)\nhud=unreal.GameplayStatics.get_player_controller(w,0).get_hud()\n"

# 1. 干净初始档大厅终版
res["prof0"] = rp("import unreal, json\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nprof=unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)\nprof.reset_profile_to_defaults()\njson.loads(prof.get_summary_json())")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','loadout')\n'ok'")
time.sleep(0.5)
q.shot("01_lobby_loadout")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','stash')\n'ok'")
time.sleep(0.4)
q.shot("04_lobby_stash")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button('lobby_tab','loadout')\n'ok'")
time.sleep(0.3)

# 2. 点预设1 + 点潜入（真实 UI 按钮路径）
res["deploy"] = rp(W + """
hud.test_click_button('kit_preset', '1')
await asyncio.sleep(0.3)
hud.test_click_button('deploy', '')
await asyncio.sleep(2.5)
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
{'raid_started': gm.raid_started, 'lobby': p.lobby_pre_raid, 'hp': p.get_health(), 'ui_mode': p.ui_mode, 'weight': round(p.get_carried_weight_kg(),2), 'credits': json.loads(prof.get_summary_json())['credits']}
""")
print("DEPLOY:", res["deploy"], flush=True)

rp(W + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\n'frozen'")
time.sleep(0.5)
q.shot("10_raid_deploy_fp")

# ADS
res["ads"] = rp(W + """
p.debug_set_ads_for_test(True)
await asyncio.sleep(0.8)
a1 = round(p.debug_get_ads_alpha(), 3)
'alpha:' + str(a1)
""")
q.shot("11_ads_m4a1")
res["ads_alpha"] = rp(W + "round(p.debug_get_ads_alpha(), 3)")
rp(W + "p.debug_set_ads_for_test(False)\nawait asyncio.sleep(0.6)\nround(p.debug_get_ads_alpha(), 3)")
print("ADS alpha:", res["ads_alpha"], flush=True)

# 背包 / 地图 / 暂停（新格子字重截）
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

# 3. 击杀 AI + 尸体外景 + 搜刮 + 安全箱
res["kill"] = rp(W + """
import math, re
ai_list = []
pl = p.get_actor_location()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    if not a.is_dead_flag() and '铁砧' not in a.display_name:
        l = a.get_actor_location()
        d = math.hypot(l.x-pl.x, l.y-pl.y)
        ai_list.append((d, a))
ai_list.sort(key=lambda x: x[0])
ai = ai_list[0][1]
hp0 = round(ai.get_health(), 1)
# 找空地站位（离AI 5.5~8m）
ok_spot = False
for ang in range(0, 360, 20):
    rad = math.radians(ang)
    tx = ai.get_actor_location().x + math.cos(rad)*650.0
    ty = ai.get_actor_location().y + math.sin(rad)*650.0
    tz = ai.get_actor_location().z + 10.0
    p.debug_teleport(tx, ty, tz)
    await asyncio.sleep(0.12)
    l1 = p.get_actor_location(); l2 = ai.get_actor_location()
    ad = math.hypot(l1.x-l2.x, l1.y-l2.y)
    if 450.0 < ad < 900.0 and abs(l1.z - l2.z) < 200.0:
        ok_spot = True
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
    cl = c.get_actor_location()
    d = math.hypot(cl.x-al.x, cl.y-al.y)
    if d < best_d: best_d, best_c = d, c
# 站到尸体/装备包 3.5m 外正对它们拍照，关闭所有面板
cpos = best_c.get_actor_location()
found_view = False
for ang in range(0, 360, 30):
    rad = math.radians(ang)
    vx, vy = cpos.x + math.cos(rad)*360.0, cpos.y + math.sin(rad)*360.0
    p.debug_teleport(vx, vy, cpos.z + 30.0)
    await asyncio.sleep(0.1)
    pl2 = p.get_actor_location()
    if math.hypot(pl2.x-cpos.x, pl2.y-cpos.y) > 200.0 and abs(pl2.z - cpos.z) < 150.0:
        found_view = True
        break
p.debug_aim_at(cpos.x, cpos.y, cpos.z + 5.0)
p.close_all_ui()
await asyncio.sleep(0.5)
{'ai_name': ai.display_name, 'hp0': hp0, 'shots': shots, 'ai_dead': ai_dead, 'corpse_c_m': round(best_d/100, 2),
 'total_kills_attr': getattr(p, 'total_kills', None), 'p_hp': round(p.get_health(),1), 'c_title': best_c.get_container_title(), 'loot_len': len(best_c.get_loot_json())}
""")
print("KILL SITE:", res["kill"], flush=True)
q.shot("12_ai_kill_site")

res["loot_modal"] = rp(W + """
import re, math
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

res["loot_take"] = rp(W + """
import re, math
near, nd = None, 1e9
pl = p.get_actor_location()
for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer):
    cl = c.get_actor_location(); d = math.hypot(cl.x-pl.x, cl.y-pl.y)
    if d < nd: nd, near = d, c
len0 = len(near.get_loot_json())
b0 = len(re.findall(r'ItemId="([^"]+)"', p.main_bag.export_text() + p.rig_bag.export_text()))
taken = False
for idx in ('0', '1', '2', '3'):
    hud.test_click_button('take_loot_idx', idx)
    await asyncio.sleep(0.2)
    b1 = len(re.findall(r'ItemId="([^"]+)"', p.main_bag.export_text() + p.rig_bag.export_text()))
    if b1 > b0:
        taken = True; break
len1 = len(near.get_loot_json())
p.debug_give_item('L_GOLD_BAR', 1)
await asyncio.sleep(0.2)
uid_g = ''
for chunk in (p.main_bag.export_text() + p.rig_bag.export_text()).split('(Uid=')[1:]:
    if 'ItemId="L_GOLD_BAR"' in chunk:
        uid_g = chunk.split(',', 1)[0]; break
hud.test_click_button('sel_bag', uid_g)
await asyncio.sleep(0.1)
hud.test_click_button('to_safe', '')
await asyncio.sleep(0.2)
gold_safe = 'L_GOLD_BAR' in p.safe_bag.export_text()
p.close_all_ui()
{'taken_ok': taken, 'bag_delta': b1 - b0, 'container_json_before': len0, 'container_json_after': len1, 'gold_in_safe': gold_safe, 'ui': p.ui_mode}
""")
print("LOOT TAKE + SAFE:", res["loot_take"], flush=True)

# 4. 拉闸撤离（开关在 (0,9250,0)，撤离圈 (0,10900,2)）
res["switch_activate"] = rp(W + """
p.close_all_ui()
p.debug_teleport(0.0, 9250.0, 140.0)
await asyncio.sleep(0.5)
ok = p.debug_activate_nearest_switch()
await asyncio.sleep(0.5)
sws = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Script/Greyline.GreylineSwitch'))
sw_info = []
for s in sws:
    attrs = [a for a in dir(s) if any(k in a.lower() for k in ('active', 'remain', 'window', 'open')) and not a.startswith('_')]
    d = {'cls': s.get_class().get_name(), 'loc': str(s.get_actor_location())[:45]}
    for a in attrs:
        try:
            v = getattr(s, a)
            if isinstance(v, (bool, int, float)): d[a] = v
        except Exception: pass
    sw_info.append(d)
{'activate_ret': bool(ok), 'switches': sw_info, 'toast': getattr(hud, 'toast_text', None)}
""")
print("SWITCH ACTIVATE:", res["switch_activate"], flush=True)

res["switch_extract_mid"] = rp(W + """
p.close_all_ui()
p.debug_teleport(0.0, 10900.0, 140.0)
p.debug_set_yaw_pitch(-90.0, -5.0)
await asyncio.sleep(4.5)
{'ui': p.ui_mode, 'ended': gm.raid_ended, 'pos': str(p.get_actor_location())[:60]}
""")
print("SWITCH EXTRACT MID:", res["switch_extract_mid"], flush=True)
q.shot("20b_switch_extract_channel")

ended = False
for _ in range(18):
    time.sleep(1.0)
    st = rp(W + "gm.raid_ended")
    if st is True:
        ended = True; break
res["switch_extract_end"] = rp(W + """
import json
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
{'raid_ended': gm.raid_ended, 'end_reason': gm.end_reason, 'end_title': gm.end_title_text,
 'haul': gm.last_haul_value, 'safe_val': gm.last_safe_value, 'last_kills': gm.last_extract_kills,
 'prof': json.loads(prof.get_summary_json())}
""")
print("SWITCH EXTRACT END:", json.dumps({k:v for k,v in res["switch_extract_end"].items() if k!="prof"}, ensure_ascii=False), flush=True)
print("PROF AFTER SWITCH:", {k: res["switch_extract_end"]["prof"].get(k) for k in ("credits","total_extracts","total_kills","stash_items","safe_items")}, flush=True)
q.shot("21b_switch_extract_success")

with open(r"C:\project\engine\greyline\reports\qa_final_batch1.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("BATCH1_DONE", flush=True)
