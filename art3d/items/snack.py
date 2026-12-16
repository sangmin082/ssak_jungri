"""간식 5종: 감자칩 봉지, 반쯤 깐 초콜릿, 분홍 도넛, 쿠키 단지, 딸기우유 팩."""
import math
import random
import bpy
import bmesh
from kit import (mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab, puff,
                 heart_pts, rrect, settle, _finish)

CREAM = "#fff6ea"
INK = "#2e2320"


def _tops():
    return [o for o in bpy.context.scene.objects if o.parent is None]


def _turn(rz=0.0, ry=0.0):
    g = group(_tops()); g.rotation_euler = (0, math.radians(ry), math.radians(rz))
    settle()


def heart_front(s, loc, color, depth=0.03):
    return slab(heart_pts(s), depth, mat(color, rough=0.3, coat=0.5), loc=loc,
                rot=(math.pi / 2, 0, 0), bevel=min(0.012, depth * 0.4))


def crimp(w, h, z, m):
    """봉지 위아래 톱니 주름띠 (세로 줄무늬)."""
    return box((h, 0.07, w), loc=(0, 0, z), m=m, bevel=0.02, rot=(0, math.pi / 2, 0))


def v1():  # 감자칩 봉지
    red = mat("#f2636a", rough=0.28, coat=0.6)
    puff(0.74, 0.98, 0.36, red, loc=(0, 0, 0.5), rot=(math.pi / 2, 0, 0), pinch=0.06)
    ym = pattern("#ffcf4a", "#e9a92e", "stripes", scale=26, rough=0.35, coat=0.4)
    crimp(0.78, 0.11, 0.955, ym)
    crimp(0.78, 0.11, 0.045, ym)
    cyl(0.22, 0.03, loc=(0, -0.175, 0.5), m=mat("#fff1d6", rough=0.3, coat=0.5), rot=(math.pi / 2, 0, 0), bevel=0.012)
    chip = pattern("#ffd35c", "#e9a52c", "dots", scale=28, rough=0.35, coat=0.3)
    for (x, z, rx, ry, s) in ((-0.07, 0.55, 0.35, -0.45, 1.0), (0.08, 0.5, -0.3, 0.5, 0.95), (0.0, 0.41, 0.1, 0.1, 0.9)):
        o = sphere(0.115 * s, loc=(x, -0.205, z), m=chip, scale=(1.0, 0.16, 0.8))
        o.rotation_euler = (rx, 0, ry)
        d = o.modifiers.new("wave", "WAVE"); d.height = 0.02; d.width = 0.07; d.use_x = True; d.use_y = False
    # 반짝임 별
    for r in (0, math.pi / 4):
        box((0.06, 0.012, 0.06), loc=(0.2, -0.19, 0.72), m=mat(CREAM, rough=0.2, emit=0.5), bevel=0.005, rot=(0, r, 0))


def v2():  # 반쯤 깐 초콜릿 (민트 포장)
    choc = mat("#7a4630", rough=0.3, coat=0.5)
    sq = mat("#8d5539", rough=0.28, coat=0.5)
    box((0.5, 0.11, 0.66), loc=(0, 0, 0.62), m=choc, bevel=0.03)
    for cx in (-0.12, 0.12):
        for cz in (0.47, 0.67, 0.86):
            if cx > 0 and cz > 0.8:
                continue
            box((0.2, 0.05, 0.17), loc=(cx, -0.06, cz), m=sq, bevel=0.02)
    # 오른쪽 위 한입 베어문 자리: 둥근 흠 (덩어리 하나를 반만)
    box((0.2, 0.05, 0.07), loc=(0.12, -0.06, 0.8), m=sq, bevel=0.02)
    # 은박 (톱니)
    zz = [(-0.29, 0.0), (0.29, 0.0), (0.29, 0.2)]
    n = 7
    for i in range(n, -1, -1):
        x = -0.29 + 0.58 * i / n
        zz.append((x, 0.2 if i % 2 == 0 else 0.12))
    zz = zz[:3] + zz[4:]
    foil = mat("#d8d8e2", rough=0.22, metal=1.0)
    slab(zz, 0.16, foil, loc=(0, 0, 0.34), rot=(math.pi / 2, 0, 0), bevel=0.008)
    # 민트 포장지
    mint = mat("#79cfa9", rough=0.35, coat=0.4)
    box((0.62, 0.2, 0.46), loc=(0, 0, 0.23), m=mint, bevel=0.04)
    for z in (0.1, 0.38):
        box((0.63, 0.205, 0.025), loc=(0, 0, z), m=mat("#5fb58f", rough=0.35, coat=0.4), bevel=0.008)
    heart_front(0.14, (0, -0.105, 0.21), "#ff8fa8", depth=0.03)
    _turn(rz=-18, ry=8)


