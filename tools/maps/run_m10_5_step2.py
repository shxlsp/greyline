# -*- coding: utf-8 -*-
import os, sys, unreal
PROJ = unreal.Paths.project_dir()
for sub in ("tools/vfx", "tools/maps"):
    p = os.path.join(PROJ, sub)
    if p not in sys.path:
        sys.path.insert(0, p)
import build_niagara_m105
import build_beauty_corner

def main():
    build_niagara_m105.build_niagara_m105()
    build_beauty_corner.main()
    unreal.log_warning("[M10_5_STEP2] COMPLETE")

if __name__ == "__main__":
    main()
