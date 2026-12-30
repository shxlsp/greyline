# Greyline 二期大版本：跨模块接口契约（所有 Agent 必读，唯一标准）

> **【最新 5 人编队与归属令（最高优先级，覆盖下文旧 Agent 1~5 称呼）】**
> 因平台 Organizer 限制，现改为 1 名总调度 Organizer + 4 名子 Agent 共 5 人，**任何子 Agent 均严禁再调用 `create_agent`**：
> - **总调度 Organizer（ORCHESTRATOR-DATA）**：`data/*.csv`（含新增 attachments/difficulties）、`tools/validate_data.py`、`tools/economy_sim.py`、`docs/对比三角洲行动_现状与升级.md`。是唯一允许编译 UE、启动 UnrealEditor/PIE、跑实机联调与最终恢复干净存档的人。
> - **子 Agent A（WEAPON）= 原 Agent 2**：文件归属同原 Agent 2。
> - **子 Agent B（WORLD_AI）= 原 Agent 3**：文件归属同原 Agent 3。
> - **子 Agent C（PLAYER_SYS）= 原 Agent 4**：文件归属同原 Agent 4。
> - **子 Agent D（HUD_TESTER）= 原 Agent 5 + 原 Agent 1 的测试软件部分**：`Source/Greyline/GreylineHUD.h/.cpp`；新建 `tools/test_bridge.py`；`tester/` 全部文件与 `GreylineTester.exe`；根目录 `灰区测试台.bat`；桌面 `D:\sunhaoxing1\Desktop\灰区撤离测试台.lnk`；`reports/tester_selftest/`。**不负责** `data/*.csv`、`validate_data.py`、`economy_sim.py`，禁止编译 UE、禁止启动 UnrealEditor/PIE，但可用 `csc.exe` 编译测试台并离线自测（含 `--dry-run` 与启动 exe 截图）。
> - 下文接口签名、CSV 列名、规则、测试要求全部不变；凡写“Agent 1”的 `validate_data.py`/`economy_sim.py`/`data` 职责由 ORCHESTRATOR-DATA 执行，`test_bridge.py`/`tester/` 职责由 HUD_TESTER 执行；凡写“第一阶段禁止编译 UE / 禁止启动 UnrealEditor”均指 4 个子 Agent，总调度 Organizer 在 4 个子 Agent 全部完工后统一编译与实机验收。

本文件由主 Agent 在 5 个并行 Agent 动工前统一制定。**凡是本契约列出的类名、函数签名、CSV 文件名与列名、按键、文件归属，一律不得更改；跨模块调用只能依赖本契约，不能假设别人会额外给你加接口。**

---

## 0. 全员铁律（违反会导致并行崩溃）

1. **环境**：工程在 `ZB-91D3R74`（`env_id=client:1044603:2794283724188441`），根目录 `C:\project\engine\greyline`。只能用 `PowerShell` 或 `Read/Write/Edit/Grep/Glob`（Bash 禁用）。
2. **禁止派生下级子 Agent**：你是最终执行者，不准再调用 `create_agent`。
3. **第一阶段禁止编译 UE、禁止启动 UnrealEditor / UnrealEditor-Cmd、禁止打开 PIE**：其他 Agent 正在同时改 `.cpp/.h`，任何一方跑 `run_build.py`/`build_ue.ps1` 都会撞 UBT。只有主 Agent 在收齐代码后统一编译，编译错误再通过 `send_message` 找回对应原作者修复。
4. **严格只写自己的文件**（见第 1 节文件归属表）：只读别人的文件可以，绝不允许改别人归属的文件（哪怕只是加一行 include 也不行——主 Agent 或契约负责人会做集成）。确需集成点且文件不归你时，把需要的调用写进自己文件或写清楚交给主 Agent 的集成说明。
5. **存档与地图保护**：
   - **严禁修改或重建 `Content/Maps/*.umap`**，也严禁运行 `tools/build_maps.py`。所有新房间、钥匙门、空投、加密匣、额外撤离点、额外 AI 小队一律**在运行时由 C++ `AGreylineDirectorActor` 生成**（原地图脚本对 actor 数量有严格断言）。
   - 当前 `Saved/GreylineProfile.json` 是用户干净初始档（450,000 哈夫币）。第一阶段不得运行任何会改写它的程序。
6. **权限与风险操作**：当前为 `ask_on_risk` 模式。严禁 `Remove-Item`、`taskkill`、`Stop-Process -Force`（会弹窗卡死）。删/移临时文件用 Python `os.remove`/`shutil.move`；关编辑器进程用 WM_CLOSE（`tools/close_editor_win.py` 思路）。
7. **编码与中文**：
   - 修改现有 `.cpp/.h` 优先用 `Edit` 工具做小范围精确替换，保留原文件编码（UTF-8）与缩进风格（Tab）。不要用 PowerShell `Set-Content` 默认编码改写含中文的 C++ 文件。若用 Python 写 C++ 文件，必须显式 `encoding="utf-8"`（不带 BOM 也可，现有文件含中文已能编译通过）。
   - CSV 一律 UTF-8（不带 BOM 即可，`FFileHelper` 与 Python `utf-8-sig` 均兼容；避免字段内出现裸换行与未加引号的逗号）。
8. **保守 C++ 写法（第一阶段没有编译器兜底）**：只用标准 UE5 API；新头文件使用 `.generated.h` 时必须放在 include 列表最后一行，UCLASS 类内部不要漏 `GENERATED_BODY()`；交叉引用的类在头文件前向声明、在 `.cpp` 里 `#include`；避免使用复杂的模板元编程、`std::filesystem` 或第三方库；数组越界前先 `IsValidIndex`；指针使用前判空。
9. **向后兼容**：现有公开 UFUNCTION、字段、键位、HUD 测试方法（`TestClickButton`、`ui_action`/`ExecuteHudAction` 等）全部保留，原有 3 个自动化测试必须继续通过。默认难度必须是 `D_NORMAL`（0 入场费），默认升级等级对初始属性无加成，保证旧测试与新玩家第一局手感不变。

---

## 1. 文件归属表（5 个 Agent 严格隔离）

| 成员 | 代号 | 唯一允许写入的文件 |
|---|---|---|
| 总调度 Organizer | **ORCHESTRATOR-DATA**（数据表 + 数据校验经济仿真 + 对比文档 + 唯一 UE 编译与实机联调） | `data/*.csv`（现有 7 个 + 新增 `attachments.csv`、`difficulties.csv`）；`tools/validate_data.py`；`tools/economy_sim.py`；`docs/对比三角洲行动_现状与升级.md`；以及统一集成阶段需要的任何修复 |
| 子 Agent A | **WEAPON**（原 Agent 2：枪械分化 + 配件系统 + 单测扩充） | `Source/Greyline/GreylineWeapon.h`、`GreylineWeapon.cpp`；**新建** `Source/Greyline/GreylineGunsmith.h`、`GreylineGunsmith.cpp`；`Source/Greyline/GreylineCoreTests.cpp` |
| 子 Agent B | **WORLD_AI**（原 Agent 3：钥匙房/保险箱破译/空投/加密匣/撤离扩展 + AI 增强） | `Source/Greyline/GreylineWorldActors.h`、`GreylineWorldActors.cpp`；`Source/Greyline/GreylineEnemyAI.h`、`GreylineEnemyAI.cpp`；**新建** `Source/Greyline/GreylineActivities.h`、`GreylineActivities.cpp` |
| 子 Agent C | **PLAYER_SYS**（原 Agent 4：角色医疗/干员/弹种/检视 + 存档/改枪存取/升级/图鉴战绩 + 难度入场 + 键鼠输入） | `Source/Greyline/GreylineCharacter.h`、`GreylineCharacter.cpp`；`Source/Greyline/GreylineProfileSubsystem.h`、`GreylineProfileSubsystem.cpp`；`Source/Greyline/GreylineGameMode.h`、`GreylineGameMode.cpp`；`Source/Greyline/GreylinePlayerController.h`、`GreylinePlayerController.cpp`；`Source/Greyline/GreylineTypes.h`（仅允许追加契约指定的字段/内容，不得改已有字段名与顺序）；`Source/Greyline/GreylineGameLibrary.h`、`GreylineGameLibrary.cpp` |
| 子 Agent D | **HUD_TESTER**（原 Agent 5 HUD & UX + 原 Agent 1 测试桥与 WinForms 测试台） | `Source/Greyline/GreylineHUD.h`、`GreylineHUD.cpp`（若需要额外静态小结构体，可放 HUD 头文件内）；**新建** `tools/test_bridge.py`；`tester/` 下全部文件（C# WinForms 源码、编译出的 `GreylineTester.exe`、配置等）；根目录 `灰区测试台.bat`；桌面 `D:\sunhaoxing1\Desktop\灰区撤离测试台.lnk`；测试台自测报告与截图（放 `reports/tester_selftest/`） |

> 集成点：Agent 4 拥有 `Character.cpp`、`GameMode.cpp`、`PlayerController.cpp`、`ProfileSubsystem.cpp`、`GameLibrary.cpp`、`GreylineTypes.h`——它是**唯一**负责在这些文件里挂接 `GreylineGunsmith`、`GreylineActivities`、`GreylineEnemyAI` 新接口的人（按本契约签名直接调用）。Agent 5 只改 HUD 两个文件，通过 `Character`/`Profile`/`GameMode`/`Weapon`/`Activities` 的公开方法读取数据，并在 HUD 里直接 `#include "GreylineActivities.h"`、`#include "GreylineGunsmith.h"`、`#include "GreylineGameLibrary.h"` 等使用公开接口。

---

## 2. CSV 数据契约（Agent 1 写数据；Agent 2/3/4/5 按此读取）

### 2.1 现有列与映射规则（不变）
- `weapons.csv` 原有 15 列全部保留且列名不变，末尾追加两列：`category,attachment_slots`。
  - `category`：`AR`（突击步枪）、`SMG`（冲锋枪）、`SR`（精确/狙击）、`SG`（霰弹枪）、`HG`（手枪）。
  - `attachment_slots`：竖线分隔可用槽位，如 `Optic|Muzzle|Grip|Mag|Stock`（手枪一般为 `Optic|Muzzle|Mag`）。
  - 武器扩充到 **18~22 把**：保留现有 `W_AR556, W_SMG9, W_AK762, W_M4A1, W_SR25, W_VECTOR, W_P92` 的 ID 与核心定位（原有测试与靶场枪池硬编码这些 ID，绝不能删！）。新增覆盖 SCAR/AS Val/AUG/MP5/P90/霰弹 M870/S12K/AWM `.338` 狙击/连狙 SVD/G18 全自动手枪/沙漠之鹰等原创中文名（避免直接照搬现实商标名可用类似“灰港重工 MK-18”“北方重工 AK-74U 风格命名”，名称大气军事风）。靶场 `F4` 循环枪池由 Agent 4 扩充为从 `GreylineData::GetWeapons()` 动态循环全部武器（**不再写死 7 把**，但前几把保持原有顺序或所有枪都能循环到，弹匣数与 CSV `mag_size` 一致）。
  - **12g 霰弹规则**：`caliber == "12g"` 的武器每次击发打 **8 颗弹丸**，每颗弹丸伤害倍率 **0.16f**（即单颗弹丸伤害 = `Ammo.base_damage * 0.16f`，再吃穿透/距离/部位公式），单发消耗 **1 发**弹壳；命中每只弹丸独立做射线检测，击杀后剩余弹丸不继续重复鞭尸计伤害。Agent 2 在 `ExecuteSingleShot` 实现；Agent 1 在 `validate_data.py` 同步用同样公式验算 TTK（12g 弹药 `base_damage` 代表近距离全中名义总伤，T1~T5 约 85~155 区间，自己配平保证贴脸秒裸甲/对高甲刮痧）。
- `ammo.csv` 列不变：`ammo_id,caliber,pen_tier,base_damage,armor_damage_mult,velocity_mps`。口径保留并扩充：`5.56`、`7.62`、`9x19`、`.45`、`12g`、`.338`、`.50`（或自选 1~2 个新手枪口径，保持精简）。新增 `ammo_id` 命名沿用 `A<前缀>_T<等级>` 风格（参考现有文件）。
  - **强约束**：每个 `ammo.csv` 的 `ammo_id` 必须在 `items.csv` 有一行 `kind="Ammo"` 且 `ref_id=<ammo_id>`，`max_stack` ≥ 30（普通弹药 60），且该物品 `display_name` 以口径数字开头（如 `5.56...`、`12g...`），这样角色备弹统计/换弹消耗与 HUD 短标签逻辑才能自动认出来。
