import sys, time, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

def rp(c): return q.run_py(c)

STATE = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\n"
PUSH = STATE + "p.add_movement_input(p.get_actor_forward_vector(), 1.0)\n1"

def snap():
    return rp(STATE + "v=p.get_velocity()\ncc=p.get_component_by_class(unreal.CapsuleComponent)\nl=p.get_actor_location()\n(round((v.x*v.x+v.y*v.y)**0.5), round(l.x), round(l.y), round(l.z), bool(getattr(p,'is_sliding',False)), bool(getattr(p,'is_crouched',False)), round(cc.get_unscaled_capsule_half_height(),1) if cc else -1)\n")

res = {}
rp(STATE + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.un_crouch()\np.debug_teleport(-14000.0, -12200.0, 120.0)\np.debug_set_yaw_pitch(0.0, 0.0)\n'ok'")
time.sleep(0.6)
res["t0"] = snap()

for i in range(28):
    rp(PUSH); time.sleep(0.025)
res["walk"] = snap()

rp(STATE + "p.debug_invoke_action('sprint_start')\n1")
for i in range(32):
    rp(PUSH); time.sleep(0.025)
res["sprint"] = snap()

rp(STATE + "p.debug_invoke_action('slide')\n1")
for i in range(4):
    rp(PUSH); time.sleep(0.025)
res["slide_mid"] = snap()
q.shot("18_slide_apex")

# 完整再做一次用于跳铲取消（先 Uncrouch 清掉蹲切换状态）
rp(STATE + "p.debug_invoke_action('sprint_stop')\np.un_crouch()\np.debug_teleport(-13500.0, -12200.0, 120.0)\n'ok'")
time.sleep(0.4)
rp(STATE + "p.debug_invoke_action('sprint_start')\n1")
for i in range(32):
    rp(PUSH); time.sleep(0.025)
res["pre2_sprint"] = snap()
rp(STATE + "p.debug_invoke_action('slide')\n1")
time.sleep(0.15)
pre = rp(STATE + "bool(getattr(p,'is_sliding',False))")
rp(STATE + "p.debug_invoke_action('jump')\n1")
time.sleep(0.15)
res["cancel"] = rp(STATE + "v=p.get_velocity()\n(round(v.z,1), bool(getattr(p,'is_sliding',False)), bool(getattr(p,'is_crouched',False)))\n")
res["cancel_before_sliding"] = pre
rp(STATE + "p.debug_invoke_action('sprint_stop')\n1")

with open(r"C:\project\engine\greyline\reports\qa_final_mobility.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
