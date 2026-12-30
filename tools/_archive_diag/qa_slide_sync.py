import sys, json, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
S = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\n"
PUSH = S + "p.add_movement_input(p.get_actor_forward_vector(), 1.0)\n1"

def hspeed_now():
    return q.run_py(S + "v=p.get_velocity()\nround((v.x*v.x+v.y*v.y)**0.5)\n")

# 重新干净新局确保 bCrouchToggled 初始 false
q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_game_mode(w).restart_raid_immediate()\n'ok'")
time.sleep(4.5)
q.run_py(S + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.debug_teleport(-14000.0, -12200.0, 120.0)\np.debug_set_yaw_pitch(0.0, 0.0)\np.debug_invoke_action('sprint_start')\n'ok'")
time.sleep(0.4)
for i in range(45):
    q.run_py(PUSH); time.sleep(0.02)
sp_sprint = hspeed_now()

# 同步滑铲状态读取（同脚本零等待）
sl_now = q.run_py(S + "v0=p.get_velocity()\np.debug_invoke_action('slide')\ncc=p.get_component_by_class(unreal.CapsuleComponent)\n{'sp_before': round((v0.x*v0.x+v0.y*v0.y)**0.5), 'sliding_immediate': bool(getattr(p,'is_sliding',False)), 'crouched_immediate': bool(p.is_crouched)}\n")
q.shot("18_slide_apex")
sp_after_shot = q.run_py(S + "v=p.get_velocity()\n(bool(getattr(p,'is_sliding',False)), round((v.x*v.x+v.y*v.y)**0.5))\n")

# 跳铲取消：等滑铲自然结束站稳后，重新起冲刺速度（注意 OnJumpStarted 滑铲分支不置 bCrouchToggled，直接清 bCrouchToggled 靠非滑铲分支 toggle）
time.sleep(1.0)
# 重新干净新局测跳铲取消，排除任何蹲切换残留干扰
q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_game_mode(w).restart_raid_immediate()\n'ok'")
time.sleep(4.5)
q.run_py(S + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.debug_teleport(-14000.0, -12200.0, 120.0)\np.debug_set_yaw_pitch(0.0, 0.0)\np.debug_invoke_action('sprint_start')\n'ok'")
time.sleep(0.4)
for i in range(45):
    q.run_py(PUSH); time.sleep(0.02)
sp_sprint2 = hspeed_now()
cancel = q.run_py(S + "p.debug_invoke_action('slide')\nmid_sl = bool(getattr(p,'is_sliding',False))\np.debug_invoke_action('jump')\nv=p.get_velocity()\n{'sliding_before_jump': mid_sl, 'sliding_after_jump': bool(getattr(p,'is_sliding',False)), 'vel_z_right_after_jump': round(v.z, 1), 'hspeed_after_cancel': round((v.x*v.x+v.y*v.y)**0.5), 'crouched_after': bool(p.is_crouched)}\n")

res = {"sprint_sp": sp_sprint, "slide_imm": sl_now, "after_shot_sliding_sp": sp_after_shot, "sprint_sp2": sp_sprint2, "cancel": cancel}
with open(r"C:\project\engine\greyline\reports\qa_slide_atomic.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2), flush=True)
q.run_py(S + "p.debug_invoke_action('sprint_stop')\n'ok'")
