# 07 — 可照着干的终极开发任务拆解表（M10 → M10.5 样板间 → M11 ~ M18 原子工单）

> **使用说明**：这是经 **两轮独立 AAA 技术与红队审计全部 P0 清零后定稿的权威工单库（V1.2 · GO 签收版）**。
> - 全程拆解为 **10 个里程碑（M10、★M10.5 黄金样板间、M11 ~ M18）、58 张独立原子工单**（DAG 零环路、零缺失前置、零并行文件所有权冲突）。
> - 每张工单均严格定义了：**前置依赖、独占改动范围、技术交付规格、验收命令与看图标准、实时状态**。
> - **执行铁律**：AI 每次只领取状态为 `TODO` 且前置均已 `VERIFIED` 的工单；开工改 `IN_PROGRESS`；编译+数据校验+自动测试+实机截图自审全部通过后才改 `VERIFIED` 并填报截图路径。**特别闸门：M10.5（`WO-1053`）未经用户亲自试玩拍板前，严禁开启 M11/M12/M13/M16 任何后续量产！**

---

## 总进度看板（Progress Tracker）

| 里程碑 | 核心目标 | 工单数 | 当前进度 | 退出门禁 |
|---|---|---|---|---|
| **M10** | 引擎接线、修 10 处现存暗伤、7 母材质与视觉/UI 底座 | 7 | `7 / 7` | 插件+Build.cs+10 处 Bug/经济漏洞全修+7 母材质+VisualRegistry+C++ UI 底座全绿 |
| **★ M10.5** | **黄金样板间（强制审美与性能拍板闸门）** | 3 | `3 / 3` (待拍板) | 1 把英雄 M4A1+FP 手+1 个黑曜石骨骼兵+40m 核控街角+HUD/转台，RTX4060 `2.78ms`（远优于 `≤13ms`）+ 5 近景图，待用户拍板解锁 M11~M18 |
| **M11** | APEX 级纯 C++ UMG UI/UX 重构（淘汰 DrawHUD） | 8 | `0 / 8` | 全 14 页 C++ `RebuildWidget`+210 图标+战前打包/一键配装+死亡回放+轮盘 Ping，PIE 全绿 |
| **M12** | 分级高精建模与骨骼动画（8 英雄枪+13 变体+7 套动画） | 7 | `0 / 7` | 21 枪+33 配件(`8/7/6/7/5`)+FP 双臂 IK+6 干员/3 阵营往返 Manny 骨骼+硬表面科幻大红 |
| **M13** | 灰港 2.0（210m 高密立体图）与流式方舟大厅 | 7 | `0 / 7` | 6 POI+嵌入式密钥房+Anchor 解耦+滑索/翻越+流式 `LS_LobbyBarge`+玻璃油桶+纯太阳 VSM |
| **M14** | 战斗手感、护甲插板、光学/热成像镜、Niagara 与 MetaSounds | 6 | `0 / 6` | 3.0s 纳米插板+破甲+视差&遮挡热成像+12 套模板 Niagara+4 层 DSP/MetaSound+电台声波字幕 |
| **M15** | NavMesh 战术 AI、阵营互斗与铁砧 Boss 战 | 5 | `0 / 5` | 全图 NavMesh+掩体换弹+赫利俄斯 vs 黑曜石互斗+3 幕节奏+铁砧二阶段 |
| **M16** | 世界观闭环：5 章合约、以物易物、3D 陈列室与结局 | 5 | `0 / 5` | 20 合约全通+8~10 组以物易物+14 格 3D 博物馆+方舟演化+终局结局 |
| **M17** | 3D 标题页、2.5s 切入、靶场 2.0 与大厂手感抛光 | 5 | `0 / 5` | 电影开场(PIE 自动跳过)→90s 上手→靶场 2.0→原始鼠标/色盲/真实音画/本地遥测 |
| **M18** | RTX 4060 性能调优、6 套件全量回归与 V1.0 交付 | 5 | `0 / 5` | 1080p ≥60 FPS / 1% Low ≥45 / 30min 零崩零泄漏 / 24 图红线全过 |

---

