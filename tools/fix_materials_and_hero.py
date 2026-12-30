# -*- coding: utf-8 -*-
"""修复材质（WorldPosition float3 -> Noise）并重编译，确认 0 材质编译失败，再跑 3 张主视觉加拍。"""
import sys
import time
from pathlib import Path

TOOLS = Path(r"C:\project\engine\greyline\tools")
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r

LOG_PATH = Path(r"C:\project\engine\greyline\Saved\Logs\editor_apex_overhaul.log")


def main():
    if LOG_PATH.exists():
        try:
            LOG_PATH.unlink()
        except Exception as e:
            print("unlink log warn", e, flush=True)
    r.ensure_editor()
    r.q._client = r.UnrealMcpClient(timeout=900)

    src = Path(r"C:\project\engine\greyline\tools\apex_style_overhaul.py").read_text(encoding="utf-8")
    pre = src[:src.rfind("\nupgrade_materials()\ndress_port_map()")]

    for attempt in range(40):
        try:
            t0 = time.time()
            res = r.q.run_py(pre + "\nupgrade_materials()\n'MAT_FIX_OK'\n")
            print("upgrade_materials ->", res, f"({time.time()-t0:.1f}s)", flush=True)
            break
        except Exception as ex:
            if "slow task" in str(ex):
                print("slow task waiting 12s ...", flush=True)
                time.sleep(12.0)
                continue
            raise
    else:
        raise RuntimeError("upgrade_materials never ran")

    # 等异步 shader 编译完成（最多等 5 分钟，每次 ping 验证编辑器不忙）
    for i in range(30):
        time.sleep(10.0)
        try:
            p = r.q.run_py("\n1 + 1\n")
            print(f"editor responsive after {(i+1)*10}s, ping={p}", flush=True)
            break
        except Exception as ex:
            if "slow task" in str(ex):
                print("still compiling shaders ...", flush=True)
                continue
            raise

    # 切回港口图触发材质使用并确认没有新失败
    try:
        r.q.run_py("level_sub.load_level('/Game/Maps/L_GreylinePort')\n'LOADED'\n" if False else
                   "import unreal\nunreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Maps/L_GreylinePort')\n'LOADED'\n")
    except Exception as e:
        print("load level warn", e, flush=True)
    time.sleep(15.0)
    txt = LOG_PATH.read_text(encoding="utf-8", errors="ignore") if LOG_PATH.exists() else ""
    fails = [l for l in txt.splitlines() if "Failed to compile Material" in l]
    print("FAILED_MATERIAL_LINES =", len(fails), flush=True)
    for f in fails[:15]:
        print("  FAIL:", f[:200], flush=True)

    import apex_hero_shots
    apex_hero_shots.main()
    print("HERO_SHOTS_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
