# -*- coding: utf-8 -*-
"""主视觉加拍：在 12 用例回归之外，补拍小队外骨骼、港湾广角、倍镜 ADS 三张图，并还原存档。"""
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
    for attempt in range(15):
        try:
            res = q.run_py(full)
            print(label, "->", str(res)[:600], flush=True)
            return res
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(6.0)
                continue
            raise
    raise RuntimeError(label + " busy timeout")


SNIP_SQUAD = """
{W}
await ensure_raid()
freeze_ai(True)
p.close_all_ui()
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_2X', 'AT_MUZ_SUPP'])
except Exception as e:
    unreal.log_warning('attach fail ' + str(e))
tp(3500.0, -3000.0, 140.0, 45.0, -2.0)
pl = p.get_actor_location()
yaw = 45.0
import math
rad = math.radians(yaw)
fx, fy = math.cos(rad), math.sin(rad)
rx, ry = -math.sin(rad), math.cos(rad)
enemies = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    if not a.is_actor_being_destroyed():
        enemies.append(a)
slots = [(-260.0, 470.0), (170.0, 610.0), (10.0, 840.0)]
for i, (s_off, d_off) in enumerate(slots):
    if i < len(enemies):
        e = enemies[i]
        lx = pl.x + fx * d_off + rx * s_off
        ly = pl.y + fy * d_off + ry * s_off
        e.set_actor_location(unreal.Vector(lx, ly, pl.z + 5.0), False, True)
        e.set_actor_rotation(unreal.Rotator(pitch=0.0, yaw=yaw + 180.0, roll=0.0), False)
        e.set_actor_tick_enabled(False)
await asyncio.sleep(1.5)
p.close_all_ui()
['squad ready', len(enemies)]
"""

SNIP_WIDE = """
{W}
freeze_ai(True)
p.close_all_ui()
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_RED', 'AT_MUZ_COMP'])
except Exception as e:
    pass
# 斜向集装箱走廊视角：集装箱与门吊在侧后方、冷蓝立面和青光灯柱延伸纵深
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
['wide ready']
"""

SNIP_ADS_ON = """
{W}
freeze_ai(True)
p.close_all_ui()
cw = p.current_weapon
try:
    cw.apply_attachments(['AT_OPT_4X'])
except Exception as e:
    pass
tp(3500.0, -3000.0, 140.0, 25.0, -1.0)
await asyncio.sleep(1.0)
p.debug_set_ads_for_test(True)
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(2.5)
p.close_all_ui()
cw.debug_set_ads_instant_for_test(True)
await asyncio.sleep(0.5)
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
await asyncio.sleep(1.5)
['ads off']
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
            for i in range(30):
                time.sleep(3.0)
                ref = q.get_pie_world_ref()
                if ref:
                    break
        run_step("SQUAD", SNIP_SQUAD)
        q.shot("H1_operator_squad")
        run_step("WIDE", SNIP_WIDE)
        q.shot("H2_harbor_street_wide")
        run_step("ADS_ON", SNIP_ADS_ON)
        q.shot("H3_ads_4x_scope")
        run_step("ADS_OFF", SNIP_ADS_OFF)
        q.stop_pie()
    finally:
        tb.restore_profile(backup)
        print("profile restored", flush=True)


if __name__ == "__main__":
    main()
