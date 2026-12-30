#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Greyline CSV 数据校验与弹甲/霰弹 TTK 仿真（纯标准库，秒级离线完成）。"""
from __future__ import annotations

import csv
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"
RAID_DURATION_S = 900

HP_MAX = 100.0
ZONE_MULT = {"Head": 2.2, "Torso": 1.0, "Limb": 0.65}
BLUNT_FACTOR = 0.08
PEN_SAME_TIER_CHANCE = 0.6
DUR_LOSS_PEN = 0.3
DUR_LOSS_BLUNT = 0.04
MIN_DAMAGE_MULT = 0.65
FALLOFF_SPAN_M = 150.0
SHOTGUN_PELLETS = 8
SHOTGUN_PELLET_DAMAGE_MULT = 0.16

ID_RE = re.compile(r"^[A-Za-z0-9_]+$")
VALID_SLOTS = ("Optic", "Muzzle", "Grip", "Mag", "Stock")
VALID_CATEGORIES = ("AR", "SMG", "SR", "SG", "HG")
errors: list[str] = []
notes: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def load_csv(name: str) -> list[dict[str, str]]:
    p = DATA_DIR / name
    if not p.exists():
        err(f"缺少文件: {p}")
        return []
    try:
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                err(f"{name} 缺少表头")
                return []
            rows = []
            for i, raw in enumerate(reader, start=2):
                if raw.get(None):
                    err(f"{name} 第{i}行字段数超过表头（可能存在未转义逗号）")
                clean = {(k or "").strip(): (v or "").strip() for k, v in raw.items() if k is not None}
                clean["_line"] = str(i)
                rows.append(clean)
            if not rows:
                err(f"{name} 为空")
            return rows
    except Exception as exc:
        err(f"{name} 读取失败: {exc}")
        return []


def idx(rows: list[dict[str, str]], key: str, label: str) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for r in rows:
        k = r.get(key, "")
        if not k or not ID_RE.match(k):
            err(f"{label} 第{r.get('_line')}行 {key}={k!r} 不是合法英文ID")
            continue
        if k in out:
            err(f"{label} {key}={k} 重复")
        out[k] = r
    return out


def fnum(r: dict, field: str, label: str) -> float:
    try:
        return float(r[field])
    except Exception:
        err(f"{label}({r.get('_line','?')}行) 字段 {field}={r.get(field)!r} 不是数字")
        return float("nan")


def inum(r: dict, field: str, label: str) -> int:
    v = fnum(r, field, label)
    if not math.isnan(v) and v != int(v):
        err(f"{label} 字段 {field} 必须是整数，实际 {v}")
    return int(v) if not math.isnan(v) else -1


def falloff_mult(dist_m: float, optimal_range_m: float) -> float:
    if dist_m <= optimal_range_m:
        return 1.0
    t = min(1.0, (dist_m - optimal_range_m) / FALLOFF_SPAN_M)
    return 1.0 - (1.0 - MIN_DAMAGE_MULT) * t


def combat_ttk(rpm: float, optimal_m: float, ammo: dict, armor: dict | None, zone: str,
               dist_m: float | None = None, trials: int = 1200, seed: int = 7) -> tuple[float, float]:
    rng = random.Random(seed)
    pen_tier = int(float(ammo["pen_tier"]))
    base_dmg = float(ammo["base_damage"])
    ad_mult = float(ammo["armor_damage_mult"])
    dt = 60.0 / rpm
    fm = falloff_mult(optimal_m if dist_m is None else dist_m, optimal_m)
    covered = False
    armor_tier = 0
    armor_dur0 = 0.0
    if armor is not None:
        zones = [z for z in armor["cover_zones"].split("|") if z]
        covered = zone in zones
        armor_tier = int(armor["armor_tier"])
        armor_dur0 = float(armor["durability"])

    total_shots = 0.0
    total_ttk = 0.0
    for _ in range(trials):
        hp = HP_MAX
        dur = armor_dur0 if covered else 0.0
        shots = 0
        while hp > 1e-6 and shots < 1000:
            shots += 1
            pen = False
            if not covered or dur <= 0.0:
                pen = True
            elif pen_tier > armor_tier:
                pen = True
            elif pen_tier == armor_tier:
                pen = rng.random() < PEN_SAME_TIER_CHANCE
            z = base_dmg * ZONE_MULT[zone] * fm
            if pen:
                hp -= z
                dur -= base_dmg * ad_mult * DUR_LOSS_PEN
            else:
                hp -= z * BLUNT_FACTOR
                dur -= base_dmg * ad_mult * DUR_LOSS_BLUNT
            if dur < 0.0:
                dur = 0.0
        total_shots += shots
        total_ttk += (shots - 1) * dt
    return total_shots / trials, total_ttk / trials


