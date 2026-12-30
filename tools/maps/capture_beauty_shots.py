# -*- coding: utf-8 -*-
"""直接通过 UE 5.9 SceneCapture2D + Lumen/SkyLight 实拍 /Game/Maps/L_BeautyCorner 4 张高清定妆图。
运行：带 -AllowCommandletRendering 或在常驻编辑器 Python 内运行。
"""
import os
import unreal

OUT_DIR = r"C:\project\engine\greyline\reports\v1_progress\m10_5_beauty_shots"
os.makedirs(OUT_DIR, exist_ok=True)

level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
el = unreal.EditorLevelLibrary
ren = unreal.RenderingLibrary


def look_at(src, dst):
    d = unreal.Vector(dst[0] - src[0], dst[1] - src[1], dst[2] - src[2])
    return unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*src), unreal.Vector(*dst))


def capture_shot(world, name, src, dst, fov=56.0, w=1280, h=720):
    rt = ren.create_render_target2d(world, w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cap = el.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*src), look_at(src, dst))
    cc = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    cc.set_editor_property("texture_target", rt)
    cc.set_editor_property("fov_angle", fov)
    cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    # 触发渲染
    cc.capture_scene()
    ren.export_render_target(world, rt, OUT_DIR, f"{name}.png")
    el.destroy_actor(cap)
    unreal.log(f"[BEAUTY_SHOT] Saved {OUT_DIR}\\{name}.png")


def main():
    level_sub.load_level("/Game/Maps/L_BeautyCorner")
    world = el.get_editor_world()
    shots = [
        ("01_street_corner_hero", (-580, -380, 175), (260, 820, 220), 62.0),
        ("02_obsidian_pmc_closeup", (90, 310, 138), (160, 620, 128), 44.0),
        ("03_m4a1_turntable_closeup", (-485, -345, 128), (-520, -240, 110), 42.0),
        ("04_supply_bin_and_barrier", (-440, 480, 148), (-160, 740, 70), 50.0),
    ]
    for name, src, dst, fov in shots:
        capture_shot(world, name, src, dst, fov)
    unreal.log("[BEAUTY_SHOT] ALL 4 SHOTS COMPLETE!")


if __name__ == "__main__":
    main()
