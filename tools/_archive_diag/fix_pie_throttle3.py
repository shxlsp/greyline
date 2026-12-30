import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

r = q.run_py("""
import unreal
cls = unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")
res = {}
obj = unreal.get_default_object(cls) if cls else None
if obj:
    attrs = [a for a in dir(obj) if any(k in a.lower() for k in ("throttle", "fps", "foreground", "realtime"))]
    res["attrs"] = attrs
    for p in attrs:
        if "throttle" in p.lower():
            try:
                obj.set_editor_property(p, False)
                res["set_" + p] = "ok"
            except Exception as e:
                res["set_" + p] = str(e)[:60]
        try:
            if "fps" in p.lower():
                res["cur_" + p] = obj.get_editor_property(p)
                obj.set_editor_property(p, 0)
        except Exception as e:
            pass
    try:
        obj.save_config()
    except Exception as e:
        pass
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
unreal.SystemLibrary.execute_console_command(w, "t.MaxFPS 0")
unreal.SystemLibrary.execute_console_command(w, "t.IdleWhenNotForeground 0")
res
""")
print(r, flush=True)
time.sleep(1.0)
print("dt now:", q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nround(unreal.GameplayStatics.get_world_delta_seconds(w), 5)\n"), flush=True)
