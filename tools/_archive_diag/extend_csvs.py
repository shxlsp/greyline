#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扩充 weapons / ammo / items / loot_tables 并生成 operators.csv，全部保持既有 schema 与防套利规则。"""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def load(name):
    with (DATA / name).open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        rows = list(r)
    return rows[0], [row for row in rows[1:] if row and any(c.strip() for c in row)]


def save(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def upsert(header, rows, key_idx, new_rows):
    existing = {r[key_idx]: i for i, r in enumerate(rows)}
    for nr in new_rows:
        assert len(nr) == len(header), f"{nr} len != {len(header)}"
        if nr[key_idx] in existing:
            rows[existing[nr[key_idx]]] = nr
        else:
            rows.append(nr)
    return rows


h, rows = load("weapons.csv")
upsert(h, rows, 0, [
    ["W_M4A1", "5.56", "30", "800", "Semi|Auto", "225", "2.0", "0.30", "0.95", "0.32", "11.5", "900", "2.0", "2.6", "1.3", "75"],
    ["W_AK762", "7.62", "30", "650", "Semi|Auto", "260", "2.5", "0.42", "1.45", "0.62", "8.2", "715", "2.2", "2.9", "1.25", "65"],
    ["W_SR25", "7.62", "20", "240", "Semi", "280", "2.8", "0.12", "2.1", "0.5", "7.5", "820", "2.3", "3.1", "2.4", "110"],
    ["W_VECTOR", "9x19", "33", "1100", "Semi|Auto", "165", "2.1", "0.55", "0.95", "0.62", "10.5", "420", "1.9", "2.5", "1.15", "30"],
])
save("weapons.csv", h, rows)

h, rows = load("ammo.csv")
upsert(h, rows, 0, [
    ["A762_T1", "7.62", "1", "42", "1.3", "680"],
    ["A762_T2", "7.62", "2", "40", "1.35", "690"],
    ["A762_T3", "7.62", "3", "38", "1.4", "700"],
    ["A762_T4", "7.62", "4", "36", "1.45", "710"],
    ["A762_T5", "7.62", "5", "34", "1.5", "720"],
])
save("ammo.csv", h, rows)

h, rows = load("items.csv")
upsert(h, rows, 0, [
    ["I_M4A1", "M4A1战术步枪", "Weapon", "W_M4A1", "4", "2", "3.3", "88000", "39000", "0", "Rare", "1"],
    ["I_AK762", "AKM重型步枪", "Weapon", "W_AK762", "4", "2", "3.9", "76000", "34000", "0", "Rare", "1"],
    ["I_SR25", "SR-25射手步枪", "Weapon", "W_SR25", "5", "2", "4.4", "125000", "56000", "0", "Epic", "1"],
    ["I_VECTOR", "Vector冲锋枪", "Weapon", "W_VECTOR", "3", "2", "2.8", "65000", "29000", "0", "Rare", "1"],
    ["I_A762_T1", "7.62普通弹", "Ammo", "A762_T1", "1", "1", "0.015", "220", "99", "0", "Common", "60"],
    ["I_A762_T2", "7.62增强弹", "Ammo", "A762_T2", "1", "1", "0.015", "480", "216", "0", "Common", "60"],
    ["I_A762_T3", "7.62穿甲弹", "Ammo", "A762_T3", "1", "1", "0.015", "980", "441", "0", "Uncommon", "60"],
    ["I_A762_T4", "7.62重型穿甲弹", "Ammo", "A762_T4", "1", "1", "0.015", "1950", "877", "0", "Rare", "60"],
    ["I_A762_T5", "7.62特种穿甲弹", "Ammo", "A762_T5", "1", "1", "0.015", "3600", "1620", "0", "Epic", "60"],
])
save("items.csv", h, rows)

# 扩充武器箱掉落池（不重复 item_id）
h, rows = load("loot_tables.csv")
for r in rows:
    if r[0] == "LT_WEAPON_CASE":
        r[3] = "I_SMG9:3;I_P92:5;I_M4A1:3;I_AK762:3;I_VECTOR:3;I_SR25:1;I_A556_T3:16;I_A556_T4:6;I_A9_T3:14;I_A762_T3:14;L_LENS:4;L_TCI:2"
save("loot_tables.csv", h, rows)

# 干员表（desc 内不含英文逗号）
op_header = ["operator_id", "display_name", "skill1_name", "skill2_name", "skill1_cd", "skill2_cd", "speed_mult", "desc"]
op_rows = [
    ["OP_ASSAULT", "突击·烈锋", "动力突进", "烟雾弹", "18", "20", "1.06", "短时提升移速与换弹速度、投掷掩护烟幕"],
    ["OP_MEDIC", "医疗·青囊", "急救激素", "烟幕墙", "16", "22", "1.0", "快速恢复生命并止血、铺开大范围烟幕屏障"],
    ["OP_RECON", "侦察·鹰眼", "侦察脉冲", "震撼闪弹", "20", "20", "1.02", "扫描周围敌人并持续标记、震撼闪白敌人AI"],
]
save("operators.csv", op_header, op_rows)
print("CSV extend done")
