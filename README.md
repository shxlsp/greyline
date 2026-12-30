# Greyline — 代号《灰区撤离》

一款只做“搜打撤”的 Windows PC 第一人称战术撤离射击游戏（原型代号，非最终商业名称）。

## 当前状态（2026-12-25）
- 已完成：引擎/建模/AI 工具链深度调研、本机编译与硬件盘点、独立 Git + LFS 目录初始化、AI 执行用全套详细技术设计书、首版数值 CSV 与校验/经济模拟脚本。
- 尚未执行（等你确认后做）：下载安装 Unreal Engine 5.9 与 Blender 5.2 LTS、生成正式 `Greyline.uproject`、安装第三方枪械/场景包。

## 人看的入口
- **顶层方案与概念扫盲**：`docs/01-给好省的顶层方案.md`

## AI 看的入口
- 本项目由**豆包 Work 全权自主开发**（不使用 Claude Code）。AI 代理先读根目录 `AGENTS.md`，再读 `docs/ai/` 下对应专项文档。
- 数值唯一真源在 `data/*.csv`。运行 `python tools/validate_data.py` 与 `python tools/economy_sim.py` 自检。

## 目录约定
- `Source/`、`Content/`、`Plugins/`：正式 UE 工程创建后生成（目前尚未生成）。
- `data/`：纯文本 CSV 数值表（进 Git 普通跟踪，方便 diff）。
- `tools/`：Python / PowerShell 工具脚本（数据校验、经济模拟、导入 UE、资产批处理、预检）。
- `asset-ledger/`：所有第三方素材来源、许可、NoAI 标签台账。
- `reports/`：各里程碑验收报告、性能数据与截图索引。
