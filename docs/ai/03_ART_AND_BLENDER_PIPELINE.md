# 03 — 美术与 Blender 资产流水线（AI 友好版）

## 1. 分工铁律
Blender（锁定 **5.2 LTS**，当前官方补丁 5.2.6，支持至 2028-07）在本项目里承担：
1. 外购模型与 AI 生成模型的**格式转换、尺寸校正、面数控制、UV/法线修复、碰撞简化、挂点设置、FBX 导出**；
2. 简单几何道具（木箱、金属货架、混凝土墩、路障、管线支架）的**参数化脚本建模**（`bpy` 代码进 Git，可重复生成）；
3. **四视角渲染自检图**（前/后/左/上 + 一张等轴透视），让豆包 Work 用 `Read` 看图验收，不靠想象。

Blender **不承担**：
- 从零手雕写实枪械（准星轴线、供弹与手部结构极易失真）；
- 从零雕刻真人面部与复杂军用护具（交给 MetaHuman 与专业角色包）；
- 大场景地块手绘植被（交给 UE Landscape / PCG 与 Megascans）。

## 2. AI 操作 Blender 的标准方式
优先 **无界面 CLI 批处理**（比 GUI Socket MCP 稳定、可测试、可进版本库）：
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P "tools\blender\process_asset.py" -- --in "in.fbx" --out "out.fbx" --spec "spec.json"
```
- 每个脚本必须：`bpy.ops.wm.read_factory_settings(use_empty=True)` 起干净场景；单位设为**公制 1.0，长度厘米在导出缩放里统一处理**（UE 1uu = 1cm；Blender 1m 导出 FBX 缩放 100，勾选 `Apply Unit Scale` 并在 UE 导入日志确认尺寸正确）。
- 坐标约定：枪械**枪口朝前**，导出 FBX 前确认 Blender 的 `-Y` / `+Y` 与 UE 的 `+X` 前向映射一致（导出轴向设置 `axis_forward='-Z', axis_up='Y'` 或按实测校验脚本输出包围盒轴向，严禁靠记忆盲导，首次必须导一个 100cm 参照立方体截图核对轴向）。
- 材质：Blender 内只保留标准 Principled BSDF（BaseColor / Metallic / Roughness / Normal），导入 UE 后统一替换为项目的母材质实例（方便调脏污/磨损/湿润度），不在 Blender 里堆复杂节点组。

## 3. 资产分级与规范

| 资产类型 | 面数预算（LOD0 参考） | 贴图规格 | 碰撞规范 | 命名前缀 |
|---|---|---|---|---|
| 第一人称主武器（视模） | 4万~8万三角面（含手配件可选） | 4K BaseColor/Normal/ORM 或 2K 起步 | 不需要物理碰撞（只给射线/枪口点） | `SM_FP_`（武器骨骼网格 `SK_FP_`） |
| 世界武器（掉地上/敌人背） | 1万~3万三角面 | 2K | 简单凸包（≤ 4 个） | `SK_W_` |
| 角色士兵（骨骼网格） | 3万~6万三角面 | 2K/4K | 胶囊体为主，骨骼物理后续 | `SK_Char_` |
| 建筑墙板/门框/楼梯模块 | 500~5000 面，视平铺结构 | 2K 平铺材质，模块化 Grid=50cm/100cm | 盒体/自定义简单凸包，禁止复杂面片凹包卡人 | `SM_Kit_` |
| 掩体/箱子/油桶道具 | 2000~15000 面 | 2K | 简单凸包 + 防翻越细条检查 | `SM_Prop_` |
| 大型背景建筑（远景不可达） | 视 Nanite 开启情况而定 | 2K | 简化 Box，玩家不可靠近处可关碰撞 | `SM_BG_` |

- **LOD 与 Nanite**：Nanite 只对高模静态建筑/道具开启；第一人称视模、骨骼角色、半透明 foliage 单独检查 Nanite 支持，不盲目全开。非 Nanite 静态网格配 LOD0/LOD1/LOD2（面数比 100%/50%/25%）。
- **第一人称视模防穿墙**：开启 UE 5.9 原生 First Person Rendering（`FirstPersonRenderingMode` / Prim Component `bRenderInFirstPerson` 等以 5.9 引擎源码属性为准），视模 FOV 与主世界 FOV 分开（默认视模 FOV 65~75 之间按枪感沙盒实测，避免鱼眼畸变）。
- **材质母材质（Material Master）**：由 Python 创建并配置 `M_Master_PBR`（BaseColor、ORM、Normal、颜色染色、脏污度、边缘磨损遮罩、湿润度参数），道具只建 `MI_xxx` 实例。

## 4. 骨骼、动画与挂点验收
- 人形统一 UE5 Mannequin 骨骼层级；第三方角色通过 `IK Rig` + `IK Retargeter` 做映射资产，映射资产也存 Python 生成脚本或配置清单。
- 枪械必须包含挂点（详见 `01_ARCHITECTURE.md`）：`S_Muzzle`、`S_Sight`、`S_AimLine`、`S_ShellEject`、`S_LeftHandGrip`、`S_MagWell`。
- 自动化校验脚本在 UE Python 中：
  1. 检查 `S_Muzzle` 沿枪管方向偏移不为 0，且枪口挂点位置位于模型前方极值附近；
  2. 检查机械瞄具/瞄准镜安装后，通过 `S_AimLine` 射出的轴线在屏幕中心容差 `< 0.5°`（红点类以镜片中心光学轴计算，截图红点居中）；
  3. 检查左手换弹 IK 点与弹匣网格包围盒重合，不能手插进空气抓弹匣；
  4. 输出一张“静止持枪、ADS 开镜、射击第 1 发、换弹中段”四张截图进 `reports/screenshots/weapons/`。

## 5. 音频流水线
- 用引擎自带 **MetaSounds** + Sound Cue/Attenuation（初期不上 Wwise/FMOD）。
- 枪声分近场主音、中远层、室内尾音/室外尾音、机械撞针与弹壳声，消音器切换单独分支（用参数 `bSuppressed`）。
- 音频文件统一 48kHz WAV 导入，脚步按地面物理材质（混凝土/金属/沙土/水体）分池随机采样，防听感重复。

## 6. 外部 AI 资产服务安全规则
- Meshy / Tripo / 其他图生3D服务只接收**我们自己写的提示词或我们自己用豆包生成的原创参考图**。
- 绝不把 `NoAI` 标记的第三方模型、贴图、渲染图喂给生成式 AI。
- API Key 存本机环境变量或 `secrets/`（gitignore），不进 Git；每次调用前记录预算上限（单批生成件数上限与预计费用），费用未经用户确认不超 50 元人民币等值。
