# -*- coding: utf-8 -*-
"""关编辑器 -> 编译 C++ -> 拉起编辑器更新 4 个材质（玻璃/镜片/导轨强调/枪铁） -> 跑 3 张主视觉加拍。"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
TOOLS = ROOT / "tools"
PY = sys.executable
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r

MAT_SNIPPET = r"""
apply_base_pattern("M_GlassBlue", (0.035, 0.10, 0.17), 0.45, 0.24, mode="none", emissive=(0.008, 0.035, 0.06))
apply_base_pattern("M_ApexOpticLens", (0.05, 0.35, 0.50), 0.72, 0.12, mode="none", emissive=(0.04, 0.55, 0.85))
apply_base_pattern("M_RailAccent", (0.22, 0.25, 0.29), 0.82, 0.28, mode="none")
apply_base_pattern("M_GunMetal", (0.11, 0.13, 0.16), 0.68, 0.34, mode="none")
level_sub.load_level("/Game/Maps/L_GreylinePort")
'MAT_TUNE_OK'
"""


def run_cmd(args, timeout=300):
    print("RUN:", args, flush=True)
    p = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="ignore")
    print((p.stdout or "")[-2500:], flush=True)
    if p.returncode != 0:
        print("STDERR:", (p.stderr or "")[-1500:], flush=True)
        raise RuntimeError("command failed rc=" + str(p.returncode))


def main():
    # 1) 关闭当前编辑器，避免 DLL 占用
    try:
        run_cmd([PY, str(TOOLS / "close_editor_win.py")], timeout=60)
    except Exception as e:
        print("close_editor_win warn:", e, flush=True)
    time.sleep(4.0)
    for proc in ("CrashReportClientEditor.exe", "CrashReportClient.exe", "UnrealEditor.exe"):
        subprocess.run(["taskkill", "/F", "/IM", proc], capture_output=True)
    time.sleep(2.0)

    # 2) 编译 C++
    run_cmd([PY, str(TOOLS / "run_build.py")], timeout=420)

    # 3) 拉起编辑器并更新 4 个材质
    r.ensure_editor()
    r.q._client = r.UnrealMcpClient(timeout=900)
    src = (TOOLS / "apex_style_overhaul.py").read_text(encoding="utf-8")
    pre = src[:src.rfind("\nupgrade_materials()\ndress_port_map()")]
    for attempt in range(40):
        try:
            res = r.q.run_py(pre + MAT_SNIPPET)
            print("MAT_TUNE ->", res, flush=True)
            break
        except Exception as ex:
            if "slow task" in str(ex):
                print("slow task waiting 12s ...", flush=True)
                time.sleep(12.0)
                continue
            raise
    time.sleep(18.0)
    # 等材质编译空闲
    for i in range(30):
        try:
            r.q.run_py("\n'PING'\n")
            break
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(8.0)
                continue
            break

    # 4) 主视觉加拍
    import apex_hero_shots
    apex_hero_shots.main()
    print("ROUND2_HERO_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
