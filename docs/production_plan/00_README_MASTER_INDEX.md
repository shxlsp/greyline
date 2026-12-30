# 00 — 《灰区行动 / Greyline》完整版（V1.0）开发总控索引与 AI 执行协议

> **文档性质**：面向任何 AI 代理（及人类制作人）的**可执行总控蓝图（V1.2 — 已通过两轮独立 AAA 技术与红队审计全部 P0 清零，正式 GO 签收版）**。  
> **版本基线**：基于 `2026-12-28` 二期结束后的真实代码库（9,548 行 C++，UE 5.9.0，4 套件测试全绿）制定，并已逐行排查本机离线环境（Python/字体/UE 5.9 Templates/Niagara/MetaSounds 真实能力边界）、源码中 10 处现存逻辑/经济暗伤及 `test_bridge.py` 全量兼容契约。目标是把当前“玩法闭环已通、但画面与 UI 仍属毛坯”的工程，系统化推进至**可独立交付、审美与交互全面对标《Apex 英雄》、玩法融合《三角洲行动》的完整商业级独立游戏（V1.0）**。

---

## 一、现状盘点（2026-12-28 实测基线）

### 1.1 已有资产与可复用资产（严禁推倒重来）
| 维度 | 现状（已验证可用） | 处置策略 |
|---|---|---|
| 工程底座 | UE 5.9.0 C++ 工程 `Greyline.uproject`，`Source/Greyline/` 共 9,548 行 C++；零注入编译/启动链（`tools/build_ue.ps1`、`tools/invoke_ue.ps1`、`tools/PatchBacktracer.exe`） | **100% 保留**，所有新模块沿用这套编译与启动铁律 |
| 数值系统 | `data/` 下 9 张 CSV 唯一真源：21 把枪、40 种弹药、12 件护甲、33 个配件、176 件物品（含 14 种大红）、12 张掉落表、6 名干员、6 个撤离点、3 档难度 | **保留并扩展**（新增视觉索引表、任务合约表、台词/图鉴文案表） |
| 玩法逻辑 | 弹甲穿透、5 槽非叠加改枪、格子背包/安全箱、3 座钥匙房、2 座破译站、空投、5 类撤离、特勤处 5 线升级、6 干员技能、滑铲/跳铲、JSON 存档 | **核心算法保留**，逻辑与表现彻底解耦，外接新动画/UI/AI/VFX |
| QA 工具链 | `validate_data.py`（3/3）、C++ 单测（6/6）、PIE 全流程 12 场景（12/12）、独立窗 95s 冒烟（3/3）、`GreylineTester.exe` 桌面测试台 | **保留并升级为 6 套件门禁**（新增视觉回归审计 + 性能压测） |
| 本机硬件与工具 | RTX 4060 8GB / i5-14600K / 64GB RAM；已安装 **UE 5.9.0**、**Blender 5.2 LTS**、Python 3.13、UE 官方 MCP（`127.0.0.1:8000`） | **充分释放**：用 Blender 5.2 真建模、UE5 UMG+Shader+Niagara+MetaSounds+Lumen/Nanite 真渲染 |

### 1.2 六大“毛坯/老游戏感”病根诊断（本次全面根治目标）
1. **UI 停留在 Canvas 裸画阶段**：`GreylineHUD.cpp`（106 KB）全靠 `AHUD::DrawHUD()` 手绘纯色方块与 `DroidSansFallback` 纯文本，无 UMG、无图标贴图、无动画缓动、无拖拽、无轮盘、无 3D 实景大厅与 3D 改枪转台。
2. **第一人称与武器“浮空积木感”**：枪械由 Python 数学拼装 OBJ 组成，无第一人称手臂、无骨骼换弹/切枪/检视动画、无抛壳/枪口焰/弹道粒子，倍镜开镜竟是 2D Canvas 画一个黑圆圈。
3. **角色/敌人是僵硬胶囊人偶**：`AGreylineEnemyAI` 用静态几何体拼装躯干四肢，无骨骼蒙皮、无移动/瞄准/受击/倒地动画、无阵营轮廓区分。
4. **地图是 `Z=0` 绝对平坦停车场**：`L_GreylinePort.umap` 用缩放的基础 Cube 堆空心水泥盒，地面单一裂纹贴图大面积重复，无地形起伏、无立体地标、无室内陈设、无光影调色、无滑索/翻越立体机动。
5. **打击感与音频极度干瘪**：仅 15 个短合成音，缺乏 Apex 标志性的破甲碎裂声效/特效、分层枪声与混响、跳字/击杀反馈、脚步材质音与环境氛围音。
6. **缺少世界观闭环与完整游戏包装**：无标题主界面、无新手引导教学流程、无主线合约任务驱动、无剧情真相闭环、无快捷标记（Ping）系统。

