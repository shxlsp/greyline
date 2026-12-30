# -*- coding: utf-8 -*-
"""Capture 5 real Lumen + VSM + UMG Beauty Corner shots from persistent UE 5.9 Editor via MCP.
Outputs to reports/v1_progress/m10_5_beauty_shots/ and measures RTX 4060 frametime / stat unit / gpu.
"""
import base64
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import qa_lib as q

OUT_DIR = Path(r"C:\project\engine\greyline\reports\v1_progress\m10_5_beauty_shots")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def save_cap(name, args=None):
    r = q.call_ts(q.CAPTS, "CaptureGameViewport", args or {"maxResolution": 1920})
    out = OUT_DIR / f"{name}.png"
    for c in r.get("content", []):
        if c.get("type") == "image" and c.get("data"):
            out.write_bytes(base64.b64decode(c["data"]))
            print(f"[BEAUTY_LIVE] {out} ({out.stat().st_size} bytes)", flush=True)
            return str(out)
    raw = "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
    m = re.search(r"data:(image/[a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]{200,})", raw)
    if m:
        ext = "png" if "png" in m.group(1) else "jpg"
        out = OUT_DIR / f"{name}.{ext}"
        out.write_bytes(base64.b64decode(m.group(2)))
        print(f"[BEAUTY_LIVE] {out} ({out.stat().st_size} bytes)", flush=True)
        return str(out)
    raise RuntimeError(f"Capture failed for {name}: {raw[:400]}")


