import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

# 1. 滑铲中截图（触发后在游戏内等 0.18s 再返回，外部立刻抓屏）
r1 = q.run_py("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
    a.set_actor_tick_enabled(False)
p.debug_teleport(0.0, -16500.0, 3452.0)
p.debug_set_yaw_pitch(0.0, 0.0)
# 用平台中心向东直线（0,-16500 朝 +Y 往平台内走），先用可控方式设初速：多次 add_movement_input 加 sprint 由外部帧推进
p.debug_invoke_action('sprint_start')
for _ in range(40):
    p.add_movement_input(p.get_actor_forward_vector(), 1.0)
    await asyncio.sleep(0.03)
s_sp = round(p.get_velocity().size() if hasattr(p.get_velocity(), 'size') else (p.get_velocity().x**2+p.get_velocity().y**2)**0.5)
p.debug_invoke_action('slide')
await asyncio.sleep(0.12)
v = p.get_velocity()
cam = p.get_component_by_class(unreal.CameraComponent)
{"sprint_sp": s_sp, "sliding": bool(getattr(p, "is_sliding", False)), "slide_sp": round((v.x*v.x+v.y*v.y)**0.5), "cam_eye_offset_z": round(cam.get_world_location().z - p.get_actor_location().z, 1) if cam else -1}
""")
print("SLIDE FOR SHOT:", r1, flush=True)
q.shot("18_slide_apex")

# 2. 跳铲取消原子验证：起速度后滑铲，0.18s 游戏内睡眠后 jump，立即读 vel.z
r2 = q.run_py("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
# 重起一个干净起跳点：先冲刺跑出速度（循环推 input + 每步让一帧）
p.debug_invoke_action('sprint_stop')
p.debug_teleport(-13500.0, -12200.0, 120.0)
p.debug_set_yaw_pitch(0.0, 0.0)
await asyncio.sleep(0.5)
p.debug_invoke_action('sprint_start')
# 用外部一样的方式不行（协程内挤帧），直接给角色一个水平初速度用于测试跳铲物理分支（调 LaunchCharacter 设置初始速度）
p.launch_character(unreal.Vector(680.0, 0.0, 0.0), True, False)
await asyncio.sleep(0.12)
v_pre = p.get_velocity()
p.debug_invoke_action('slide')
sl0 = bool(getattr(p, "is_sliding", False))
await asyncio.sleep(0.2)
sl_mid = bool(getattr(p, "is_sliding", False))
v_mid = p.get_velocity()
p.debug_invoke_action("jump")
v_j = p.get_velocity()
await asyncio.sleep(0.05)
{"sp_before_slide": round((v_pre.x*v_pre.x+v_pre.y*v_pre.y)**0.5),
 "sliding_at_trigger": sl0, "sliding_mid_02s": sl_mid,
 "sp_mid_slide": round((v_mid.x*v_mid.x+v_mid.y*v_mid.y)**0.5),
 "sliding_after_jump": bool(getattr(p, "is_sliding", False)),
 "vel_z_right_after_jump": round(v_j.z, 1)}
""")
print("SLIDE-CANCEL ATOMIC:", json.dumps(r2, ensure_ascii=False), flush=True)
q.run_py("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\np.debug_invoke_action('sprint_stop')\n'ok'")
with open(r"C:\project\engine\greyline\reports\qa_slide_atomic.json", "w", encoding="utf-8") as f:
    json.dump({"shot": r1, "cancel": r2}, f, ensure_ascii=False, indent=2)
