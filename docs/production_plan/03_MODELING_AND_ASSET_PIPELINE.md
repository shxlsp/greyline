# 03 — 高精度建模、骨骼动画与资产管线（Blender 5.2 + UE 5.9 + Fab 混合路线）

> **核心目标**：彻底淘汰“手写 Python 顶点拼 OBJ”和“用基础 Cube/Cylinder 拼枪与胶囊兵”的低端做法，建立一套 **100% 可由 AI 自主跑通、画面达到高工艺工业科幻水准、同时支持零代码热替换 Fab 商业 3A 包** 的资产与骨骼管线。

---

## 一、离线确定性主轨（Track A）+ 在线热替换轨（Track B）双轨资产策略

> **独立审计实测确认**：本机 `C:\Program Files\Epic Games\UE_5.9\Templates\` 已离线内置 `SKM_Manny_Simple` 人形骨架、`Variant_Shooter` 完整 FP/TP 射击动画蓝图与 ControlRig（`ABP_FP_Weapon`、`ABP_TP_Rifle`、`Ctrl_HandAdjusment`、`FP_Rifle_Shoot_Montage`）及 `Weapons` 原型骨骼；而 Quixel Megascans 未缓存于本机，需联网登 Fab。因此强制切分双轨，确保受管离线环境 100% 不受阻：

| 轨道 | 负责内容 | 产出方式 | 优势 |
|---|---|---|---|
| **Track A（100% 离线确定性主轨）** | ① 第一人称双臂与第三人称标准 Manny 骨架 + `Variant_Shooter` 射击/持枪/跑跳动画与 ControlRig 底座；<br>② **8 把 S 级英雄枪 + 13 把模块化变体枪**、33 配件、6 干员与 3 阵营装甲蒙皮、Apex 补给箱/死亡盒/气密门/空投舱、14 件 2064 工业科幻硬表面大红、28 件模块化建筑套件及 Cycles 烘焙 2K PBR 贴图/TrimSheets/Decals | 直接导入本机 `UE_5.9\Templates\TemplateResources\High\` 官方免版权资产 + Blender 5.2 可复现脚本（Boolean 机械切口 + Bevel + WeightedNormal + Cycles ORM/Normal/Curvature 烘焙 + 标准 `SOCKET_*`） | **0 预算、0 外网依赖、立刻消灭胶囊人与无手浮空枪**，全脚本可迭代精修 |
| **Track B（可选在线零代码热替换轨）** | 联网状态下从 Fab / Quixel Megascans 免费领取或购买的写实 PBR 材质包、3A 枪械动作包、写实战术干员包 | 统一经由 `data/visual_registry.csv`（含 `ik_retargeter_path` 与 Socket 校验）查表覆盖 | 随时下载任意 3A 商业包只需填 1 行 CSV 路径，**0 行 C++ 重写，所有配件/命中判定/动画自动兼容** |

---

## 二、视觉注册表架构（`data/visual_registry.csv`）

在 M10 建立统一数据驱动外观表，**彻底移除 C++ 中散落的硬编码 `BasicShapes/Cube` 视觉拼装**：

```csv
asset_key,category,mesh_path,anim_bp_path,ik_retargeter_path,material_override_0,material_override_1,scale_xyz,offset_xyz,socket_profile
W_AR556,Weapon,/Game/Assets/Weapons/SK_W_AR556.SK_W_AR556,/Game/Assets/Anims/ABP_Weapon_AR.ABP_Weapon_AR,,/Game/Materials/Instances/MI_Weapon_Gunmetal,,1|1|1,0|0|0,PROF_AR
OP_ASSAULT,Operator,/Game/Assets/Characters/SK_Op_Assault.SK_Op_Assault,/Game/Assets/Anims/ABP_Operator.ABP_Operator,,/Game/Materials/Instances/MI_Op_Assault,,1|1|1,0|0|0,PROF_HUMANOID
AI_HELIOS_0,Enemy,/Game/Assets/Characters/SK_AI_Helios.SK_AI_Helios,/Game/Assets/Anims/ABP_EnemyAI.ABP_EnemyAI,,/Game/Materials/Instances/MI_AI_Helios,,1|1|1,0|0|0,PROF_HUMANOID
PROP_SUPPLY_BIN,Container,/Game/Assets/Props/SK_ApexSupplyBin.SK_ApexSupplyBin,/Game/Assets/Anims/ABP_SupplyBin.ABP_SupplyBin,,/Game/Materials/Instances/MI_SupplyBin_Std,,1|1|1,0|0|0,PROF_CONTAINER
RED_STAR_CORE,Relic,/Game/Assets/Relics/SM_Relic_StarCore.SM_Relic_StarCore,,,/Game/Materials/Instances/MI_Relic_StarCore,,1|1|1,0|0|0,PROF_RELIC
```

- C++ 新增 `UGreylineVisualRegistrySubsystem`（`UGameInstanceSubsystem`）：游戏启动时解析 `data/visual_registry.csv`，提供 `LoadSkeletalMesh(Key)`、`LoadStaticMesh(Key)`、`LoadAnimClass(Key)` 与回退告警日志。
- `validate_data.py` 与 UE 导入脚本强制校验 `socket_profile` 对应的必选 `SOCKET_*` 存在且轴向正确，防止 Track B 替换外部资产时瞄具或握把错位。
- **打包/Cook 防丢资产铁律**：由于资产经由 CSV 字符串软引用，必须在 `Config/DefaultGame.ini` 的 `[/Script/UnrealEd.ProjectPackagingSettings]` 节显式配置 `+DirectoriesToAlwaysStageAsNonUFS=(Path="data")` 及 `+DirectoriesToAlwaysCook=(Path="/Game/Assets")`（并包含 `/Game/UI`、`/Game/Materials`、`/Game/VFX`、`/Game/Audio`、`/Game/Characters`、`/Game/Variant_Shooter`）。

---

## 三、Blender 5.2 高工艺硬表面建模规范（`tools/blender/`）

### 3.1 统一 CLI 调用规范
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P "tools\blender\<script>.py" -- --out "ArtGen\FBX\<out>.fbx" --qa "reports\v1_progress\qa_renders\<name>.png"
```

