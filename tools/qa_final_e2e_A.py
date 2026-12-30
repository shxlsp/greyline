import sys, json, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

UE_PID = 61324

def rp(code):
    r = q.run_py(code)
    return json.loads(r) if isinstance(r, str) and r.strip().startswith(("{", "[")) else r

def set_ai_tick(on):
    return rp(f"""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
ais = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI)
for a in ais:
    a.set_actor_tick_enabled({str(on)})
{{"ai": len(ais), "on": {str(on)}}}
""")

res = {}

# 启动浮动 PIE 并调整 1080p
q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
time.sleep(4.0)
wins = [w for w in wu.enum_top_windows(UE_PID) if "预览" in w["title"]]
print("PIE wins:", [(w["hwnd"], w["title"][:20]) for w in wins], flush=True)
if wins:
    wu.resize_client(wins[0]["hwnd"], 1920, 1080)
    time.sleep(0.5)

# 1. 大厅干净初始档四页截图（终版 UI）
rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
prof.reset_profile_to_defaults()
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
hud.test_click_button("lobby_tab", "loadout")
"ok"
""")
time.sleep(0.4)
q.shot("01_lobby_loadout")
for tab, name in [("shop", "02_lobby_shop"), ("upgrade", "03_lobby_upgrade"), ("stash", "04_lobby_stash")]:
    rp(f'import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_player_controller(w,0).get_hud().test_click_button("lobby_tab", "{tab}")\n"ok"')
    time.sleep(0.35)
    q.shot(name)

# 购买精英预设 1 并潜入
res["deploy"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
hud.test_click_button("kit_preset", "1")
await asyncio.sleep(0.2)
hud.test_click_button("deploy", "")
await asyncio.sleep(2.5)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
{"ui_mode": p.ui_mode, "lobby": p.lobby_pre_raid, "hp": p.get_health()}
""")
print("DEPLOY:", res["deploy"], flush=True)
set_ai_tick(False)

# 2. 动作桥真实处理函数测：行走、冲刺、滑铲、跳铲取消
res["mobility"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
p.debug_teleport(14800.0, 9000.0, 120.0)
p.debug_set_yaw_pitch(-90.0, 0.0)
await asyncio.sleep(0.5)

async def drive(seconds):
    steps = int(seconds / 0.04)
    for _ in range(steps):
        p.add_movement_input(p.get_actor_forward_vector(), 1.0)
        await asyncio.sleep(0.04)

def hs():
    v = p.get_velocity()
    return round((v.x*v.x + v.y*v.y)**0.5, 1)

p0 = p.get_actor_location()
await drive(1.2)
walk_sp = hs()

p.debug_invoke_action("sprint_start")
await drive(1.2)
sprint_sp = hs()

# 冲刺中触发滑铲（slide 处理函数内部走 bInputSprint 分支）
p.debug_invoke_action("slide")
# 用后台任务继续推 0.15s
t = asyncio.create_task(drive(0.35))
await asyncio.sleep(0.16)
cc = p.get_component_by_class(unreal.CapsuleComponent)
sliding_mid = getattr(p, "is_sliding", None)
slide_sp = hs()
slide_hh = round(cc.get_unscaled_capsule_half_height(), 1) if cc else -1
{"walk_hspeed": walk_sp, "sprint_hspeed": sprint_sp, "sliding_mid": sliding_mid, "slide_hspeed": slide_sp, "capsule_half_h_slide": slide_hh, "_task_alive": not t.done()}
""")

# 滑铲截图要在独立调用里保持滑铲状态？上段 coroutine 结束还差 0.19s slide 没结束，立刻拍 18_slide_apex（若已结束则补触发一次再拍）
rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
# 确保在滑铲态：若不在，重新冲刺推速度再滑
if not getattr(p, "is_sliding", False):
    p.debug_invoke_action("sprint_start")
    for _ in range(20):
        p.add_movement_input(p.get_actor_forward_vector(), 1.0)
        await asyncio.sleep(0.04)
    p.debug_invoke_action("slide")
    for _ in range(4):
        p.add_movement_input(p.get_actor_forward_vector(), 1.0)
        await asyncio.sleep(0.04)
{"is_sliding": getattr(p, "is_sliding", None)}
""")
q.shot("18_slide_apex")

