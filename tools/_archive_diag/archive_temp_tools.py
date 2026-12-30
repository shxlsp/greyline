import os, shutil, glob, json

proj = r"C:\project\engine\greyline"
arch_tools = os.path.join(proj, "tools", "_archive_diag")
arch_shots = os.path.join(proj, "reports", "screenshots", "archive_diag")
os.makedirs(arch_tools, exist_ok=True)
os.makedirs(arch_shots, exist_ok=True)

# 保留的核心工程工具
keep = {
    "build_ue.ps1", "invoke_ue.ps1", "build_maps.py", "PatchBacktracer.cs", "PatchBacktracer.exe",
    "launch_ue_patch.py", "close_editor_win.py", "run_build.py", "qa_lib.py", "ue_mcp.py",
    "validate_data.py", "economy_sim.py", "win_util.py", "capture_window_shot.ps1",
    "run_unit_tests_final.py", "start_editor_mcp.ps1", "preflight_check.ps1", "local_env.ps1",
    "gen_all_assets.py", "gen_m1_assets.py", "install_msvc_toolchain.ps1",
    "qa_final_batch1.py", "qa_final_batch2a.py", "qa_final_batch2b.py", "qa_final_batch3.py",
    "qa_final_e2e_A.py", "qa_final_mobility.py", "write_bat_clean.py",
}

moved_tools = 0
for p in list(glob.glob(os.path.join(proj, "tools", "*"))):
    b = os.path.basename(p)
    if not os.path.isfile(p) or b in keep:
        continue
    ext = os.path.splitext(b)[1].lower()
    if ext in (".py", ".ps1", ".cs") or b.startswith("_"):
        try:
            shutil.move(p, os.path.join(arch_tools, b))
            moved_tools += 1
        except Exception as e:
            print("skip move", b, e)

# 归档临时诊断截图与旧中间版截图，保留干净终版截图
keep_shots = {
    "00_standalone_launcher_game.png",
    "01_lobby_loadout.png", "02_lobby_shop.png", "03_lobby_upgrade.png", "04_lobby_stash.png",
    "05_lobby_upgrade_after.png", "06_lobby_stash_unequipped.png",
    "10_raid_deploy_fp.png", "11_ads_m4a1.png", "12_ai_kill_site.png", "13_loot_modal_open.png",
    "14_damage_direction.png", "15_inventory_bag.png", "16_tactical_map.png", "17_pause_menu.png",
    "17_heal_in_progress.png", "18_slide_apex.png", "19_skill_smoke_and_nade.png",
    "20_extract_green_channel.png", "20b_switch_extract_channel.png",
    "21_extract_success.png", "21b_switch_extract_success.png",
    "22_light_overweight_block.png", "22b_light_extract_success.png",
    "23_range_sandbox.png", "23_range_sandbox_ads.png",
    "25_death_kia_result.png", "26_lobby_after_kia_no_gun.png",
}
moved_shots = 0
for p in list(glob.glob(os.path.join(proj, "reports", "screenshots", "final", "*.png"))):
    b = os.path.basename(p)
    if b in keep_shots:
        continue
    try:
        shutil.move(p, os.path.join(arch_shots, b))
        moved_shots += 1
    except Exception as e:
        pass

# 删除几个 0 字节/无效旧 exe 编译产物 Greyline.exe 避免误导用户双击（用 Python os.remove，只针对确认弃用的 Binaries 文件）
# 不删除 .exe（保留编译产物不破坏目录结构），仅在报告中明确不要用 Binaries 下的 exe，用一键 bat。

print(f"Archived {moved_tools} diagnostic scripts, {moved_shots} non-final screenshots.")
print("Clean shots in final dir:", sorted(os.path.basename(x) for x in glob.glob(os.path.join(proj, 'reports', 'screenshots', 'final', '*.png'))))
prof_txt = open(os.path.join(proj, "Saved", "GreylineProfile.json"), encoding="utf-8").read()
j = json.loads(prof_txt)
print("Final profile check:", j["credits"], len(j["stash"]), len(j["safe"]), j["total_extracts"], j["total_kills"])