### 3.2 高工艺硬表面建模必选工艺栈（禁止低模方块！）
任何 `tools/blender/` 建模脚本必须遵守以下 6 条硬工艺标准：
1. **三级形体细节**：
   - **一级主剪影**：符合 Apex 45°/22.5° 斜切语言，严禁单一长方体；
   - **二级结构件**：凹槽面板、机械铰链、皮卡汀尼导轨（Array 阵列齿槽）、散热孔（Boolean 差集）、防滑护木凹纹、握把人体工学曲线；
   - **三级微细节**：六角螺栓头、锁紧卡扣、挂绳环、编号刻槽。
2. **倒角 + 加权法线（锐利反光核心秘诀）**：
   - 每个硬表面组件必须加 `Bevel` 修改器（`width=0.002~0.008m`, `segments=2~3`, `limit_method='ANGLE'`, `angle_limit=30°`）+ `WeightedNormal` 修改器 + `Shade Auto Smooth`，让所有边缘在 Lumen 光照下呈现真实金属高光折边！
3. **贴图烘焙（Blender Cycles Bake）**：
   - 为每件英雄资产（枪械/干员甲/大红/空投舱/补给箱）自动展开无重叠 Smart UV，利用 Cycles 或几何属性烘焙 2K 贴图集：
     - `T_<Name>_D.png`（BaseColor：60/30/10 Apex 涂装 + 编号喷涂 + 面板色差）
     - `T_<Name>_ORM.png`（R=Ambient Occlusion, G=Roughness 含边缘磨亮与凹槽积尘, B=Metallic）
     - `T_<Name>_N.png`（Tangent-Space Normal Map）
     - `T_<Name>_C.png`（Curvature 边缘磨损遮罩，供 UE `M_Master_HardSurface` 动态调旧化）
