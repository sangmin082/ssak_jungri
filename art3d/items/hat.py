"""모자 5종: 밀짚모자, 야구모자, 털모자, 베레모, 벙거지."""
import math
from kit import mat, pattern, lathe, lathe_mod, cyl, torus, sphere, slab, group, heart_pts, settle


def _bow(loc, m, s=1.0, face=0.0):
    """리본 매듭: 고리 둘 + 매듭 + 꼬리 둘. face: z축 회전(정면 -y 기준)."""
    parts = []
    for sx in (-1, 1):
        parts.append(sphere(0.085 * s, loc=(sx * 0.085 * s, 0, 0.01 * s), m=m, scale=(1.15, 0.45, 0.75)))
        parts[-1].rotation_euler = (0, sx * 0.35, 0)
        parts.append(sphere(0.04 * s, loc=(sx * 0.05 * s, -0.01 * s, -0.08 * s), m=m, scale=(0.8, 0.4, 1.6)))
        parts[-1].rotation_euler = (0, -sx * 0.4, 0)
    parts.append(sphere(0.045 * s, loc=(0, -0.025 * s, 0), m=m, scale=(1, 0.8, 1)))
    return group(parts, loc=loc, rot=(0, 0, face))


def v1():  # 분홍 리본 밀짚모자
    straw = pattern("#f0cd85", "#d9a955", "checker", scale=55, rough=0.75, coat=0.0)
    prof = [(0.0, 0.12), (0.30, 0.12), (0.55, 0.07), (0.76, 0.01), (0.80, 0.035), (0.77, 0.07),
            (0.55, 0.12), (0.37, 0.17), (0.35, 0.50), (0.32, 0.64), (0.22, 0.72), (0.0, 0.745)]
    lathe(prof, straw)
    pink = mat("#ee3a6e", rough=0.45, coat=0.2)
    lathe([(0.33, 0.16), (0.37, 0.165), (0.362, 0.34), (0.33, 0.34)], pink)
    _bow((0.17, -0.34, 0.25), pink, s=1.7, face=0.45)