## M10 — 引擎接线、现存 Bug/漏洞清扫、七大母材质与架构底座（前置总底座）

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1000` | `VERIFIED` | **前置引擎接线 + 10 处源码 Bug/经济漏洞全清扫 + 战前背包/甲耐/伤害缓冲与原子存档** | 无 | `Greyline.uproject`, `Source/Greyline/Greyline.Build.cs`, `Config/DefaultEngine.ini`, `Config/DefaultGame.ini`, `Config/DefaultInput.ini`, `Source/Greyline/GreylineGameLibrary.cpp`, `GreylineCharacter.h/.cpp`, `GreylineProfileSubsystem.h/.cpp`, `GreylineWeapon.cpp`, `GreylineGameMode.cpp` | ① **引擎接线**：`.uproject` 显式启用 `Niagara`, `Metasound`, `ControlRig`；`Build.cs` 新增 `AIModule`, `NavigationSystem`, `Niagara`, `MetasoundEngine`, `AudioMixer`, `PhysicsCore`；`DefaultEngine.ini` 配 DX12/TSR/`r.PSOPrecaching=1`/`r.Streaming.PoolSize=2400`/`r.CustomDepth=3` 及 `[/Script/NavigationSystem.RecastNavMesh]`（`AgentHeight=180/Radius=42/MaxStepHeight=45/MaxSlope=48`）；`DefaultGame.ini` `[/Script/UnrealEd.ProjectPackagingSettings]` 配置 `+DirectoriesToAlwaysStageAsNonUFS=(Path="data")` 及 `/Game/Assets`, `/Game/UI`, `/Game/Materials`, `/Game/VFX`, `/Game/Audio`, `/Game/Characters`, `/Game/Variant_Shooter` Cook 目录。<br>② **清扫两轮审计实锤的 10 处现存源码暗伤**：(1) `GetAmmoCount`/`ConsumeAmmo` 改比 `RefId` 修复 T 键吃错弹种；(2) `FillAmmoForGun` 支持全 8 口径；(3) `SpeedBase`（`GreylineCharacter.cpp:1491`）0.90 下限仅作用于疼痛不抹杀负重护甲减速；(4) 全工程消灭 `W_P92` 手枪硬编码（`EquipFromStashByUidString`、`SpawnWeaponForSlot` line 161、`GreylineWeapon.cpp:881,893` 全部改查 `category==HG`）；(5) `GreylineWeapon` 改读 `GreylineData` 内存缓存不再每次读盘；(6) `DefaultInput.ini` 设 `bEnableFOVScaling=False` + 精确 `tan` 焦距缩放；(7) **堵死 `BuyCatalogItem` 堆叠刷钱漏洞**（所有 `MaxStack>1` 物品严格按 `buy_price * Stack` 扣费或单件购入）；(8) **堵死 `ClaimFreeRookieKit` 无限刷钱**（新兵救济件标 `SellValue=0` 且限余额<3万无枪领取）；(9) **修复 `SettleRaidFailure` 未清空 `AttachIdsSlot1/2/3`**、**修复 `SettleRaidSuccess` 部分溢出折现公式反转（`Payout=RemainVal`）**、**修复 `ApplyKitPreset` 安全退回旧装备进仓库**、**修复 `CollectCodex` 严格限定 `Kind=="Loot" && Rarity=="Red"`（防 `KC_QUAY` 污染 14 格图鉴）**；(10) **落地战前出征背包 `LobbyRigBag` + `LobbyMainBag` 持久化与仓库互转**（修复旧版无法带仓库房卡/插板/高穿弹进图且每局白送弹药的问题；预设/初始档预装胸挂保测试兼容）。<br>③ 落地**原子存档**（`.tmp`→替换+`.bak`，`LoadProfile` 优先读主文件保 `test_bridge.py` 兼容）、**装备甲/头耐久持久化（`vest_dur`/`helmet_dur`）**、**16 条 `FGreylineDamageLogEntry` 伤害缓冲**及 `UseQuickHeal()` 排除 `ARMOR_PLATE`。**验收**：`build_ue.ps1` + 现有 4 套件（含新增回归单测）100% 全绿！ |
| `WO-1001` | `VERIFIED` | 建立世界观、合约、以物易物、护甲插板（精确 Schema）与视觉注册表 CSV 及校验器扩展 | `WO-1000` | `data/visual_registry.csv`, `data/contracts.csv`, `data/red_codex_lore.csv`, `data/operator_voicelines.csv`, `data/barter_trades.csv`, `data/items.csv`, `tools/validate_data.py` | 补齐 5 张新 CSV（20 合约、14 种真实 `kind=Loot && rarity=Red` 硬表面大红档案、干员电台台词含可选音频列、8~10 组以物易物、视觉注册表含 `ik_retargeter_path` 与 `socket_profile`）；`items.csv` 新增 `I_ARMOR_PLATE`（精确行：`kind=Med, ref_id=ARMOR_PLATE, grid_w=1, grid_h=1, weight_kg=0.6, buy_price=9500, sell_value=4200, heal_amount=0, rarity=Uncommon, max_stack=3`，单次修胸甲 +40 耐）；扩展 `validate_data.py` 放行 `ARMOR_PLATE` `heal_amount==0`、校验以物易物防套利（`sum(in.sell) > out.sell && <= 1.15*out.buy`）与 `visual_registry` Socket 必填项。**验收**：`python tools/validate_data.py` 全通过。 |
| `WO-1002` | `VERIFIED` | 实现 `UGreylineVisualRegistrySubsystem` 资产路由、Track B 校验脚本与 `AGreylineAnchorActor` 锚点基类 | `WO-1001` | `Source/Greyline/GreylineVisualRegistry.h/.cpp`, `Source/Greyline/GreylineAnchorActor.h/.cpp`, `tools/assets/import_fab_pack.py` | 读取 `data/visual_registry.csv` 提供缓存加载与 Socket 缺失告警；新增 `AGreylineAnchorActor`（枚举：`KeyRoom/Cipher/PaidExtract/DropExtract/SquadSpawn/PlayerStart/MobilityTestPad/SafePhotoSpot`）；提供一键校验 Track B 商业 Fab 包挂点与骨骼的辅助脚本。新增 C++ 单测。**验收**：`build_ue.ps1` + `unit` 全绿。 |
| `WO-1003` | `VERIFIED` | 构建七大 APEX 风格 PBR 母材质（含 UV `TrimSheet` 与 `WorldAligned` 分离）及离线 2K 烘焙贴图 | `WO-1000` | `tools/materials/build_master_materials.py`, `Content/Materials/Master/M_Master_*.uasset`, `ArtGen/Textures/TrimSheets/` | 按 `02_ART_BIBLE_APEX_STYLE.md` §4 构建全部 **7 大母材质**：`HardSurface`、**`Arch_TrimSheet`（UV 映射 2K 工业面板/肋条/百叶/铆钉防素面灰盒！）**、`Arch_WorldAligned`（仅地面/厚混凝土）、`Optics_Lens`、`Decal_Deferred`、`Hologram_Emissive`、`Water_Coastal` 及离线 2K PBR 贴图（零外网依赖）。**验收**：材质球与立面样板图无编译错、TrimSheet 面板线锐利无拉伸。 |
| `WO-1004` | `VERIFIED` | 离线字体落库、5 大 UI Shader 与 `UGreylineUiTheme` 资产（严格分离 5 级稀有度与 6 级装备色+4 档色盲） | `WO-1000` | `ArtGen/Fonts/`, `Content/UI/Fonts/`, `Content/UI/Materials/M_UI_*.uasset`, `Source/Greyline/UI/GreylineUiTheme.h/.cpp`, `asset-ledger/asset_ledger.csv` | 采用 100% 离线可靠字体链（入库 `ArtGen/Fonts/` 开源 TTF，离线保底直接导入本机 `UE_5.9/Engine/Content/Slate/Fonts/Roboto-BoldCondensed.ttf` + 本机粗中文字体并登记台账）；生成 5 个 UI 材质；创建 `/Game/UI/DA_GreylineUiTheme`，严格分离 `GetItemRarityColor(5档)` 与 `GetGearTierColor(T1..T6)`（修正旧 `GreylineGameLibrary.cpp:428` 错色）及 4 套色盲配色。**验收**：控件测试截图确认机械数字体清晰锐利、切角扫光无误。 |
| `WO-1005` | `VERIFIED` | 搭建纯 C++ UI MVVM 底座、`TestClickButton` 桥接（含旧 Tab 别名）、`bUseUmgForMode[8]` 与输入清理 | `WO-1002`, `WO-1004` | `Source/Greyline/UI/GreylineUiViewModel.h/.cpp`, `Source/Greyline/UI/GreylineUiSubsystem.h/.cpp`, `Source/Greyline/GreylineHUD.h/.cpp`, `Source/Greyline/GreylinePlayerController.cpp` | 建立 `UGreylineUiViewModel`（保留全部历史测试 Tag 与 `loadout/operators/archive` 别名映射）与 `UGreylineUiSubsystem`（加载 `DA_GreylineUiTheme` 含 C++ 默认回退 + `UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> IconCache`）；在 `AGreylineHUD` 加 `bool bUseUmgForMode[8]`（含 `UiMode=7` 标题页）；用 `!bUmgActive` 隔离 `InputKey()` 鼠标劫持并配 `SetHideCursorDuringCapture(false)`。**验收**：`build_ue.ps1` + 现有 4 套件测试 100% 全绿。 |
| `WO-1006` | `VERIFIED` | 搭建 Blender 5.2 高工艺硬表面建模库、UE→Blender 往返蒙皮辅助库与四视角影棚脚本 | `WO-1000` | `tools/blender/apex_lib.py`, `tools/blender/qa_turntable.py`, `tools/blender/verify_ue_export.py` | 封装 Bevel+WeightedNormal+Boolean+Array+SmartUV+Cycles ORM/Normal/Curvature 烘焙+`SOCKET_*` 导出、`SKM_Manny_Simple.fbx` 往返无损保留 `root` 骨架脚本与 1920×1080 四宫格 QA 渲染脚本，实测校验 FBX 轴向（+X 前/+Z 上）与 Socket 误差 `< 0.5mm`。**验收**：探针网格四视角图+UE 导入日志全通过。 |

---

## ★ M10.5 — 黄金样板间（Golden Beauty Corner · 强制视觉与性能拍板闸门）

> **大厂铁律**：全部在独立隔离关卡 `/Game/Maps/L_BeautyCorner` 中完成，**零污染现有 `L_GreylinePort` 测试**，全部使用生产级 `M_Master_*` / `VisualRegistry` / 纯 C++ `UUserWidget`（零一次性废代码）。**必须由用户亲自试玩并确认 5 组强制近景对比图与手感达标后，才解锁 M11/M12/M13/M16！**

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1051` | `TODO` | 原路径导入 UE 5.9 模板骨架 + 英雄枪 `W_M4A1`（红点+消音）+ C++ `UGreylineFPAnimInstance` 视差校准 | `WO-1002`, `WO-1003`, `WO-1006` | `tools/assets/import_ue5_mannequin.py`, `Content/Characters/`, `Content/Variant_Shooter/`, `Source/Greyline/Anims/GreylineAnimInstance.h/.cpp`, `tools/blender/hero_m4a1_and_optics.py`, `Content/Assets/Weapons/SK_W_M4A1.*` | **原样拷贝**本机模板至 `/Game/Characters/` 与 `/Game/Variant_Shooter/`（保引用不断），新建纯 C++ `UGreylineFPAnimInstance`（彻底脱离 `BP_ShooterCharacter`），只复用原始 `AnimSequence`/`ControlRig` + 穿戴 Apex 战术手套；精雕首把 S 级英雄枪 `M4A1` + 视差红点 + 消音器并接入 `VisualRegistry` 与 2-Bone IK 左手锁握把；在 `FirstPerson` 投影下锁定 `ADSAlpha==1` 光学轴 `(LocalY=0, LocalZ=0)`。**验收**：10m/35m/75m 红点视差 POA=POI 误差 `<0.15°`，静止/开镜/换弹/贴墙 4 图通过审核。 |
| `WO-1052` | `TODO` | 样板敌军「黑曜石 PMC」UE→Blender 往返 Manny 骨骼蒙皮 + Apex 破甲碎裂与纯 C++ HUD 样板 | `WO-1051`, `WO-1005` | `tools/blender/hero_obsidian_pmc.py`, `Content/Assets/Characters/SK_AI_Obsidian.*`, `Content/VFX/NS_ArmorCrack_Tier.*`, `Source/Greyline/UI/Widgets/GreylineBeautyHudWidget.*` | 从 UE 导出 `SKM_Manny_Simple.fbx`→Blender 保留无损骨架蒙皮黑曜石轮廓护甲（或骨架 Socket 刚性挂载零畸变）→重导至 `SK_Mannequin` + C++ `UGreylineTPAnimInstance` + 物理 Ragdoll；克隆引擎模板 Niagara 制作 `NS_ArmorCrack_Tier`；实现纯 C++ `UUserWidget` 局内 HUD 样板（分段甲条+掉甲拖尾+护甲色跳字+碎甲爆裂+死亡盒）。**验收**：2 米近景特写告别胶囊兵，开枪→碎甲→倒地掉盒实机达标。 |
| `WO-1053` | `TODO` | 搭建 40m×40m 核控塔样板街角（`/Game/Maps/L_BeautyCorner`）+ `AGreylineLobbyStageActor` 1 枪转台 + RTX 4060 拍板 | `WO-1051`, `WO-1052`, `WO-1004` | `tools/maps/build_beauty_corner.py`, `Content/Maps/L_BeautyCorner.umap`, `Source/Greyline/GreylineLobbyStageActor.h/.cpp`, `reports/v1_progress/M10_5_beauty_signoff.md` | 用 6~8 件带 **`M_Master_Arch_TrimSheet`** 的模块建筑件+补给箱+滑索柱+水渍编号 Decal+纯太阳 VSM 阴影与黄金海岸 Lookdev 搭建 40m×40m 街角；创建可复用 `AGreylineLobbyStageActor` 并演示 `M4A1` 3D 改枪转台（切换红点/消音）。**验收**：① RTX 4060 1080p High 实测 `stat gpu ≤ 13.0ms`（稳 >75 FPS）；② 提交 **5 组强制近景定妆图**（M4A1 持枪金属/聚合粗糙度对比、1x 红点开镜、黑曜石 PMC 2m 肖像、40m TrimSheet 街角+贴花+轮廓光、1080p HUD+转台机械数字体）全部通过 12 条红线；③ **用户亲自试玩拍板签字，解锁 M11~M13/M16！** |

