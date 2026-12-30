# -*- coding: utf-8 -*-
"""WO-1052: Template-clone Niagara armor crack burst VFX (/Game/VFX/NS_ArmorCrack_Tier)."""
import unreal

eal = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
VFX_DIR = "/Game/VFX"
DST_NAME = "NS_ArmorCrack_Tier"
DST = f"{VFX_DIR}/{DST_NAME}"
CANDIDATES = [
    "/Niagara/DefaultAssets/Templates/Systems/RadialBurst",
    "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst",
    "/Niagara/DefaultAssets/Templates/Systems/SimpleExplosion",
    "/Niagara/DefaultAssets/DefaultSystem",
]


def build_niagara_m105():
    eal.make_directory(VFX_DIR)
    if eal.does_asset_exist(DST):
        ns = eal.load_asset(DST)
        unreal.log_warning(f"[WO-1052] Existing {DST} loaded: {bool(ns)}")
        return bool(ns)
    src_obj = None
    for cand in CANDIDATES:
        obj = unreal.load_asset(cand)
        if obj:
            src_obj = obj
            unreal.log_warning(f"[WO-1052] Loaded Niagara template: {cand}")
            break
    if not src_obj:
        # Fallback: scan /Niagara via AssetRegistry
        ar = unreal.AssetRegistryHelpers.get_asset_registry()
        for ad in ar.get_assets_by_path("/Niagara/DefaultAssets/Templates/Systems", recursive=True):
            obj = ad.get_asset()
            if obj:
                src_obj = obj
                unreal.log_warning(f"[WO-1052] Registry template: {ad.package_name}")
                break
    if not src_obj:
        unreal.log_error("[WO-1052] No engine Niagara template found!")
        return False
    ns = asset_tools.duplicate_asset(DST_NAME, VFX_DIR, src_obj)
    if not ns:
        unreal.log_error(f"[WO-1052] duplicate_asset failed for {DST}")
        return False
    eal.save_loaded_asset(ns)
    unreal.log_warning(f"[WO-1052] Cloned Niagara system saved to {DST}")
    return True


if __name__ == "__main__":
    build_niagara_m105()