# 跳铲取消：确保滑铲中调 jump
res["slide_cancel"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
# 在平地先落地稳一下，再完整做一遍 冲刺->滑铲->跳铲取消
p.debug_teleport(14800.0, 4000.0, 120.0)
p.debug_set_yaw_pitch(-90.0, 0.0)
await asyncio.sleep(0.6)
p.debug_invoke_action("sprint_start")
for _ in range(25):
    p.add_movement_input(p.get_actor_forward_vector(), 1.0)
    await asyncio.sleep(0.04)
p.debug_invoke_action("slide")
for _ in range(5):
    p.add_movement_input(p.get_actor_forward_vector(), 1.0)
    await asyncio.sleep(0.04)
was_sliding = getattr(p, "is_sliding", None)
p.debug_invoke_action("jump")
await asyncio.sleep(0.15)
v = p.get_velocity()
p.debug_invoke_action("sprint_stop")
await asyncio.sleep(1.2)
{"sliding_before_jump": was_sliding, "sliding_after_jump": getattr(p, "is_sliding", None), "vel_z_after_cancel": round(v.z, 1)}
""")
print("SLIDE CANCEL:", res["slide_cancel"], flush=True)

# 换弹与开火模式处理函数验证
res["reload_mode"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
m0 = p.debug_get_ammo_in_mag()
p.debug_fire_single_shot()
await asyncio.sleep(0.15)
p.debug_fire_single_shot()
await asyncio.sleep(0.15)
m1 = p.debug_get_ammo_in_mag()
p.debug_invoke_action("reload")
await asyncio.sleep(2.8)
m2 = p.debug_get_ammo_in_mag()
p.debug_invoke_action("fire_mode")
await asyncio.sleep(0.1)
return_state = {"m_before": m0, "m_after_2shots": m1, "m_after_reload": m2}
return_state
""")
# 修正上面 return_state 变量直接输出
print("RELOAD:", res["reload_mode"], flush=True)

# 受击方向红弧 + 背包 + 地图截图
rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.debug_teleport(0.0, -16500.0, 3452.0)
p.debug_set_yaw_pitch(90.0, -8.0)
p.debug_invoke_action("damage_arc")
"ok"
""")
q.shot("14_damage_direction")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.toggle_inventory_ui()\n\"x\"")
time.sleep(0.3)
q.shot("15_inventory_bag")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.close_all_ui()\np.toggle_map_ui()\n\"x\"")
time.sleep(0.3)
q.shot("16_tactical_map")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.close_all_ui()\n\"x\"")
# 暂停面板截图 (Esc -> ui_mode 5)
res["pause_ui"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.toggle_pause_ui()
await asyncio.sleep(0.2)
{"ui_mode": p.ui_mode}
""")
q.shot("17_pause_menu")
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.close_all_ui()\n\"x\"")

