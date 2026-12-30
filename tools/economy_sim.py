#!/usr/bin/env python3
"""搜打撤经济蒙特卡洛压测（纯标准库，运行时间 <30s）。

设计目标：
1. 装备只在丢失/无法覆盖目标档位时才花钱重买（拥有库存标记）。
2. 正常玩家保留现金储备再买重甲/中装，不花光最后一块钱（避免人为制造破产）。
3. 每次进入局内消耗子弹与药品钱（消耗品 sink）。
4. 死亡丢包外全部装备 + 已买消耗品，安全箱保留最多 SECURE_MAX_VALUE 的已搜物资。
5. 破产救济：现金买不起借用装(loaner)时免费领基础枪甲，带入价值低。
6. 使用预计算的累积权重 + bisect_left 替代 random.choices 保证速度。
"""
from __future__ import annotations

import bisect
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"

RAIDS = 120
PLAYERS_PER_ARCHETYPE = 1000
START_CASH = 250_000
POVERTY_LINE = 20_000
SECURE_MAX_VALUE = 20_000

# 装备与消耗品全部按 items.csv 的 buy_price 自动计价，杜绝拍脑袋数值
LOADOUT_SPEC = {
    "heavy": {"gun": "I_AR556", "vest": "I_V_PLATE_4", "helm": "I_H_HEAVY_4", "ammo": "I_A556_T4", "rounds": 90,
              "meds": ["I_MED_IFAK", "I_MED_FIRSTAID"], "extract_bonus": 0.06, "bag_slots": 48, "max_loot_kg": 40},
    "mid": {"gun": "I_AR556", "vest": "I_V_CARRIER_3", "helm": "I_H_MIL_3", "ammo": "I_A556_T3", "rounds": 90,
            "meds": ["I_MED_FIRSTAID", "I_MED_BANDAGE"], "extract_bonus": 0.03, "bag_slots": 36, "max_loot_kg": 34},
    "budget": {"gun": "I_SMG9", "vest": "I_V_VEST_2", "helm": "I_H_SOFT_2", "ammo": "I_A9_T2", "rounds": 90,
               "meds": ["I_MED_FIRSTAID"], "extract_bonus": 0.0, "bag_slots": 24, "max_loot_kg": 25},
    "loaner": {"gun": "I_P92", "vest": "I_V_VEST_2", "helm": None, "ammo": "I_A9_T1", "rounds": 45,
               "meds": ["I_MED_BANDAGE"], "extract_bonus": -0.05, "bag_slots": 12, "max_loot_kg": 22},
}


def build_loadouts(items: dict[str, dict]) -> dict[str, dict]:
    out = {}
    for k, sp in LOADOUT_SPEC.items():
        gear_ids = [sp["gun"], sp["vest"]] + ([sp["helm"]] if sp["helm"] else [])
        cost = sum(float(items[i]["buy_price"]) for i in gear_ids)
        # items.csv 弹药 buy_price 为单发价（商店整盒按 buy_price*max_stack 扣款）。
        # 局内武器箱/尸体掉落的同口径弹药与弹匣余弹复用约回补 60%，这里只计 40% 净外购消耗。
        ammo_cost = round(float(items[sp["ammo"]]["buy_price"]) * sp["rounds"] * 0.40)
        med_cost = sum(float(items[m]["buy_price"]) for m in sp["meds"])
        row = dict(sp)
        row.update({"cost": cost, "ammo_cost": round(ammo_cost), "med_cost": round(med_cost)})
        out[k] = row
    # 借用装免费领、不可卖钱，其价值按同套商店价折算
    out["loaner"]["cost"] = 0
    return out
TIER_RANK = {"loaner": 0, "budget": 1, "mid": 2, "heavy": 3}
COVERS = {"heavy": ("heavy", "mid", "budget"), "mid": ("mid", "budget"), "budget": ("budget",)}

ARCHETYPES = [
    {"name": "谨慎稳健", "base_extract": 0.53, "containers": 10, "high_bias": 0.12, "prefer": "mid", "reserve": 130_000},
    {"name": "均衡正常", "base_extract": 0.42, "containers": 14, "high_bias": 0.20, "prefer": "mid", "reserve": 60_000},
    {"name": "贪婪莽夫", "base_extract": 0.30, "containers": 22, "high_bias": 0.38, "prefer": "heavy", "reserve": 0},
]


