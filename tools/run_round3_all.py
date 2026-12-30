# -*- coding: utf-8 -*-
"""关编辑器 -> 编译 C++（HCOG方框全息+细高倍镜+弹匣深色） -> 干净重建全部材质并等 shader 编译完成 -> 拍 3 张主视觉。"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
TOOLS = ROOT / "tools"
PY = sys.executable
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r

LOG_PATH = ROOT / "Saved" / "Logs" / "editor_apex_overhaul.log"


def run_cmd(args, timeout=300):
    print("RUN:", args, flush=True)
    p = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="ignore")
    print((p.stdout or "")[-1800:], flush=True)
    if p.returncode != 0:
        print("STDERR:", (p.stderr or "")[-1200:], flush=True)
        raise RuntimeError("command failed rc=" + str(p.returncode))


def main():
    try:
        run_cmd([PY, str(TOOLS / "close_editor_win.py")], timeout=60)
    except Exception as e:
        print("close_editor_win warn:", e, flush=True)
    time.sleep(4.0)
    for proc in ("CrashReportClientEditor.exe", "CrashReportClient.exe", "UnrealEditor.exe"):
        subprocess.run(["taskkill", "/F", "/IM", proc], capture_output=True)
    time.sleep(2.0)

    run_cmd([PY, str(TOOLS / "run_build.py")], timeout=420)

    if LOG_PATH.exists():
        try:
            LOG_PATH.unlink()
        except Exception:
            pass
    r.ensure_editor()
    r.q._client = r.UnrealMcpClient(timeout=900)

    code = (TOOLS / "clean_material_rebuild.py").read_text(encoding="utf-8")
    for attempt in range(40):
        try:
            t0 = time.time()
            res = r.q.run_py(code)
            print("clean_material_rebuild ->", res, f"({time.time()-t0:.1f}s)", flush=True)
            break
        except Exception as ex:
            if "slow task" in str(ex):
                print("slow task waiting 12s ...", flush=True)
                time.sleep(12.0)
                continue
            raise
    else:
        raise RuntimeError("clean_material_rebuild never executed")

    # 等待异步 shader 编译完成：连续 ping 到不忙且日志行数稳定
    time.sleep(20.0)
    for i in range(45):
        try:
            r.q.run_py("\n'PING'\n")
            # 再观察 10 秒看日志是否还有新 shader 编译失败行
            before = LOG_PATH.read_text(encoding="utf-8", errors="ignore").count("Failed to compile Material") if LOG_PATH.exists() else 0
            time.sleep(10.0)
            after = LOG_PATH.read_text(encoding="utf-8", errors="ignore").count("Failed to compile Material") if LOG_PATH.exists() else 0
            print(f"shader settle check {i}: fails_before={before} after={after}", flush=True)
            if before == after:
                break
        except Exception as ex:
            if "slow task" in str(ex):
                print("compiling shaders ...", flush=True)
                time.sleep(10.0)
                continue
            raise

    txt = LOG_PATH.read_text(encoding="utf-8", errors="ignore") if LOG_PATH.exists() else ""
    fails = [l for l in txt.splitlines() if "Failed to compile Material" in l]
    print("TOTAL_STARTUP_TO_NOW_FAILED_MATERIAL_LINES =", len(fails), flush=True)
    for f in fails[-8:]:
        print("  FAIL:", f[:180], flush=True)

    import apex_hero_shots
    apex_hero_shots.main()
    print("ROUND3_HERO_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
