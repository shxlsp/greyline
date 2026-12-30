# 02 — 豆包 Work 自主开发工作流、编译与 MCP 直连

本项目**不使用 Claude Code**，所有编码、编译、引擎操作、测试、截图与验收都由**豆包 Work（主代理本人）**通过本地工具完成。

## 1. 主代理的工具映射

| 要干的事 | 豆包 Work 使用的工具 | 说明 |
|---|---|---|
| 写 C++ / Python / CSV | `Read` / `Write` / `Edit` + `PowerShell` | 纯文本直接落盘，Git diff 可审 |
| 编译 UE C++ 工程 | `PowerShell` 调 `UnrealBuildTool.exe` | 不依赖 Visual Studio 图形界面 |
| 批量建材质/导入模型/设碰撞/导表/摆场景 | `PowerShell` 调 `UnrealEditor-Cmd.exe -run=pythonscript` | 可重跑、可进 Git，确定性最高 |
| 交互式操作打开的 UE 编辑器 | `tools/ue_mcp.py`（主代理自写的 Python MCP 客户端，直连 `http://127.0.0.1:8000/mcp`） | 无需安装任何第三方 AI 编程工具；也可走编辑器内 `Execute Python` 工具（若 Toolset 提供） |
| 截屏看画面与验证穿模/照门对齐 | MCP 视口截图工具，或 UE Python 截图 API + `Read` 读 PNG | `Read` 原生支持读取本地 PNG 视觉检查 |
| 处理登录弹窗/权限弹窗/桌面操作 | `omni_device_use`（computer-operator 技能）或请求用户接管 `interaction_request_action`（Windows 用 `pipControl`） | 登录密码与验证码由用户亲手输入，绝不写入聊天或日志 |

## 2. 编译与命令行基线（UE 5.9 已核实）

- 编译器：本机 Visual Studio Community 2026（MSVC `14.50.35717`）+ Windows SDK `10.0.26100`，符合 UE 5.9 官方推荐。
- 安装版引擎根目录环境变量 `UE_ROOT` 写入 `tools/local_env.ps1`（该文件含本机绝对路径，已加 `.gitignore` 不入库）。
- 常用命令（统一封装进 `tools/build_ue.ps1`，支持参数 `-Mode Editor|Game`）：
  - 生成 VS 工程：`& "$UE_ROOT\Engine\Build\BatchFiles\Build.bat" -projectfiles ...` 或 UBT `-ProjectFiles`。
  - 编译编辑器：`& "$UE_ROOT\Engine\Build\BatchFiles\Build.bat" GreylineEditor Win64 Development -Project="$Root\Greyline.uproject" -WaitMutex -NoHotReload`。
  - 无头执行 Python 脚本（纯资产/数据导入，无渲染）：
    `& "$UE_ROOT\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$Root\Greyline.uproject" -run=pythonscript -script="Tools\Py\import_data.py" -unattended -nosplash -nullrhi -NoLogTimes`
  - 需要渲染材质/截图时：把 `-nullrhi` 改为 `-RenderOffScreen`。
  - 自动化测试：`UnrealEditor-Cmd.exe "<uproject>" -ExecCmds="Automation RunTests Greyline; Quit" -unattended -nullrhi -TestExit="Automation Test Queue Empty" -log -Log=TestRun.log`。
    **判定规则**：解析日志中 `Test Completed` / `Found 0 tests` / `Automation Test Failed` 关键字与测试成功计数；不能只看进程退出码。

## 3. 官方 Unreal MCP（不依赖 Claude Code）

官方文档已核实：
- 插件标识：`ModelContextProtocol`，面板名 **Unreal MCP**（UE 5.9 默认开启）；手动在 `Edit > Plugins` 开启 **All Toolsets** 后重启编辑器（Toolset Registry 自动依赖开启）。
- 服务默认自启，地址 `http://127.0.0.1:8000/mcp`。
- 安全：`Additional Allowed Origins` 保持空，只绑定本机回环。
- 协议：HTTP POST JSON-RPC 2.0。首次请求 `initialize`（协议版本、capabilities、clientInfo），服务端返回响应头 `Mcp-Session-Id`；后续请求带该 Header 和 `Content-Type: application/json`、`Accept: application/json, text/event-stream`。调用 `notifications/initialized` 完成握手。
- **工具发现**：默认开启 Tool Search（`bEnableToolSearch=true`），`tools/list` 只返回 4 个元工具：`list_toolsets`、`describe_toolsets`、`describe_tools`、`call_tool`。先用它们查真实工具名和参数 Schema，再 `call_tool` 调用，不要猜工具名。
- **直连封装**：`tools/ue_mcp.py` 用 Python 标准库实现上述握手、SSE 解析、`list_toolsets`/`call_tool` 封装和超时重试，供主代理在命令行或脚本里 `from ue_mcp import UnrealMcpClient` 直接调用。
- 自定义工具集：需要给编辑器加项目专属操作（如“一键导入 data/*.csv 为 DataTable”“一键检查枪瞄准线对齐”）时，用 Python 继承 `unreal.ToolsetDefinition` 写工具集并在 `init_unreal.py` 注册，具体装饰器以安装后引擎自带示例源码为准，写完运行 `ModelContextProtocol.RefreshTools`。
- 自定义项目指令：写入 `Project Settings > Agentic Workflows > Model Context Protocol > Instructions`（存 `DefaultGame.ini`），写明“CSV 为数值唯一真源、服务器权威、禁 GAS/Mover、二进制资产修改前记录”。

## 4. Python / MCP / GUI 选择顺序
1. 纯逻辑与数值 → C++ 源文件 + Python 脚本改 CSV。
2. 可重复资产操作 → UE Python 脚本文件（`tools/ue_py/`），进 Git 可重跑。
3. 需要编辑器实时状态（选中的 Actor、视口相机截图、运行 PIE）→ `tools/ue_mcp.py`。
4. 只有编辑器弹出的模态窗口（首次信任 Python 脚本、插件许可确认、EULA）→ `omni_device_use` 桌面自动化点击；Epic 登录窗口交给用户输入账号密码/验证码。

## 5. 每个任务的固定验收闭环
1. 开始前 `git status` 检查工作区；写 `reports/tasks/<task>.md` 任务卡（范围与验收标准）。
2. 实现 + `python tools/validate_data.py`。
3. UBT 编译 + UE Automation Test（涉及联机再跑多进程 PIE/Gauntlet）。
4. 截图存 `reports/screenshots/`，主代理用 `Read` 亲自看图检查穿模、棋盘格贴图丢失、准星偏轴、曝光问题。
5. 扫 `Saved/Logs/` 无 Fatal / Ensure 失败 / 新增 Blueprint Runtime Error。
6. 本地 Git commit（首次提交前确认 `git config user.email` 已改为用户个人邮箱，绝不提交工作邮箱），写 `reports/` 验收报告。
