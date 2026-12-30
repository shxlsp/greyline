# -*- coding: utf-8 -*-
"""生成去方块感的写实科幻 OBJ 部件网格。
所有几何在目标 UE 局部空间设计：X=前方（枪口/面朝方向），Y=右，Z=上，单位厘米。
支持按 UE 探针实测的 OBJ->UE 轴变换矩阵 A 反变换写文件，确保导入后轴向与尺寸精确。
"""
import json, math, os, sys

OUT_DIR = r"C:\project\engine\greyline\ArtGen\Meshes"
os.makedirs(OUT_DIR, exist_ok=True)


def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(vdot(a, a))
def vnorm(a):
    l = vlen(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 0.0, 1.0)


def mat_mul_vec(m, v):
    return tuple(sum(m[i][j] * v[j] for j in range(3)) for i in range(3))


def mat_inv3(m):
    # 仅处理正交/置换缩放矩阵（探针矩阵为正交带符号置换）
    # 通用 3x3 逆
    det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
           - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
           + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    inv = [
        [(m[1][1] * m[2][2] - m[1][2] * m[2][1]) / det, (m[0][2] * m[2][1] - m[0][1] * m[2][2]) / det, (m[0][1] * m[1][2] - m[0][2] * m[1][1]) / det],
        [(m[1][2] * m[2][0] - m[1][0] * m[2][2]) / det, (m[0][0] * m[2][2] - m[0][2] * m[2][0]) / det, (m[0][2] * m[1][0] - m[0][0] * m[1][2]) / det],
        [(m[1][0] * m[2][1] - m[1][1] * m[2][0]) / det, (m[0][1] * m[2][0] - m[0][0] * m[2][1]) / det, (m[0][0] * m[1][1] - m[0][1] * m[1][0]) / det],
    ]
    return inv


