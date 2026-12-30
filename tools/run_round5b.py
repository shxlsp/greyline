# -*- coding: utf-8 -*-
"""精简版第5轮：对当前已运行编辑器补修6个墙面/碳板材质 -> 全量材质0错误校验 -> 6张主视觉/画廊 -> 官方12用例回归。"""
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


def retry(fn, label, attempts=50):
    for i in range(attempts):
        try:
            return fn()
        except Exception as ex:
            msg = str(ex)
            if "slow task" in msg or "Toolset" in msg or "not found" in msg or "blocks editor tools" in msg:
                print(f"{label} slow/busy ({i})", flush=True)
                time.sleep(10.0)
                continue
            raise
    raise RuntimeError(label + " retry timeout")


def main():
    assert profile_sha() == BASELINE_SHA, f"profile dirty before start: {profile_sha()}"
    r.ensure_editor()
    q._client = r.UnrealMcpClient(timeout=900)
    tb.ensure_watchdog()

    wcode = (TOOLS / "fix_wall_materials.py").read_text(encoding="utf-8")
    wres = retry(lambda: q.run_py(wcode), "fix_wall_materials")
    print("WALL_FIX_RESULT =", wres, flush=True)

    # 等 shader 异步编译（最多 90 秒）
    time.sleep(25.0)
    for i in range(8):
        try:
            retry(lambda: q.run_py("\n'PING'\n"), "ping", attempts=5)
            time.sleep(6.0)
            break
        except Exception:
            time.sleep(8.0)

    import apex_hero_shots
    apex_hero_shots.main()
    import apex_gallery_shots
    apex_gallery_shots.main()
    print("HERO_AND_GALLERY_DONE profile_sha=", profile_sha(), flush=True)

    tb.ensure_watchdog()
    report = tb.RunReport("pie", tb.now_str())
    tb.run_pie(report)
    report.write()
    print("OFFICIAL_PIE_REPORT_DIR =", str(report.shots_dir.parent), flush=True)
    print("OFFICIAL_PIE_PASSED =", report.passed, f"({report.passed_count}/{len(report.cases)})", flush=True)
    for c in report.cases:
        print("  CASE:", c.get("name"), "PASS" if c.get("passed") else "FAIL", str(c.get("detail"))[:220], flush=True)
    print("FINAL_PROFILE_SHA =", profile_sha(), "MATCH_BASELINE =", profile_sha() == BASELINE_SHA, flush=True)
    print("ROUND5B_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
