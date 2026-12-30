# 06 — 枪感/身法、战术 AI、Niagara 特效与 MetaSounds 音频精修方案

> **核心目标**：赋予《灰区行动》真正“一开枪就停不下来”的《Apex 英雄》级视听反馈（Juice）与丝滑机动，配合《三角洲行动》的弹甲穿透博弈与高智商战术 AI 压迫感，彻底摆脱当前“打中像点纸片、声音像电子蜂鸣、AI 撞墙直冲”的毛坯手感。

---

## 一、枪感与第一人称相机“灵魂调校”（Apex Kinetic Feel）

### 1.1 程序化微动效叠层（Additive Procedural Motion）
在 `AGreylineWeapon` 与 `AGreylineCharacter` 上接入基于弹簧阻尼器（Spring-Damper）的程序化表现层，叠加在骨骼动画之上：
- **视角拖动延迟（Weapon Sway）**：水平/垂直甩鼠时枪身平滑滞后 `±2.5°` 并弹性回中（ADS 时衰减至 `0.25x` 不妨碍精确瞄准）。
- **步伐律动与落地沉坠（Bob & Landing Dip）**：行走 8 字形微幅摆动；跳落后按垂直速度触发相机与枪身 `3~7cm` 弹性下沉 + 轻微低频闷响。
- **Apex 标志性机动镜头反馈**：
  - 左右横移（Strafe）：相机轻微 Roll 滚转 `±1.8°`；
  - 滑铲（Slide）：相机平滑压低 + Roll 倾斜 `-6.5°` + 动态 FOV 瞬间拉宽 `+6°` + 屏幕边缘细微高速风线特效 + 地面摩擦砂石粒子！
  - 跳铲（Slide-Jump）与滑索脱离：保留水平动量曲线，起跳伴随轻盈助推呼啸音。
- **开火微震与枪口复位**：保留现有 `Plan1 / Plan2` 两套后坐数值契约，额外加入高频微相机抖动（CameraShake，区分步枪干脆震感 / 霰弹重拳感 / 大狙沉重后坐）与枪机/抛壳窗同步高频运动。
- **大厂底层输入手感卫生（Input Hygiene）**：
  - **120ms 跳跃与翻越输入缓冲（Input Buffer）+ 边缘土狼时间（Coyote Time）**；
  - **原始鼠标输入（Raw Mouse Input）**并彻底修复旧版双重 FOV 缩放 Bug（在 `DefaultInput.ini` 设 `bEnableFOVScaling=False`，C++ 改用精确焦距缩放公式 `tan(CurFOV/2) / tan(BaseFOV/2) * AdsSensMult`）；
  - 设置页支持开镜与蹲伏自由切换 **按住（Hold）/ 开关（Toggle）** 模式；
  - **2.5 秒非阻塞开局切入演出**：每局部署瞬间不硬切站桩，播放战术目镜开机扫描线 + 接应快艇引擎远去音 + 枪机拉栓上膛动作（全程 `UiMode==0`、`bRaidStarted==true` 且玩家可立即移动或被 `DebugTeleport`/`-skipintro` 跳过，绝不阻塞自动化测试）。

### 1.2 真正高级的光学瞄具与热成像系统（消灭 2D 线框黑圈！）
- **低倍红点 / 全息（1x / 1.05x）**：使用 3D Blender 精模镜框 + `M_Master_Optics_Lens` 视差投射红点/全息环，在双 FOV 渲染下通过 M10.5 标定测试确保 10m/35m/75m 着弹点与红点中心偏差 `< 0.15°`。
- **中高倍光学镜（2x / 3x / 4x / 6x）**：
  - 彻底删除 `GreylineHUD.cpp` 中旧版 2D Canvas 大黑圈绘制！
  - 采用 **双级专业光学方案**：ADS 进度 `0 → 0.85` 期间枪械平滑抬镜拉近眼睛；`0.85 → 1.0` 无缝淡入 `M_UI_ScopeOverlay` 物理感光学暗角与高精度密位刻度（随呼吸轻微晃动、按 `Shift` 屏息立刻稳如磐石！），镜外采用 `PostProcess` 轻微景深模糊模拟真实贴目感，并按精确焦距缩放灵敏度。
- **热成像光学镜（`AT_OPT_THERM` 1.6×）**：
  - 针对 `data/attachments.csv` 中已有热成像配件，在 `Config/DefaultEngine.ini` 开启 `r.CustomDepth=3`（带 Stencil），接入轻量级后处理材质 `M_PP_ThermalScope`：开镜激活后，场景转为冷暗热成像灰度，带 `CustomDepth` 模板标记的活体骨骼敌人呈高亮橙白热源；**强制启用深度遮挡校验（`CustomDepth <= SceneDepth + 5.0`）严防热成像变穿墙透视外挂**，并在敌人阵亡瞬间调用 `SetRenderCustomDepth(false)` 令尸体迅速降温！

