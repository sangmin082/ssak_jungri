"""가방 5종 — 빵빵한 천·가죽 몸통(puff)에 손잡이·덮개·장식."""
import math
import bpy
from kit import mat, pattern, puff, slab, tube, torus, sphere, cyl, lathe, group, rrect, heart_pts, settle, hexcol

UP = (math.pi / 2, 0, 0)          # 판을 세워 앞면이 카메라(-y)를 보게


def taper(o, k, h):
    """puff 판의 위쪽(+y 로컬)을 k만큼 좁힌다."""
    for v in o.data.vertices:
        v.co.x *= 1 - k * (v.co.y / h + 0.5)


def body(w, h, t, m, k=0.0, edge=0.06, p=6.0, z0=0.0, dome=0.4):
    o = puff(w, h, t, m=m, loc=(0, 0, z0 + h / 2), rot=UP, pinch=0.03, p=p, edge=edge, dome=dome)
    if k:
        taper(o, k, h)
    return o


def handle(x0, x1, z, height, y, r, m):
    xm = (x0 + x1) / 2
    return tube([(x0, y, z - 0.03), (x0 - 0.01, y, z + height * 0.75), (xm, y, z + height),
                 (x1 + 0.01, y, z + height * 0.75), (x1, y, z - 0.03)], r, m=m)


def finish(o, spin=-16):
    group(o, rot=(0, 0, math.radians(spin))); settle()


def v1():  # 노란 에코백(토트) + 하트 패치
    canvas = mat("#f9c23c", rough=0.75, sheen=0.25)
    w, h, t = 0.80, 0.78, 0.26
    o = [body(w, h, t, canvas, k=0.12)]
    for y in (-0.06, 0.06):
        o.append(handle(-0.20, 0.20, h, 0.42, y, 0.028, mat("#e9a524", rough=0.7, sheen=0.2)))
    o.append(slab(rrect(0.30, 0.28, 0.05), 0.03, m=mat("#fff1dc", rough=0.75, sheen=0.2),
                  loc=(0, -t / 2 + 0.005, 0.36), rot=UP, bevel=0.01))
    o.append(slab(heart_pts(0.17), 0.04, m=mat("#ef4f64", rough=0.5, coat=0.3),
                  loc=(0, -t / 2 - 0.02, 0.355), rot=UP, bevel=0.012, subsurf=1))
    finish(o)


def v2():  # 보라 핸드백 + 금 똑딱이
    leather = mat("#a17be6", rough=0.38, coat=0.5)
    w, h, t = 0.86, 0.62, 0.32
    o = [body(w, h, t, leather, k=0.10, edge=0.08)]
    o.append(handle(-0.24, 0.24, h - 0.02, 0.36, 0.0, 0.04, mat("#7c55c9", rough=0.38, coat=0.5)))
    flap = puff(0.74, 0.30, 0.06, m=mat("#8d66dc", rough=0.38, coat=0.5), loc=(0, -t / 2 + 0.03, h - 0.16),
                rot=(math.radians(95), 0, 0), pinch=0.0, p=3.0, edge=0.02)
    o.append(flap)
    o.append(sphere(0.06, loc=(0, -t / 2 - 0.035, h - 0.30), m=mat("#f2c35a", metal=1.0, rough=0.25), scale=(1, 0.6, 1)))
    finish(o)


def weave(a, b, scale=16.0):
    """바구니 짜임: 체크처럼 엇갈리는 두 톤."""
    return pattern(a, b, "checker", scale=scale, rough=0.6, coat=0.1)


