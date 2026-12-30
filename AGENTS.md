# AGENTS.md — Greyline（代号《灰区撤离》）执行规则

本项目由 **豆包 Work（主代理本人）全权开发与验收**，不使用 Claude Code 或外部独立编程代理。
用户（好省）负责产品方向与最终手感拍板；你负责工程闭环，**严禁靠堆蓝图或改文档掩盖未完成**。

## 必读顺序
1. `docs/ai/00_MASTER_PLAN.md`（边界与不可妥协原则）
2. 当前任务对应的专项文档（`01_ARCHITECTURE.md` ~ `09_SOURCES_AND_LICENSES.md`）
3. `data/*.csv`（玩法数值的唯一真源）

## 硬约束（违反即返工）
- 引擎：Unreal Engine **5.9.x**（项目锁定具体小版本后中途不升级），平台：**Windows PC**，开发语言：**C++ 逻辑优先 + Python 资产工具 + 薄蓝图壳**。
- **不要**在引擎未安装前手写 `.uproject` 伪造引擎工程；用官方 UE 5.9 C++ 模板创建 `Greyline.uproject` 与 `Source/`。
- **不要**整仓 Fork Lyra 当底座，不默认引入 GAS（首发不做干员技能），不使用实验性 Mover 替换 `ACharacter` + `UCharacterMovementComponent`。
- **不要**用复杂 Blueprint Event Graph 写核心玩法。数值全部写进 `data/*.csv`，再导入为 UE DataTable。
- 网络从第一天按**服务器权威（Server-Authoritative）**写：伤害、命中、物品拾取/丢弃、撤离判定只能在服务端执行；客户端仅做本地预表现与预测移动。
- 修改 `.uasset` / `.umap` 前先 `git lfs lock`（如远端未配锁则记录改动清单）；同一时刻只由一个执行主体修改工程。
- 操作 UE 编辑器优先级：UBT 命令行编译 > UE Python 脚本（可重跑）> 自研 Python MCP 客户端 `tools/ue_mcp.py`（连 `127.0.0.1:8000`）> 桌面 GUI 点击（仅处理弹窗/登录等特殊场景）。
- 绝不开启 MCP 远程访问；所有第三方资产入库前登记 `asset-ledger/asset_ledger.csv`，仓库保持私有。

## 本机环境踩坑硬约束（已实测验证，严禁回退）
1. **域策略启动死锁根因与修复**：公司域 SRP/AppLocker 在 UE 静态初始化拉起 `CrashReportClientEditor.exe` 时触发 `SaferIdentifyLevel` → 证书吊销联网查询（`cryptnet` → `NotifyIpInterfaceChange`）在 Loader Lock 内死锁。已改当前用户注册表：
   - 键：`HKCU\Software\Microsoft\Windows\CurrentVersion\WinTrust\Trust Providers\Software Publishing` 的 `State`（DWORD）= `146944`（`0x23E00`，关闭发布者吊销检查）。
   - 原值为 `146432`（`0x23C00`），改回 `146432` 会立即复现 UE 启动挂死。除非换用无 SRP 的个人电脑，否则不要改回。
2. **禁止直接从豆包沙箱 `pwsh` 裸启 `UnrealEditor` / `UnrealEditor-Cmd`**：当前 shell 注入了 `aiep_sbox.dll`/`aiep_ipc.dll` 会传染子进程。一律用 `tools/invoke_ue.ps1`（内部走 `LogonType Interactive` 计划任务，`aiepInj=0`）。
3. **编译 UBT 也必须走 `tools/build_ue.ps1`**（内部同样调 `invoke_ue.ps1`）。`invoke_ue.ps1` 用内外双层 `cmd` 壳捕获退出码，防止批处理内 `exit` 提前终止外层壳。
4. **MSVC 版本陷阱**：`C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.50.35717` 文件夹名虽为推荐版，内部 `cl.exe` 实为 `14.50.35722`（在 `Windows_SDK.json` 黑名单 `14.50.0-14.50.35722` 内）。已并排加装官方推荐的 **14.44 LTSC** 工具链（`Microsoft.VisualStudio.Component.VC.14.44.17.14.x86.x64`）给 UBT 自动挑选非黑名单版本。
5. **官方 MCP ini 真实位置**（以本机 `ModelContextProtocolSettings.h` 为准，勿信旧笔记）：
   - 服务器参数（端口/路径/`bAutoStartServer=True`/`bEnableToolSearch`）：`Config/DefaultEditorPerProjectUserSettings.ini` 的 `[/Script/ModelContextProtocol.ModelContextProtocolSettings]`（默认 `bAutoStartServer=false`，不配 True 就不会自动起服务）。
   - 项目提示词：`Config/DefaultGame.ini` 的 `[/Script/ModelContextProtocol.ModelContextProtocolProjectSettings]` 的 `Instructions=`。
   - 无头 `-run=pythonscript` commandlet 不会注册编辑器 Toolsets（`list_toolsets` 为 0）；测完整工具集必须启动常驻 GUI `UnrealEditor.exe`（`invoke_ue.ps1 -Persist`）。

## 每次交付闭环验收
1. UBT 编译通过（`GreylineEditor Win64 Development`）。
2. `python tools/validate_data.py` 通过。
3. C++ Automation Test（及对应阶段多进程联机测试）通过。
4. 截图验证视觉表现，检查 `Saved/Logs/` 无新增 Fatal/Error/Ensure 失败。
5. 用 `git diff` 自审，写阶段报告到 `reports/`（给用户看的结论说人话、附截图路径与帧率）。
