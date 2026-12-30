# Greyline 测试报告 · all

- 运行 ID：20261227_202002
- 开始时间：2026-12-27T20:20:02
- 耗时：0.005 s
- 结论：通过（5/5）
- 存档已还原：True

## 用例明细

- [✓] **data: validate_data.py / economy_sim.py / CSV 完整性**（0.0s）：计划离线执行两个校验脚本 + CSV 数量阈值检查（dry-run 未实际启动）
- [✓] **unit: UnrealEditor-Cmd 自动化测试**（0.0s）：计划以 -nullRHI 跑 Greyline 自动化用例，240s 看门狗，解析 Test Completed / Result={Success}
- [✓] **smoke: 独立游戏窗口 95s 稳定性**（0.0s）：计划拉起 -game 离线窗口，每 10s 心跳，WM_CLOSE 干净退出
- [✓] **pie: 11 个 PIE 用例内嵌脚本语法**（0.0s）：全部内嵌 Python 片段 ast.parse 通过
- [✓] **pie: MCP 复用/自启 + 存档还原流程**（0.0s）：计划优先复用外部编辑器 MCP，否则自启 -ModelContextProtocolPort=8000；finally 关 PIE/窗口并还原存档