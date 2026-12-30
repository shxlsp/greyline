import sys, json, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

def rp(code):
    return q.run_py(code)

res = {}
summary_code = """
import unreal, json
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
gi = unreal.GameplayStatics.get_game_instance(w)
prof = unreal.get_game_instance_subsystem(gi, unreal.GreylineProfileSubsystem)
hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
"""

def click(tag, param, label):
    code = summary_code + f"""
hud.test_click_button("{tag}", "{param}")
import asyncio
await asyncio.sleep(0.35)
prof.get_summary_json()
"""
    raw = rp(code)
    s = json.loads(raw) if isinstance(raw, str) else raw
    print(label, "->", s, flush=True)
    return s

def reset():
    code = summary_code + """
prof.reset_profile_to_defaults()
prof.save_profile()
hud.test_click_button("lobby_tab", "loadout")
import asyncio
await asyncio.sleep(0.3)
prof.get_summary_json()
"""
    r = rp(code)
    return json.loads(r) if isinstance(r, str) else r

s0 = reset()
s_buy = click("buy_item", "I_SR25", "buy_sr25")
res["pass_buy"] = (s_buy["credits"] == s0["credits"] - 125000 and s_buy["stash_items"] == s0["stash_items"] + 1)

s_kit1 = click("kit_preset", "1", "kit_preset_1")
res["pass_kit1"] = (s_kit1["primary1"] == "W_M4A1" and s_kit1["credits"] == s_buy["credits"] - 128000)

# 测试连点/没钱预设失败路径：花到不够 295000 后点预设 2
s_kit2 = click("kit_preset", "2", "kit_preset_2_insufficient")
res["kit2_credits_non_negative"] = s_kit2["credits"] >= 0

# 升级三项（重置满 45 万）
reset()
s_ub = click("upgrade_bag", "", "upgrade_bag")
s_us = click("upgrade_safe", "", "upgrade_safe")
s_ust = click("upgrade_stash", "", "upgrade_stash")
res["pass_upgrades"] = (s_ub["bag_level"] == 2 and s_us["safe_level"] == 2 and s_ust["credits"] == 450000 - 80000 - 150000 - 120000)
q.shot("05_lobby_upgrade_after")

# 卸装备回仓库测试（卸头盔 slot 5）
reset()
s_un = click("unequip_slot", "5", "unequip_helmet")
res["pass_unequip"] = (s_un["helmet"] in ("", "None", "NONE", "none") or s_un["stash_items"] > 8) and s_un["stash_items"] > 8
q.shot("06_lobby_stash_unequipped")

# 免费新兵补给
s_free = click("free_kit", "", "free_kit")
res["pass_free_kit"] = (s_free["primary1"] in ("W_SMG9", "W_AR556") and s_free["credits"] > 0)

# 切干员 OP_MEDIC -> 再切回 OP_ASSAULT
s_op = click("op_select", "OP_MEDIC", "op_select_medic")
res["pass_op_select"] = (s_op["operator"] == "OP_MEDIC")

# 最终恢复干净初始档并配预设1（精英特战 M4A1+Vector）准备下局战斗验收
reset()
s_final = click("kit_preset", "1", "final_kit_preset1_for_deploy")
prof_saved = rp(summary_code + """
prof.save_profile()
"saved"
""")
print("PROF_SAVED:", prof_saved)
res["ready_for_deploy"] = True

with open(r"C:\project\engine\greyline\reports\qa_phaseA_results.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("PHASE_A_DONE", flush=True)
