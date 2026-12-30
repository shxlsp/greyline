import sys, time, json, csv, re, traceback
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

res = {}
def rp(code):
    return q.run_py(code)

W = "import unreal, json\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\ngm=unreal.GameplayStatics.get_game_mode(w)\nhud=unreal.GameplayStatics.get_player_controller(w,0).get_hud()\n"
FRZ = "for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\n"

items = list(csv.DictReader(open(r"C:\project\engine\greyline\data\items.csv", encoding="utf-8-sig")))
heavy_cands = sorted(
    [it for it in items if it["kind"] not in ("Ammo", "Med", "Weapon") and float(it["weight_kg"]) > 0],
    key=lambda it: float(it["weight_kg"]), reverse=True
)[:8]
hc_pairs = [(it["item_id"], float(it["weight_kg"])) for it in heavy_cands]
res["heavy_candidates"] = hc_pairs
lx, ly, max_w = 13200.0, -15800.0, 35.0

# 确保在主地图大厅起跑
wname = rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nw.get_name() if w else 'NONE'")
if not isinstance(wname, str) or "L_GreylinePort" not in wname:
    rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_game_mode(w).open_main_map_lobby()\n'nav'")
    time.sleep(8.0)
print("START WORLD:", rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nw.get_name()"), flush=True)

# 1. 轻载超重拦截
try:
    code_over = W + FRZ + f"""
import math
gm.restart_raid_immediate()
await asyncio.sleep(1.5)
p.close_all_ui()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
w0 = p.get_carried_weight_kg()
given_n = 0
hc = {hc_pairs!r}
for iid, wkg in hc:
    if p.get_carried_weight_kg() > {max_w + 4.0}: break
    for _ in range(4):
        if p.get_carried_weight_kg() > {max_w + 4.0}: break
        p.debug_give_item(iid, 1)
        given_n += 1
        await asyncio.sleep(0.04)
w1 = p.get_carried_weight_kg()
ep_l = None
best = 1e12
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineExtractionPoint):
    al = a.get_actor_location()
    d = math.hypot(al.x - {lx}, al.y - {ly})
    if d < best: best, ep_l = d, a
loc = ep_l.get_actor_location()
for i in range(24):
    p.debug_teleport(loc.x, loc.y, loc.z + 15.0)
    mc = p.get_component_by_class(unreal.CharacterMovementComponent)
    if mc: mc.velocity = unreal.Vector(0,0,0)
    await asyncio.sleep(0.5)
    if gm.raid_ended: break
status_txt = ''
try: status_txt = str(ep_l.get_status_text())
except Exception: status_txt = 'n/a'
[round(w0,2), round(w1,2), bool(not gm.raid_ended), bool(gm.raid_ended), status_txt, round(best,1), given_n]
"""
    res["light_overweight"] = rp(code_over)
    print("LIGHT OVERWEIGHT:", res["light_overweight"], flush=True)
    rp(W + f"""
import math
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineExtractionPoint):
    al = a.get_actor_location()
    if math.hypot(al.x - {lx}, al.y - {ly}) < 300.0:
        p.debug_teleport(al.x, al.y, al.z + 15.0)
p.debug_set_yaw_pitch(0.0, 6.0)
'posed'
""")
    time.sleep(0.3)
    q.shot("22_light_overweight_block")
except Exception:
    res["light_over_error"] = traceback.format_exc()
    print("OVER ERR:", res["light_over_error"], flush=True)

# 2. 轻载达标撤离
try:
    code_lok = W + FRZ + f"""
import math
gm.restart_raid_immediate()
await asyncio.sleep(1.5)
p.close_all_ui()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
w0 = p.get_carried_weight_kg()
ep_l = None
best = 1e12
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineExtractionPoint):
    al = a.get_actor_location()
    d = math.hypot(al.x - {lx}, al.y - {ly})
    if d < best: best, ep_l = d, a
loc = ep_l.get_actor_location()
for i in range(45):
    p.debug_teleport(loc.x, loc.y, loc.z + 15.0)
    mc = p.get_component_by_class(unreal.CharacterMovementComponent)
    if mc: mc.velocity = unreal.Vector(0,0,0)
    await asyncio.sleep(0.4)
    if gm.raid_ended: break
[round(w0,2), bool(gm.raid_ended), str(gm.end_reason), str(gm.end_title_text), gm.last_safe_value, gm.last_haul_value]
"""
    res["light_ok"] = rp(code_lok)
    print("LIGHT OK:", res["light_ok"], flush=True)
    q.shot("22b_light_extract_success")
except Exception:
    res["light_ok_error"] = traceback.format_exc()
    print("LIGHT OK ERR:", res["light_ok_error"], flush=True)

# 3. 胜利结算页“再行动一局”按钮
try:
    res["restart_after_win"] = rp(W + """
hud.test_click_button('restart_raid', '')
await asyncio.sleep(2.0)
ui1 = p.ui_mode
lobby1 = p.lobby_pre_raid
rs1 = gm.raid_started
cnt1 = str(p.main_bag.export_text()).count('(Uid=') + str(p.rig_bag.export_text()).count('(Uid=')
await asyncio.sleep(1.5)
cnt2 = str(p.main_bag.export_text()).count('(Uid=') + str(p.rig_bag.export_text()).count('(Uid=')
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
[ui1, bool(lobby1), bool(rs1), cnt1, cnt2]
""")
    print("RESTART AFTER WIN:", res["restart_after_win"], flush=True)
except Exception:
    res["restart_win_error"] = traceback.format_exc()

# 4. 阵亡惩罚 + 安全箱金条保留 + KIA 生涯击杀累加
try:
    res["kia_penalty"] = rp(W + FRZ + """
import math, re
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
before = json.loads(prof.get_summary_json())
p.debug_give_item('L_GOLD_BAR', 1)
await asyncio.sleep(0.2)
gold_uid = None
for seg in str(p.main_bag.export_text()).split('(Uid=')[1:]:
    seg_uid = seg.split(',')[0]
    if 'L_GOLD_BAR' in seg:
        gold_uid = seg_uid; break
if gold_uid:
    hud.test_click_button('sel_bag', gold_uid)
    await asyncio.sleep(0.1)
    hud.test_click_button('to_safe', '')
    await asyncio.sleep(0.2)
p.debug_give_item('L_GOLD_BAR', 1)
await asyncio.sleep(0.2)
safe_gold_before = str(p.safe_bag.export_text()).count('L_GOLD_BAR')
main_gold_before = str(p.main_bag.export_text()).count('L_GOLD_BAR')
ai_list = []
pl = p.get_actor_location()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    if not a.is_dead_flag():
        l = a.get_actor_location()
        ai_list.append((math.hypot(l.x-pl.x, l.y-pl.y), a))
ai_list.sort(key=lambda x: x[0])
ai = ai_list[0][1]
for ang in range(0, 360, 20):
    rad = math.radians(ang)
    p.debug_teleport(ai.get_actor_location().x + math.cos(rad)*600.0, ai.get_actor_location().y + math.sin(rad)*600.0, ai.get_actor_location().z + 10.0)
    await asyncio.sleep(0.1)
    l1 = p.get_actor_location(); l2 = ai.get_actor_location()
    if 420.0 < math.hypot(l1.x-l2.x, l1.y-l2.y) < 800.0 and abs(l1.z-l2.z) < 200.0:
        break
for i in range(30):
    if ai.is_dead_flag(): break
    al = ai.get_actor_location()
    p.debug_aim_at(al.x, al.y, al.z + 52.0)
    p.debug_fire_single_shot()
    await asyncio.sleep(0.16)
killed_ok = ai.is_dead_flag()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
p.apply_raw_damage_for_test(999.0)
for i in range(20):
    await asyncio.sleep(0.4)
    if gm.raid_ended: break
after = json.loads(prof.get_summary_json())
[bool(killed_ok), bool(gm.raid_ended), str(gm.end_reason), str(gm.end_title_text), p.ui_mode, bool(p.is_dead()),
 safe_gold_before, main_gold_before, str(p.safe_bag.export_text()).count('L_GOLD_BAR'), str(p.main_bag.export_text()).count('L_GOLD_BAR'),
 gm.last_haul_value, gm.last_safe_value, before.get('total_kills'), after.get('total_kills'), after]
""")
    print("KIA PENALTY:", json.dumps(res["kia_penalty"], ensure_ascii=False), flush=True)
    q.shot("25_death_kia_result")
    res["restart_after_kia"] = rp(W + """
hud.test_click_button('restart_raid', '')
await asyncio.sleep(2.0)
[bool(p.lobby_pre_raid), bool(gm.raid_started), p.ui_mode, bool(gm.raid_ended)]
""")
    print("RESTART AFTER KIA:", res["restart_after_kia"], flush=True)
except Exception:
    res["kia_error"] = traceback.format_exc()
    print("KIA ERR:", res["kia_error"], flush=True)

# 5. 靶场闭环（从大厅点“靶场试枪”按钮）
try:
    rp(W + """
if p.lobby_pre_raid is False:
    gm.open_main_map_lobby()
'nav'
""")
    time.sleep(8.0)
    res["range_nav_btn"] = rp("import unreal, json\n"
        "w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "p=unreal.GameplayStatics.get_player_pawn(w,0)\n"
        "gm=unreal.GameplayStatics.get_game_mode(w)\n"
        "hud=unreal.GameplayStatics.get_player_controller(w,0).get_hud()\n"
        "lb = bool(p.lobby_pre_raid)\n"
        "hud.test_click_button('go_range', '')\n"
        "await asyncio.sleep(6.0)\n"
        "w2=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "gm2=unreal.GameplayStatics.get_game_mode(w2)\n"
        "wname = w2.get_name() if w2 else 'NONE'\n"
        "if 'Range' not in wname:\n"
        "    gm2.open_range_map()\n"
        "    await asyncio.sleep(7.0)\n"
        "[lb, wname]"
    )
    time.sleep(2.0)
    res["range_check"] = rp("import unreal, json\n"
        "w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "p=unreal.GameplayStatics.get_player_pawn(w,0)\n"
        "infs = None\n"
        "for attr in ('sandbox_infinite_ammo', 'bSandboxInfiniteAmmo'):\n"
        "    try:\n"
        "        infs = getattr(p, attr) if attr == 'sandbox_infinite_ammo' else p.get_editor_property(attr)\n"
        "        break\n"
        "    except Exception: pass\n"
        "dummies = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineTargetDummy)\n"
        "[w.get_name(), infs, len(dummies), p.get_health(), p.ui_mode, bool(p.lobby_pre_raid)]"
    )
    print("RANGE CHECK:", res["range_check"], flush=True)

    # 切枪序列：用 hidden 反射属性找当前未隐藏武器名 + 弹匣数；同时每把开 1 枪验弹匣消耗
    res["range_guns"] = rp("import unreal, json\n"
        "w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "p=unreal.GameplayStatics.get_player_pawn(w,0)\n"
        "seq=[]\n"
        "for i in range(7):\n"
        "    vis=[]\n"
        "    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineWeapon):\n"
        "        try:\n"
        "            if not bool(a.get_editor_property('hidden')): vis.append(a)\n"
        "        except Exception: pass\n"
        "    m0 = p.debug_get_ammo_in_mag()\n"
        "    p.debug_fire_single_shot()\n"
        "    await asyncio.sleep(0.2)\n"
        "    m1 = p.debug_get_ammo_in_mag()\n"
        "    p.debug_invoke_action('reload')\n"
        "    await asyncio.sleep(0.2)\n"
        "    seq.append({'vis_gun_actors': len(vis), 'mag_before': m0, 'mag_after_1shot': m1})\n"
        "    p.debug_invoke_action('cycle_gun')\n"
        "    await asyncio.sleep(0.4)\n"
        "seq"
    )
    print("RANGE GUNS:", res["range_guns"], flush=True)

    res["range_moving"] = rp("import unreal, math\n"
        "w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "p=unreal.GameplayStatics.get_player_pawn(w,0)\n"
        "ds = list(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineTargetDummy))\n"
        "p.toggle_moving_targets()\n"
        "await asyncio.sleep(0.3)\n"
        "pos0 = [(d.get_actor_location().x, d.get_actor_location().y) for d in ds]\n"
        "await asyncio.sleep(1.6)\n"
        "pos1 = [(d.get_actor_location().x, d.get_actor_location().y) for d in ds]\n"
        "moved = sum(1 for a,b in zip(pos0,pos1) if math.hypot(a[0]-b[0], a[1]-b[1]) > 3.0)\n"
        "[moved, len(ds)]"
    )
    print("RANGE MOVING:", res["range_moving"], flush=True)

    # 重置靶子恢复满血，切枪并用 ADS 拍靶场图（瞄准 7 把枪池中的中远程代表：直接循环并靠截图展示枪名高亮条）
    rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.reset_range_targets()\np.close_all_ui()\n'ok'")
    time.sleep(0.5)
    res["range_ads_shoot"] = rp("import unreal\n"
        "w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "p=unreal.GameplayStatics.get_player_pawn(w,0)\n"
        "ds = list(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineTargetDummy))\n"
        "pl = p.get_actor_location()\n"
        "ds.sort(key=lambda d: math.hypot(d.get_actor_location().x-pl.x, d.get_actor_location().y-pl.y)) if False else None\n"
        "import math\n"
        "ds.sort(key=lambda d: math.hypot(d.get_actor_location().x-pl.x, d.get_actor_location().y-pl.y))\n"
        "near_d = ds[0] if ds else None\n"
        "if near_d:\n"
        "    dl = near_d.get_actor_location()\n"
        "    p.debug_teleport(dl.x - 650.0, dl.y, dl.z + 50.0)\n"
        "    await asyncio.sleep(0.2)\n"
        "p.debug_set_ads_for_test(True)\n"
        "for i in range(20):\n"
        "    await asyncio.sleep(0.3)\n"
        "    if p.debug_get_ads_alpha() >= 0.95: break\n"
        "ammo0 = p.debug_get_ammo_in_mag()\n"
        "for s in range(3):\n"
        "    dl = near_d.get_actor_location() if near_d else p.get_actor_location()\n"
        "    p.debug_aim_at(dl.x, dl.y, dl.z + 15.0)\n"
        "    p.debug_fire_single_shot()\n"
        "    await asyncio.sleep(0.35)\n"
        "ammo1 = p.debug_get_ammo_in_mag()\n"
        "[round(p.debug_get_ads_alpha(),3), ammo0, ammo1]"
    )
    print("RANGE ADS SHOOT:", res["range_ads_shoot"], flush=True)
    q.shot("23_range_sandbox_ads")
    rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.debug_set_ads_for_test(False)\np.close_all_ui()\n'ok'")
    time.sleep(1.2)
    q.shot("23_range_sandbox")

    # 回大厅并恢复干净初始档
    rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_game_mode(w).open_main_map_lobby()\n'returning'")
    time.sleep(8.0)
    res["clean_profile_reset"] = rp("import unreal, json\n"
        "w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
        "p=unreal.GameplayStatics.get_player_pawn(w,0)\n"
        "prof=unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)\n"
        "prof.reset_profile_to_defaults()\n"
        "prof.save_profile()\n"
        "[bool(p.lobby_pre_raid), json.loads(prof.get_summary_json())]"
    )
    print("CLEAN PROFILE:", json.dumps(res["clean_profile_reset"], ensure_ascii=False), flush=True)
except Exception:
    res["part2_error"] = traceback.format_exc()
    print("PART2 ERROR:", res["part2_error"], flush=True)

with open(r"C:\project\engine\greyline\reports\qa_final_batch2b.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("BATCH2B_DONE", flush=True)