### 1.3 Apex × 三角洲融合的“穿透、插板快修与破甲”反馈闭环
1. **护甲纳米插板快修机制（`ref_id = ARMOR_PLATE`）**：
   - 补齐单机撤离与 Apex 拉电博弈的桥梁：在商店与掉落池新增 `I_ARMOR_PLATE`（单格可堆叠 2~3 片，**使用耗时 3.0s，恢复 +40 点护甲耐久，但每次局内修补令该局有效耐久上限折损 12%** 以保持大厅修甲的经济消耗价值；修补时发出 **18m 半径魔术贴+插板清脆声响** 提醒附近 AI）。
   - `UseQuickHeal()`（`H` 键）严格过滤 `ARMOR_PLATE`，仅通过 `[4]` 轮盘或专用快修键触发，防止残血按 `H` 误插甲。
2. **三态精准受击与破甲反馈**（在 `ReceivePlayerBullet` 与 `RecordTargetDamage` 回传 `bArmorHit`/`bPenetrated`/`bArmorCracked`/`ArmorTier`/`bHeadshot`/`bKilled`）：
   - **钝伤阻挡（未击穿）**：打甲金属闷响 `SFX_Hit_Armor` + 对应护甲色火花 + 护甲色跳字；
   - **高穿穿透（穿甲直伤肉）**：金属穿透脆响 + 护甲微掉与红边穿透跳字，明确告知双方“穿甲弹正在秒肉”；
   - **护甲归零碎裂（Armor Crack）**：目标胸口炸裂对应色六边形能量碎甲粒子 `NS_ArmorCrack_Tier` + **Apex 标志性玻璃/陶瓷爆裂声 `SFX_Armor_Crack`** + 准星旁碎盾图标脉冲！
   - **击杀确认**：红光双十字 + 击杀和弦 `SFX_Kill_Confirm` + 真实 **Physics Ragdoll 倒地** + 弹出稀有度发光死亡盒！
   - **玩家阵亡溯源**：`AGreylineCharacter` 维护 16 条 `FGreylineDamageLogEntry` 环形伤害缓冲，阵亡瞬间拍快照供 KIA 界面展示精确每一枪来源、穿深与 TTK。

---

## 二、战术 AI 大脑升级（NavMesh + 掩体协同 + 首领机制）

彻底升级 `AGreylineEnemyAI`，从旧版“直线向量局部绕障”进化为**真实 NavMesh + 掩体战术状态机 + 小队协同大脑**：

### 2.1 寻路与感知引擎升级（对齐 210m 尺度防全图拉仇恨）
- **原生 UE5 NavMesh 寻路**：接入 `UNavigationSystemV1` + `AAIController`（`AGreylineAIController`），AI 自动走楼梯、跨门框、绕开集装箱与深坑，不再傻傻贴墙磨蹭。
- **双通道拟人感知（按 210m 地图重新标定半径）**：
  - **视觉**：多点射线（头/胸检测，烟雾弹 `AGreylineSmokeVolume` 100% 阻断视线！），视距收紧为 **65~85m（首领 95m）**，玩家蹲姿或掩体探头识别变慢，给足潜行先手权。
  - **听觉**：无消音步枪听觉半径由 95m 调优至 **62m**（消音器衰减至 **22m**）、滑索尖啸 **45~50m**、碎玻璃 **25m**、插甲板 **18m**、冲刺脚步按负重 **10~22m**（夜枭潜行静步豁免）——听觉只给出**最后声源怀疑点（LastKnownPos）**，严禁透视锁头！

### 2.2 战术掩体、阵营动态互斗（活战场灵魂）与三幕节奏导演
- **预烘焙掩体点网格（Tactical Cover Nodes）**：地图构建时自动在所有矮墙、箱角、柱侧标注掩体点与掩体法线方向。
- **阵营互斗与三幕对局节奏（`UGreylineSquadCoordinatorSubsystem` + `AGreylineDirectorActor`）**：
  - 将 `AGreylineEnemyAI` 目标泛化为 `TWeakObjectPtr<ACharacter>` + `EFactionId { Player, Helios, Obsidian }`，让 **赫利俄斯安保（Helios）与黑曜石小队（Obsidian）在距玩家 45m~110m 区间内自动爆发真实枪战交火**！
  - **严格平衡护栏（防地图自己打空或白送满地 T5 装备）**：① AI 互打伤害倍率锁定 **`0.20×`**（枪声热闹但消耗慢）；② 单局环境 AI 互杀阵亡上限 **≤3 人**；③ **首领·铁砧豁免外围互斗**；④ **修复 `GreylineEnemyAI::Die()` 击杀归属 Bug：严格判断 `InInstigator == Player`（或玩家手雷）才计入玩家击杀！**⑤ 自动化测试 `freeze_ai(True)` 时同步暂停互斗。
  - **三幕节奏曲线**：第 1 幕（0~5 分钟·潜入期：外围巡逻与远方零星交火）→ 第 2 幕（5~11 分钟·争夺期：空投舱/破译站聚焦、黑曜石小队巡航压迫）→ 第 3 幕（11~15 分钟·灰潮高潮期：天空电离偏冷、轨道塔放电、游荡猎杀队向活跃撤离走廊外围靠拢，给足预警与博弈但不刷脸）。