4. **标准 UE 坐标与挂点（Sockets）**：
   - 单位公制 `1.0`，武器枪口朝向 `+X`（与 UE 前向完全一致），导出 FBX 使用 `global_scale=1.0`, `apply_unit_scale=True`, `mesh_smooth_type='FACE'`，并在导出前创建 Blender Empty 对象命名 `SOCKET_*`（UE 导入 FBX 自动转成原生 Mesh Socket！）。
   - **枪械必选 Socket 列表**：
     - `SOCKET_Muzzle`（枪口正中心前端，粒子/射线/消音器挂载点）
     - `SOCKET_Optic`（机匣顶部导轨准心对齐基座）
     - `SOCKET_Grip`（护木下导轨前握把挂点）
     - `SOCKET_Mag`（弹匣井中心，换弹动画与扩容弹匣挂点）
     - `SOCKET_Stock`（机匣尾部枪托接口）
     - `SOCKET_ShellEject`（抛壳窗外侧，+Y 弹出方向）
     - `SOCKET_LeftHandIK`（左手扶护木的精确 IK 目标点，装前握把时动态切至握把的 `SOCKET_LeftHandIK`！）
5. **自动四视角 QA 渲染校验（`tools/blender/qa_turntable.py`）**：
   - 每个脚本生成 FBX 后，立即在 Blender 内使用三点影棚光（Cycles/EEVEE）渲染一张 1920×1080 **四宫格检验图**（左视图、右视图、45°英雄透视、线框/尺寸标尺图），保存至 `reports/v1_progress/qa_renders/`，AI 必须用 `read_file` 目视审核轮廓与比例后方可导入 UE！

---

## 四、核心资产生产清单与面数/贴图预算

### 4.1 武器与配件资产（分级量产铁律：8 把 S 级英雄枪 + 13 把模块化变体 + 7 套共用动画骨架）
**大厂反稀释原则**：保留全部 21 个 `weapon_id`（100% 兼容 `weapons.csv`、`GreylineCoreTests.cpp` 与 `test_bridge.py`），但坚决杜绝平均用力把 21 把枪做成 65 分粗糙货！采用 **Hero Tier-S 优先 + 平台模块化变体** 策略，并强制规定：**每把变体枪必须与基础英雄枪存在 ≥2 个结构模块（枪管/护木/弹匣/枪托）的真实几何差异 + 专属材质工艺，严禁纯换色敷衍！**

| 动画与平台骨架（共 7 套） | S 级英雄标杆枪（8 把，优先拉满工艺） | A 级模块化平台变体（13 把，复用动画+独立结构件） | 标志性造型特征 & LOD0 面数 |
|---|---|---|---|
| `ANIM_AR_WESTERN` | **`W_M4A1`**（M10.5 首把样板标杆枪） | `W_AR556`, `W_SCAR17`, `W_SR25`, `W_MK14` | 镂空 M-LOK 护木、斜切模块化机匣、战术照门、伸缩/重型狙击托（18k~28k tris） |
| `ANIM_AR_AK` | **`W_AK762`** | `W_AK74U`, `W_ASVAL`, `W_SVD`, `W_S12K` | 冲压斜切机匣、大弧度/盒式弹匣、一体多孔微声管（ASVAL）、连喷制退口（18k~26k tris） |
| `ANIM_BULLPUP_PDW` | **`W_P90`** | `W_AUG` | 无托后置/顶置半透明供弹、人体工学镂空枪体（20k~25k tris） |
| `ANIM_SMG_COMPACT` | **`W_VECTOR`** | `W_SMG9`, `W_MP5`, `W_UMP45` | Vector 下倾式反冲机匣+长直弹匣；紧凑折叠骨架托（15k~22k tris） |
| `ANIM_SG_PUMP` | **`W_M870`** | — | 下管泵动护木 + 顶导轨 + 散热孔防烫罩（16k~22k tris） |
| `ANIM_SR_BOLT` | **`W_AWM338`** | — | 拇指孔精密狙击托 + 重型开槽长枪管 + 可动栓动拉机柄（24k~32k tris） |
| `ANIM_HG_PISTOL` | **`W_P92`** & **`W_DEAGLE`** | `W_G18` | 可动回膛套筒；Deagle 粗犷三角重枪管（Apex Wingman 级厚重金属感，12k~18k tris） |

