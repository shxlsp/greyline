# Greyline 测试报告 · pie

- 运行 ID：20261227_203808
- 开始时间：2026-12-27T20:38:08
- 耗时：166.741 s
- 结论：存在失败（2/15）
- 存档已还原：True

## 用例明细

- [✗] **C1 大厅难度切换/门票拦截扣费/画面设置**（10.45s）：{"settings_ok": false, "s1": 1.0, "f1": 105.0, "secret_enter_ok": true, "cr_after_secret_fee": 400000, "diff_disp": "机密行动", "poor_blocked_ok": true, "notice": "入场费 50000 哈夫币，当前余额 20000 哈夫币，无法进入 机密行动"}
- [✗] **C2 改枪购买安装卸下与非叠加生效**（3.106s）：异常：  File "<script>", line 99, in <module>
- [✓] **C3 滑铲跳铲机动自测与6干员技能**（39.985s）：{"mobility_json": {"sliding_triggered": true, "speed_before_slide": 700.0, "slide_speed_peak": 980.0, "jump_cancel_was_sliding": true, "jump_cancel_after_sliding": false, "vel_z_after_jump": 449.5, "is_falling_airborne": true, "rise_cm_after_jump": 4.3}, "mob_ok": true, "operators": {"OP_ASSAULT": [true, 18.0, 20.0, "健康"], "OP_MEDIC": [true, 16.0, 22.0, "健康"], "OP_RECON": [true, 20.0, 20.0, "健康"], "OP_ENGINEER": [true, 22.0, 24.0, "健康"], "OP_SUPPORT": [true, 20.0, 24.0, "肾上腺素加速 20s / 换弹强化 15s / 减伤 15s"], "OP_SHADOW": [true, 24.0, 26.0, "潜行·脚步无声"]}}
- [✗] **截图步骤 
{W}
# 用于①：实战 HUD 右上小地图 **（0.0s）：步骤失败：工具 call_tool 报错: RuntimeError: line 93: Exception: GreylineCharacter: Property 'QuickHintTimer' for attribute 'quick_hint_timer' on 'GreylineCharacter' is read-only and cannot be set
Traceback (script frames only):
  File "<script>", line 93, in <module>
- [✗] **C4 钥匙房真实刷卡扣次与房内物资**（8.868s）：异常：  File "<script>", line 35, in all_items
- [✗] **截图步骤 
{W}
p.close_all_ui()
j **（0.0s）：步骤失败：工具 call_tool 报错: RuntimeError: line 87: Exception: GreylineCharacter: Property 'QuickHintText' for attribute 'quick_hint_text' on 'GreylineCharacter' is read-only and cannot be set
Traceback (script frames only):
  File "<script>", line 87, in <module>
- [✗] **C5 空投100%大红开箱**（10.878s）：异常：  File "<script>", line 91, in <module>
- [✗] **截图步骤 
{W}
# 截图后把空投里的大红收进背包并关闭**（0.0s）：步骤失败：工具 call_tool 报错: RuntimeError: line 82: AttributeError: 'GreylineCharacter' object has no attribute 'opened_container'
Traceback (script frames only):
  File "<script>", line 82, in <module>
- [✗] **C6 曼德尔加密破译领取L_CORE**（10.197s）：异常：  File "<script>", line 35, in all_items
- [✗] **C7 5类撤离与付费/丢包条件实跑**（8.58s）：异常：  File "<script>", line 90, in <module>
- [✗] **C8 T换弹种/针剂状态/Esc菜单/I检视大红**（8.913s）：异常：  File "<script>", line 87, in <module>
- [✗] **C9 右键快捷转移不丢弃与特勤处升级**（8.751s）：异常：  File "<script>", line 87, in <module>
- [✗] **C10 靶场21枪池遍历与新枪配件外观**（0.033s）：异常：ue_mcp.McpError: 工具 call_tool 报错: ValueError: line 132: imports must be at the top level of the script.
- [✗] **C11 经典搜刮击杀常规撤离回归与图鉴解锁**（10.905s）：异常：  File "<script>", line 107, in <module>
- [✓] **C12 仓库右键防误卖大红与分页实测**（6.454s）：{"red_in_stash_found": 0, "red_right_click_protected": false, "credits_unchanged": true}

## 截图

- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\01_lobby_insufficient_banner.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\01b_lobby_loadout_normal.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\02b_raid_weapon_attachments.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\02c_back_lobby.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\01_ingame_minimap_guide.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\01_ingame_minimap_guide_final.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\06a_keyroom_door_open.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\06b_keyroom_inside_loot.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\07_airdrop_red_loot.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\06c_cipher_station_scene.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\07b_paid_extract_settlement.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\08_inspect_red.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\05_ingame_esc_menu.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\04_lobby_upgrade5.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\09_range_new_gun_attachments.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\11_classic_extract_settlement.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\03_lobby_archive_codex.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\04b_lobby_upgrade5_clean.png
- C:\project\engine\greyline\reports\test_runs\20261227_203808\shots\03b_lobby_archive_clean.png