- `armor.csv` 列不变：`armor_id,slot,cover_zones,armor_tier,durability,move_speed_mult`。扩充 T1~T6 的护甲与头盔（`slot` 为 `Vest` 或 `Helmet`，`cover_zones` 分别为 `Torso` 或 `Head`），每件在 `items.csv` 有 `kind="Armor", ref_id=<armor_id>` 对应行。
- `items.csv` 列不变：`item_id,display_name,kind,ref_id,grid_w,grid_h,weight_kg,buy_price,sell_value,heal_amount,rarity,max_stack`（末尾可加 `max_uses` 列，见 `GreylineTypes.h` 约定）。
  - `kind` 允许值：`Weapon`、`Ammo`、`Armor`、`Med`、`Loot`、`Keycard`（新增）。
  - 稀有度 `rarity`：`Common`（白）、`Uncommon`（蓝绿）、`Rare`（金橙——现有 `Rare` 是金橙色）、`Epic`（紫）、**新增 `Red`（大红，红色 `(1.0, 0.20, 0.18)`）**。（`RarityColor` 由 Agent 4 更新支持 `Red` 和 `"Gold"`。）
  - **医疗与针剂物品（固定 ItemId 与 RefId，供 Agent 4 代码分支识别）**：
    - `I_MED_BANDAGE`（绷带，止血或小额回血）、`I_MED_FIRSTAID`（急救包）、`I_MED_IFAK`（军用急救包）、`I_MED_ADV`（高级医疗箱）——沿用已有。
    - 新增 `I_MED_PAIN`（止疼药，`kind="Med"`, `ref_id="PAIN"`, `heal_amount=10`, `max_stack=5`）：解除/预防疼痛减速 40 秒。
    - 新增 `I_MED_SURGERY`（手术包，`kind="Med"`, `ref_id="SURGERY"`, `heal_amount=35`, `max_stack=2`）：治疗并清除疼痛与流血、恢复生命。
    - 新增 `I_STIM_SPEED`（肾上腺素针，`kind="Med"`, `ref_id="STIM_SPEED"`, `heal_amount=0`, `max_stack=5`）：30 秒冲刺速度 +12%、体力恢复加快。
    - 新增 `I_STIM_ADREN`（战斗兴奋剂，`kind="Med"`, `ref_id="STIM_ADREN"`, `heal_amount=0`, `max_stack=5`）：25 秒换弹速度 +30%、开镜移速提升。
    - 这些都能在商店购买（`buy_price>0`），也能在医疗箱掉落。售价永远大于回收价 `buy_price >= sell_value`（商店弹药按盒卖价 `buy_price` 对应整盒，回收按 `sell_value`——现有防套利校验已定义口径，Agent 1 不要破坏）。
  - **房卡门禁卡（固定 ID，供 Agent 3 钥匙门匹配）**：
    - `KC_ADMIN`：`display_name="行政密钥卡（蓝）"`，`kind="Keycard"`，`ref_id="KR_ADMIN"`，`grid_w=1, grid_h=2`，`buy_price=180000`，`sell_value=70000`，`max_uses=5`，`max_stack=1`，`rarity="Rare"`。
    - `KC_SUB`：`display_name="变电密钥卡（紫）"`，`kind="Keycard"`，`ref_id="KR_SUB"`，`buy_price=120000`，`sell_value=48000`，`max_uses=5`，`max_stack=1`，`rarity="Epic"`。
    - `KC_QUAY`：`display_name="码头密钥卡（金）"`，`kind="Keycard"`，`ref_id="KR_QUAY"`，`buy_price=380000`，`sell_value=150000`，`max_uses=8`，`max_stack=1`，`rarity="Red"`。
    - 卡片剩余次数用物品实例的 `Durability` / `MaxDurability` 表示（由 `MakeItem` 初始化 `Durability = MaxDurability = max_uses`，档案 JSON 读写用现有 `dur` 比例字段兼容保存剩余次数，**Agent 4 必须验证多出的 Keycard 耐久读写不丢次数**，掉落死亡盒复制 `FInventoryItem` 时原样保留剩余次数）。
    - 原 `L_KEYCARD` 保留为普通杂物/房卡残片（不要与上面的真门禁卡混淆），掉落池里可保留 `L_KEYCARD`，并在 `LT_FILECAB`/`LT_SAFE` 池里加入低权重真门禁卡 `KC_ADMIN:1`、`KC_SUB:1`。
  - **大红收藏品（`rarity="Red"`，`kind="Loot"`）**：至少 10 种原创命名（风格参考非洲之星钻石/海洋之泪宝石/金狮雕像/军用卫星核心/超算单元/古董鎏金座钟/绝密U盘/黄金陆战模型/紫晶雕刻/塞壬之声唱片等，不必全同名），价值区间 **25 万到 150 万**（如镇库之宝 `L_HEART` 星核之心 1,280,000 1×1、 `L_MATRIX` 超算核心 980,000 3×2 重 6kg 等），加上普通高价值金货/紫货填充 Intermediate 层。另外固定特殊高价值任务物品 **`L_CORE`（曼德尔加密核心，`kind="Loot"`，`3×3` 格、重 5kg、`sell_value=880000`、`buy_price=0`、`rarity="Red"`、`max_stack=1`）**：由加密匣 100% 产出；由于占 3×3，2×2 初始安全箱塞不下，升级到 3×3 安全箱才能塞进去——这是核心博弈设计！`buy_price=0` 的物品校验防套利脚本要注意允许“不可购买纯战利品 `buy_price=0`”。
  - `loot_tables.csv`：现有 6 个表 ID 保留并丰富内容（不能删已有 ID），新增：
    - `LT_VAULT`（钥匙房保险箱，3~4 roll，含较高权重 Red 大红与 T4/T5 装备子弹、房卡）
    - `LT_KEYROOM_CRATE`（钥匙房高级武器箱，2~4 roll，含好枪、高穿弹、高级配件替代高价值货）
    - `LT_AIRDROP`（空投基础战利品，3~4 roll，高价值军需品；100% 大红保底由 Activity 代码额外抽 `LT_RED_ONLY` 放入）
    - `LT_RED_ONLY`（纯大红池，`min_rolls=1,max_rolls=1`，`item_pool` 只列 `rarity="Red"` 的掉落物）
    - `LT_BOSS`（首领专属掉落，2~3 roll，高概率门禁卡、金货、概率大红）
    - `LT_SECRET_CRATE`（破译站附属物资箱）
  - 掉落池 `item_pool` 格式不变：`item_id:weight;item_id:weight`。所有引用的 `item_id` 必须真实存在于 `items.csv`。
- `attachments.csv`（新建），**精确列名**：
  `attach_id,display_name,slot,compatible_calibers,price,sell_value,mag_size_add,reload_mult,recoil_pitch_mult,recoil_yaw_mult,ads_time_mult,ads_spread_mult,hip_spread_mult,zoom_mult,silenced,weight_kg,desc`
  - `slot` ∈ `Optic` / `Muzzle` / `Grip` / `Mag` / `Stock`。
  - `compatible_calibers`：`All` 或竖线分隔口径（如 `5.56|7.62`）；注：手枪弹匣只兼容对应口径，消音器可标 `5.56|9x19|.45|7.62` 等。
  - 倍镜 `Optic` 用 `zoom_mult` 乘算（全息 1.0 倍微视野 `zoom_mult=1.05`，红点 `1.0` 快开镜 `ads_time_mult=0.92`，2 倍镜 `zoom_mult=1.35`，3/4 倍 `zoom_mult=1.9`，6 倍狙击 `zoom_mult=3.2`——乘基础 `ads_zoom` 后由 Agent 2 做合理封顶，如最大 5.5 倍，避免开镜 FOV 极小穿模，建议 Agent 2 把最终 `Row.ads_zoom` 封顶到 `[1.05, 5.5]` 且开镜 FOV 最低不小于 18 度）。
  - 数值全部围绕 1.0 合理加减（如制退器 `recoil_pitch_mult=0.85`，扩容弹匣 `mag_size_add=15` 但 `reload_mult=1.12` 略慢，`silenced=1` 的消音器同时 `muzzle_velocity` 或伤害略减可用 `recoil_pitch_mult=0.96, hip_spread_mult=1.05` 体现代价）。配件本身不进 `items.csv`（改枪台直接从哈夫币购买安装、换下自动按 `sell_value` 折算退款，见 4.3 节）。
- `difficulties.csv`（新建），**精确列名**：
  `diff_id,display_name,entry_fee,ai_hp_mult,ai_dmg_mult,ai_acc_mult,loot_luck_mult,extra_squad_count,desc`
  固定 3 行：
  - `D_NORMAL,普通行动,0,1.0,1.0,1.0,1.0,0,常规灰港守备，适合稳扎稳打积累家底`
  - `D_SECRET,机密行动,50000,1.25,1.2,1.2,1.5,2,入场缴纳5万门票，敌方护甲火力与精英特遣小队加强，高级物资爆率提升`
  - `D_ABYSS,绝密行动,120000,1.5,1.45,1.35,2.2,4,入场缴纳12万门票，重兵与特遣猎杀小队驻守，大红爆率大幅上调`

### 2.2 `GreylineTypes.h` 仅追加内容（Agent 4 执行）
- 在 `FGreylineItemRow` 内追加 `UPROPERTY() int32 max_uses = 0;`（放在 `max_stack` 后面）。
- 在 `FGreylineWeaponRow` 内追加 `UPROPERTY() FString category = TEXT("AR");` 和 `UPROPERTY() FString attachment_slots = TEXT("Optic|Muzzle|Grip|Mag|Stock");`（放在 `optimal_range_m` 后面；`LoadCsvStructs` 按表头名字反射找字段，找不到 `attachment_slots` 时会用默认值）。
- 其他已有字段、顺序、默认值一律不动（保证二进制内存布局与旧代码兼容，编译后全量重编）。

---

## 3. 枪械与配件模块契约（Agent 2 实现；Agent 4/5 调用）

### 3.1 `Source/Greyline/GreylineGunsmith.h` 公开内容（纯 C++ struct + namespace，避免 UHT 跨并行问题）
```cpp
#pragma once
#include "CoreMinimal.h"

struct FGreylineAttachmentRow
{
    FString attach_id;
    FString display_name;
    FString slot;                 // Optic / Muzzle / Grip / Mag / Stock
    FString compatible_calibers;  // "All" 或 "5.56|9x19"
    int32 price = 0;
    int32 sell_value = 0;
    int32 mag_size_add = 0;
    float reload_mult = 1.f;
    float recoil_pitch_mult = 1.f;
    float recoil_yaw_mult = 1.f;
    float ads_time_mult = 1.f;
    float ads_spread_mult = 1.f;
    float hip_spread_mult = 1.f;
    float zoom_mult = 1.f;
    int32 silenced = 0;
    float weight_kg = 0.f;
    FString desc;
};

namespace GreylineGunsmith
{
    const TArray<FGreylineAttachmentRow>& GetAttachments();
    void ReloadAttachments();
    bool FindAttachment(const FString& AttachId, FGreylineAttachmentRow& Out);
    TArray<FString> GetSlotNames();                      // 固定顺序 {"Optic","Muzzle","Grip","Mag","Stock"}
    FString SlotDisplayName(const FString& Slot);        // 瞄具 / 枪口 / 前握把 / 弹匣 / 枪托
    bool IsAttachmentCompatible(const FString& AttachId, const FString& WeaponId);
    bool IsSlotAllowedForWeapon(const FString& Slot, const FString& WeaponId);
    FString BuildSummaryText(const TArray<FString>& AttachIds, const FString& WeaponId); // 例如 "后坐 -22% | 换弹 +12% | 消音" 供 HUD 预览
}
```

### 3.2 `AGreylineWeapon` 新增/增强公开接口（Agent 2 实现，保留已有全部接口）
- 公开字段：
  - `TArray<FString> AttachedIds;`（当前已装配件 attach_id 列表）
  - `bool bSilenced = false;`
  - `FString BaseCategory = TEXT("AR");`
- 公开方法：
  - `void ApplyAttachments(const TArray<FString>& InAttachIds);` —— **必须非叠加（non-compounding）**：内部先从 `GreylineData::FindWeapon(WeaponId, FreshRow)` 重新拿基础行存入 `Row`，再依次乘算所有合法已装配件的倍率与 `mag_size_add`，计算 `bSilenced`；更新 `ADSDurationSec = Row.ads_time_ms / 1000.f`（修正：现有 `InitWeapon` 如何设 `ADSDurationSec` 照其规则同步更新）；将 `AmmoInMag = FMath::Min(AmmoInMag, FMath::Max(1, Row.mag_size))`；调用配件外观构建（消音管、瞄具环/镜体高度、加长弹匣等）让不同倍镜/消音/扩容看得见。
  - `bool IsSilenced() const { return bSilenced; }`
- 枪械本体增强（Agent 2）：
  - `BuildWeaponGeometry` 根据 `Row.category` 或 `WeaponId` 做出明显不同的枪型外观（长枪管狙击+大瞄具底座、短粗喷子+泵动护木、短小 PDW/Vector 方盒机匣、紧凑手枪造型、机枪/步枪弹匣形态与配色区分，不要所有枪都是同一个灰盒子）。
  - 射击行为：
    - `12g`：每发 8 颗独立射线弹丸、散布按 `Row.hip_spread_deg/ads_spread_deg` 略放大（喷子靠散布覆盖），单颗伤害 `Ammo.base_damage * 0.16f`，一次扣 1 发 `AmmoInMag`；弹丸命中同一敌人时由角色/AI 正常结算伤害，击杀后剩余弹丸跳过已死亡目标。
    - 连狙/栓狙手感：高倍镜 FOV 平滑收束、低倍/高倍 `ads_zoom` 生效（检查现有 `GetCurrentFOV` 对 `ads_zoom` 的公式，使其能支持 3~5 倍大倍镜）。
    - 消音器生效：枪声传播半径（`NotifyGunshotSound` 的 `HearRadius` 实参）乘 **0.35f**，枪口火光缩放变小、开火音效音调降低/音量变小（不改磁盘音频文件，用现有音效 `PitchMultiplier` 0.65、`VolumeMultiplier` 0.5）。
  - 避免与 Agent 4 改弹种冲突：保留 `SetAmmoType(const FString& InAmmoId)` 接口，允许局内切换同口径不同穿透等级的子弹（`SetAmmoType` 内部用 `FindAmmo` 更新 `Ammo` 并相应处理弹匣内余弹——简单规则：换弹种时把当前弹匣内子弹退回备弹袋计数会复杂，采用简单规则“切换弹种后弹匣保留当前发数不变，仅切换之后打出子弹的属性”或“切换后自动触发一次换弹”——契约统一采用：**切换弹种只更新 `Ammo` 属性，弹匣内余弹数保持不变**，逻辑简单稳定无吞弹）。另外提供一个公开只读 `FString GetCurrentAmmoId() const { return Ammo.ammo_id; }`。
