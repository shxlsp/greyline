# -*- coding: utf-8 -*-
"""在已开编辑器（非 PIE）上补拍 3 张 APEX 风格画廊图，全程备份并还原存档。"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_bridge as tb
import qa_lib as q

SHOT_OUT = Path(r"C:\project\engine\greyline\reports\apex_style_shots")
SHOT_OUT.mkdir(parents=True, exist_ok=True)


def run_step(label, code):
    full = code.replace("{W}", tb.PREFETCH)
    for attempt in range(20):
        try:
            res = q.run_py(full)
            print(label, "->", str(res)[:600], flush=True)
            return res
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(8.0)
                continue
            raise
    raise RuntimeError(label + " busy timeout")


SNIP_A1 = """
{W}
await ensure_raid()
freeze_ai(True)
p.close_all_ui()
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_RED'])
except Exception as e:
    unreal.log_warning('attach fail ' + str(e))
tp(3500.0, -3000.0, 140.0, 45.0, -3.0)
pl = p.get_actor_location()
yaw = 45.0
rad = math.radians(yaw)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_actor_being_destroyed()]
slots = [(-140.0, 430.0, 24.0), (50.0, 570.0, 10.0), (250.0, 740.0, -8.0)]
for i, (s_off, d_off, turn) in enumerate(slots):
    if i < len(enemies):
        e = enemies[i]
        e.set_actor_location(unreal.Vector(pl.x + fx * d_off + rx * s_off, pl.y + fy * d_off + ry * s_off, pl.z + 3.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=yaw + 180.0 + turn, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.5)
p.close_all_ui()
['a1 ready']
"""

SNIP_A2 = """
{W}
freeze_ai(True)
p.close_all_ui()
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_HOLO', 'AT_MUZ_COMP'])
except Exception as e:
    pass
signs = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.TextRenderActor):
    if 'APEX_STYLE' in [str(t) for t in a.tags]:
        loc = a.get_actor_location()
        if abs(loc.x) < 14000 and abs(loc.y) < 14000:
            signs.append(a)
placed = False
info = None
if signs:
    s = signs[0]
    loc = s.get_actor_location()
    yw = float(s.get_actor_rotation().yaw)
    rad = math.radians(yw)
    fx, fy = math.cos(rad), math.sin(rad)
    cx = loc.x + fx * 1550.0
    cy = loc.y + fy * 1550.0
    tp(cx, cy, 155.0, yw + 180.0, 5.0)
    placed = True
    info = [loc.x, loc.y, loc.z, yw]
if not placed:
    tp(3500.0, -3000.0, 145.0, 210.0, 4.0)
await asyncio.sleep(1.5)
p.close_all_ui()
['a2 ready', placed, info]
"""

SNIP_A3_ON = """
{W}
freeze_ai(True)
p.close_all_ui()
cw = p.current_weapon
p.debug_set_ads_for_test(True)
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(2.0)
p.close_all_ui()
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(0.5)
['a3 ads on']
"""

SNIP_A3_OFF = """
{W}
p.debug_set_ads_for_test(False)
cw = p.current_weapon
if cw:
    cw.debug_set_ads_instant_for_test(False)
await asyncio.sleep(1.5)
['a3 ads off']
"""


def main():
    assert q.get_pie_world_ref() is None, "PIE still running"
    backup = tb.backup_profile()
    try:
        q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
        for _ in range(40):
            time.sleep(2.0)
            try:
                if q.get_pie_world_ref():
                    break
            except Exception:
                pass
        q.SHOT_DIR = SHOT_OUT
        run_step("A1 prep", SNIP_A1)
        q.shot("A1_operator_exoskeleton_close")
        run_step("A2 prep", SNIP_A2)
        q.shot("A2_harbor_holo_facade")
        run_step("A3 ads on", SNIP_A3_ON)
        q.shot("A3_holosight_ads_clean")
        run_step("A3 ads off", SNIP_A3_OFF)
    finally:
        try:
            q.stop_pie()
        except Exception as e:
            print("stop_pie err", e)
        tb.restore_profile(backup)


if __name__ == "__main__":
    main()
