# -*- coding: utf-8 -*-
"""Round B 官方 12 用例 PIE 回归（不调用旧 fix_wall_materials，保持本轮写实材质不动）。"""
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
sys.path.insert(0, str(ROOT / "tools"))

import run_apex_overhaul as r
import qa_lib as q
import test_bridge as tb

BASELINE_SHA = "44840550c655c6db7f9a12e588d2b0f7a7c49a8813b0435f396550cbd54dbf49"


def profile_sha():
    p = ROOT / "Saved" / "GreylineProfile.json"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"


def main():
    assert profile_sha() == BASELINE_SHA, "profile dirty before start: " + profile_sha()
    r.ensure_editor()
    q._client = r.UnrealMcpClient(timeout=900)
    tb.ensure_watchdog()
    report = tb.RunReport("pie", tb.now_str())
    tb.run_pie(report)
    report.write()
    print("OFFICIAL_PIE_REPORT_DIR =", str(report.shots_dir.parent), flush=True)
    print("OFFICIAL_PIE_PASSED =", report.passed, f"({report.passed_count}/{len(report.cases)})", flush=True)
    for c in report.cases:
        print("  CASE:", c.get("name"), "PASS" if c.get("passed") else "FAIL", str(c.get("detail"))[:260], flush=True)
    print("FINAL_PROFILE_SHA =", profile_sha(), "MATCH_BASELINE =", profile_sha() == BASELINE_SHA, flush=True)


if __name__ == "__main__":
    main()
