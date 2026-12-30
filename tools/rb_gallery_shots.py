# -*- coding: utf-8 -*-
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_bridge as tb
import qa_lib as q

SHOT_OUT = Path(r"C:\project\engine\greyline\reports\apex_round_b_shots")
SHOT_OUT.mkdir(parents=True, exist_ok=True)


def rs(label, code):
    full = code.replace("{W}", tb.PREFETCH)
    for _ in range(20):
        try:
            res = q.run_py(full)
            print(label, "->", str(res)[:300], flush=True)
            return res
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(5.0)
                continue
            raise
    raise RuntimeError(label + " busy")


VANTAGE = """
import math
pts = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
    lbl = str(a.get_actor_label())
    if 'Container' in lbl or 'Cont' in lbl:
        loc = a.get_actor_location()
        if abs(loc.x) < 14000 and abs(loc.y) < 14000 and loc.z < 600:
            pts.append((loc.x, loc.y))
cx = sorted(p[0] for p in pts)[len(pts)//2]
cy = sorted(p[1] for p in pts)[len(pts)//2]
cam_x, cam_y = cx - 2100.0, cy - 3200.0
yw = math.degrees(math.atan2(cy - cam_y, cx - cam_x)) - 16.0
"""

COMMON = """
{W}
await ensure_raid()
freeze_ai(True)
unreal.SystemLibrary.execute_console_command(w, "r.MotionBlurQuality 0", None)
p.close_all_ui()
"""


def main():
    q.SHOT_DIR = SHOT_OUT
    backup = tb.backup_profile()
    try:
        if not q.get_pie_world_ref():
            q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
            for _ in range(30):
                time.sleep(2.0)
                try:
                    if q.get_pie_world_ref():
                        break
                except Exception:
                    pass
        rs("B1_WIDE", COMMON + VANTAGE + """
cw = p.current_weapon
try: cw.apply_attachments(['AT_OPT_RED', 'AT_MUZ_COMP'])
except Exception: pass
tp(cam_x, cam_y, 150.0, yw, 2.0)
await asyncio.sleep(1.5)
p.close_all_ui()
['ok']
""")
        q.shot("B1_harbor_street_red_dot")

        rs("B2_HCOG", COMMON + VANTAGE + """
cw = p.current_weapon
try: cw.apply_attachments(['AT_OPT_HOLO', 'AT_MUZ_SUPP'])
except Exception: pass
tp(cam_x, cam_y, 150.0, yw + 8.0, -1.0)
pl = p.get_actor_location()
rad = math.radians(yw + 8.0)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_actor_being_destroyed()]
for i, (s_off, d_off) in enumerate([(-150.0, 820.0), (210.0, 1150.0)]):
    if i < len(enemies):
        e = enemies[i]
        e.set_actor_location(unreal.Vector(pl.x + fx*d_off + rx*s_off, pl.y + fy*d_off + ry*s_off, pl.z + 2.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=yw + 188.0, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.5)
p.close_all_ui()
['ok']
""")
        q.shot("B2_hcog_hipfire_supp")

        rs("B3_SCOPE_HIP", COMMON + """
cw = p.current_weapon
try: cw.apply_attachments(['AT_OPT_4X', 'AT_MUZ_SUPP'])
except Exception: pass
tp(3500.0, -3000.0, 140.0, 130.0, -1.0)
await asyncio.sleep(1.5)
p.close_all_ui()
['ok']
""")
        q.shot("B3_4x_scope_slim_hipfire")

        for attempt in range(4):
            r4 = rs("B4_ADS_try%d" % attempt, COMMON + VANTAGE + """
cw = p.current_weapon
try: cw.apply_attachments(['AT_OPT_4X'])
except Exception: pass
tp(cam_x, cam_y, 150.0, yw, -0.8)
await asyncio.sleep(1.2)
p.close_all_ui()
p.debug_set_ads_for_test(True)
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(1.2)
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(0.25)
hidden_cnt = 0
scope_cnt = 0
for comp in cw.get_components_by_class(unreal.StaticMeshComponent):
    if 'ScopeHideOnADS' in [str(t) for t in comp.component_tags]:
        scope_cnt += 1
        if not comp.is_visible(): hidden_cnt += 1
[scope_cnt, hidden_cnt]
""")
            if isinstance(r4, list) and len(r4) == 2 and r4[0] == 4 and r4[1] == 4:
                q.shot("B4_ads_4x_clean")
                break

        rs("B5_OFF", """
{W}
p.debug_set_ads_for_test(False)
cw = p.current_weapon
if cw: cw.debug_set_ads_instant_for_test(False)
await asyncio.sleep(1.0)
['ok']
""")
        rs("B5_SQUAD", COMMON + """
import math
cw = p.current_weapon
try: cw.apply_attachments(['AT_OPT_HOLO'])
except Exception: pass
tp(3500.0, -3000.0, 140.0, 45.0, -2.0)
pl = p.get_actor_location()
yaw = 45.0
rad = math.radians(yaw)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_actor_being_destroyed()]
slots = [(-55.0, 340.0, 8.0), (-200.0, 460.0, -18.0), (140.0, 480.0, 20.0)]
for i, (s_off, d_off, turn) in enumerate(slots):
    if i < len(enemies):
        e = enemies[i]
        e.set_actor_location(unreal.Vector(pl.x + fx*d_off + rx*s_off, pl.y + fy*d_off + ry*s_off, pl.z + 4.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=yaw + 180.0 + turn, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.5)
p.close_all_ui()
['ok']
""")
        q.shot("B5_operator_tactical_close")
    finally:
        try:
            q.stop_pie()
        except Exception as e:
            print("stop err", e)
        tb.restore_profile(backup)
        print("GALLERY_DONE", flush=True)


if __name__ == "__main__":
    main()
