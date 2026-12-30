# -*- coding: utf-8 -*-
"""Track B 商业资产包（Fab）零代码热替换校验脚本（WO-1002）。
检查 data/visual_registry.csv 中的 asset_key 对应 UE 资产是否存在，以及必选 SOCKET_* 是否齐全。
运行方式：在 UE 编辑器 Python 中运行。
"""
import csv, os
import unreal

PROJ_DIR = unreal.Paths.project_dir()
CSV_PATH = os.path.join(PROJ_DIR, "data", "visual_registry.csv")

REQ_SOCKETS = {
    "PROF_WEAPON_AR": ["SOCKET_Muzzle", "SOCKET_Optic", "SOCKET_Grip", "SOCKET_Mag", "SOCKET_Stock", "SOCKET_ShellEject", "SOCKET_LeftHandIK"],
    "PROF_WEAPON_SMG": ["SOCKET_Muzzle", "SOCKET_Optic", "SOCKET_Grip", "SOCKET_Mag", "SOCKET_Stock", "SOCKET_ShellEject", "SOCKET_LeftHandIK"],
    "PROF_WEAPON_SG": ["SOCKET_Muzzle", "SOCKET_Optic", "SOCKET_Grip", "SOCKET_Mag", "SOCKET_Stock", "SOCKET_ShellEject", "SOCKET_LeftHandIK"],
    "PROF_WEAPON_SR": ["SOCKET_Muzzle", "SOCKET_Optic", "SOCKET_Grip", "SOCKET_Mag", "SOCKET_Stock", "SOCKET_ShellEject", "SOCKET_LeftHandIK"],
    "PROF_WEAPON_HG": ["SOCKET_Muzzle", "SOCKET_Optic", "SOCKET_Grip", "SOCKET_Mag", "SOCKET_Stock", "SOCKET_ShellEject", "SOCKET_LeftHandIK"],
    "PROF_HUMANOID": ["head", "spine_03", "hand_r", "hand_l"],
}

def main():
    ok, missing_asset, missing_sock = 0, [], []
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            key = row["asset_key"]
            path = row["mesh_path"]
            prof = row["socket_profile"]
            asset = unreal.EditorAssetLibrary.load_asset(path)
            if not asset:
                missing_asset.append((key, path))
                continue
            reqs = REQ_SOCKETS.get(prof, [])
            if reqs and hasattr(asset, "find_socket"):
                for s in reqs:
                    if not asset.find_socket(s):
                        missing_sock.append((key, s))
            ok += 1
    unreal.log(f"[FAB_VERIFY] Loaded={ok}, MissingAssets={len(missing_asset)}, MissingSockets={len(missing_sock)}")
    for k, p in missing_asset:
        unreal.log_warning(f"[FAB_VERIFY] PENDING: {k} -> {p}")
    for k, s in missing_sock:
        unreal.log_error(f"[FAB_VERIFY] MISSING SOCKET: {k}.{s}")

if __name__ == "__main__":
    main()
