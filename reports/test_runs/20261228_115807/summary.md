# Greyline 测试报告 · pie

- 运行 ID：20261228_115807
- 开始时间：2026-12-28T11:58:07
- 耗时：217.174 s
- 结论：存在失败（8/22）
- 存档已还原：True

## 用例明细

- [✓] **C1 大厅难度切换/门票拦截扣费/画面设置**（10.546s）：{"settings_ok": true, "s1": 1.5, "f1": 105.0, "vol05": 0.5, "secret_enter_ok": true, "cr_after_secret_fee": 400000, "diff_disp": "机密行动", "poor_blocked_ok": true, "notice": "入场费 50000 哈夫币，当前余额 20000 哈夫币，无法进入 机密行动"}
- [✓] **C2 改枪购买安装卸下与非叠加生效**（4.044s）：{"buy_ok": true, "att1": ["AT_OPT_3X", "AT_MAG_EXT556", "AT_MUZ_SUPP"], "mag_once": 45, "mag_twice": 45, "zoom": 2.375, "silenced": true, "attach_meshes": 13, "net_red_replace_cost": 0, "remove_ok": true, "readd_ok": true}
- [✓] **C3 滑铲跳铲机动自测与6干员技能**（34.728s）：{"mobility_json": {"sliding_triggered": true, "speed_before_slide": 700.0, "slide_speed_peak": 980.0, "jump_cancel_was_sliding": true, "jump_cancel_after_sliding": false, "vel_z_after_jump": 443.4, "is_falling_airborne": true, "rise_cm_after_jump": 4.7}, "mob_ok": true, "operators": {"OP_ASSAULT": [true, 18.0, 20.0, "健康"], "OP_MEDIC": [true, 16.0, 22.0, "健康"], "OP_RECON": [true, 20.0, 20.0, "健康"], "OP_ENGINEER": [true, 22.0, 24.0, "健康"], "OP_SUPPORT": [true, 20.0, 24.0, "肾上腺素加速 20s / 换弹强化 15s / 减伤 15s"], "OP_SHADOW": [true, 24.0, 26.0, "潜行·脚步无声"]}}
- [✓] **C4 钥匙房真实刷卡扣次与房内物资**（10.803s）：{"nocard_ok": true, "hint_nocard": "缺少门禁卡：变电密钥室（商店可购买对应密钥卡）", "prompt_card": "[F] 刷卡开启：行政密钥室（本卡剩余 5 次）", "dur_flow": [5.0, 4.0, 4.0], "unlocked": true, "boxes_near": 4, "box_items": 18, "taken": 26, "loot_boxes_left": 4, "_kr": {"door": [13370, 8420, -2.9802322387695312e-05], "inside": [13200, 8860, -2.9802322387695312e-05]}}
- [✓] **C5 空投100%大红开箱**（11.601s）：{"spawn_ok": true, "airdrop_landed": true, "ui_mode": 3, "hint": "[F] 开启空投补给箱", "box_item_count": 6, "red_in_crate": ["L_SATCORE:军用卫星核心"]}
- [✓] **C6 曼德尔加密破译领取L_CORE**（10.728s）：{"start_hint": "[F] 开始破译曼德尔加密匣（需 25 秒，期间全图播报并引来附近敌人）", "started_ok": true, "finished_ok": true, "claimed": true, "core_acquired": true, "core_grid": [3, 3]}
- [✓] **C7 5类撤离与付费/丢包条件实跑**（29.03s）：{"enabled_kinds": ["DropBackpack", "Paid", "Regular", "Switch", "Weight"], "kinds_ok": true, "drop_status": "丢包撤离：需先清空主背包（Tab 打开丢弃或转移物品，胸挂保留）", "drop_ok": true, "paid_poor_status": "付费撤离：哈夫币不足（需 25000）", "paid_poor_ok": true, "paid_win_ok": true, "credits_after_paid": 75000}
- [✓] **C8 T换弹种/针剂状态/Esc菜单/I检视大红**（14.394s）：{"ammo_flow": ["A556_T3", "A556_T5"], "ammo_ok": true, "hint_t": "切换弹种：A556_T5", "stim_status1": "肾上腺素加速 29s", "stim_status2": "肾上腺素加速 27s / 换弹强化 24s", "stim_ok": true, "esc_ok": true, "inspect_timer": 5.0, "inspect_item": "L_HEART", "inspect_ok": true}
- [✗] **C9 右键快捷转移不丢弃与特勤处升级**（17.122s）：异常：ConnectionResetError: [WinError 10054] 远程主机强迫关闭了一个现有的连接。
- [✗] **截图步骤 
{W}
p.close_all_ui()
hu**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 04_lobby_upgrade5**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **C10 靶场21枪池遍历与新枪配件外观**（2.046s）：异常：ue_mcp.McpError: 无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 09_range_new_gun_attachments**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **C11 经典搜刮击杀常规撤离回归与图鉴解锁**（2.048s）：异常：ue_mcp.McpError: 无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 11_classic_extract_settlement**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 
{W}
await ensure_lobby(**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 03_lobby_archive_codex**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **C12 仓库右键防误卖大红与分页实测**（2.036s）：异常：ue_mcp.McpError: 无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 
{W}
p.close_all_ui()
hu**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 04b_lobby_upgrade5_clean**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 
{W}
p.close_all_ui()
hu**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>
- [✗] **截图步骤 03b_lobby_archive_clean**（0.0s）：步骤失败：无法连接 Unreal MCP (http://127.0.0.1:8000/mcp)，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>

## 截图

- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\01_lobby_insufficient_banner.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\01b_lobby_loadout_normal.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\02b_raid_weapon_attachments.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\02a_lobby_gunsmith_page.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\01_ingame_minimap_guide.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\01_ingame_minimap_guide_final.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\06a_keyroom_door_open.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\06b_keyroom_inside_loot.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\07_airdrop_red_loot.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\06c_cipher_station_scene.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\07b_paid_extract_settlement.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\08_inspect_red.png
- C:\project\engine\greyline\reports\test_runs\20261228_115807\shots\05_ingame_esc_menu.png