def shotgun_ttk(rpm: float, optimal_m: float, ammo: dict, armor: dict | None,
                dist_m: float | None = None, trials: int = 800, seed: int = 19) -> tuple[float, float]:
    """12g：每次击发 8 颗独立弹丸，单颗伤害 = base_damage*0.16，单发只耗 1 颗弹壳。

    护甲耐久损耗同样按单颗弹丸等效肉伤结算（与 Weapon 构造 PelletAmmo 后走统一公式一致），
    每颗弹丸依次结算穿透，一旦本颗击穿打空耐久后续弹丸即可继续穿透；目标死亡立即跳过剩余弹丸。
    """
    rng = random.Random(seed)
    pen_tier = int(float(ammo["pen_tier"]))
    shell_dmg = float(ammo["base_damage"])
    pellet_dmg = shell_dmg * SHOTGUN_PELLET_DAMAGE_MULT
    ad_mult = float(ammo["armor_damage_mult"])
    dt = 60.0 / rpm
    fm = falloff_mult(optimal_m if dist_m is None else dist_m, optimal_m)
    covered = False
    armor_tier = 0
    armor_dur0 = 0.0
    if armor is not None:
        covered = "Torso" in [z for z in armor["cover_zones"].split("|") if z]
        armor_tier = int(armor["armor_tier"])
        armor_dur0 = float(armor["durability"])

    total_shells = 0.0
    total_ttk = 0.0
    for _ in range(trials):
        hp = HP_MAX
        dur = armor_dur0 if covered else 0.0
        shells = 0
        while hp > 1e-6 and shells < 300:
            shells += 1
            for _p in range(SHOTGUN_PELLETS):
                if hp <= 1e-6:
                    break
                pen = True
                if covered and dur > 0.0:
                    if pen_tier > armor_tier:
                        pen = True
                    elif pen_tier == armor_tier:
                        pen = rng.random() < PEN_SAME_TIER_CHANCE
                    else:
                        pen = False
                z = pellet_dmg * fm
                if pen:
                    hp -= z
                    dur -= pellet_dmg * ad_mult * DUR_LOSS_PEN
                else:
                    hp -= z * BLUNT_FACTOR
                    dur -= pellet_dmg * ad_mult * DUR_LOSS_BLUNT
                if dur < 0.0:
                    dur = 0.0
        total_shells += shells
        total_ttk += (shells - 1) * dt
    return total_shells / trials, total_ttk / trials


