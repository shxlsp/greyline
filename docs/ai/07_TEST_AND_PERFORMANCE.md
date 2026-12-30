# 07 — 测试、验收与性能预算

用户不懂游戏开发，所以**AI 不能交付“看起来编译过了”的东西**。每个里程碑必须通过四层验收：纯数据校验 → 引擎内单元测试 → 联机/场景自动化测试 → 主代理截图/运行日志检查 + 用户试玩确认。

## 1. 纯数据与逻辑测试（不进编辑器就能跑）
- `python tools/validate_data.py`：每次改 CSV 必跑（退出码非 0 即失败）。
- `python tools/economy_sim.py`：改物品价格、子弹穿透、修甲成本后必跑，检查经济曲线不崩盘也不失控。

## 2. UE C++ 自动化测试（Automation Test Framework）
测试命名统一 `Greyline.<模块>.<用例>`，用 `IMPLEMENT_SIMPLE_AUTOMATION_TEST` 或 Complex 测试，纯函数逻辑必须能在 `-nullrhi` 下通过。
**必写用例清单**：
1. 伤害与护甲：
   - `Greyline.Combat.PenetrationRules`：高打低必穿、低打高钝伤、平级统计穿透率落在 60% ± 容差内（固定种子 + 大样本 10000 次）；护甲归零后全额穿透。
   - `Greyline.Combat.DistanceFalloff`：最优射程内不衰减、远端不低于 65% 下限。
2. 背包网格：
   - `Greyline.Inventory.OverlapAndBounds`：越界重叠拒绝、同物品堆叠不超过 `max_stack`、占用格合并拆分重量正确。
   - `Greyline.Inventory.SecureContainerKeptOnDeath`：死亡结算后安全箱原样保留、主背包/装备槽被清空进战利品盒。
   - `Greyline.Inventory.ConcurrentPickup`：两个请求同时抢同一 GUID 只成功一个（服务端串行队列测试）。
3. 换弹与武器状态机：
   - `Greyline.Weapon.ReloadStates`：空仓不能战术换弹逻辑错误（空仓走空仓时长）、换弹中禁止切枪导致双份备弹、开火间隔校验拒绝超速连点。
4. 掉落表：
   - `Greyline.Loot.SeedDeterminism`：同一 `(RaidSeed, ContainerId)` 两次生成结果完全一致；权重分布 100k 抽样偏差在置信区间内。
5. 撤离与结算：
   - `Greyline.Extraction.LeaveResetsTimer`：进区 8 秒 → 离开 1 秒 → 再进区，进度从 0 重新开始。
   - `Greyline.Extraction.WeightAndSwitchGate`：超重禁止走负重撤离点；未拉闸禁止用拉闸点。
   - `Greyline.Extraction.IdempotentSettlement`：死亡后收到迟到撤离 RPC 不会二次结算；`CommitSettlement` 调 5 次结果相同。
6. AI 决策：
   - `Greyline.AI.SightOcclusion`：中间隔实体墙时 AI 不应直接锁定目标（必须失去直视后进入搜索状态而非隔墙跟枪）。

## 3. 多进程与联机自动化
- 编译一个非编辑器 Development Client（或编辑器 Standalone Game 多实例）+ Listen Server 做集成测试；M6 后再加 Dedicated Server 无头进程。
- 若使用官方 **Gauntlet** 自动化框架，在工程创建后封装脚本启动 1 Server + 2~4 Client 跑场景脚本（不绑定复杂插件）。
- **联机故障注入测试清单**（M4 必过）：
  - 拾取瞬间网络丢包 5%/延迟 150ms：不会物品消失或复制两份；
  - 撤离读条剩 0.5 秒时玩家掉线：按规则（掉线角色留在局内或按离线撤离处理，规则定为**掉线不立即撤退，服务器保留角色 AI 托管静止 60 秒后视为 MIA 阵亡**，防“拔网线保命”战术！）。这条规则非常重要，写进 `AGLRaidGameMode`：玩家断开后角色留在原地不会立刻传送回仓库，给 60 秒重连窗口，期间被打死按死亡结算，60 秒未重连按 MIA 结算（丢失非安全箱物品）。
  - 拉闸点两人同时拉闸：全图只播一次倒计时，不叠双计时器；
  - 服务器进程退出：客户端收到断线提示回主菜单，仓库账本不扣未提交物品。

## 4. 性能预算（RTX 4060 8GB / 64GB RAM / i5-14600K）

| 指标 | 目标值（M5 垂直切片） | 超标处理手段 |
|---|---|---|
| 分辨率与放大 | 1920×1080，TSR 或 DLSS Quality（50~65% 渲染比例） | 不加原生 2K/4K，后期靠超分 |
| 帧率 | 平均 ≥ 60 FPS，1% Low ≥ 45 FPS（帧生成时间 ~16.6ms 预算） | 先用 `stat unit` 分清 GPU 瓶颈还是 CPU Game/Draw 线程瓶颈 |
| 显存 | 峰值 ≤ 7.2GB（给 Windows 桌面留余量防崩溃） | 4K 贴图限制数量并开流送 `Texture Streaming Pool` 设定 1500~2500MB；控制同时加载的武器高精度模型 |
| Lumen 与阴影 | 软件 Lumen GI/反射优先（若 4060 跑得好可对比硬件 RT），Virtual Shadow Maps 开启；点光阴影按需，枪口闪烁点光不开阴影 | 灯源数量控制，室内静态光与 Lumen 配合，拒绝上百盏动态投影灯 |
| Nanite | 复杂硬表面建筑/岩石开，简单面片/树叶/武器视模按实测关或开 | 用 `stat Nanite` 看实例与三角形开销 |
| 关卡流送 | 小图 200m×200m 也启用 World Partition 网格流送（Cell Size 如 6400cm，Loading Range 按视野调） | 配合 OFPA（External Actors）使每个 Actor 独立文件，减少 Git 冲突 |
| AI 开销 | 同屏活跃 AI 8~12 个，AI 感知扫描间隔 0.1~0.2s 分帧错开，不每帧全场景射线 | 远距离 AI 降频思考、非交战 AI 降动画更新率（Animation Budget Allocator 可选） |

## 5. 画面自检（豆包 Work 用 `Read` 看截图）
每个视觉相关里程碑输出固定机位 5 张图：室外正午/黄昏主街、室内搜刮点、手持步枪机瞄与红点 ADS、开火瞬间、背包搜刮 UI 界面。检查：
- 无棋盘格默认材质、粉色材质丢失；
- 曝光不过暗（室内能看清敌人轮廓）不过曝（金属高光死白一片）；
- 第一人称手不穿模进枪身、弹匣不掉地上、照门准星在屏幕中心；
- UI 文字不重叠溢出，分辨率变化（1920×1080 与 1280×720）布局正常。

## 6. 给好省的试玩验收卡模板（人话版）
每次给你试玩包时只附这一张小卡，你照着玩就行：
1. 配装出门：仓库拿一把枪、带子弹和甲，点“进入对局”。
2. 搜：找发光/标注的箱子按 F，等逐件搜出来后把值钱东西拖进背包（留意格子不够要取舍）。
3. 打：打 2 个 AI 兵，试试机瞄和红点、连发压枪、换弹、被打了躲掩体；留意哪里“手感别扭”。
4. 撤：看地图绿烟点或去拉闸点，读秒撤出来。
5. 回仓库：卖掉战利品、修甲、再买子弹。
6. 反馈格式只需一句话：`“哪里爽 / 哪里别扭 + 期望改成什么感觉（可以拿三角洲哪把枪举例）”`。
