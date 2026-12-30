# -*- coding: utf-8 -*-
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_apex_overhaul as r


def main():
    r.ensure_editor()
    r.q._client = r.UnrealMcpClient(timeout=900)
    p1 = Path(r"C:\project\engine\greyline\tools\apex_style_overhaul.py").read_text(encoding="utf-8")
    pre = p1[:p1.rfind("\nupgrade_materials()\ndress_port_map()")]
    fn = Path(r"C:\project\engine\greyline\tools\apex_port_dress.py").read_text(encoding="utf-8")
    body = pre + "\n" + fn + "\n\ndress_port_map_v2()\n'DRESS_V2_OK'\n"
    for i in range(40):
        try:
            t1 = time.time()
            res = r.q.run_py(body)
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
