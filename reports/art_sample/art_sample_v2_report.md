# 美术样板 v2 报告（2026-12-30，待 Joshua 过闸）

v1 未过闸（Joshua：「细节太少了，材质包也很难看」）。v2 按
`docs/apex_art_standard_v2.md` 验收线重做，不合并、不铺量，等 Joshua 看图过闸。

## 改了什么
- **形体**：干员重做比例（收腰躯干、层叠肩甲下斜、面甲前倾、腿甲前凸），软质织物
  内衬与硬甲分离；POI 结构细节（梁柱节点、檐口收边、窗框密封、百叶、管道阀门、
  线缆、标识牌、梯子、排水槽）。
- **细节层**：面板分缝、紧固件间距 8–15cm（几何螺栓）、卡扣绑带、弹匣包/口袋/
  手雷/电台、贴花（GL-07 编号、GREYLINE、警示带、检查站标识）、散热格栅、密封圈。
- **材质**：8 套程序化 PBR（ArmorWhite/Graphite/PaintOrange/FabricOlive/FabricBlack/
  Concrete/MetalDark/Rubber），Base/Rough/Normal/AO 真实贴图，2048²（Rubber 1024²），
  掉漆露底、边缘磨损、雨痕流痕、溅泥尘土、织纹法线、混凝土骨料/模板缝/裂纹。
  Roughness 全图变化，无单一值；瓷白大面积纯色被面板线+污渍+贴花打破。
- **脚本**：`tools/blender/art_sample_v2.py` 可重跑（贴图生成+建模+QA 渲染+FBX 导出）；
  `tools/ue_import_art_sample_v2.py` 导入贴图/建材质/导入网格/建场景/截图。

## 数值校验
- 干员整套 24,530 三角面（预算 ≤30k），7 件套件单件材质槽 ≤6。
- POI 6 模块合计 20,424 三角面，单模块 ≤7,176，材质槽 ≤6。
- 贴图 35 张入 `ArtGen/Textures/ArtSampleV2/`（LFS）；纹素密度角色/建筑达标
  （2048 贴图覆盖单件，≥1024/512 px/m）。
- UE 导入 13/13 网格、14 材质，材质槽缺失 0，bounds 与 Blender 一致，
  场景 `L_ArtSampleV2`；SceneCapture 离屏截图为黑图（commandlet 无渲染光照），UE 场景图需 GUI/PIE 补拍，阻塞已记录。
- `validate_data.py` ALL PASSED。未改 C++，无需 UBT。

## QA 图（reports/art_sample/qa_v2/，截图不入库）
operator_v2_hero45 / front / side / back / closeup_1m；
poi_v2_wide_10m / mid_3m / closeup_1m；combined_v2；ue_scene。
密度自检：1m 织纹/划痕/污渍可读，3m 面板线/紧固件/贴花可读，
10m 二级轮廓与识别件可读，单色连续区 <15%（贴图层保证）。

## 与 AAA 的剩余差距（诚实说明）
- 程序化贴图细节密度仍低于手绘/扫描 AAA 资产：掉漆形状偏几何化，
  无手绘磨损的层次与方向性；UV 为盒体投影，非手工展开，纹素密度不均匀。
- 干员为刚性套件+软质内衬拼装，无蒙皮形变、布料褶皱模拟与面部细节；
  极端姿势穿插待动画集校验。手部为简化手套，无手指关节。
- 玻璃为参数材质+自发光，无微划痕粗糙度图；金属无拉丝方向贴图。
- UE 截图为 SceneCapture 离屏图，光照/曝光与正式关卡仍有差；
  过闸后铺量时需手工 UV、手绘磨损与蒙皮角色替换。