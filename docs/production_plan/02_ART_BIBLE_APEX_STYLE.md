# 02 — APEX 级美术圣经与审美硬标准（去毛坯铁律）

> **核心目标**：彻底根除当前截图中的“灰水泥鞋盒 + 干裂泥巴地 + 胶囊玩具人 + 2005 裸框 UI”观感，建立一套**可量化、可代码化、任何 AI 都能严格照抄执行的《Apex 英雄》工业科幻审美标准**。

---

## 一、《Apex 英雄》视觉 DNA 的五大核心解码

为什么《Apex 英雄》（世界尽头 / 奥林匹斯 / 风暴点 / 电力区域）即使中低画质也显得极其高级、锐利、现代？绝不是靠堆百万面写实泥土，而是靠以下 5 条可复刻的硬设计法则：

1. **60 / 30 / 10 高工艺工业色块分层（Clean Material Zoning）**
   - **60% 基底色**：干净、克制、低饱和的建筑冷灰白（`#C8CFD6`）、深枪钢（`#2A3038`）、湿润深沥青（`#1E2228`）——让画面通透、绝不脏乱发泥。
   - **30% 结构层**：深色骨架钢梁（`#1A1E24`）、哑光复合护板（`#4A5563`）、做旧集装箱漆面（饱和度严格控制在 `0.25~0.42`）——拉开明暗层次与硬表面体积感。
   - **10% 高纯度视觉引导点（Focal Accents）**：仅用于**可交互物、地标标识、阵营涂装、关键路线引导**——Apex 经典燃焰橙（`#FF5A24`）、全息青（`#1FE4FF`）、警示黄（`#F5B82E`）、危机红（`#FF334B`）。**严禁滥用大面积发光灯带（防止廉价赛博风）！**

2. **标志性几何语言（45° / 22.5° 切角与结构肋）**
   - **铁律：场景、枪械、道具、UI 中禁止出现任何裸露的 90° 尖角无细节立方体！**
   - 所有建筑外立面必须带：**斜切角檐口、竖向/横向结构加强肋（Ribs）、内凹面板接缝（Panel Recess）、角落加固钢包边、空调外机/管线/楼梯扶手/标识号喷漆**。
   - 所有道具/掩体必须遵循“主形体 + 倒角 + 紧固件/拉手/警示条”三级结构。

3. **强可读性轮廓（Silhouette First）**
   - 玩家在 100 米外扫一眼，必须瞬间分辨：① 哪里是高价值主楼（高耸斜切轮廓 + 橙白赫利俄斯徽标）② 哪里能走/能爬（黄色涂装滑索柱/爬梯边缘/翻越白条）③ 哪里是掩体（人高 1.85m 站姿掩体 vs 1.05m 蹲姿掩体）④ 谁是敌人（冷暗剪影与亮色背景形成明显明度反差）。

4. **精密微表面质感（PBR Micro-Detail & Edge Wear）**
   - 表面不能死平：用 **Curvature/Edge-Wear 边缘掉漆 + 微划痕粗糙度变化（Roughness Variation `0.28~0.75`）+ 细节法线（Detail Normal）+ 地面水渍/轮胎印/编号喷漆贴花（Decals）** 制造 3A 工业材质触感。

5. **电影感冷暖对比光照（Golden-Coastal / High-Contrast Rim Lighting）**
   - Apex 极少用发灰发白的顶光！采用 **低角度暖金色阳光（Pitch `-22° ~ -28°`，色温 4800K）+ 冷青蓝色天空补光（SkyLight 7500K）+ 克制体积雾拉开远中近三层空气透视**，让受光面温暖锐利、阴影面清冷通透，彻底消除“死黑阴影”或“过曝发白”。

---

## 二、项目唯一官方色板（Design Color Tokens）

所有材质（UE Material）、Blender 贴图、UI 控件（UMG）必须引用此表数值，严禁随手取色：

