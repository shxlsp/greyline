import sys, json, time, ctypes
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

user32 = ctypes.windll.user32

def rp(code):
    r = q.run_py(code)
    return json.loads(r) if isinstance(r, str) else r

PARSE = """
import re
def bag_list(bag):
    t = bag.export_text()
    out = []
    for m in re.finditer(r'Uid=([0-9A-Fa-f]+),ItemId="([^"]+)"[^)]*?Stack=(\\d+)?', t):
        pass
    # 按条目切分更稳
    for chunk in t.split('(Uid=')[1:]:
        uid = chunk.split(',', 1)[0]
        mid = re.search(r'ItemId="([^"]+)"', chunk)
        sm = re.search(r'Stack=(\\d+)', chunk)
        out.append((uid, mid.group(1) if mid else '?', int(sm.group(1)) if sm else 1))
    return out
"""

res = {}
ue_pid = 55472
wins = [w for w in wu.enum_top_windows(ue_pid) if "预览" in w["title"]]

# 1. 确认部署状态（已部署则直接用，没部署点 deploy）
before = rp(PARSE + """
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
gm = unreal.GameplayStatics.get_game_mode(w)
if p.lobby_pre_raid:
    hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
    hud.test_click_button("deploy", "")
    await asyncio.sleep(2.5)
    p = unreal.GameplayStatics.get_player_pawn(w, 0)
    gm = unreal.GameplayStatics.get_game_mode(w)
loc = p.get_actor_location()
{
  "ui_mode": p.ui_mode,
  "lobby_pre_raid": p.lobby_pre_raid,
  "raid_started": gm.raid_started,
  "loc": [round(loc.x,1), round(loc.y,1), round(loc.z,1)],
  "hp": p.get_health(),
  "is_dead": p.is_dead(),
  "main_items": [(x[1], x[2]) for x in bag_list(p.main_bag)],
}
""")
print("DEPLOY INFO:", before, flush=True)
res["deploy_info"] = before
q.shot("10_raid_deploy_fp")

# 2. 真实鼠标右键 ADS + 左键射击
if wins:
    hwnd = wins[0]["hwnd"]
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    import struct as st
    rc = ctypes.create_string_buffer(16)
    user32.GetClientRect(hwnd, rc)
    left, top, right, bottom = st.unpack("llll", rc.raw)
    pt = ctypes.create_string_buffer(8)
    st.pack_into("ll", pt, 0, left + (right-left)//2, top + (bottom-top)//2)
    class PT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
    pt = PT(left + (right-left)//2, top + (bottom-top)//2)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    user32.SetCursorPos(pt.x, pt.y)
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(0x0004, 0, 0, 0, 0)
    time.sleep(0.3)
    user32.mouse_event(0x0008, 0, 0, 0, 0)
    time.sleep(1.1)
    q.shot("11_ads_m4a1")
    user32.mouse_event(0x0010, 0, 0, 0, 0)
    time.sleep(0.4)
    print("ADS SHOT TAKEN", flush=True)

# 3. 实战击杀最近 AI
kill_res = rp(PARSE + """
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
containers_before = len(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer))
ais = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI)
ploc = p.get_actor_location()
alive = [a for a in ais if not a.is_dead_flag()]
alive.sort(key=lambda a: (a.get_actor_location().x - ploc.x)**2 + (a.get_actor_location().y - ploc.y)**2)
target = alive[0]
tname = target.display_name
tl = target.get_actor_location()
p.debug_teleport(tl.x, tl.y - 650.0, tl.z + 90.0)
await asyncio.sleep(0.6)
shots = 0
for i in range(60):
    if target.is_dead_flag():
        break
    tl = target.get_actor_location()
    p.debug_aim_at(tl.x, tl.y, tl.z + 45.0)
    p.debug_fire_single_shot()
    shots += 1
    await asyncio.sleep(0.13)
await asyncio.sleep(0.8)
containers_after = len(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer))
# 回到稍远位置拍现场（看尸体盒与击杀播报）
p.debug_teleport(tl.x, tl.y - 620.0, tl.z + 85.0)
p.debug_aim_at(tl.x, tl.y, tl.z + 30.0)
await asyncio.sleep(0.3)
{
  "ai_name": tname,
  "ai_dead": target.is_dead_flag(),
  "ai_hp": round(target.get_health(), 1),
  "shots": shots,
  "containers_before": containers_before,
  "containers_after": containers_after,
  "player_hp": round(p.get_health(), 1)
}
""")
print("KILL RESULT:", kill_res, flush=True)
res["kill"] = kill_res
q.shot("12_ai_kill_site")

# 4. 开箱搜刮双栏面板 + 金条移入安全箱
loot_res = rp(PARSE + """
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
p.debug_open_loot_modal_first()
await asyncio.sleep(0.4)
ui_open = p.ui_mode
title = p.opened_container.get_container_title() if p.opened_container else ""
n_loot = -1
try:
    lj = p.opened_container.get_loot_json() if p.opened_container else ""
except Exception:
    lj = ""
p.debug_give_item("L_GOLD_BAR", 1)
await asyncio.sleep(0.2)
gold_uid = ""
for uid, iid, st in bag_list(p.main_bag):
    if iid == "L_GOLD_BAR":
        gold_uid = uid
        break
moved_safe = False
if gold_uid:
    hud.test_click_button("sel_bag", gold_uid)
    await asyncio.sleep(0.1)
    hud.test_click_button("to_safe", "")
    await asyncio.sleep(0.3)
# 拿一件箱子里第0件物品（测试 take_loot_idx 真实逻辑）
hud.test_click_button("take_loot_idx", "0")
await asyncio.sleep(0.3)
safe_list = bag_list(p.safe_bag)
{
  "ui_mode_opened": ui_open,
  "container_title": title,
  "container_loot_json": (lj[:300] if isinstance(lj, str) else str(lj)),
  "gold_uid_found": bool(gold_uid),
  "safe_items": [(x[1], x[2]) for x in safe_list],
  "gold_in_safe": any(x[1] == "L_GOLD_BAR" for x in safe_list),
  "main_count": len(bag_list(p.main_bag)),
  "rig_count": len(bag_list(p.rig_bag))
}
""")
print("LOOT RESULT:", loot_res, flush=True)
res["loot"] = loot_res
q.shot("13_loot_modal_open")
rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
"closed"
""")

# 5. 受击方向弧 + 打药回血
dmg_res = rp("""
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
hp0 = p.get_health()
p.apply_raw_damage_for_test(40.0)
await asyncio.sleep(0.15)
{"hp_before": round(hp0,1), "hp_after_dmg": round(p.get_health(),1), "dmg_flash": round(p.damage_flash_timer,2), "bleed": p.is_bleeding()}
""")
print("DAMAGE:", dmg_res, flush=True)
q.shot("14_damage_direction")
heal_res = rp(PARSE + """
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
uid = ""
for bag in (p.rig_bag, p.main_bag):
    for u, iid, st in bag_list(bag):
        if iid == "I_MED_IFAK":
            uid = u
            break
    if uid: break
started = p.start_use_med_item_by_uid(uid) if uid else False
await asyncio.sleep(5.0)
{"uid_found": bool(uid), "heal_started": started, "hp_final": round(p.get_health(), 1)}
""")
print("HEAL RESULT:", heal_res, flush=True)
res["damage"] = dmg_res
res["heal"] = heal_res

with open(r"C:\project\engine\greyline\reports\qa_phaseB1_results.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("PHASE_B1_DONE", flush=True)