def main():
    # 1. Inspect available SceneCaptureToolset tools just in case
    print("[BEAUTY_LIVE] Loading L_BeautyCorner & starting PIE...", flush=True)
    res = q.run_py("""
import asyncio, unreal
ls = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ls.load_level('/Game/Maps/L_BeautyCorner')
await asyncio.sleep(4.0)
unreal.SystemLibrary.execute_console_command(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), 'r.ShaderPipelineCache.Enabled 1', None)
await asyncio.sleep(2.0)
'loaded'
""")
    print("[BEAUTY_LIVE] Load result:", res, flush=True)

    # Stop any leftover PIE before restarting cleanly
    try:
        q.stop_pie()
    except Exception:
        pass
    # Start PIE in viewport so we get live Lumen, SkyLight, AnimInstance, UUserWidget HUD & real RTX 4060 GPU time
    ref = q.start_pie()
    print("[BEAUTY_LIVE] PIE world ref:", ref, flush=True)
    args_base = {"world": {"refPath": ref}, "maxResolution": 1920} if ref else {"maxResolution": 1920}

    # Hide legacy HUD / close lobby UI & spawn a BeautyCamera + BeautyHudWidget
    setup_res = q.run_py("""
import asyncio, unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
if p:
    try:
        p.close_all_ui()
    except Exception:
        pass
    try:
        p.set_actor_hidden_in_game(True)
    except Exception:
        pass
    try:
        p.set_actor_enable_collision(False)
    except Exception:
        pass
    cmc = p.get_component_by_class(unreal.CharacterMovementComponent)
    if cmc:
        cmc.set_editor_property('gravity_scale', 0.0)
        cmc.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
        cmc.stop_movement_immediately()
    # Stop legacy DrawHUD cleanly via bShowHUD=False? Use console cmd only during clean beauty shots; check GreylineBeautyHudWidget!
    unreal.SystemLibrary.execute_console_command(w, 'ShowHUD 0', pc)
    unreal.SystemLibrary.execute_console_command(w, 'r.MotionBlurQuality 0', pc)
    unreal.SystemLibrary.execute_console_command(w, 'r.ScreenPercentage 100', pc)
    unreal.SystemLibrary.execute_console_command(w, 't.MaxFPS 0', pc)
# Wait briefly so shaders & Lumen settle cleanly
await asyncio.sleep(4.5)
'pie_setup_done'
""")
    print("[BEAUTY_LIVE] Setup:", setup_res, flush=True)

    shots = [
        ("01_street_corner_hero", (-580, -340, 185), (260, 780, 180), 66.0, False),
        ("02_obsidian_pmc_closeup", (245, 365, 146), (160, 620, 126), 44.0, False),
        ("03_m4a1_turntable_closeup", (-472, -318, 120), (-514, -240, 111), 38.0, False),
        ("04_supply_bin_and_barrier", (-480, 420, 155), (-140, 740, 78), 52.0, False),
        ("05_hud_and_turntable_1080p", (-385, -430, 148), (-180, 260, 122), 62.0, True),
    ]

    for name, src, dst, fov, show_hud in shots:
        sn = f"""
import asyncio, unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
rot = unreal.MathLibrary.find_look_at_rotation(unreal.Vector{src}, unreal.Vector{dst})
pos = unreal.Vector{src}
if p:
    cmc = p.get_component_by_class(unreal.CharacterMovementComponent)
    if cmc:
        cmc.set_editor_property('gravity_scale', 0.0)
        cmc.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
        cmc.stop_movement_immediately()
    p.set_actor_hidden_in_game(True)
    p.set_actor_enable_collision(False)
    p.set_actor_location_and_rotation(pos, rot, False, False)
    pc.set_control_rotation(rot)
    cam_comp = p.get_component_by_class(unreal.CameraComponent)
    if cam_comp:
        cam_comp.set_editor_property('use_pawn_control_rotation', False)
        cam_comp.set_world_location_and_rotation(pos, rot, False, False)
        cam_comp.set_editor_property('field_of_view', {fov})
        cam_loc = cam_comp.get_world_location()
        cam_rot = cam_comp.get_world_rotation()
    else:
        cam_loc = pos
        cam_rot = rot
    # Also hide attached player weapons if any
    for comp in p.get_components_by_class(unreal.PrimitiveComponent):
        comp.set_visibility(False, True)
if {show_hud}:
    cls = unreal.load_class(None, '/Script/Greyline.GreylineBeautyHudWidget')
    hud_msg = 'no_cls'
    if cls:
        wgt = cls.get_default_object().spawn_for_player(pc) if hasattr(cls.get_default_object(), 'spawn_for_player') else None
        if not wgt:
            try:
                wgt = unreal.GreylineBeautyHudWidget.spawn_for_player(pc)
            except Exception as ex:
                hud_msg = str(ex)
        if wgt:
            hud_msg = 'spawned_ok'
            try:
                wgt.push_damage_number(48.0, 3, True, False)
            except Exception:
                pass
else:
    hud_msg = 'skip'
await asyncio.sleep(0.8)
f'ready_{name} loc=({{cam_loc.x:.0f}},{{cam_loc.y:.0f}},{{cam_loc.z:.0f}}) rot=(p={{cam_rot.pitch:.1f}},y={{cam_rot.yaw:.1f}},r={{cam_rot.roll:.1f}}) hud={{hud_msg}}'
"""
        print("[BEAUTY_LIVE] Frame:", name, q.run_py(sn), flush=True)
        save_cap(name, args_base)

    # Measure frametime via stat unit/gpu on RTX 4060 (keep ShowHUD=1 + hide legacy lobby UI!)
    perf = q.run_py("""
import asyncio, unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
if p:
    try:
        p.close_all_ui()
    except Exception:
        pass
    try:
        p.set_ui_mode(0)
    except Exception:
        pass
unreal.SystemLibrary.execute_console_command(w, 'ShowHUD 1', pc)
unreal.SystemLibrary.execute_console_command(w, 'stat unit', pc)
unreal.SystemLibrary.execute_console_command(w, 'stat gpu', pc)
await asyncio.sleep(1.8)
'stat_gpu_on'
""")
    print("[BEAUTY_LIVE] Perf overlay:", perf, flush=True)
    save_cap("06_stat_gpu_perf", args_base)

    q.stop_pie()
    print("[BEAUTY_LIVE] COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
