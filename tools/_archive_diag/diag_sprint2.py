import sys, time, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
def rp(c): return q.run_py(c)
S = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\nmc=p.get_component_by_class(unreal.CharacterMovementComponent)\n"

res = {}
res["current"] = rp(S + "v=p.get_velocity()\n(round((v.x*v.x+v.y*v.y)**0.5), round(mc.max_walk_speed), p.ui_mode, bool(getattr(p,'is_sliding',False)))\n")

# 再做完整 走->冲刺->滑铲->跳铲取消（每步只保留简单语句）
rp(S + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.un_crouch()\np.debug_teleport(-14000.0, -12200.0, 120.0)\np.debug_set_yaw_pitch(0.0, 0.0)\n'ok'")
time.sleep(0.5)
PUSH = S + "p.add_movement_input(p.get_actor_forward_vector(), 1.0)\n1"

rp(S + "p.debug_invoke_action('sprint_start')\n'ok'")
for i in range(35):
    rp(PUSH); time.sleep(0.025)
res["sprint"] = rp(S + "v=p.get_velocity()\n(round((v.x*v.x+v.y*v.y)**0.5), round(mc.max_walk_speed))\n")

rp(S + "p.debug_invoke_action('slide')\n'ok'")
time.sleep(0.15)
res["slide"] = rp(S + "cc=p.get_component_by_class(unreal.CapsuleComponent)\nv=p.get_velocity()\n(bool(getattr(p,'is_sliding',False)), round(cc.get_unscaled_capsule_half_height(),1), round((v.x*v.x+v.y*v.y)**0.5), round(mc.max_walk_speed))\n")
q.shot("18_slide_apex")

# 跳铲取消：重新冲刺起速->滑铲->0.15s后跳
rp(S + "p.debug_invoke_action('sprint_stop')\np.un_crouch()\n'ok'")
time.sleep(0.8)
rp(S + "p.debug_teleport(-13500.0, -12200.0, 120.0)\np.debug_set_yaw_pitch(0.0, 0.0)\np.debug_invoke_action('sprint_start')\n'ok'")
for i in range(35):
    rp(PUSH); time.sleep(0.025)
res["sprint2"] = rp(S + "v=p.get_velocity()\nround((v.x*v.x+v.y*v.y)**0.5)\n")
rp(S + "p.debug_invoke_action('slide')\n'ok'")
time.sleep(0.12)
res["before_jump_sliding"] = rp(S + "bool(getattr(p,'is_sliding',False))\n")
rp(S + "p.debug_invoke_action('jump')\n'ok'")
time.sleep(0.12)
res["after_jump"] = rp(S + "v=p.get_velocity()\n(round(v.z,1), bool(getattr(p,'is_sliding',False)), round(p.get_actor_location().z,1))\n")
rp(S + "p.debug_invoke_action('sprint_stop')\n'ok'")

with open(r"C:\project\engine\greyline\reports\qa_final_mobility.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2), flush=True)
