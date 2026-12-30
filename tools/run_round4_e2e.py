# -*- coding: utf-8 -*-
"""第4轮端到端：关编辑器 -> 编译 C++ -> 启编辑器拍 6 张画廊/主视觉 -> 同编辑器跑官方 12 用例 PIE 回归 -> 校验存档还原。"""
import hashlib
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
TOOLS = ROOT / "tools"
PY = sys.executable
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r
import qa_lib as q
import test_bridge as tb

BASELINE_SHA = "44840550c655c6db7f9a12e588d2b0f7a7c49a8813b0435f396550cbd54dbf49"


def run_cmd(args, timeout=300):
    print("RUN:", args, flush=True)
    p = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="ignore")
    print((p.stdout or "")[-1500:], flush=True)
    if p.returncode != 0:
        print("STDERR:", (p.stderr or "")[-1200:], flush=True)
        raise RuntimeError("command failed rc=" + str(p.returncode))


def profile_sha():
    p = ROOT / "Saved" / "GreylineProfile.json"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"


def main():
    try:
        run_cmd([PY, str(TOOLS / "close_editor_win.py")], timeout=60)
    except Exception as e:
        print("close_editor_win warn:", e, flush=True)
    time.sleep(3.0)
    for proc in ("CrashReportClientEditor.exe", "CrashReportClient.exe", "UnrealEditor.exe"):
        subprocess.run(["taskkill", "/F", "/IM", proc], capture_output=True)
    time.sleep(2.0)

    run_cmd([PY, str(TOOLS / "run_build.py")], timeout=420)

    r.ensure_editor()
    q._client = r.UnrealMcpClient(timeout=900)
    tb.ensure_watchdog()

    # 加载主图（非 PIE）
    for _ in range(20):
        try:
            q.run_py("import unreal\nu = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\nues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)\nif '/Game/Maps/L_GreylinePort' not in ues.get_editor_world().get_path_name():\n    u.load_level('/Game/Maps/L_GreylinePort')\n'LV_OK'")
            break
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(10.0)
            else:
                raise

    # 1) 6 张主视觉+画廊（各自内部 StartPIE/stop_pie/restore_profile）
    import apex_hero_shots
    apex_hero_shots.main()
    import apex_gallery_shots
    apex_gallery_shots.main()
    print("HERO_AND_GALLERY_DONE profile_sha=", profile_sha(), flush=True)

    # 2) 官方 12 用例 PIE 回归 + 25 张同机位截图（复用当前编辑器）
    tb.ensure_watchdog()
    report = tb.RunReport("pie", tb.now_str())
    tb.run_pie(report)
    result = report.write()
    print("OFFICIAL_PIE_REPORT_DIR =", str(report.shots_dir.parent), flush=True)
    print("OFFICIAL_PIE_PASSED =", report.passed, f"({report.passed_count}/{len(report.cases)})", flush=True)
    for c in report.cases:
        print("  CASE:", c.get("name"), "PASS" if c.get("passed") else "FAIL", str(c.get("detail"))[:200], flush=True)
    print("FINAL_PROFILE_SHA =", profile_sha(), "MATCH_BASELINE =", profile_sha() == BASELINE_SHA, flush=True)
    print("ROUND4_E2E_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
