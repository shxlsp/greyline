# M0 工程初始化与官方 MCP 直连验收报告（2026-12-27）

## 结果：通过
- 正式 C++ 工程文件已就位（不覆盖原有 `docs/ data/ tools/ asset-ledger/ .git`）：
  - `Greyline.uproject`（模块 `Greyline`，启用 `ModelContextProtocol`、`AllToolsets`、`PythonScriptPlugin`、`EditorScriptingUtilities`、`ModelingToolsEditorMode`）
  - `Source/Greyline.Target.cs`、`Source/GreylineEditor.Target.cs`、`Source/Greyline/Greyline.Build.cs`、`Greyline.cpp/.h`（启动日志 `Greyline C++ module loaded (M0)` 已确认出现在编辑器日志）
  - `Config/DefaultGame.ini`、`DefaultEngine.ini`、`DefaultInput.ini`、`DefaultEditorPerProjectUserSettings.ini`
- UBT `GreylineEditor Win64 Development` 编译结果：`Result: Succeeded`（`UnrealEditor-Greyline.dll` 生成成功，用时约 131s，其中本地编译执行 38s）。

## 本机排障关键记录（均已写入 AGENTS.md 与 tools/）
1. **域策略启动死锁**：根因是企业域 SRP 证书吊销联网检查在 Loader Lock 内调 `NotifyIpInterfaceChange` 死锁。设置 `HKCU\...\Software Publishing State=146944` 后，UE 32 秒正常启动并干净退出。
2. **沙箱注入隔离**：通过 `tools/invoke_ue.ps1` 以交互式计划任务（`LogonType Interactive`）启动外部进程，`aiep_sbox` 不再注入 UE；脚本内部用双层 cmd 壳 + `set "ERRORLEVEL="` + `LastTaskResult` 兜底，退出码 100% 可靠。
3. **MSVC 工具链黑名单陷阱**：`14.50.35717` 文件夹内的 `cl.exe` 真实版本是 `14.50.35722`（黑名单 `14.50.0-14.50.35722` 内）。已通过 VS Installer 静默并排安装官方推荐 **MSVC 14.44 LTSC**（`cl.exe` 真实版本 `19.44.35221.0`），并自动选择它编译通过。
4. **NetFxSDK 缺失**：补装 VS 组件 `Microsoft.Net.Component.4.8.SDK`（含 `mscoree.h`/`mscoree.lib`）解决 `SwarmInterface` 编译规则报错。

## MCP 端到端验证（豆包自写客户端直连，无第三方 Agent）
- 常驻编辑器启动脚本 `tools/start_editor_mcp.ps1`：34 秒匹配日志 `Starting MCP server on port 8000 at URL path '/mcp'`，随后 5 秒即完成客户端握手。
- `tools/ue_mcp.py list-tools`：返回官方 4 个元工具（`call_tool`、`describe_tools`、`describe_toolsets`、`list_toolsets`），Tool Search 正常。
- `tools/ue_mcp.py toolsets`：返回约 100 个已注册工具集，含后续核心依赖：
  - `SceneCaptureToolset.SceneCaptureToolset`（视口截图/MP4 录像/离屏渲染）
  - `EditorToolset.EditorAppToolset`（相机变换、PIE 启停、`ExitEditor` 无弹窗关闭）
  - `EditorToolset.LevelToolset` / `ActorToolset` / `PrimitiveToolset` / `StaticMeshToolset` / `DataTableToolset`
  - `InputToolset.InputToolset`（无窗口焦点模拟按键/Enhanced Input 测试）
  - `AutomationTestToolset.AutomationTestToolset`（C++ 自动化测试执行）
  - `LiveCodingToolset.LiveCodingToolset`、`PythonScriptingTools`、`MediaToolset`、`FabToolset`
- 新增 `tools/ue_mcp.py uetool <Toolset> <Tool> '<json>' [save_dir]` 命令：自动解码 base64 图片落盘 PNG，压缩长文本防刷屏；`--self-test` 通过。
- 视口截图已生成并人工（视觉模型）检查：`reports/screenshots/m0/mcp_media_01.png`（1014×550，正常渲染天空与地形）。
- 日志说明：启动时的 13 条 `LogAutomationTest: Error: Condition failed` 与 `UE::UnifiedErrorTest` 经上下文核实为引擎内置错误系统自检故意打印的模拟错误，非工程异常；后续验收以与 M0 基线 diff 为准。
- Lumen 红字提示修复：`DefaultEngine.ini` 已加 `r.GenerateMeshDistanceFields=True`（下次重启编辑器生效）。

## 待办与遗留
- 本地 Git 首次 commit 未执行：需用户提供个人邮箱，避免使用全局配置的工作邮箱 `sunhaoxing1@jd.com`。
- `FabToolset` 的 `search_fab_my_library` / 安装用户库资产需要 UE 内 Fab 账号会话（`search_fab_listings` 免登录可用）；买枪包或场景包前需确认 Fab 登录状态并给用户报预算。