**33 个配件精细化规范（严格对齐 `data/attachments.csv` 真实分布：`8 + 7 + 6 + 7 + 5 = 33`）**：
- **瞄具（8 款）**：`AT_OPT_RED`（红点）、`AT_OPT_HOLO`（全息）、`AT_OPT_MICRO`（手枪微型红点）、`AT_OPT_2X` / `3X` / `4X` / `6X`（变倍/狙击高倍镜）、`AT_OPT_THERM`（1.6× 热成像镜罩与护盖）；低倍镜片挂 `M_Master_Optics_Lens` 实现真实视差红点/全息环。
- **枪口（7 款）**：`AT_MUZ_COMP`、`AT_MUZ_SUPP`、`AT_MUZ_FLASH`、`AT_MUZ_HEAVY`、`AT_MUZ_CHOKE`（霰弹收束器）、`AT_MUZ_PISLSUP`（手枪紧凑消音）、`AT_MUZ_BIGSUP`（重狙大口径消音）。
- **前握把（6 款）**：垂直战术握把、斜角三角握把（AFG）、轻量化骨架指挡等 6 款。
- **弹匣（7 款）**：双色聚合物带余弹观察窗弹匣、加长扩容弯匣、透明壳体/鼓形弹匣、防滑拉环等 7 款。
- **枪托（5 款）**：骨架折叠托、重型狙击托腮托、战术轻量伸缩托等 5 款。