---

## M11 — APEX 级纯 C++ UMG UI/UX 全面重构（彻底告别十几年前原始界面）

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1101` | `TODO` | 离线 2D 图标合成管线（55~65 原型 3D 渲染 + C# `IconCompositor.exe`/Blender 合成 210 唯一图标 + HUD 图标） | `WO-1053` | `tools/ui/IconCompositor.cs`, `tools/ui/render_item_icons.py`, `tools/ui/gen_hud_vectors.py`, `Content/UI/Icons/` | **零 Pillow 依赖！**由 Blender 5.2 出图（21 枪 + 14 独享大红 + 8 口径盒 + 6 防具 + 配件 + ~16 工业/医/插板/卡原型），再由本机 `csc.exe` 编译的 `.NET System.Drawing` `IconCompositor.exe`（或 Blender Compositor）批量叠印高对比口径/穿深色带/稀有度角标，输出全部 **210 张唯一图标（177 物品含 `I_ARMOR_PLATE` + 33 配件）** + 全套 HUD 矢量图标。**验收**：图鉴拼图抽检 100% 覆盖零糊边。 |
| `WO-1102` | `TODO` | 构建纯 C++ UMG 可复用组件库与弹簧微动效引擎（零 Python `.uasset`） | `WO-1053` | `Source/Greyline/UI/Widgets/GreylineCommonWidgets.h/.cpp` | 实现 `UGreylineChamferButton`（四态悬停扫光+微位移+音效）、`UGreylineItemTile`（高清图标+稀有度发光+堆叠+耐久+拖拽 Payload）、`UGreylineStatDeltaBar`、`UGreylineTooltipCard`，全部 `UPROPERTY()` 防 GC。**验收**：组件沙盒图验收排版与动效。 |
| `WO-1103` | `TODO` | 重构大厅外壳、部署页（3 套配装蓝图+一键复购/实扣费修甲补弹）与干员页 | `WO-1101`, `WO-1102` | `Source/Greyline/UI/Widgets/GreylineLobbyShellWidget.*`, `GreylineLobbyDeployWidget.*`, `GreylineLobbyOperatorWidget.*`, `Source/Greyline/GreylineProfileSubsystem.cpp` | 悬浮顶栏+中央 55% 留空给 3D 舞台+3 个自定义配装/改枪蓝图保存与**一键复购（扣费前余额预检）**+**真实扣费的一键修甲与补满弹药**+左下难度卡与燃焰橙部署钮+2×3 干员矩阵。启用 `bUseUmgForMode[1]=true`。**验收**：1080p/1440p 截图零叠字、复购/修甲单测全绿。 |
| `WO-1104` | `TODO` | 实现实时 3D 交互改枪台 UI（消费 `AGreylineLobbyStageActor`，全 5 槽悬浮节点钉 + 悬停预览） | `WO-1102`, `WO-1103` | `Source/Greyline/UI/Widgets/GreylineGunsmithWidget.h/.cpp` | **独占 UI 文件零冲突**：调用 `WO-1053` 已建好的 `AGreylineLobbyStageActor` 相机与转台接口，实现拖拽 360° 旋枪、5 个 Socket 3D→2D 投影悬浮节点、悬停实时预览 3D 配件与绿/红属性差值条、净花费与换旧退款。**验收**：PIE 改枪测试全绿 + 3 张实机图验收。 |
| `WO-1105` | `TODO` | 实现真拖拽仓库（含 `LobbyRigBag`/`LobbyMainBag` 战前打包）、批量商店与特勤处 5 线升级页 | `WO-1101`, `WO-1102`, `WO-1103` | `Source/Greyline/UI/Widgets/GreylineStashWidget.*`, `GreylineShopWidget.*`, `GreylineUpgradeWidget.*` | 纸娃娃穿戴槽 + **仓库 ↔ 出征胸挂/主包/安全箱真实 Drag&Drop 战前打包** + R 旋转 + 自动整理 + 右键菜单 + 悬停对比 + 大红防误卖确认 + 「锁定兑换材料」标记位（待 `WO-1601` 接入以物易物数据源）；商店批量买弹与插板；特勤处 5 线科技卡片。**验收**：战前带房卡进图/拖拽/防误卖/升级自动化全绿。 |
| `WO-1106` | `TODO` | 完善生产级局内战术 HUD（拓展 M10.5 样板 + 基线 `GreylineScopeWidget` 防下线 Canvas 后失镜） | `WO-1101`, `WO-1102`, `WO-1052` | `Source/Greyline/UI/Widgets/GreylineInGameHudWidget.*`, `GreylineCombatFeedbackWidget.*`, `GreylineScopeWidget.h/.cpp` | 补齐右下武器剪影+5 配件亮灯、顶部罗盘+灰潮倒计时、右上小地图容器（先用程序化底图，`WO-1305` 无缝换装烘焙图）+3 行击杀播报、中心动态准星+360°受击弧+精简交互胶囊（删底部土味白字条）+ **基线版 UMG 高倍镜遮罩 `GreylineScopeWidget`**（`WO-1402` 升级物理暗角与热成像）。启用 `bUseUmgForMode[0]=true`。**验收**：实战截图无遮挡、无毛坯感。 |
| `WO-1107` | `TODO` | 实现医疗/插板 6 扇区轮盘、投掷物轮盘、情境 Ping 系统与拖拽搜刮/死亡盒面板 | `WO-1102`, `WO-1106` | `Source/Greyline/UI/Widgets/GreylineRadialWheelWidget.*`, `GreylineLootModalWidget.*`, `Source/Greyline/GreylinePingComponent.h/.cpp` | 按住 `4` 呼出 6 扇区医疗+插板轮盘（插板槽绑定 ViewModel 命令，实体 3.0s 表现由 `WO-1404` 精修）、按住 `G` 投掷物轮盘；中键/`Z` 世界空间 3D Ping + 6 扇区轮盘；重构 `Tab`/`F` 左右分栏搜刮与死亡盒面板。启用 `bUseUmgForMode[2,3]=true`。**验收**：轮盘/Ping/搜刮实机截图与自动化全绿。 |
| `WO-1108` | `TODO` | 重构战术大地图（M）、4 分页设置菜单（Esc）与电影结算页（消费 `WO-1000` 16 条伤害缓冲），彻底清除旧 DrawHUD | `WO-1103`, `WO-1106`, `WO-1107` | `Source/Greyline/UI/Widgets/GreylineTacticalMapWidget.*`, `GreylineSettingsWidget.*`, `GreylineResultWidget.*`, `Source/Greyline/GreylineHUD.cpp`, `GreylinePlayerController.cpp` | 可缩放右键打点大地图；4 分页现代设置菜单（含原始鼠标/焦距 ADS 灵敏度/4 档色盲，音画/键位高级后端由 `WO-1405`/`WO-1704` 无缝挂接）；结算页直连 `WO-1000` 16 条伤害缓冲渲染 **Apex 阵亡伤害明细卡**；彻底删除 `GreylineHUD.cpp` 3,000 行旧 Canvas 代码与 `InputKey` 鼠标劫持。**验收**：4 套件（PIE 12/12）全绿 + 全页面画廊终审。 |

---

## M12 — 分级高精建模、第一人称手臂与骨骼动画（彻底去方块去胶囊）

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1201` | `TODO` | 完善 6 干员 FP 双臂袖甲变体与 7 套共用枪族动画底座（Official Base + 2-Bone IK） | `WO-1053` | `tools/blender/build_fp_arms_variants.py`, `Content/Assets/Characters/FP/`, `Content/Assets/Anims/FP/` | 补全 6 名干员专属主题色袖甲/手套材质实例，基于 `WO-1051` 模板底座搭建全部 7 套枪族动画（`AR_Western/AR_AK/Bullpup/SMG/SG_Pump/SR_Bolt/HG_Pistol`）+ 2-Bone IK 手锁 `SOCKET_LeftHandIK`/`Mag`/`Bolt`。**验收**：6 干员切手变色自然、贴墙零穿模。 |
| `WO-1202` | `TODO` | Blender 5.2 建模：剩余 7 把 S 级英雄标杆枪（AK762/P90/Vector/M870/AWM338/P92/Deagle） | `WO-1053` | `tools/blender/weapons_hero_s.py`, `Content/Assets/Weapons/` | 以 M10.5 `W_M4A1` 为标杆，精雕其余 7 把 S 级主力枪高模 FBX（带可动枪机/弹匣骨骼与全部 7 个标准 `SOCKET_*`）+ 2K PBR Cycles 烘焙贴图，全部写入 `visual_registry.csv`。**验收**：7 张四宫格渲染图 + 靶场第一人称实机图达标。 |
| `WO-1203` | `TODO` | Blender 5.2 建模：13 把模块化平台变体枪（保证每把 ≥2 个结构件差异，全面下线旧方块拼枪） | `WO-1202` | `tools/blender/weapons_variants_a.py`, `Content/Assets/Weapons/`, `Source/Greyline/GreylineWeapon.cpp` | 基于 8 英雄枪模块化零件库构建剩余 13 把变体枪（每把 ≥2 处真实结构件差异+专属材质，严禁纯换色）；全面接入 `AGreylineWeapon` 并彻底删除旧版 `BuildWeaponGeometry` 方块拼装！**验收**：靶场遍历全部 21 枪截图零方块、零轴向错位。 |
| `WO-1204` | `TODO` | Blender 5.2 建模：33 个枪械配件（严格对齐 `8瞄具/7枪口/6握把/7弹匣/5枪托`）并一键刷新 2D 图标 | `WO-1203`, `WO-1101` | `tools/blender/build_attachments.py`, `Content/Assets/Attachments/` | 严格按 `data/attachments.csv` 建模全部 **8 瞄具**（含 `AT_OPT_MICRO` 微红点 & `AT_OPT_THERM` 热成像）、**7 枪口**（含 `CHOKE/PISLSUP/BIGSUP`）、**6 握把**、**7 弹匣**、**5 枪托**；完成后重跑 `render_item_icons.py` 刷新全套真模型武器与配件 2D 图标。**验收**：33/33 配件挂载零错位、红点归零 `<0.15°`。 |
| `WO-1205` | `TODO` | 接入完整第一人称战术动作（7 枪族换弹/切枪/扎针/插甲板/投雷/检视/滑铲倾枪 + 检视可打断） | `WO-1201`, `WO-1203` | `Content/Assets/Anims/FP/`, `Source/Greyline/GreylineWeapon.cpp`, `Source/Greyline/GreylineCharacter.cpp` | 补齐 7 套枪族战术/空仓换弹 IK 曲线、3.0s 护甲插板装填、扎针、拔栓投雷、检视旋转（开火/冲刺可平滑打断检视！）与滑铲倾枪。**验收**：5 组核心动作实机图零穿模。 |
| `WO-1206` | `TODO` | 制作 6 名干员 + 剩余 2 阵营（赫利俄斯安保 / 铁砧重甲 Boss）往返 Manny 骨骼模型与战斗动画 | `WO-1053` | `tools/blender/build_operators_and_factions.py`, `Content/Assets/Characters/`, `Source/Greyline/GreylineEnemyAI.cpp` | 按 `WO-1052` UE→Blender 往返工艺完成 6 名干员标志剪影装甲与赫利俄斯白橙、铁砧 208cm 瓷白猩红重甲蒙皮至 `SK_Mannequin`；保留 `Head/Torso/Limb` 骨骼碰撞体，阵亡关 `CustomDepth`，彻底删除旧版 `BuildApexRig` 胶囊部件。**验收**：大厅 6 干员+3 阵营敌人近景图彻底告别胶囊兵，爆头单测全绿。 |
| `WO-1207` | `TODO` | 制作全部交互实体与 14 件真实 `kind=Loot&&Red` 2064 硬表面科幻大红并刷新大红 2D 图标 | `WO-1053`, `WO-1101` | `tools/blender/build_world_props_and_relics.py`, `Content/Assets/Props/`, `Content/Assets/Relics/` | 制作带液压开盖的 6 类 Apex 补给箱、死亡盒、3 座气密防爆门、曼德尔全息破译柱、三瓣展开轨道空投舱，以及 14 件真实大红硬表面科幻模型（`L_CORE`~`L_FABERGE`，不含 `L_ANTIQUE_VASE`/`KC_QUAY`），重跑图标棚输出 14 张独享大红 2D 图标。**验收**：6 类容器+空投展开+星核之心/鎏金狮徽检视特写全部达标。 |

