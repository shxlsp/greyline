# -*- coding: utf-8 -*-
"""外部 Python 驱动：启动/连接编辑器 MCP，分阶段执行 apex_style_overhaul.py 的函数。"""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_bridge as tb
import qa_lib as q
from ue_mcp import UnrealMcpClient


def ensure_editor():
    ok, reason = tb._try_connect_mcp()
    if ok:
        print("[overhaul] reusing running editor MCP")
        return None
    print("[overhaul] launching UnrealEditor with MCP port 8000 ...")
    tb.ensure_watchdog()
    elog = tb.SAVED_DIR / "Logs" / "editor_apex_overhaul.log"
    args = [tb.UE_EDITOR, tb.UPROJECT, "-ModelContextProtocolPort=8000", "-nosplash", "-log", f"-abslog={elog}"]
    proc = subprocess.Popen(args, cwd=str(tb.ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, creationflags=0x00000008 | 0x00000200, close_fds=True)
    for i in range(70):
        time.sleep(4.0)
        if not tb.pid_alive(proc.pid):
            raise RuntimeError("Editor process exited during startup")
        if elog.exists() and "Starting MCP server on port 8000" in elog.read_text(encoding="utf-8", errors="ignore"):
            ok2, _ = tb._try_connect_mcp()
            if ok2:
                print(f"[overhaul] MCP ready after {(i+1)*4}s")
                return proc
    raise RuntimeError("MCP server not ready within 280s")


def main():
    ensure_editor()
    q._client = UnrealMcpClient(timeout=600)

    src_path = Path(r"C:\project\engine\greyline\tools\apex_style_overhaul.py")
    src = src_path.read_text(encoding="utf-8")
    marker = "\nupgrade_materials()\ndress_port_map()"
    idx = src.rfind(marker)
    if idx < 0:
        raise RuntimeError("marker not found in apex_style_overhaul.py")
    prefix = src[:idx]

    phases = [
        ("PHASE1_MATERIALS", "\nupgrade_materials()\n'MAT_OK'"),
        ("PHASE2_PORT_MAP", "\ndress_port_map()\n'PORT_OK'"),
        ("PHASE3_RANGE_MAP", "\ndress_range_map()\nlevel_sub.load_level('/Game/Maps/L_GreylinePort')\n'RANGE_OK'"),
    ]
    def run_with_retry(code, label, max_retries=30):
        for attempt in range(max_retries):
            try:
                return q.run_py(code)
            except Exception as ex:
                msg = str(ex)
                if "slow task" in msg or "blocks editor tools" in msg:
                    print(f"[overhaul] {label}: editor busy on slow task (attempt {attempt+1}), waiting 12s ...", flush=True)
                    time.sleep(12.0)
                    continue
                raise
        raise RuntimeError(label + " timed out waiting for editor slow task")

    # 先确认慢任务结束（PING 能成功执行）
    run_with_retry("\n'PING_OK'", "PING")

    for name, body in phases:
        t0 = time.time()
        print(f"[overhaul] >>> running {name} ...", flush=True)
        res = run_with_retry(prefix + body, name)
        print(f"[overhaul] <<< {name} took {time.time()-t0:.1f}s result={str(res)[:1200]}", flush=True)
        if isinstance(res, str) and "Traceback" in res:
            sys.exit(2)
    print("[overhaul] ALL PHASES DONE", flush=True)


if __name__ == "__main__":
    main()