class Mesh:
    def __init__(self):
        self.verts = []
        self.faces = []  # (idx_tuple, hint_tuple, uv_mode)

    def add_vert(self, p):
        self.verts.append(tuple(float(c) for c in p))
        return len(self.verts) - 1

    def add_face(self, idxs, hint, uv_mode="auto"):
        if len(idxs) >= 3:
            self.faces.append((tuple(idxs), hint, uv_mode))

    def add_shell_loft_x(self, stations, cap=True, uv_scale=0.04):
        """stations: list of (x, [(y,z), ...]) 每个环 N 个点且顺序一致"""
        n = len(stations[0][1])
        rings = []
        for x, yz in stations:
            ring = [self.add_vert((x, y, z)) for (y, z) in yz]
            rings.append((x, ring, yz))
        for k in range(len(rings) - 1):
            x0, r0, yz0 = rings[k]
            x1, r1, yz1 = rings[k + 1]
            for j in range(n):
                j2 = (j + 1) % n
                ymid = (yz0[j][0] + yz0[j2][0] + yz1[j][0] + yz1[j2][0]) * 0.25
                zmid = (yz0[j][1] + yz0[j2][1] + yz1[j][1] + yz1[j2][1]) * 0.25
                hint = (0.0, ymid, zmid)
                # 按轴心偏移修正外法线：沿 X 放样外法线垂直于侧面，粗略给径向足够用于绕序判定
                self.add_face((r0[j], r0[j2], r1[j2], r1[j]), hint, "cyl_x")
        if cap:
            for end_i, hint in ((0, (-1.0, 0, 0)), (-1, (1.0, 0, 0))):
                x, ring, yz = rings[end_i]
                self.add_face(ring, hint, "end_x")

    def add_lathe_z(self, profile, segs=24, center=(0.0, 0.0), cap_bottom=True, cap_top=True, zlift=None):
        """profile: [(z, r), ...] 从下到上；环点 (cx + r cos a, cy + r sin a, z + lift(a))"""
        cx, cy = center
        rings = []
        for z, r in profile:
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                lift = zlift(a) if zlift else 0.0
                ring.append(self.add_vert((cx + r * math.cos(a), cy + r * math.sin(a), z + lift)))
            rings.append((z, r, ring))
        for k in range(len(rings) - 1):
            z0, r0, ring0 = rings[k]
            z1, r1, ring1 = rings[k + 1]
            dr = r1 - r0
            dz = max(1e-4, z1 - z0)
            for s in range(segs):
                s2 = (s + 1) % segs
                a_mid = 2.0 * math.pi * (s + 0.5) / segs
                hint = (dz * math.cos(a_mid), dz * math.sin(a_mid), -dr)
                self.add_face((ring0[s], ring0[s2], ring1[s2], ring1[s]), hint, "cyl_z")
        if cap_bottom and profile[0][1] > 0.2:
            self.add_face(list(reversed(rings[0][2])), (0, 0, -1), "cap_z")
        if cap_top and profile[-1][1] > 0.2:
            self.add_face(rings[-1][2], (0, 0, 1), "cap_z")

    def add_lathe_x(self, profile, segs=28, center=(0.0, 0.0), cap_start=True, cap_end=True):
        """profile: [(x, r), ...] 沿 X 从前? 从 x 小到大；环点 (x, cy + r cos a, cz + r sin a)"""
        cy, cz = center
        rings = []
        for x, r in profile:
            ring = [self.add_vert((x, cy + r * math.cos(2.0 * math.pi * s / segs), cz + r * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)]
            rings.append((x, r, ring))
        for k in range(len(rings) - 1):
            x0, r0, ring0 = rings[k]
            x1, r1, ring1 = rings[k + 1]
            dr = r1 - r0
            dx = max(1e-4, x1 - x0)
            for s in range(segs):
                s2 = (s + 1) % segs
                am = 2.0 * math.pi * (s + 0.5) / segs
                hint = (-dr, dx * math.cos(am), dx * math.sin(am))
                self.add_face((ring0[s], ring0[s2], ring1[s2], ring1[s]), hint, "cyl_x")
        if cap_start:
            self.add_face(rings[0][2], (-1, 0, 0), "cap_x")
        if cap_end:
            self.add_face(rings[-1][2], (1, 0, 0), "cap_x")

    def add_bevel_box(self, x0, x1, y0, y1, z0, z1, c=1.0):
        """12 棱全倒角长方体（截面放样+两端内缩）"""
        cx = (x0 + x1) * 0.5
        cy = (y0 + y1) * 0.5
        cz = (z0 + z1) * 0.5
        hx = (x1 - x0) * 0.5
        hy = (y1 - y0) * 0.5
        hz = (z1 - z0) * 0.5
        c = min(c, hx * 0.45, hy * 0.45, hz * 0.45)
        def ring(hy_v, hz_v, cv):
            return chamfer2d(hy_v, hz_v, max(0.02, cv), cy, cz)
        stations = [
            (x0, ring(hy - c, hz - c, c * 0.35)),
            (x0 + c, ring(hy, hz, c)),
            (x1 - c, ring(hy, hz, c)),
            (x1, ring(hy - c, hz - c, c * 0.35)),
        ]
        self.add_shell_loft_x(stations, cap=True)
        # 修正外法线 hint 与 mesh 中心一致（add_shell_loft_x 用截面中心作 hint 对 x0/x1 端帽已给 ±X）

    def add_curved_arc_shell_xz(self, cx, cy, r_out, thick, phi0_deg, phi1_deg, z0, z1, segs=14, extra_offset=0.0, rx_out=None):
        """绕 Z 轴的椭圆/圆弧装甲壳：角度从 +X 起逆时针，phi 单位度；rx_out 可单独指定 X 半径"""
        ro = r_out + extra_offset
        ri = r_out - thick + extra_offset
        rox = (rx_out if rx_out is not None else r_out) + extra_offset
        rix = rox - thick
        outer_rings = []
        inner_rings = []
        for z in (z0, z1):
            orow, irow = [], []
            for s in range(segs + 1):
                phi = math.radians(phi0_deg + (phi1_deg - phi0_deg) * s / segs)
                orow.append(self.add_vert((cx + rox * math.cos(phi), cy + ro * math.sin(phi), z)))
                irow.append(self.add_vert((cx + rix * math.cos(phi), cy + ri * math.sin(phi), z)))
            outer_rings.append(orow)
            inner_rings.append(irow)
        ob, ot = outer_rings[0], outer_rings[1]
        ib, it = inner_rings[0], inner_rings[1]
        for s in range(segs):
            am = math.radians(phi0_deg + (phi1_deg - phi0_deg) * (s + 0.5) / segs)
            rdir = (math.cos(am) * (r_out / max(1e-3, (rx_out or r_out))), math.sin(am), 0.0)
            self.add_face((ob[s], ob[s + 1], ot[s + 1], ot[s]), rdir)
            self.add_face((ib[s], it[s], it[s + 1], ib[s + 1]), vmul(rdir, -1.0))
        for s in range(segs):
            self.add_face((ot[s], ot[s + 1], it[s + 1], it[s]), (0, 0, 1))
            self.add_face((ob[s], ib[s], ib[s + 1], ob[s + 1]), (0, 0, -1))
        self.add_face((ob[0], ot[0], it[0], ib[0]), (-math.sin(math.radians(phi0_deg)), math.cos(math.radians(phi0_deg)), 0.0))
        self.add_face((ob[-1], ib[-1], it[-1], ot[-1]), (math.sin(math.radians(phi1_deg)), -math.cos(math.radians(phi1_deg)), 0.0))

    def export_obj(self, name, path, invA):
        # 变换到 OBJ 坐标空间
        overts = [mat_mul_vec(invA, v) for v in self.verts]
        # 面法线与绕序在 OBJ 空间计算并确保与外法线 hint 同向
        face_data = []
        v_adj = [[] for _ in self.verts]
        for fi, (idxs, hint_ue, uv_mode) in enumerate(self.faces):
            hint_o = mat_mul_vec(invA, hint_ue)
            p0 = overts[idxs[0]]
            n = (0.0, 0.0, 0.0)
            for k in range(1, len(idxs) - 1):
                n = vadd(n, vcross(vsub(overts[idxs[k]], p0), vsub(overts[idxs[k + 1]], p0)))
            if vlen(n) < 1e-7:
                continue
            n = vnorm(n)
            if vdot(n, hint_o) < 0:
                idxs = tuple(reversed(idxs))
                n = vmul(n, -1.0)
            face_data.append((idxs, n, hint_o, uv_mode))
            for vi in idxs:
                v_adj[vi].append((fi, n))

        # 顶点法线（按 38° 折角分组平滑）
        v_normals = {}
        for fi, (idxs, n, hint_o, uv_mode) in enumerate(face_data):
            for vi in idxs:
                acc = (0.0, 0.0, 0.0)
                for fj, nf in v_adj[vi]:
                    if vdot(n, nf) >= math.cos(math.radians(38.0)):
                        acc = vadd(acc, nf)
                v_normals[(fi, vi)] = vnorm(acc)

        # UV 按面类型简单投影（cm -> UV 尺度）
        lines = ["o " + name]
        for x, y, z in overts:
            lines.append("v %.4f %.4f %.4f" % (x, y, z))
        vt_list = []
        vn_list = []
        f_lines = []
        for fi, (idxs, n, hint_o, uv_mode) in enumerate(face_data):
            ref = []
            for vi in idxs:
                vx, vy, vz = self.verts[vi]  # 用 UE 空间算 UV，纹理投影直观稳定
                if uv_mode in ("cyl_x", "cap_x"):
                    u = vx * 0.05
                    v = (vy + vz) * 0.05
                elif uv_mode in ("cyl_z", "cap_z"):
                    u = (vx + vy) * 0.05
                    v = vz * 0.05
                else:
                    # 按法线主方向选平面投影
                    ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
                    if ax >= ay and ax >= az:
                        u, v = vy * 0.04, vz * 0.04
                    elif ay >= ax and ay >= az:
                        u, v = vx * 0.04, vz * 0.04
                    else:
                        u, v = vx * 0.04, vy * 0.04
                vt_list.append((u, v))
                nx, ny, nz = v_normals[(fi, vi)]
                vn_list.append((nx, ny, nz))
                ref.append(len(vt_list))
            # 重映射 f 索引
            corner_strs = []
            for k, vi in enumerate(idxs):
                tidx = fi * 0 + 0  # placeholder replaced below
            f_lines.append(None)
            # 暂存 (idxs, start_offset)
            f_lines[-1] = (idxs, len(vt_list) - len(idxs))
        # 重写 f 行（vn 与 vt 同序号）
        out_f = []
        for item in f_lines:
            idxs, start = item
            parts = []
            for k, vi in enumerate(idxs):
                num = start + k + 1  # vt/vn 全局 1-based 顺序恰好按面追加顺序
                # 注意 vt_list 按面逐角追加，start 即该面第一个角的 0-based 位置
                parts.append("%d/%d/%d" % (vi + 1, num, num))
            out_f.append("f " + " ".join(parts))
        for u, v in vt_list:
            lines.append("vt %.5f %.5f" % (u, v))
        for nx, ny, nz in vn_list:
            lines.append("vn %.4f %.4f %.4f" % (nx, ny, nz))
        lines.extend(out_f)
        with open(path, "w", encoding="ascii") as f:
            f.write("\n".join(lines) + "\n")


def chamfer2d(hw, hh, c, cu=0.0, cv=0.0):
    """YZ 或 2D 平面倒角矩形 8 点（u 对应 Y 或 X，v 对应 Z）"""
    c = min(c, hw * 0.8, hh * 0.8)
    return [
        (cu - hw + c, cv - hh), (cu + hw - c, cv - hh),
        (cu + hw, cv - hh + c), (cu + hw, cv + hh - c),
        (cu + hw - c, cv + hh), (cu - hw + c, cv + hh),
        (cu - hw, cv + hh - c), (cu - hw, cv - hh + c),
    ]


def taper_ring_yz(wb, wt, zb, zt, c):
    # 与 chamfer2d 严格同拓扑索引顺序（0..7 一一对应）
    return [
        (-wb + c, zb), (wb - c, zb), (wb, zb + c), (wt, zt - c),
        (wt - c, zt), (-wt + c, zt), (-wt, zt - c), (-wb, zb + c),
    ]


# ==================== 具体模型构建（全部在目标 UE 空间设计） ====================

def build_chamfer_cube():
    m = Mesh()
    m.add_bevel_box(-50, 50, -50, 50, -50, 50, c=8.0)
    return m


def build_ar_receiver():
    """枪机匣（含下机匣弹匣井轮廓、上机匣倒角、皮卡汀尼顶轨 Z 顶面 4.4cm），放在 (0,0,0)"""
    m = Mesh()
    stations = []
    for x, hy, hz, cz, c in [
        (-12.2, 1.85, 2.5, 0.7, 0.45),
        (-10.0, 2.05, 3.1, 0.5, 0.55),
        (-5.0, 2.25, 3.6, 0.1, 0.6),
        (4.5, 2.20, 3.5, 0.2, 0.6),
        (10.5, 2.05, 3.2, 0.4, 0.5),
        (12.6, 1.95, 3.0, 0.4, 0.45),
    ]:
        stations.append((x, chamfer2d(hy, hz, c, 0.0, cz)))
    m.add_shell_loft_x(stations, cap=True)
    # 弹匣井前斜下凸台（内置弹匣上段）
    m.add_bevel_box(-3.8, 4.8, -1.9, 1.9, -6.2, -2.5, c=0.5)
    # 顶部皮卡汀尼导轨基座：顶面精确 Z = 4.4
    m.add_bevel_box(-11.0, 12.5, -1.45, 1.45, 3.1, 4.4, c=0.25)
    # 导轨槽齿（7 段低矮凸齿）
    for i in range(8):
        x0 = -10.4 + i * 2.9
        m.add_bevel_box(x0, x0 + 1.6, -1.42, 1.42, 4.2, 4.45, c=0.08)
    # 拉机柄座与弹壳偏流凸台
    m.add_bevel_box(-9.5, -3.0, 1.8, 2.65, 1.2, 2.4, c=0.25)
    m.add_bevel_box(-12.8, -8.5, -1.2, 1.2, 2.6, 3.6, c=0.25)  # 拉机柄
    return m


def build_ar_handguard():
    """自由浮置护木：局部 X[-11,+11]，中心 Z=0（放置于 Z=0.4），顶轨延至局部 Z=4.0（世界 4.4）"""
    m = Mesh()
    stations = [
        (-11.0, chamfer2d(2.15, 2.1, 0.65, 0.0, 0.2)),
        (-10.2, chamfer2d(2.3, 2.25, 0.75, 0.0, 0.2)),
        (10.2, chamfer2d(2.2, 2.15, 0.75, 0.0, 0.2)),
        (11.0, chamfer2d(2.05, 2.0, 0.65, 0.0, 0.2)),
    ]
    m.add_shell_loft_x(stations, cap=True)
    # 顶部导轨脊（局部 Z 1.8..4.0 → 世界 Z 2.2..4.4）
    m.add_bevel_box(-11.0, 11.0, -1.38, 1.38, 1.9, 4.0, c=0.22)
    # 两侧 M-LOK 导轨凸条分节（营造散热槽与结构分段，而非一块光板）
    for i in range(5):
        x0 = -9.8 + i * 4.1
        m.add_bevel_box(x0, x0 + 2.7, -2.48, -2.15, -0.3, 0.9, c=0.18)
        m.add_bevel_box(x0, x0 + 2.7, 2.15, 2.48, -0.3, 0.9, c=0.18)
    # 底部小段附件轨
    m.add_bevel_box(-8.0, 7.0, -1.2, 1.2, -2.5, -1.7, c=0.2)
    return m


def build_ar_stock():
    """人体工学后托：局部 X[-7.5, +7.5]（放置于 X=-19.5 → 覆盖 -27..-12），带贴腮与斜底板"""
    m = Mesh()
    stations = []
    for x, hy, ztop, zbot in [
        (-7.5, 1.95, 2.6, -5.2),
        (-6.6, 2.1, 3.0, -5.4),
        (-1.0, 2.05, 3.2, -3.4),
        (5.5, 1.85, 2.8, -2.6),
        (7.5, 1.6, 2.0, -1.6),
    ]:
        hz = (ztop - zbot) * 0.5
        cz = (ztop + zbot) * 0.5
        stations.append((x, chamfer2d(hy, hz, 0.65, 0.0, cz)))
    m.add_shell_loft_x(stations, cap=True)
    # 托垫橡胶尾板（深防滑纹）与缓冲管连接环
    m.add_bevel_box(-8.0, -7.2, -1.85, 1.85, -5.5, 2.8, c=0.35)
    m.add_lathe_x([(6.0, 1.4), (10.0, 1.35)], segs=20, center=(0.0, 0.4))
    return m


def build_curved_mag():
    """弧形弹匣：原点为弹匣顶入口 (0,0,0)，向下延伸至 Z=-10.8cm，向前微弧"""
    m = Mesh()
    stations = []
    for i in range(10):
        t = i / 9.0
        z = -t * 10.8
        cx = 1.9 * t * t
        extra = 0.0
        if t < 0.14: extra = 0.22 * (1.0 - t / 0.14)
        elif t > 0.88: extra = 0.32 * ((t - 0.88) / 0.12)
        stations.append((z, [(cx + u, v) for (u, v) in chamfer2d(2.7 + extra, 1.32 + extra * 0.7, 0.55, 0.0, 0.0)]))
    # 沿 Z 放样：用通用 loft（环点在 XY，z 沿 station 首元素）
    n = 8
    rings = [[m.add_vert((x, y, z)) for (x, y) in pts] for (z, pts) in stations]
    for k in range(len(rings) - 1):
        z0 = stations[k][0]
        z1 = stations[k + 1][0]
        for j in range(n):
            j2 = (j + 1) % n
            pts = stations[k][1]
            hint = (pts[j][0] + 1.9 * (z0 / -10.8) ** 2, pts[j][1], 0.0)
            # 外法线径向（相对环中心 cx）
            cx = 1.9 * (z0 / -10.8) ** 2
            ux = (pts[j][0] - cx) + (stations[k + 1][1][j][0] - cx) * 0.0
            # 用相邻中点相对环中心方向作为 hint
            mx = (stations[k][1][j][0] + stations[k][1][j2][0]) * 0.5 - cx
            my = (stations[k][1][j][1] + stations[k][1][j2][1]) * 0.5
            m.add_face((rings[k][j], rings[k + 1][j], rings[k + 1][j2], rings[k][j2]), (mx, my, 0.0), "cyl_z")
    m.add_face(list(reversed(rings[0])), (0, 0, 1), "cap_z")
    m.add_face(rings[-1], (0, 0, -1), "cap_z")
    return m


def build_hcog_hood():
    """APEX HCOG 实心护罩全息镜壳：原点在光学中心 (0,0,0)，镜窗通透"""
    m = Mesh()
    # 外轮廓 8 点（上宽略收、前低后高的护罩斜顶）
    def outer_loop(x, zt):
        pts = taper_ring_yz(2.72, 2.38, -2.85, zt, 0.55)
        return [m.add_vert((x, y, z)) for (y, z) in pts]
    # 内窗轮廓 8 点（与 outer 8 点角度位置一一对应：从底左开始 CCW）
    def inner_loop(x, zt):
        zbot = -2.02
        ztop = zt - 0.16
        hh = (ztop - zbot) * 0.5
        cz = (ztop + zbot) * 0.5
        pts = chamfer2d(1.80, hh, 0.36, 0.0, cz)
        return [m.add_vert((x, y, z)) for (y, z) in pts]

    ob = outer_loop(-2.6, 2.95)
    of = outer_loop(3.0, 2.62)
    ib = inner_loop(-2.6, 2.95)
    iff = inner_loop(3.0, 2.62)
    n = 8
    for j in range(n):
        j2 = (j + 1) % n
        # 外侧壁
        ymid = (m.verts[ob[j]][1] + m.verts[ob[j2]][1]) * 0.5
        zmid = (m.verts[ob[j]][2] + m.verts[ob[j2]][2]) * 0.5 - 0.1
        m.add_face((ob[j], ob[j2], of[j2], of[j]), (0, ymid, zmid))
        # 前端护圈面
        m.add_face((of[j], of[j2], iff[j2], iff[j]), (1, 0, 0))
        # 后端护圈面
        m.add_face((ob[j], ib[j], ib[j2], ob[j2]), (-1, 0, 0))
        # 内窗隧道壁（法线朝窗内中心）
        iy = m.verts[ib[j]][1] * 0.5 + m.verts[ib[j2]][1] * 0.5
        iz = m.verts[ib[j]][2] * 0.5 + m.verts[ib[j2]][2] * 0.5 - 0.05
        m.add_face((ib[j], ib[j2], iff[j2], iff[j]), (0, -iy, -iz))
    # 风偏/高低调节旋钮（左右小圆柱）与顶部加强筋
    knob_l = Mesh()
    # 直接在 m 上加左右沿 Y 的短柱：用 12 边形手动放样
    for sgn in (-1.0, 1.0):
        segs = 16
        rings = []
        for yoff in (2.4, 3.25):
            ring = [m.add_vert((-0.4 + 0.78 * math.cos(2 * math.pi * s / segs), sgn * yoff, -0.6 + 0.78 * math.sin(2 * math.pi * s / segs))) for s in range(segs)]
            rings.append(ring)
        for s in range(segs):
            s2 = (s + 1) % segs
            a = 2 * math.pi * (s + 0.5) / segs
            m.add_face((rings[0][s], rings[1][s], rings[1][s2], rings[0][s2]), (math.cos(a), 0, math.sin(a)))
        m.add_face(rings[1], (0, sgn, 0))
    m.add_bevel_box(-2.2, 2.4, -0.75, 0.75, 2.55, 3.12, c=0.18)
    return m


def build_scope_housing():
    """细长狙击/战术倍镜身（含变倍环、物镜罩、目镜罩与高低/风偏旋钮），原点镜身中心"""
    m = Mesh()
    profile = [
        (-10.6, 1.52), (-10.2, 1.72), (-8.2, 1.82), (-6.4, 1.70), (-5.4, 1.34),
        (-3.6, 1.32), (-3.4, 1.48), (-0.8, 1.48), (-0.6, 1.32), (4.4, 1.32),
        (5.4, 1.62), (9.4, 1.98), (10.8, 2.08), (11.3, 2.10), (11.45, 1.88),
    ]
    m.add_lathe_x(profile, segs=32, center=(0.0, 0.0))
    # 高低调节塔轮（顶部 Z 方向）
    turret = Mesh()
    # 直接在 m 上做沿 Z 圆柱（简化手写环）
    segs = 20
    r0 = [m.add_vert((0.6 * math.cos(2 * math.pi * s / segs), 0.6 * math.sin(2 * math.pi * s / segs), 1.5)) for s in range(segs)]
    r1 = [m.add_vert((1.05 * math.cos(2 * math.pi * s / segs), 1.05 * math.sin(2 * math.pi * s / segs), 1.75)) for s in range(segs)]
    r2 = [m.add_vert((1.05 * math.cos(2 * math.pi * s / segs), 1.05 * math.sin(2 * math.pi * s / segs), 2.95)) for s in range(segs)]
    for s in range(segs):
        s2 = (s + 1) % segs
        a = 2 * math.pi * (s + 0.5) / segs
        m.add_face((r1[s], r2[s], r2[s2], r1[s2]), (math.cos(a), math.sin(a), 0))
    m.add_face(r2, (0, 0, 1))
    return m


def build_suppressor():
    """消音器：沿 X 从 -9 到 +9，半径 1.75cm 带散热/锁定环槽"""
    m = Mesh()
    prof = [(-9.0, 1.45), (-8.6, 1.76), (-5.4, 1.76), (-5.1, 1.88), (-4.3, 1.88), (-4.0, 1.76),
            (4.0, 1.76), (4.3, 1.88), (5.1, 1.88), (5.4, 1.76), (8.6, 1.76), (9.0, 1.5)]
    m.add_lathe_x(prof, segs=24, center=(0.0, 0.0))
    return m


def build_tactical_helmet():
    """战术头盔圆顶壳：原点 (0,0,0) 在头中心上方偏移处，前沿上抬露目镜"""
    m = Mesh()
    profile = [(-7.6, 12.4), (-6.8, 12.85), (-3.0, 12.75), (2.2, 11.8), (6.6, 9.7), (10.0, 6.5), (11.8, 3.0), (12.3, 0.2)]
    m.add_lathe_z(profile, segs=28, center=(0.0, 0.0), cap_bottom=False, cap_top=False,
                  zlift=lambda a: 2.6 * max(0.0, math.cos(a)) - 0.4 * max(0.0, -math.cos(a)))
    # 前额夜视仪底座 + 两侧导轨
    m.add_bevel_box(11.4, 13.1, -2.4, 2.4, -1.0, 3.4, c=0.35)
    m.add_bevel_box(10.0, 12.2, -1.4, 1.4, 3.4, 4.6, c=0.3)
    for sgn in (-1.0, 1.0):
        m.add_bevel_box(-7.5, 5.0, sgn * 12.4 - 0.7, sgn * 12.4 + 0.7, -1.2, 0.8, c=0.3)
    return m


def build_goggle_lens():
    """环绕护目镜面罩：绕 Z 轴前向弧形壳，包住眼睛区域（原点为头中心）"""
    m = Mesh()
    m.add_curved_arc_shell_xz(0.0, 0.0, 12.35, 0.6, -50.0, 50.0, 0.2, 4.6, segs=18)
    return m


def build_chest_plate():
    """曲面胸甲+背板一体化外壳：挂 Capsule，中心在 (0,0,0)，椭圆截面贴合人体胸廓"""
    m = Mesh()
    # 前胸主甲：椭圆 X 半径 16.4，Y 半径 22.2，包角 -50°..+50° → 前顶点 X=+16.4，两侧 Y=±17
    m.add_curved_arc_shell_xz(0.0, 0.0, 22.2, 1.7, -50.0, 50.0, 3.0, 30.0, segs=18, rx_out=16.4)
    # 背板：后侧椭圆弧
    m.add_curved_arc_shell_xz(0.0, 0.0, 22.0, 1.5, 130.0, 230.0, 3.0, 29.0, segs=18, rx_out=16.0)
    # MOLLE 织带横条（微凸）
    for z0 in (7.0, 12.0, 17.0):
        m.add_curved_arc_shell_xz(0.0, 0.0, 22.6, 0.6, -36.0, 36.0, z0, z0 + 2.4, segs=12, rx_out=16.8)
    # 胸上小附包
    m.add_curved_arc_shell_xz(0.0, 0.0, 23.8, 1.6, -24.0, 4.0, 20.0, 28.5, segs=6, rx_out=18.2)
    return m


def build_pauldron():
    """圆润肩甲壳（球冠壳），局部 ±12cm 内"""
    m = Mesh()
    profile = [(-3.5, 10.8), (-1.5, 11.5), (1.5, 11.0), (4.2, 9.2), (6.4, 6.2), (7.5, 2.5), (7.8, 0.2)]
    m.add_lathe_z(profile, segs=22, center=(0.0, 0.0), cap_bottom=False, cap_top=False)
    return m


def build_limb_shell():
    """1m 标准圆角锥形四肢壳（局部 -50..+50cm，直径 ~100cm 包络与 Cube 一致，作 drop-in 外观）"""
    m = Mesh()
    prof = [(-50.0, 0.4), (-49.4, 20.0), (-46.5, 34.0), (-40.0, 43.0), (-22.0, 47.5), (0.0, 50.0),
            (20.0, 48.0), (36.0, 43.0), (45.0, 34.0), (49.4, 20.0), (50.0, 0.4)]
    m.add_lathe_z(prof, segs=24, center=(0.0, 0.0), cap_bottom=True, cap_top=True)
    return m


def build_jersey_barrier():
    """新泽西混凝土隔离墩：长 200cm 沿 X[-100,100]，底宽 60cm(Z=0) 顶宽 18cm(Z=82)，底面在原点 Z=0"""
    m = Mesh()
    # 横截面 YZ：倒角梯形
    cross = [(-30, 0), (30, 0), (31, 4), (12, 48), (10.5, 78), (9.5, 82), (-9.5, 82), (-10.5, 78), (-12, 48), (-31, 4)]
    r0 = [m.add_vert((-100.0, y, z)) for (y, z) in cross]
    r1 = [m.add_vert((100.0, y, z)) for (y, z) in cross]
    n = len(cross)
    for j in range(n):
        j2 = (j + 1) % n
        ym = (cross[j][0] + cross[j2][0]) * 0.5
        zm = (cross[j][1] + cross[j2][1]) * 0.5 - 40.0
        m.add_face((r0[j], r0[j2], r1[j2], r1[j]), (0, ym, zm))
    m.add_face(r0, (-1, 0, 0))
    m.add_face(r1, (1, 0, 0))
    return m


def build_barrel():
    """200L 工业油桶：Z[0, 88]，半径 28.5cm 带上下两道滚箍与桶顶盖沿"""
    m = Mesh()
    prof = [(0.0, 27.5), (0.8, 29.6), (2.6, 29.6), (3.4, 28.4), (26.5, 28.4), (27.3, 30.1), (30.2, 30.1), (31.0, 28.4),
            (56.5, 28.4), (57.3, 30.1), (60.2, 30.1), (61.0, 28.4), (84.6, 28.4), (85.4, 29.6), (87.2, 29.6), (88.0, 27.8), (88.0, 0.0)]
    # 底面闭合、顶面闭合（最后 r=0 收口）
    m.add_lathe_z(prof, segs=24, center=(0.0, 0.0), cap_bottom=True, cap_top=True)
    return m


def build_pallet():
    """工业木托板：120(X) x 80(Y) x 14(Z)，底在 Z=0，含板条间隙"""
    m = Mesh()
    # 顶面 5 条板
    for yc in (-33.5, -16.75, 0.0, 16.75, 33.5):
        m.add_bevel_box(-60, 60, yc - 6.2, yc + 6.2, 11.6, 14.0, c=0.5)
    # 3 个纵梁垫块
    for xc in (-52.0, 0.0, 52.0):
        m.add_bevel_box(xc - 7.0, xc + 7.0, -40, 40, 2.4, 11.6, c=0.6)
        m.add_bevel_box(xc - 6.0, xc + 6.0, -40, 40, 0.0, 2.4, c=0.4)
    return m


BUILDERS = {
    "SM_ChamferCube": build_chamfer_cube,
    "SM_AR_Receiver": build_ar_receiver,
    "SM_AR_Handguard": build_ar_handguard,
    "SM_AR_Stock": build_ar_stock,
    "SM_CurvedMag": build_curved_mag,
    "SM_HCOGHood": build_hcog_hood,
    "SM_ScopeHousing": build_scope_housing,
    "SM_Suppressor": build_suppressor,
    "SM_TacticalHelmet": build_tactical_helmet,
    "SM_GoggleLens": build_goggle_lens,
    "SM_ChestPlate": build_chest_plate,
    "SM_Pauldron": build_pauldron,
    "SM_LimbShell": build_limb_shell,
    "SM_JerseyBarrier": build_jersey_barrier,
    "SM_Barrel": build_barrel,
    "SM_Pallet": build_pallet,
}


if __name__ == "__main__":
    # 可选参数：A 的 JSON（3x3，obj->ue 线性映射），默认单位阵
    A = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    invA = mat_inv3(A)
    manifest = {}
    for name, fn in BUILDERS.items():
        m = fn()
        p = os.path.join(OUT_DIR, name + ".obj")
        m.export_obj(name, p, invA)
        xs = [v[0] for v in m.verts]
        ys = [v[1] for v in m.verts]
        zs = [v[2] for v in m.verts]
        manifest[name] = {
            "verts": len(m.verts), "faces": len(m.faces),
            "ue_bounds_min": [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)],
            "ue_bounds_max": [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)],
        }
        print(name, manifest[name], flush=True)
    with open(os.path.join(OUT_DIR, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print("ALL_OBJS_DONE", flush=True)
