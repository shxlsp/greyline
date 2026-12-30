import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

r = q.run_py("""
import unreal
out = {}
# 1. 设置 EditorPerformanceSettings 关闭非前台节流
try:
    cdo = unreal.get_default_object(unreal.EditorPerformanceSettings)
    attrs = [a for a in dir(cdo) if "throttle" in a.lower() or "fps" in a.lower()]
    out["attrs"] = attrs
    for prop in ("throttle_cpu_when_not_foreground", "b_throttle_cpu_when_not_foreground"):
        try:
            cdo.set_editor_property(prop, False)
            out["set_prop"] = prop
        except Exception as e:
            out.setdefault("prop_errs", []).append(str(e)[:120])
    # save config
    try:
        cdo.save_config()
    except Exception as e:
        out["save_err"] = str(e)[:120]
except Exception as e:
    out["settings_err"] = str(e)[:150]
# 2. 同时执行控制台命令尝试解除限帧
try:
    ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(ws, "t.IdleWhenNotForeground 0")
    unreal.SystemLibrary.execute_console_command(ws, "t.MaxFPS 0")
except Exception as e:
    out["cc_err"] = str(e)[:120]
out
""")
print("THROTTLE DISABLE:", r, flush=True)
time.sleep(1.2)
t = q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n(round(unreal.GameplayStatics.get_world_delta_seconds(w), 5), round(unreal.GameplayStatics.get_time_seconds(w),3))\n")
time.sleep(1.0)
t2 = q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n(round(unreal.GameplayStatics.get_world_delta_seconds(w), 5), round(unreal.GameplayStatics.get_time_seconds(w),3))\n")
print("dt after disable:", t, t2, flush=True)