def _donut_pt(R, r, a, phi, zc, sz):
    return ((R + r * math.cos(phi)) * math.cos(a), (R + r * math.cos(phi)) * math.sin(a), zc + r * math.sin(phi) * sz)


def v3():  # 분홍 도넛
    R, r, zc, sz = 0.36, 0.2, 0.19, 0.95
    dough = mat("#f2b877", rough=0.5, coat=0.1)
    o = torus(R, r, loc=(0, 0, zc), m=dough); o.scale = (1, 1, sz)
    # 아이싱: 위쪽을 덮고 바깥쪽 가장자리는 물결 (흘러내림)
    steps, K = 160, 22
    bm = bmesh.new(); rows = []
    for k in range(K + 1):
        row = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            lo = -0.15 - 0.22 * max(0, math.sin(7 * a + 0.6)) ** 2 - 0.08 * math.sin(3 * a)
            hi = math.pi + 0.35
            phi = lo + (hi - lo) * k / K
            row.append(bm.verts.new(_donut_pt(R, r + 0.012, a, phi, zc, sz)))
        rows.append(row)
    for A, B in zip(rows, rows[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("icing"); bm.to_mesh(me); bm.free()
    ic = bpy.data.objects.new("icing", me); bpy.context.collection.objects.link(ic)
    s = ic.modifiers.new("solid", "SOLIDIFY"); s.thickness = 0.03; s.offset = 1
    _finish(ic, mat("#ff8fb8", rough=0.18, coat=0.7), subsurf=2)
    # 스프링클
    random.seed(3)
    cols = ["#fff6ea", "#7cb8f2", "#ffd36e", "#8fd3b6", "#c7a6ff"]
    placed = []
    while len(placed) < 30:
        a = random.uniform(0, 2 * math.pi); phi = random.uniform(0.35, 2.5)
        p = _donut_pt(R, r + 0.045, a, phi, zc, sz)
        if any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 < 0.07 ** 2 for q in placed):
            continue
        placed.append(p)
        e = random.uniform(0, math.pi)
        d1 = [u - v for u, v in zip(_donut_pt(R, r + 0.045, a + 0.01, phi, zc, sz), p)]
        d2 = [u - v for u, v in zip(_donut_pt(R, r + 0.045, a, phi + 0.01, zc, sz), p)]
        n1 = math.sqrt(sum(c * c for c in d1)); n2 = math.sqrt(sum(c * c for c in d2))
        t = [math.cos(e) * d1[i] / n1 + math.sin(e) * d2[i] / n2 for i in range(3)]
        L = 0.035
        tube([tuple(p[i] - t[i] * L for i in range(3)), p, tuple(p[i] + t[i] * L for i in range(3))], 0.016,
             mat(cols[len(placed) % 5], rough=0.3, coat=0.6))


def v4():  # 쿠키 단지
    glass = mat("#e6f5ff", rough=0.08, coat=1.0, name="jarglass")
    glass.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16
    jar = lathe([(0, 0), (0.36, 0), (0.42, 0.06), (0.44, 0.2), (0.44, 0.6), (0.4, 0.68), (0.33, 0.72),
           (0.33, 0.78), (0.31, 0.78), (0.31, 0.72), (0.38, 0.66), (0.415, 0.6), (0.415, 0.2),
           (0.39, 0.07), (0.34, 0.03), (0, 0.03)], glass)
    jar.visible_shadow = False
    cookie = pattern("#e9b27a", "#6b4430", "dots", scale=22, rough=0.6, coat=0.0)
    cookie2 = pattern("#f3c890", "#6b4430", "dots", scale=22, rough=0.6, coat=0.0)
    spots = [(-0.16, -0.12, 0.12, 0.3, 0.1), (0.17, -0.1, 0.12, -0.25, -0.2), (0.0, 0.15, 0.12, 0.1, 0.3),
             (-0.02, -0.16, 0.3, -0.5, 0.2), (0.17, 0.12, 0.3, 0.3, -0.4), (-0.18, 0.1, 0.3, 0.4, 0.2),
             (0.06, -0.1, 0.48, 0.45, -0.1), (-0.14, -0.02, 0.48, -0.4, 0.3), (0.16, 0.1, 0.5, -0.2, 0.2)]
    for i, (x, y, z, rx, ry) in enumerate(spots):
        cyl(0.15, 0.06, loc=(x, y, z), m=cookie if i % 2 else cookie2, rot=(rx, ry, 0), bevel=0.025)
    pink = mat("#ff9fbc", rough=0.3, coat=0.6)
    cyl(0.37, 0.1, loc=(0, 0, 0.82), m=pink, bevel=0.035)
    cyl(0.25, 0.05, loc=(0, 0, 0.89), m=mat("#ffc0d2", rough=0.3, coat=0.6), bevel=0.02)
    sphere(0.085, loc=(0, 0, 0.98), m=mat("#f2555f", rough=0.25, coat=0.7))
    tube([(0, 0, 1.05), (0.02, 0, 1.1), (0.06, 0, 1.12)], 0.012, mat("#6fbb6a", rough=0.4))


def v5():  # 딸기우유 팩
    pink = mat("#ff8db0", rough=0.35, coat=0.4)
    cream = mat("#fff1df", rough=0.35, coat=0.4)
    W, D = 0.44, 0.44
    box((W, D, 0.66), loc=(0, 0, 0.33), m=pink, bevel=0.03)
    box((W + 0.004, D + 0.004, 0.14), loc=(0, 0, 0.72), m=cream, bevel=0.025)
    slab([(-W / 2, 0), (W / 2, 0), (0.0, 0.22)], D, cream, loc=(0, 0, 0.785), rot=(math.pi / 2, 0, 0), bevel=0.02)
    box((0.05, D + 0.02, 0.11), loc=(0, 0, 1.03), m=mat("#ff9ab8", rough=0.35, coat=0.4), bevel=0.02)
    # 딸기 그림 (도톰하게)
    berry = pattern("#f2475f", "#fff1c8", "dots", scale=34, rough=0.3, coat=0.6)
    o = lathe([(0, 0), (0.04, 0.01), (0.1, 0.07), (0.125, 0.14), (0.115, 0.2), (0.07, 0.23), (0, 0.235)], berry)
    o.location = (0, -D / 2 - 0.01, 0.17); o.scale = (1, 0.35, 1)
    leaf = mat("#6fc067", rough=0.4, coat=0.3)
    for k in range(5):
        a = math.pi / 2 + (k - 2) * 0.55
        sphere(0.04, loc=(0.06 * math.cos(a), -D / 2 - 0.035, 0.40 + 0.03 * math.sin(a)),
               m=leaf, scale=(1.5, 0.4, 0.6)).rotation_euler = (0, -(a - math.pi / 2), 0)
    _turn(rz=-28)
