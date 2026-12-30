# -*- coding: utf-8 -*-
"""WO-1053: Build 40m x 40m Golden Beauty Corner (/Game/Maps/L_BeautyCorner)
- Imports Blender 5.2 hero assets (SM_W_M4A1, SM_AT_OPT_RED, SM_AT_MUZ_SUPP, arch kit, Obsidian armor)
- Maps every Blender material slot name to compiled M_Master_* MI instances (two-tone PBR + emissives!)
- Sun-only VSM dynamic shadows + golden coastal lookdev + locked exposure PPV
- Places SKM_Manny_Simple playing rifle idle + rigid socket Obsidian armor + AGreylineLobbyStageActor
"""
import os
import unreal

PROJ = unreal.Paths.project_dir()
FBX_ROOT = os.path.join(PROJ, "ArtGen", "FBX")
FBX_BC = os.path.join(FBX_ROOT, "BeautyCorner")

eal = unreal.EditorAssetLibrary
el = unreal.EditorLevelLibrary
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ue_sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

SLOT_MAT_PATHS = {
    "M_Gunmetal": "/Game/Materials/Master/MI_Weapon_Gunmetal",
    "M_AnodizedDark": "/Game/Materials/Master/MI_Weapon_Anodized",
    "M_TacFDE": "/Game/Materials/Master/MI_Weapon_FDE",
    "M_GripPolymer": "/Game/Materials/Master/MI_Weapon_Polymer",
    "M_ChromeBolt": "/Game/Materials/Master/MI_Weapon_Chrome",
    "M_ApexOrange": "/Game/Materials/Master/MI_Weapon_Orange",
    "M_OpticDark": "/Game/Materials/Master/MI_Weapon_Anodized",
    "M_OpticLensRed": "/Game/Materials/Master/M_Master_Optics_Lens",
    "M_SuppBody": "/Game/Materials/Master/MI_Weapon_Anodized",
    "M_SuppRing": "/Game/Materials/Master/MI_Weapon_Gunmetal",
    "M_Porcelain": "/Game/Materials/Master/MI_Trim_Porcelain",
    "M_DarkSteel": "/Game/Materials/Master/MI_Trim_DarkSteel",
    "M_HazardYel": "/Game/Materials/Master/MI_Trim_HazardYel",
    "M_ConcCool": "/Game/Materials/Master/MI_Trim_ConcCool",
    "M_BinWhite": "/Game/Materials/Master/MI_Bin_White",
    "M_BinDark": "/Game/Materials/Master/MI_Bin_Dark",
    "M_BinCyan": "/Game/Materials/Master/MI_Emissive_BinCyan",
    "M_ObsMatte": "/Game/Materials/Master/MI_Obs_Matte",
    "M_ObsSteel": "/Game/Materials/Master/MI_Obs_Steel",
    "M_ObsTeal": "/Game/Materials/Master/MI_Obs_Teal",
    "M_ObsVisorRed": "/Game/Materials/Master/MI_Emissive_VisorRed",
}

_MAT_CACHE = {}


def get_mat(path):
    if path not in _MAT_CACHE:
        _MAT_CACHE[path] = eal.load_asset(path)
    return _MAT_CACHE[path]


def apply_slot_materials(mesh_or_comp, fallback_path="/Game/Materials/Master/MI_Weapon_Gunmetal", is_static_mesh=False):
    if not mesh_or_comp:
        return
    if is_static_mesh:
        sm = mesh_or_comp
        slots = sm.get_editor_property("static_materials")
        changed = False
        for i, slot in enumerate(slots):
            sname = str(slot.material_slot_name)
            mpath = None
            for k, v in SLOT_MAT_PATHS.items():
                if sname == k or sname.startswith(k):
                    mpath = v
                    break
            mat = get_mat(mpath or fallback_path)
            if mat:
                sm.set_material(i, mat)
                changed = True
                unreal.log_warning(f"[MAT_SLOT] {sm.get_name()}[{i}] '{sname}' -> {mat.get_name()}")
        if not slots:
            unreal.log_warning(f"[MAT_SLOT] {sm.get_name()} has 0 static_materials!")
        if changed:
            eal.save_loaded_asset(sm)
    else:
        comp = mesh_or_comp
        sm = comp.get_editor_property("static_mesh")
        if not sm:
            return
        slots = sm.get_editor_property("static_materials")
        for i, slot in enumerate(slots):
            sname = str(slot.material_slot_name)
            mpath = None
            for k, v in SLOT_MAT_PATHS.items():
                if sname == k or sname.startswith(k):
                    mpath = v
                    break
            mat = get_mat(mpath or fallback_path)
            if mat:
                comp.set_material(i, mat)