- `GreylineCoreTests.cpp`（Agent 2 扩充，保留原 3 个测试不动）：新增至少 3 个 `IMPLEMENT_SIMPLE_AUTOMATION_TEST` 测试（命名空间前缀 `Greyline` 以便 `Automation RunTests Greyline` 一次性跑到）：
  1. `Greyline.GunsmithCompatibility`（配件存在、槽位合法、口径兼容性正确、`Optic` 倍率 >0）
  2. `Greyline.GunsmithNonCompounding`（同样配件重复 `ApplyAttachments` 两次结果完全一致，弹匣扩容 `mag_size` 与配件累加吻合——注意无头 `-nullRHI` 单测里 `AGreylineWeapon` 不要 `SpawnActor` 依赖渲染网格导致崩，数值逻辑单独写成可静态/无世界调用的纯计算函数，例如 `GreylineGunsmith::ComputeModifiedRow(BaseRow, AttachIds)` 公开在 namespace 里，`ApplyAttachments` 和单测都调它，安全无渲染依赖！）
  3. `Greyline.CatalogRichContent`（武器数 ≥18、Red 大红物品数 ≥10、三张门禁卡 `KC_ADMIN/KC_SUB/KC_QUAY` 存在且 `max_uses>0`、每张新武器都有至少一种对应口径弹药与 `items.csv` 条目）

---

## 4. 角色、存档、GameMode、PC 契约（Agent 4 实现）

### 4.1 键位（在现有绑定基础上只新增，不改已有键）
- `T`：循环切换当前武器的备弹弹种（同 `caliber` 的弹，按 `pen_tier` 升序循环，从胸挂 `RigBag` + 主包 `MainBag` 里找 `Kind=="Ammo"` 且 `RefId` 对应口径的非当前弹种 `ammo_id`，调 `CurrentWeapon->SetAmmoType(NewAmmoId)`，并在屏幕中央偏下/弹药栏上方显示短暂提示 `切换弹种：xxx`（通过 HUD 现有 Toast 或新增 `HudHintText/HudHintTimer` 公开字段让 Agent 5 画，简单可靠：`UPROPERTY(BlueprintReadOnly) FString QuickHintText; UPROPERTY(BlueprintReadOnly) float QuickHintTimer;` 放在 `Character.h` 由 Agent 4 赋值倒计时，HUD 画 3 秒淡出））。
  - 注意：若 `bInLobbyPreRaid` 或 `UiMode != 0` 或 `bDead` 或 `bSandboxInfiniteAmmo` 则忽略弹种切换（靶场无限备弹不切弹种也行，或者靶场允许在备弹池里切更好——允许靶场切弹种也可以，简单规则：非大厅非死亡非打开面板时均可切）。
- `I`：检视背包里最贵的一件物品（`MainBag`/`RigBag`/`SafeBag` 中 `TotalSellValue()` 最大且 `Kind=="Loot"` 的物品，找不到则挑最贵任意物品）。
  - 成功触发 `StartInspectBestLoot()`：设置公开字段 `UPROPERTY(BlueprintReadOnly) FInventoryItem InspectedItem;`、`UPROPERTY(BlueprintReadOnly) float InspectItemTimer = 0.f;`（设为 5.0f），并生成（或复用一个缓存的）悬浮展示 Actor/静态网格组件在镜头右前方 38cm 处缓慢旋转（如果是大红用醒目的金色/红色发光材质块组合造型，普通金货用金色），持续 5 秒自动消失；`CloseAllUI`/换武器/开火/死亡立即结束检视并销毁展示物。HUD 用 `InspectItemTimer > 0` 绘制高级检视卡片（物品名、稀有度配色边框、估值 `FormatMoney(SellValue*Stack)`、若是 Red 显示“◆ 大红收藏 ◆”）。
- 大厅默认空投/倍镜/手雷保持原有，靶场：
  - `SetupForSandboxRange` 把 `SandboxGunPool` 改为动态从 `GreylineData::GetWeapons()` 取全部武器 ID 循环（若为空回退原 7 把）；`OnCycleSandboxGun` 按该数组循环（确保循环 7 步旧测试？旧测试在终版不再作为硬断言，但契约注明：**保留前 7 把顺序与原序列一致** `W_AR556, W_M4A1, W_AK762, W_VECTOR, W_SR25, W_SMG9, W_P92`，从第 8 把起继续追加 `GetWeapons()` 里其余未包含武器，这样旧脚本前 7 步行为也完全不变！）。
  - 靶场枪身模型支持新枪（`GreylineWeapon` 由 Agent 2 负责）。

### 4.2 医疗、异常状态与干员（Agent 4）
- 增加非致命、不会破坏旧测试的“疼痛/重伤减速”机制：受到子弹伤害时有概率（或单次伤害 ≥28 时）进入 `bPainEffect`（移速 -8%），吃 `I_MED_PAIN` 或 `I_MED_SURGERY` 清除并给对应秒数免疫；**绝不影响基础走路速度低于正常的 90%**，绝不叠加成走不动路。`IsBleeding` 保持原有语义与测试兼容。
- 使用特定 `ItemId` 药品分支（在 `StartUseMedItemByUid` / `FinishMedUse` 或 `UseQuickHeal` 中处理）：
  - `I_MED_PAIN`：清 `bPainEffect` + `PainImmuneTimer = 40`，快速使用（如 1.5 秒）。
  - `I_MED_SURGERY`：治疗 `heal_amount` + 清 `bIsBleeding` + 清 `bPainEffect` + `PainImmuneTimer = 60`（用时 4~5 秒）。
  - `I_STIM_SPEED`：`StimSpeedTimer = 30`（冲刺与基础速度 +12%）。
  - `I_STIM_ADREN`：`StimReloadTimer = 25`（换弹时间缩短 25%）。
  - 以上状态写入 `GetStatusSummaryText()`（见下），且 `ApplyLoadoutFromProfile` 开局清干净所有计时器（防下局残留）。
- `UFUNCTION(BlueprintCallable) FString GetStatusSummaryText() const;`：返回给 HUD 状态栏的中文串，例如 `"健康"`、`"流血中（按H或背包选绷带）"`、`"疼痛·移速微降"`、`"止痛免疫 32s"`、`"肾上腺素加速 18s"`，可组合（用 ` / ` 分隔）。同时补充 `UFUNCTION(BlueprintCallable) int32 GetMaxHealthValue() const { return (int32)MaxHealth; }`（若已有接口不冲突即可，名字避免重复）。
- **干员扩充到 6 名**（`operators.csv` 由 Agent 1 加 3 行，Agent 4 在 `CastSkill1/CastSkill2` 按 `OperatorId` 实现）：
  - `OP_ENGINEER`（工程·磐石）：`X` 战术掩体墙（在玩家面前 3 米、前方朝向生成一堵宽 3.6m 高 1.4m 厚的矮墙，带碰撞，20 秒后自动销毁；碰撞体要避开卡死玩家自己——生成在正前方 330cm 处，玩家不会嵌在里面）；`V` 遥控高爆雷（向前投掷一颗粘性高爆雷/大威力手雷：直接复用或强化现有 `AGreylineGrenade` 生成逻辑，伤害半径更大，由现有 Grenade 类处理，不要改 `WorldActors` 里的 Grenade 行为以免越权——Agent 4 生成现有 `AGreylineGrenade` 即可并减少冷却时间，或者由 Character 自己 Tick 追踪一颗延时爆炸定时器 + 范围伤害，后者更可控！推荐 Character 内部维护一个延时爆炸列表 `{Loc, Timer}`，到点做范围射线/距离伤害给周围 `AGreylineEnemyAI` 并生成小型烟/闪光视觉）。
  - `OP_SUPPORT`（支援·长风）：`X` 战地医疗包（立即回血 35 + 清除流血与疼痛 + 脚下生成持续 8 秒每秒回 4 点血的微型恢复场——用计时器在 Character Tick 里每 0.5 秒结算即可，无需生成复杂蓝图）；`V` 强心激素（立即获得 20 秒 `StimSpeedTimer` 与 15 秒 `StimReloadTimer`，并补充手雷 +1 或短时间减伤 20%——做减伤字段 `DamageResistTimer` 在 `ApplyIncomingBullet` 乘 0.8）。
  - `OP_SHADOW`（渗透·夜枭）：`X` 暗影潜行（12 秒基础移速 +15%、脚步声不被 AI 听见——通过公开只读 `bool IsFootstepSilent() const` 给 AI 用，并在 HUD 顶部显示潜行状态）；`V` 电磁脉冲震荡（以玩家为中心半径 28 米内所有 AI 强制调用 `ApplyFlashStun(5.f)` 眩晕并被侦察标记——直接 `TActorIterator<AGreylineEnemyAI>` 循环调用现有 `ApplyFlashStun` 方法即可！顺手把 `ReconPulseTimer = 12.f` 设上，一次到位）。
  - 干员选择在大厅 UI（Agent 5 画）调现有 `Prof->SelectOperator(Id)`（Agent 4 确保 `SelectOperator` 接受所有 `operators.csv` 中的 ID）。

### 4.3 Profile 改枪、升级、难度与战绩图鉴（Agent 4）
新增公开成员与方法（持久化到 `Saved/GreylineProfile.json`，读旧档缺失字段时用默认值不崩）：
- 难度：
  - `FString DifficultyId = TEXT("D_NORMAL");`（`UPROPERTY` 可选，普通 C++ 字段也可，但为了能被 Python 直接 `get_editor_property` 访问**强烈建议所有给测试用的字段加 `UPROPERTY(BlueprintReadOnly)`**！）。
  - `UFUNCTION(BlueprintCallable) bool SelectDifficulty(const FString& InDiffId);`（校验在 `data/difficulties.csv` 存在，保存 JSON）。
  - 难度配置结构体或读取函数：在 `GreylineGameLibrary.h/.cpp`（归 Agent 4）添加：
    ```cpp
    struct FGreylineDifficultySpec {
        FString diff_id, display_name, desc;
        int64 entry_fee = 0;
        float ai_hp_mult = 1.f, ai_dmg_mult = 1.f, ai_acc_mult = 1.f, loot_luck_mult = 1.f;
        int32 extra_squad_count = 0;
    };
    // namespace GreylineData 内：
    const TArray<FGreylineDifficultySpec>& GetDifficulties();
    bool FindDifficulty(const FString& DiffId, FGreylineDifficultySpec& Out);
    void ReloadDifficulties(); // 也加进 ReloadAll()
    ```
- 配件存储（三个枪槽对应槽号 `1, 2, 3`）：
  - `TArray<FString> AttachIdsSlot1, AttachIdsSlot2, AttachIdsSlot3;`（持久化为 JSON 数组 `att1, att2, att3`）。
  - `UFUNCTION(BlueprintCallable) TArray<FString> GetAttachmentsForSlot(int32 SlotIdx) const;`（1/2/3，其它返回空数组）。
  - `UFUNCTION(BlueprintCallable) bool BuyAndInstallAttachment(int32 SlotIdx, const FString& AttachId);`
    - 规则：查 `SlotIdx` 对应的当前装备枪 ID（1=`Primary1WeaponId`, 2=`Primary2WeaponId`, 3=`PistolWeaponId`，空枪返回 false）；调 `GreylineGunsmith::IsAttachmentCompatible` 校验；找出同 `slot`（如都是 `Optic`）的已装旧配件，若有则退款 `旧.sell_value`；净花费 `NetCost = 新.price - 旧退款`（`NetCost` 小于 0 时按 0 算并退还差额）；若 `Credits < NetCost` 返回 false；否则扣 `NetCost`、更新对应 `AttachIds` 数组（移除同槽旧 id、加入新 id）、`SaveProfile()` 返回 true。**HUD 预览价格时可按同样规则展示“净花费”**，HUD 也可调简单 getter `int64 GetAttachmentNetCost(int32 SlotIdx, const FString& AttachId) const;`（Agent 4 一并实现，HUD 直接调用最稳）。
  - `UFUNCTION(BlueprintCallable) bool RemoveAttachment(int32 SlotIdx, const FString& SlotName);`（移除该槽位配件并退 `sell_value` 哈夫币，保存）。
  - `Character::ApplyLoadoutFromProfile()` 给 `Weapons[0/1/2]` 分别调用 `W->ApplyAttachments(Prof->GetAttachmentsForSlot(i + 1))`。
