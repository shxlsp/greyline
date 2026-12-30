import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
from ue_mcp import UnrealMcpClient, extract_text

c = UnrealMcpClient(timeout=120)
PYTS = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"

def run_py(code):
    r = c.call_tool("call_tool", {
        "toolset_name": PYTS, "tool_name": "execute_python",
        "arguments": {"script": {"content": code, "language": "Python"}}
    })
    return extract_text(r)

out = run_py("""
w = unreal.EditorLevelLibrary.get_editor_world()
gm_w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
res = {"editor_world": w.get_path_name() if w else None, "pie_world": gm_w.get_path_name() if gm_w else None,
       "actors": len(unreal.EditorLevelLibrary.get_all_level_actors())}
res
""")
print("EDITOR STATE:", out)

lw = c.call_tool("call_tool", {"toolset_name": "SceneCaptureToolset.SceneCaptureToolset", "tool_name": "ListWorlds", "arguments": {}})
print("LIST_WORLDS:", extract_text(lw)[:1500])