---

## 二、产品北极星（V1.0 终极交付形态）

> **一句话定位**：**《三角洲行动》的搜打撤硬核博弈骨架 × 《Apex 英雄》的高工艺近未来工业科幻美学、丝滑交互、立体地图与极致打击反馈**。

- **世界观闭环**：2064 年近未来《灰区行动：折翼之港（Greyline: Operation Fracture）》，用 15 分钟轨道电磁风暴“灰潮”、海上基地“方舟七号”、三大敌对阵营、安全箱微缩回收舱、5 章主线合约与真相结局，将所有玩法机制无缝闭环（详见 `01_WORLDBUILDING_AND_NARRATIVE.md`）。
- **交付标准**：双击桌面图标即可进入——从电影感 3D 标题页 → 3D 实景「方舟七号」特勤大厅（实时 3D 干员与 3D 改枪台）→ 新手靶场教学/主线合约 → 立体高颜值「灰港 2.0」搜打撤实战 → Apex 级破甲/跳字/轮盘/标记/战利品盒体验 → 酷炫撤离结算与大红博物馆 → 通关主线并可无限刷绝密全图鉴。**零占位灰盒、零裸文本道具、RTX 4060 1080p 稳 ≥60 FPS**。

---

## 三、完整文档导航表

任何 AI 接手任何任务前，**必须先读本文档，再读对应专项文档与 `07_ENGINEERING_TASKS_ROADMAP.md` 中该工单条目**：

| 文件 | 主题 | 适用角色 / 阶段 |
|---|---|---|
| `00_README_MASTER_INDEX.md`（本文件） | 现状盘点、总里程碑蓝图、AI 执行铁律 | 所有 AI 必读入口 |
| `01_WORLDBUILDING_AND_NARRATIVE.md` | 2064 世界观闭环、6 干员档案、3 阵营设定、5 章主线合约与剧情结局 | 叙事/策划/UI 文案/美术配色 |
| `02_ART_BIBLE_APEX_STYLE.md` | Apex 工业科幻美术圣经：色板与色盲方案、形体语言、光照调色、7 大母材质（含 TrimSheet）、12 条去毛坯红线 | 美术/TA/材质/光照/验收 |
| `03_MODELING_AND_ASSET_PIPELINE.md` | Blender 5.2 硬表面与 UE→Blender 往返蒙皮管线、UE5 模板骨架动画、8 英雄枪+13 变体、Fab 热替换注册表 | 3D 建模/骨骼动画/管线 |
| `04_UI_UX_APEX_SYSTEM.md` | 纯 C++ `UUserWidget` + UI Shader + `UGreylineUiTheme` 架构、14 大页面蓝图、55~65 原型图标合成棚、轮盘与 Ping 系统 | UI/UX/前端架构 |
| `05_MAP_LEVEL_DESIGN_GREYLINE_PORT.md` | 灰港 2.0 立体大改（210m×210m 6 大 POI + Anchor 解耦 + 滑索/翻越 + 玻璃/油桶）+ 流式方舟大厅 + 靶场 2.0 | 关卡设计/场景美术 |
| `06_GAMEPLAY_FEEL_AI_AUDIO_VFX.md` | 枪感/光学与热成像镜/护甲插板与破甲、NavMesh 战术 AI 与阵营互斗、Niagara 模板粒子、MetaSounds 分层音频与电台声波字幕 | 战斗/AI/VFX/音频 |
| `07_ENGINEERING_TASKS_ROADMAP.md` | **核心执行表**：M10、★M10.5 样板间、M11 ~ M18 共 10 个里程碑、58 张原子工单（零依赖冲突 + 完整 DAG + 状态追踪） | 每日迭代执行与交接 |
| `08_QA_PERFORMANCE_AND_RELEASE.md` | 6 套件自动化门禁、RTX 4060 性能与显存预算、视觉截图人工/AI 审计规程、V1.0 交付打包清单 | QA/性能优化/发布 |

---

## 四、里程碑全局依赖图（M10 → M10.5 黄金样板间 → M11 ~ M18）