### 2.1 场景与工业建筑色板
| Token 名 | Hex | 用途 | 推荐 Roughness / Metallic |
|---|---|---|---|
| `COL_ARCH_PORCELAIN` | `#CFD5DC` | 核控塔/高科技洁净外墙复合板 | `R=0.42, M=0.08` |
| `COL_ARCH_CONCRETE` | `#565E68` | 结构混凝土墙柱、防波堤 | `R=0.82, M=0.00` |
| `COL_ARCH_STEEL_DARK` | `#232830` | 钢构桁架、门框、结构肋、武器机匣基底 | `R=0.38, M=0.85` |
| `COL_ARCH_ASPHALT` | `#24282E` | 港口主干道深色细沥青（配湿润水渍变体 `R=0.18`） | `R=0.72, M=0.00` |
| `COL_ACCENT_APEX_ORANGE` | `#FF5A24` | 赫利俄斯标志色、主行动按钮、高危门牌 | `R=0.35, M=0.15` |
| `COL_ACCENT_HAZARD_YEL` | `#E8AF2A` | 吊车、滑索锚点、安全护栏、警示斜纹 | `R=0.45, M=0.20` |
| `COL_ACCENT_TACTICAL_CYAN` | `#1ED8F0` | 破译全息屏、读卡绿灯、侦察扫描波、护盾满值色 | `Emissive 2.0~4.0`（仅小面积点缀） |
| `COL_CONTAINER_RUSTRED` | `#8F3B32` | 货运集装箱（低饱和工业锈红） | `R=0.58, M=0.35` |
| `COL_CONTAINER_SLATEBLUE` | `#335068` | 货运集装箱（工业岩蓝） | `R=0.55, M=0.35` |
| `COL_CONTAINER_OLIVE` | `#4A5844` | 货运集装箱（军工橄榄） | `R=0.60, M=0.30` |

### 2.2 物品稀有度（5 级）与护甲/弹药穿深等级（6 级）严格分离色板
> **防混淆铁律**：`data/items.csv` 与 `validate_data.py` 仅定义 **5 档物品稀有度**（`Common / Uncommon / Rare / Epic / Red`，无 `Legendary`），而护甲/弹药采用 **6 档等级（T1~T6）**。在 `UGreylineUiTheme` 中强制拆分为两个独立查询函数——**`GetItemRarityColor(Rarity)`** 与 **`GetGearTierColor(1..6)`**（同步修正旧版 `GreylineGameLibrary.cpp:428` 将 Uncommon 错映蓝色、Rare 错映金色的混乱）：

| 物品稀有度（5 档，`items.csv`） | 护甲/弹药等级（6 档） | Token | Hex | 用途 |
|---|---|---|---|---|
| **Common** | **T1** | `COL_TIER_1` | `#CBD2D9` | 灰白（普通物资、1 级甲/弹） |
| **Uncommon** | **T2** | `COL_TIER_2` | `#2EE58B` | 战术绿（常见军用、2 级甲/弹） |
| **Rare** | **T3** | `COL_TIER_3` | `#35A7FF` | 科技蓝（精良物资、3 级甲/弹、蓝卡） |
| **Epic** | **T4** | `COL_TIER_4` | `#B56BFF` | 霓虹紫（史诗高价值物资、4 级甲/弹、紫卡） |
| *（无对应物品稀有度，仅装备档）* | **T5** | `COL_TIER_5` | `#FFB82E` | 传奇金（5 级甲、5 级金弹、顶级配件高阶角标） |
| **Red**（大红 / 猩红） | **T6** | `COL_TIER_6_RED` | `#FF3647` | **大红 / 猩红**（14 种大红收藏品、曼德尔核心、6 级甲、金卡/空投红光） |

> **色盲友好配色方案（`UGreylineUiTheme` 内置四套护甲/稀有度色板）**：除默认色板外，必须内置 **绿色盲（Deuteranopia）、红色盲（Protanopia）、蓝黄色盲（Tritanopia）** 三套经验证的高对比护甲与准星配色预设（支持在设置菜单即时切换，作用于分段护甲条、跳字、光柱与准星）。

### 2.3 UI 专属色板（Apex 极简冷峻面板）
| Token | Hex / Alpha | 用途 |
|---|---|---|
| `UI_BG_DEEP` | `#0B0F15` @ 90% | 顶栏、卡片主背景（配合 `BackgroundBlur` 半径 12） |
| `UI_BG_ELEVATED` | `#141B24` @ 94% | 次级容器、表格行悬停底色 |
| `UI_BORDER_SUBTLE` | `#FFFFFF` @ 12% | 1px 精密分割线与切角内描边 |
| `UI_BORDER_ACTIVE` | `#FF5A24` @ 100% | 选中态/聚焦态切角高光边 |
| `UI_TEXT_PRIMARY` | `#F2F5F8` | 一级标题、数字核心值 |
| `UI_TEXT_SECONDARY` | `#8F9DAD` | 次级说明、标签、单位 |
| `UI_HEALTH_WHITE` | `#F4F7FA` | 生命值主条（低血 <30% 切换 `#FF3647` 脉冲） |
| `UI_DAMAGE_LAG` | `#FF5A24` | 掉血/掉甲拖尾残影条（延迟 0.35s 缩回） |

---

## 三、UE 5.9 光照、大气与后处理 Lookdev 规范（RTX 4060 稳 60 FPS）

在 `L_GreylinePort` 关卡中严禁使用默认杂乱光照，必须通过 Python/UE 配置以下精确 Lookdev 组合：

