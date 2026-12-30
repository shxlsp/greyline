import sys, time, json, csv, glob, os, subprocess
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

res = {}
def rp(code):
    return q.run_py(code)

def fresh_w():
    return "import unreal, json\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0) if w else None\ngm=unreal.GameplayStatics.get_game_mode(w) if w else None\npc=unreal.GameplayStatics.get_player_controller(w,0) if w else None\nhud=pc.get_hud() if pc else None\n"

FRZ = "for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\n"

items = list(csv.DictReader(open(r"C:\project\engine\greyline\data\items.csv", encoding="utf-8-sig")))
heavy_cands = sorted(
    [it for it in items if it["kind"] not in ("Ammo", "Med", "Weapon") and float(it["weight_kg"]) > 0],
    key=lambda it: float(it["weight_kg"]), reverse=True
)[:8]
hc_pairs = [(it["item_id"], float(it["weight_kg"])) for it in heavy_cands]
lx, ly = 13200.0, -15800.0

# 1. 干净 PIE 起跑
try:
    q.stop_pie()
except Exception:
    pass
time.sleep(1.5)
q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
time.sleep(7.0)
pid = int(subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process UnrealEditor | Select-Object -First 1).Id"]).decode().strip())
wins = [w for w in wu.enum_top_windows(pid) if "预览" in w["title"]]
if wins:
    wu.resize_client(wins[0]["hwnd"], 1920, 1080)
    time.sleep(0.5)

# 初始档重置并潜入（默认起装 <35kg）
res["boot"] = rp(fresh_w() + """
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
prof.reset_profile_to_defaults()
prof.save_profile()
hud.test_click_button('deploy', '')
await asyncio.sleep(2.5)
""" + FRZ + "w0 = p.get_carried_weight_kg()\n[gm.raid_started, bool(p.lobby_pre_raid), round(w0, 2), p.ui_mode]\n")
print("BOOT DEPLOY:", res["boot"], flush=True)

# 2. 轻载超重拦截
rp(fresh_w() + f"""
hc = {hc_pairs!r}
for iid, wkg in hc:
    if p.get_carried_weight_kg() > 40.0: break
    for _ in range(4):
        if p.get_carried_weight_kg() > 40.0: break
        p.debug_give_item(iid, 1)
        await asyncio.sleep(0.04)
'added'
""")
res["light_overweight"] = rp(fresh_w() + f"""
import math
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
[round(w1,2), bool(not gm.raid_ended), status_txt, round(best,1)]
""")
print("LIGHT OVERWEIGHT:", res["light_overweight"], flush=True)
q.shot("22_light_overweight_block")

# 3. 点“再行动一局”（身上有枪→自动立即潜入）→ 背包不翻倍 → 轻载撤离成功
rp(fresh_w() + "hud.test_click_button('restart_raid', '')\n'scheduled'")
time.sleep(10.0)
res["restart_with_guns"] = rp(fresh_w() + FRZ + """
w0 = p.get_carried_weight_kg()
[gm.raid_started, bool(p.lobby_pre_raid), round(w0,2), p.ui_mode, str(p.main_bag.export_text()).count('(Uid='), str(p.rig_bag.export_text()).count('(Uid=')]
""")
print("RESTART WITH GUNS:", res["restart_with_guns"], flush=True)
res["light_ok"] = rp(fresh_w() + f"""
import math
ep_l = None; best = 1e12
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineExtractionPoint):
    al = a.get_actor_location(); d = math.hypot(al.x - {lx}, al.y - {ly})
    if d < best: best, ep_l = d, a
loc = ep_l.get_actor_location()
for i in range(50):
    p.debug_teleport(loc.x, loc.y, loc.z + 15.0)
    mc = p.get_component_by_class(unreal.CharacterMovementComponent)
    if mc: mc.velocity = unreal.Vector(0,0,0)
    await asyncio.sleep(0.4)
    if gm.raid_ended: break
[bool(gm.raid_ended), str(gm.end_reason), str(gm.end_title_text), gm.last_safe_value, gm.last_haul_value]
""")
print("LIGHT OK:", res["light_ok"], flush=True)

