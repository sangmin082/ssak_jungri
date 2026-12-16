"""실내화 5종 (한 켤레). 앞코가 카메라(-y) 쪽."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab

INK = "#3a2a24"
L = 0.78

def foot_pts(scale=1.0, n=40):
    """발 모양 바닥 윤곽 (y: -L/2 앞코 ~ +L/2 뒤꿈치)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        y = 0.5 * L * math.cos(a)
        t = (y + L / 2) / L          # 0 앞코 .. 1 뒤꿈치
        w = 0.17 - 0.035 * math.sin(math.pi * t) ** 2 * (t > 0.35) - 0.02 * t
        x = w * math.sin(a)
        pts.append((x * scale, y * scale))
    return pts

def dome(sx, sy, sz, loc, m, thick=0.025):
    """앞쪽 반만 있는 덮개 껍질 (뒤가 뚫려 발 넣는 구멍)."""
    import bpy, bmesh
    me = bpy.data.meshes.new("dome"); bm = bmesh.new()
    nu, nv = 32, 12
    grid = []
    for j in range(nv + 1):
        v = math.pi / 2 * j / nv
        row = []
        for i in range(nu + 1):
            u = math.pi * i / nu
            if j == nv:
                u = math.pi / 2
            row.append(bm.verts.new((sx * math.cos(v) * math.cos(u), -sy * math.cos(v) * math.sin(u), sz * math.sin(v))))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            if len(set(q)) == 4:
                bm.faces.new(q)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("dome", me); bpy.context.collection.objects.link(o)
    o.location = loc
    o.data.materials.append(m)
    so = o.modifiers.new("solid", "SOLIDIFY"); so.thickness = thick; so.offset = -1
    sb = o.modifiers.new("sub", "SUBSURF"); sb.levels = sb.render_levels = 1
    for p in o.data.polygons:
        p.use_smooth = True
    return o

def one(sole_col, upper_m, insole_col, cuff_m=None, cuff_r=0.035, sole_h=0.07, deco=None, strap=False):
    objs = [slab(foot_pts(), sole_h, mat(sole_col, rough=0.5, coat=0.2), loc=(0, 0, sole_h / 2), bevel=0.025)]
    objs.append(slab(foot_pts(0.9), 0.02, mat(insole_col, rough=0.8, sheen=0.4), loc=(0, 0.01, sole_h), bevel=0.008))
    cy, top = -L / 2 + 0.25, sole_h
    if strap:
        objs.append(dome(0.19, 0.14, 0.13, (0, cy + 0.1, top - 0.01), upper_m, thick=0.035))
    else:
        objs.append(dome(0.185, 0.30, 0.19, (0, cy, top - 0.01), upper_m))
        if cuff_m:
            n = 40
            pts = [(0.185 * math.cos(math.pi * i / n), cy, top - 0.01 + 0.19 * math.sin(math.pi * i / n)) for i in range(n + 1)]
            objs.append(tube(pts, cuff_r, cuff_m, res=3))
    if deco:
        objs += deco(cy, top) or []
    return objs

def pair(make):
    """두 짝을 비스듬히(앞코가 왼쪽 앞) 나란히 놓아 길이가 보이게."""
    group(make(), loc=(-0.20, 0.20, 0), rot=(0, 0, -0.95))
    group(make(), loc=(0.20, -0.16, 0), rot=(0, 0, -0.75))

def v1():  # 분홍 털 실내화
    pink = mat("#f27aa6", rough=0.8, sheen=0.5)
    fluff = mat("#fff0f3", rough=0.9, sheen=0.8)
    pair(lambda: one("#e7708f", pink, "#ffd6e2", cuff_m=fluff, cuff_r=0.065))

