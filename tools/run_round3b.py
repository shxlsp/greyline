# -*- coding: utf-8 -*-
"""对已开启的 MCP 编辑器执行干净材质重建 + 等待 shader 编译 + 拍 3 张主视觉。"""
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\project\engine\greyline")
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import run_apex_overhaul as r

LOG_PATH = ROOT / "Saved" / "Logs" / "editor_apex_overhaul.log"


def main():
    r.q._client = r.UnrealMcpClient(timeout=900)
    # 确认世界关卡
    r.q.run_py("import unreal\nu = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\nues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)\nif ues.get_editor_world().get_path_name().split('.')[0] != '/Game/Maps/L_GreylinePort':\n    u.load_level('/Game/Maps/L_GreylinePort')\n'LEVEL_OK'")

    code = (TOOLS / "clean_material_rebuild.py").read_text(encoding="utf-8")
    for attempt in range(60):
        try:
            t0 = time.time()
            res = r.q.run_py(code)
            print("clean_material_rebuild ->", res, f"({time.time()-t0:.1f}s)", flush=True)
            break
        except Exception as ex:
            if "slow task" in str(ex):
                print("slow task waiting 12s ...", flush=True)
                time.sleep(12.0)
                continue
            raise
    else:
        raise RuntimeError("clean_material_rebuild never executed")

    log_lines_before = LOG_PATH.read_text(encoding="utf-8", errors="ignore").count("\n") if LOG_PATH.exists() else 0
    time.sleep(20.0)
    for i in range(50):
        try:
            r.q.run_py("\n'PING'\n")
            txt = LOG_PATH.read_text(encoding="utf-8", errors="ignore")
            new_lines = txt.splitlines()[log_lines_before:]
            new_fails = [l for l in new_lines if "Failed to compile Material" in l]
            print(f"settle check {i}: new_lines={len(new_lines)} new_fails={len(new_fails)}", flush=True)
            if len(new_fails) == 0 and len(new_lines) > 0:
                # 再确认 10 秒无新报错
                time.sleep(10.0)
                txt2 = LOG_PATH.read_text(encoding="utf-8", errors="ignore")
                nf2 = [l for l in txt2.splitlines()[log_lines_before:] if "Failed to compile Material" in l]
                if len(nf2) == 0:
                    print("SHADER_COMPILE_CLEAN_OK", flush=True)
                    break
            else:
                for f in new_fails[-3:]:
                    print("  FAIL:", f[:200], flush=True)
            time.sleep(10.0)
        except Exception as ex:
            if "slow task" in str(ex):
                print("compiling shaders ...", flush=True)
                time.sleep(10.0)
                continue
            raise

    # 核验玻璃材质金属度/粗糙度/自发光引脚确实接的是新节点
    chk = r.q.run_py(r"""
import unreal
ml = unreal.MaterialEditingLibrary
m = unreal.EditorAssetLibrary.load_asset('/Game/Materials/M_GlassBlue.M_GlassBlue')
out = {}
for p, k in [(unreal.MaterialProperty.MP_METALLIC,'metallic'),(unreal.MaterialProperty.MP_ROUGHNESS,'roughness'),(unreal.MaterialProperty.MP_EMISSIVE_COLOR,'emissive')]:
    n = ml.get_material_property_input_node(m, p)
    out[k] = (n.get_class().get_name() if n else 'None', round(ml.get_material_default_scalar_parameter_value(m,'Metallic'),3) if k=='metallic' else '')
{'glass_verify': out, 'm_val': ml.get_material_default_scalar_parameter_value(m,'Metallic'), 'r_val': ml.get_material_default_scalar_parameter_value(m,'Roughness')}
""")
    print("GLASS_VERIFY:", chk, flush=True)

    import apex_hero_shots
    apex_hero_shots.main()
    print("ROUND3B_HERO_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
