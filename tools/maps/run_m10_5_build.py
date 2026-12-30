# -*- coding: utf-8 -*-
"""Run full M10.5 UE 5.9 asset build:
1. Rebuild 7 master PBR materials + 20 MIs (0 errors, 0 warnings)
2. Rebuild 5 UI materials + DA_GreylineUiTheme (0 errors, 0 warnings)
3. Template-clone /Game/VFX/NS_ArmorCrack_Tier
4. Build & save /Game/Maps/L_BeautyCorner cleanly
"""
import os
import sys
import unreal

PROJ = unreal.Paths.project_dir()
for sub in ("tools/materials", "tools/ui", "tools/vfx", "tools/maps"):
    p = os.path.join(PROJ, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import build_master_materials
import build_ui_materials
import build_niagara_m105
import build_beauty_corner


def main():
    build_master_materials.build_all()
    build_ui_materials.build_ui_materials()
    build_niagara_m105.build_niagara_m105()
    build_beauty_corner.main()
    unreal.log("[M10_5_BUILD] ALL DONE!")


if __name__ == "__main__":
    main()