- 特勤处升级（全部通过统一 getter 供 HUD 展示，杜绝 HUD 写死价格）：
  - 新公开字段（加 `UPROPERTY` 以便测试脚本读取）：`int32 TrainingLevel = 0; int32 MedBayLevel = 0;`
  - 统一接口（`Kind`：0=主包扩容、1=安全箱、2=仓库、3=训练中心、4=医疗站）：
    - `UFUNCTION(BlueprintCallable) int32 GetUpgradeLevel(int32 Kind) const;`（主包/安全箱/仓库返回 `BagLevel/SafeLevel/StashLevel`；训练/医疗返回 0~5 级）
    - `UFUNCTION(BlueprintCallable) int32 GetUpgradeMaxLevel(int32 Kind) const;`（主包 4 级、安全箱 4 级、仓库 4 级、训练 5 级、医疗 5 级）
    - `UFUNCTION(BlueprintCallable) int64 GetUpgradeCost(int32 Kind) const;`（已满级返回 0；主包/安全箱/仓库保持原有价位递增，新增 4 级费用：主包 4 级 28 万、安全箱 4 级 45 万、仓库 4 级 50 万；训练中心第 n+1 级 `(n+1)*80000`；医疗站 `(n+1)*60000`）
    - `UFUNCTION(BlueprintCallable) bool UpgradeTraining();`
    - `UFUNCTION(BlueprintCallable) bool UpgradeMedBay();`
    - `GetMainBagW/H` 扩展到 4 级（1:6×8, 2:7×9, 3:8×10, 4:9×11）；`GetSafeBagW` 按级 `1→2, 2→3, 3→3, 4→4`，`GetSafeBagH` 按级 `1→2, 2→2, 3→3, 4→4`（即 4 级安全箱为 4×4，3 级为 3×3 能装下 3×3 加密核心！）；`GetStashW/H` 扩展 4 级（1:14×12, 2:18×14, 3:24×16, 4:28×18）。
    - 原有 `UpgradeBag/UpgradeSafeBox/UpgradeStash` 改为内部统一走 `GetUpgradeCost/MaxLevel` 扣钱升级，保持原函数签名可用（Agent 5 的升级页按钮调 `ExecuteHudAction` 时同样可继续走原 `upgrade_bag` 等 tag 或新 tag，统一兼容）。
  - 属性加成（`Character` 在 `ApplyLoadoutFromProfile` 时读取应用）：
    - 训练中心：每级基础移动速度 +2%（叠乘算在最终 MaxWalkSpeed 里，不要每 Tick 累积叠加！存基础速度每次重算）。
    - 医疗站：`MaxHealth = 100.f + MedBayLevel * 5.f`，满状态潜入时 `Health = MaxHealth`（旧测试默认 `MedBayLevel=0` 故 `MaxHealth=100` 不变）。
- 战绩历史、总阵亡与大红收藏图鉴：
  - `UPROPERTY(BlueprintReadOnly) int32 TotalDeaths = 0;`（KIA 和 MIA 各加 1，存 JSON）
  - `FString RaidHistoryJson = TEXT("[]");` + `UFUNCTION(BlueprintCallable) FString GetRaidHistoryJson() const;`（最近 10 局 JSON 数组字符串，元素含 `time`（用简单格式如 `第N局` 或游戏内小时分钟字符串，不要用会随系统变麻烦的格式，直接 `FDateTime::Now().ToString(TEXT("%m-%d %H:%M"))`）、`result`（`EXTRACT_SUCCESS`/`KIA`/`MIA`）、`title`（中文如“撤离成功”）、`haul`（带出价值整数）、`kills`、`seconds`）
  - `void RecordRaidResult(const FString& Reason, int64 Haul, int64 SafeValue, int32 Kills, float DurationSec, const FString& ExtraTitle);`（由 GameMode 在 `HandlePlayerExtracted/HandlePlayerKilled/HandlePlayerMia` 中各调用一次；**确保 `TotalRaids` 只在每局结束时递增一次**：先检查现有 `TotalRaids` 在哪里递增，修正为提取/阵亡/超时三种结算各递增一次，避免重复累加导致撤离率超 100%。另外 `TotalExtracts` 只在提取成功时 +1，`TotalKills` 保持原有累加一次——检查 GameMode 与 Profile 现在有没有两边同时加 `TotalKills` 导致重复，确保每局击杀只加一次！）
  - 大红图鉴：`UPROPERTY(BlueprintReadOnly) TArray<FString> RedCodexIds;`（存 JSON 字符串数组 `red_codex`；在 `SettleRaidSuccess` 把玩家带出的 `MainBag + RigBag + SafeBag`（注意 `SafeBag` 如果已经在 Profile 的 SafeBag 同步了别重复处理，按玩家实际带出的所有非初始装备物品检查 `Rarity=="Red"` 或 `ItemId=="L_CORE"`）的 `ItemId` 加入 `RedCodexIds` 去重，并在 `GetSummaryJson()` 里输出 `"red_codex_count"` 和 `"red_codex"` 数组、`"total_deaths"`、`"extract_rate"`、`"training_level"`、`"medbay_level"`、`"difficulty"` 等方便外部测试与测试台直接读取）。
  - `WriteItemsArray/ReadItemsArray`：保持 Keycard 剩余使用次数（`Durability` / `MaxDurability`）和堆叠正确往返（读旧档缺 `dur` 字段默认满耐久/满次数）。

### 4.4 GameMode（Agent 4）与 Agent 3 Director / Extraction 对接
- `AGreylineGameMode` 新增公开字段/方法：
  - `UPROPERTY(BlueprintReadOnly) FString LobbyNotice;`（大厅顶部红色提示文字，普通操作清空；门票不足时写提示）。
  - `UPROPERTY(BlueprintReadOnly) FString DifficultyDisplayText = TEXT("普通行动");`
  - 设置持久化（存 `Saved/GreylineSettings.json`， BeginPlay 加载）：
    - `UPROPERTY(BlueprintReadOnly) float MouseSensitivityMult = 1.f;`（0.4~2.5）
    - `UPROPERTY(BlueprintReadOnly) float FovSetting = 95.f;`（85~105）
    - `UPROPERTY(BlueprintReadOnly) float MasterVolumeMult = 1.f;`（0~1）
    - `UPROPERTY(BlueprintReadOnly) FString QualityPreset = TEXT("High");`（`Low` / `Medium` / `High`）
    - `UFUNCTION(BlueprintCallable) void SetGameSetting(const FString& Key, const FString& Value);`（`Key` ∈ `sens` / `fov` / `vol` / `quality`；更新字段、`SaveGameSettings()` 持久化，质量档立即执行 `GEngine->Exec(GetWorld(), ...)` 缩放设置如 `sg.ShadowQuality`、`sg.EffectsQuality`、`sg.PostProcessQuality`，Low 档 0/1/1，Medium 2/2/2，High 3/3/3）
  - `Character` 的视角鼠标转动（`OnLookYaw`/`OnLookPitch`）乘以 `GM->MouseSensitivityMult`（通过 `GetWorld()->GetAuthGameMode<AGreylineGameMode>()` 取，判空）；基础 FOV 计算用 `GM->FovSetting` 替代硬编码 95（默认值 95 与现状完全一致，Plan1/Plan2 的 BaseFOV 作为微调差值或保持原逻辑——简单做法：如果玩家改过 `FovSetting`（≠95）则优先用 `FovSetting`，否则用现有预设 `BaseFOV`）。Character 换弹速度 `GetReloadSpeedMult()` 结合针剂 `StimReloadTimer`。
- `DeployFromLobby()` 流程增强（保留原空仓保护）：
  1. 若非靶场，查 `Prof->DifficultyId` 对应 `FGreylineDifficultySpec`：若 `entry_fee > 0`：
     - `Prof->Credits < entry_fee` → 设 `LobbyNotice = FString::Printf(TEXT("哈夫币不足：%s 需要 %s 入场费，当前仅有 %s（可切换普通行动或先跑刀攒钱）"), ...)`，不出发，返回。
     - 足够 → 扣 `entry_fee`，`LobbyNotice.Empty()`，`Prof->SaveProfile()`。
  2. 原有 `ApplyLoadoutFromProfile`、传送、计时器重置照常。
  3. 启动难度与 Director：遍历当前地图所有 `AGreylineEnemyAI` 调 `It->ApplyDifficultyScale(Spec.ai_hp_mult, Spec.ai_dmg_mult, Spec.ai_acc_mult)`（对该 AI 只作用一次，AI 内部有 `bDifficultyApplied` 防重复）。
  4. 若场上还没有 `AGreylineDirectorActor`，`SpawnActor<AGreylineDirectorActor>`，并调用 `Director->InitForRaid(Spec.loot_luck_mult, Spec.extra_squad_count, Spec.ai_hp_mult, Spec.ai_dmg_mult, Spec.ai_acc_mult)`。
     - Director 内部自己监听对局是否已开始生成动态事件（空投倒计时、特遣小队生成）；密钥房和破译站等固定场景设施 Director 可在自身 `BeginPlay` 直接生成（大厅在高空 Z=3360，看不到地面细节也不影响；若大厅开局还没点 Deploy 时也有钥匙房存在完全没问题）。
- `RestartRaidImmediate` / `OpenMainMapLobby` 保持原逻辑（换图重开自动重刷 Director，不残留上个世界的 Actor）。当 `RestartRaidImmediate` 重开自动潜入时（`bAutoDeployNextLevel`），`DeployFromLobby` 会再次被调：机密/绝密下会再次收门票（符合逻辑，大厅提示或结算页已写明）。为了避免 `bAutoDeployNextLevel` 路径里 `DeployFromLobby` 扣费失败导致既不出发也不在大厅，若自动再潜入时余额不足付门票，自动把难度降回 `D_NORMAL` 并正常潜入（写 `Prof->DifficultyId = "D_NORMAL"; Prof->SaveProfile();`），绝不卡死。

### 4.5 角色交互挂接（Agent 4 在 `GreylineCharacter.cpp` 写）
- `InteractSearch()`：
  - 保留最前面 `UiMode != 0` 关闭面板逻辑、拉闸开关优先逻辑。
  - 在搜索 `AGreylineLootContainer` 之前，先调 `GreylineActivities::TryInteractNearest(GetWorld(), this, 400.f)`，若返回 true 则 `return true`（包含钥匙门刷卡、破译站启动/取走加密匣、空投箱开启拿取等）。
  - 物资箱搜索距离保持 360cm 或微放宽到 400cm、角度权重保持平滑（避免背包附近两个箱子来回跳选中：一旦开始 `SearchingContainer` 读条，玩家没走远超 450cm 就别打断读条，翻包体验更好）。
- 新增公开 UFUNCTION `UFUNCTION(BlueprintCallable) FString GetNearbyInteractHint() const;`：返回供准星下方显示的中文交互提示（不带方括号前缀或统一带 `[F] ` 前缀——契约规定**带 `[F] ` 前缀**或空字符串 `""`）：
  - 若附近 400cm 内有 `GreylineActivities::GetNearestInteractPrompt(GetWorld(), const_cast<AGreylineCharacter*>(this), 400.f)` 非空 → 返回它（Prompt 本身由 Agent 3 生成时就带 `"[F] "` 前缀）。
  - 否则若 360cm 内有未搜完物资箱 → 返回 `"[F] 搜刮 " + 箱名`；若附近有已打开且还有货的箱 → `"[F] 打开装备包/物资箱"`；若 320cm 内未拉闸开关 → `"[F] 拉闸开启撤离"`；都没有返回 `""`。
  - 大厅 `bInLobbyPreRaid` 或 `UiMode != 0` 或 `bDead` 时返回 `""`。

### 4.6 PlayerController 鼠标输入（Agent 4）
- 左键保持原逻辑（模态/大厅调 `H->HandleMouseClick()` 并吞掉开火）。
- **右键新增**：`Params.Event == IE_Pressed && Params.Key == EKeys::RightMouseButton` 且（`P->IsUiModalOpen() || P->bInLobbyPreRaid`）→ 调 `H->HandleRightMouseClick()` 并 `return true`（防止大厅/背包右键触发开镜）。`AGreylineHUD::HandleRightMouseClick()` 由 Agent 5 实现。
- 大厅 Esc 键或返回游戏：大厅时按 `Esc` 不应把光标藏掉；保持 `ForceRefreshMouseCursor` 在大厅 `bInLobbyPreRaid` 始终 `bShowMouseCursor = true`。模态面板（背包/地图/菜单）打开时也始终显示光标，关闭后立刻隐藏光标并重新捕获视角。

---

## 5. 局内活动与 AI 契约（Agent 3 实现）

### 5.1 `GreylineActivities.h` 对外接口（namespace + `AGreylineDirectorActor`）
```cpp
// 小地图与大地图标记结构（纯 C++ struct）
struct FGreylineMapMarker
{
    FVector Pos = FVector::ZeroVector;
    FString Kind;      // KeyRoom / Cipher / Airdrop / PaidExtract
    FString Label;     // 中文短名，如 "蓝卡房" "加密匣" "空投" "付费撤离"
    bool bActive = true;
};

namespace GreylineActivities
{
    // 返回带 "[F] " 前缀的最近可交互活动提示；无则返回空串
    FString GetNearestInteractPrompt(UWorld* World, AGreylineCharacter* P, float MaxDistCm = 400.f);
    // 执行最近的交互（若该活动是持续读条过程也可瞬时推进/开启），消费了交互返回 true
    bool TryInteractNearest(UWorld* World, AGreylineCharacter* P, float MaxDistCm = 400.f);
    void GetMapMarkers(UWorld* World, TArray<FGreylineMapMarker>& Out);
}
```
类 `UCLASS()` `AGreylineDirectorActor : public AActor`（定义在 `GreylineActivities.h`）：
- `void InitForRaid(float InLootLuckMult, int32 InExtraSquads, float InAiHpMult, float InAiDmgMult, float InAiAccMult);`（由 GameMode 生成后立刻调用；若未调用过，BeginPlay 用默认值 1.0 / 0 小队也能正常运行）
- UFUNCTION 测试/查询接口（供 Python 测试脚本直接调用）：
  - `UFUNCTION(BlueprintCallable) FString GetActivitySummaryJson();` —— 返回 JSON 字符串，含 `keyrooms`（数组：每项含 `id`（`KR_ADMIN`/`KR_SUB`/`KR_QUAY`）、`display`、`unlocked`（bool）、`door_x/door_y/door_z`、`inside_x/inside_y/inside_z`（房内安全传送点）、`loot_boxes_left`）、`ciphers`（数组：`pos_x/pos_y/pos_z`、`started`、`progress01`、`finished`、`claimed`）、`airdrop`（`active`、`landed`、`opened`、`x/y/z`、`next_in_s`）、`extra_squads_spawned`。
  - `UFUNCTION(BlueprintCallable) bool DebugUnlockKeyRoomForTest(const FString& DoorId);`（直接开锁但不给玩家发钥匙，仅用于场景检查）
  - `UFUNCTION(BlueprintCallable) bool DebugSpawnAirdropNow();`（立即触发一次空投并直接落地完成或加速落地）
  - `UFUNCTION(BlueprintCallable) bool DebugFinishCipherNow();`（直接把最近一个未完成的破译站设为完成可领取状态）

