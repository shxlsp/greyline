import sys, json, time
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
S = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\n"

# 1. 先干净重开新局并关AI tick
q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.GameplayStatics.get_game_mode(w).restart_raid_immediate()\n'ok'")
time.sleep(4.5)
q.run_py(S + "p.close_all_ui()\nfor a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI): a.set_actor_tick_enabled(False)\np.debug_teleport(0.0, -16500.0, 3452.0)\np.debug_set_yaw_pitch(0.0, 0.0)\n'ok'")
time.sleep(0.5)

# 2. 背靠背同步：起700速度 -> slide -> 立即读 bIsSliding（绝不 await）
sl_r = q.run_py(S + """
p.debug_invoke_action('sprint_start')
p.launch_character(unreal.Vector(700.0, 0.0, 0.0), True, True)
v_pre = p.get_velocity()
p.debug_invoke_action('slide')
sp_imm = bool(getattr(p, 'is_sliding', False))
{'sp_at_call': round((v_pre.x*v_pre.x)**0.5), 'sliding_immediate_sync': sp_imm}
""")
print("SYNC SLIDE STATE:", sl_r, flush=True)
# 立刻抓渲染帧（此时可能仍在第2帧滑铲内）
q.shot("18_slide_apex")

# 3. 背靠背同步：重新起700速度 -> slide -> jump 测跳铲取消
cancel_r = q.run_py(S + """
# 等上一段滑铲结束的瞬间状态可能仍有 bIsSliding=true，如果还在滑铲就先 jump 一次把滑铲取消掉
if getattr(p, 'is_sliding', False):
    p.debug_invoke_action('jump')
# 重新平地起速度，清掉蹲状态
p.un_crouch()
p.debug_teleport(0.0, -16500.0, 3452.0)
p.debug_invoke_action('sprint_start')
p.launch_character(unreal.Vector(700.0, 0.0, 0.0), True, True)
v_pre = p.get_velocity()
# 确保 bIsSliding 当前是 False 才能进 OnCrouchOrSlide 的滑铲分支；若刚 jump 过已清 false
pre_sl = bool(getattr(p, 'is_sliding', False))
if pre_sl:
    # 走普通分支外不可能残留，兜底直接设负速度再触发？不用，上面 jump 已把 bIsSliding 清 False
    pass
p.debug_invoke_action('slide')
mid_sl = bool(getattr(p, 'is_sliding', False))
p.debug_invoke_action('jump')
v_after = p.get_velocity()
out = {
    'pre_sliding_clean': (not pre_sl),
    'sp_before_slide': round((v_pre.x*v_pre.x+v_pre.y*v_pre.y)**0.5),
    'sliding_right_after_slide': mid_sl,
    'sliding_after_jump_cancel': bool(getattr(p, 'is_sliding', False)),
    'vel_z_after_jump_cancel': round(v_after.z, 1),
    'hspeed_after_jump_cancel': round((v_after.x*v_after.x + v_after.y*v_after.y)**0.5, 1)
}
p.debug_invoke_action('sprint_stop')
out
""")
print("SYNC SLIDE-CANCEL:", json.dumps(cancel_r, ensure_ascii=False), flush=True)
with open(r"C:\project\engine\greyline\reports\qa_slide_sync_result.json", "w", encoding="utf-8") as f:
    json.dump({"slide": sl_r, "cancel": cancel_r}, f, ensure_ascii=False, indent=2)
