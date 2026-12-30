# 08 — 分阶段路线图与执行清单（豆包 Work 自主闭环）

原则：用户偏好“许愿模式”（用户定大方向，AI 填细节按交付驱动迭代），优先成熟技术、小步简单更新、每步自测后再交付。不把未验证的新技术（Mover、GAS、UE6 Verse、复杂 AI 全流程雕刻）混入主链路。

## 前置准备状态（2026-12-27 更新）
- [x] 调研完成，独立目录 `C:\project\engine\greyline` 建立并初始化 Git + LFS。
- [x] 本机编译环境：VS 2026 Community 18.2（`C:\Program Files\Microsoft Visual Studio\18\Community`）+ Windows SDK 10.0.26100；已并排补装 MSVC 14.44 LTSC 白名单编译器组件（原 14.50 文件夹内含被黑名单禁用的 `cl.exe 14.50.35722`），Python 3.13，豆包 Work 自主执行（无 Claude Code）。
- [x] 官方 Epic Games Launcher 已安装（Authenticode 签名 Valid），Epic 账号已由用户亲手登录完成。
- [x] Blender 5.2.6 LTS 已安装（`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`）并通过 `bpy` 无头冒烟测试与官方签名验证。
- [x] 数据校验、经济压测与 MCP 客户端自测全部通过。
- [x] UE 5.9.0 已通过 Epic 启动器 100% 安装完成（实际完成时间 2026-12-25 21:34 北京时间，`C:\Program Files\Epic Games\UE_5.9`，Fab/QuixelBridge 插件 21:35 完成）。
- [x] UE 启动死锁根因已定位并修复（域 SRP 证书吊销联网查询在 Loader Lock 死锁 → 用户级 `HKCU ... Software Publishing State=146944` + `tools/invoke_ue.ps1` 零注入计划任务启动）。探针已实测 32 秒完整启动、Python 执行成功并干净退出。

## M0 — 工程初始化与编辑器直连（已完成 2026-12-27）
1. [x] `Greyline.uproject`（C++ 模块 `Greyline`）已合入本目录，`Source/`、`Config/`、`Content/Maps/` 已建，`docs/ data/ tools/` 完整保留。
2. [x] 已启用 `ModelContextProtocol`、`AllToolsets`、`EnhancedInput`、`PythonScriptPlugin`、`EditorScriptingUtilities`；World Partition 地图后续原创关卡创建时开启 External Actors。
3. [x] `tools/local_env.ps1`、`tools/build_ue.ps1`（走零注入计划任务）、`tools/invoke_ue.ps1`（通用零注入进程启动器）、`tools/start_editor_mcp.ps1` 全部就绪。
4. [x] `tools/ue_mcp.py` 成功握手：`list-tools` 返回 4 元工具，`list_toolsets` 返回约 100 个工具集，并已成功调用 `SceneCaptureToolset.CaptureEditorViewport` 截取视口图保存 PNG（`reports/screenshots/m0/mcp_media_01.png`）。
5. [x] MCP ini 按真实源码写入：`DefaultEditorPerProjectUserSettings.ini`（`bAutoStartServer=True`、`ServerPortNumber=8000`）+ `DefaultGame.ini` 的 `ModelContextProtocolProjectSettings.Instructions`。
- [ ] 本地 Git 首次基线提交：待用户提供个人 Git 邮箱（不使用默认工作邮箱）。

## M1 — 枪感沙盒与盲测拍板
- 纯灰盒靶场（25m / 50m / 75m 靶、半身掩体靶、移动横拉靶），箱子里先用 UE 自带基础几何或临时基础枪模，不阻塞等买枪包。
- 第一人称视模、原生 First Person Rendering 防穿墙、ADS 开镜、程序化后坐力与恢复、屏息、冲刺收枪、战术/空仓换弹计时逻辑（先用占位音效与动作进度条）、服务端射线命中与靶标计分。
- 实现 A/B 两套手感预设供用户盲测，自动记录弹道散布统计。
- **退出标准**：主代理截图检查准星居中、枪不穿墙；自动化测试通过；好省试玩并给出两套方案偏好。

