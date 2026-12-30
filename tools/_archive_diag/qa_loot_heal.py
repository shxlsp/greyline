import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

def rp(code):
    r = q.run_py(code)
    if isinstance(r, str):
        try: return json.loads(r)
        except Exception: return r
    return r

PARSE = """
import re
def bag_list(bag):
    t = bag.export_text()
    out = []
    for chunk in t.split('(Uid=')[1:]:
        uid = chunk.split(',', 1)[0]
        mid = re.search(r'ItemId="([^"]+)"', chunk)
        sm = re.search(r'Stack=(\\d+)', chunk)
        out.append((uid, mid.group(1) if mid else '?', int(sm.group(1)) if sm else 1))
    return out
"""

res = {}
loot_res = rp(PARSE + """
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
# 先腾空间：丢弃主背包中前 8 件弹药/杂物
dropped = 0
for k in range(8):
    mb = bag_list(p.main_bag)
    if len(mb) <= 12: break
    hud.test_click_button("sel_bag", mb[-1][0])
    await asyncio.sleep(0.05)
    hud.test_click_button("drop_sel", "")
    await asyncio.sleep(0.08)
    dropped += 1

# 找刚击杀的守备兵装备包（找 Loot 容器里装备包标题，找不到找最近的非空容器）
containers = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer)
ploc = p.get_actor_location()
target_c = None
for c in containers:
    if "装备包" in c.get_container_title():
        target_c = c; break
if not target_c:
    containers.sort(key=lambda c: (c.get_actor_location().x-ploc.x)**2 + (c.get_actor_location().y-ploc.y)**2)
    target_c = containers[0]

# 走到容器旁并打开（OpenLootUIFor 只是开 UI，容器本身有物品即可）
title = target_c.get_container_title()
lj0 = target_c.get_loot_json()
p.open_loot_ui_for(target_c)
await asyncio.sleep(0.4)
ui_open = p.ui_mode
n_before = len(bag_list(p.main_bag)) + len(bag_list(p.rig_bag))
hud.test_click_button("take_loot_idx", "0")
await asyncio.sleep(0.25)
hud.test_click_button("take_loot_idx", "0")
await asyncio.sleep(0.25)
n_after_take = len(bag_list(p.main_bag)) + len(bag_list(p.rig_bag))
lj1 = target_c.get_loot_json()
{"ui_open": ui_open, "title": title, "n_before": n_before, "n_after": n_after_take, "lj0_len": len(lj0), "lj1_len": len(lj1), "dropped": dropped, "main_left": len(bag_list(p.main_bag)), "rig_left": len(bag_list(p.rig_bag))}
""")
print("LOOT TAKE:", loot_res, flush=True)
res["loot_take"] = loot_res
q.shot("13_loot_modal_open")

safe_res = rp(PARSE + """
import asyncio, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
p.close_all_ui()
p.debug_give_item("L_GOLD_BAR", 1)
await asyncio.sleep(0.2)
gold_uid = ""
for uid, iid, st in bag_list(p.main_bag):
    if iid == "L_GOLD_BAR":
        gold_uid = uid
        break
if gold_uid:
    hud.test_click_button("sel_bag", gold_uid)
    await asyncio.sleep(0.1)
    hud.test_click_button("to_safe", "")
await asyncio.sleep(0.3)
safe_ids = [x[1] for x in bag_list(p.safe_bag)]
{"gold_uid_found": bool(gold_uid), "gold_in_safe": "L_GOLD_BAR" in safe_ids, "safe_ids": safe_ids}
""")
print("SAFE BOX:", safe_res, flush=True)
res["safe_box"] = safe_res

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
await asyncio.sleep(5.5)
{"uid_found": bool(uid), "heal_started": started, "hp_final": round(p.get_health(), 1)}
""")
print("HEAL RESULT:", heal_res, flush=True)
res["damage"] = dmg_res
res["heal"] = heal_res

with open(r"C:\project\engine\greyline\reports\qa_loot_heal.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("LOOT_HEAL_DONE", flush=True)
