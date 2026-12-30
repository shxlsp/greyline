# -*- coding: utf-8 -*-
"""在已启动且已加载最新 DLL 的编辑器上跑：6 张主视觉/画廊 + 官方 12 用例 PIE 回归 + 存档哈希校验。"""
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r
import qa_lib as q
import test_bridge as tb

BASELINE_SHA = "44840550c655c6db7f9a12e588d2b0f7a7c49a8813b0435f396550cbd54dbf49"


def profile_sha():
    p = ROOT / "Saved" / "GreylineProfile.json"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"


def retry(fn, label):
    for i in range(60):
        try:
            return fn()
        except Exception as ex:
            msg = str(ex)
            if "slow task" in msg or "Toolset" in msg or "not found" in msg or "blocks editor tools" in msg:
                print(f"{label} wait ({i}): {msg[:120]}", flush=True)
                time.sleep(8.0)
                continue
            raise
    raise RuntimeError(label + " retry timeout")


def main():
    r.ensure_editor()
    q._client = r.UnrealMcpClient(timeout=900)
    tb.ensure_watchdog()

    retry(lambda: q.run_py("import unreal\nu = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\nues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)\nif '/Game/Maps/L_GreylinePort' not in ues.get_editor_world().get_path_name():\n    u.load_level('/Game/Maps/L_GreylinePort')\n'LV_OK'"), "load_level")

    # 1) 6 张主视觉+画廊
    import apex_hero_shots
    apex_hero_shots.main()
    import apex_gallery_shots
    apex_gallery_shots.main()
    print("HERO_AND_GALLERY_DONE profile_sha=", profile_sha(), flush=True)

    # 2) 官方 12 用例 PIE 回归（复用当前编辑器）
    tb.ensure_watchdog()
    report = tb.RunReport("pie", tb.now_str())
    tb.run_pie(report)
    result = report.write()
    print("OFFICIAL_PIE_REPORT_DIR =", str(report.shots_dir.parent), flush=True)
    print("OFFICIAL_PIE_PASSED =", report.passed, f"({report.passed_count}/{len(report.cases)})", flush=True)
    for c in report.cases:
        print("  CASE:", c.get("name"), "PASS" if c.get("passed") else "FAIL", str(c.get("detail"))[:200], flush=True)
    print("FINAL_PROFILE_SHA =", profile_sha(), "MATCH_BASELINE =", profile_sha() == BASELINE_SHA, flush=True)
    print("ROUND4B_E2E_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
