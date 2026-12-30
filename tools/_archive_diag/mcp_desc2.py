import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
from ue_mcp import UnrealMcpClient, extract_text

d = json.load(open(r"C:\project\engine\greyline\Saved\desc_toolsets.txt", encoding="utf-8"))
cand = []
for tsn, tsv in d.get("toolsets", {}).items():
    for t in tsv.get("tools", []):
        nm = t["name"]
        if any(k in nm.lower() for k in ["quit", "capture", "screenshot", "startpie", "stoppie", "presskey", "execute_python", "leveleditor"]):
            cand.append(nm)
print("CANDIDATE TOOLS:", cand)

c = UnrealMcpClient(timeout=120)
rm = c.call_tool("call_tool", {"toolset_name": "editor_toolset.toolsets.python_scripting.PythonScriptingTools", "tool_name": "read_me", "arguments": {}})
print("=== READ_ME ===")
print(extract_text(rm)[:6000])

desc = c.call_tool("describe_tools", {"tool_names": cand + ["EditorToolset.EditorAppToolset.StartPIE", "EditorToolset.EditorAppToolset.StopPIE"]})
txt = extract_text(desc)
open(r"C:\project\engine\greyline\Saved\desc_tools.json", "w", encoding="utf-8").write(txt)
print("=== SCHEMAS SAVED, len=", len(txt))
