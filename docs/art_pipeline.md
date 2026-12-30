# Greyline 美术管线规范 v2（2026-12-30）

> 目标：AAA 游戏设计标准。参考 Apex 的**形体语言与材质体系**（原创实现，不抄素材/造型）；
> 枪械与场景保持三角洲式写实军事打底。Joshua 定版：Blender 建模，现地图/人物模型推翻重做，
> 先样板过闸再铺量。细节/材质验收线以 `docs/apex_art_standard_v2.md`（Aubrey 的 Muse 产出）为准，本文管流程/预算/命名，冲突处按 v2 标准。v1 样板未过 Joshua 视觉闸（细节太少、材质难看），v2 起禁止纯色块样板。

## 1. 环境与工具链

| 项 | 定版 |
|---|---|
| 建模 | Blender 5.2.6 LTS（`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`，不在 PATH，用全路径） |
| 引擎 | Unreal Engine 5.9，Windows PC，RTX 4060 8GB / 1080p ≥60 FPS 为性能基线 |
| 通用库 | `tools/blender/apex_lib.py`（倒角+加权法线、截面放样、Socket、UE 导出）、`tools/blender/qa_turntable.py`（影棚 QA 渲染） |
| 样板脚本 | `tools/blender/art_sample_v2.py`（可重跑，含程序化 PBR 贴图生成，产物见 §8） |
| UE 导入 | `tools/ue_import_art_sample_v2.py`（导入贴图+建 M_ArtV2_* 材质+网格+场景，经 `tools/invoke_ue.ps1` 启动） |
| 版本管理 | Git LFS：`.blend/.fbx/.uasset/.umap` 入 LFS，`.uasset/.umap` lockable，改前占锁 |
| 第三方资产 | 入库前登记 `asset-ledger/asset_ledger.csv`；自研程序化资产在报告中注明脚本来源 |

## 2. 形体语言（Apex 参考拆解要点，原创落地）

1. **轮廓优先**：远距离先读剪影。干员靠头盔鳍/肩甲层叠/背包气瓶读身份；POI 靠檐口、斜撑、灯柱读功能。
2. **大色块分区**：每件资产 3 个主色以内——瓷白主壳（0.85,0.88,0.90）、石墨结构（0.055,0.065,0.08）、
   安全橙识别带（1.0,0.24,0.04）；青色自发光只作小面积功能点（面甲、标识、灯带），禁止大面积霓虹。
   色值以 §4 材质表为准，本文其他处引用色值与 §4 不一致时按 §4 执行。
3. **斜切面代替直角**：主平面带 5°–20° 倾角，边缘必倒角（硬表面 2–30mm，2 段）+ 加权法线；
   严禁尖角素面方块（apex_lib 默认工艺，违反即返工）。
4. **层叠与分缝**：甲片、百叶、肋条、翻盖线制造中距离细节密度；分缝深度 ≥8mm 才在 1080p 可读。
5. **不对称识别件**：每名干员 1 个单侧标识（通讯鳍/臂章/涂装带），换皮时只换识别件与配色。
6. **功能可读**：掩体高度、窗洞、灯具、补给箱一眼可判玩法功能，不做纯装饰灰盒。

## 3. 建模规范（Blender）

- **单位/坐标**：公制 1.0，1 Blender 单位 = 1m；+X 前、+Y 右、+Z 上（与 UE 一致，导出 axis_forward=X / axis_up=Z）。
- **原点**：干员件原点 = 对应骨骼 Socket；POI 模块原点 = 底面中心，落在 2m/4m 网格上。
- **比例基准**：干员身高 1.80m；门洞 2.1m；掩体（蹲姿）1.08–1.12m；墙段高 4.0m、宽 4.0m；地台 2×2m。
- **网格外挑容差**：2m/4m 网格约束的是模块占地与对接面（墙段宽、檐柱距、地台边长须落在网格上，
  对接面拼装无缝）；檐口、顶盖、斜撑、灯臂等非对接件允许外挑出网格，单侧外挑深度 ≤0.35m
  （样板实测：Canopy4m 包围盒 4.20×2.34m、Wall4m 4.04m 宽，均属此类），但不得侵入相邻模块
  对接面与通行净空（门洞 2.1m 高、通道宽以关卡设计为准）。验收量对接面与净空，不以包围盒判违规；
  独立摆放件（掩体、补给箱等）不受网格约束，只守比例基准。
- **面数预算**（三角面，LOD0）：干员整套 ≤30k（v2 细节层上调，单件以整套为准）；POI 单模块 ≤8k；单 POI 装配 ≤60k；单件材质槽 ≤6。
  超预算先减倒角段数/圆柱分段，不许靠贴图掩盖形体问题。
- **拓扑**：硬表面以四边面+倒角为主；布尔后清理孤立顶点；合并前 apply 全部修改器。
- **UV**：样板阶段 Smart UV Project（66°）+ TrimSheet 功能带；正式资产需手工 UV、纹素密度统一
  （角色 1024px/m、建筑 512px/m 起步），UV2 光照图由 UE 生成。
- **命名**：`SM_Op_<系列>_<件>`（干员）、`SM_POI_<场景>_<件>`（模块）、材质槽 `MI_Art_*`；
  Socket 空对象 `SOCKET_*`。禁止默认名（Cube.001 等）入库。
- **源文件**：`.blend` 与生成脚本一起入库（ArtGen/Blend/），FBX 为中间产物同样入 LFS；
  手工雕刻件必须保留可编辑源文件，不只交 FBX。