- **三大阵营差异化 AI 行为树/状态机**：
  1. **赫利俄斯守备兵（Archetype=0）**：定点巡逻与中距点射；血量 <40% 或换弹时会**寻找最近掩体躲避换弹**再探身输出。
  2. **黑曜石特遣小队（Archetype=1 & 3，3 人编组）**：由 `UGreylineSquadCoordinatorSubsystem` 统一调度——1 人正面压制火力，另 1~2 人沿 NavMesh **侧翼绕后包抄**；若玩家死蹲掩体后超 4 秒，小队会投掷手雷逼迫走位或丢烟推进！对空投和破译站具有高优先级争夺逻辑。
  3. **首领·铁砧（Archetype=2，高血重甲 Boss）**：
     - 两阶段战斗机制：一阶段稳步推进+重机枪/精确步枪长点射压制；**破甲或血量 <50% 进入二阶段**——释放专属重低音通讯警报 + 投掷震撼闪光弹 + 启动肩部强光警示灯，高侵略性短距突进。击败后掉落专属顶级大红与高级房卡高概率池！

---

## 三、全套 Niagara VFX 粒子资产规范（`Content/VFX/` — Template-Clone 安全管线）

> **UE 5.9 实测技术契约**：`NiagaraEditor` 不开放通用 Python 节点图拼装 API。严禁尝试用 Python 从零手写 Niagara Module Stack！统一采用 **「官方模板克隆 + Python 自建 VFX 材质 + C++ `UNiagaraComponent::SetVariable*` 驱动」**：从引擎自带 `/Niagara/DefaultAssets/Templates/`（`DirectionalBurst`、`DynamicBeam`、`BlowingParticles`、`Fountain` 等）克隆出 12 套 `NS_*` 资产，替换挂接 Python 生成的高工艺粒子材质（`M_VFX_ArmorHex`、`M_VFX_Smoke`、`M_VFX_MuzzleFlash`、`M_VFX_GlassShard`），运行期由 C++ 动态传参控制颜色/尺寸/数量！

所有粗糙的静态球体发光与塑料烟雾球（旧版 `AGreylineSmokeVolume` 拼球体！）全部升级为原生 **UE5 Niagara (`UNiagaraSystem`)**：

| 资产路径 | 触发时机与视觉标准 |
|---|---|
| `NS_MuzzleFlash_AR / SMG / SG / SR` | 多层星形火焰 Sprite + 热浪扰动 + 轻量硝烟飘散 + 瞬时橙白点光源；装消音器时自动切换为低亮度细长气体喷流 `NS_MuzzleFlash_Suppressed` |
| `NS_ShellEject_Brass` | 从 `SOCKET_ShellEject` 弹出带旋转物理的黄铜/霰弹红壳，落地弹跳并伴随清脆壳体叮当声 |
| `NS_BulletTracer` | 高速淡金曳光弹道尾迹（每 2 发或狙击每发触发，增强交火空间可读性） |
| `NS_Impact_Concrete / Metal / Asphalt / Flesh` | 按物理材质 `EPhysicalSurface` 分发：水泥碎屑扬尘、金属金亮火花溅射、血雾微粒；同步在命中表面贴上带自动生命周期的弹孔 Decal！ |
| `NS_ArmorCrack_Tier` | Apex 风格护甲击碎：按 T1~T6 护甲颜色炸开六边形能量碎片 + 瞬时微闪光环 |
| `NS_SmokeGrenade_Volumetric` | 真实体积感扩散灰白浓烟粒子（彻底取代静态灰球堆砌！），配合 `AGreylineSmokeVolume` 精准阻断视线 |
| `NS_FragExplosion` | 破片手雷/磁雷爆炸：瞬时白热闪光 + 橙红火球 + 黑烟冲击环 + 碎石抛飞 + 地面焦黑 Decal + 相机震动 |
| `NS_LootBeam_Rarity` | 死亡盒与开启的高级箱上方垂直柔和微光束（白/绿/蓝/紫/金/红，克制高级不刺眼） |
| `NS_Airdrop_Thruster & RedFlare` | 空投舱反推引擎橙焰 + 落地环形气浪尘暴 + 持续升空鲜红信号烟柱 |
| `NS_Extract_Beacon` | 撤离点工业全息围栏光环 + 升腾绿烟/脉冲信号波 |
| `NS_Skill_ReconPulse / EMP / HealField / Boost` | 鹰眼全图扩散青蓝雷达扫描穹顶；夜枭电磁脉冲紫蓝电弧球；长风绿色纳米微粒医疗力场；烈锋脚底喷射微焰 |
| `NS_Ambient_AshMotes` | 灰港空气中微弱飘浮尘埃与最后 3 分钟灰潮临近时高空电离电弧 |

