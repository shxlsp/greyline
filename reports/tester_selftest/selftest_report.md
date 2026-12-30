# Greyline 二期 · 子 Agent D（HUD_TESTER）离线自测报告

- 自测时间：2026-12-27
- 环境：ZB-91D3R74（Windows），未启动 UnrealEditor / UnrealEditor-Cmd / PIE，未编译 UE。
- 范围：GreylineHUD.h/.cpp 二期 HUD/UX、tools/test_bridge.py、C# WinForms 测试台与入口、批处理与桌面快捷方式。

## 一、交付物清单

| 类别 | 路径 |
|---|---|
| HUD 头文件 | `C:\project\engine\greyline\Source\Greyline\GreylineHUD.h` |
| HUD 实现 | `C:\project\engine\greyline\Source\Greyline\GreylineHUD.cpp`（2094 行，括号/圆括号配平 304/304、2261/2261） |
| 测试桥 | `C:\project\engine\greyline\tools\test_bridge.py` |
| 测试台源码 | `C:\project\engine\greyline\tester\GreylineTester.cs` |
| 测试台可执行 | `C:\project\engine\greyline\tester\GreylineTester.exe`（csc 编译，0 error） |
| 根目录批处理 | `C:\project\engine\greyline\灰区测试台.bat`（纯 ASCII、CRLF 3 行、0 裸 LF） |
| 桌面快捷方式 | `D:\sunhaoxing1\Desktop\灰区撤离测试台.lnk`（Target=bat，WorkDir=工程根，Icon=UnrealEditor.exe,0） |
| 自测截图 | `reports\tester_selftest\page1_overview.png` … `page5_compare.png` |
| 截图辅助脚本 | `reports\tester_selftest\cap.ps1`（PrintWindow 截窗口，自测用） |

## 二、离线自测结论

### 1. Python 测试桥
- `python -m py_compile tools/test_bridge.py`：rc=0。
- `--dry-run --suite data / unit / smoke / pie / all`：全部 rc=0，结尾 `TEST_BRIDGE_JSON:` 中 `passed=true`，`passed_count=total`；pie 套件 11 个内嵌 UE Python 片段均通过 `ast.parse` 语法校验。
- `tools/validate_data.py`：rc=0，输出 `ALL DATA VALIDATION PASSED`（武器 21、Red 14、配件 33、干员 6 等规模统计正常）。
- 桥接行为：`result.json` 结构固定（suite/passed/started_at/duration_sec/cases/screenshots/summary_md_path/profile_restored）；summary.md 中文报告；存档备份在 unit/smoke/pie 的 finally 中逐字节还原并校验 SHA256；子进程超时用 ctypes `OpenProcess(0x0001)+TerminateProcess` 精确杀自己拉起的 PID，窗口关闭用枚举目标 PID 可见 `UnrealWindow` 发 `PostMessageW(WM_CLOSE)`；未使用 taskkill / Stop-Process / Remove-Item。

### 2. C# 测试台
- 编译器：`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe -nologo -target:winexe -platform:x64`，5 个 reference（System/System.Core/System.Drawing/System.Windows.Forms/System.Xml），编译 0 error。
- 语法：C# 5（无 `$""` 插值、`?.`、`nameof`、自动属性初始化器；`??` 保留）。
- 启动：`GreylineTester.exe --tab 1..5` 可默认选中对应页；窗口标题 `灰区撤离测试台 Greyline`，1280×820、最小 1100×720、居中，微软雅黑 UI 字体。
- 5 页截图已逐张 Read 核对：中文清晰无豆腐块、按钮/标签无重叠出框。
  - 页1 总览与控制：4 个大按钮（启动游戏/关闭窗口/备份存档/恢复备份）、状态卡（游戏进程、PatchBacktracer、哈夫币、仓库/安全箱件数、撤离率、击杀）、防火墙提示 Label。
  - 页2 一键自动测试：4 个套件按钮 + 全量回归 + 取消当前测试；深色滚动日志框、状态标签、Marquee 进度条、结果横幅、打开报告文件夹按钮。
  - 页3 改小机制：9 张表 ListBox（中文名｜文件名）、DataGridView（行头选择、FullRowSelect）、新增/删除/重新加载/保存并校验按钮、关键列中文说明；RFC4180 CSV 读写（双引号包裹、内部双写引号、逗号字段），保存前备份到 `data/_backups/`，校验失败自动还原备份。
  - 页4 报告与截图：左侧历次运行/历史日志列表，右侧 summary 文本框、截图列表、Zoom 大图 PictureBox。
  - 页5 差距说明：只读多行文本，启动与切页读取 `docs\对比三角洲行动_现状与升级.md`，文件缺失时显示内置兜底摘要；带「刷新文档」按钮。
- 进程收尾：所有自测实例均用 `CloseMainWindow()` 干净关闭，自测结束 `GreylineTester` 残留进程数 = 0。

