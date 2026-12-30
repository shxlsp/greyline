import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
T_CODE = """
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
{"game_t": round(unreal.GameplayStatics.get_time_seconds(w), 3), "dt": round(unreal.GameplayStatics.get_world_delta_seconds(w), 4), "paused": unreal.GameplayStatics.is_game_paused(w)}
"""
s0 = q.run_py(T_CODE)
t0 = time.time()
time.sleep(1.5)
s1 = q.run_py(T_CODE)
wall = time.time() - t0
print("wall elapsed:", round(wall, 3), "s0:", s0, "s1:", s1, flush=True)
print("game_dt/wall:", round((s1["game_t"] - s0["game_t"]) / wall, 3), "real_dt/wall:", round((s1["real_t"] - s0["real_t"]) / wall, 3))

# 数 1.5s 内 PIE 实际跑了多少帧：先挂钩 Tick？用 GetFrameNumber
F_CODE = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.EngineLoop? if False else None\n" 