def main() -> int:
    weapons = load_csv("weapons.csv")
    ammos = load_csv("ammo.csv")
    armors = load_csv("armor.csv")
    items = load_csv("items.csv")
    loot_tables = load_csv("loot_tables.csv")
    extracts = load_csv("extraction_points.csv")
    operators = load_csv("operators.csv")
    attachments = load_csv("attachments.csv")
    difficulties = load_csv("difficulties.csv")

    # 表头精确契约检查
    expected_headers = {
        "attachments.csv": "attach_id,display_name,slot,compatible_calibers,price,sell_value,mag_size_add,reload_mult,recoil_pitch_mult,recoil_yaw_mult,ads_time_mult,ads_spread_mult,hip_spread_mult,zoom_mult,silenced,weight_kg,desc".split(","),
        "difficulties.csv": "diff_id,display_name,entry_fee,ai_hp_mult,ai_dmg_mult,ai_acc_mult,loot_luck_mult,extra_squad_count,desc".split(","),
    }
    for fname, exp in expected_headers.items():
        with (DATA_DIR / fname).open("r", encoding="utf-8-sig", newline="") as f:
            got = next(csv.reader(f), [])
        if got != exp:
            err(f"{fname} 表头不匹配契约: {got}")

    w_idx = idx(weapons, "weapon_id", "weapons")
    a_idx = idx(ammos, "ammo_id", "ammo")
    ar_idx = idx(armors, "armor_id", "armor")
    it_idx = idx(items, "item_id", "items")
    lt_idx = idx(loot_tables, "table_id", "loot_tables")
    ex_idx = idx(extracts, "extract_id", "extraction_points")
    op_idx = idx(operators, "operator_id", "operators")
    at_idx = idx(attachments, "attach_id", "attachments")
    df_idx = idx(difficulties, "diff_id", "difficulties")

    # 武器校验（18~22 把，保留原 7 把核心 ID）
    if not (18 <= len(w_idx) <= 22):
        err(f"武器数量必须在 18~22 之间，实际 {len(w_idx)}")
    for req_w in ("W_AR556", "W_SMG9", "W_AK762", "W_M4A1", "W_SR25", "W_VECTOR", "W_P92"):
        if req_w not in w_idx:
            err(f"缺少硬编码要求保留的武器 ID: {req_w}")

    weapon_calibers: set[str] = set()
    rpm_by_cat = {"AR": (250, 1200), "SMG": (300, 1300), "HG": (150, 1500), "SR": (50, 450), "SG": (55, 400)}
    mag_by_cat = {"AR": (10, 100), "SMG": (10, 100), "HG": (5, 40), "SR": (4, 40), "SG": (4, 30)}
    for wid, w in w_idx.items():
        cat = w.get("category", "")
        if cat not in VALID_CATEGORIES:
            err(f"{wid} category={cat!r} 非法（须 AR/SMG/SR/SG/HG）")
            cat = "AR"
        slots = [s for s in w.get("attachment_slots", "").split("|") if s]
        if not slots or any(s not in VALID_SLOTS for s in slots) or len(set(slots)) != len(slots):
            err(f"{wid} attachment_slots 非法: {w.get('attachment_slots')!r}")

        mag = inum(w, "mag_size", wid)
        rpm = fnum(w, "rpm", wid)
        rt = fnum(w, "reload_tactical_s", wid)
        re_ = fnum(w, "reload_empty_s", wid)
        opt = fnum(w, "optimal_range_m", wid)
        modes = [m for m in w["fire_modes"].split("|") if m]
        mag_lo, mag_hi = mag_by_cat[cat]
        rpm_lo, rpm_hi = rpm_by_cat[cat]
        if not (mag_lo <= mag <= mag_hi) or not (rpm_lo <= rpm <= rpm_hi):
            err(f"{wid} 弹匣或射速超出 {cat} 合理区间: mag={mag}, rpm={rpm}")
        if not (0.3 < rt < re_ < 10.0):
            err(f"{wid} 换弹时长必须满足 0.3 < 战术换弹 < 空仓换弹 < 10")
        if not modes or any(m not in ("Semi", "Auto") for m in modes):
            err(f"{wid} fire_modes 非法")
        if not (1.0 <= fnum(w, "ads_zoom", wid) <= 12.0) or fnum(w, "ads_spread_deg", wid) >= fnum(w, "hip_spread_deg", wid):
            err(f"{wid} ADS 倍率或开镜散布不合理")
        if opt < 10:
            err(f"{wid} optimal_range_m 太小")
        for rf in ("recoil_pitch", "recoil_yaw", "recoil_recovery_deg_s", "muzzle_velocity_mps"):
            if fnum(w, rf, wid) <= 0:
                err(f"{wid} {rf} 必须为正")
        weapon_calibers.add(w["caliber"])

    # 弹药校验（每发有 items 映射、max_stack>=30、display_name 以口径开头）
    ammo_calibers = {a["caliber"] for a in ammos}
    ammo_by_cal: dict[str, list[dict]] = {}
    for aid, a in a_idx.items():
        pen = inum(a, "pen_tier", aid)
        dmg = fnum(a, "base_damage", aid)
        adm = fnum(a, "armor_damage_mult", aid)
        if not (1 <= pen <= 6) or dmg <= 0 or adm <= 0 or fnum(a, "velocity_mps", aid) <= 0:
            err(f"{aid} 穿透/肉伤/甲损/初速参数非法")
        if a["caliber"] == "12g" and not (85.0 <= dmg <= 155.0):
            err(f"{aid} 12g 弹 base_damage 应在 85~155 名义区间，实际 {dmg}")
        ammo_by_cal.setdefault(a["caliber"], []).append(a)

        matching_items = [it for it in items if it["kind"] == "Ammo" and it["ref_id"] == aid]
        if len(matching_items) != 1:
            err(f"{aid} 在 items.csv 中必须恰好有 1 行 kind=Ammo ref_id={aid}，实际 {len(matching_items)}")
        else:
            ait = matching_items[0]
            if inum(ait, "max_stack", aid) < 30:
                err(f"{aid} 对应弹药物品 max_stack 必须 >=30，实际 {ait['max_stack']}")
            if not ait["display_name"].startswith(a["caliber"]):
                err(f"{aid} 弹药物品名须以口径 {a['caliber']} 开头，实际 {ait['display_name']!r}")

    missing_cal = weapon_calibers - ammo_calibers
    if missing_cal:
        err(f"以下武器口径没有对应弹药: {missing_cal}")
    for cal, arr in ammo_by_cal.items():
        tiers = sorted(inum(x, "pen_tier", "ammo") for x in arr)
        if len(tiers) < 3 or len(set(tiers)) != len(tiers):
            err(f"口径 {cal} 穿透等级配置不足或重复: {tiers}")

    # 护甲 T1~T6 胸甲头盔齐全
    vest_tiers = {inum(a, "armor_tier", a["armor_id"]) for a in armors if a["slot"] == "Vest"}
    helm_tiers = {inum(a, "armor_tier", a["armor_id"]) for a in armors if a["slot"] == "Helmet"}
    for label, tiers in (("Vest", vest_tiers), ("Helmet", helm_tiers)):
        if not set(range(1, 7)).issubset(tiers):
            err(f"{label} 护甲未覆盖 T1~T6，当前等级集合 {sorted(tiers)}")
    for arid, ar in ar_idx.items():
        if ar["slot"] not in ("Helmet", "Vest"):
            err(f"{arid} slot 非法")
        if not (1 <= inum(ar, "armor_tier", arid) <= 6) or fnum(ar, "durability", arid) <= 0:
            err(f"{arid} 等级或耐久非法")
        sm = fnum(ar, "move_speed_mult", arid)
        if not (0.7 < sm <= 1.0):
            err(f"{arid} move_speed_mult 超出 (0.7, 1.0]")
        zones = ar["cover_zones"].split("|")
        if not zones or any(z not in ZONE_MULT for z in zones):
            err(f"{arid} cover_zones 非法: {zones}")

    # 物品统一表校验（价格、稀有度、Keycard、针剂、Red 大红）
    ref_sets = {"Weapon": set(w_idx), "Ammo": set(a_idx), "Armor": set(ar_idx)}
    valid_rarities = ("Common", "Uncommon", "Rare", "Epic", "Red")
    item_ids_by_ref: dict[str, str] = {}
    if len(items) < 140:
        err(f"items.csv 丰富度不足 140 行，当前 {len(items)} 行")

    for iid, it in it_idx.items():
        kind = it["kind"]
        if kind not in ("Weapon", "Ammo", "Armor", "Med", "Loot", "Keycard"):
            err(f"{iid} kind={kind} 非法")
            continue
        gw, gh = inum(it, "grid_w", iid), inum(it, "grid_h", iid)
        ms = inum(it, "max_stack", iid)
        mu = inum(it, "max_uses", iid) if "max_uses" in it else 0
        bp, sv = fnum(it, "buy_price", iid), fnum(it, "sell_value", iid)
        wt = fnum(it, "weight_kg", iid)
        heal = fnum(it, "heal_amount", iid)
        if not (1 <= gw <= 8 and 1 <= gh <= 8) or wt <= 0 or ms < 1:
            err(f"{iid} 尺寸/重量/堆叠上限非法")
        if mu < 0 or (mu > 0 and kind != "Keycard"):
            err(f"{iid} max_uses={mu} 非法（仅门禁卡类可 >0）")
        if it["rarity"] not in valid_rarities:
            err(f"{iid} rarity={it['rarity']} 非法")

        if kind in ref_sets:
            if it["ref_id"] not in ref_sets[kind]:
                err(f"{iid} ref_id={it['ref_id']} 在 {kind} 表中不存在")
            elif it["ref_id"] in item_ids_by_ref:
                err(f"{kind} ref_id={it['ref_id']} 被多个物品重复引用")
            else:
                item_ids_by_ref[it["ref_id"]] = iid
            if kind in ("Weapon", "Armor") and ms != 1:
                err(f"{iid} 武器/护甲必须不可堆叠 max_stack=1")
        elif kind == "Keycard":
            if it["ref_id"] not in ("KR_ADMIN", "KR_SUB", "KR_QUAY"):
                err(f"{iid} 门禁卡 ref_id 必须对应房间 KR_ADMIN/KR_SUB/KR_QUAY，实际 {it['ref_id']}")
            if mu <= 0 or ms != 1:
                err(f"{iid} 门禁卡必须 max_uses>0 且 max_stack=1")
        elif kind == "Med":
            if it["ref_id"] not in ("none", "PAIN", "SURGERY", "STIM_SPEED", "STIM_ADREN", "ARMOR_PLATE"):
                err(f"{iid} Med ref_id={it['ref_id']} 非法")
        else:
            if it["ref_id"] != "none":
                err(f"{iid} {kind} 类型 ref_id 必须为 none")

        if bp < 0 or sv <= 0 or (bp > 0 and sv >= bp):
            err(f"{iid} 价格必须满足 0 < sell_value < buy_price（不可套利的纯战利品 buy_price=0）")
        if bp == 0 and kind != "Loot":
            err(f"{iid} 只有纯战利品 Loot 才允许 buy_price=0")
        if kind == "Loot" and bp != 0:
            err(f"{iid} 战利品 Loot 不应在商店售卖 (buy_price 应为 0)")
        if kind in ("Weapon", "Ammo", "Armor", "Med", "Keycard") and bp <= 0:
            err(f"{iid} {kind} 类型必须可在商店购买 buy_price>0")
        if kind == "Med":
            if it["ref_id"].startswith("STIM_") or it["ref_id"] == "ARMOR_PLATE":
                if heal != 0:
                    err(f"{iid} 针剂 STIM_* 或护甲插板 ARMOR_PLATE 的 heal_amount 必须为 0")
            elif heal <= 0:
                err(f"{iid} 非针剂 Med 的 heal_amount 必须 >0")
        elif heal != 0:
            err(f"{iid} 非 Med 类型 heal_amount 必须为 0")

    for ref_id in set(w_idx) | set(ar_idx):
        if ref_id not in item_ids_by_ref:
            err(f"武器/护甲 {ref_id} 缺少 items.csv 中的物品映射")

    # 固定医疗针剂、护甲插板与门禁卡精确字段
    for mid in ("I_MED_BANDAGE", "I_MED_FIRSTAID", "I_MED_IFAK", "I_MED_ADV",
                "I_MED_PAIN", "I_MED_SURGERY", "I_STIM_SPEED", "I_STIM_ADREN", "I_ARMOR_PLATE"):
        if mid not in it_idx:
            err(f"缺少固定医疗物品 {mid}")
    kc_expect = {
        "KC_ADMIN": ("KR_ADMIN", 180000, 70000, 5, "Rare"),
        "KC_SUB": ("KR_SUB", 120000, 48000, 5, "Epic"),
        "KC_QUAY": ("KR_QUAY", 380000, 150000, 8, "Red"),
    }
    for kid, (ref, bp, sv, mu, rar) in kc_expect.items():
        it = it_idx.get(kid)
        if not it:
            err(f"缺少门禁卡 {kid}")
            continue
        if (it["ref_id"], int(float(it["buy_price"])), int(float(it["sell_value"])), inum(it, "max_uses", kid), it["rarity"]) != (ref, bp, sv, mu, rar):
            err(f"{kid} 门禁卡字段与契约不一致: {it}")
        if it["grid_w"] != "1" or it["grid_h"] != "2":
            err(f"{kid} 尺寸须为 1x2")
    lc = it_idx.get("L_CORE")
    if not lc or (lc["kind"], lc["grid_w"], lc["grid_h"], lc["rarity"], lc["buy_price"], lc["max_stack"]) != ("Loot", "3", "3", "Red", "0", "1") or int(float(lc["sell_value"])) != 880000:
        err("L_CORE 曼德尔加密核心字段不符合契约（3x3、Red、sell=880000、buy=0）")

    red_loots = [it for it in items if it["rarity"] == "Red" and it["kind"] == "Loot"]
    if len(red_loots) < 10:
        err(f"Red 大红收藏品不足 10 种，当前 {len(red_loots)}")
    for it in red_loots:
        sv = fnum(it, "sell_value", it["item_id"])
        if not (250000 <= sv <= 1500000):
            err(f"Red 大红 {it['item_id']} 估值应在 25万~150万 区间，实际 {sv}")

    # 掉落表校验（保留旧 6 + 新增 6，LT_RED_ONLY 纯 Red）
    req_lts = {"LT_WEAPON_CASE", "LT_TOOLBOX", "LT_MEDBOX", "LT_FILECAB", "LT_SAFE", "LT_SHELF",
               "LT_VAULT", "LT_KEYROOM_CRATE", "LT_AIRDROP", "LT_RED_ONLY", "LT_BOSS", "LT_SECRET_CRATE"}
    if not req_lts.issubset(set(lt_idx)):
        err(f"掉落表缺少必需表 ID: {sorted(req_lts - set(lt_idx))}")

    loot_ev: dict[str, float] = {}
    for tid, t in lt_idx.items():
        mn, mx = inum(t, "min_rolls", tid), inum(t, "max_rolls", tid)
        if not (1 <= mn <= mx <= 20):
            err(f"{tid} 抽取次数范围非法")
            continue
        pool: list[tuple[str, float]] = []
        seen: set[str] = set()
        for part in t["item_pool"].split(";"):
            part = part.strip()
            if not part:
                continue
            if ":" not in part:
                err(f"{tid} 掉落池片段格式错误: {part}")
                continue
            iid, ws = part.split(":", 1)
            iid = iid.strip()
            try:
                wt = float(ws)
            except ValueError:
                err(f"{tid} 权重不是数字: {ws}")
                continue
            if iid not in it_idx:
                err(f"{tid} 引用了不存在的物品 {iid}")
            if iid in seen:
                err(f"{tid} 掉落池中物品重复 {iid}")
            seen.add(iid)
            if wt <= 0:
                err(f"{tid} 权重必须为正: {iid}:{wt}")
            pool.append((iid, wt))
        if not pool:
            err(f"{tid} 掉落池为空")
            continue
        if tid == "LT_RED_ONLY":
            if mn != 1 or mx != 1 or any(iid in it_idx and it_idx[iid]["rarity"] != "Red" for iid, _ in pool):
                err("LT_RED_ONLY 必须为 1 roll 且池内全部为 rarity=Red 物品")
        for kc_req in ("KC_ADMIN", "KC_SUB"):
            if tid == "LT_FILECAB" and kc_req not in seen:
                err("LT_FILECAB 池必须按契约包含 KC_ADMIN 与 KC_SUB")

        total_w = sum(w for _, w in pool)
        avg_ev = sum(it_idx[iid] and (w / total_w) * fnum(it_idx[iid], "sell_value", iid) for iid, w in pool if iid in it_idx) if total_w > 0 else 0
        mean_rolls = (mn + mx) / 2
        loot_ev[tid] = avg_ev * mean_rolls
        notes.append(f"掉落表 {tid}: 抽取 {mn}~{mx} 次，单件池期望回收约 {avg_ev:,.0f}，整箱期望约 {loot_ev[tid]:,.0f}")

    # 撤离点校验（含付费与丢包启用）
    enabled_kinds: set[str] = set()
    valid_ex_kinds = {"Regular", "Switch", "Weight", "DropBackpack", "Paid"}
    for eid, e in ex_idx.items():
        kind = e["kind"]
        ch = fnum(e, "channel_s", eid)
        win = fnum(e, "window_s", eid)
        mw = fnum(e, "max_weight_kg", eid)
        fee = fnum(e, "fee_in_raid", eid)
        en = e["enabled"]
        if kind not in valid_ex_kinds or ch <= 0 or ch >= RAID_DURATION_S or en not in ("0", "1"):
            err(f"{eid} 撤离参数非法")
            continue
        if kind == "Switch" and en == "1" and not (60 <= win < RAID_DURATION_S and e["announce_to_all"] == "1"):
            err(f"{eid} 拉闸撤离点必须开启全图播报且 60<=window_s<局时")
        if kind == "Weight" and en == "1" and mw <= 0:
            err(f"{eid} 负重撤离点 max_weight_kg 必须 >0")
        if kind == "Paid" and en == "1" and fee <= 0:
            err(f"{eid} 付费撤离点 fee_in_raid 必须 >0")
        if en == "1":
            enabled_kinds.add(kind)
    if len(enabled_kinds) < 3:
        err(f"开启中的撤离点类型不足 3 种: {enabled_kinds}")
    for exid in ("E_PAID", "E_DROP"):
        if exid not in ex_idx or ex_idx[exid]["enabled"] != "1":
            err(f"{exid} 必须存在且 enabled=1")

    # 干员 6 名与难度 3 行固定配置
    for oid in ("OP_ASSAULT", "OP_MEDIC", "OP_RECON", "OP_ENGINEER", "OP_SUPPORT", "OP_SHADOW"):
        if oid not in op_idx:
            err(f"缺少干员 {oid}")
    for oid, o in op_idx.items():
        if fnum(o, "skill1_cd", oid) <= 0 or fnum(o, "skill2_cd", oid) <= 0:
            err(f"{oid} 技能冷却必须 >0")
        if not (0.85 <= fnum(o, "speed_mult", oid) <= 1.2):
            err(f"{oid} speed_mult 超出合理区间")
    for did, fee, hp_m, dmg_m, loot_m, sq in (
        ("D_NORMAL", 0, 1.0, 1.0, 1.0, 0),
        ("D_SECRET", 50000, 1.25, 1.2, 1.5, 2),
        ("D_ABYSS", 120000, 1.5, 1.45, 2.2, 4),
    ):
        d = df_idx.get(did)
        if not d:
            err(f"缺少难度 {did}")
            continue
        if int(fnum(d, "entry_fee", did)) != fee or abs(fnum(d, "ai_hp_mult", did) - hp_m) > 1e-4 or abs(fnum(d, "loot_luck_mult", did) - loot_m) > 1e-4 or inum(d, "extra_squad_count", did) != sq:
            err(f"{did} 难度字段与契约固定值不一致: {d}")

    # 配件校验（>=25、槽位/口径兼容、数值区间、不与武器无交集）
    if len(at_idx) < 25:
        err(f"配件数量不足 25，当前 {len(at_idx)}")
    slot_counts = {s: 0 for s in VALID_SLOTS}
    for aid, a in at_idx.items():
        slot = a["slot"]
        if slot not in VALID_SLOTS:
            err(f"{aid} 配件 slot={slot} 非法")
        else:
            slot_counts[slot] += 1
        cal_str = a["compatible_calibers"]
        cals = [] if cal_str == "All" else [c for c in cal_str.split("|") if c]
        if cal_str != "All":
            if not cals or any(c not in ammo_calibers for c in cals):
                err(f"{aid} compatible_calibers 引用了不存在口径: {cal_str}")
        bp, sv = fnum(a, "price", aid), fnum(a, "sell_value", aid)
        if not (0 < sv < bp):
            err(f"{aid} 配件价格必须 0 < sell_value < price（防换件退款套利）")
        inum(a, "mag_size_add", aid)
        if not (0 <= int(float(a["mag_size_add"])) <= 60):
            err(f"{aid} mag_size_add 应在 0~60，实际 {a['mag_size_add']}")
        for mf in ("reload_mult", "recoil_pitch_mult", "recoil_yaw_mult", "ads_time_mult",
                   "ads_spread_mult", "hip_spread_mult"):
            val = fnum(a, mf, aid)
            if not (0.4 <= val <= 1.8):
                err(f"{aid} {mf}={val} 超出合理倍率区间 [0.4, 1.8]")
        if not (0.8 <= fnum(a, "zoom_mult", aid) <= 4.5):
            err(f"{aid} zoom_mult 应在 [0.8, 4.5]，实际 {a['zoom_mult']}")
        if a["slot"] == "Optic" and fnum(a, "zoom_mult", aid) <= 0:
            err(f"{aid} Optic zoom_mult 必须 >0")
        if a["silenced"] not in ("0", "1"):
            err(f"{aid} silenced 只能是 0 或 1")
        if fnum(a, "weight_kg", aid) <= 0:
            err(f"{aid} weight_kg 必须 >0")

        # 至少存在一把可安装武器
        installable = False
        for w in weapons:
            wslots = w["attachment_slots"].split("|")
            if slot not in wslots:
                continue
            if cal_str == "All" or w["caliber"] in cals:
                installable = True
                break
        if not installable:
            err(f"{aid} 没有任何一把武器的槽位与口径允许安装该配件")
    for s, cnt in slot_counts.items():
        if cnt < 3:
            err(f"配件槽位 {s} 配件数过少（{cnt} 件）")
        notes.append(f"配件槽位 {s}: 共 {cnt} 件可选配件")
    notes.append(f"规模统计：武器 {len(w_idx)}、弹药 {len(a_idx)}、护甲 {len(ar_idx)}、物品 {len(items)}、Red 大红 {len(red_loots)}、配件 {len(at_idx)}、干员 {len(op_idx)}、掉落表 {len(lt_idx)}、撤离点 {len(ex_idx)}")

    # 5.56 TTK 矩阵（保留原有断言）
    ar556 = w_idx["W_AR556"]
    rpm = float(ar556["rpm"])
    opt = float(ar556["optimal_range_m"])
    ammo_list = [a_idx[k] for k in ("A556_T1", "A556_T2", "A556_T3", "A556_T4", "A556_T5")]
    armor_list = [("无甲", None), ("2级甲", ar_idx["V_VEST_2"]), ("3级甲", ar_idx["V_CARRIER_3"]),
                  ("4级甲", ar_idx["V_PLATE_4"]), ("5级甲", ar_idx["V_HEAVY_5"])]
    lines = [
        "# 灰线二期弹甲 TTK 仿真矩阵",
        "",
        "## 1. 5.56 步枪（W_AR556，最优射程内胸口命中）TTK 仿真矩阵",
        "",
        f"- 每格为：平均击杀发数 / 平均理论 TTK（秒，间隔 60/{int(rpm):.0f}={60/rpm:.4f}s），模拟 1200 次",
        f"- 规则：高穿打低甲必穿；同穿甲 60% 概率穿透；未穿透钝伤 {BLUNT_FACTOR} 且甲损低。",
        "",
        "| 弹药 \\ 目标护甲 | " + " | ".join(name for name, _ in armor_list) + " |",
        "|---|" + "---|" * len(armor_list),
    ]
    matrix: dict[tuple[str, str], tuple[float, float]] = {}
    for a in ammo_list:
        cells = []
        for aname, ar in armor_list:
            sh, ttk = combat_ttk(rpm, opt, a, ar, "Torso")
            matrix[(a["ammo_id"], aname)] = (sh, ttk)
            cells.append(f"{sh:.1f}发 / {ttk:.2f}s")
        lines.append(f"| {a['ammo_id']} (穿{a['pen_tier']}) | " + " | ".join(cells) + " |")

    t1_t5_sh, t1_t5_tt = matrix[("A556_T1", "5级甲")]
    limb_sh, limb_tt = combat_ttk(rpm, opt, ammo_list[0], ar_idx["V_HEAVY_5"], "Limb")
    lines.append("")
    lines.append(f"- 特殊对照：T1 低级弹打 5 级重甲，打四肢无甲区为 {limb_sh:.1f} 发 / {limb_tt:.2f}s。")

    unarmed_sh, unarmed_tt = matrix[("A556_T3", "无甲")]
    same_sh, same_tt = matrix[("A556_T3", "3级甲")]
    if not (0.15 <= unarmed_tt <= 0.35):
        err(f"T3 弹打裸身胸口 TTK={unarmed_tt:.3f}s 超出预期区间 [0.15, 0.35]")
    if not (0.25 <= same_tt <= 0.85):
        err(f"T3 弹打 3 级甲胸口 TTK={same_tt:.3f}s 超出预期区间 [0.25, 0.85]")
    if t1_t5_tt < 2.5:
        err(f"T1 低级弹打 5 级重甲胸口 TTK={t1_t5_tt:.3f}s 过低，重甲未能防住烂弹")
    if limb_tt > 1.2:
        err(f"T1 低级弹打四肢 TTK={limb_tt:.3f}s 过长，无甲肢体反制窗口不明显")

    # 全部非霰弹武器在 pen3 同级弹下裸身胸口 TTK 合理性
    lines += ["", "## 2. 各武器基准弹药（穿透 T3）裸身胸口 TTK", "",
              "| 武器 | 类别 | 基准弹药 | 平均发数 | 裸身 TTK(s) |", "|---|---|---|---|---|"]
    ttk_bounds = {"AR": (0.05, 0.75), "SMG": (0.04, 0.65), "HG": (0.0, 1.1), "SR": (0.0, 1.8)}
    for wid, w in w_idx.items():
        cat = w["category"]
        if cat == "SG":
            continue
        cands = [a for a in ammo_by_cal[w["caliber"]] if int(a["pen_tier"]) == 3]
        if not cands:
            continue
        sh, tt = combat_ttk(float(w["rpm"]), float(w["optimal_range_m"]), cands[0], None, "Torso")
        lo, hi = ttk_bounds[cat]
        if not (lo <= tt <= hi):
            err(f"{wid} ({cat}) 裸身 TTK={tt:.3f}s 超出 {cat} 合理区间 [{lo},{hi}]")
        lines.append(f"| {wid} | {cat} | {cands[0]['ammo_id']} | {sh:.1f} | {tt:.3f} |")

    # 12g 霰弹专项：8 弹丸 × 0.16 伤害、单发 1 弹壳、近秒裸甲、远距衰减、对高甲刮痧
    w870 = w_idx["W_M870"]
    lines += ["", "## 3. 12g 霰弹模型（8 弹丸 × 0.16 倍单壳肉伤，单发耗 1 壳）", "",
              "| 场景 | 平均耗壳数 | 平均 TTK(s) |", "|---|---|---|"]
    for label, aid, ar_obj, dist in (
        ("近距 T3 鹿弹/独头打裸甲 (0m)", "A12G_T3", None, 0.0),
        ("中距 T3 打 3 级甲 (25m)", "A12G_T3", ar_idx["V_CARRIER_3"], 25.0),
        ("远距 T3 打裸甲 (超过最佳射程160m)", "A12G_T3", None, float(w870["optimal_range_m"]) + 165.0),
        ("近距 T1 低级壳打 5 级重甲 (0m)", "A12G_T1", ar_idx["V_HEAVY_5"], 0.0),
    ):
        sh, tt = shotgun_ttk(float(w870["rpm"]), float(w870["optimal_range_m"]), a_idx[aid], ar_obj, dist)
        lines.append(f"| {label} | {sh:.2f} | {tt:.3f} |")
        if "裸甲 (0m)" in label and aid == "A12G_T3" and tt > 0.05:
            err(f"12g T3 贴脸全中未能一枪秒裸甲: TTK={tt:.3f}")
        if "远距 T3" in label and sh < 1.5:
            err(f"12g 远距衰减后仍一枪秒裸甲（单壳耗数 {sh:.2f}），衰减不明显")
        if "T1 低级壳打 5 级重甲" in label and tt < 2.5:
            err(f"12g T1 低级弹打 5 级重甲刮痧不足（TTK={tt:.3f}s）")

    # ---- V1.2 新增 5 张 CSV 唯一真源校验 ----
    vr_path = DATA_DIR / "visual_registry.csv"
    if vr_path.exists():
        vr_rows = load_csv("visual_registry.csv")
        vr_keys = set()
        valid_socket_profiles = {"PROF_WEAPON_AR", "PROF_WEAPON_SMG", "PROF_WEAPON_SG", "PROF_WEAPON_SR", "PROF_WEAPON_HG", "PROF_HUMANOID", "PROF_PROP", "PROF_RELIC"}
        for vr in vr_rows:
            k = vr.get("asset_key", "")
            if not k or k in vr_keys:
                err(f"visual_registry.csv asset_key 为空或重复: {k!r}")
            vr_keys.add(k)
            if not vr.get("mesh_path", "").startswith("/Game/"):
                err(f"visual_registry.csv {k} mesh_path 须以 /Game/ 开头: {vr.get('mesh_path')!r}")
            if vr.get("socket_profile", "") not in valid_socket_profiles:
                err(f"visual_registry.csv {k} socket_profile 非法: {vr.get('socket_profile')!r}")
        for wid in w_idx:
            if wid not in vr_keys:
                err(f"visual_registry.csv 缺少武器条目: {wid}")
        for it in red_loots:
            if it["item_id"] not in vr_keys:
                err(f"visual_registry.csv 缺少大红模型条目: {it['item_id']}")
        notes.append(f" - visual_registry.csv: {len(vr_rows)} 条外观映射通过")
    else:
        err("缺少 data/visual_registry.csv")

    ct_path = DATA_DIR / "contracts.csv"
    if ct_path.exists():
        ct_rows = load_csv("contracts.csv")
        if len(ct_rows) != 20:
            err(f"contracts.csv 应包含 5 章 × 4 = 20 个主线合约，实际 {len(ct_rows)}")
        for ct in ct_rows:
            rid = ct.get("reward_item_id", "")
            if rid and rid not in it_idx:
                err(f"contracts.csv {ct.get('contract_id')} 奖励物品 {rid} 不存在于 items.csv")
        notes.append(f" - contracts.csv: {len(ct_rows)} 个主线合约通过")
    else:
        err("缺少 data/contracts.csv")

    rl_path = DATA_DIR / "red_codex_lore.csv"
    if rl_path.exists():
        rl_rows = load_csv("red_codex_lore.csv")
        red_ids = {it["item_id"] for it in red_loots}
        lore_ids = {r["item_id"] for r in rl_rows}
        if lore_ids != red_ids or len(rl_rows) != 14:
            err(f"red_codex_lore.csv 必须精确覆盖 14 个 kind=Loot&&Red 物品，缺失={sorted(red_ids-lore_ids)} 多余={sorted(lore_ids-red_ids)}")
        notes.append(f" - red_codex_lore.csv: {len(rl_rows)} 件硬表面大红档案精确匹配")
    else:
        err("缺少 data/red_codex_lore.csv")

    vl_path = DATA_DIR / "operator_voicelines.csv"
    if vl_path.exists():
        vl_rows = load_csv("operator_voicelines.csv")
        if len(vl_rows) < 18:
            err(f"operator_voicelines.csv 条目不足 18，实际 {len(vl_rows)}")
        notes.append(f" - operator_voicelines.csv: {len(vl_rows)} 条战术电台字幕通过")
    else:
        err("缺少 data/operator_voicelines.csv")

    bt_path = DATA_DIR / "barter_trades.csv"
    if bt_path.exists():
        bt_rows = load_csv("barter_trades.csv")
        if not (8 <= len(bt_rows) <= 12):
            err(f"barter_trades.csv 兑换数量应在 8~12 之间，实际 {len(bt_rows)}")
        for bt in bt_rows:
            bid = bt["barter_id"]
            oid = bt["output_item_id"]
            oqty = max(1, inum(bt, "output_qty", bid))
            if oid not in it_idx:
                err(f"barter {bid} 目标物品 {oid} 不存在")
                continue
            out_it = it_idx[oid]
            out_sell = fnum(out_it, "sell_value", oid) * oqty
            out_buy = fnum(out_it, "buy_price", oid) * oqty
            in_sell_sum = 0.0
            for part in bt["inputs"].split(";"):
                if ":" not in part:
                    err(f"barter {bid} inputs 格式非法: {part!r}")
                    continue
                iid, qtys = part.split(":", 1)
                iid = iid.strip()
                qty = int(qtys.strip())
                if iid not in it_idx or qty <= 0:
                    err(f"barter {bid} 输入物品非法: {iid}:{qty}")
                    continue
                in_sell_sum += fnum(it_idx[iid], "sell_value", iid) * qty
            if in_sell_sum <= out_sell:
                err(f"barter {bid} 存在套利漏洞！投入回收价 {in_sell_sum:.0f} <= 产出回收价 {out_sell:.0f}")
            if out_buy > 0 and in_sell_sum > 1.15 * out_buy:
                err(f"barter {bid} 兑换亏损过高！投入回收价 {in_sell_sum:.0f} > 1.15×产出买价 {1.15*out_buy:.0f}")
        notes.append(f" - barter_trades.csv: {len(bt_rows)} 组以物易物防套利通过")
    else:
        err("缺少 data/barter_trades.csv")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "ttk_matrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines))
    print("\n".join(notes))
    if errors:
        print("\n=== 校验失败，共 %d 个问题 ===" % len(errors), file=sys.stderr)
        for e in errors:
            print(" - " + e, file=sys.stderr)
        return 1
    print("\nALL DATA VALIDATION PASSED (表格引用、防套利价格、掉落池、门禁卡、配件兼容、撤离条件、弹甲与12g霰弹 TTK 平衡全部通过)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
