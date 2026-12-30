import sys, json
sys.path.insert(0, r"C:\project\engine\greyline\tools")
from ue_mcp import UnrealMcpClient, extract_text

d = json.load(open(r"C:\project\engine\greyline\Saved\desc_tools.json", encoding="utf-8"))
for k, v in d.get("tools", {}).items():
    if any(s in k for s in ["execute_python", "CaptureGameViewport", "StartPIE", "StopPIE"]):
        print("===", k)
        print(json.dumps(v.get("inputSchema", v), ensure_ascii=False)[:1800])

c = UnrealMcpClient(timeout=120)
desc = c.call_tool("describe_tools", {"tool_names": ["Engine.ConsoleSubsystem"]})
# ConsoleSubsystem 是 toolset，不是单工具名，查 inputtoolset 具体工具
ts = c.call_tool("describe_toolsets", {"toolset_names": ["Engine.ConsoleSubsystem", "InputToolset.InputToolset"], "include_schemas": False})
t = extract_text(ts)
j = json.loads(t)
for tsn, tsv in j.get("toolsets", {}).items():
    for tl in tsv.get("tools", []):
        print("TOOL:", tl["name"])
