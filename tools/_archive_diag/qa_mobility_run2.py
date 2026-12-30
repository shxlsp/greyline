import sys, time, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

W = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\ngm=unreal.GameplayStatics.get_game_mode(w)\n"

# 重开一局干净状态
q.run_py(W + "gm.restart_raid_immediate()\n'ok'")
time.sleep(3.5)
q.run_py(W + """
p.close_all_ui()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    a.set_actor_tick_enabled(False)
p.debug_invoke_action('mobility_start')
'started'
""")

slid_snap = None
t0 = time.time()
while time.time() - t0 < 15:
    time.sleep(0.25)
    d = q.run_py(W + "p.mobility_test_result_json\n")
    if isinstance(d, dict) and d.get("phase") == "sliding" and d.get("eye_rel_z", 99) < 33.0:
        slid_snap = d
        break
print("SLIDE SNAP:", slid_snap, flush=True)
q.shot("18_slide_apex")

q.run_py(W + "p.debug_invoke_action('mobility_next')\n'next'")
final_mob = None
t0 = time.time()
while time.time() - t0 < 15:
    time.sleep(0.3)
    d = q.run_py(W + "p.mobility_test_result_json\n")
    if isinstance(d, dict) and "vel_z_after_jump" in d:
        final_mob = d
        break
print("MOBILITY FINAL:", json.dumps(final_mob, ensure_ascii=False), flush=True)
with open(r"C:\project\engine\greyline\reports\qa_mobility_final.json", "w", encoding="utf-8") as f:
    json.dump({"slide_snapshot": slid_snap, "final": final_mob}, f, ensure_ascii=False, indent=2)