# 3. 真实击杀 AI + 掉盒 + 搜刮拿取 + 安全箱移入
res["combat_loot"] = rp("""
import unreal, json, re, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
gm = unreal.GameplayStatics.get_game_mode(w)

# 先开 AI tick 找最近的活 AI 传送过去刚枪
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    a.set_actor_tick_enabled(True)
ai_list = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    if not a.is_dead_flag():
        d = (a.get_actor_location() - p.get_actor_location()).size() if hasattr(a.get_actor_location(), 'size') else 0
        l = a.get_actor_location()
        pl = p.get_actor_location()
        dist = ((l.x-pl.x)**2 + (l.y-pl.y)**2 + (l.z-pl.z)**2)**0.5
        ai_list.append((dist, a))
ai_list.sort(key=lambda x: x[0])
ai = ai_list[0][1]
# 找 AI 周围 8m 有无遮挡落点：多试几个角度直到落点与 AI 距离在 5.5~7.5m 且不卡墙
import math
target_pos = None
for ang in range(0, 360, 30):
    rad = math.radians(ang)
    tx = ai.get_actor_location().x + math.cos(rad)*650.0
    ty = ai.get_actor_location().y + math.sin(rad)*650.0
    tz = ai.get_actor_location().z + 10.0
    p.debug_teleport(tx, ty, tz)
    await asyncio.sleep(0.15)
    p_loc = p.get_actor_location()
    actual_d = math.hypot(p_loc.x - ai.get_actor_location().x, p_loc.y - ai.get_actor_location().y)
    if 450.0 < actual_d < 850.0:
        target_pos = p_loc
        break
# 连续射击直至击杀（最多 40 发）
ai_hp_before = round(ai.get_health(), 1)
shots = 0
for i in range(40):
    if ai.is_dead_flag(): break
    al = ai.get_actor_location()
    p.debug_aim_at(al.x, al.y, al.z + 52.0)
    p.debug_fire_single_shot()
    shots += 1
    await asyncio.sleep(0.16)
ai_dead = ai.is_dead_flag()
total_kills_now = gm.last_extract_kills

# 找尸体旁掉落装备包容器
al = ai.get_actor_location()
best_c = None; best_d = 1e9
for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer):
    cl = c.get_actor_location()
    d = ((cl.x-al.x)**2 + (cl.y-al.y)**2 + (cl.z-al.z)**2)**0.5
    if d < best_d:
        best_d = d; best_c = c
corpse_dist_cm = round(best_d, 1)
loot_before_len = len(best_c.get_loot_json()) if best_c else 0
bag_before_ids = re.findall(r'ItemId="([^"]+)"', (p.main_bag.export_text() + p.rig_bag.export_text()))

# 走近尸体箱子打开双栏搜刮界面
p.debug_teleport(best_c.get_actor_location().x - 220.0, best_c.get_actor_location().y, best_c.get_actor_location().z + 40.0)
al2 = best_c.get_actor_location()
p.debug_aim_at(al2.x, al2.y, al2.z + 20.0)
p.open_loot_ui_for(best_c)
await asyncio.sleep(0.4)
ui_loot = p.ui_mode
return_loot = {
    "ai_name": ai.display_name, "ai_hp_before": ai_hp_before, "shots_fired": shots, "ai_dead": ai_dead,
    "raid_kills": total_kills_now, "corpse_c_dist_m": round(corpse_dist_cm/100, 2),
    "corpse_title": best_c.get_container_title(), "loot_json_before_len": loot_before_len,
    "bag_items_before": len(bag_before_ids), "ui_mode_loot": ui_loot
}
return_loot
""")
print("COMBAT LOOT STEP1:", res["combat_loot"], flush=True)
q.shot("12_ai_kill_site")
time.sleep(0.2)
q.shot("13_loot_modal_open")

