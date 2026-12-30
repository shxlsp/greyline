import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
def rp(c): return q.run_py(c)
S = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\n"

# 重开新局干净状态
rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_game_mode(w).restart_raid_immediate()\n'ok'")
time.sleep(4.5)
print("after restart:", rp(S + "l=p.get_actor_location()\n(round(l.x), round(l.y), round(l.z), p.ui_mode, p.lobby_pre_raid, p.is_dead(), [a for a in dir(p) if 'sprint' in a or 'slide' in a])\n"))

for a in rp(S + "[a.get_actor_location().z for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI)][:0]\n[1]\n"):
    pass
rp(S + "for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.debug_teleport(-14000.0, -12200.0, 120.0)\np.debug_set_yaw_pitch(0.0, 0.0)\n'ok'")
time.sleep(0.5)
rp(S + "p.debug_invoke_action('sprint_start')\n'ret'")
time.sleep(0.2)
print("bInputSprint via dir check:", rp(S + "[x for x in dir(p) if 'input' in x.lower() or 'sprint' in x.lower()]\n"))
PUSH = S + "p.add_movement_input(p.get_actor_forward_vector(), 1.0)\n1"
for i in range(35):
    rp(PUSH); time.sleep(0.025)
print("sprint after push:", rp(S + "v=p.get_velocity()\n(round((v.x*v.x+v.y*v.y)**0.5), p.get_character_movement().max_walk_speed)\n"))
rp(S + "p.debug_invoke_action('slide')\n1")
time.sleep(0.15)
print("slide state:", rp(S + "cc=p.get_component_by_class(unreal.CapsuleComponent)\nv=p.get_velocity()\n(bool(getattr(p,'is_sliding',False)), round(cc.get_unscaled_capsule_half_height(),1), round((v.x*v.x+v.y*v.y)**0.5))\n"))
q.shot("18_slide_apex")
