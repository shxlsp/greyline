# -*- coding: utf-8 -*-
"""确保编辑器打开 -> 安全原地修材质 -> 等 shader 编译干净 -> 拍 3 张主视觉 + 3 张画廊图。"""
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r
import qa_lib as q

LOG_PATH = ROOT / "Saved" / "Logs" / "editor_apex_overhaul.log"


def main():
    r.ensure_editor()
    q._client = r.UnrealMcpClient(timeout=900)

    # 确保主关卡加载且不在 PIE
    for _ in range(15):
        try:
            q.run_py("import unreal\nues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)\nw = ues.get_editor_world()\nu = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\nif '/Game/Maps/L_GreylinePort' not in w.get_path_name():\n    u.load_level('/Game/Maps/L_GreylinePort')\n'LV_OK'")
            break
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(10.0)
            else:
                raise

    before_lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").count("\n") if LOG_PATH.exists() else 0
    code = (TOOLS / "safe_fix_materials.py").read_text(encoding="utf-8")
    for _ in range(40):
        try:
            t0 = time.time()
            res = q.run_py(code)
            print("safe_fix_materials ->", str(res)[:1500], f"({time.time()-t0:.1f}s)", flush=True)
            break
        except Exception as ex:
            if "slow task" in str(ex):
                time.sleep(10.0)
                continue
            raise

    # 等异步 shader 编译完全结束且日志无新增材质编译失败
    time.sleep(25.0)
    for i in range(60):
        try:
            q.run_py("\n'PING'\n")
            time.sleep(10.0)
            lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()[before_lines:]
            fails = [l for l in lines if "Failed to compile Material" in l or "Assertion failed" in l]
            print(f"wait shader {i}: new_lines={len(lines)} fails={len(fails)}", flush=True)
            if len(fails) == 0 and i >= 2:
                break
            for f in fails[-3:]:
                print("  FAIL:", f[:220], flush=True)
            time.sleep(10.0)
        except Exception as ex:
            if "slow task" in str(ex):
                print("shader compiling slow task ...", flush=True)
                time.sleep(12.0)
                continue
            raise

    import apex_hero_shots
    apex_hero_shots.main()

    import apex_gallery_shots
    apex_gallery_shots.main()
    print("ALL_SAFE_FIX_AND_SHOTS_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