def v3():  # 꽃 달린 등나무 바구니
    straw = weave("#e0b06c", "#c48d4a", 14)
    prof = [(0.0, 0.0), (0.34, 0.0), (0.40, 0.03), (0.47, 0.42), (0.50, 0.50), (0.46, 0.50), (0.43, 0.43), (0.34, 0.06), (0.0, 0.06)]
    o = [lathe(prof, straw, steps=96)]
    o[0].scale = (1.0, 0.72, 1.0)
    o.append(torus(0.485, 0.035, loc=(0, 0, 0.495), m=mat("#b77a3c", rough=0.55)))
    o[-1].scale = (1.0, 0.72, 1.0)
    o.append(tube([(-0.46, 0, 0.48), (-0.40, 0, 0.82), (0, 0, 0.98), (0.40, 0, 0.82), (0.46, 0, 0.48)], 0.035,
                  m=mat("#b77a3c", rough=0.55)))
    fc = (0.22, -0.36, 0.40)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        o.append(sphere(0.055, loc=(fc[0] + 0.06 * math.cos(a), fc[1] - 0.005, fc[2] + 0.06 * math.sin(a)),
                        m=mat("#f57c9b", rough=0.5, sheen=0.3), scale=(1, 0.45, 1)))
    o.append(sphere(0.04, loc=(fc[0], fc[1] - 0.03, fc[2]), m=mat("#ffd24a", rough=0.5), scale=(1, 0.6, 1)))
    for s in (-1, 1):
        o.append(sphere(0.045, loc=(fc[0] + s * 0.11, fc[1] + 0.01, fc[2] - 0.06), m=mat("#6cbf6a", rough=0.5),
                        scale=(1.5, 0.35, 0.7)))
    finish(o, spin=-10)


def v4():  # 빨간 책가방(백팩)
    red = mat("#ec5a5a", rough=0.6, sheen=0.25)
    dark = mat("#c63f48", rough=0.6, sheen=0.25)
    w, h, t = 0.70, 0.88, 0.38
    o = [body(w, h, t, red, k=0.08, edge=0.10, p=3.0, dome=0.5)]
    # 위가 둥근 모양: 위 가장자리를 더 둥글게
    pk = puff(0.50, 0.36, 0.16, m=red, loc=(0, -t / 2 + 0.02, 0.24), rot=UP, pinch=0.02, p=4.0, edge=0.04)
    o.append(pk)
    o.append(puff(0.52, 0.16, 0.08, m=dark, loc=(0, -t / 2 - 0.035, 0.40), rot=(math.radians(100), 0, 0),
                  pinch=0.0, p=3.0, edge=0.02))
    o.append(slab(rrect(0.08, 0.06, 0.02), 0.03, m=mat("#f6c440", metal=1.0, rough=0.3),
                  loc=(0, -t / 2 - 0.08, 0.34), rot=UP, bevel=0.01))
    o.append(handle(-0.09, 0.09, h - 0.02, 0.14, 0.02, 0.025, dark))
    for s in (-1, 1):  # 어깨끈 (옆으로 살짝 보인다)
        o.append(tube([(s * 0.20, 0.17, h - 0.06), (s * 0.34, 0.24, h * 0.7), (s * 0.36, 0.24, 0.30),
                       (s * 0.30, 0.18, 0.06)], 0.035, m=dark))
    finish(o, spin=-20)


def v5():  # 민트 동그란 크로스백
    mint = mat("#62cdb0", rough=0.4, coat=0.4)
    R, T = 0.36, 0.20
    o = [cyl(R, T, loc=(0, 0, R), m=mint, bevel=0.07, rot=UP, verts=96)]
    flap = cyl(R * 1.02, 0.04, loc=(0, -T / 2 - 0.005, R), m=mat("#44b497", rough=0.4, coat=0.4), bevel=0.018,
               rot=UP, verts=96)
    o.append(flap)
    # 덮개는 윗 반만: 아래 반은 몸통 색 판으로 덮는다 (Boolean 대신 판을 반으로 자른다)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(flap.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0.04, 0),
                           plane_no=(0, 1, 0), clear_inner=True)
    bmesh.ops.contextual_create(bm, geom=[e for e in bm.edges if e.is_boundary])
    bm.to_mesh(flap.data); bm.free()
    o.append(sphere(0.05, loc=(0, -T / 2 - 0.035, R - 0.03), m=mat("#f2c35a", metal=1.0, rough=0.25), scale=(1, 0.6, 1)))
    strap = mat("#3f9e86", rough=0.5, coat=0.2)
    o.append(tube([(-R * 0.92, 0, R + 0.10), (-R * 0.8, 0, R + 0.55), (0, 0, R + 0.78), (R * 0.8, 0, R + 0.55),
                   (R * 0.92, 0, R + 0.10)], 0.026, m=strap))
    finish(o, spin=-14)