res["loot_take_safe"] = rp("""
import unreal, re, json, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
# 找当前打开的容器：用距离玩家最近且有物品的容器（尸体箱刚放在玩家前方）
near = None; nd = 1e9
for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer):
    pl = p.get_actor_location(); cl = c.get_actor_location()
    d = ((pl.x-cl.x)**2 + (pl.y-cl.y)**2 + (pl.z-cl.z)**2)**0.5
    if d < nd: nd = d; near = c
len_before = len(near.get_loot_json())
bag_ids_before = re.findall(r'ItemId="([^"]+)"', (p.main_bag.export_text() + p.rig_bag.export_text()))
# 依次尝试拿 0..4 号位里 1 件（物品 0 可能因超重或包满失败则试下标 1）
taken_ok = False
for idx in ("0", "1", "2"):
    hud.test_click_button("take_loot_idx", idx)
    await asyncio.sleep(0.2)
    if len(re.findall(r'ItemId="([^"]+)"', (p.main_bag.export_text() + p.rig_bag.export_text()))) > len(bag_ids_before):
        taken_ok = True
        break
len_after = len(near.get_loot_json())
bag_ids_after = re.findall(r'ItemId="([^"]+)"', (p.main_bag.export_text() + p.rig_bag.export_text()))

# 塞金条进安全箱并移入
safe_before = p.safe_bag.export_text()
p.debug_give_item("L_GOLD_BAR", 1)
await asyncio.sleep(0.15)
uid_gold = ""
for c in (p.main_bag.export_text() + p.rig_bag.export_text()).split("(Uid=")[1:]:
    if 'ItemId="L_GOLD_BAR"' in c:
        uid_gold = c.split(",", 1)[0]; break
hud.test_click_button("sel_bag", uid_gold)
await asyncio.sleep(0.1)
hud.test_click_button("to_safe", "")
await asyncio.sleep(0.2)
safe_after = p.safe_bag.export_text()
p.close_all_ui()
await asyncio.sleep(0.15)
{"bag_taken_delta": len(bag_ids_after) - len(bag_ids_before), "taken_ok": taken_ok,
 "loot_len_before": len_before, "loot_len_after": len_after,
 "gold_in_safe": "L_GOLD_BAR" in safe_after and "L_GOLD_BAR" not in safe_before,
 "ui_after_close": p.ui_mode}
""")
print("LOOT TAKE + SAFE:", res["loot_take_safe"], flush=True)

# 4. 常驻绿烟撤离（东侧公路 E_REG_EAST (15600,0,2)）——AI tick 关掉保 10s 读条不被打断
res["pre_extract_prof"] = rp("""
import unreal, json
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
json.loads(prof.get_summary_json())
""")
set_ai_tick(False)
res["extract_mid"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
p.debug_teleport(15600.0, 0.0, 120.0)
p.debug_set_yaw_pitch(180.0, -5.0)
await asyncio.sleep(3.5)
{"ui_mode": p.ui_mode, "dead": p.is_dead(), "pos": (round(p.get_actor_location().x), round(p.get_actor_location().y), round(p.get_actor_location().z))}
""")
print("EXTRACT MID:", res["extract_mid"], flush=True)
q.shot("20_extract_green_channel")
time.sleep(8.0)
res["extract_end"] = rp("""
import unreal, json
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
gm = unreal.GameplayStatics.get_game_mode(w)
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
{"ui_mode": p.ui_mode, "raid_ended": gm.raid_ended,
 "end_reason": getattr(gm, "end_reason", "na"), "end_title": getattr(gm, "end_title_text", "na"),
 "haul": getattr(gm, "last_haul_value", -1), "safe_val": getattr(gm, "last_safe_value", -1),
 "last_kills": getattr(gm, "last_extract_kills", -1), "dur": getattr(gm, "last_extract_duration", -1),
 "prof_after": json.loads(prof.get_summary_json()), "prof_before": """ + json.dumps(res["pre_extract_prof"]) + """}
""")
with open(r"C:\project\engine\greyline\reports\qa_final_e2e_A.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("EXTRACT END:", json.dumps({k: v for k, v in res["extract_end"].items() if k != "prof_after" and k != "prof_before"}, ensure_ascii=False), flush=True)
pa = res["extract_end"]["prof_after"]; pb = res["pre_extract_prof"]
print("PROF DIFF:", {"extracts": (pb["total_extracts"], pa["total_extracts"]), "kills": (pb["total_kills"], pa["total_kills"]), "stash_items": (pb["stash_items"], pa["stash_items"]), "safe_items": (pb["safe_items"], pa["safe_items"])}, flush=True)
q.shot("21_extract_success")
print("PART_A_DONE", flush=True)
