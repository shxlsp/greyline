# -*- coding: utf-8 -*-
# 本文件拼接到 apex_style_overhaul.py 前缀之后执行，复用其 decor_box/decor_cyl/spawn_text/mat/TAG/level_sub 等


def dress_port_map_v2():
    load_ok = level_sub.load_level("/Game/Maps/L_GreylinePort")
    L("load L_GreylinePort: " + str(load_ok))
    removed = clean_old_style()
    L("cleaned old decor: " + str(removed))
    update_lighting("L_GreylinePort")

    m_dark = mat("M_SteelDark")
    m_glass = mat("M_GlassBlue")
    m_cyan = mat("M_ApexCyanGlow")
    m_orange = mat("M_ApexOrangeGlow")
    m_red = mat("M_ApexRedGlow")
    m_white = mat("M_ApexWhiteShell")

    font_obj = el.load_asset("/Engine/EngineFonts/Roboto.Roboto")
    text_mat = el.load_asset("/Engine/EngineMaterials/DefaultTextMaterialOpaque.DefaultTextMaterialOpaque")

    walls = []
    roofs = []
    ground_z = 0.0
    best_area = 0.0
    for a in e_lvl.get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        if comp is None:
            continue
        sm = comp.get_editor_property("static_mesh")
        if sm is None or sm.get_name() != "Cube":
            continue
        tags = a.get_editor_property("tags") or []
        if any(str(t) == TAG for t in tags):
            continue
        ox, oy, oz, ex, ey, ez = actor_aabb(a)
        if ez < 120.0 and ex * ey > best_area:
            best_area = ex * ey
            ground_z = oz + ez
        thick = min(ex, ey)
        long_e = max(ex, ey)
        lbl = a.get_actor_label()
        # 墙段（地面起算、厚 80cm 以内、高 3.4m~40m、长 3.6m~150m）
        if 170.0 <= ez <= 2000.0 and thick <= 80.0 and 180.0 <= long_e < 15000.0 and abs((oz - ez) - ground_z) < 120.0:
            rot = a.get_actor_rotation()
            if abs(rot.pitch) < 3.0 and abs(rot.roll) < 3.0:
                walls.append((a, ox, oy, oz - ez, ex, ey, ez, rot.yaw, lbl, thick))
        elif "Roof" in lbl and ex > 200.0 and ey > 200.0 and ex * ey > 180000.0:
            roofs.append((ox, oy, oz + ez, ex, ey))

    L("wall segments found: " + str(len(walls)) + " roof slabs: " + str(len(roofs)) + " ground_z=" + str(ground_z))

    names = ["GREYLINE", "SECTOR-04", "HAVOC LAB", "HARBOR 09", "DROP ZONE", "VANGUARD", "APEX SECTOR", "HELIOS", "TIDAL", "QUAY 12", "BASTION", "NEXUS"]
    sign_count = 0

    for wi, (a, ox, oy, z0, ex, ey, ez, yaw, lbl, thick_aabb) in enumerate(walls):
        loc_s = a.get_actor_scale3d()
        # get_actor_bounds 对未旋转墙段给的是精确 AABB；根据世界 AABB 长宽比确定墙朝向
        along_x = ex >= ey
        wyaw = 0.0 if along_x else 90.0
        wrad = math.radians(wyaw)
        ax_, ay_ = math.cos(wrad), math.sin(wrad)
        ox_, oy_ = -math.sin(wrad), math.cos(wrad)
        Lc = 2.0 * (ex if along_x else ey)
        Tc = 2.0 * (ey if along_x else ex)
        H = 2.0 * ez

        def wbox(sa, so, zc, al_m, th_m, h_m, m):
            wx = ox + ax_ * sa + ox_ * so
            wy = oy + ay_ * sa + oy_ * so
            return decor_box(unreal.Vector(wx, wy, zc), (al_m, th_m, h_m), m, yaw=wyaw, label="decor", collide=False, shadow=False)

        pil_h = (H + 30.0) / 100.0
        pil_w = max(0.50, (Tc + 26.0) / 100.0)
        # 1) 两端方钢立柱
        for s_end in (-(Lc * 0.5 - 28.0), (Lc * 0.5 - 28.0)):
            wbox(s_end, 0.0, z0 + H * 0.5, pil_w, pil_w, pil_h, m_dark)
        # 2) 顶压顶盖
        wbox(0.0, 0.0, z0 + H + 6.0, (Lc + 24.0) / 100.0, (Tc + 22.0) / 100.0, 0.16, m_dark)
        # 3) 两面腰部横带 + 霓虹灯槽 + 竖向灯条
        belt_z = z0 + min(340.0, H * 0.58)
        face_off = Tc * 0.5 + 4.0
        glow_m = m_cyan if (wi % 4 != 3) else m_orange
        for sgn in (-1.0, 1.0):
            so = sgn * face_off
            wbox(0.0, so, belt_z, max(0.3, (Lc - 80.0) / 100.0), 0.10, 0.14, m_dark)
            if wi % 3 != 2:
                wbox(0.0, so + sgn * 5.5, belt_z - 11.0, max(0.3, (Lc - 110.0) / 100.0), 0.03, 0.04, glow_m)
            for s_end in (-(Lc * 0.5 - 28.0), (Lc * 0.5 - 28.0)):
                wbox(s_end, so + sgn * (pil_w * 50.0 - 1.0), z0 + min(H - 40.0, H * 0.62), 0.11, 0.03, min(220.0, H * 0.36) / 100.0, glow_m)
        # 4) 高侧窗玻璃带 + 窗棂（高墙才加，绝对不挡一楼门洞）
        if H >= 760.0 and Lc >= 320.0:
            wz = z0 + min(H - 175.0, 585.0)
            span_cm = Lc - 100.0
            for sgn in (-1.0, 1.0):
                so = sgn * (Tc * 0.5 + 2.5)
                wbox(0.0, so, wz, span_cm / 100.0, 0.05, 1.45, m_glass)
                n_mull = max(1, int(span_cm // 320.0))
                for mi in range(n_mull + 1):
                    pos = -span_cm * 0.5 + mi * (span_cm / n_mull)
                    wbox(pos, so + sgn * 1.5, wz, 0.08, 0.09, 1.52, m_dark)
        # 5) 外墙大幅英文标牌
        if Lc >= 650.0 and H >= 650.0 and wi % 5 == 0 and sign_count < 34:
            st = names[sign_count % len(names)]
            s_rgb = (0.32, 0.92, 1.0) if sign_count % 3 != 1 else (1.0, 0.44, 0.16)
            bz = z0 + min(H - 110.0, 430.0)
            so = -(Tc * 0.5 + 10.0)
            bwx = ox + ox_ * so
            bwy = oy + oy_ * so
            decor_box(unreal.Vector(bwx, bwy, bz), ((min(Lc - 120.0, 920.0)) / 100.0, 0.16, 1.25), m_dark, yaw=wyaw, label="decor")
            out_nx, out_ny = -ox_, -oy_
            tyaw = math.degrees(math.atan2(out_ny, out_nx))
            tso = so - 11.0
            twx = ox + ox_ * tso
            twy = oy + oy_ * tso
            spawn_text(unreal.Vector(twx, twy, bz), unreal.Rotator(pitch=0.0, yaw=tyaw, roll=0.0),
                       st, 54.0, s_rgb, font_obj, text_mat)
            sign_count += 1

    # 6) 屋顶设备舱与信标
    for (rx, ry, rz, rex, rey) in roofs[:60]:
        ux0 = rx - rex * 0.25
        ux1 = rx + rex * 0.22
        decor_box(unreal.Vector(ux0, ry, rz + 75.0), (3.2, 2.2, 1.5), m_dark, label="decor")
        decor_box(unreal.Vector(ux0, ry, rz + 154.0), (2.2, 1.4, 0.10), m_cyan, label="decor")
        decor_cyl(unreal.Vector(ux1, ry, rz + 220.0), 0.18, 4.4, m_dark, label="decor")
        decor_cyl(unreal.Vector(ux1, ry, rz + 450.0), 0.28, 0.35, m_red, label="decor")

    # 7) 地面导引线
    wall_aabbs = [(ox - ex, oy - ey, ox + ex, oy + ey) for (_, ox, oy, _, ex, ey, _, _, _, _) in walls]

    def near_wall(x, y, pad):
        for (x0, y0, x1, y1) in wall_aabbs:
            if x0 - pad < x < x1 + pad and y0 - pad < y < y1 + pad:
                return True
        return False

    gz = ground_z + 2.4
    for gy in range(-15000, 16000, 950):
        for gx in (-6500.0, 0.0, 6500.0):
            if not near_wall(gx, gy, 140.0):
                decor_box(unreal.Vector(gx, gy, gz), (0.30, 4.8, 0.02), m_white, label="decor")
    for gx in range(-15000, 16000, 950):
        for gy in (-600.0, 6500.0):
            if not near_wall(gx, gy, 140.0):
                decor_box(unreal.Vector(gx, gy, gz), (4.8, 0.30, 0.02), m_orange, label="decor")

    # 8) 路灯信标柱
    lamp_pts = []
    for gy in range(-14000, 15000, 2600):
        for gx in (-2400.0, 2400.0, -9000.0, 9000.0):
            if not near_wall(gx, gy, 220.0):
                lamp_pts.append((gx, gy))
    for (lx, ly) in lamp_pts[:44]:
        decor_cyl(unreal.Vector(lx, ly, ground_z + 330.0), 0.14, 6.6, m_dark, label="decor")
        decor_box(unreal.Vector(lx, ly, ground_z + 670.0), (0.7, 0.7, 0.16), m_cyan, label="decor")
        decor_box(unreal.Vector(lx, ly, ground_z + 540.0), (0.32, 0.32, 0.04), m_cyan, label="decor")

    level_sub.save_current_level()
    L("port map saved. walls decorated=" + str(len(walls)) + " signs=" + str(sign_count) + " roofs=" + str(len(roofs[:60])) + " lamps=" + str(len(lamp_pts[:44])))
