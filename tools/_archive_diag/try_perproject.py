import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
r = q.run_py('''
import unreal
out = {}
s = unreal.get_default_object(unreal.EditorPerProjectUserSettings)
for p in ("b_throttle_cpu_when_not_foreground", "throttle_cpu_when_not_foreground", "b_throttle_cpu_during_level_loading", "b_use_less_cpu_when_in_background"):
    try:
        out["before_"+p] = s.get_editor_property(p)
        s.set_editor_property(p, False if "less_cpu" not in p else False)
        out["set_ok_"+p] = True
    except Exception as e:
        out["err_"+p] = str(e)[:90]
try:
    s.save_config()
    out["saved"] = True
except Exception as e:
    out["save_err"] = str(e)[:80]
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
unreal.SystemLibrary.execute_console_command(w, "t.IdleWhenNotForeground 0")
unreal.SystemLibrary.execute_console_command(w, "t.MaxFPS 0")
out
''')
print(r, flush=True)
time.sleep(1.2)
print("dt now:", q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nround(unreal.GameplayStatics.get_world_delta_seconds(w), 5)\n"), flush=True)
