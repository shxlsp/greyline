import base64
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ue_mcp import UnrealMcpClient, extract_text

PYTS = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"
CAPTS = "SceneCaptureToolset.SceneCaptureToolset"
APPTS = "EditorToolset.EditorAppToolset"

SHOT_DIR = Path(r"C:\project\engine\greyline\reports\screenshots\final")
SHOT_DIR.mkdir(parents=True, exist_ok=True)

_client = None

def client():
    global _client
    if _client is None:
        _client = UnrealMcpClient(timeout=180)
    return _client

def call_ts(ts, tool, args=None):
    return client().call_tool("call_tool", {
        "toolset_name": ts, "tool_name": tool, "arguments": args or {}
    })

def run_py(code):
    r = call_ts(PYTS, "execute_python", {"script": {"content": code, "language": "Python"}})
    txt = extract_text(r)
    try:
        outer = json.loads(txt)
        if isinstance(outer, dict) and "returnValue" in outer:
            rv = outer["returnValue"]
            if isinstance(rv, str):
                try:
                    return json.loads(rv)
                except Exception:
                    return rv
            return rv
        return outer
    except Exception:
        return txt

def get_pie_world_ref():
    res = call_ts(CAPTS, "ListWorlds", {})
    txt = extract_text(res)
    data = json.loads(txt)
    worlds = data.get("returnValue", data) if isinstance(data, dict) else data
    for w in worlds:
        if w.get("worldType") in ("PIE", "Game", "PlayInEditor") or w.get("pIEInstance", -1) >= 0:
            return w["world"]["refPath"]
    return None

def shot(name, max_res=1920):
    ref = get_pie_world_ref()
    args = {"world": {"refPath": ref}, "maxResolution": max_res} if ref else {"maxResolution": max_res}
    r = call_ts(CAPTS, "CaptureGameViewport", args)
    saved = None
    for c in r.get("content", []):
        if c.get("type") == "image" and c.get("data"):
            out = SHOT_DIR / (name + ".png")
            out.write_bytes(base64.b64decode(c["data"]))
            saved = str(out)
            break
    if not saved:
        raw = "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        m = re.search(r"data:(image/[a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]{200,})", raw)
        if m:
            out = SHOT_DIR / (name + "." + ("png" if "png" in m.group(1) else "jpg"))
            out.write_bytes(base64.b64decode(m.group(2)))
            saved = str(out)
    if not saved:
        raise RuntimeError(f"No image returned for {name}: {extract_text(r)[:600]}")
    print(f"[SHOT] {saved} ({Path(saved).stat().st_size} bytes)")
    return saved

def start_pie():
    call_ts(APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort"}})
    run_py("""
import asyncio
await asyncio.sleep(3.0)
'pie_ready'
""")
    return get_pie_world_ref()

def stop_pie():
    call_ts(APPTS, "StopPIE", {})
    time.sleep(2.0)