### 5.2 活动内容细则（全部运行时生成，自建建筑不破坏 `.umap`）
- 主场景判断：Director 在 `L_Range`（地图名含 `Range`）直接不生成任何活动内容（避免靶场多出箱子/AI 影响原有靶场测试！所有 `if (GetWorld()->GetMapName().Contains("Range")) return;`）。
- **3 座门禁密钥房（C++ 用 Cube/Cylinder 静态网格体块拼独立坚固小房间）**：
  - 在相对空旷区域自建**占地约 8m×7m、高 3.6m** 的独立金库房（地板薄板 + 三面完整墙 + 正面带 2.4m 宽门洞的墙 + 顶盖 + 内部点光源 + 顶部醒目颜色招牌板 + 门外刷卡门禁柱 Actor（即交互载体本身）+ 一扇可滑开（开槽平移）的金属门扇 + 房内 **2 个保险箱（`LT_VAULT`）和 2 个高级武器箱（`LT_KEYROOM_CRATE`）**——直接用 `SpawnActor<AGreylineLootContainer>` 生成，`ConfigureLoot` 指定表，开箱照旧走 `Character` 原生搜刮界面！）。
  - 三个位置（Agent 3 需保证建在地面 Z≈0 且无原建筑重叠；选址如下，写代码时用向下射线 `LineTraceSingleByChannel` 探测实际地面 Z 贴在地面，并做四周墙体完整性，正面门洞朝向空地道路方向）：
    - `KR_ADMIN` 行政密钥室（门禁卡 `KC_ADMIN`/`ref_id="KR_ADMIN"`）：中心 **(13200, 8800)**，门朝 **-Y（南）** 即朝向 Y=5500 的方向（门口 4m 半径不得放墙/箱子）。
    - `KR_SUB` 变电密钥室（门禁卡 `KC_SUB`/`ref_id="KR_SUB"`）：中心 **(-14000, -6600)**，门朝 **+Y（北偏东方向净空：朝向 -Y 或 +Y 选朝向 Y=-8000 以南方向，避免变电站：变电站中心 Y=-13600，所以门朝 -Y（南）朝向 Y=-7250 主路更顺！）** → **定死门朝 `-Y`（南，朝主路 Y=-7250）**，中心放 `(-14000, -6000)`（西码头区 Y 最小 -5500，但集装箱列阵在 X=-14800 到 -6400、rows_y 含 `-4400` 箱长 12m 沿 X 宽 2.44 沿 Y，箱子 Y 范围大概 `[-4522,-4278]`，中心 Y=-6000 在北边界墙 -17200 与集装箱 -4400 之间，安全，但 Agent 3 需验证离主路中心线 Y=-7250 不堵路——主路标线 Y=-7250，房宽 7m 占地 Y∈[-6350,-5650] 可避开主路中心，若有疑虑移到 `(-13800, 11800)` 北侧空地朝 -Y。允许 Agent 3 在保持三 ID 不变前提下微调坐标到确认开阔的位置，并把最终坐标写进 JSON 汇总和自己的交付汇报！）。
    - `KR_QUAY` 码头密钥室（门禁卡 `KC_QUAY`/`ref_id="KR_QUAY"`）：中心 **(13500, 11200)** 附近（靠近东北轻载撤离但不重叠撤离圈：轻载撤离在 `(13200,-15800)` 不在那，此处东北侧；避开东北出生点 `(14800,12200)`：该点距 `(13500,11200)` 有 1660cm 即 16.6m，安全），门朝 `-Y`（南）。
  - 刷卡逻辑：玩家靠近门外交互点 400cm 内，`GetNearestInteractPrompt` 显示：
    - 未解锁且玩家身上有匹配 `ref_id`（`Kind=="Keycard"`）且 `Durability >= 1` 的卡：`"[F] 刷卡开启：行政密钥室（本卡剩余 X 次）"`。
    - 未解锁但无匹配卡：提示 `"缺少门禁卡（商店可购买行政密钥卡）"`——注意：这种情况 `TryInteractNearest` 返回 true 并在 `Character` 的 `QuickHintText` 上显示“缺少对应密钥卡”或返回 true 通过 RaidState 播报，避免按 F 没反应让玩家困惑。
    - 刷卡成功：扣除这张卡 `Durability -= 1`（若 `Durability <= 0` 从对应背包 `RemoveByUid` 移除该卡，并提示卡片已用完），解锁门（`bUnlocked=true`，门扇平移到侧墙后，门洞完全可通过，碰撞随门移开），刷内部物资箱 loot（若 `ConfigureLoot` 在 BeginPlay 已自动填充则直接可用），往 `RaidState` 推送公告 `"行政密钥室已解锁，高价值保险箱开放！"`。
    - 房内物品搜完/门已开后提示 `密钥室已开启`（不可重复刷卡扣次数！）。
  - 提供 `GetKeyRoomLocations` 或经由 `GetMapMarkers` 输出小地图位置。
- **2 座曼德尔加密破译站（高风险高回报）**：
  - 位置：地图中部偏热闹但开阔的两处（如 `(-6800, 6800)` 和 `(7800, -9600)` 附近的开阔路面，Agent 3 射线测地高），外观为一个发光加密柱 + 顶部天线环。
  - 交互三阶段：
    1. 未开始：提示 `"[F] 开始破译曼德尔加密匣（需 25 秒，期间全图播报并引来附近敌人）"` → 按 F 启动 `started=true`。
    2. 破译中（Director Tick 推进 `progress01`，不受玩家站不站在旁边限制，鼓励玩家去找掩体守点——**注意在无人值守 PIE 限帧 3 FPS 时 DeltaTime 有 0.33s 一跳但游戏时钟流速仍 1:1，测试里可以等真实 26 秒或用 `DebugFinishCipherNow()` 加速**）：开始瞬间全图 `PushAnnouncement("警告：曼德尔加密破译已启动，全图位置暴露！")`，并把半径 60 米内的 AI 设为警觉（可通过给附近 AI 短暂 `ApplyFlashStun`？不要眩晕敌人引怪反逻辑——提供 AI 公开方法 `void AlertToLocation(const FVector& Loc);` 让 AI 进入警觉并前往该位置搜索，Agent 3 在 `EnemyAI` 实现该公开方法）。
    3. 破译完成（`progress01>=1`）：全图播报 `"曼德尔加密破译完成，核心已解锁！"`，在破译站上方生成一个亮红金色旋转核心展示块；玩家靠近按 F 领取：向 `P->AddItemToBags(MakeItemById("L_CORE", 1), false)` 放入 `L_CORE`（`3×3` 大红、重 5kg、价值 880,000），同时额外给玩家 `AddItemToBags` 一件 `LT_SECRET_CRATE` 掉落物；若背包放不下提示 `"背包空间不足，请清理主背包后再取核心"` 且不标记已领取。领取后 `claimed=true` 展示块销毁。
- **空投争夺事件（Director 定时 + 全图播报）**：
  - 开局（`InitForRaid` 或首次 `Tick` 检测到对局激活后）启动计时：第一次空投在对局开始后 **75 秒**触发，此后每 **150 秒**一次（同时地图上最多保持 1 个未开启空投，避免无限堆积）。
  - 触发时从 3 个开阔候选点选一个（如 `(-2500, -1500)`、`(6200, -7800)`、`(-6800, -6200)`，先射线测地面 Z），全图播报 `"空投运输机抵达：红色信号烟已标记在地图，先到先得！"`。
  - 空投表现：一个军用补给箱 Actor（Box 网格拼红绿箱体 + 降落伞圆柱/顶盖，直接从空中 Z+6000 缓降到地面或测试直接落地——缓降耗时 8 秒落地，落地时发闷响播报并升一束**红色光柱**和红色信号烟 `AGreylineSmokeVolume`（烟默认灰白色就配红光柱更醒目））。未落地前地图标记闪烁 `"空投(降落中)"`，落地后常亮。
  - 开箱交互：玩家靠近 400cm 按 F 开启（可立即开启或 2 秒开启——做成**按一次 F 直接打开并弹出 loot 结果/把战利品放进地上一个 `AGreylineLootContainer` 尸体/装备包式箱子供玩家用熟悉的搜刮面板挑选**最稳！具体：开箱后生成一个 `AGreylineLootContainer`（`ConfigureLoot("空投补给箱", "LT_AIRDROP", 3)`），并**额外用 `RollLootTable("LT_RED_ONLY")` 抽 1 件大红物品 `AddDeathLootItems` 加进去**，销毁或标记原空投箱 `opened=true`，自动帮玩家打开该箱的搜刮 UI（调 `P->OpenLootUIFor(Box)`）——这样玩家体验极佳：按 F 开箱直接看到一箱高级装备加一件保底大红，点拿取或右键狂拿即可！）
  - `DebugSpawnAirdropNow()` 直接跳过缓降把空投放到地面并生成，方便测试一键验证。
- **额外敌方特遣小队（模拟三角洲“真人玩家干员”的威胁感）**：
  - `extra_squads_count`（普通 0、机密 2、绝密 4）支 3 人战术小队（每队 1 名精英护卫 `Archetype=1` + 2 名**特遣干员 `Archetype=3`**），在远离玩家当前落点的 3~4 个预设点生成（避免刷玩家脸上！距离玩家出生位置至少 80 米）。
  - 特遣干员（`Archetype=3`）：灰绿/黑色作战服、头盔 T4~T5、护甲 T4~T5，武器外观用深灰长枪管步枪，`DisplayName` 用有辨识度的代号（如“黑狐小队·斥候”“毒蛇雇佣兵·突击手”等），掉包用更好的掉落表或携带一件额外高价值战利品（在 `Die` 掉落盒里额外 `MakeItemById` 加一件金货/房卡碎片）。
- **AI 增强（`GreylineEnemyAI.h/.cpp`）**：
  - 保留现有 `Archetype 0/1/2` 手感与掉落基础不变（普通模式默认 `ai_hp_mult=1` 时血量、伤害、精度完全不变，不破坏旧平衡！）。
  - 新增 `Archetype=3` 特遣干员分支与外观材质区分。
  - 公开方法：`ApplyDifficultyScale(float HpMult, float DmgMult, float AccMult)`（内部 `bDifficultyApplied` 保证只缩放一次；`Health` 与 `MaxHealth` 乘 `HpMult`，`FireOneRoundAt` 造成伤害乘内部 `DamageScaleMult`（默认 1），`BaseAccuracy` 乘 `AccMult`）；`AlertToLocation(const FVector& Loc)`（设置 `bAlerted=true`、`LastKnownTargetPos=Loc`、`StateLabel` 相应状态）。
  - 脚步声听觉：在 `Tick`/`UpdatePerception` 中，若玩家未死亡且 `P->GetVelocity().Size2D() > 560.f`（高速冲刺/滑铲）且与 AI 距离 < 1050cm（10.5 米），且 AI 未被闪白眩晕，则让 AI 起疑转向声源方向（设 `LastKnownTargetPos` 为玩家位置并轻度警觉，不要穿墙 100% 锁定开枪——仍受原有 `LOS` 视线判定才开枪！）。若 Agent 4 在 Character 提供 `IsFootstepSilent()` 可以调用判空跳过；契约规定 Agent 4 **提供 `bool IsFootstepSilent() const;`（不加 UFUNCTION 也可以，普通 public C++ 方法）**返回是否处于夜枭潜行状态，Agent 3 在 `#include "GreylineCharacter.h"` 后直接调用它！（契约写死签名：`bool IsFootstepSilent() const;`，非 UFUNCTION，纯 C++ 调用）。
  - 受击反应/战斗走位优化：被击中后更聪明地短暂横移（现有 `StrafeTimer` 逻辑保留微调，不要改得太激进导致站桩假人测试不过）；`GetHealthFraction()` 无需加（HUD 直接用 `GetHealth()`，加 `UFUNCTION(BlueprintCallable) float GetMaxHealth() const { return MaxHealth; }` 供 HUD 画敌人血条）。
  - 消音器：Agent 2 在 `Weapon` 发射时传更小的 `HearRadius` 给现有 `NotifyGunshotSound` 静态接口即可，EnemyAI 不用改签名。