### 3. 修复记录（自测中发现并已修）
- 导航栏与内容面板 Dock 顺序导致内容被遮挡 → 改为显式 `Bounds` 布局（`ArrangeLayout`）。
- 页3 表格下拉事件在控件未初始化时触发空引用（NRE）→ 加空守卫并延迟到控件创建完成后选中首行。
- 页3 表格 Anchor 拉伸遮挡按钮行、页5 顶部按钮遮挡首行文本 → 调整锚定与坐标。

## 三、待集成 / 未离线覆盖项（需主 Agent 统一编译后实机联调）

1. **HUD C++ 未在本阶段编译**：按契约调用了其它子 Agent 尚未落地的接口，集成编译时若报“未声明/未找到”，请按下列归属核对：
   - Character（Agent C）：`GetNearbyInteractHint()`、`GetStatusSummaryText()`、`QuickHintText/QuickHintTimer`、`InspectedItem/InspectItemTimer`、`LootContainersSearchedCount`、`TotalHeads`。
   - ProfileSubsystem（Agent C）：`DifficultyId`、`SelectDifficulty`、`GetAttachmentsForSlot`、`BuyAndInstallAttachment`、`RemoveAttachment`、`GetAttachmentNetCost`、`GetUpgradeLevel/GetUpgradeMaxLevel/GetUpgradeCost`、`UpgradeTraining/UpgradeMedBay`、`RedCodexIds`、`GetRaidHistoryJson()`、`TotalDeaths`。
   - GameMode（Agent C）：`LobbyNotice`、`DifficultyDisplayText`、`SetGameSetting`、`MouseSensitivityMult`、`FovSetting`、`MasterVolumeMult`、`QualityPreset`。
   - GameLibrary / Data：`GetDifficulties()`、`FGreylineDifficultySpec`、`GetOperators()`、`FindWeapon/FindAmmo/FindArmor/FindItemByRef` 等既有接口。
   - Gunsmith（Agent B）：`GetSlotNames/SlotDisplayName/FindAttachment/GetAttachments/IsAttachmentCompatible/BuildSummaryText`、`FGreylineAttachmentRow`。
   - Activities（Agent B）：`GetMapMarkers`、`FGreylineMapMarker(Pos, Kind, Label)`。
   - 头文件 `GreylineActivities.h`、`GreylineGunsmith.h` 由对应 Agent 提供；本 HUD 仅在 cpp 顶部 include，未改动对方文件。
2. unit/smoke/pie 三个套件的真实执行路径（启动编辑器/游戏窗口、MCP 复用、PIE 11 用例、截图落盘）未在离线环境触发；`--dry-run` 已验证计划与内嵌脚本语法。
3. 爆点头部金叉标记：当前保留击杀红粗叉/普通白叉；爆头金叉依赖 Character 暴露爆头命中标记（当前头文件无对应标志位），待 Agent C 提供后再接。

## 四、PIE 用例（test_bridge.py）调用的 Python 属性 / 方法名清单（供联调核对）

- 公共前缀：`w = get_game_world()`；`p = get_player_pawn(w,0)`；`gm = get_game_mode(w)`；`hud = player_controller.get_hud()`；`prof = get_game_instance_subsystem(get_game_instance(w), GreylineProfileSubsystem)`。
- C1 大厅/难度：`prof.reset_profile_to_defaults()`、`prof.save_profile()`、`prof.credits`、`hud.test_click_button('sel_diff'|'deploy'|'lobby_tab', ...)`、`gm.lobby_notice`、`p.lobby_pre_raid`。
- C2 配件：`prof.buy_and_install_attachment(slot, attach_id)`、`hud.test_click_button('lobby_tab','gunsmith')`。
- C3 机动：`p.debug_start_mobility_test()`（若无则记录 no_method）。
- C4 钥匙房：`p.debug_give_item('KC_ADMIN',1)`、`unreal.GreylineKeyroomDoor`、`a.interact_try_open(p)`、`a.get_is_unlocked()`。
- C5 空投：`gm.debug_spawn_airdrop_now()`、`unreal.GreylineLootContainer.items[].rarity == 'Red'`。
- C6 加密匣：`gm.start_cipher_for_test()`、`gm.debug_finish_cipher_now()`、主包/胸挂 `L_CORE`。
- C7 撤离条件：`unreal.GreylineExtractionPoint.kind`、`get_status_text()`。
- C8 针剂/弹种/检视：`p.debug_give_item(...)`、`p.cycle_ammo_type()`、`p.current_weapon.ammo.pen_tier`、`p.start_inspect_best_loot()`、`p.inspect_item_timer`。
- C9 右键/技能：`hud.test_click_button('right_click_uid', uid)`、`hud.test_click_button('op_select','OP_SHADOW')`、`p.cast_skill2()`、`p.skill2_cd_remaining`。
- C10 靶场：`gm.open_range_map()`，重载后重新获取 w/p/gm/hud。
- C11 回归：`prof.total_kills` 等生涯字段。
- 反射回退：对不确定方法统一 `hasattr`/`getattr` 保护，缺失时用例记 no_method 不中断后续用例。