def import_static_fbx(fbx_path, dst_dir, asset_name, fallback_mat="/Game/Materials/Master/MI_Weapon_Gunmetal"):
    eal.make_directory(dst_dir)
    dst_full = f"{dst_dir}/{asset_name}"
    opts = unreal.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = False
    opts.import_materials = False
    opts.import_as_skeletal = False
    sm_data = opts.static_mesh_import_data
    sm_data.combine_meshes = True
    sm_data.auto_generate_collision = True
    sm_data.import_uniform_scale = 1.0

    task = unreal.AssetImportTask()
    task.filename = fbx_path
    task.destination_path = dst_dir
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = opts
    asset_tools.import_asset_tasks([task])
    sm = eal.load_asset(dst_full)
    if sm:
        apply_slot_materials(sm, fallback_path=fallback_mat, is_static_mesh=True)
    return sm


def spawn_sm(mesh, loc, rot=(0, 0, 0), scale=(1, 1, 1), override_mat=None, label="SM", cast_shadow=True):
    a = el.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    c.set_static_mesh(mesh)
    if override_mat:
        for i in range(max(1, c.get_num_materials())):
            c.set_material(i, override_mat)
    else:
        apply_slot_materials(c, is_static_mesh=False)
    c.set_editor_property("cast_shadow", cast_shadow)
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.set_actor_label(label)
    return a


def build_lookdev_lighting():
    # Sun-only VSM dynamic shadow (RTX 4060 budget rule)
    sun = el.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 2000), unreal.Rotator(pitch=-26.0, yaw=46.0, roll=0.0))
    dc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    dc.set_mobility(unreal.ComponentMobility.MOVABLE)
    dc.set_editor_property("intensity", 5.8)
    dc.set_editor_property("light_color", unreal.Color(r=255, g=228, b=192, a=255))
    dc.set_editor_property("atmosphere_sun_light", True)
    dc.set_editor_property("cast_shadows", True)
    sun.set_actor_label("CoastalGoldenSun")

    el.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator())
    sky_l = el.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 600), unreal.Rotator())
    slc = sky_l.get_component_by_class(unreal.SkyLightComponent)
    slc.set_mobility(unreal.ComponentMobility.MOVABLE)
    slc.set_editor_property("real_time_capture", True)
    slc.set_editor_property("intensity", 1.15)
    slc.recapture_sky()

    fog = el.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0), unreal.Rotator())
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fc.set_editor_property("fog_density", 0.0022)
    fc.set_editor_property("start_distance", 3200.0)
    fc.set_editor_property("fog_height_falloff", 0.06)

    # Locked exposure PPV
    ppv = el.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 300), unreal.Rotator())
    ppv.set_editor_property("unbound", True)
    settings = ppv.get_editor_property("settings")
    settings.set_editor_property("override_auto_exposure_min_brightness", True)
    settings.set_editor_property("override_auto_exposure_max_brightness", True)
    settings.set_editor_property("auto_exposure_min_brightness", 0.85)
    settings.set_editor_property("auto_exposure_max_brightness", 1.25)
    settings.set_editor_property("override_bloom_intensity", True)
    settings.set_editor_property("bloom_intensity", 0.35)
    settings.set_editor_property("override_vignette_intensity", True)
    settings.set_editor_property("vignette_intensity", 0.20)
    ppv.set_editor_property("settings", settings)
    ppv.set_actor_label("ApexLookdevPPV")


