# 01 — 系统架构与模块边界

## 1. 分层与主链路

运行模型：单机时开启进程内 Listen/Local 权威逻辑（代码路径与联机一致）；联机时一个权威服务器（先 Listen Server，公测改 Dedicated Server）+ N 个纯客户端。

```mermaid
flowchart LR
    subgraph L1["L1 表现与交互层（客户端本地）"]
      UI["UI 模块：背包/仓库/商店/HUD"]
      FP["第一人称表现：原生FP渲染/武器IK/程序后坐力"]
      VFX["特效音效：Niagara/MetaSounds/弹着点"]
    end

    subgraph L2["L2 输入与请求层（客户端发起）"]
      IN["Enhanced Input 输入映射"]
      REQ["服务端请求接口：Server RPC / 本地请求"]
    end

    subgraph L3["L3 权威规则层（仅服务器执行写操作）"]
      CHAR["移动与生命：CharacterMovement/HealthArmor"]
      WPN["武器与弹道：WeaponComponent/Ballistics"]
      INV["背包与容器：InventoryComponent/LootContainer"]
      RAID["对局与撤离：RaidGameMode/ExtractionComponent"]
      BOT["AI 敌人：Controller/Perception/StateTree"]
    end

    subgraph L4["L4 数据与持久化层"]
      DATA["数据表：DataTable/CSV导入资产"]
      STASH["仓库与账本：StashRepository（存档→后端API）"]
    end

    IN -- "控制流：输入动作" --> REQ
    IN -- "控制流：本地镜头/姿态" --> FP
    REQ -- "控制流：开火/换弹/拾取/拉闸请求" --> WPN
    REQ -- "控制流：移动物品请求" --> INV
    REQ -- "控制流：撤离交互请求" --> RAID
    CHAR -- "状态流：生命/护甲/体力同步" --> UI
    WPN -- "状态流：弹药/开镜/后坐力参数" --> FP
    WPN -- "控制流：开火命中与伤害计算" --> CHAR
    BOT -- "控制流：AI射击请求" --> WPN
    WPN -- "状态流：枪声/枪口事件" --> VFX
    INV -- "状态流：背包与容器内容变更" --> UI
    INV -- "数据流：读取物品静态定义" --> DATA
    WPN -- "数据流：读取武器/弹药定义" --> DATA
    RAID -- "控制流：对局开始扣出装备" --> STASH
    RAID -- "控制流：撤离成功/死亡/超时结算" --> STASH
    STASH -- "状态流：图外仓库快照" --> UI

    classDef bottom fill:#1e293b,stroke:#94a3b8,color:#fff;
    class STASH bottom;
```

**回流闭环（只走底部、走规定通道）**：
`仓库快照 → UI 显示 → 玩家确认配装 → 权威层校验并扣出装备 → 生成 RaidLoadout 快照 → 局内 InventoryComponent → 撤离/死亡结算单（RaidSettlement，幂等 ID）→ 仓库入账/扣损 → 仓库快照`。
任何客户端不得直接写 `STASH`；只有权威服务器结算服务能调用 `StashRepository`。

## 2. 模块清单（是什么 / 负责什么 / 不负责什么 / 关键类型）