> 注：沿用项目历史编号习惯，V1.0 完整版生产从 **M10** 起算；在 M10 与大规模量产（M11~M13）之间**强制插入 M10.5「黄金样板间（Beauty Corner）」视觉与性能拍板闸门**，杜绝未验证审美就横向铺量导致大面积返工！

```mermaid
flowchart TD
    M10["M10 工程接线、修5大旧Bug与架构底座\nBuild.cs/插件 / 6母材质 / VisualRegistry / C++ UI底座"]
    M105["★ M10.5 黄金样板间（强制拍板闸门）\n1把英雄M4A1+FP手 / 1个黑曜石骨骼兵+破甲 / 40m核控街角 / HUD&单枪转台\nRTX4060 ≤13ms + 用户亲自试玩拍板通过后才解锁量产"]
    M11["M11 APEX级 UI/UX 重构\n纯C++ UUserWidget+Shader / 55+图标底图 / 3D改枪 / 一键配装 / 轮盘&Ping / 死亡回放"]
    M12["M12 高精建模与骨骼动画\n8英雄枪+13模块化变体 / 7套共用枪族动画 / 6干员&3阵营Manny骨骼 / 科幻硬表面大红"]
    M13["M13 灰港2.0（210m高密立体图）与流式方舟大厅\n6POI+Anchor解耦 / 滑索翻越 / 流式Barge子关卡 / 微互动玻璃油桶 / 纯太阳VSM光照"]
    M14["M14 战斗反馈、真光学/热成像镜、Niagara与MetaSounds\n护甲快修板+破甲 / 视差&热成像 / 12套Niagara / 4层枪声 / 电台声波字幕"]
    M15["M15 NavMesh战术AI、阵营互斗与铁砧Boss\nRecastNavMesh / 掩体换弹 / 赫利俄斯vs黑曜石动态交火 / 3幕节奏导演 / 铁砧二阶段"]
    M16["M16 世界观闭环与长线局外经济\n5章20合约 / 8~10组以物易物 / 3D大红陈列室 / 方舟视觉演化 / 通关结局"]
    M17["M17 3D标题页、靶场2.0与大厂级手感抛光\n2.5s非阻塞开局演出 / 90s开局体验 / 靶场2.0 / 原始鼠标&色盲&原子存档"]
    M18["M18 RTX4060调优、6套件终极回归与V1.0交付\n1080p稳≥60FPS / 30min零崩浸泡 / 24图零毛坯红线终审"]

    M10 --> M105
    M105 --> M11
    M105 --> M12
    M105 --> M13
    M11 --> M14
    M12 --> M14
    M13 --> M15
    M14 --> M15
    M11 --> M16
    M13 --> M16
    M15 --> M16
    M16 --> M17
    M17 --> M18
```

**并行推进与闸门铁律**：
- **M10.5 拍板前严禁铺量**：只有当 `/Game/Maps/L_BeautyCorner` 样板间通过 10m/35m/75m 红点校准、RTX 4060 GPU 帧时 `≤13ms`、5 角度近景艺术红线及用户视觉拍板后，才解锁 M11/M12/M13！
- **M10.5 完成后，M11（UI）、M12（建模与动画）、M13（地图与光照）按 `07` 表内精确工单级依赖分波次并行**（例如：`WO-1101/1102`、`WO-1201/1202/1206`、`WO-1301/1302` 可率先并行；涉及公共文件 `GreylineLobbyStageActor` 的 `WO-1306` 与 `WO-1104` 以及跨阶段收口工单严格按 `07` 表的显式依赖串行，彻底杜绝文件合并冲突）。
- 每完成一个里程碑，必须通过**可玩的阶段性版本验收**（禁止长期黑盒重构导致游戏无法启动！）。

---

## 五、AI 执行硬铁律（任何 AI 接单必须遵守）

### 5.1 本机环境约束（违反必挂死/编译失败）
1. **编译**：一律通过 `powershell -ExecutionPolicy Bypass -File tools/build_ue.ps1`，严禁直接裸调 UBT 或在沙箱 Shell 裸启 `UnrealEditor.exe`。
2. **启动编辑器 / 脚本 / 游戏**：一律通过 `tools/invoke_ue.ps1`（计划任务零注入模式）与 `tools/PatchBacktracer.exe` 防崩守护。
3. **注册表禁区**：严禁改动 `HKCU\...\Software Publishing\State = 146944`。
4. **路径规范**：所有新增 UE 资产路径、C++ 文件名、Blender 脚本路径严禁含中文或空格。

