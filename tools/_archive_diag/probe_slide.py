import sys, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
S = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\n"
PUSH = S + "p.add_movement_input(p.get_actor_forward_vector(), 1.0)\n1"

# 先起冲刺速度
q.run_py(S + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.debug_teleport(0.0, -16500.0, 3452.0)\np.debug_set_yaw_pitch(0.0, 0.0)\np.debug_invoke_action('sprint_start')\n'ok'")
# 在大平台跑向中心方向 (-X? pad 在 0,-16500, 朝北 yaw=90 走 +Y 会往平台里走；先朝平台中心方向 yaw=90)
q.run_py(S + "p.debug_set_yaw_pitch(90.0, 0.0)\n'ok'")
for i in range(35):
    q.run_py(PUSH); time.sleep(0.025)

# 同一次脚本里触发 slide 并立刻读状态，再用外部 sleep 分段观察（每次只发1次轻量read）
r = q.run_py(S + "v0=p.get_velocity()\np.debug_invoke_action('slide')\n{'sp_before': round((v0.x*v0.x+v0.y*v0.y)**0.5), 'sliding_now': bool(getattr(p,'is_sliding',False)), 'hh_now': round(p.get_component_by_class(unreal.CapsuleComponent).get_unscaled_capsule_half_height(),1), 'loc': [round(p.get_actor_location().x), round(p.get_actor_location().y)]}\n")
print("t=0 immediately:", r, flush=True)
for dt in (0.05, 0.1, 0.15, 0.2):
    time.sleep(dt)
    rr = q.run_py(S + "v=p.get_velocity()\n{'sliding': bool(getattr(p,'is_sliding',False)), 'sp': round((v.x*v.x+v.y*v.y)**0.5), 'z': round(p.get_actor_location().z), 'ui': p.ui_mode}\n")
    print("next:", rr, flush=True)
# 若刚才滑行结束，重新滑铲再立即跳测跳铲取消
q.run_py(S + "p.debug_invoke_action('sprint_stop')\np.debug_teleport(0.0, -16500.0, 3452.0)\n'ok'")
time.sleep(0.4)