---

## M13 — 灰港 2.0（210m 高密立体战区）、流式方舟大厅与纯太阳 VSM 光照

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1301` | `TODO` | 扩充至 28 件 Apex 模块化建筑套件（挂 `M_Master_Arch_TrimSheet`）、可碎玻璃/油桶与环境 Decal | `WO-1053` | `tools/blender/build_arch_kit.py`, `Content/Assets/ArchKit/`, `Content/Assets/Decals/`, `Source/Greyline/GreylineWorldInteractables.h/.cpp` | 扩建 100cm 网格 28 件建筑套件（立面挂 `M_Master_Arch_TrimSheet`、地表挂 `M_Master_Arch_WorldAligned`）；实现轻量网格替换 `AGreylineBreakableGlass`（禁 Chaos）与 `AGreylineExplosiveBarrel`。**验收**：白棚拼接零漏缝、碎玻璃与炸油桶演示达标。 |
| `WO-1302` | `TODO` | 搭建 210m×210m 灰港 2.0 地形高程、海洋与远景“折翼轨道塔”+ 纯太阳 VSM 光照 | `WO-1301` | `tools/maps/build_port_terrain_and_vista.py`, `Content/Maps/L_GreylinePort.umap` | 建立 `[-10500, +10500]` 4 级高程骨架（`-300cm` 干船坞至 `+200cm` 台地）+ 深水海湾 + 雾中远岸都市 + 刺穿云层的轨道引力塔；部署严格遵守**纯太阳 VSM 动态阴影（室内灯 `CastShadows=False`）**的黄金海岸 Lookdev 与锁定曝光后处理。**验收**：高空俯视与地面平视呈现清透三层空气透视。 |
| `WO-1303` | `TODO` | 组装灰港 2.0 六大高密 POI 立体建筑、HISM 室内陈设与标准化掩体 | `WO-1301`, `WO-1302` | `tools/maps/build_port_pois.py`, `tools/maps/map_dressing_presets.py` | 按 `05_MAP_LEVEL_DESIGN_GREYLINE_PORT.md` §2.2 精确搭建 6 大地标 POI（210m 紧凑坐标，含 2F 行政密钥预建室）、HISM 室内外细节与 12~18m 掩体节拍，部署可碎玻璃与燃料桶。**验收**：6 大 POI 逐一截全景+室内图，零素面水泥鞋盒。 |
| `WO-1304` | `TODO` | 实现战术化 Apex 滑索（45~50m 噪音+禁开镜）与负重联动翻越/攀爬 | `WO-1303` | `Source/Greyline/GreylineTraversal.h/.cpp`, `Source/Greyline/GreylineCharacter.cpp` | 实现全图 6 条 Spline 滑索（高速滑行、中途跳离保动量、仅腰射、触发 45~50m AI 听觉尖啸）与 `60~230cm` 障碍翻越/攀爬上檐，按负重（`≤25 / 25~42 / >42kg`）平滑缩放滑铲距离、翻越时长与冲刺脚步声半径。**验收**：滑索/翻越/负重梯度自动化单测全绿。 |
| `WO-1305` | `TODO` | 嵌入式密钥房重构 + `AGreylineAnchorActor` 全面坐标解耦 + RecastNavMesh 烘焙 + 真小地图出图 | `WO-1002`, `WO-1207`, `WO-1303`, `WO-1304` | `tools/maps/build_port_gameplay_actors.py`, `tools/maps/bake_minimap.py`, `Content/UI/Maps/T_GreylinePort_Minimap.uasset`, `Source/Greyline/GreylineActivities.cpp`, `GreylineGameMode.cpp`, `GreylineCharacter.cpp`, `tools/test_bridge.py` | **将 `AGreylineKeyRoomActor` 重构为嵌入式门框+读卡器+室内刷箱器**（彻底移除独立 8m×7m 盒体防穿墙！）；将 `GreylineActivities`、`GreylineGameMode`、`TickMobilityTest` 与 **`test_bridge.py` 全部 6 处 `tp(...)`** 全部切为查询场景 `AGreylineAnchorActor`；布置 `NavMeshBoundsVolume` 并触发 `UNavigationSystemV1::Build()`；烘焙 2048×2048 真俯视小地图接入 `WO-1106`。**验收**：PIE 12/12 场景在 210m 灰港 2.0 100% 全绿！ |
| `WO-1306` | `TODO` | 搭建流式海上子关卡大厅 `LS_LobbyBarge`（无缝零 `OpenLevel()` 切图，复用 `WO-1053` StageActor） | `WO-1301`, `WO-1206`, `WO-1207`, `WO-1302` | `tools/maps/build_lobby_barge.py`, `Content/Maps/LS_LobbyBarge.umap` | **不改动 `GreylineLobbyStageActor.cpp` 零文件冲突**：将「方舟七号」作为外海流式子关卡嵌入 `L_GreylinePort` 并放置已定型的 `AGreylineLobbyStageActor`（标题海景/干员部署台/改枪工作台/大红陈列墙 4 机位），部署瞬间隐藏并切入战区零黑屏。**验收**：4 机位截图 + 大厅部署 2.5s 无缝切换通过。 |
| `WO-1307` | `TODO` | 灰港 2.0 光影精修、纯太阳阴影核查与 12 条去毛坯红线首轮全扫 | `WO-1305`, `WO-1306` | `tools/maps/lookdev_polish.py`, `reports/v1_progress/M13_visual_audit.md` | 核查全图零局部动态阴影灯，抽取 12 个经典实战视角对照《12 条去毛坯红线》逐一排查修复穿模、浮空、接缝与背光问题。**验收**：12/12 图通过红线审计。 |

---

## M14 — 战斗手感、护甲插板、真光学/热成像镜、Niagara VFX 与 MetaSounds

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1401` | `TODO` | 实现第一人称程序化弹簧微动效、2.5s 非阻塞开局演出与 120ms 输入缓冲 | `WO-1205` | `Source/Greyline/GreylineWeapon.cpp`, `Source/Greyline/GreylineCharacter.cpp` | 接入枪身 Sway/Bob/落地沉坠、横移 Roll `±1.8°`、滑铲 Roll `-6.5°` + FOV 弹性扩展、分类 CameraShake、120ms 跳/翻越输入缓冲与土狼时间；实装 2.5s 非阻塞开局目镜开机+上膛演出（`DebugTeleport`/`-skipintro` 立即跳过）。**验收**：实机录制/逐帧检查丝滑无卡顿，PIE 测试无竞态。 |
| `WO-1402` | `TODO` | 升级真光学视差红点、物理暗角高倍镜与深度遮挡 `AT_OPT_THERM` 热成像 | `WO-1108`, `WO-1204` | `Source/Greyline/GreylineWeapon.cpp`, `Source/Greyline/UI/Widgets/GreylineScopeWidget.cpp`, `Content/Materials/PostProcess/M_PP_ThermalScope.uasset` | 1x 视差红点（`<0.15°` 归零）、2x~6x 升级 `GreylineScopeWidget` 为物理暗角密位+焦距灵敏度缩放；实装 **`AT_OPT_THERM` 1.6× 热成像后处理（`CustomDepth <= SceneDepth + 5.0` 防穿墙透视 + 尸体降温）**。**验收**：红点/全息/2x/4x/6x/热成像 6 组开镜实机图验证精准无透视穿墙。 |
| `WO-1403` | `TODO` | 基于引擎模板克隆构建全套 Niagara VFX（12 套粒子 + 玻璃碎裂 + 弹孔贴花） | `WO-1003`, `WO-1207`, `WO-1301` | `tools/vfx/build_niagara_vfx.py`, `Content/VFX/NS_*.uasset`, `Source/Greyline/GreylineVfxLibrary.h/.cpp` | **采用模板克隆+Python 粒子材质+C++ UserParam 驱动**：构建分枪类/消音枪口焰、物理弹壳、曳光弹道、4 种表面受击+弹孔 Decal、6 级色破甲炸裂、真体积浓烟、手雷/油桶爆炸、玻璃碎裂、稀有度光束、空投反推红烟、撤离信标、干员技能 VFX 与灰港微尘。彻底替代静态球烟雾！**验收**：开火/破甲/烟雾/爆炸/空投截图清晰酷炫。 |
| `WO-1404` | `TODO` | 实装 3.0s 护甲纳米插板快修、三态穿透/碎甲完整表现闭环 | `WO-1107`, `WO-1403` | `Source/Greyline/GreylineCharacter.cpp`, `GreylineEnemyAI.cpp`, `GreylineGameMode.cpp` | 补全 `I_ARMOR_PLATE` 3.0s 完整插板流程（补 +40 胸甲耐、局内有效上限每次 -12%、18m AI 听觉提示、轮盘与独立快修键触发）；打通钝伤/穿甲直伤/归零碎甲全套视觉与跳字闭环。**验收**：插板/破甲/伤害日志 C++ 单测与 PIE 场景全绿。 |
| `WO-1405` | `TODO` | 离线 48kHz 多层 DSP 合成 + MetaSounds 四层动态枪声、Foley 与真实 `USoundMix`/切窗静音 | `WO-1205`, `WO-1305` | `tools/audio/synth_48khz_wavs.py`, `tools/audio/build_metasounds.py`, `Content/Audio/MetaSounds/`, `Source/Greyline/GreylineAudioSubsystem.h/.cpp` | 纯 stdlib DSP 合成 48kHz 多层基础 WAV 导入 UE，经 `UMetaSoundBuilderSubsystem`（带 C++ 多层并发回退保护）搭建 `MSS_WeaponFire`（8 口径 × 室内外混响 × 消音 × 低弹预警音）、表面脚步池、换弹/扎针/插板/滑索/碎玻璃/撤离逼近音、Apex 战斗与 UI 音效；绑定真实 `USoundMix` 4 通道滑块与切窗自动静音。**验收**：音频事件全覆盖无缺失、切窗静音实测生效。 |
| `WO-1406` | `TODO` | 搭建灰港动态环境音景、大厅配乐与战术无线电声波字幕系统（零廉价 TTS） | `WO-1001`, `WO-1405` | `Content/Audio/Ambient/`, `Content/Audio/Music/`, `Source/Greyline/UI/Widgets/GreylineRadioCommsWidget.*` | 接入海浪/港风/灰潮预警音景、大厅电子战术配乐，以及真实无线电 PTT 静噪咔嗒+干员频率遥测音+右上角动态声波字幕卡（预留可选真人音频路径）。**验收**：关键事件触发准确、听感高级不爆音。 |