### 5.2 架构铁律（保证可维护与零返工）
1. **C++ 声明式 `UUserWidget` + UI Shader + `UGreylineUiTheme` DataAsset（彻底放弃脆弱的 Python `.uasset` 拼蓝图与 `CommonUI`）**：
   - 严禁把核心玩法逻辑写进 Blueprint Event Graph；全部 14 个 UI 界面用 **C++ `UUserWidget::RebuildWidget()`** 声明式构建 + `UMaterialInstanceDynamic` 着色器 + C++ 弹簧插值动画（纯文本可 `git diff`，零二进制蓝图损坏）。
   - **向后兼容自动化测试契约**：保留 `AGreylineHUD::TestClickButton(Tag, Param)` 与所有现有 `UFUNCTION` 测试探针，内部统一转发至 `UGreylineUiViewModel::ExecuteCommand()`（并保留旧 `lobby_tab` 别名映射：`loadout`→部署、`operators`→干员、`archive`→合约图鉴）；迁移期间使用 `bool bUseUmgForMode[8]`（覆盖 `UiMode 0..6` + `7=标题页`）按页面灰度切换，确保现有 12 个 PIE 自动化场景全程零中断！
2. **统一 `L_GreylinePort` 关卡 + 流式「方舟七号」海上子关卡架构**：
   - **禁止把 3D 大厅做成需要 `OpenLevel()` 切图加载的独立主关卡！**「方舟七号」作为 `L_GreylinePort` 外海区域的 **流式子关卡 / 离线舞台（`LS_LobbyBarge`）**，大厅态显示、点击部署瞬间无缝隐藏并切入战区（零黑屏等待，100% 兼容现有 `启动游戏_灰区撤离.bat` 与 `test_bridge.py` 2.5s 部署断言）。
3. **V1.0 纯单机离线边界声明（对齐 `AGENTS.md` 避免无效返工）**：
   - V1.0 锁定**纯单机离线 PvE（带阵营互斗模拟活战场）**；C++ 保持清晰的服务端权威代码边界（保留 `HasAuthority()` 习惯与状态/表现解耦），**网络复制（Replication）与独立服务器明确延期至 V2.0**，严禁在 V1.0 期间浪费工期编写死联机同步代码。
4. **资产热替换解耦与离线确定性（Track A 零外网依赖）**：
   - 任何枪械、配件、干员、建筑道具的外观引用必须经由 `data/visual_registry.csv` 读取，**禁止在 C++ 中写死 `/Engine/BasicShapes/Cube` 拼装外观**。
   - **Track A 必须 100% 离线确定性跑通**（使用本机已验证存在的 UE 5.9 `Templates` 官方 Manny/Variant_Shooter 骨架动画 + Blender 5.2 Cycles 烘焙 PBR）；Quixel Megascans 与 Fab 商业包归为 **Track B 零代码热替换选项**（不阻塞离线开发）。
5. **不留“临时毛坯”过关**：工单完成后必须截图并由 AI 亲自用 `read_file` 看图，对照 `02_ART_BIBLE_APEX_STYLE.md` 的《12 条去毛坯红线》逐条核验；只要仍像灰盒、方块人、纯文本卡片，**强制退回返工，不得标为 VERIFIED**。

### 5.3 单张工单标准作业流程（SOP）
1. 打开 `07_ENGINEERING_TASKS_ROADMAP.md`，领取状态为 `TODO` 且前置依赖均为 `VERIFIED` 的下一张工单 `WO-XXXX`。
2. 精读对应专项文档章节，确认接口契约、资产路径与色板/尺寸参数。
3. 将工单状态改为 `IN_PROGRESS`，按规格实施代码 / Blender 脚本 / UE Python 资产生成 / UMG 构建。
4. 执行四步自检：
   - `python tools/validate_data.py`（数据零错误）
   - `tools/build_ue.ps1`（C++ 零警告/零错误编译通过）
   - 运行对应自动化测试（单测 / PIE / 冒烟）
   - 截取高分辨率游戏实机截图并**亲自看图验收**（记录路径至 `reports/v1_progress/`）
5. 全部通过后，在 `07_ENGINEERING_TASKS_ROADMAP.md` 中更新该工单状态为 `VERIFIED` 并附上截图路径与帧率记录，再接下一单。
