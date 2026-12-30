import math
# -*- coding: utf-8 -*-
"""Round B 修正后验收截图：干员近景、街景广角、全息腰射、4倍真开镜、Esc深黑切角菜单。全程备份还原存档。"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_bridge as tb
import qa_lib as q

SHOT_OUT = Path(r"C:\project\engine\greyline\reports\rb_verify")
SHOT_OUT.mkdir(parents=True, exist_ok=True)


def run_step(label, code):
    full = code.replace("{W}", tb.PREFETCH)
    for _ in range(20):
        try:
            res = q.run_py(full)
            print(label, "->", str(res)[:500], flush=True)
            return res
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(6.0)
                continue
            raise
    raise RuntimeError(label + " busy timeout")


PREP_COMMON = """
{W}
await ensure_raid()
freeze_ai(True)
p.close_all_ui()
for cmd in ["r.MotionBlurQuality 0", "r.BloomQuality 4"]:
    unreal.SystemLibrary.execute_console_command(w, cmd, None)
"""

SNIP_V1_CLOSE = PREP_COMMON + """
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_RED', 'AT_MUZ_COMP'])
except Exception:
    pass
tp(3500.0, -3000.0, 140.0, 45.0, -2.0)
pl = p.get_actor_location()
import math
yaw = 45.0
rad = math.radians(yaw)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_actor_being_destroyed()]
slots = [(-40.0, 300.0, 6.0), (-170.0, 400.0, -20.0), (125.0, 430.0, 22.0)]
for i, (s_off, d_off, turn) in enumerate(slots):
    if i < len(enemies):
        e = enemies[i]
        e.set_actor_location(unreal.Vector(pl.x + fx * d_off + rx * s_off, pl.y + fy * d_off + ry * s_off, pl.z + 4.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=yaw + 180.0 + turn, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.5)
p.close_all_ui()
['v1 ok']
"""

SNIP_WIDE = PREP_COMMON + """
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_RED', 'AT_MUZ_COMP'])
except Exception:
    pass
pts = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
    lbl = str(a.get_actor_label())
    if 'Container' in lbl or 'Cont' in lbl:
        loc = a.get_actor_location()
        if abs(loc.x) < 14000 and abs(loc.y) < 14000 and loc.z < 600:
            pts.append((loc.x, loc.y))
if pts:
    cx = sorted(p[0] for p in pts)[len(pts)//2]
    cy = sorted(p[1] for p in pts)[len(pts)//2]
    cam_x, cam_y = cx - 2100.0, cy - 3200.0
    yw = math.degrees(math.atan2(cy - cam_y, cx - cam_x)) - 16.0
    tp(cam_x, cam_y, 150.0, yw, 3.5)
else:
    tp(3500.0, -3000.0, 145.0, 120.0, 4.0)
await asyncio.sleep(1.5)
p.close_all_ui()
['wide ok']
"""

SNIP_V3_HCOG = PREP_COMMON + """
p.debug_set_ads_for_test(False)
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_HOLO', 'AT_MUZ_SUPP'])
except Exception as e:
    pass
pts = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
    lbl = str(a.get_actor_label())
    if 'Container' in lbl or 'Cont' in lbl:
        loc = a.get_actor_location()
        if abs(loc.x) < 14000 and abs(loc.y) < 14000 and loc.z < 600:
            pts.append((loc.x, loc.y))
if pts:
    cx = sorted(p[0] for p in pts)[len(pts)//2]
    cy = sorted(p[1] for p in pts)[len(pts)//2]
    cam_x, cam_y = cx - 2100.0, cy - 3200.0
    yw = math.degrees(math.atan2(cy - cam_y, cx - cam_x)) - 16.0
    tp(cam_x, cam_y, 150.0, yw, -0.5)
else:
    tp(3500.0, -3000.0, 145.0, 120.0, -0.5)
pl = p.get_actor_location()
rad = math.radians(p.get_actor_rotation().yaw)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_actor_being_destroyed()]
slots = [(-110.0, 820.0, 10.0), (160.0, 1150.0, -15.0)]
for i, (s_off, d_off, turn) in enumerate(slots):
    if i < len(enemies):
        e = enemies[i]
        e.set_actor_location(unreal.Vector(pl.x + fx * d_off + rx * s_off, pl.y + fy * d_off + ry * s_off, pl.z + 2.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=float(p.get_actor_rotation().yaw) + 180.0 + turn, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.2)
p.close_all_ui()
['v3 ok']
"""

SNIP_V4_ADS = PREP_COMMON + """
p.debug_set_ads_for_test(False)
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_4X'])
except Exception as e:
    pass
pts = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
    lbl = str(a.get_actor_label())
    if 'Container' in lbl or 'Cont' in lbl:
        loc = a.get_actor_location()
        if abs(loc.x) < 14000 and abs(loc.y) < 14000 and loc.z < 600:
            pts.append((loc.x, loc.y))
if pts:
    cx = sorted(p[0] for p in pts)[len(pts)//2]
    cy = sorted(p[1] for p in pts)[len(pts)//2]
    cam_x, cam_y = cx - 2100.0, cy - 3200.0
    yw = math.degrees(math.atan2(cy - cam_y, cx - cam_x)) - 16.0
    tp(cam_x, cam_y, 150.0, yw, -0.5)
else:
    tp(3500.0, -3000.0, 145.0, 120.0, -0.5)
pl = p.get_actor_location()
rad = math.radians(p.get_actor_rotation().yaw)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_actor_being_destroyed()]
slots = [(-110.0, 2400.0, 10.0), (160.0, 3200.0, -15.0)]
for i, (s_off, d_off, turn) in enumerate(slots):
    if i < len(enemies):
        e = enemies[i]
        e.set_actor_location(unreal.Vector(pl.x + fx * d_off + rx * s_off, pl.y + fy * d_off + ry * s_off, pl.z + 2.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=float(p.get_actor_rotation().yaw) + 180.0 + turn, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.2)
await asyncio.sleep(0.6)
p.close_all_ui()
p.debug_set_ads_for_test(True)
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(1.8)
hidden_cnt = 0
scope_cnt = 0
for comp in cw.get_components_by_class(unreal.StaticMeshComponent):
    if 'ScopeHideOnADS' in [str(t) for t in comp.component_tags]:
        scope_cnt += 1
        if not comp.is_visible():
            hidden_cnt += 1
['ads state', scope_cnt, hidden_cnt]
"""

SNIP_ADS_OFF = """
{W}
p.debug_set_ads_for_test(False)
cw = p.current_weapon
if cw:
    cw.debug_set_ads_instant_for_test(False)
p.close_all_ui()
await asyncio.sleep(1.2)
['ads off']
"""

SNIP_ESC = """
{W}
await ensure_raid()
p.close_all_ui()
await asyncio.sleep(0.3)
p.toggle_pause_ui()
await asyncio.sleep(0.8)
['esc ok']
"""


def main():
    backup = tb.backup_profile()
    try:
        ok, reason = tb._try_connect_mcp()
        if not ok:
            raise RuntimeError("Editor MCP not available: " + str(reason))
        q.SHOT_DIR = SHOT_OUT
        ref = q.get_pie_world_ref()
        if not ref:
            q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}})
            for _ in range(30):
                time.sleep(2.0)
                try:
                    ref = q.get_pie_world_ref()
                    if ref:
                        break
                except Exception:
                    pass
        run_step("V1_CLOSE", SNIP_V1_CLOSE)
        q.shot("V1_operator_close")
        run_step("V2_WIDE", SNIP_WIDE)
        q.shot("V2_street_wide")
        run_step("V3_HCOG", SNIP_V3_HCOG)
        q.shot("V3_hipfire_hcog")
        run_step("V4_ADS", SNIP_V4_ADS)
        q.shot("V4_ads_4x_scope")
        run_step("ADS_OFF", SNIP_ADS_OFF)
        run_step("ESC", SNIP_ESC)
        q.shot("V5_esc_menu")
    finally:
        try:
            run_step("CLOSE_UI", "{W}\np.close_all_ui()\n['closed']\n")
            q.stop_pie()
        except Exception as e:
            print("stop err", e)
        tb.restore_profile(backup)
        print("profile restored", flush=True)


if __name__ == "__main__":
    main()