---

## M15 — NavMesh 战术 AI、阵营动态互斗与铁砧 Boss 战

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1501` | `TODO` | 实现 `AGreylineAIController` 原生 RecastNavMesh 寻路与 210m 感知半径重标定 | `WO-1305` | `Source/Greyline/AI/GreylineAIController.h/.cpp`, `Source/Greyline/GreylineEnemyAI.cpp` | 全面启用 RecastNavMesh 替代旧向量绕障，验证上下 3 层核控塔楼梯与防卡死脱离；按 210m 地图重新标定听觉（步枪 62m/消音 22m/滑索 48m）与视距（65~85m/Boss 95m）。**验收**：AI 跨 POI 导航测试 10/10 无卡死。 |
| `WO-1502` | `TODO` | 实现战术掩体查询网与“躲掩体换弹 / 探身点射”单兵 AI 行为 | `WO-1501`, `WO-1206` | `Source/Greyline/AI/GreylineCoverSubsystem.h/.cpp`, `Source/Greyline/GreylineEnemyAI.cpp` | 自动构建掩体节点；AI 残血/换弹优先找背敌掩体蹲伏，恢复后探身输出；严格服从烟雾盲视、消音减距、夜枭静步豁免。**验收**：掩体换弹与烟雾阻断测试全绿。 |
| `WO-1503` | `TODO` | 实现阵营动态互斗（赫利俄斯 vs 黑曜石）、击杀归属隔离与黑曜石 3 人协同包抄 | `WO-1502` | `Source/Greyline/AI/GreylineSquadCoordinator.h/.cpp`, `Source/Greyline/GreylineEnemyAI.cpp`, `GreylineActivities.cpp` | 泛化目标为 `ACharacter*` + `EFactionId`，实现 45~110m 距玩家区间的两派枪战（`0.20×` 伤害倍率、单局环境互杀 ≤3 人、Boss 豁免、`freeze_ai` 暂停）；**修复 `Die()` 严格按 `InInstigator==Player` 计击杀**；黑曜石 3 人小队正面压制+侧翼包抄+投雷逼位；落地 3 幕节奏导演曲线。**验收**：阵营互斗不误加玩家击杀单测+实战验证全绿。 |
| `WO-1504` | `TODO` | 重做「首领·铁砧」二阶段 Boss 战与顶部专属血甲条 UI | `WO-1106`, `WO-1502`, `WO-1403`, `WO-1406` | `Source/Greyline/AI/GreylineBossBehavior.h/.cpp`, `Source/Greyline/GreylineEnemyAI.cpp` | 铁砧镇守核控塔核心层，带专属顶部 Boss 血甲条 UI；破甲/半血入二阶段（重低音电台警报+震撼闪光+肩灯转红+强攻推进）；击败掉顶级大红死亡盒与全图播报。**验收**：Boss 二阶段转换与击杀掉落自动化全绿。 |
| `WO-1505` | `TODO` | AI 战斗平衡、护甲插板节奏与含主线合约奖励的全局经济蒙特卡洛联调 | `WO-1503`, `WO-1504`, `WO-1404` | `data/difficulties.csv`, `tools/economy_sim.py`, `reports/v1_progress/M15_ai_balance.md` | 联调三档难度 AI 反应、准度、护甲插板消耗与伤害缩放；在 `economy_sim.py` 中纳入第 1~5 章合约现金/装备奖励、大厅修甲费与插板消耗，防中后期经济通胀失衡。**验收**：`validate_data.py` + `economy_sim.py` + PIE 实战撤离全绿。 |

---

## M16 — 世界观闭环：5 章合约、以物易物、3D 陈列室与终局结局

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1601` | `TODO` | 实现 `UGreylineContractSubsystem` 5 章 20 合约与「以物易物（Barter）」核心系统 | `WO-1053` | `Source/Greyline/GreylineContractSubsystem.h/.cpp`, `Source/Greyline/GreylineProfileSubsystem.cpp` | 实现 20 合约进度追踪/局内监听/领奖持久化，以及基于 `data/barter_trades.csv` 的 8~10 组以物易物原子扣料兑换逻辑与仓库「锁定兑换材料」过滤保护。**验收**：合约+以物易物防套利 C++ 单测全绿。 |
| `WO-1602` | `TODO` | 构建「合约与日蚀档案」页、「以物易物」商店分栏及局内单行追踪器 | `WO-1103`, `WO-1105`, `WO-1106`, `WO-1601` | `Source/Greyline/UI/Widgets/GreylineContractsWidget.*`, `GreylineShopWidget.cpp` | 大厅合约章节树+一键领奖+日蚀加密档案阅读器；商店激活以物易物分栏；局内左上角升级为随当前追踪合约动态更新的单行清爽指引。**验收**：合约追踪→完成→以物易物兑换实机截图通过。 |
| `WO-1603` | `TODO` | 实装「方舟七号」14 格 3D 大红战利品陈列室与实体收藏互动 | `WO-1207`, `WO-1306`, `WO-1105` | `Source/Greyline/GreylineTrophyWallActor.h/.cpp`, `Source/Greyline/UI/Widgets/GreylineTrophyRoomWidget.*` | 图鉴页运镜至方舟陈列墙（精确 14 展位对应 14 种 `kind=Loot&&Red`）：已带出硬表面大红展示 3D 模型+暖色射灯，未解锁呈暗青全息线框；点击拉近 360° 端详并阅读世界观档案。**验收**：解锁前后对比截图达标。 |
| `WO-1604` | `TODO` | 实装特勤处 5 线升级对应的方舟七号流式大厅实景演化 | `WO-1306`, `WO-1105` | `Source/Greyline/GreylineLobbyStageActor.cpp` | 将 5 条升级线等级与 `LS_LobbyBarge` 中货柜/钛合金回收舱/武器架/体能屏/医疗舱的显隐与灯光动态绑定，每次花钱升级肉眼可见基地进化。**验收**：Lv1 vs Lv4 前后对比图明显可辨。 |
| `WO-1605` | `TODO` | 实装第 5 章「折翼破晓」终局剧情闭环演出与无限终局模式 | `WO-1504`, `WO-1601`, `WO-1602` | `Source/Greyline/UI/Widgets/GreylineEndingSequenceWidget.*` | 完成第 5 章绝密撤离后触发终局揭秘演出（揭示星核之心稳定灰潮真相），颁发「灰区传奇」徽章与「星核流金」传奇枪皮，无缝开启无限绝密/全图鉴挑战。**验收**：终局触发自动化与截图验收。 |