| 模块 | 是什么 | 负责 | 明确不负责 | 关键 C++ 类型（拟定命名空间 `Greyline`） |
|---|---|---|---|---|
| 角色移动与姿态 | 玩家与 AI 共用的身体 | 走跑冲刺、蹲趴、QE 探头插值、体力、角色旋转、网络移动预测 | 枪械弹道计算、背包格子算法 | `AGLCharacter`（继承 `ACharacter`），`UGLStaminaComponent` |
| 生命与护甲 | 承伤结算组件 | HP=100、头/胸/腹/四肢受击分区、穿透概率/钝伤计算、护甲耐久、阵亡事件 | 医疗包动画与商店价格 | `UGLHealthArmorComponent` |
| 武器与弹道 | 挂在角色上的射击组件 | 开火频率/模式（Semi/Auto）、弹膛与弹匣余弹、换弹状态机（战术/空仓）、ADS 状态、服务端弹道扫描与伤害触发、后坐力数据输出 | 自己决定命中谁（交给服务器 Sweep）、直接播放 UI | `UGLWeaponComponent` + `UGLWeaponDataAsset`/DataTable 行 |
| 第一人称表现 | 只在本机拥有的视觉层 | 原生 First Person Rendering 配置（独立 FOV、防穿墙、手臂阴影）、ADS 对齐曲线、镜头后坐力、程序摇摆/惯性/呼吸、换弹动画通知、命中准星反馈 | 权威弹药扣减、伤害判定 | `AGLViewModelActor` / `UGLWeaponPresentationComponent` |
| 背包与容器 | 网格物品管理器 | 格子占位与旋转（可选）、堆叠合并、口袋/胸挂/背包/安全箱分区规则、物品移动事务、容器内容生成与“搜索中”状态 | 物品 3D 世界模型的摆放动画（交给拾取表现 Actor） | `UGLInventoryComponent`，`FGLItemInstance`（含实例 GUID、ItemId、数量、耐久/余弹、格子坐标） |
| 世界物品与容器 | 场景里的可搜刮/可拾取实体 | 容器开关状态、容器内物品列表复制、掉落物包装 Actor（死亡盒/丢弃包） | 修改角色已装备武器逻辑 | `AGLLootContainerActor`、`AGLDroppedItemActor`、`AGLCorpseLootActor` |
| 战利品与物资表 | 掉落规则引擎 | 从 `loot_tables.csv` 按权重与局种子（RaidSeed）抽取容器内容；稀有度分布 | 决定商人价格（价格在 items 表） | `UGLLootSubsystem`（游戏实例/世界子系统，纯函数可测） |
| 对局与撤离 | 一局比赛的裁判与计时器 | 出生点分配、局时 900 秒倒计时、撤离点开关状态与条件检查、10 秒连续读条（离开重置）、拉闸 120 秒全局计时与全图公告、结算单生成（成功/死亡/MIA 三态互斥且只执行一次） | 修改仓库文件的具体 IO（调用账本接口） | `AGLRaidGameMode`（仅服务器存在）、`AGLRaidGameState`、`AGLExtractionZoneActor` |
| AI 敌人 | 服务器上的非人角色 | 感知（视锥角度+距离衰减+遮挡射线+听觉事件）、黑板记忆最后已知位置、状态树：巡逻→警觉搜索→交战（点射/找掩体）→丢失目标回防；难度由反应延迟与散布控制，不用“自瞄透视” | 读取玩家背包/全图透视；客户端跑 AI 决策 | `AGLBotController`（AIController + Perception）、`UGLBotDecisionComponent` |
| UI 模块 | 屏幕界面与交互意图 | HUD（血/甲/弹/体力/局时/撤离方向提示）、网格背包拖拽、容器搜索逐件揭示、仓库/配装/商店、结算页；只发请求不直接改数据 | 物品放置合法性最终判定、伤害计算 | `UGLHUDWidget`、C++ 视图模型结构体（UMG Widget Blueprint 薄壳绑定） |
| 数据表与导入 | 纯文本到引擎数据的桥 | 把 `data/*.csv` 校验并导入为 UE DataTable（行结构 `FGLItemRow` 等），运行时通过 ID 索引缓存 | 局内动态修改 CSV | `FGLItemRow`, `FGLWeaponRow`, `FGLAmmoRow`, `FGLArmorRow`, `FGLExtractionRow` |
| 仓库与账本 | 图外资产保险库 | 保存仓库物品、货币、配装预设；提供事务接口 `DeductLoadout` / `CommitSettlement`；离线用 `USaveGame`（存盘原子替换临时文件），联机切后端 HTTP 客户端（仅在服务器调用） | 在客户端本地计算仓库总额并当成权威值 | `IGLStashRepository` 接口，`FGLRaidSettlement` |

## 3. 关键技术决策记录（ADR）