## M2 — 原创货运小图（灰盒+初装）与单机搜打撤闭环
- 画关卡设计平面简图（Markdown 或 SVG/PNG 示意图），按平面摆模块化建筑占位 → 替换 Fab 写实模块资产（先查价格，免费/已购优先；付费购买前给用户报单个价格或预算清单确认）。
- 关卡布局原则（搜打撤核心）：
  - 4 个资源区有不同风险收益（中心行政楼/军需库高价值但开阔交火多；外围维修区低风险低收益）；
  - 每条资源区至少有 2 条进出路线，避免一条走廊死堵；掩体高度区分站立掩体（1.6~2m）与蹲姿掩体（0.9~1.1m）；
  - 出生点放外圈，撤离点在远端/对侧，迫使玩家横穿或绕行交战带；拉闸点在中高价值区附近。
- 容器与战利品、逐件搜索 UI、网格背包拖拽、负重、死亡掉落盒、2×2 安全箱、固定/拉闸/负重 3 类撤离、局时 900 秒、AI 士兵感知与战斗状态机。
- **退出标准**：自动化跑通“进图→开箱→拾取→击杀/被击杀→撤离→结算”全流程，无卡死；离线可以完整玩一局。

## M3 — 仓库/商店/修甲闭环与武器扩充
- 主菜单仓库、配装预设、商店买卖（校验 `buy_price`/`sell_value` 无套利漏洞）、护甲修理、SaveGame 原子存档、结算幂等。
- 枪械扩到 4 把（补 AR762、SG12 霰弹及对应弹药）+ 4 类配件槽（红点、消音器、前握把、扩容弹匣）；配件装上去实时改变后坐力/开镜倍率/射声参数。
- **退出标准**：连续打 10 局不同死因（撤离成功、被打死、超时 MIA、中途拔网线模拟）仓库账目完全对得上，无复制物品。

## M4 — 联机对战（Listen Server）与网络权威加固
- 本机多开客户端 + 局域网试玩（6~12 人含 AI 或纯玩家混战）；实现服务器弹道判定、开火/换弹/背包/撤离全服务器权威、位置历史回滚（200ms）、容器内容按需下发（防透视）、断线角色托管 60 秒防拔线保命。
- 故障注入测试与 100ms 模拟延迟压测；修完所有复制的 Ensure 和同步 bug。
- **退出标准**：多客户端同抢一红货只有一人拿到；延迟 100ms 下两端弹药血量一致；断线不能保命。

## M5 — 画面、动作与音效精修（垂直切片“看齐三角洲质感”的核心冲刺）
- 引入正式枪包模型动画与程序后坐力精细调参；MetaHuman/军事角色模型与换弹/受击动作；
- 场景光照（方向光角度、Sky/HDRI、曝光固定或平滑自动曝光范围收窄防进房瞬间黑一片、体积雾克制）、Lumen 设置、Megascans 贴图替换、灰尘光束与弹着材质特效；
- 枪声分层 MetaSounds、脚步材质切换、搜刮环境音（电流声、风声、远处零星枪声烘托氛围）；
- 性能调优到 RTX 4060 1080p 稳 60 FPS；出 3 段 30 秒试玩演示视频/截图给用户看。
- **退出标准**：好省主观确认“有那味儿了”，性能测试达标，连续 30 分钟运行无崩溃、显存不持续上涨（无泄漏）。

## M6 — 公网独立服务器与后端账本（只有用户明确要对外公测才启动）
- 扩充磁盘（加 NVMe SSD 或云编译），拉取 UE 5.9 公开 GitHub 源码编译目标平台与 Dedicated Server（Linux 服务器优先，便宜且稳定）。
- Node.js + Fastify + PostgreSQL 权威仓库/交易服务（Docker Compose 部署），游戏服务器持密钥调写接口；接托管机房/云服务器与自动重启守护。
- 接 EOS + Easy Anti-Cheat，灰度压测（先 10~20 人真实试玩），制定数据备份方案。
