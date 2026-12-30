import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
S = "import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\nmc=p.get_component_by_class(unreal.CharacterMovementComponent)\n"
r = q.run_py(S + """
out = {}
# 先把可能的滑铲残余取消
if getattr(p, 'is_sliding', False):
    p.debug_invoke_action('jump')
p.un_crouch()
p.debug_teleport(0.0, -16500.0, 3452.0)
p.debug_invoke_action('sprint_start')
try:
    mc.velocity = unreal.Vector(700.0, 0.0, 0.0)
    out['set_direct'] = True
except Exception as e:
    out['set_err'] = str(e)[:100]
v0 = p.get_velocity()
out['v_now'] = round((v0.x*v0.x+v0.y*v0.y)**0.5, 1)
p.debug_invoke_action('slide')
out['sliding_after_slide'] = bool(getattr(p, 'is_sliding', False))
out['crouched_after_slide'] = bool(p.is_crouched)
p.debug_invoke_action('jump')
v1 = p.get_velocity()
out['sliding_after_jump'] = bool(getattr(p, 'is_sliding', False))
out['vz_after_jump'] = round(v1.z, 1)
out['crouched_after_jump'] = bool(p.is_crouched)
p.debug_invoke_action('sprint_stop')
out
""")
print(json.dumps(r, ensure_ascii=False, indent=2), flush=True)
