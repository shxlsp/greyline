import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

r = q.run_py("""
import unreal
cls = unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")
if not cls:
    cls = unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")
res = {}
if cls:
    obj = unreal.get_default_object(cls)
    et = obj.export_text()
    res["export_head"] = [l for l in et.splitlines() if "Throttle" in l or "FPS" in l or "Foreground" in l][:20]
    # 尝试所有名字
    for pname in ("bThrottleCPUWhenNotForeground", "ThrottleCPUWhenNotForeground"):
        try:
            obj.set_editor_property(pname, False)
            res["set_ok"] = pname
        except Exception as e:
            res.setdefault("set_errs", []).append(str(e)[:80])
    try:
        obj.save_config()
        res["saved"] = True
    except Exception as e:
        res["save_err"] = str(e)[:80]
else:
    res["no_cls"] = True
# 控制台改 cvar
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
for cmd in ("t.IdleWhenNotForeground 0", "t.MaxFPS 0", "t.MaxFPSInEditor 0"):
    try:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    except Exception as e:
        res["cc_err"] = str(e)[:80]
res
""")
print(r, flush=True)
time.sleep(1.0)
print(q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nround(unreal.GameplayStatics.get_world_delta_seconds(w), 5)\n"), flush=True)