def v2():  # 토끼 실내화
    white = mat("#fbf2ea", rough=0.8, sheen=0.5)
    inner = mat("#f7b6c8", rough=0.6, sheen=0.4)
    ink = mat(INK, rough=0.3)
    def deco(cy, top):
        o = []
        fy, fz = cy - 0.24, top + 0.08     # 돔 앞면
        for s in (-1, 1):
            e = sphere(0.055, loc=(s * 0.07, cy + 0.03, top + 0.26), m=white, scale=(0.75, 0.45, 2.1))
            e.rotation_euler = (0.35, s * 0.25, 0)
            f = sphere(0.032, loc=(s * 0.07, cy + 0.005, top + 0.27), m=inner, scale=(0.7, 0.3, 1.9))
            f.rotation_euler = (0.35, s * 0.25, 0)
            o += [e, f]
            o.append(sphere(0.022, loc=(s * 0.065, fy + 0.035, fz + 0.06), m=ink))
            o.append(sphere(0.028, loc=(s * 0.12, fy + 0.06, fz + 0.01), m=mat("#f6a3bb", rough=0.6), scale=(1, 0.5, 0.7)))
        o.append(sphere(0.022, loc=(0, fy + 0.02, fz + 0.025), m=inner))
        return o
    pair(lambda: one("#b7a3ea", white, "#e9e0ff", cuff_m=mat("#efe4ff", rough=0.8, sheen=0.5), cuff_r=0.03, deco=deco))

def v3():  # 곰 발바닥 실내화
    brown = mat("#a86d44", rough=0.8, sheen=0.4)
    pad = mat("#f4b2b8", rough=0.5, coat=0.2)
    def deco(cy, top):
        fy, fz = cy - 0.25, top + 0.06
        o = [sphere(0.06, loc=(0, fy + 0.035, fz + 0.03), m=pad, scale=(1.2, 0.45, 0.85))]
        for x, z in ((-0.085, 0.11), (0.0, 0.135), (0.085, 0.11)):
            o.append(sphere(0.03, loc=(x, fy + 0.07, fz + z), m=pad, scale=(1, 0.5, 1)))
        for s in (-1, 1):
            o.append(sphere(0.055, loc=(s * 0.13, cy - 0.02, top + 0.17), m=brown, scale=(1, 0.6, 1)))
            o.append(sphere(0.03, loc=(s * 0.13, cy - 0.05, top + 0.17), m=pad, scale=(1, 0.4, 1)))
        return o
    pair(lambda: one("#7d4a2c", brown, "#e8c9a4", cuff_m=mat("#e8c9a4", rough=0.85, sheen=0.6), cuff_r=0.035, deco=deco))

def v4():  # 파란 줄무늬 슬리퍼 (끈 한 줄)
    strap = pattern("#fff4e6", "#4f8fe0", "stripes", scale=9, rough=0.5, coat=0.2)
    pair(lambda: one("#6aa6ea", strap, "#cfe3fb", strap=True))

def v5():  # 노란 오리 실내화
    yellow = mat("#f8cf45", rough=0.75, sheen=0.5)
    bill = mat("#f39a3c", rough=0.4, coat=0.4)
    ink = mat(INK, rough=0.3)
    def deco(cy, top):
        fy, fz = cy - 0.27, top + 0.05
        o = [sphere(0.07, loc=(0, fy - 0.0, fz + 0.03), m=bill, scale=(1.2, 0.8, 0.4))]
        for s in (-1, 1):
            o.append(sphere(0.022, loc=(s * 0.07, fy + 0.07, fz + 0.12), m=ink))
            o.append(sphere(0.026, loc=(s * 0.12, fy + 0.08, fz + 0.06), m=mat("#f6a3bb", rough=0.6), scale=(1, 0.5, 0.7)))
        o.append(tube([(0, cy - 0.02, top + 0.18), (0.01, cy - 0.03, top + 0.24), (0.05, cy - 0.02, top + 0.27)], 0.018, yellow))
        return o
    pair(lambda: one("#f39a3c", yellow, "#fff1c9", cuff_m=mat("#fff1c9", rough=0.85, sheen=0.5), cuff_r=0.03, deco=deco))