---

## 四、48kHz MetaSounds 分层空间音频架构（`Content/Audio/MetaSounds/` — 离线零外网合成管线）

> **离线安全技术契约**：为确保 Track A 零外网也能产出高质感 48kHz 分层音频，先由 **纯 Python 标准库（`math/struct/wave`）编写离线多通道 DSP 物理合成脚本**（`tools/audio/synth_48khz_wavs.py`，合成瞬态爆鸣层、金属撞针层、滤波室内/室外尾音层、碎甲玻璃/高频爆裂层、无线电 PTT 静噪层、物理表面脚步层），导入 UE 为 48kHz `USoundWave`，再通过 `UMetaSoundBuilderSubsystem` 拼装分层 `MetaSoundSource`（若任一节点签名受限则自动回退 C++ 多层并发 `UAudioComponent` 混合器，确保 100% 不卡死；Track B 可随时替换任意 CC0/商业实录 WAV 并登记 `asset-ledger/asset_ledger.csv`）。

全面升级现有 15 个单薄合成音，建立基于 UE5 **MetaSounds** 的专业立体声场：

1. **枪声四层混合 MetaSound（`MSS_WeaponFire`）**：
   - 输入参数：`CaliberIndex`（8 种口径）、`bSuppressed`、`bIndoors`（射线检测头顶是否有遮挡自动切换！）、`DistanceToListener`、`RemainingMagRatio`（弹匣剩最后 5 发时混入 Apex 同款清脆金属空响提示音，不看 UI 也听得出快没子弹了！）。
   - 四层混合：**近场机械膛爆（Transient Punch）+ 枪机金属撞击声（Mechanical Click）+ 室外远距回荡/室内高频反射尾音（Tail）+ 消音器低通闷响分支**。
2. **核心战斗反馈音库（Apex 爽感灵魂）**：
   - `S_Hit_Armor`（脆响）、`S_Hit_Flesh`（钝响）、`S_Hit_Headshot`（高频金属叮）、**`S_Armor_Crack`（标志性碎盾爆裂声）**、`S_Kill_Confirm`（低沉电子和弦确认）、`S_Ping_Standard / Enemy / Loot`（Apex 式极客清脆标记音）。
3. **动作与物理表面 Foley**：
   - 按脚下 `UPhysicalMaterial` 动态切换脚步声（沥青 / 金属格栅 / 混凝土 / 浅水 / 碎石），区分走/跑/冲刺/滑铲摩擦/翻越抓握/落地重踏。
   - 武器换弹分阶段音频（解锁弹匣→拔匣→插匣→拍机匣/拉枪机）、开镜布料轻擦音、针剂刺入嘶鸣声、刷卡“嘀—气压释放嘶声”、破译站递进警报脉冲。
4. **UI 微交互、真实音量通道与切窗静音**：
   - `SFX_UI_Hover`、`SFX_UI_Click`、`SFX_UI_TabSwitch`、`SFX_UI_AttachSnap`（改枪装配件清脆卡扣音！）、`SFX_UI_BuySell`、`SFX_UI_RedInspect`（摸到大红的传奇和弦提示音！）、`SFX_UI_ExtractSuccess`、`SFX_UI_KIA`。
   - 灰港环境底噪：低频海浪拍岸 + 远处港机钢缆低吟 + 偶发远处无线电静电；大厅播放沉稳冷峻近未来电子战术配乐。
   - **真实音频混音与焦点保护**：将设置页 4 通道滑块接入真实 UE `USoundMix` / `USoundClass`（修复旧版 `MasterVolumeMult` 空转问题），并接入 `FApp::SetUnfocusedVolumeMultiplier(0.f)` 实现 Alt-Tab 切出窗口自动静音！
5. **战术无线电通讯与动态声波字幕（彻底拒绝廉价机械 TTS！）**：
   - 干员与指挥官“方舟中枢”在关键节点（进港、技能、空投、破译、3 分钟灰潮、击杀首领、撤离倒数）触发 **真实无线电 PTT 静噪咔嗒声 + 干员专属频率遥测短音 + 右上角高工艺声波头像字幕卡**；`data/operator_voicelines.csv` 保留可选 `audio_asset_path` 供日后无缝接入真人配音，V1.0 绝不用廉价 TTS 毁掉高级感！
