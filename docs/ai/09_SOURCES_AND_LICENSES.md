# 09 — 调研依据来源与许可证要点（核验日期 2026-12-25）

区分官方文档与社区/媒体资料；价格与政策后续可能变，实际购买或商用发布前再核对一次当时页面。

## 1. Epic / Unreal Engine 官方来源
- UE 5.9 发布说明（Lumen/Nanite/Substrate/MetaHuman/AI 工具/原生第一人称等）：
  https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available
- Unreal MCP 官方文档（实验性；默认开启、端口 8000、`unreal-mcp` 配置键、Tool Search 四个元工具、安全与 Toolset 自定义方式）：
  https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor
- 原生第一人称渲染（防穿墙、独立 FOV）：
  https://dev.epicgames.com/documentation/unreal-engine/first-person-rendering?lang=zh-CN
- Unreal Canvas（实验性概念/3D 辅助与 BYOK）：
  https://dev.epicgames.com/documentation/unreal-engine/unreal-canvas-in-unreal-engine
- 5.9 EULA 变化（源码可公开再分发、席位门槛变化、AI 代理不单独计席位；游戏抽成仍 100 万美元后 5%/3.5%）：
  https://www.unrealengine.com/news/whats-changing-in-the-unreal-engine-eula-with-5-9
- Unreal 许可页：
  https://www.unrealengine.com/license
- 安装 Unreal Engine（需要 Epic Games Launcher 与 Epic 账户登录/EULA 同意）：
  https://dev.epicgames.com/documentation/unreal-engine/install-unreal-engine?lang=zh-CN
- 5.9 起 GitHub 源码公开（无需关联 Epic/GitHub 账号即可访问源码；Dedicated Server 仍需源码构建）：
  https://dev.epicgames.com/documentation/zh-cn/unreal-engine/downloading-source-code-in-unreal-engine
- Dedicated Server 要求源码构建：
  https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-dedicated-servers-in-unreal-engine
- UE 硬件与编译环境参考（VS2026/MSVC 14.50/Windows SDK 10.0.26100）：
  https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications
- Lyra 学习样例说明（GAS、GameFeature 模块化架构）：
  https://dev.epicgames.com/documentation/unreal-engine/lyra-sample-game-in-unreal-engine?lang=en-US
- 官方 Game Animation Sample（500+ 动作样例，Fab 页面标 `Allows usage with AI: No`，属 NoAI 标签）：
  https://www.fab.com/listings/89c66586-6f39-4d34-9b6f-9d10b05c5029
- MetaHuman 内置 Creator 与动画工具：
  https://dev.epicgames.com/documentation/unreal-engine/metahuman-creator-in-unreal-engine
- 免费无标记点视频动捕（Fab）：
  https://www.fab.com/listings/8e205196-9b5f-4a53-a613-a101fa322477
- Epic EOS Anti-Cheat（Easy Anti-Cheat）官方文档（含 Secure Boot/TPM/HVCI 等注意事项）：
  https://dev.epicgames.com/docs/epic-online-services/trust-and-safety/anti-cheat-interfaces/anti-cheat-interfaces?lang=zh-Hans

## 2. 引擎对比（Unity）与第三方工具官方来源
- Unity 6.7 LTS 发布博客（2026-12-09，两年 LTS，通向 Unity 7 CoreCLR 迁移）：
  https://unity.com/blog/unity-6.7-lts-is-now-available
- Unity 官方 MCP 文档（Claude Code/Cursor 接入编辑器、权限批准）：
  https://docs.unity3d.com/Packages/com.unity.ai.assistant@2.16/manual/integration/unity-mcp-overview.html
- Unity 取消 Runtime Fee 与 Personal 20 万美元门槛：
  https://support.unity.com/hc/en-us/articles/30322080156692-Cancellation-of-the-Runtime-Fee-and-Pricing-Changes
  https://unity.cn/legal/terms-of-service/software
- Blender 5.2 LTS 发布与维护周期（2026-07-14 发布，支持至 2028-07）及官方下载目录：
  https://developer.blender.org/docs/release_notes/5.2/
  https://download.blender.org/release/Blender5.2/
- Meshy 骨骼/动画 API（`ue5_mannequin` 等骨架模板）与官方 MCP 包（`@meshy-ai/meshy-mcp-server`）：
  https://docs.meshy.ai/zh/api/rigging-and-animation
  https://www.npmjs.com/package/@meshy-ai/meshy-mcp-server
- Tripo API 官方文档：
  https://developers.tripo3d.com/zh/docs/introduction
- KINEMATION Tactical Shooter Pack（动画、程序化后坐力、曲线、音效、文档 llms.txt / GitBook MCP）：
  https://forums.unrealengine.com/t/kinemation-tactical-shooter-pack/2659486
  https://kinemation.gitbook.io/tactical-shooter-pack-unreal/blueprints/procedural-recoil
- Perforce P4 二进制文件排他锁与免费 5 用户说明（后续多人美术团队备选）：
  https://help.perforce.com/helix-core/quickstart/current/Content/quickstart/admin-create-typemap.html
  https://get.assembla.com/blog/version-control-for-game-development/

## 3. 三角洲行动对标与技术规模参考（媒体/访谈/官方社区资料，非本项目可直接复用资产）
- GDC 2024 三角洲行动世界创建与跨平台管线（团队峰值约 300+ 人、撤离玩法大世界规模说明）：
  https://www.163.com/dy/article/IVFUE4AF0526DPBA.html
- 2026-11 游戏茶馆对话三角洲主创（引擎组深度定制、水体 ACT、Nanite/Lumen/VSM 接入与帧率优化）：
  https://www.taptap.cn/moment/870571534131921607
- 天美 GDC 跨平台技术分享（虚拟纹理、移动端 ASTC 压缩等，说明跨端成本）：
  https://view.inews.qq.com/k/20250523A09R3O00?scene=wap&no-redirect=1
- UE6 路线（远期 Verse/新场景框架、移除旧蓝图/Actor 框架的方向讨论）：
  https://forums.unrealengine.com/t/an-update-on-blueprints-and-the-path-to-ue6/2658427
- 三角洲官方合作指南（烽火地带/Operations 模式 101：仓库、撤离点类型与死亡掉落规则）：
  https://deltaforce.garena.com/en/news/system/RMDWVM
- 零号大坝撤离条件社区百科（常规 10 秒、拉闸 3 分钟、负重/丢包/付费点规则参考）：
  https://wiki.biligame.com/deltaoperation2024/%E9%9B%B6%E5%8F%B7%E5%A4%A7%E5%9D%9D

## 4. 许可关键备忘
1. 本作**纯原创名称、关卡布局与文案**，不提取/解包三角洲任何模型、音效、贴图、代码、地图与数值表（数值按自身数学模型设计）。
2. Fab Standard License 素材可以商业使用，但只允许与共同开发者在**私有仓库**共享，禁止公开原始文件；禁止原样转售素材包本身。
3. `NoAI` 标签素材按项目红线处理：不进任何生成式 AI 的输入或训练数据；仅用 MCP 在引擎里摆放、编译进游戏运行属于正常使用。
4. 个人账号、个人电脑、个人 Git 邮箱，与雇主主体做隔离。
