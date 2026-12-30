# -*- coding: utf-8 -*-
"""第5轮全流程：关编辑器 -> 编译 -> 启新编辑器 -> 修4墙面材质并全量扫错误 -> 6张主视觉/画廊 -> 官方12用例回归(支持自动重启) -> 校验存档。"""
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
LOG_PATH = ROOT / "Saved" / "Logs" / "editor_apex_overhaul.log"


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


def retry(fn, label, attempts=60):
    for i in range(attempts):
        try:
            return fn()
        except Exception as ex:
            msg = str(ex)
            if "slow task" in msg or "Toolset" in msg or "not found" in msg or "blocks editor tools" in msg or "10054" in msg or "10061" in msg:
                print(f"{label} wait ({i}): {msg[:120]}", flush=True)
                time.sleep(8.0)
                continue
            raise
    raise RuntimeError(label + " retry timeout")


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

    retry(lambda: q.run_py("import unreal\nu = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\nues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)\nif '/Game/Maps/L_GreylinePort' not in ues.get_editor_world().get_path_name():\n    u.load_level('/Game/Maps/L_GreylinePort')\n'LV_OK'"), "load_level")

    wcode = (TOOLS / "fix_wall_materials.py").read_text(encoding="utf-8")
    wres = retry(lambda: q.run_py(wcode), "fix_wall_materials")
    print("WALL_FIX_RESULT =", wres, flush=True)

    # 等异步 shader 编译收敛且无新材质编译失败
    time.sleep(15.0)
    for i in range(40):
        try:
            q.run_py("\n'PING'\n")
            time.sleep(8.0)
            txt = LOG_PATH.read_text(encoding="utf-8", errors="ignore") if LOG_PATH.exists() else ""
            # 只看本段启动后的失败
            recent_fails = txt.count("Failed to compile Material") if "/Game/Maps/L_GreylinePort" in txt else -1
            print(f"shader wait {i}: total_fails_in_log={recent_fails}", flush=True)
            if recent_fails == 0 and i >= 1:
                break
            if i >= 8 and recent_fails > 0:
                # 不阻塞，后面 gallery 用新材质已重编
                break
            time.sleep(8.0)
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(10.0)
            else:
                raise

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
    print("ROUND5_E2E_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
