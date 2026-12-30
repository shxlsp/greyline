# -*- coding: utf-8 -*-
"""L_ArtSample 场景截图：SceneCapture2D + RenderTarget 导出（commandlet 可用）。"""
import os
import unreal

PROJ = unreal.Paths.project_dir()
out_dir = os.path.join(PROJ, "reports", "art_sample", "qa")
os.makedirs(out_dir, exist_ok=True)
unreal.EditorLevelLibrary.load_level("/Game/Maps/L_ArtSample")
world = unreal.EditorLevelLibrary.get_editor_world()
rt = unreal.RenderingLibrary.create_render_target2d(world, 1600, 1000)
actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
    unreal.SceneCapture2D, unreal.Vector(-520, -820, 340), unreal.Rotator(-15, 57, 0))
comp = actor.get_component_by_class(unreal.SceneCaptureComponent2D)
comp.set_editor_property("texture_target", rt)
comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
comp.capture_scene()
unreal.RenderingLibrary.export_render_target(world, rt, out_dir, "ue_level_art_sample.png")
unreal.log("[ART_SHOT] exported ue_level_art_sample.png")