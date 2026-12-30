import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q

info = q.run_py("""
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
p = unreal.GameplayStatics.get_player_pawn(w, 0)
gi = unreal.GameplayStatics.get_game_instance(w)
{
    "p_attrs": [m for m in dir(p) if any(k in m for k in ["lobby", "ui_", "bag", "weapon", "med", "skill", "slide", "ammo", "debug", "health", "armor", "grenade", "kill", "total"])],
    "gi_methods": [m for m in dir(gi) if not m.startswith("_")],
    "pc_methods": [m for m in dir(pc) if "mouse" in m.lower() or "hud" in m.lower() or "key" in m.lower()],
}
""")
print(json.dumps(info, ensure_ascii=False, indent=2))
