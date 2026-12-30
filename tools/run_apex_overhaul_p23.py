# -*- coding: utf-8 -*-
"""只执行港口图和靶场图的装饰与光照（材质阶段已完成）。"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_apex_overhaul as r


def main():
    r.ensure_editor()
    r.q._client = r.UnrealMcpClient(timeout=600)
    src = Path(r"C:\project\engine\greyline\tools\apex_style_overhaul.py").read_text(encoding="utf-8")
    pre = src[:src.rfind("\nupgrade_materials()\ndress_port_map()")]
    body = "\ndress_port_map()\ndress_range_map()\nlevel_sub.load_level('/Game/Maps/L_GreylinePort')\n'P23_OK'\n"
    for i in range(40):
        try:
            t1 = time.time()
            res = r.q.run_py(pre + body)
            print("RESULT", round(time.time() - t1, 1), str(res)[:2000], flush=True)
            return
        except Exception as e:
            s = str(e)
            if "slow task" in s:
                print("slow task wait 12s", flush=True)
                time.sleep(12)
            else:
                raise


if __name__ == "__main__":
    main()
