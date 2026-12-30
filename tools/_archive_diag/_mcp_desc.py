import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
from ue_mcp import UnrealMcpClient, extract_text
c = UnrealMcpClient(timeout=120)
r = c.call_tool("describe_toolsets", {"toolset_names": [
    "editor_toolset.toolsets.python_scripting.PythonScriptingTools",
    "EditorToolset.EditorAppToolset",
    "SceneCaptureToolset.SceneCaptureToolset",
    "InputToolset.InputToolset",
    "SlateInspectorToolset.SlateInspectorToolset",
    "WidgetExecutor.WidgetExecutorSubsystem",
], "include_schemas": False})
t = extract_text(r)
open(r"C:\project\engine\greyline\Saved\desc_toolsets.txt", "w", encoding="utf-8").write(t)
print(t[:7000])