1. **渲染管线锁定（`Config/DefaultEngine.ini`）**：
   - `r.DynamicGlobalIlluminationMethod=1`（Software Lumen GI，兼顾质量与 RTX 4060 8GB 显存安全）
   - `r.ReflectionMethod=1`（Lumen Reflections）
   - `r.Shadow.Virtual.Enable=1`（Virtual Shadow Maps，锐利建筑阴影）
   - `r.AntiAliasingMethod=4`（TSR 时序超分，`r.ScreenPercentage=85`~`100` 可随画质档位调节）
   - `r.PSOPrecaching=1`（强制开启 PSO 管线预编译，消除首次开火/爆炸掉帧卡顿！）
   - `r.Streaming.PoolSize=2400`（锁紧纹理流池，保证 RTX 4060 8GB 显存绝不溢出）
   - `r.CustomDepth=3`（启用 Stencil 深度缓冲，供 `AT_OPT_THERM` 热成像瞄具标亮敌人热源）
   - `r.Nanite=1`（高模静态建筑与场景大道具开启 Nanite；骨骼网格/FP 视模/半透明材质关闭 Nanite）
2. **主太阳与天光（“海岸黄金时刻 / Coastal Golden Hour”）**：
   - **纯太阳动态阴影铁律（RTX 4060 帧率生命线）**：全地图**仅主 `DirectionalLight` 开启 `CastShadows=True`**；所有室内 `RectLight`、应急 `PointLight`、枪口闪光、宝箱微光**一律 `CastShadows=False`** 且设置 `MaxDrawDistance=3500cm` / `MaxDistanceFadeRange=800cm`，严防 VSM 阴影页池爆掉导致掉帧至 40 FPS！
   - `DirectionalLight`：`Pitch = -24°`, `Yaw = 42°`, `Intensity = 6.5 lux`, `Temperature = 5000K`（暖金但不发黄），`AtmosphereSunLight = True`, `CastVolumetricShadow = True`。
   - `SkyAtmosphere`：Rayleigh Scattering 偏微清冷沿海蓝，Mie Anisotropy = `0.82` 营造太阳方向柔光晕。
   - `VolumetricCloud`：**仅在 High / Epic 画质启用**低密度高空层云；Low / Med 档自动降级为高分辨率穹顶云图卡（零体积云开销，天空依然层次丰富）。
   - `SkyLight`：`RealTimeCapture = True`, `Intensity = 0.85`（压住环境光防止阴影发白洗掉对比度！）。
   - `ExponentialHeightFog`：`FogDensity = 0.0028`, `StartDistance = 2800cm`（28 米内极致清澈锐利，120 米外远景海港大楼自然融入冷蓝海雾！），开启轻量 `VolumetricFog`（`ExtinctionScale = 0.35`）。
3. **全局 `PostProcessVolume`（Unbound = True，去发灰核心）**：
   - **Auto Exposure 严格锁死**：`MeteringMode = Manual` 或 `AutoExposureMinBrightness = 0.65`, `AutoExposureMaxBrightness = 1.35`, `AutoExposureBias = 0.0`（彻底杜绝室外过曝发白、进门一片漆黑！）。
   - **Bloom**：`Method = Standard`, `Intensity = 0.28`, `Threshold = 1.6`（只让真正自发光小点微泛高级辉光，不糊屏幕）。
   - **Color Grading（Apex 冷峻电影感）**：
     - `WhiteBalance Temp = 6300K`
     - `Global Contrast = 1.06`, `Global Saturation = 1.04`
     - `Shadows Gain = (0.95, 0.98, 1.03)`（阴影微带冷钢蓝）
     - `Highlights Gain = (1.03, 1.00, 0.96)`（高光微暖）
     - `VignetteIntensity = 0.22`（轻微暗角聚焦中心视野）
   - **室内局部补光**：建筑内部配置 `RectLight`（冷白工业日光灯 5800K）与金库/破译室点缀橙/青应急灯，确保室内明暗层次清晰不死黑。

---

## 四、七大 PBR 母材质体系（`Content/Materials/Master/` — 严防三向投射消解 TrimSheet 细节！）

彻底淘汰 40 个互相独立的脏乱简陋材质，建立 **7 个** 参数化母材质，一切道具/建筑/武器只挂 `MI_*` 材质实例：