# 4. 回大厅起装 → 阵亡丢枪 → 点“再行动一局”回大厅（无枪）→ 点“开始行动”自动发新兵套
rp(fresh_w() + "hud.test_click_button('to_lobby', '')\n'scheduled'")
time.sleep(10.0)
res["back_lobby_before_kia"] = rp(fresh_w() + "p.close_all_ui()\n[bool(p.lobby_pre_raid), gm.raid_started]")
res["kia_then_restart"] = rp(fresh_w() + """
hud.test_click_button('deploy', '')
await asyncio.sleep(2.0)
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
p.apply_raw_damage_for_test(999.0)
for i in range(20):
    await asyncio.sleep(0.3)
    if gm.raid_ended: break
[bool(gm.raid_ended), str(gm.end_reason)]
""")
print("KIA BEFORE RESTART:", res["kia_then_restart"], flush=True)
rp(fresh_w() + "hud.test_click_button('restart_raid', '')\n'scheduled'")
time.sleep(10.0)
res["kia_restart_lands"] = rp(fresh_w() + FRZ + """
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
summ = json.loads(prof.get_summary_json())
[bool(p.lobby_pre_raid), bool(gm.raid_started), summ.get('primary1'), summ.get('pistol'), p.ui_mode]
""")
print("KIA RESTART LANDS (expect lobby=True, guns empty):", res["kia_restart_lands"], flush=True)
q.shot("26_lobby_after_kia_no_gun")

res["empty_deploy_auto_kit"] = rp(fresh_w() + FRZ + """
hud.test_click_button('deploy', '')
await asyncio.sleep(2.5)
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
summ = json.loads(prof.get_summary_json())
[gm.raid_started, bool(p.lobby_pre_raid), summ.get('primary1'), summ.get('pistol'), p.debug_get_ammo_in_mag(), round(p.get_carried_weight_kg(),2)]
""")
print("EMPTY DEPLOY AUTO KIT:", res["empty_deploy_auto_kit"], flush=True)

# 5. 靶场移动靶 ON → OFF → ON（峰峰值位移法，不受正弦相位影响）
rp(fresh_w() + "gm.open_range_map()\n'range'")
time.sleep(10.0)
res["range_strafe_on_off_on"] = rp(fresh_w() + """
import math
ds = list(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineTargetDummy))
async def measure_spread():
    samples = []
    for k in range(6):
        samples.append([(d.get_actor_location().x, d.get_actor_location().y) for d in ds])
        await asyncio.sleep(0.3)
    spreads = []
    for i in range(len(ds)):
        xs = [s[i][0] for s in samples]; ys = [s[i][1] for s in samples]
        spreads.append(max(max(xs)-min(xs), max(ys)-min(ys)))
    return spreads
# 默认应为开
s_on1 = await measure_spread()
p.toggle_moving_targets()
await asyncio.sleep(0.3)
s_off = await measure_spread()
p.toggle_moving_targets()
await asyncio.sleep(0.3)
s_on2 = await measure_spread()
p.reset_range_targets()
{'total_dummies': len(ds), 'default_on_moving_over_30cm': sum(1 for x in s_on1 if x > 30.0),
 'after_off_moving_over_5cm': sum(1 for x in s_off if x > 5.0), 'max_spread_off_cm': round(max(s_off) if s_off else 0, 2),
 're_enabled_on_moving_over_30cm': sum(1 for x in s_on2 if x > 30.0), 'infinite_ammo': bool(p.sandbox_infinite_ammo)}
""")
print("RANGE STRAFE ON-OFF-ON:", res["range_strafe_on_off_on"], flush=True)

# 6. 回大厅并恢复干净初始档，核对磁盘文件
rp(fresh_w() + "gm.open_main_map_lobby()\n'lobby'")
time.sleep(10.0)
res["final_clean"] = rp(fresh_w() + """
prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem)
prof.reset_profile_to_defaults()
prof.save_profile()
[unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), bool(p.lobby_pre_raid), json.loads(prof.get_summary_json())]
""")
print("FINAL CLEAN IN MEM:", json.dumps(res["final_clean"], ensure_ascii=False), flush=True)
time.sleep(1.0)

saved_dir = res["final_clean"][0]
profile_files = []
for fp in glob.glob(os.path.join(saved_dir, "**", "*.json"), recursive=True):
    try:
        txt = open(fp, encoding="utf-8").read()
        if ("Credits" in txt or "credits" in txt) and "Primary1WeaponId" in txt or "450000" in txt:
            if "Greyline" in os.path.basename(fp) or "Profile" in fp:
                profile_files.append((fp, txt[:1200]))
    except Exception:
        pass
res["disk_profile_files"] = profile_files
print("DISK PROFILE FILES:", [(x[0], len(x[1])) for x in profile_files], flush=True)

with open(r"C:\project\engine\greyline\reports\qa_final_batch3.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("BATCH3_DONE", flush=True)