- **付费撤离与丢包撤离（Agent 3 在 `AGreylineExtractionPoint` 与 Director 实现）**：
  - 现有 `Regular`、`Switch`、`Weight` 逻辑一行都不要破坏（原回归测试依赖）。
  - 在 `AGreylineExtractionPoint` Tick 中补全：
    - `Kind == "Paid"`：从 `GreylineData::FindExtract(ExtractId, Row)` 读 `fee_in_raid`（25000）和 `channel_s`。玩家在圈内时：若 Profile `Credits < fee_in_raid` 显示状态牌 `"付费撤离：哈夫币不足（需 %d）"` 且不开始读条；足够时正常倒计时读条（`ChannelDuration`），读条满撤离瞬间扣 `Prof->Credits -= fee_in_raid; Prof->SaveProfile();` 再调 `GM->HandlePlayerExtracted(P, this)`。外观颜色可用蓝色/青色光柱区分绿色常驻撤离（如果材质方便改，不方便就用状态文字清楚标注）。
    - `Kind == "DropBackpack"`：条件为 `P->MainBag.Items.Num() == 0`（**主背包无物品即可撤，胸挂弹挂和安全箱物品保留！**；如果玩家背的是初始空主包或已把主包掏空即满足）：不满足时状态文字 `"丢包撤离：需先清空主背包（Tab 打开丢弃或转移物品，胸挂保留）"` 且不重开读条；满足时正常读条撤离。为了避免把主包物品弄丢在地图外——提示文案清楚，玩家自愿选择；或者更友好方案：**丢包撤在撤离成功时把主包（此时为空）不带，本来空的就是空的，无需额外逻辑**。提示写清楚“把主背包清空（可塞进胸挂/安全箱）即可快速撤离”。
  - Director 在主图非靶场 `BeginPlay` 生成两个新撤离点 Actor（`AGreylineExtractionPoint`）：
    - `E_PAID`（河滩付费撤离）：放在 **`(-15500, -1250, 2)`** 或确认空旷的西河道南端空地（西河道撤离在 `(-15600, 3500)`，避开它至少 40 米：`(-15500, -11000, 2)` 西南河道方向，Agent 3 选一个不与西集装箱/出生点 `(-14800,-12200)` 重叠的位置——出生点 `(-14800,-12200)` 太近！改用 **`(15500, 7800, 2)` 东南侧道路外**（东公路常驻在 `(15600,0)` 相距 78m，东北出生 `(14800,12200)` 相距 47m，距离都够远），或者 `(-12000, 14500, 2)` 西北河道公路（西北出生 `(-14800,12200)` 距离 36m，安全）。Director 选好坐标后用向下射线贴地，并把坐标写进 `GetActivitySummaryJson()` 方便测试传送过去！
    - `E_DROP`（维修管道丢包撤离）：放在 **`(-12500, 14500, 2)` 西北物流通道**（避开付费撤离至少 30 米，或放在东北角 `(11800, 14200, 2)`，距东北出生 `(14800,12200)` 37m、距东北轻载 `(13200,-15800)` 很远——定 **`(11800, 14200, 2)`**，门/光圈不挡路，用射线贴地）。把 `E_DROP` 和 `E_PAID` 在 `data/extraction_points.csv` 设 `enabled=1`（Agent 1 负责改 CSV；`ConfigureFromCsv` 若检查 `enabled` 在 `BeginPlay` 读取，动态 SpawnActor 后设置 `ExtractId` 需要在 `BeginPlay` 前生效或重新触发配置——注意：`SpawnActor` 默认构造函数后立即执行 `BeginPlay`！因此若要按 `ExtractId` 配置，采用 `SpawnActorDeferred<AGreylineExtractionPoint>` → `Set ExtractId` → `UGameplayStatics::FinishSpawningActor`；或 `ConfigureFromCsv` 设为 public 并手动再调一次；若 `ConfigureFromCsv` 在构造函数或 `PostInitializeComponents` 里读，需看源码处理——Agent 3 自己读 `GreylineWorldActors.cpp` 确保动态 spawn 出来的 `E_PAID`/`E_DROP` 正确加载 CSV 的 `Kind`、`ChannelDuration`、`fee_in_raid` 且 `DisplayName` 非空！）

---

## 6. HUD 与用户体验契约（Agent 5 实现，只改 `GreylineHUD.h` / `GreylineHUD.cpp`）

### 6.1 基础规范（保持干净中文界面、不叠字、不出框）
- 沿用虚拟分辨率坐标系（现有 `VT`、`ToScreen`、`TextWidthApprox`、`FitW` 等机制）。所有面板用 `FitW` 限制文字宽度，不画超框长串英文，不出现豆腐块。
- **按钮悬停高亮**：在 `Button(...)` 里判断鼠标虚拟坐标 `(VMouseX, VMouseY)` 是否落在 `[X, X+W]×[Y, Y+H]` 内：悬停时边框变亮金色/青色、底色提亮约 20%，禁用时保持灰色调不变。这一步极大提升“鼠标敢不敢点、点哪了”的顺畅感。
- 大厅增加**右上/底部全局「键位与设置」按钮**，点开进入 `UiMode = 5`（战术菜单页），大厅模式下点“返回”关闭回大厅。

### 6.2 右上角常驻小地图（三角洲灵魂，必做！）
- 仅在对局进行中 `UiMode == 0` 且非大厅非死亡时，在屏幕**右上角**（不要和右上“行动时间/存活敌数”重叠——小地图放右上角 `(ScreenW - 270, 52)` 或把行动时间/存活数移到小地图正上方居中一行！规划好布局不遮挡）。
- 尺寸约 `248×248` 像素（虚拟 1920×1080 坐标），方形圆角暗色半透明底 + 细金边，标题小字 `灰港` 和指北 `N`。
- 地图范围对应世界坐标 ±17200（地图实际边界）映射到方格：固定北向上，绘制简洁分区色块（西码头蓝灰块、中央仓储灰块、东行政棕块、北变电绿灰块、道路浅灰十字条，参考 `DrawTacticalMap` 现有的投影换算，抽出一个共用 helper 或在两处各自算一致的 `(x+17200)/34400` 归一化）。
- 小地图上图标：
  - 玩家：亮黄色/白色三角箭头，随玩家 `GetActorRotation().Yaw` 旋转方向（可用两条短线或三角形近似指向）。
  - 撤离点：遍历 `AGreylineExtractionPoint`（未触发的用亮绿方块小点，未开启的拉闸点用暗黄空心点）。
  - 钥匙房 / 加密匣 / 空投：调 `GreylineActivities::GetMapMarkers(GetWorld(), Markers)` 绘制：钥匙房橙色小方点、破译站紫色小菱形/方块（破译中闪动）、空投红点/金色大方点（`bActive` 时呼吸闪烁）。
  - 敌人：半径 120 米（12000cm）内所有未死 `AGreylineEnemyAI` 显示红点（其中被侦察脉冲标记中或正在开枪/警觉的显示更亮红三角，普通未警觉的也显示暗红点即可——单机游戏提高可读性优先！首领用金红大点）。
- `M` 打开的战术大地图（`DrawTacticalMap`）同步把这些 `GreylineActivities::GetMapMarkers` 画上去并在右侧/图例行加上对应中文图例与距离。

### 6.3 大厅新页面与原有页面升级
当前 `LobbyTab`：`loadout` / `stash` / `shop` / `upgrade`，扩展为 6 个分页按钮（排成一行或两行，确保不挤占标题）：
`loadout 起装` / `gunsmith 改枪台` / `stash 仓库` / `shop 商店` / `upgrade 特勤处` / `archive 战绩图鉴`
- **起装页（loadout）**：
  - 顶部或预设下方加 **行动难度选择卡/按钮组**：`普通行动（免费）` / `机密行动（门票 5 万）` / `绝密行动（门票 12 万）`（读 `GreylineData::GetDifficulties()` 获取名称与 `entry_fee`），高亮当前 `Prof->DifficultyId` 对应项，点击执行 tag `"sel_diff"` Param 为 `diff_id` → 调 `Prof->SelectDifficulty(Param)`。
  - 显示当前难度简短说明（AI 血量/伤害倍率、额外特遣小队数），并在起装页顶部明显画 `GM->LobbyNotice`（非空时红底白字，不与其他文字重叠，比如专门留一条 36px 高提示横幅位，或者画在“开始行动”按钮正上方空位——Agent 5 选干净空位）。
  - 干员选择支持全部 6 名（`GreylineData::GetOperators()` 循环画 6 张紧凑卡或 3×2 网格小按钮，不再写死 3 个干员位！检查现有 `DrawLobbyLoadout` 干员卡写法后改成循环全部干员）。
  - 主武器 1、主武器 2、手枪卡片下方显示已装配件数（如 `配件 3/5`）。
  - 保持原预设按钮 tag（`preset` param `0/1/2` 之类，先读现有代码别改现有 tag 名！原有测试脚本 `test_click_button` 按 tag 调用，绝不能改名！现有 tag 名先 Grep `ExecuteHudAction` 看清楚并在你的汇报里列明你新增与保留的 tag）。
- **改枪台页（gunsmith）**：调 `GreylineGunsmith` 与 `Prof` 接口。
  - 上方 3 个枪槽切换按钮：tag `"gs_slot"` param `"1"` / `"2"` / `"3"`（`GS_Slot` 成员默认 1），显示当前槽位装备的枪名与口径；若该槽无枪显示提示（无枪时空枪不可改）。
  - 左侧 5 个槽位栏（`瞄具 Optic`、`枪口 Muzzle`、`前握把 Grip`、`弹匣 Mag`、`枪托 Stock`）：显示当前已装配件名（没装显示“未安装”），旁边或点击槽位筛选右侧候选。
  - 右侧候选配件列表：用 `GreylineGunsmith::GetAttachments()` 循环过滤 `IsSlotAllowedForWeapon(slot, wid)` 且 `compatible_calibers` 匹配当前枪 `caliber`（或直接显示全部兼容候选前 N 条，加分页或分槽切换——简单清晰：顶部 5 个槽位按钮 tag `"gs_catslot"` param `"Optic"` 等，下方列表只显示该 `slot` 且 `IsAttachmentCompatible` 为真的配件，每行显示中文名、加成简述（`BuildSummaryText` 或该件属性描述 `desc`）、净花费 `GetAttachmentNetCost(Slot, attach_id)` 和按钮 `[购买并安装]`（tag `"gs_buy"` param `attach_id`）/ `[卸下]`（tag `"gs_remove"` param `slot`））。
  - 下方实时显示当前枪 5 槽总览与改枪综合效果（`BuildSummaryText(Prof->GetAttachmentsForSlot(GS_Slot), wid)`），并给一条“去靶场试枪”快捷按钮（复用现有去靶场 action tag）。
- **特勤处升级页（upgrade）**：改为 5 张卡片（仓库、安全箱、主包扩容、训练中心、医疗站），**全部**从 `Prof->GetUpgradeLevel/GetUpgradeMaxLevel/GetUpgradeCost` 读取（不再写死原三卡！保留原 3 个升级 tag 对应 Kind 0,1,2 的语义或改成统一新 tag `"upg"` param `"0"`~`"4"` 并在 `ExecuteHudAction` 中分发到 `UpgradeBag/UpgradeSafeBox/UpgradeStash/UpgradeTraining/UpgradeMedBay`——注意保留原有升级 tag 也能工作，你可以同时接受旧 tag 和新 tag）。
- **战绩图鉴页（archive）**：
  - 左半区生涯总览：总资产估值（哈夫币 + 仓库估值可算 `StashBag.GetTotalSellValue()`）、哈夫币、总行动场次 `TotalRaids`、成功撤离 `TotalExtracts` 与撤离率（`TotalRaids>0 ? TotalExtracts*100/TotalRaids : 0`）、总击杀 `TotalKills`、总阵亡 `TotalDeaths`、历史最佳单局带出 `BestHaulValue`。
  - 中部/右半区上方：**最近 10 局战绩列表**（解析 `Prof->GetRaidHistoryJson()`，用 UE 自带 `FJsonSerializer` 或 `TJsonReaderFactory` 解析数组，每行画 `时间 | 撤离成功/阵亡/迷失 | 带出 xx 万 | 击杀 n | 用时 mm:ss`，颜色按成败红绿区分；空时显示“暂无行动记录，去灰港打第一局吧”）。
  - 下半区：**大红收藏图鉴**（用 `GreylineData::GetItems()` 过滤 `rarity == "Red"` 的所有物品，做成网格小卡片：已获得（`Prof->RedCodexIds` 含该 `ItemId`）的点亮彩色边框 + 物品名 + 估值；未获得的画暗色剪影 + `???` + 名称或“未解锁”——给玩家收集目标感！网格放不下可只显示 8~12 个固定格或支持翻页 `archive_page`）。

### 6.4 局内 HUD（`UiMode == 0`）增强
- 屏幕上方指南针增强：若已有 `DrawCompass` 保留并确保显示方向刻度/东南西北汉字 + 当前角度；在罗盘上叠加**最近的活跃撤离点方向小绿三角**（可选，增强不迷路体验，不强求复杂图标，文字不重叠优先）。
- 准星区域：
  - 动态十字准星随移动/开火轻微张开；命中反馈保留并区分爆头（金色叉）、普通命中（白叉）、击杀（红色粗叉）。
  - **瞄准目标信息（三角洲同款敌人信息）**：当玩家未开镜或开镜瞄准前方 150m 内一名活着的 AI 且视线无遮挡时（可用简单角度点积 >0.996 快速找最靠近准星中心的敌人，不必每帧复杂射线，隔几帧一次即可），在准星上方/敌人头顶屏幕投影位置画小血条 + `AI 名字/代号` + `Lv 或 等级标识`（精英/首领名字用橙色）。
  - **交互提示**：`UiMode == 0` 时读 `P->GetNearbyInteractHint()`，非空则画在屏幕准星正下方（`CY + 90` 附近）半透明黑底框内（例：`[F] 刷卡开启：行政密钥室（本卡剩余 5 次）`），这是玩家找得到物资箱、门、空投的关键引导！注意不要和 `SearchingContainer` 搜索读条文字重叠（正在搜索读条时优先画搜索读条进度，交互提示下移或隐藏）。