def load_csv(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class Pool:
    def __init__(self, row: dict, items: dict[str, dict]):
        self.table_id = row["table_id"]
        self.mn = int(row["min_rolls"])
        self.mx = int(row["max_rolls"])
        self.total_w = 0.0
        self.cum_w: list[float] = []
        self.refs: list[dict] = []
        for tok in row["item_pool"].split(";"):
            iid, w = tok.split(":")
            if iid not in items:
                raise KeyError(f"{self.table_id} 引用了不存在的物品 {iid}")
            self.total_w += float(w)
            self.cum_w.append(self.total_w)
            self.refs.append({"id": iid, "sell": float(items[iid]["sell_value"]),
                              "w": float(items[iid]["weight_kg"]), "grid": int(items[iid]["grid_w"]) * int(items[iid]["grid_h"])})


def draw_pool(p: Pool, rng: random.Random) -> list[dict]:
    randint = rng.randint
    random_f = rng.random
    bisect_l = bisect.bisect_left
    out = []
    cw = p.cum_w
    tot = p.total_w
    for _ in range(randint(p.mn, p.mx)):
        idx = bisect_l(cw, random_f() * tot)
        if idx >= len(p.refs):
            idx = len(p.refs) - 1
        out.append((p.refs[idx]["sell"], p.refs[idx]["w"], p.refs[idx]["grid"]))
    return out


def pack_loot(items: list[tuple[float, float, int]], max_kg: float, loose_cap: int) -> tuple[float, float, float]:
    """按价值密度排序贪心装箱；安全箱(2x2)按最高密度先塞并受 SECURE_MAX_VALUE 上限。"""
    secure_cap = SECURE_MAX_VALUE
    items = sorted(items, key=lambda r: r[0] / max(r[1], 1e-4), reverse=True)
    secure_val = 0.0
    secure_area = 0
    loose_val = 0.0
    loose_used = 0
    loose_kg = 0.0
    for sell, w, grid in items:
        if secure_area + grid <= 4 and secure_val + sell <= secure_cap:
            secure_area += grid
            secure_val += sell
            continue
        if loose_used + grid <= loose_cap and loose_kg + w <= max_kg:
            loose_used += grid
            loose_kg += w
            loose_val += sell
    return secure_val, loose_val, loose_kg


def choose_desired(cash: float, owned_tier: str | None, prefer: str, reserve: int, loadouts: dict) -> str:
    pref_cost = loadouts[prefer]["cost"]
    if cash >= pref_cost + reserve:
        return prefer
    for alt in ("mid", "budget"):
        if TIER_RANK[alt] <= TIER_RANK[prefer] and cash >= loadouts[alt]["cost"] + reserve * 0.5:
            return alt
    return "loaner"


def simulate_profile(cfg: dict, seed: int) -> dict:
    rng = random.Random(seed)
    items = {r["item_id"]: r for r in load_csv("items.csv")}
    loadouts = build_loadouts(items)
    ld_start_costs = {k: (v["cost"] + v["ammo_cost"] + v["med_cost"]) for k, v in loadouts.items()}
    lt_rows = load_csv("loot_tables.csv")
    pools = [Pool(r, items) for r in lt_rows]
    # 二期新增保险箱/钥匙房/空投/纯大红/首领池属于高风险或定向活动奖励，不混入普通民用容器基准池
    high_ids = {"LT_SAFE", "LT_FILECAB", "LT_WEAPON_CASE", "LT_KEYROOM_CRATE", "LT_SECRET_CRATE"}
    normal_ids = {"LT_TOOLBOX", "LT_MEDBOX", "LT_SHELF"}
    high_pools = [p for p in pools if p.table_id in high_ids]
    norm_pools = [p for p in pools if p.table_id in normal_ids]

    final_cash_list = []
    final_net_list = []
    extract_flags = []
    poverty_players = 0
    loaner_raids_total = 0
    sink_consumables_total = 0.0

    for _ in range(PLAYERS_PER_ARCHETYPE):
        cash = float(START_CASH)
        owned_tier: str | None = None
        ever_poor = False
        for raid_i in range(1, RAIDS + 1):
            desired = choose_desired(cash, owned_tier, cfg["prefer"], cfg["reserve"], loadouts)
            ld = loadouts[desired]
            rebuy = ld["cost"] if (desired != "loaner" and owned_tier not in COVERS[desired]) else 0.0
            # 买不起重买费+消耗品则逐档降级
            for _attempt in range(3):
                if cash >= rebuy + ld["ammo_cost"] + ld["med_cost"] or desired == "budget":
                    break
                next_d = "mid" if desired == "heavy" else ("budget" if desired == "mid" else "loaner")
                if desired == "budget":
                    desired = "loaner"
                else:
                    desired = next_d
                ld = loadouts[desired]
                rebuy = ld["cost"] if (desired != "loaner" and owned_tier not in COVERS[desired]) else 0.0
            if desired != "loaner" and cash < rebuy + ld["ammo_cost"] + ld["med_cost"]:
                desired = "loaner"
                ld = loadouts["loaner"]
                rebuy = 0.0

            cash -= rebuy + ld["ammo_cost"] + ld["med_cost"]
            sink_consumables_total += ld["ammo_cost"] + ld["med_cost"]
            if desired == "loaner":
                loaner_raids_total += 1

            # 模拟局内搜索：先从普通池抽底，再按 high_bias 替换为高价值池
            bag: list[tuple[float, float, int]] = []
            for _c in range(cfg["containers"]):
                chosen_pool = high_pools[int(rng.random() * len(high_pools))] if rng.random() < cfg["high_bias"] else norm_pools[int(rng.random() * len(norm_pools))]
                bag.extend(draw_pool(chosen_pool, rng))
            # 放入假池结构复用 pack_loot
            ext_p = cfg["base_extract"] + ld["extract_bonus"]
            # 搜得越久越贪，暴露时间越长：容器数修正撤离率
            ext_p -= max(0, cfg["containers"] - 12) * 0.008
            extracted = rng.random() < ext_p
            partial = 0.8 if rng.random() < 0.5 else 0.5
            entries_used = bag if extracted else bag[:max(1, int(len(bag) * partial))]
            secure_val, loose_val, _kg = pack_loot(entries_used, ld["max_loot_kg"], ld["bag_slots"])

            # 撤离时装备留存 + 背包与安全箱物资全部落袋；死亡时只保留安全箱，背包物资全丢
            if extracted:
                owned_tier = desired if desired != "loaner" else None
                cash += secure_val + loose_val
            else:
                owned_tier = None
                cash += secure_val
            if cash < POVERTY_LINE:
                ever_poor = True

        # 结算净资产：现金 + 身上拥有装备的重买成本价值（保守按重买价折算）
        stash_gear_val = loadouts[owned_tier]["cost"] if owned_tier and owned_tier != "loaner" else 0.0
        final_cash_list.append(round(cash))
        final_net_list.append(round(cash + stash_gear_val))
        extract_flags.append(extracted)
        if ever_poor:
            poverty_players += 1

    final_cash_list.sort()
    final_net_list.sort()

    def pct(arr: list[float], q: float) -> float:
        return arr[min(len(arr) - 1, max(0, int(q * (len(arr) - 1))))]

    loaner_share = loaner_raids_total / (PLAYERS_PER_ARCHETYPE * RAIDS)
    return {
        "起始现金": START_CASH,
        "人均末局撤离": round(sum(extract_flags) / len(extract_flags), 4),
        "最终现金 P10 / 中位数 / P90": [pct(final_cash_list, 0.1), pct(final_cash_list, 0.5), pct(final_cash_list, 0.9)],
        "最终净资产 P10 / 中位数 / P90": [pct(final_net_list, 0.1), pct(final_net_list, 0.5), pct(final_net_list, 0.9)],
        "曾陷入现金贫困(<2万)玩家占比": round(poverty_players / PLAYERS_PER_ARCHETYPE, 4),
        "借用装局数占比": round(loaner_share, 4),
        "人均货币回收Sink总额(子弹药品)": round(sink_consumables_total / PLAYERS_PER_ARCHETYPE, 0),
    }


def main() -> int:
    REPORTS.mkdir(exist_ok=True)
    # 静态防套利与破产救济前置检查（按整盒购买口径 buy_price*max_stack 对比回收 sell_value*max_stack）
    all_items = load_csv("items.csv")
    for r in all_items:
        bp, sv = int(float(r["buy_price"])), int(float(r["sell_value"]))
        ms = int(float(r["max_stack"]))
        if bp > 0 and sv * ms >= bp * ms:
            print(f"ECONOMY ARBITRAGE ERROR: {r['item_id']} 买价 {bp} 小于等于回收价 {sv} (stack={ms})")
            return 1
    loaner_refs = [LOADOUT_SPEC["loaner"]["gun"], LOADOUT_SPEC["loaner"]["vest"], LOADOUT_SPEC["loaner"]["ammo"]] + LOADOUT_SPEC["loaner"]["meds"]
    item_ids = {r["item_id"] for r in all_items}
    if any(x not in item_ids for x in loaner_refs):
        print("LOANER RELIEF ERROR: 借用救济装引用了不存在的物品")
        return 1

    out = {cfg["name"]: simulate_profile(cfg, seed=20261225 + i * 101) for i, cfg in enumerate(ARCHETYPES)}
    (REPORTS / "economy_sim_baseline.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    cautious = out["谨慎稳健"]
    balanced = out["均衡正常"]
    greedy = out["贪婪莽夫"]
    issues: list[str] = []

    if cautious["最终现金 P10 / 中位数 / P90"][1] <= START_CASH:
        issues.append(f"谨慎流中位数现金 {cautious['最终现金 P10 / 中位数 / P90'][1]} 未高于起始现金")
    if cautious["曾陷入现金贫困(<2万)玩家占比"] > 0.15:
        issues.append(f"谨慎流仍有 {cautious['曾陷入现金贫困(<2万)玩家占比']:.1%} 玩家破产(<2万)，生存惩罚或保底太苛刻")
    if greedy["最终净资产 P10 / 中位数 / P90"][1] >= START_CASH:
        issues.append(f"贪婪莽夫流中位数净资产 {greedy['最终净资产 P10 / 中位数 / P90'][1]} 未低于起始 {START_CASH}（送死无惩罚）")
    if greedy["最终净资产 P10 / 中位数 / P90"][1] >= balanced["最终净资产 P10 / 中位数 / P90"][1]:
        issues.append("贪婪流净资产中位数不应高于均衡流")

    print(json.dumps(out, ensure_ascii=False, indent=2))
    if issues:
        print("\nECONOMY SIMULATION NEEDS TUNING:")
        for m in issues:
            print(" -", m)
        return 1
    print("\nECONOMY SIMULATION PASSED (谨慎正收益、谨慎低破产、莽夫负收益、莽夫<均衡)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