## 4. 材质标准（PBR）

| 材质槽 | BaseColor | Metallic | Roughness | 用途 |
|---|---|---|---|---|
| MI_Art_Porcelain | (0.85,0.88,0.90) | 0.12 | 0.42 | 主壳/墙面 |
| MI_Art_Graphite | (0.055,0.065,0.08) | 0.78 | 0.40 | 结构/框体 |
| MI_Art_Steel | (0.32,0.36,0.41) | 0.90 | 0.30 | 金属件/气瓶 |
| MI_Art_Orange | (1.0,0.24,0.04) | 0.15 | 0.38 | 识别带 |
| MI_Art_Hazard | (0.92,0.68,0.14) | 0.18 | 0.46 | 警示纹 |
| MI_Art_Fabric | (0.075,0.09,0.08) | 0.00 | 0.92 | 织物/包具 |
| MI_Art_VisorCyan | 自发光青 (0.10,0.80,0.92)×2.6 | 0.10 | 0.12 | 面甲/标识 |
| MI_Art_LampWarm | 自发光暖 (1.0,0.75,0.42)×3.2 | 0.00 | 0.30 | 灯具 |

- UE 侧复用现有母材质体系（`Content/Materials/Master/M_Master_*` 与 MI 实例），
  导入脚本按材质槽名映射，不新造母材质；磨损/边缘高光走 TrimSheet（T_ApexTrim）与
  DetailMicro 法线，正式资产补手绘磨损贴图时登记台账。
- 禁止纯黑（BaseColor <0.03）与纯白（>0.95）；自发光强度 ≤4，避免泛光糊成一片。

## 5. 通用资源约定

- **骨架+皮肤分离**：干员 = Manny 骨架（动画复用）+ Socket 刚性装甲套件 + 配色/识别件；
  换皮只换套件与 MI，不动骨架与逻辑。正式蒙皮角色仍须与同一骨架兼容。
- **POI 模块化**：墙/檐/掩体/箱/灯/地台按 2m/4m 网格拼装，新地图与新模式（大灾变等）直接复用模块，
  只换配色与标识；模块碰撞用简单凸包/盒体，不用复杂碰撞。
- **数据驱动**：干员/模式差异走 CSV/DataTable，美术资产只提供形体与材质槽。

## 6. 导出与导入流程

1. `blender.exe -b --factory-startup -P tools/blender/art_sample_v1.py`
   → `.blend`（ArtGen/Blend/ArtSample/）+ FBX（ArtGen/FBX/ArtSample/）+ QA 图 + manifest.json（面数/尺寸/材质槽）。
2. 占看板 UE 资源锁 + 资产锁，确认无残留 UE 进程。
3. `tools/invoke_ue.ps1` 以 UnrealEditor-Cmd 跑 `tools/ue_import_art_sample.py`：
   导入 `/Game/Assets/ArtSample/{Operator,POI}`、按槽名赋 MI、POI 生成简单碰撞、
   校验 bounds/三角面/材质槽、搭建 `L_ArtSample` 对比场景并截图。
4. `python tools/validate_data.py`；改代码时另走 `tools/build_ue.ps1` UBT 编译。
5. 检查 Saved/Logs 无新增 Fatal/Error；截图与基线同角度对比；写 reports/ 文字报告（截图不入库）。

## 7. 验收标准

- **形体**：英雄 45° + 正面 + 侧面三角度，轮廓可读、无素面方块、无穿插/悬空件。
- **材质**：影棚三点光（暖主/冷补/橙轮廓）下色块分区清晰，自发光不过曝。
- **比例**：与 1.80m 干员、2.1m 门洞同框校验；POI 模块对接面网格对齐无缝（外挑容差见 §3）。
- **性能**：面数在 §3 预算内；UE 场景 stat 无异常 draw call 膨胀（单模块材质槽 ≤6）。
- **对比基线**：与 M10.5 样板间截图（reports/v1_progress/m10_5_beauty_shots/）同角度并排，
  新样板须在轮廓、色块、细节密度三项均明显优于旧件才算过闸。
- **流程**：分支提交、互相 review（符合需求 / 不过度设计）、Joshua 最终验收后才批量铺量。

## 8. 样板 v2 清单（feat/art-sample，待 Joshua 过闸）

干员「灰潮突击手 v2」：Undersuit（软质织物）/ Helmet / ChestRig / Pauldron / Forearm /
LegArmor / Backpack，面板分缝+紧固件（间距 8–15cm）+贴花+掉漆磨损，整套 ≤30k 三角面。
POI「灰区检查站 v2」：Floor / Wall（混凝土+窗洞+百叶+管道+标识）/ Canopy / Barrier /
Crate / Mast，真实材质与结构细节。
贴图：8 套程序化 PBR（Base/Rough/Normal/AO，2048²，Rubber 1024²）+ 贴花/标识/警示带，
入 `ArtGen/Textures/ArtSampleV2/` 走 LFS；Roughness 禁单一值，单色连续区 <15%。
密度自检：QA 图含 45°/正面/侧面/背面 + 1m 近景，POI 含 10m/3m/1m 三档，
按 apex_art_standard_v2 §2 逐项打勾；UE 场景截图 + 数值校验 + 双人 review 后交 Joshua 过闸，
过闸前不合并、不铺量。产物与验证见 `reports/art_sample/art_sample_v2_report.md`。