def main():
    # 1. Import all M10.5 hero assets & bind multi-material slots on the StaticMesh assets themselves
    sm_m4a1 = import_static_fbx(os.path.join(FBX_ROOT, "SM_W_M4A1.fbx"), "/Game/Assets/Weapons", "SM_W_M4A1", "/Game/Materials/Master/MI_Weapon_Gunmetal")
    sm_red = import_static_fbx(os.path.join(FBX_ROOT, "SM_AT_OPT_RED.fbx"), "/Game/Assets/Attachments", "SM_AT_OPT_RED", "/Game/Materials/Master/MI_Weapon_Anodized")
    sm_supp = import_static_fbx(os.path.join(FBX_ROOT, "SM_AT_MUZ_SUPP.fbx"), "/Game/Assets/Attachments", "SM_AT_MUZ_SUPP", "/Game/Materials/Master/MI_Weapon_Anodized")

    sm_wall = import_static_fbx(os.path.join(FBX_BC, "SM_Kit_Wall_Trim4m.fbx"), "/Game/Assets/ArchKit", "SM_Kit_Wall_Trim4m", "/Game/Materials/Master/MI_Trim_Porcelain")
    sm_col = import_static_fbx(os.path.join(FBX_BC, "SM_Kit_Column_H.fbx"), "/Game/Assets/ArchKit", "SM_Kit_Column_H", "/Game/Materials/Master/MI_Trim_DarkSteel")
    sm_bar = import_static_fbx(os.path.join(FBX_BC, "SM_Kit_Barrier_Apex.fbx"), "/Game/Assets/ArchKit", "SM_Kit_Barrier_Apex", "/Game/Materials/Master/MI_Trim_ConcCool")
    sm_bin = import_static_fbx(os.path.join(FBX_BC, "SM_ApexSupplyBin.fbx"), "/Game/Assets/Props", "SM_ApexSupplyBin", "/Game/Materials/Master/MI_Bin_White")
    sm_zip = import_static_fbx(os.path.join(FBX_BC, "SM_ZipAnchor.fbx"), "/Game/Assets/ArchKit", "SM_ZipAnchor", "/Game/Materials/Master/MI_Trim_ApexOrange")

    sm_helm = import_static_fbx(os.path.join(FBX_BC, "SM_Armor_Obsidian_Helmet.fbx"), "/Game/Assets/Characters/Armor", "SM_Armor_Obsidian_Helmet", "/Game/Materials/Master/MI_Obs_Matte")
    sm_chest = import_static_fbx(os.path.join(FBX_BC, "SM_Armor_Obsidian_Chest.fbx"), "/Game/Assets/Characters/Armor", "SM_Armor_Obsidian_Chest", "/Game/Materials/Master/MI_Obs_Matte")
    sm_pauld = import_static_fbx(os.path.join(FBX_BC, "SM_Armor_Obsidian_Pauldron.fbx"), "/Game/Assets/Characters/Armor", "SM_Armor_Obsidian_Pauldron", "/Game/Materials/Master/MI_Obs_Matte")

    # 2. Cleanly create /Game/Maps/L_BeautyCorner (old .umap removed beforehand or save_map overwrites)
    eal.make_directory("/Game/Maps")
    ok_new = level_sub.new_level("/Game/Maps/L_BeautyCorner")
    if not ok_new:
        unreal.log_warning("[WO-1053] new_level returned False, using new_blank_map fallback.")
        unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    build_lookdev_lighting()

    m_asphalt = get_mat("/Game/Materials/Master/MI_Asphalt_Wet")
    m_orange = get_mat("/Game/Materials/Master/MI_Weapon_Orange")
    m_dark_steel = get_mat("/Game/Materials/Master/MI_Obs_Steel")
    m_obs_matte = get_mat("/Game/Materials/Master/MI_Obs_Matte")
    cube = eal.load_asset("/Engine/BasicShapes/Cube.Cube")

    # 40m x 40m fine-grain wet asphalt street base
    spawn_sm(cube, (0, 0, -25), scale=(40.0, 40.0, 0.5), override_mat=m_asphalt, label="Floor_Asphalt", cast_shadow=False)

    # Two-story corner facade (Apex 60/30/10: detailed industrial TrimSheet L1, clean matte porcelain L2!)
    m_porc_clean = get_mat("/Game/Materials/Master/MI_Trim_PorcelainClean")
    for i in range(6):
        x = -1000 + i * 400
        spawn_sm(sm_wall, (x, 1200, 0), rot=(0, 0, 0), label=f"Wall_N_L1_{i}")
        w2 = spawn_sm(sm_wall, (x, 1200, 450), rot=(0, 0, 0), label=f"Wall_N_L2_{i}")
        w2.get_component_by_class(unreal.StaticMeshComponent).set_material(0, m_porc_clean)
        if i % 2 == 0:
            spawn_sm(sm_col, (x - 200, 1148, 0), label=f"Col_N_L1_{i}")
            spawn_sm(sm_col, (x - 200, 1148, 450), label=f"Col_N_L2_{i}")
    for j in range(5):
        y = -600 + j * 400
        spawn_sm(sm_wall, (1200, y, 0), rot=(0, 90, 0), label=f"Wall_E_L1_{j}")
        w2 = spawn_sm(sm_wall, (1200, y, 450), rot=(0, 90, 0), label=f"Wall_E_L2_{j}")
        w2.get_component_by_class(unreal.StaticMeshComponent).set_material(0, m_porc_clean)
    spawn_sm(cube, (0, 1165, 922), scale=(24.0, 0.45, 0.36), override_mat=m_orange, label="TowerOrangeBand")

    # Apex street markings (crisp painted lane stripes using flat decal-like bars)
    for i in range(5):
        spawn_sm(cube, (-700 + i * 320, 120, 0.6), scale=(1.8, 0.14, 0.012), override_mat=get_mat("/Game/Materials/Master/MI_Trim_HazardYel"), label=f"LaneStripe_{i}", cast_shadow=False)

    # Props: barriers, Apex Supply Bin, Zipline Anchor (using multi-slot materials!)
    spawn_sm(sm_bar, (-360, 420, 0), rot=(0, 15, 0), label="Barrier_1")
    spawn_sm(sm_bar, (420, 260, 0), rot=(0, -28, 0), label="Barrier_2")
    spawn_sm(sm_bin, (-180, 760, 0), rot=(0, 180, 0), label="SupplyBin_Hero")
    spawn_sm(sm_zip, (720, 780, 0), rot=(0, -135, 0), label="ZipAnchor_Hero")

    # 3. Hero Obsidian PMC on UE5 SKM_Manny_Simple skeleton (standing idle pose + rigid socket armor)
    skm_manny = eal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
    idle_anim = eal.load_asset("/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS") or eal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")
    if skm_manny:
        # CRITICAL: Always pass keyword args to unreal.Rotator(pitch=..., yaw=..., roll=...)!
        pmc = el.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(160, 620, 0), unreal.Rotator(pitch=0.0, yaw=-118.0, roll=0.0))
        pmc.set_actor_label("Hero_Obsidian_PMC")
        skc = pmc.get_component_by_class(unreal.SkeletalMeshComponent)
        skc.set_mobility(unreal.ComponentMobility.MOVABLE)
        skc.set_skinned_asset_and_update(skm_manny)
        skc.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        for sidx in range(max(1, skc.get_num_materials())):
            skc.set_material(sidx, m_dark_steel if sidx == 1 else m_obs_matte)
        if idle_anim:
            skc.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            skc.set_animation(idle_anim)
            skc.set_position(0.0, False)

        # Attach Obsidian rigid armor cleanly using verified Manny actor-relative offsets (+Y forward)
        for sm, lbl, loc_off, rot_off, scl in (
            (sm_helm, "PMC_Helmet", (0.0, 0.0, 160.0), (0.0, 90.0, 0.0), (1.06, 1.06, 1.06)),
            (sm_chest, "PMC_Chest", (0.0, 2.0, 128.0), (0.0, 90.0, 0.0), (1.04, 1.06, 1.06)),
            (sm_pauld, "PMC_PauldL", (22.0, 0.0, 138.0), (0.0, 90.0, 0.0), (1.04, -1.04, 1.04)),
            (sm_pauld, "PMC_PauldR", (-22.0, 0.0, 138.0), (0.0, 90.0, 0.0), (1.04, 1.04, 1.04)),
        ):
            if sm:
                part = el.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(160, 620, 0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
                pc = part.get_component_by_class(unreal.StaticMeshComponent)
                pc.set_mobility(unreal.ComponentMobility.MOVABLE)
                pc.set_static_mesh(sm)
                apply_slot_materials(pc, fallback_path="/Game/Materials/Master/MI_Obs_Matte", is_static_mesh=False)
                pc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                part.set_actor_label(lbl)
                part.attach_to_actor(pmc, "", unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_RELATIVE, False)
                part.set_actor_relative_location(unreal.Vector(*loc_off), False, False)
                part.set_actor_relative_rotation(unreal.Rotator(pitch=rot_off[0], yaw=rot_off[1], roll=rot_off[2]), False, False)
                part.set_actor_scale3d(unreal.Vector(*scl))

    # 4. 3D Gunsmith turntable (AGreylineLobbyStageActor with two-tone M4A1 + Red Dot + Suppressor!)
    stage_cls = unreal.load_class(None, "/Script/Greyline.GreylineLobbyStageActor")
    if stage_cls:
        st = el.spawn_actor_from_class(stage_cls, unreal.Vector(-520, -240, 0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
        st.set_actor_label("Hero_M4A1_Turntable")
        st.set_turntable_weapon_mesh(sm_m4a1, sm_red, sm_supp)
        apply_slot_materials(st.get_editor_property("weapon_mesh_comp"), "/Game/Materials/Master/MI_Weapon_Gunmetal")
        apply_slot_materials(st.get_editor_property("optic_mesh_comp"), "/Game/Materials/Master/MI_Weapon_Anodized")
        apply_slot_materials(st.get_editor_property("muzzle_mesh_comp"), "/Game/Materials/Master/MI_Weapon_Anodized")
        st.toggle_preview_red_dot(True)
        st.toggle_preview_suppressor(True)

    # Pedestal under turntable so gun floats over an industrial stand instead of thin air
    spawn_sm(cube, (-520, -240, 42), scale=(0.86, 0.36, 0.84), override_mat=get_mat("/Game/Materials/Master/MI_Bin_Dark"), label="TurntablePedestal")
    spawn_sm(cube, (-520, -240, 86), scale=(0.90, 0.40, 0.04), override_mat=m_orange, label="TurntableTrimRing")

    ps = el.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -180, 110), unreal.Rotator(pitch=0.0, yaw=82.0, roll=0.0))
    ps.set_actor_label("BeautyStart")

    world = ue_sub.get_editor_world()
    saved = unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/Maps/L_BeautyCorner")
    unreal.log_warning(f"[WO-1053] L_BeautyCorner saved={saved}")


if __name__ == "__main__":
    main()