- **右上行动信息 + 常驻小地图协调布局**：不重叠即可（例如小地图放右上角 `(CanvasWidth - 270, 64)`，行动剩余时间/存活敌人数放在小地图正上方紧贴小地图宽度的位置，击杀信息 KillFeed 放小地图下方左侧留出间距）。
- **左侧/左下行动目标引导（前 3 步新手任务，不干扰老人）**：局内非大厅显示一个紧凑小面板（放在左上方或左侧中部空白处，绝不与左下血条/护甲/负重重叠）：
  - 目标 1：`搜刮 3 个物资容器（当前 n/3）`——统计 `MainBag` 内非初始装备物品数或统计已搜开箱数（最稳：Character 里加一个 `UPROPERTY(BlueprintReadOnly) int32 LootContainersSearchedCount = 0;` 由 Agent 4 在 `FinishSearchContainer()` 首次搜完容器时 +1！契约已写，Agent 4 实现该字段，Agent 5 直接读取。若重启关卡重置为 0 即可）。完成画绿勾。
  - 目标 2：`击败一名敌人或成功拉闸（当前 n/1）`（`P->TotalKills >= 1` 或拉闸已激活）。
  - 目标 3：`前往地图绿圈撤离点撤离（M 查看地图）`（若处于任意撤离读条中显示“撤离读条中，坚持住！”）。
  - 再加一行小字提示当前行动目标推荐（比如附近有未领取的完成加密匣或已落地空投时显示“提示：空投/加密匣已就绪，高风险高回报！”）。
- 状态栏：画 `P->GetStatusSummaryText()`（疼痛/针剂/潜行状态一眼可见）与当前弹种标签（现有 `AmmoShort2` 保留，旁边加一行小字 `T 切换弹种`）；武器切换栏（右下或底中）除 `1 2 3` 外若当前枪装了倍镜，可在右下显示 `倍镜倍率 ×1.9` 或 `消音` 小标签。
- 检视卡片：当 `P->InspectItemTimer > 0.f` 时，在屏幕右侧中部（别挡准星，放屏幕右半区中间偏右 `X = W*0.63`）画一张金色/红色发光边框展示卡：`正在检视` + 物品名（大号字，稀有度颜色）+ `估值：¥ xxx`（用 `FormatMoney`）+ 若为 Red 或 `L_CORE` 加一行醒目大字 `◆ 红运当头 · 稀世珍品 ◆`。
- 快捷提示 `QuickHintText`：若 `P->QuickHintTimer > 0` 在屏幕顶部居中偏下（比如 `CY - 180`）显示一条半透明黑底金字提示（换弹种提示、缺钥匙提示等）。

### 6.5 背包、搜刮、菜单与结算完善
- **右键快捷操作**：新增 `void HandleRightMouseClick();`（在 `AGreylineHUD` public 区声明；`PlayerController` 会调用它）。它复用 `VMouseX/VMouseY` 和当前绘制时记录的可点击矩形列表——实现技巧：在 `DrawBagGrid` / 绘制仓库格 / 绘制搜刮左栏格子时，把每个格子的虚拟矩形和格子物品 `Uid` 存进成员数组 `GridItemHits`（`TArray<FGreylineHudItemHit>`，每次 Draw 相关页时填充），`HandleRightMouseClick()` 遍历 `GridItemHits` 找包含鼠标点的格子：
  - 在搜刮面板（`UiMode==3`）左栏点中箱子物品 → 立即执行“拿取该物品进玩家背包/安全箱”（调用现有搜刮拿取逻辑对应的函数，例如 `ExecuteHudAction("loot_take", UidStr)`——**先看现有 `ExecuteHudAction` 里拿取按钮的 tag 和 Param 格式，直接复用同一段代码或抽成小函数**）。
  - 在背包面板（`UiMode==2`）点中主包/胸挂物品 → 若可进安全箱（安全箱装得下且价值高或不是弹药）则移入安全箱，否则在主包/胸挂之间转移（或统一执行与现有选中按钮相同的安全动作）。把行为做成确定且不易误丢：右键把主包/胸挂里的物品**移入安全箱（塞得下时）或移入另一背包（塞得下时），绝不因右键直接丢弃销毁物品**！
  - 在仓库（大厅 stash）点中仓库格子物品 → 武器/护甲类调用装备（现有装备函数），弹药/普通物资类快捷出售一件（如果 `ItemId` 是 `Rarity=="Red"` 或价值 ≥10 万的物品，右键不直接卖，只 `ShowToast("贵重物品请选中后点出售按钮确认")` 防手滑卖大红！）。
  - 为便于自动化测试，额外提供等价 tag 供 `ExecuteHudAction` 调用（如 `"right_click_uid"` param `UidStr` 走同一个处理函数，测试可直接调 `TestClickButton("right_click_uid", Uid)`）。
- **Esc 战术菜单（`UiMode==5`）**：
  - 标题保持 `战术菜单（局内实时进行）`（大厅里打开时标题显示 `游戏设置与操作指南`）。
  - 分两块清晰排布（左右双栏或上下分区，中文不叠字）：
    - 左栏「画面与操控设置」（全部用按钮档位循环切换，不需要输入文本框，简单不出错！）：
      - 鼠标灵敏度：`0.6x / 0.8x / 1.0x / 1.2x / 1.5x / 2.0x` 循环（tag `"set_sens"` param 数值字符串，调 `GM->SetGameSetting("sens", Param)`）
      - 基础视野 FOV：`85 / 90 / 95 / 100 / 105` 循环（tag `"set_fov"`）
      - 主音量：`静音 0 / 25% / 50% / 75% / 100%` 循环（tag `"set_vol"`）
      - 画质流畅档：`Low 流畅优先 / Medium 均衡 / High 高画质` 循环（tag `"set_quality"` param `Low`/`Medium`/`High`），附一句小字 `低帧或卡顿可切「流畅优先」提升帧数`
    - 右栏「操作速查表」（全中文分两列紧凑排版，键位与源码完全一致）：
      - WASD 移动 · 鼠标左键 射击 · 右键 开镜
      - Shift 冲刺/屏息 · C/Ctrl 蹲或冲刺滑铲 · 空格 跳/跳铲
      - Q/E 左右探头 · R 换弹 · T 换弹种 · B 单发/全自动
      - 1/2/3 切主副手枪 · X/V 干员技能 · G 手雷 · H 打药
      - F 搜刮/刷卡/破译/拉闸 · Tab 背包 · M 地图 · I 检视最贵战利品
      - 右键格子：快速拿取/转移/装备 · Esc 本菜单 · F1 枪感预设
      - 靶场专属：F4 换全部枪 · F2 移动靶开关 · F3 重置靶子
  - 底部按钮：`继续行动 / 返回大厅`（原关闭 tag）、`返回特勤处大厅`（局内可用现有回大厅逻辑；没有则调 `GM->OpenMainMapLobby()`）、**`退出游戏到桌面`**（tag `"quit_game"` → 调用 `UKismetSystemLibrary::QuitGame(this, GetOwningPlayerController(), EQuitPreference::Quit, false)`）。
- **结算页（`UiMode==6`）**：在现有清晰版式基础上加一行本局枪械表现（命中率 `TotalHits/TotalShots`、爆头数 `TotalHeads`、当前难度名 `GM->DifficultyDisplayText`）和大红提示（如果 `GM->LastHaulValue >= 300000` 显示 `本局收获颇丰！可去仓库与改枪台升级装备`）。保留现有按钮 tag 不改名！

---

## 7. 测试桥与测试台软件契约（Agent 1 实现）

目标：好省不懂代码，双击桌面 **`灰区撤离测试台`** 就能打开一个独立 Windows 桌面窗口（真正的 `.exe`，不是浏览器网页），在里面一键跑测试、看进度日志与报告、看截图、用中文表格改小机制参数并自动备份/校验/回滚。

### 7.1 `tools/test_bridge.py`（纯 Python 标准库 + 项目已有 `tools/qa_lib.py` / `ue_mcp.py`）
Python 解释器路径固定：
`C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe`
（纯标准库，不依赖 PIL/numpy。）所有写 CSV 的地方用 UTF-8。

命令行接口：
```
python tools/test_bridge.py --suite data
python tools/test_bridge.py --suite unit
python tools/test_bridge.py --suite smoke
python tools/test_bridge.py --suite pie
python tools/test_bridge.py --suite all        # 依次 data -> unit -> smoke -> pie（若编辑器在则 pie 复用 MCP）
python tools/test_bridge.py --dry-run --suite pie  # 仅验证脚本语法与计划，不启动 UE（供第一阶段 Agent 1 自测）
```
统一行为与输出契约：
1. 每次运行在 `reports/test_runs/<run_id>/`（`run_id` 格式 `YYYYMMDD_HHMMSS`）创建目录，写 `result.json`，并打印**一行**机器可读结尾标记（测试台据此解析退出与汇总，不依赖解析长日志）：
   `TEST_BRIDGE_JSON:{"run_id":"...","suite":"data","passed":true,"total":4,"passed_count":4,"failed_count":0,"duration_sec":12.3,"summary_md":"...绝对路径...","result_json":"...绝对路径..."}`
   同时在 stdout 全程实时打印简短中文进度行（`print(..., flush=True)`，带 `[1/4]` 步骤号），让测试台日志框实时滚动不卡死。
2. `result.json` 结构固定：
   ```json
   {"suite":"data","passed":true,"started_at":"...","duration_sec":0.0,
    "cases":[{"name":"中文测试名","passed":true,"detail":"中文结果说明","duration_sec":0.1}],
    "screenshots":["绝对路径png1.png"],
    "summary_md_path":"...","profile_restored":true}
   ```
3. **存档保护（极其重要）**：除纯离线的 `data` 套件外，运行 `unit` / `smoke` / `pie` 前先把 `Saved/GreylineProfile.json` 原始字节读入内存/临时备份文件；测试结束后**确保恢复的磁盘文件与测试前逐字节一致**（PIE 结束时先关 PIE 或关编辑器，再覆盖回备份文件；若复用外部已开编辑器，关闭 PIE 后写回备份字节）。在 `finally` 里执行恢复，保证中途异常也不会弄坏用户存档！绝不删除或覆盖其他无关文件。
4. 各套件要求：
   - `data`（必须完整自测通过）：调用 `tools/validate_data.py`（解析退出码与 `ALL DATA VALIDATION PASSED`）和 `tools/economy_sim.py`（或它自己的输出文件，检查破产救济/套利逻辑），外加一个快速完整性检查（所有 CSV 无 BOM 读取正常、武器≥18、Red 大红≥10、配件表行数≥25、三张钥匙卡齐全、门禁卡房 ID 对应）。写 `summary.md` 中文报告。
   - `unit`：参照现有 `tools/run_unit_tests_final.py`（用 `UnrealEditor-Cmd.exe`、参数 `-ExecCmds=Automation RunTests Greyline -TestExit=Automation Test Queue Empty -unattended -nullRHI -nosplash -nosound`、看门狗 `PatchBacktracer.exe` 确保 1 个在跑、超时 240 秒后用 `ctypes` `OpenProcess(0x0001)`+`TerminateProcess` 仅杀自己拉起的 PID）。解析日志中的 `Test Completed` 行与 `Result={Success}` 统计通过的测试名称与数量（至少 ≥6 个测试且全部 Success 才算 passed）。日志里的具体测试名放进 `cases` 数组。
   - `smoke`：备份存档后，先确保 PatchBacktracer 在跑（不在则启动 1 个），通过根目录 `启动游戏_灰区撤离.bat`（或直接按同样参数 `UnrealEditor.exe Greyline.uproject L_GreylinePort -game ...`）拉起独立游戏窗口，记录新出现的 `UnrealEditor.exe` PID，连续观察 **95 秒**确认进程仍存活（跨过 60 秒崩溃点，每 10 秒打印一次心跳），然后对**该 PID 的可见 `UnrealWindow`** 发 `WM_CLOSE`（只关这个 PID 的窗口，不影响别的 UnrealEditor！），等待最多 30 秒确认该 PID 退出；在 `finally` 恢复备份存档字节。检查项：进程存活 95 秒、窗口标题含 `Greyline`、干净关闭退出、存档未被改动。
   - `pie`：完整 PIE 自动化闭环（MCP 通道）：
     - 若 `http://127.0.0.1:8000/mcp` 已可用且存在游戏世界/编辑器世界（通过 `tools/ue_mcp.py` 简单调用或 `qa_lib` 尝试连接）→ **直接复用已开编辑器**，不重复启动、测试完也不关闭它。
     - 否则自己用类似 `tools/launch_ue_patch.py` 的方式拉起带 `-ModelContextProtocolPort=8000` 的编辑器（确认 PatchBacktracer 在跑，确保单个看门狗实例），等待最多 240 秒直到日志出现 `Starting MCP server on port 8000` 且 MCP 客户端调用成功；若自己拉起的，测试结束用 `WM_CLOSE` 关闭这个编辑器的 `UnrealWindow` 并等退出。
     - 启动 PIE 跑 `L_GreylinePort`（可以用编辑器 Unreal Python `unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_GreylinePort')` + `LevelEditorSubsystem.editor_play_simulate()` 或 `unreal.EditorLevelLibrary`/`play_in_editor` 方法——参考 `tools/qa_final_batch1.py` 是怎么启动 PIE 的，先读它沿用已验证的 PIE 启动与停止方法！）。
     - 测试用例覆盖（写成独立可容错函数，单个失败记录堆栈摘要但继续跑后面的用例；测试之间该重置 Profile 用 `prof.reset_profile_to_defaults(); prof.save_profile();` 保证互不污染）：
       1. 大厅 UI 与难度切换：默认干净档 450,000，切到 `D_SECRET` 但调低测试现金可验证门票不足拦截（设 `Prof->Credits = 20000` 点 `deploy_from_lobby()` 应仍在 `bInLobbyPreRaid=True` 且 `LobbyNotice` 非空；再设回 450,000 切回 `D_NORMAL`）。
       2. 配件购买安装与实战生效：`buy` 起装预设 1 或保持默认枪，`buy_and_install_attachment(1, ...)` 买一个弹匣扩容与瞄具/枪口配件 → 潜入后确认 `Weapons[0]` 的 `Row.mag_size` 或后坐属性确实改变，且重复调 `apply_attachments` 数值不叠加。
       3. APEX 滑铲/跳铲机动自测：沿用现有 `debug_start_mobility_test` 或直接调用（注意 PIE 后台 3 FPS，直接跑 `debug_invoke_action` 或直接读现有原生自测接口能稳定拿结果的方式）。
       4. 钥匙房真实刷卡链路：给玩家 `debug_give_item("KC_ADMIN", 1)`，传送到 JSON 报告的第一个 `KR_ADMIN` 房门外交互点，`interact_search()` 或 `GreylineActivities` 提示检查 → 断言房解锁、卡次数减 1（原 5 次变 4 次），传送进房内（`inside_x/y/z`）搜刮房内的 `LT_VAULT` 箱拿到战利品（或至少验证房内物资箱 Items.Num()>0 且用 `take_loot_idx` 拿一件成功）。
       5. 空投 100% 大红：调 Director 的 `debug_spawn_airdrop_now()`，传送到空投位置附近按交互 `interact_search()` 触发开箱，断言地上生成的空投箱 Items 中至少 1 件 `Rarity == "Red"`！
       6. 曼德尔加密匣：传送到第一个 cipher 位置附近启动破译（断言 `started=true`），调 `debug_finish_cipher_now()`，再 `interact_search()` 领取核心，断言主包/胸挂或可用空间加入 `L_CORE`（注意 `L_CORE` 3×3 较大，测试前确保主背包空间够或先 `bag` 清理腾出位置）。
       7. 付费撤离与丢包撤离条件：传送到 `E_PAID` 点查询 `kind` 与状态（测试读条付费或至少验证触发与扣费逻辑——读条受 PIE 时间影响，可以直接测机制函数或用 `debug` 加速，不要死等不可靠的东西）；传送到 `E_DROP` 点验证 `MainBag` 非空时状态提示丢包要求、清空 MainBag 后条件满足。
       8. 医疗针剂/换弹种/检视：给玩家发 `5.56` T1 弹与 T4 弹备弹、发 `I_STIM_SPEED` 和一把高价值红货放进背包，`cycle_ammo_type()`（若 Python 反射名蛇形转驼峰可调 `p.cycle_ammo_type()`）断言 `CurrentWeapon.Ammo.pen_tier` 变化；`start_inspect_best_loot()` 断言 `InspectItemTimer > 0`；使用针剂断言计时器/状态文本包含对应词。
       9. 仓库右键等价动作与干员技能：调 `hud.test_click_button("right_click_uid", uid)` 验证对应动作执行不报错；切换 `OP_SHADOW` 干员并 `cast_skill2()` 断言附近 AI 被眩晕（或技能 CD > 0）。
       10. 靶场全枪池：`open_range_map()`（等重载后外部重新获取 w/p/gm/hud！）验证循环切换全部枪弹匣与 CSV 一致、移动靶开关正常。
       11. 经典回归闭环（确保没改坏原玩法）：回主图普通模式起装→潜入→4 发 T3 弹击杀 AI→拿装备包→把大红/金条放入安全箱→拉闸撤离或常驻绿烟撤离成功→带出结算正确、安全箱保留。
     - 每个阶段抓几张关键截图存到 `reports/test_runs/<run_id>/shots/`（用 `q.shot` 引擎内截图，不含系统弹窗残影），路径放进 `screenshots` 数组。
