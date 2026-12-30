import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

def rp(code):
    r = q.run_py(code)
    return json.loads(r) if isinstance(r, str) else r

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
# 找最近的一个物资容器并走到跟前打开
containers = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer)
ploc = p.get_actor_location()
containers.sort(key=lambda c: (c.get_actor_location().x-ploc.x)**2 + (c.get_actor_location().y-ploc.y)**2)
c = containers[0]
cl = c.get_actor_location()
p.debug_teleport(cl.x, cl.y - 120.0, cl.z + 50.0)
await asyncio.sleep(0.5)
title = c.get_container_title()
loot_json = c.get_loot_json()
n_before_items = len(bag_list(p.main_bag)) + len(bag_list(p.rig_bag))
p.open_loot_ui_for(c)
await asyncio.sleep(0.4)
ui_open = p.ui_mode
# 拿取箱子里第 0 项与第 1 项（真实 HUD 动作走 OpenedContainer 成员）
hud.test_click_button("take_loot_idx", "0")
await asyncio.sleep(0.2)
hud.test_click_button("take_loot_idx", "0")
await asyncio.sleep(0.3)
n_after_take = len(bag_list(p.main_bag)) + len(bag_list(p.rig_bag))
# 移入安全箱测试（先给金条，选中并移入安全箱）
p.close_all_ui()
p.debug_give_item("L_GOLD_BAR", 1)
await asyncio.sleep(0.2)
gold_uid = ""
for uid, iid, st in bag_list(p.main_bag):
    if iid == "L_GOLD_BAR":
        gold_uid = uid
        break
move_ret = p.move_selected_bag_item_to_safe() if False else False
hud.test_click_button("sel_bag", gold_uid)
await asyncio.sleep(0.1)
hud.test_click_button("to_safe", "")
await asyncio.sleep(0.3)
safe_ids = [x[1] for x in bag_list(p.safe_bag)]
{
  "container_title": title,
  "loot_json_len": len(loot_json) if isinstance(loot_json, str) else -1,
  "ui_mode_when_open": ui_open,
  "bag_items_before_take": n_before_items,
  "bag_items_after_take": n_after_take,
  "took_something": n_after_take > n_before_items,
  "gold_uid_found": bool(gold_uid),
  "gold_in_safe": "L_GOLD_BAR" in safe_ids,
  "safe_ids": safe_ids[:10]
}
""")
print("LOOT RESULT:", loot_res, flush=True)
res["loot"] = loot_res
# 重开面板截图（展示真实双栏搜刮界面）
rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
containers = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer)
ploc = p.get_actor_location()
containers.sort(key=lambda c: (c.get_actor_location().x-ploc.x)**2 + (c.get_actor_location().y-ploc.y)**2)
p.open_loot_ui_for(containers[0])
"ok"
""")
rp("""
import asyncio, unreal
await asyncio.sleep(0.3)
"ok"
""")
q.shot("13_loot_modal_open")
rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
"closed"
""")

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

with open(r"C:\project\engine\greyline\reports\qa_phaseB1_rest.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("B1_REST_DONE", flush=True)
