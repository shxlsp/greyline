# 联机地基 spike 验证记录（2026-12-30）

分支 `feat/net-foundation`（基于 main `2feb759`），worktree `C:\project\engine\worktrees\muse-net-foundation`。
设计说明见 `docs/net_foundation.md`。

## 构建与静态验证

- `python tools/validate_data.py`：ALL DATA VALIDATION PASSED。
- UBT `GreylineEditor`（tools/build_ue.ps1）：Result: Succeeded。
- UBT `Greyline`（Game target）：Result: Succeeded，产出 `Binaries\Win64\Greyline.exe`。
- UBT `GreylineServer`：失败，Launcher 版 UE 5.9 报
  `Server targets are not currently supported from this engine distribution`
  （需源码版引擎）。`GreylineServer.Target.cs` 已就绪留待源码版/CI；
  当前独立服务器用 `-server` 模式跑，权威逻辑一致。
- 注：build_ue.ps1 在 worktree 下会误报 `BUILD FAILED: no output.log found`
  （invoke_ue.ps1 把任务日志写死在主仓 Saved/UETasks），以 UBT 日志
  `Result: Succeeded` 为准。

## C++ 自动化测试

UnrealEditor-Cmd `-ExecCmds="Automation RunTests Greyline"`：9/9 Success，
含新增 `Greyline.Net.ModeRulesAndAntiDup`（撤离条件五类、拾取防重/超距/死亡拒绝、
开火射速校验）。日志 `Saved/Logs/unit_net.log`（不入库）。

## 运行验证（独立服务器 + 2 客户端，同机回环）

服务端 `UnrealEditor.exe Greyline.uproject L_GreylinePort -server -port=7777 -GreylineNetSelfTest`，
两客户端 `-game 127.0.0.1:7777 -GreylineNetClientTest` 自动走正式 RPC 路径。
2026-12-30 12:10 UTC 一轮关键日志（`[GreylineNet]`）：

- 服务器：`multiplayer raid started map=L_GreylinePort`；两名玩家 PostLogin（players=2）。
- PvP 开火（服务端判定）：`PvP hit shooter=GreylineCharacter_0 victim=GreylineCharacter_1 zone=Torso dmg=28.0 victimHP=72.0`，
  反向一枪同样命中；两客户端均看到对方 HP 100→72、自身弹匣 30→29。
- 拾取防重复：两人同抢 `GreylineLootContainer_194`，先到者 `taken=2 bagItems=2`，
  后到者 `taken=0 bagItems=0`；背包与携带价值（20600）复制回拥有者客户端。
- 撤离（服务端判定与结算）：两人先后 `extraction complete ... kind=Regular`，
  `player extracted extracted=1/2 haul=20600/0`；客户端收到
  `client raid ended reason=EXTRACT_SUCCESS`。
- 此前一轮（12:03）另验证：AI 对玩家的服务端伤害复制到客户端（HP 100→74.4）、
  两人分别拾取不同物资箱（taken=3/4）并撤离。
- 三份日志 Fatal/Ensure 行数均为 0。

运行中发现并已修复两个真问题：

1. 玩家出生点相距 244m 超过角色默认网络剔除距离 150m，客户端互相看不到对方
   → 角色 `SetNetCullDistanceSquared(400m)`（210m 图全图复制；30–60 人相关性调优后续卡）。
2. Pawn 碰撞预设默认忽略 Visibility 通道，服务端开火射线打不中玩家
   → 角色胶囊 `ECC_Visibility` 改为 Block。

## 未验证 / 已知限制

- 未做真人双机（Tailscale 跨机）实测，本次为同机回环双客户端。
- 联机默认配装（AR556/SMG9/P92 + 三级甲盔），大厅配装/档案同步未做；
  结算仍写服务端本地档案。
- 技能/投掷物/活动（钥匙房/破译/空投）未服务端权威化。
- 第三人称角色/武器模型未做（第一人称武器仅拥有者可见）。
- 30–60 人相关性/带宽、断线重连、匹配/反作弊未做（公测前）。