5. `tools/validate_data.py`（Agent 1 扩充）：
   - 保留原有所有校验输出 `ALL DATA VALIDATION PASSED`（成功时仍打印这行字），覆盖新 CSV 列、新武器口径/弹匣、新配件兼容性与数值合理区间、新门禁卡与钥匙房对应、新掉落池无非法引用且不含 `buy_price` 低于 `sell_value` 套利的物品（弹药按整盒与单发口径分清，以现有规则为准）、12g 霰弹 TTK 公式与 `weapons.csv` 扩充后每把枪在合理距离都有可用弹药且 TTK 不崩坏（霰弹近距离秒、远距离衰減正常，狙击枪高单伤低射速合理）。纯 Python 标准库秒级完成。

### 7.2 C# WinForms 测试台软件（Agent 1 实现并编译自测）
- 位置：`C:\project\engine\greyline\tester\GreylineTester.cs`，用系统自带编译器编译为独立 exe：
  `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`
  - **注意是 C# 5 编译器**：不要用 C# 6+ 语法（不要用 `nameof`、字符串插值 `$""`、`?.`、`??` 可用、自动属性初始化可用否保守写全构造函数）。使用 `csc.exe -nologo -target:winexe -platform:x64 -out:"C:\project\engine\greyline\tester\GreylineTester.exe" -reference:System.dll,System.Core.dll,System.Drawing.dll,System.Windows.Forms.dll,System.Xml.dll "C:\project\engine\greyline\tester\GreylineTester.cs"`。
  - 中文界面字体统一用 `"Microsoft YaHei UI"`（微软雅黑），避免默认宋体点阵模糊或乱码；窗口初始尺寸约 `1280×820`，`StartPosition = CenterScreen`，支持缩放布局锚定（Anchor），所有中文标签和按钮不能重叠出框。
  - 运行 `test_bridge.py` 时用 `System.Diagnostics.Process` 调用上面的 Python 全路径 + `tools\test_bridge.py --suite ...`，`UseShellExecute = false`、`RedirectStandardOutput = true`、`RedirectStandardError = true`、`CreateNoWindow = true`、`StandardOutputEncoding = Encoding.UTF8`；用异步读取（`OutputDataReceived` 事件或后台线程读流再 `BeginInvoke` 更新 UI）保证**界面绝不假死**，并有「取消当前测试」按钮（对自己拉起的子进程 `Process.Kill()`——在 C# 软件里对自己启动的测试进程 Kill 是软件功能，不违反交互限制，但正常用户点按钮即可）。
- 五个左侧导航 Tab 页（中文）：
  1. **总览与游戏控制**：
     - 大按钮：`一键启动游戏`、`一键关闭游戏窗口`（通过 .bat 或直接启动与关闭 WM_CLOSE，别用 taskkill；给 C# 写个 `EnumWindows`/`GetWindowThreadProcessId`/`PostMessage WM_CLOSE` P/Invoke 干净关 `UnrealEditor.exe` 游戏窗口）、`备份当前存档`、`恢复最近备份`。
     - 状态卡：游戏进程是否在跑、防崩守护 `PatchBacktracer` 是否在跑、存档哈夫币/仓库件数/安全箱件数/生涯撤离率与击杀（直接读 `Saved/GreylineProfile.json` 用正则或轻量解析 JSON 显示，不引外部 DLL；也可以调用 Python 一行解析 JSON 返回键值更稳——用 Python 子进程 `python -c` 输出格式化 JSON 最稳，不引第三方库）。
     - 明确提示框（Label）：`玩的时候如果遇到 EpicGamesLauncher 的 Windows 防火墙提示，点一次「取消」即可永久不再弹。请勿直接双击 Binaries 里的 Greyline.exe。`
  2. **一键自动测试**：
     - 四个测试卡片/按钮：`① 数据表与经济平衡快检（约5秒，不开引擎）`、`② C++ 核心单元测试（约1分钟，自动跑完关闭）`、`③ 独立游戏窗口稳定性冒烟（约2分钟，跨60秒崩溃点）`、`④ 全流程搜打撤实战闭环（约5~10分钟，自动连引擎跑完）`，外加一个「一键全量回归（按顺序跑全部）」大按钮。
     - 下方实时滚动只读日志文本框（`TextBox Multiline` + 自动滚动到底，深色背景浅色字），上方进度条与当前状态标签；测试结束后显示大号绿/红结果横幅（`通过 X / Y 项，报告已生成`）和「打开本次报告文件夹」按钮（`Process.Start("explorer.exe", folderPath)`）。
  3. **改小机制（中文可视化改表）**：
     - 左侧 ListBox 列出中文表名 + 对应文件：
       - 武器数值与手感（`weapons.csv`）
       - 子弹穿透与伤害（`ammo.csv`）
       - 护甲与头盔（`armor.csv`）
       - 商品价格与重量（`items.csv`）
       - 战利品爆率池（`loot_tables.csv`）
       - 撤离规则（`extraction_points.csv`）
       - 干员技能冷却（`operators.csv`）
       - 枪械配件（`attachments.csv`）
       - 行动难度（`difficulties.csv`）
     - 中间 `DataGridView`（`Dock = Fill`，自动列宽，字体微软雅黑 10pt，开启行头选择），顶部配「新增一行」「删除选中行」按钮（仅当用户点击时操作，保存才落盘）。
     - 下方放一个可折叠或常驻小字说明框，显示**当前表关键列的中文解释对照**（例如 `weapons.csv`：`mag_size=弹匣容量、rpm=每分钟射速、ads_time_ms=开镜耗时毫秒、recoil_pitch=垂直后坐力、ads_zoom=开镜倍率`；`extraction_points.csv`：`channel_s=撤离读条秒数、window_s=窗口秒数、max_weight_kg=限重kg(0不限)、fee_in_raid=门票哈夫币、enabled=1开启0关闭` 等 9 张表都写好中文说明），让好省不需要英文基础也能照中文改数值。
     - 按钮：`重新加载（放弃未保存改动）`、`保存并自动校验`：
       - 保存前把该 CSV 备份到 `data/_backups/表名_时间戳.csv`。
       - 写回 CSV（用正确的 RFC4180 引号转义 `csv` 规则：字段含 `,` 或 `"` 时用双引号包裹并双写内部引号；UTF-8 编码；换行 `\r\n`），然后调用 `python tools/validate_data.py` 同步等待（最多 30 秒，用后台线程避免卡界面）。
       - 若校验返回码非 0：自动把备份文件复制还原回去，弹 `MessageBox` 显示具体报错行与原因（前几条错误拼成中文提示框），保证游戏数据永不被改坏。
       - 若校验通过：弹提示 `已保存并通过平衡校验！下次启动游戏自动生效（若游戏开着请先关掉重开）`。
  4. **测试报告与截图**：
     - 左侧 ListBox 列出 `reports/test_runs/` 下历次测试（按时间倒序，显示 `时间 套件 通过/失败`）和 `Saved/Logs/unit_test` 历史信息。
     - 右侧上方文本框显示该次 `summary.md` 内容，下方 `ListBox` 或按钮列出本次截图文件名 + 右侧/弹出大窗 `PictureBox`（`SizeMode = Zoom`）查看截图大图。
  5. **对比三角洲差距说明（内置速览页）**：
     - 放一个只读多行文本框，软件启动时读取 `C:\project\engine\greyline\docs\对比三角洲行动_现状与升级.md` 文件内容显示（主 Agent 会在交付前把这份对比文档写在该固定路径！如果文件暂不存在，显示内置默认摘要文本兜底，不能崩溃）。
- 入口与桌面快捷方式：
  - 根目录批处理 `C:\project\engine\greyline\灰区测试台.bat`：**纯 ASCII + CRLF**（`\r\n`），内容直接 `start "" "C:\project\engine\greyline\tester\GreylineTester.exe"` 并 `exit /b 0`（不要写 LF，也不要多行括号块！这是之前踩过的坑）。
  - 在桌面 `D:\sunhaoxing1\Desktop\灰区撤离测试台.lnk` 创建快捷方式（用 PowerShell `New-Object -ComObject WScript.Shell` 的 `.CreateShortcut()`，`TargetPath` 指向 `灰区测试台.bat`，`WorkingDirectory` 指向工程根目录），并把测试台 `.exe` 图标或 GameMode 图标设上（`.IconLocation = "C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe,0"`）。
- 第一阶段自测范围（不启动 UE！）：
  - 编译 `GreylineTester.exe` 成功（0 error）。
  - 跑 `python tools/validate_data.py` 确认通过；跑 `python tools/test_bridge.py --suite data` 确认返回码 0 且输出 `TEST_BRIDGE_JSON` 且 `passed=true`；跑 `python tools/test_bridge.py --dry-run --suite pie` 通过。
  - 启动 `GreylineTester.exe` 进程（普通 Windows GUI 程序不受 UE 60 秒驱动雷区影响），等待 3 秒，用 PowerShell/Python 检查窗口存在且标题正常、进程未退出；可以用 Python `ctypes` `PrintWindow` 或 `CopyFromScreen` 截一张测试台主窗口图存到 `reports/tester_selftest/`，然后用你的 `Read` 工具亲眼打开那张 PNG 看界面是否中文清晰无重叠！再用 `WM_CLOSE`（或关闭主窗口句柄 `CloseMainWindow()`）干净关掉测试台进程（`.exe` 关窗不会卡 UE 模态，直接 `CloseMainWindow()` 即可，必要时对自己 PID `CloseMainWindow` 后若 5 秒未退用 `ctypes TerminateProcess` 精确杀该 PID）。测试完确认没有残留 `GreylineTester.exe` 进程（0 个）。

---

## 8. 后续阶段说明（第一阶段后由主 Agent 执行，各 Agent 不用管）
- 主 Agent 收齐 5 方文件后统一执行 `python tools/run_build.py` 编译，按文件归属修复编译错误（优先自己改小错，复杂模块问题用 `send_message` 发给对应原 Agent，绝不新派第 6 个 Agent）。
- 编译通过后主 Agent 实机跑 `test_bridge.py --suite unit / pie / smoke`，逐张 Read 截图检查中文排版，再运行 `GreylineTester.exe` 真实点一次测试流程。
