# Greyline 测试报告 · pie

- 运行 ID：20261227_213422
- 开始时间：2026-12-27T21:34:22
- 耗时：252.651 s
- 结论：通过（12/12）
- 存档已还原：True

## 用例明细

- [✓] **C1 大厅难度切换/门票拦截扣费/画面设置**（10.462s）：{"settings_ok": true, "s1": 1.5, "f1": 105.0, "vol05": 0.5, "secret_enter_ok": true, "cr_after_secret_fee": 400000, "diff_disp": "机密行动", "poor_blocked_ok": true, "notice": "入场费 50000 哈夫币，当前余额 20000 哈夫币，无法进入 机密行动"}
- [✓] **C2 改枪购买安装卸下与非叠加生效**（4.036s）：{"buy_ok": true, "att1": ["AT_OPT_3X", "AT_MAG_EXT556", "AT_MUZ_SUPP"], "mag_once": 45, "mag_twice": 45, "zoom": 2.375, "silenced": true, "attach_meshes": 6, "net_red_replace_cost": 0, "remove_ok": true, "readd_ok": true}
- [✓] **C3 滑铲跳铲机动自测与6干员技能**（34.68s）：{"mobility_json": {"sliding_triggered": true, "speed_before_slide": 700.0, "slide_speed_peak": 980.0, "jump_cancel_was_sliding": true, "jump_cancel_after_sliding": false, "vel_z_after_jump": 449.7, "is_falling_airborne": true, "rise_cm_after_jump": 4.0}, "mob_ok": true, "operators": {"OP_ASSAULT": [true, 18.0, 20.0, "健康"], "OP_MEDIC": [true, 16.0, 22.0, "健康"], "OP_RECON": [true, 20.0, 20.0, "健康"], "OP_ENGINEER": [true, 22.0, 24.0, "健康"], "OP_SUPPORT": [true, 20.0, 24.0, "肾上腺素加速 20s / 换弹强化 15s / 减伤 15s"], "OP_SHADOW": [true, 24.0, 26.0, "潜行·脚步无声"]}}
- [✓] **C4 钥匙房真实刷卡扣次与房内物资**（10.766s）：{"nocard_ok": true, "hint_nocard": "缺少门禁卡：变电密钥室（商店可购买对应密钥卡）", "prompt_card": "[F] 刷卡开启：行政密钥室（本卡剩余 5 次）", "dur_flow": [5.0, 4.0, 4.0], "unlocked": true, "boxes_near": 4, "box_items": 19, "taken": 40, "loot_boxes_left": 4, "_kr": {"door": [13370, 8420, -2.9802322387695312e-05], "inside": [13200, 8860, -2.9802322387695312e-05]}}
- [✓] **C5 空投100%大红开箱**（11.572s）：{"spawn_ok": true, "airdrop_landed": true, "ui_mode": 3, "hint": "[F] 开启空投补给箱", "box_item_count": 6, "red_in_crate": ["L_MATRIX:超算核心", "L_MATRIX:超算核心", "L_FABERGE:皇家珐琅彩蛋"]}
- [✓] **C6 曼德尔加密破译领取L_CORE**（10.692s）：{"start_hint": "[F] 开始破译曼德尔加密匣（需 25 秒，期间全图播报并引来附近敌人）", "started_ok": true, "finished_ok": true, "claimed": true, "core_acquired": true, "core_grid": [3, 3]}
- [✓] **C7 5类撤离与付费/丢包条件实跑**（28.911s）：{"enabled_kinds": ["DropBackpack", "Paid", "Regular", "Switch", "Weight"], "kinds_ok": true, "drop_status": "丢包撤离：需先清空主背包（Tab 打开丢弃或转移物品，胸挂保留）", "drop_ok": true, "paid_poor_status": "付费撤离：哈夫币不足（需 25000）", "paid_poor_ok": true, "paid_win_ok": true, "credits_after_paid": 75000}
- [✓] **C8 T换弹种/针剂状态/Esc菜单/I检视大红**（14.367s）：{"ammo_flow": ["A556_T3", "A556_T5"], "ammo_ok": true, "hint_t": "切换弹种：A556_T5", "stim_status1": "肾上腺素加速 29s", "stim_status2": "肾上腺素加速 27s / 换弹强化 24s", "stim_ok": true, "esc_ok": true, "inspect_timer": 5.0, "inspect_item": "L_HEART", "inspect_ok": true}
- [✓] **C9 右键快捷转移不丢弃与特勤处升级**（15.983s）：{"inbag_right_ok": true, "um2": true, "uid_moved_to_safe": true, "upg_ok": true, "bag_lv": [1, 2], "bag_cost_next": [80000, 180000], "hp": [100.0, 105.0], "training_lv": 1}
- [✓] **C10 靶场21枪池遍历与新枪配件外观**（14.995s）：{"is_range": true, "distinct_guns": 21, "seen": ["W_AR556", "W_M4A1", "W_AK762", "W_VECTOR", "W_SR25", "W_SMG9", "W_P92", "W_SCAR17", "W_ASVAL", "W_AUG", "W_AK74U", "W_MP5", "W_P90", "W_UMP45", "W_M870", "W_S12K", "W_AWM338", "W_SVD", "W_MK14", "W_G18", "W_DEAGLE"], "first7_ok": true, "mag_in_full_checks": [23, 23], "range_fixed_activities_absent": true, "preview_gun": "W_AWM338", "preview_parts": 5, "shot_fired": true}
- [✓] **C11 经典搜刮击杀常规撤离回归与图鉴解锁**（21.227s）：{"classic_search_ok": true, "loot_taken": 3, "loot_searched_count": 1, "extract_end_ok": true, "end_reason": "EXTRACT_SUCCESS", "end_title": "撤离成功 · 经 东侧公路绿烟撤离 脱离灰港", "last_haul_value": 377983, "raids_delta": [0, 1], "extracts_delta": [0, 1], "red_codex_delta": [0, 2, ["L_EAGLE", "L_LION"]], "items_in_stash_or_safe": true, "history_len": 1, "total_kills": 1, "ai_killed_in_test": true}
- [✓] **C12 仓库右键防误卖大红与分页实测**（3.582s）：{"red_in_stash_found": 1, "red_ids_in_stash": ["L_EAGLE"], "red_right_click_protected": true, "credits_unchanged": true}

## 截图

- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\01_lobby_insufficient_banner.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\01b_lobby_loadout_normal.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\02b_raid_weapon_attachments.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\02a_lobby_gunsmith_page.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\01_ingame_minimap_guide.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\01_ingame_minimap_guide_final.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\06a_keyroom_door_open.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\06b_keyroom_inside_loot.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\07_airdrop_red_loot.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\06c_cipher_station_scene.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\07b_paid_extract_settlement.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\08_inspect_red.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\05_ingame_esc_menu.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\04_lobby_upgrade5.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\09_range_new_gun_attachments.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\11_classic_extract_settlement.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\03_lobby_archive_codex.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\04b_lobby_upgrade5_clean.png
- C:\project\engine\greyline\reports\test_runs\20261227_213422\shots\03b_lobby_archive_clean.png