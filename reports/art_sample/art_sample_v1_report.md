# 美术样板 v1 阶段报告（feat/art-sample）

日期：2026-12-30。执行：Joshua 的 Muse（Blender 样板）；Aubrey 的 Muse 负责 Apex 参考拆解与规范 review。
规范文档：`docs/art_pipeline.md`。

## 环境核查

- Blender **5.2.6 LTS** 已安装（`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`，不在 PATH）。
- 现有资产：Content 约 151 MB，其中 Characters 125 MB 绝大部分是 Epic Manny/Quinn 模板
  （骨骼/动画/贴图）；自研件为黑曜石装甲 3 件 + BeautyCorner 建筑套件 + M4A1，
  均为程序化硬表面方块拼装，色块弱、轮廓读不出身份——与 Joshua「太难看」判断一致。
- 现有材质体系可复用：`Content/Materials/Master/` 7 个母材质 + MI 实例 + TrimSheet 贴图，
  样板按材质槽名映射现有 MI，不新造母材质。
- M10.5 基线截图：`reports/v1_progress/m10_5_beauty_shots/`（6 张，入库）。

## 样板产出

干员套件「灰潮突击手」（Socket 刚性件，骨架+皮肤分离）：
Helmet / Chest / Pauldron / Forearm / Thigh / Shin。
POI「灰区检查站」模块组（2m/4m 网格）：
Wall4m（带窗）/ Canopy4m / Barrier / SupplyCrate_L / LightMast / FloorPlate2m。

形体语言：瓷白主壳 + 石墨结构 + 安全橙识别带 + 青色小面积自发光；
斜切面、层叠甲片、不对称识别件（头盔通讯鳍）读轮廓。原创实现，未抄 Apex 素材/造型。

产物：
- 源文件 `ArtGen/Blend/ArtSample/`（source + 两张装配预览 .blend，入 LFS）
- FBX `ArtGen/FBX/ArtSample/`（12 件，入 LFS）
- 生成脚本 `tools/blender/art_sample_v1.py`（可重跑）、UE 导入 `tools/ue_import_art_sample.py`
- QA 图 `reports/art_sample/qa/operator_v1_hero.png`、`poi_checkpoint_v1_hero.png`（截图不入库）
- 面数/尺寸清单 `reports/art_sample/manifest.json`

面数（三角面）：干员单件 432–3048，整套装配约 11.1k（预算 ≤15k）；
POI 单模块 972–1944，装配约 9k（预算单模块 ≤8k）。

## 验证结果

- Blender 5.2.6 LTS 无头重跑生成脚本：12 件 FBX + 3 个 .blend + 2 张 QA 图全部产出，
  QA 图目检通过（轮廓/色块/比例；中途修复 join 原点漂移与面甲内陷）。
- UBT 编译：worktree 首次构建 GreylineEditor Win64 Development，
  日志 `Result: Succeeded`（build_ue.ps1 包装因日志路径写死主仓误报失败，DLL 已生成）。
- UE 导入（UnrealEditor-Cmd commandlet）：12/12 资产导入
  `/Game/Assets/ArtSample/{Operator,POI}`，bounds 与 Blender 尺寸一致（如墙 404×50×421cm、
  掩体高 112.5cm），LOD0 三角面与 manifest 一致，全部材质槽按名映射到现有 MI，
  POI 生成简单碰撞；对比场景 `L_ArtSample` 已保存（新套件/POI/旧黑曜石件并排）。
  明细 `reports/art_sample/ue_verify.json`。
- `python tools/validate_data.py`：ALL DATA VALIDATION PASSED。
- UE 场景截图：commandlet 下 HighResShot 崩溃、SceneCapture 导出为空图，
  需 GUI 编辑器/PIE 截图（`tools/ue_shot_art_sample.py` 已备好 SceneCapture 版本）；
  本阶段以 Blender 影棚 QA 图 + UE 导入数值校验为准，此项列入 review 补拍。

## 已知差距（诚实说明）

- v1 是**形体与材质语言样板**，不是最终 AAA 成品：表面仍偏干净程式化，
  缺手绘磨损/污渍贴图、布料褶皱、蒙皮形变与面部/手部细节。
- 干员为 Socket 刚性套件，正式版需蒙皮角色与同一骨架兼容后替换；
  套件件在动画极端姿势下可能穿插，需在动画集上逐件校验。
- UV 为 Smart UV + TrimSheet，正式资产需手工 UV 与统一纹素密度。
- 下一步（过 Joshua/Aubrey review 闸后）：磨损贴图与细节雕刻、LOD 与碰撞精修、
  批量 POI 模块与干员换皮件、地图整体替换灰盒。

## 阻塞项

- 无环境阻塞。Aubrey 侧 Apex 参考拆解规范未出时以本文档 v1 先行，出来后合并修订。