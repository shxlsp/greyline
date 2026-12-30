# Greyline — 代号《灰区撤离》

一款 Windows PC 第一人称搜打撤（Extraction Shooter）游戏：**《三角洲行动》搜打撤玩法 × 《Apex 英雄》机动性与 UI 设计**，2064 年“灰潮”世界观，联机 PvPvE（初期 2–5 人朋友局，终局公网服务器 30–60 人对局，独立服务器权威）。原型代号，非最终商业名称。

## 当前状态（2026-12-30）

- Unreal Engine 5.9 工程已建立并可运行：`Greyline.uproject`、C++ 源码（`Source/Greyline/`，约 46 个代码文件）、主图/靶场/样板间、桌面测试台（`tester/GreylineTester.exe`）齐全。
- 二期大版本已完成并验收：21 把枪、33 个配件、6 名干员、5 类 6 点撤离、空投/加密破译/门禁钥匙房/机密与绝密难度/特勤处/14 种大红；四类测试（数据校验、C++ 核心、冒烟、全流程闭环）通过记录见 `验收与使用说明.md` 与 `reports/`。注意验收口径：二期通过的是单机版内容与闭环验收，联机与 3A 美术尚未达标，最终验收由 Joshua 做。
- 设计目标已于 2026-12-30 定版（联机 PvPvE、北极星、世界观收敛、通用资源原则、Blender 建模与 3A 美术标准），以 `docs/ai/00_MASTER_PLAN.md` 顶部的定版修订为准；`docs/production_plan/` 为上一代生产计划，其中“纯单机”口径已作废。
- 下一阶段：联机地基（独立服务器权威最小闭环）与核心系统通用化改造，任务拆分与进度见规划看板。

## 人看的入口

- **验收与使用说明**：`验收与使用说明.md`（桌面图标、测试台用法、内容清单）
- **世界观（收敛定版）**：`docs/worldview.md`（2064 灰潮，只服务玩法解释；与旧材料冲突以它为准）
- **顶层方案与概念扫盲**：`docs/01-给好省的顶层方案.md`（文件名中的“好省”为旧称呼，现统一称 Joshua；该文档部分口径已过期，以主计划定版修订为准）

## 开发入口

- AI 代理先读根目录 `AGENTS.md`（本机环境硬约束），再读 `docs/ai/00_MASTER_PLAN.md`（含 2026-12-30 定版修订）与对应专项文档。
- 数值唯一真源在 `data/*.csv`（14 张表）。运行 `python tools/validate_data.py` 与 `python tools/economy_sim.py` 自检。
- 协作方式：Joshua 定大方向并做最终验收，Aubrey Watson 与 Muse 共同开发；规划看板拆任务、git worktree 各自开发、合并前互相 review；代码标准为符合需求、不过度设计。开发完成后充分测试验证，再交 Joshua 验收。

## 目录约定

- `Source/`、`Content/`、`Config/`：UE 5.9 工程本体（C++ 逻辑优先、薄蓝图壳）。
- `data/`：纯文本 CSV 数值表（进 Git 普通跟踪，方便 diff）。
- `docs/`：设计文档（`ai/` 专项、`production_plan/` 上一代生产计划、`phase2_contract.md` 二期契约）。
- `tools/`：Python / PowerShell 工具脚本（数据校验、经济模拟、导入 UE、资产批处理、预检）。
- `tester/`：桌面测试台源码与程序。
- `asset-ledger/`：所有第三方素材来源、许可、NoAI 标签台账。
- `reports/`：各里程碑验收报告与性能数据；截图只入库最新验收图（`reports/v1_progress/m10_5_beauty_shots/` 6 张），其余截图本地保留、由 `.gitignore` 忽略。
- 二进制资产（`.uasset`/`.umap`/贴图/音频/模型源文件）走 Git LFS，规则见 `.gitattributes`；UE 生成目录（`Binaries/`、`Intermediate/`、`Saved/`、`DerivedDataCache/`）不入库。