# 联机地基 spike 设计说明（feat/net-foundation）

定版：PvPvE，终局公网独立服务器 30–60 人，初期 2–5 人朋友局同一套服务端。
代码两条标准：符合需求、不过度设计。

## 单机假设盘点与服务端权威化

| 系统 | 改前假设 | 本次改动 |
|---|---|---|
| 移动 | ACharacter 本地移动 | 移动复制 + 客户端预测（bReplicates/ReplicateMovement） |
| 开火/伤害 | Weapon 本地射线，只打靶/AI，无 PvP | 客户端预表现 + ServerFireShot RPC；服务端校验射速/弹匣/射线起点后做射线，PvP/PvE/靶子统一结算；命中经 ClientShotResult 回报 |
| 生命/护甲/死亡 | Character 本地字段 | Health/MaxHealth/护甲耐久/bDead/bIsBleeding 复制；伤害入口权威守卫 |
| 背包 | 本地 FBagGrid 直接改 | 背包只复制给拥有者（COND_OwnerOnly）；AddItemToBags 权威守卫；拾取/丢弃经 Server RPC，服务端校验距离与格内余量后转移（防重复拾取） |
| 物资箱 | 每端 BeginPlay 各自随机 | 只在服务端生成，Items 复制；TakeItem/TakeAll 权威守卫 |
| 撤离 | Tick 只看本地玩家 0，单人读条，结束全场 | 服务端逐名玩家独立读条，条件走模式规则层纯函数；逐人结算，不结束他人对局 |
| 死亡结算 | GameMode 本地结算 + 本地档案 | GameMode 只在服务端，结算服务端执行；ClientRaidEnded 通知本人 |
| AI | 本地思考，锁定玩家 0 | 只在服务端思考，锁定最近存活玩家；位置/血量/死亡复制 |
| 对局状态 | GameMode 字段 HUD 直读（客户端无 GameMode） | 新增 AGreylineGameState 复制对局状态 |
| 武器 | 每端 BeginPlay 各生成 | 只在服务端生成并复制；WeaponId/弹药/配件复制，客户端重建外观 |

## 模式规则层接缝

`GreylineModeRules.h`：搜打撤撤离条件、拾取防重、射速校验的纯函数（可无头测试）。
通用核心（移动/武器/伤害/背包网格）不依赖它；将来大灾变新增自己的规则头文件，
GameMode 按模式拆分时复用 GameState 基础字段。本次不实现大灾变。

## 启动方式

构建（worktree 根目录；先把主仓 tools/local_env.ps1 拷到本 worktree tools/，该文件被 gitignore）：

```powershell
powershell -File tools\build_ue.ps1 -Target GreylineEditor   # 编辑器/PIE
powershell -File tools\build_ue.ps1 -Target Greyline         # 客户端
powershell -File tools\build_ue.ps1 -Target GreylineServer   # 独立服务器 target（见下注）
```

注：本机是 Launcher 版 UE 5.9，UBT 直接报 `Server targets are not currently
supported from this engine distribution`，Server target 编不出来（需源码版引擎）。
`GreylineServer.Target.cs` 先留着，公测前换源码版或 CI 时启用；当前独立服务器
用 Game 二进制加 `-server` 跑，权威逻辑与 Server target 完全一致。

独立服务器（2–5 人朋友局，端口默认 7777）：

```powershell
# 开发期（未 cook 内容）：编辑器二进制跑独立服务器
UnrealEditor.exe Greyline.uproject L_GreylinePort -server -log -port=7777
# 打包/cook 后：Binaries\Win64\Greyline.exe L_GreylinePort -server -log -port=7777
# 源码版引擎编出 Server target 后：Binaries\Win64\GreylineServer.exe L_GreylinePort -log -port=7777
```

客户端直连（局域网/Tailscale IP 均可）：

```powershell
# 开发期：UnrealEditor.exe Greyline.uproject 100.x.x.x:7777 -game -windowed
Binaries\Win64\Greyline.exe 100.x.x.x:7777 -windowed
```

联机时跳过大厅单机流程，玩家在 PlayerStart 出生即开局，服务端发默认配装
（AR556/SMG9/P92 + 三级甲盔）。大厅配装/档案同步、账号、匹配、反作弊为后续卡。

## 自动化验证

- C++ 自动化：`Greyline.Net.ModeRulesAndAntiDup`（撤离条件/拾取防重/射速校验）。
- 运行验证：服务端加 `-GreylineNetSelfTest`，两个客户端加 `-GreylineNetClientTest`，
  客户端自动走正式 RPC 路径：移动 → 开火打另一名玩家 → 拾取物资箱 → 撤离读条。
  日志关键字 `[GreylineNet]`。自测传送钩子仅在服务端带自测参数时生效，正常对局拒绝。

## 已知后续卡

- 客户端档案/大厅配装同步到服务端（当前默认配装）；仓库/商人/特勤处联机化。
- 技能/投掷物/活动（钥匙房/破译/空投）服务端权威化。
- 第三人称角色/武器模型（当前第一人称武器只对拥有者可见）。
- 网络相关性/带宽调优（30–60 人）、断线重连、匹配/反作弊（公测前）。