### ADR-001：为什么不用 GAS（Gameplay Ability System）
GAS 擅长技能、复杂 Buff/Debuff、标签互斥与网络预测（Lyra 用它管理技能、射击、界面阶段）。本项目用户明确要求**只做搜打撤，不做干员技能**。核心需求只是 HP/护甲耐久/弹药/换弹/少量药品回血——用普通 C++ 组件 + `DOREPLIFETIME` + 服务端 RPC 更短、更直观，AI 出错面更小。若未来真加干员技能，再针对技能模块局部引入 GAS，不推翻底层物品与伤害纯函数。

### ADR-002：为什么不用 Lyra 整工程 Fork
Lyra 是官方学习样例，采用 Experience、GameFeature 插件、ModularGameplay、GAS、CommonUI 等多层抽象，适合研究 Epic 推荐架构，但对“AI 代写、用户不懂代码”的组合改起来牵一发动全身，且它是团队竞技射击而非搜打撤（无仓库账本与撤离结算）。我们只**阅读与借鉴**它的武器数据组织、装备组件、瞄准镜相机切换和网络配置。

### ADR-003：为什么数值走 CSV → DataTable
`.uasset` DataAsset 是二进制，AI 只能依赖 MCP 间接读写且 Git diff 不可见；CSV 是纯文本，人能看、AI 能批量调平衡、Git 能精确比较每一行改动，还能在不开引擎时用 Python 校验 TTK 与经济模型。运行时统一从已导入的 `UDataTable` 读取，保证打包版本安全。

### ADR-004：弹道方案——服务端分段射线步进（Segment Sweep），客户端预表现
纯 Hitscan 远距离狙击没有提前量与下坠感；纯 `AActor` 抛射体在高速下容易隧穿且多人不同步开销大。采用折中：
- 每发子弹有速度 `velocity_mps`、重力下坠 `9.81 m/s²`（可用 `drag_coeff` 做简单减速系数）。
- 服务端在开火时刻按武器状态（散布角、姿态、移动惩罚）计算射线方向，按步长（如 2m 子步或自适应子步）做 `SweepSingle` 碰撞查询直到最大射程（如 600m）或到达目标飞行时间上限。
- 客户端本地**立即**播放枪口焰、后坐力、枪声与曳光表现（不等服务器回包），命中标记/受击反馈等服务端确认（可通过 RPC 返回 hit result 快速回传，局域网/正常网络延迟下几十毫秒可接受，后续可加射击时间戳历史回滚 Lag Compensation）。
- 正式对枪阶段（M4）再实现有限窗口的 Lag Compensation（服务器保存最近 200ms 角色胶囊体/骨骼位置快照，按客户端开火的客户端时间戳校验回滚位置，防高延迟对枪吃亏）。原型阶段先不做复杂骨骼回滚，只做位置胶囊体回滚。

## 4. 标准骨骼与挂点约定
- 人形骨骼：统一 **UE5 Mannequin（Manny/Quinn 骨骼层级）**，所有第三方角色与动画进项目前用 UE `IK Rig` / `IK Retargeter` 校验映射到该标准（或核对完全同名）。
- 武器挂点（在武器骨骼与角色手上保持一致命名）：
  - 角色：`hand_r`（握持右手），`ik_hand_gun`（动画 IK 枪根），`ik_hand_l`（左手支撑 IK）。
  - 武器根：`WeaponRoot`（枪托贴腮参考原点），插槽：
    - `S_Muzzle`：枪口位置与朝向（枪口焰、弹壳起点、射线起点参考）。
    - `S_Sight`：瞄具安装基准（红点/倍镜的中心光轴必须与瞄准视线重合，导入工具必须自动校验 `S_AimLine` 偏差）。
    - `S_AimLine`：机械瞄具/瞄准镜光轴参考点（两点定义轴线：照门点 + 准星点，或瞄具单轴）。
    - `S_ShellEject`：抛壳窗位置与抛出方向。
    - `S_LeftHandGrip`：护木左手握持 IK 点（装前握把时可覆盖）。
    - `S_MagWell`：弹匣插入点。
  - 工具脚本必须输出一张“武器装配检查截图”：本机视角开镜状态，确认准星在屏幕正中心且枪口不穿过墙。