| 母材质路径 | 核心特性与节点规范 | 适用资产 |
|---|---|---|
| `M_Master_HardSurface` | 接受 `BaseColorTex` + `ORM`（AO/Roughness/Metallic 通道打包）+ `NormalTex` + `CurvatureMask`（边缘金属磨损露底）+ `TintColor` + `WearAmount` + `DirtAmount` + `EmissiveMask/Color/Intensity` + **Detail Normal 二次微纹平铺** | 所有枪械、配件、空投舱、物资箱、干员装甲 |
| **`M_Master_Arch_TrimSheet`**（新增·建筑立面灵魂！） | **UV 映射 2K 工业 TrimSheet**（高模烘焙凹槽面板线、铆钉肋条、百叶散热口、斜切包边、警示条纹）+ 区域染色遮罩（RGB Mask 独立换色）+ 底部高度污渍 + 边缘掉漆磨损，彻底告别“倒角素面灰盒”！ | 所有建筑外墙立面、门窗框、气密门、集装箱、金属格栅走道、结构柱 |
| `M_Master_Arch_WorldAligned` | **World-Aligned Triplanar 三向世界坐标投射** + 高度渐变潮湿/油污 + Macro Variation 噪声打破大面积平铺重复感（仅用于无需特定面板 UV 的连续大地表与混凝土厚体！） | 沥青路面、大面积混凝土楼板/防波堤、干船坞岩壁与地形台地 |
| `M_Master_Optics_Lens` | 半透明光学镀膜着色器：Fresnel 边缘蓝绿反光 + **切线空间视差投射全息准星（Parallax Reticle）**（在 FirstPerson 独立 FOV 投影下验证 10m/35m/75m 着弹归零 `<0.15°`） | 红点、全息、微红点等光学镜片 |
| `M_Master_Decal_Deferred` | Deferred Decal 母材质，支持 Roughness/Normal 混合，用于地面斑马线、泊位编号 `BAY-04`、机油水渍（低粗糙度反光）、墙体弹孔、警示条纹、赫利俄斯 Logo | 全地图环境叙事与战斗弹痕 |
| `M_Master_Hologram_Emissive` | Fresnel 边缘辉光 + 扫描线滚动 + 柔和深度衰减（DepthFade 消除硬交线），用于破译站全息、撤离光环、武器检视台底座、战术掩体能量面 | 破译站、撤离点、工程掩体、空投信标 |
| `M_Master_Water_Coastal` | 港口深水区材质：SingleLayerWater 或双层法线滚动波浪 + 岸边泡沫深度渐变 + 天空倒影 | 灰港外围深水湾与干船坞积水 |

---

## 五、十二条“去毛坯”视觉审核红线（AI 看图一票否决表）

每张工单完成后，AI 必须截取实机图并用 `read_file` 自审。**以下 12 条命中任意 1 条即判定为 FAIL，必须立即返工**：

1. **禁止贴图拉伸或可见马赛克重复**：如地面沥青出现明显规律网格或巨型干裂纹理（旧版 `06a_keyroom_door_open.png` 缺陷）。
2. **禁止裸露 `BasicShapes/Cube` 素面建筑**：任何一面超过 4 米的墙体若无结构柱/面板线/窗框/管线/喷漆装饰，直接退回。
3. **禁止“无手浮空枪”**：M12 完成后，第一人称持枪画面必须可见符合比例的战术手套与双臂，且护木/握把贴合手掌。
4. **禁止“胶囊拼接玩具兵”**：M12 完成后，任何 AI 或干员必须使用带骨骼蒙皮与正确身体比例的人形模型，严禁圆柱四肢+球头拼装。
5. **禁止 2D 线框黑圆圈倍镜**：M14 完成后，高倍镜开镜必须通过 3D 镜筒景深/光学遮罩着色器实现，严禁 Canvas 画细黑圈叠加全屏。
6. **禁止纯文本色块道具格**：M11 完成后，背包/仓库/商店/搜刮面板中的每一件物品必须显示清晰渲染的 2D 物品图标与稀有度边框光晕。
7. **禁止 `AHUD::DrawHUD()` 静态丑框残留**：M11 完成后，所有大厅与局内界面统一由 UMG+UI 材质渲染，具备明确字体层级（主数字/粗标题/正文/微标）与毛玻璃层次。
8. **禁止中英文叠字、文字裁切或按钮溢出**：在 1920×1080 与 2560×1440 下均需 100% 清晰无重叠。
9. **禁止死黑背光或过曝发白**：画面阴影中建筑结构需清晰可辨，高光面天空与白色装甲不可炸成纯白死区。
10. **禁止悬浮物体与明显穿模**：箱子/油桶/敌人脚底必须贴地，枪管贴墙时启用 First Person Rendering 绝不穿进墙体。
11. **禁止“空旷无限大平地”**：任何玩家站立位置 360° 环视，视野中必须同时存在**近景掩体道具、中景建筑地标、远景海港天际线/吊车/轨道塔**三层景深。
12. **禁止低级荧光灯管乱闪**：除功能性提示（红点、刷卡灯、破译全息、空投红烟、撤离绿标）外，严禁在普通门框/枪身上加高饱和霓虹光条。