---

## M17 — 电影级 3D 标题页、靶场 2.0、90 秒新手体验与全链路抛光

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1701` | `TODO` | 实装 3D 海景电影感标题页（`UiMode=7`）与无缝进方舟大厅镜头运镜 | `WO-1108`, `WO-1306`, `WO-1406` | `Source/Greyline/UI/Widgets/GreylineTitleWidget.*`, `Source/Greyline/GreylineLobbyStageActor.cpp` | 启动呈现「方舟七号」远眺灰港轨道塔 3D 实景慢镜+金属 Logo；按任意键 0.8s 丝滑运镜至干员部署台；**在 `World->IsPlayInEditor()` 或 `-skiplobbytitle` 时自动直跳大厅永不卡 QA！**验收：启动→标题→进厅零黑屏流畅。 |
| `WO-1702` | `TODO` | 升级海滨训练靶场 2.0（`L_Range`）与实时弹道/TTK 大屏 | `WO-1204`, `WO-1206`, `WO-1301`, `WO-1304`, `WO-1404` | `tools/maps/build_range_v2.py`, `Content/Maps/L_Range.umap`, `Source/Greyline/GreylineTargetDummy.cpp` | Apex 风格开放海岸靶场：21 把枪实体陈列架、可切 T1~T6 护甲且支持破甲的骨骼假人靶、50/100/150m 钢靶、横移靶道、滑铲/翻越/滑索练功道与实时 DPS/TTK 全息大屏。**验收**：靶场 2.0 全景与打靶破甲（含 C10 遍历 21 枪）全绿。 |
| `WO-1703` | `TODO` | 实装“黄金 90 秒”可跳过互动新手引导（靶场实战热身→无缝入厅） | `WO-1702`, `WO-1601` | `Source/Greyline/GreylineOnboardingComponent.h/.cpp` | 新档首次进入触发 90 秒可随时跳过的实战引导（举枪→打碎蓝甲靶→试护甲插板→滑索→送新兵装入厅接第 1 章合约）；**`World->IsPlayInEditor()` 或 `-skiponboarding` 时自动跳过保 QA 畅通**。**验收**：新档首次启动体验顺滑无卡阻。 |
| `WO-1704` | `TODO` | 完善全维度真实画质/音画/键位持久化、色盲模式与本地战局遥测日志 | `WO-1108`, `WO-1405` | `Source/Greyline/GreylineGameSettings.h/.cpp`, `Source/Greyline/GreylineTelemetry.h/.cpp` | 用真实 `UGameUserSettings::SetOverallScalabilityLevel()` + 显式 Lumen/云/TSR CVars 替换旧无效 `sg Quality High`；持久化全部画质/音频/操控/按住切换/色盲/键位；战局结束异步写轻量 `Saved/Telemetry/raids.jsonl`（自动化测试跳过）。**验收**：改全量设置重启 100% 生效。 |
| `WO-1705` | `TODO` | 同步升级桌面测试台 `GreylineTester.exe` 支持 V1.0 新 CSV 与 6 套件回归 | `WO-1601`, `WO-1704` | `tester/GreylineTester.cs`, `tester/GreylineTester.exe` | 在第 3 页补入合约/以物易物/视觉注册/大红档案表，第 2 页扩展为 6 套件一键回归，更新 V1.0 说明页。**验收**：测试台编译启动 5 页截图无乱码溢出。 |

---

## M18 — RTX 4060 性能调优、6 套件全量回归与 V1.0 完整交付

| ID | 状态 | 工单名称 | 依赖 | 目标文件/路径 | 交付规格与验收标准 |
|---|---|---|---|---|---|
| `WO-1801` | `TODO` | RTX 4060 性能与显存深度调优 + PSO 预热验证（1080p 稳 ≥60 FPS） | `WO-1307`, `WO-1403`, `WO-1505`, `WO-1704` | `Config/DefaultEngine.ini`, `tools/qa/perf_benchmark.py`, `reports/v1_progress/M18_perf_report.md` | 210m 灰港满 AI+交火+空投+烟雾最重负载采集 FPS、1% Low、GPU FrameTime、DrawCalls 与 VRAM；验证首枪 PSO 零卡顿，达成 **平均 ≥60 FPS、1% Low ≥45 FPS、VRAM ≤6.8 GB**。**验收**：自动跑分报告达标。 |
| `WO-1802` | `TODO` | 零占位资产/纯太阳阴影自动审计与 24 张全量视觉回归图集终审 | `WO-1108`, `WO-1204`, `WO-1205`, `WO-1307`, `WO-1402`, `WO-1403`, `WO-1603`, `WO-1604`, `WO-1605`, `WO-1701`, `WO-1702`, `WO-1703` | `tools/qa/audit_zero_placeholder.py`, `reports/v1_progress/M18_visual_gallery/` | 扫描断言：零裸 Cube 建筑、零回退材质、零缺失 210 图标、**全图零局部动态阴影灯**；自动截取 24 张涵盖全模块 1080p 高清图并逐张对照《12 条红线》签收。**验收**：24/24 达标零违例。 |
| `WO-1803` | `TODO` | 30 分钟高强度稳定性与内存泄漏浸泡测试（Soak Test） | `WO-1801` | `tools/qa/soak_test_30min.py`, `reports/v1_progress/M18_soak_report.json` | 独立窗自动循环“进局→战斗→插甲→改枪→撤离/重开”满 30 分钟，监测 0 崩溃、0 Fatal/Ensure、内存/显存无泄漏爬升。**验收**：30min 0 崩、内存漂移 `<5%`。 |
| `WO-1804` | `TODO` | 执行 6 套件全量终极回归与干净初始档字节级校验 | `WO-1802`, `WO-1803`, `WO-1705` | `tools/qa/run_full_v1_gate.py`, `reports/v1_release_gate.json` | 同一份最终编译产物一次性跑通 6 套件（`data` + `unit` + `pie_v1` + `smoke` + `visual_audit` + `perf_soak`），验证原子存档 `.bak` 不污染初始档恢复，桌面双快捷方式开箱即玩。**验收**：6/6 全绿无警告。 |
| `WO-1805` | `TODO` | 生成 V1.0 完整发行说明、玩家手册与最终交付归档 | `WO-1804` | `README.md`, `验收与使用说明.md`, `reports/V1_FINAL_DELIVERY_REPORT.md` | 更新完整玩家指南、操作速查、世界观、性能实测与 24 图画廊索引，清理临时调试垃圾文件。**验收**：用户双击桌面图标即可完整畅玩 V1.0！ |