### 4.2 第一人称手臂与骨骼武器动画（`Content/Assets/Anims/` — 严防模板包断引！）
1. **UE 5.9 官方模板原路径挂载铁律（实测避坑）**：
   - `UE_5.9\Templates\TemplateResources\High\` 中的 `Characters` 与 `Variant_Shooter` 内部 `.uasset` 硬依赖挂载路径 **`/Game/Characters/`** 与 **`/Game/Variant_Shooter/`**；**严禁裸复制到 `/Game/Assets/...` 导致骨架与材质断引！**
   - 原样拷贝到 `/Game/Characters/` 与 `/Game/Variant_Shooter/` 后，新建纯 C++ **`UGreylineFPAnimInstance` / `UGreylineTPAnimInstance`** 直接读取 `AGreylineCharacter` / `AGreylineEnemyAI` 状态，**只复用模板里的原始 `AnimSequence` / `BlendSpace` / `Montage` / `ControlRig`，绝不依赖 `BP_ShooterCharacter` 或 `BPI_Shooter`！**
2. **第一人称双臂（`SK_FP_Arms`）**：
   - 基于 `/Game/Characters/` & `/Game/Variant_Shooter/` FP 双臂骨骼并叠加 Blender 制作的 **Apex 分段战术手套 + 腕部全息状态环 + 袖口护甲**（按 6 干员切换材质实例）。
   - 开启 UE 5.9 原生 `EFirstPersonPrimitiveType::FirstPerson` 独立近平面渲染（`FirstPersonFieldOfView` 与世界 FOV 独立，绝不穿墙）；在 `ADSAlpha == 1.0` 时强制锁定瞄具光学中心轴对齐相机 `(LocalY=0, LocalZ=0)`，并在 M10.5 验证 10m/35m/75m 红点视差归零误差 `< 0.15°`。
3. **反僵尸动画方案（Official Base + 2-Bone IK + C++ 程序化弹簧，绝不靠纯 Python 手敲有机关键帧！）**：
   - 武器带可动骨骼：`root`、`b_bolt`、`b_mag`、`b_trigger`、`b_selector`。
   - 7 套枪族动画全部基于模板射击/闲置底座 + **左手 2-Bone IK 精准吸附（`SOCKET_LeftHandIK` → 换弹中段动态切至 `SOCKET_Mag` → 空仓拉栓切至 `SOCKET_Bolt`）** + C++ 弹簧阻尼微动效（冲刺斜举、滑铲倾角 `-18°`、掏枪上膛、检视旋转、扎针/插护甲板），既自然流畅又可由 AI 100% 稳定维护！

### 4.3 第三人称角色与敌方三阵营骨骼模型（UE→Blender 往返蒙皮铁律！）
- **严禁在 Blender 里凭空新建同名 Manny 骨骼**（否则导入 UE5 后肩肘骨骼轴向错乱导致畸形扭曲！）。必须严格执行以下两种经过验证的安全工艺之一：
  1. **标准方案（UE→Blender 往返 FBX 蒙皮）**：先由 UE Python (`AssetExportTask`) 导出 `/Game/Characters/.../SKM_Manny_Simple.fbx` → Blender 导入时设 `automatic_bone_orientation=False, ignore_leaf_bones=False` → 完整保留原 `root` 骨架层级（**严禁外包多余的 `Armature` 根节点！**）→ 将 6 名干员与 3 阵营轮廓护甲刚性绑定（`1.0` 权重绑定至 `head`/`spine_03`/`clavicle_l/r`/`upperarm_l/r`/`thigh_l/r`）覆盖在哑光战术内衬底座上 → 导出 FBX（`add_leaf_bones=False`）→ 导入 UE 时直接 Target 指向现有 `SK_Mannequin` 骨架！
  2. **零畸变备选方案（骨骼 Socket 刚性挂载装甲件）**：角色主体直接用暗色战术材质版 `SKM_Manny_Simple`，头盔/胸甲/护肩/背包作为高精硬表面 `UStaticMesh` 直接挂载到对应骨骼 Socket 上，100% 零蒙皮畸变且支持阵营与干员模块化换装！
- **命中部位精准绑定**：在骨骼 `head`、`spine_03`/`pelvis`、`upperarm/thigh` 上挂隐形精准 PhysicsAsset 碰撞体（保留 `Head` / `Torso` / `Limb` Tag 100% 兼容现有穿透算法！）。
- **第三人称 AnimBlueprint（C++ `UGreylineTPAnimInstance` + 模板动画底座）**：8 方向 Locomotion BlendSpace、蹲伏姿态、UpperBody AimOffset（枪口真实指向目标！）、开火后坐、受击 Flinch 蒙太奇、倒地 Physics Ragdoll（阵亡后真实物理倒地，立即关闭 `CustomDepth` 防止热成像持续亮尸，并在身旁生成 Apex 风格死亡战利品盒！）。

### 4.4 世界交互实体与 14 种大红模型
| 实体类别 | 模型资产规范（对标 Apex 工艺） | 交互动画/表现 |
|---|---|---|
| **Apex 式物资补给箱**（6 类容器） | 弧形倒角双液压杆翻盖补给箱 / 立式军械柜 / 加密重型保险箱 / 医疗急救舱 / 文件终端柜 | 按 F 搜刮时盖子平滑液压开启 + 内部亮起对应最高稀有度内衬微光 |
| **死亡战利品盒（Deathbox）** | 棱面斜切装甲盒，正面嵌全息屏幕显示阵亡者代号，顶部发光条颜色实时匹配箱内最高稀有度物品（白→红） | 敌人倒地瞬间弹出落地（带小弹跳物理与落地音效） |
| **3 座密钥房气密门** | 厚重双开斜切钛合金防爆气密门 + 侧边发光刷卡终端屏 + 门顶红/绿状态灯槽 | 刷卡瞬间屏幕变绿→两侧液压门向墙内滑开→释放白雾泄压特效 |
| **曼德尔加密破译站** | 3.2m 高三棱柱工业量子终端，顶部悬浮旋转棱镜与 3 块弧形数据全息屏 | 破译时棱镜加速旋转+脉冲光环升空；完成后底座弹出金红曼德尔核心箱 |
| **轨道空投舱（Drop Pod）** | 仿 Apex 补给舱：六棱耐热装甲锥体 + 红白斜纹 + 底部 4 个反推喷口 | 降落时喷出橙焰与气浪→着陆震屏扬尘→三面装甲板液压展开，红烟袅袅升空 |
| **14 种大红收藏品** | **2064 硬表面工业科幻高精模型**（全部重塑为棱面/精密机械/晶体构型：星核共振多面体、赫利俄斯鎏金狮徽匣、轨道量子天文仪、超算刀片阵列、切割海洋棱晶、钛金战鹰阵列等，3,000~8,000 tris，严禁做僵硬有机雕塑！） | 检视时手前高清展示；带出后永久实体化摆放在「方舟七号」大红陈列架上！ |
| **模块化工业建筑套件（28 件）** | 4m/8m 宽斜切外墙板、带窗框双层玻璃幕墙、结构 H 型钢柱、金属格栅走道与护栏、工业楼梯、空调通风管道、龙门吊桁架、波纹集装箱（带门锁杠与角件）、水泥防撞墩、雷达天线、储油罐、滑索塔柱 | 全部对齐 100cm 网格、自带简化盒体碰撞、开启 Nanite，挂 `M_Master_Arch_WorldAligned` |