def _visor(m, r0=0.36, depth=0.34, span=78, z0=0.08, droop=0.10, t=0.035):
    """모자 챙: 앞(-y)으로 둥글게 내민, 끝이 살짝 처진 판."""
    import bpy, bmesh
    bm = bmesh.new(); nu, nv = 40, 10; rows = []
    for i in range(nu + 1):
        a = math.radians(-span + 2 * span * i / nu)
        ext = depth * max(0.0, math.cos(a)) ** 0.8
        row = []
        for j in range(nv + 1):
            u = j / nv; r = r0 + ext * u
            z = z0 - droop * u ** 1.6 - 0.05 * abs(math.sin(a)) * u
            row.append(bm.verts.new((r * math.sin(a), -r * math.cos(a), z)))
        rows.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    me = bpy.data.meshes.new("visor"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("visor", me); bpy.context.collection.objects.link(o)
    sol = o.modifiers.new("s", "SOLIDIFY"); sol.thickness = t; sol.offset = 0
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = sub.render_levels = 2
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def v2():  # 하트 배지 파란 야구모자
    from kit import tube
    blue = mat("#2f7fea", rough=0.55)
    dark = mat("#2a62c9", rough=0.5, coat=0.2)
    prof = [(0.0, 0.03), (0.39, 0.03), (0.41, 0.10), (0.40, 0.25), (0.34, 0.42), (0.21, 0.52), (0.0, 0.55)]
    parts = [lathe(prof, blue)]
    for k in range(6):
        a = math.radians(30 + 60 * k)
        pts = [(r * 1.012 * math.sin(a), -r * 1.012 * math.cos(a), z) for r, z in prof[2:-1]] + [(0, 0, 0.555)]
        parts.append(tube(pts, 0.008, dark))
    parts.append(_visor(dark))
    parts.append(sphere(0.055, loc=(0, 0, 0.55), m=dark, scale=(1, 1, 0.55)))
    a = math.radians(22)
    parts.append(cyl(0.13, 0.03, loc=(0, -0.37, 0.27), m=mat("#fff4e4", rough=0.35, coat=0.4), rot=(math.pi / 2 - a, 0, 0), bevel=0.012))
    parts.append(slab(heart_pts(0.17), 0.03, mat("#ff5577", rough=0.3, coat=0.5), loc=(0, -0.39, 0.265), rot=(math.pi / 2 - a, 0, 0), bevel=0.012))
    group(parts, rot=(0, 0, -0.55))


def v3():  # 방울 달린 빨간 털모자
    red = mat("#dc2a3c", rough=0.8)
    knit = lambda a, z: 1 + 0.022 * math.cos(30 * a)
    lathe_mod([(0.0, 0.18), (0.39, 0.18), (0.405, 0.36), (0.37, 0.55), (0.26, 0.70), (0.10, 0.765), (0.0, 0.775)], knit, red)
    rib = lambda a, z: 1 + 0.03 * math.cos(30 * a)
    lathe_mod([(0.36, 0.0), (0.43, 0.0), (0.455, 0.04), (0.455, 0.23), (0.43, 0.27), (0.36, 0.27)], rib, mat("#c91f33", rough=0.8))
    pom = sphere(0.19, loc=(0, 0, 0.88), m=mat("#fff3e2", rough=0.9, sheen=0.8))
    import bpy
    t = bpy.data.textures.new("fluff", "CLOUDS"); t.noise_scale = 0.05
    d = pom.modifiers.new("d", "DISPLACE"); d.texture = t; d.strength = 0.03


def v4():  # 꼭지 달린 베레모
    felt = mat("#2e3684", rough=0.75)
    prof = [(0.0, 0.02), (0.27, 0.02), (0.30, 0.045), (0.30, 0.09), (0.44, 0.13), (0.55, 0.20),
            (0.57, 0.27), (0.52, 0.35), (0.38, 0.42), (0.18, 0.455), (0.0, 0.46)]
    from kit import lathe_mod
    droop = lambda a, z: 1 + 0.10 * max(0.0, math.cos(a - 0.6)) ** 2 * min(1.0, max(0.0, (z - 0.09) / 0.1))
    parts = [lathe_mod(prof, droop, felt)]
    parts.append(cyl(0.028, 0.11, loc=(0.02, 0, 0.49), m=felt, bevel=0.008, rot=(0, 0.3, 0)))
    parts.append(sphere(0.075, loc=(0.30, -0.47, 0.22), m=mat("#ff4f62", rough=0.25, coat=0.7)))
    parts.append(lathe([(0.27, 0.0), (0.31, 0.0), (0.312, 0.05), (0.27, 0.05)], mat("#232a66", rough=0.7)))
    group(parts, rot=(0.25, -0.22, 0))
    settle()


def v5():  # 민트 띠 노란 벙거지
    yel = mat("#f3a50a", rough=0.6)
    prof = [(0.0, 0.17), (0.36, 0.17), (0.48, 0.07), (0.57, 0.0), (0.595, 0.03), (0.50, 0.10),
            (0.385, 0.215), (0.37, 0.26), (0.345, 0.58), (0.31, 0.66), (0.16, 0.69), (0.0, 0.695)]
    lathe(prof, yel)
    lathe([(0.34, 0.20), (0.40, 0.21), (0.392, 0.34), (0.34, 0.34)], mat("#13b98a", rough=0.55))
    for z in (0.40, 0.48, 0.56):
        torus(0.355 - (z - 0.4) * 0.07, 0.006, loc=(0, 0, z), m=mat("#d98a00", rough=0.7))
    torus(0.47, 0.008, loc=(0, 0, 0.127), m=mat("#d98a00", rough=0.7))
