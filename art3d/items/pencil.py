"""문구 5종: 연필, 얼굴 연필꽂이, 크레파스, 형광펜, 곰돌이 필통."""
import math
from kit import mat, pattern, cyl, sphere, torus, box, slab, lathe, group, rrect, puff, tube

WOOD = "#f3d2a2"
LEAD = "#3b3340"
METAL = "#cfd2da"


def _pencil(L=1.0, r=0.1, body="#ffc21a", eraser="#ff7f9f", hexa=True):
    """+z로 선 연필 (바닥 = 지우개 끝, 위 = 심). 부품 목록을 돌려준다."""
    bm = mat(body, rough=0.3, coat=0.6)
    er, fe = 0.13 * L, 0.10 * L
    tip = 0.22 * L
    shaft = L - er - fe - tip
    p = [cyl(r * 0.96, er, loc=(0, 0, er / 2), m=mat(eraser, rough=0.55), bevel=r * 0.35),
         cyl(r * 1.04, fe, loc=(0, 0, er + fe / 2), m=mat(METAL, rough=0.25, metal=1.0), bevel=0.01)]
    for k in (0.3, 0.7):
        p.append(torus(r * 1.04, 0.012, loc=(0, 0, er + fe * k), m=mat(METAL, rough=0.25, metal=1.0)))
    z = er + fe
    p.append(cyl(r, shaft, loc=(0, 0, z + shaft / 2), m=bm, verts=6 if hexa else 48, bevel=r * 0.18))
    z += shaft
    p.append(cyl(r * 0.92, tip * 0.75, loc=(0, 0, z + tip * 0.375), m=mat(WOOD, rough=0.55), r2=r * 0.3, bevel=0.0))
    p.append(cyl(r * 0.3, tip * 0.28, loc=(0, 0, z + tip * 0.75 + tip * 0.12), m=mat(LEAD, rough=0.35), r2=r * 0.07, bevel=0.0))
    return p


def _pen(L=1.0, r=0.06, body="#2f7ff0", cap="#1d5ccc"):
    bm, cm = mat(body, rough=0.3, coat=0.6), mat(cap, rough=0.3, coat=0.6)
    p = [cyl(r, L * 0.62, loc=(0, 0, L * 0.31), m=bm, bevel=r * 0.5),
         cyl(r * 1.08, L * 0.36, loc=(0, 0, L * 0.80), m=cm, bevel=r * 0.6),
         box((0.03, 0.02, L * 0.26), loc=(0, -r * 1.25, L * 0.79), m=cm, bevel=0.009),
         sphere(r * 0.75, loc=(0, 0, L * 0.985), m=cm, scale=(1, 1, 0.6))]
    return p


def v1():  # 지우개 달린 노란 연필
    from kit import settle
    g = group(_pencil(1.6, 0.12), rot=(0, 0, math.pi / 6))      # 육각 면이 아래·위로 오게
    g = group([g], rot=(0, -math.pi / 2, 0))                      # 심이 -x
    group([g], rot=(0, 0, 0.85))
    settle()


def v2():  # 얼굴 있는 민트 연필꽂이
    mint = mat("#25c99a", rough=0.3, coat=0.6)
    lathe([(0, 0), (0.24, 0), (0.27, 0.03), (0.29, 0.56), (0.31, 0.58), (0.30, 0.61), (0.27, 0.60), (0.26, 0.10), (0, 0.10)], mint)
    for ps, loc, rot in ((_pencil(0.95, 0.06, "#ffc21a", "#ff7f9f"), (-0.09, 0.02, 0.12), (0, -0.30, 0)),
                         (_pen(0.95, 0.06, "#2f7ff0", "#1d5ccc"), (0.0, 0.08, 0.12), (0.05, 0.08, 0)),
                         (_pencil(0.85, 0.06, "#ff5f8f", "#ffe07a"), (0.10, 0.0, 0.12), (0, 0.32, 0))):
        group(ps, loc=loc, rot=rot)
    ink = mat("#2e2320", rough=0.25, coat=0.5)
    for x in (-0.11, 0.11):
        sphere(0.035, loc=(x, -0.27, 0.32), m=ink, scale=(1, 0.5, 1.2))
        sphere(0.05, loc=(x * 1.55, -0.255, 0.24), m=mat("#ff8fa8", rough=0.5), scale=(1.2, 0.3, 0.7))
    tube([(-0.04, -0.275, 0.25), (0, -0.282, 0.23), (0.04, -0.275, 0.25)], 0.011, ink)


def _crayon(L, r, col):
    c = mat(col, rough=0.5, coat=0.2)
    p = [cyl(r, L * 0.8, loc=(0, 0, L * 0.4), m=c, bevel=r * 0.25),
         cyl(r * 0.98, L * 0.14, loc=(0, 0, L * 0.87), m=c, r2=r * 0.42, bevel=0.0),
         sphere(r * 0.42, loc=(0, 0, L * 0.94), m=c, scale=(1, 1, 0.5))]
    wrap = mat(col, rough=0.7)
    p.append(cyl(r * 1.06, L * 0.56, loc=(0, 0, L * 0.42), m=mat("#fff4e4", rough=0.7), bevel=0.01))
    p.append(cyl(r * 1.075, L * 0.36, loc=(0, 0, L * 0.42), m=wrap, bevel=0.01))
    dark = mat("#2e2320", rough=0.6)
    for z in (0.17, 0.67):
        p.append(torus(r * 1.07, 0.011, loc=(0, 0, L * z), m=dark))
    return p


def v3():  # 크레파스 세 자루
    for col, x, y, L, ry in (("#2f7ff0", -0.17, 0.02, 0.95, -0.22), ("#f0343f", 0.0, -0.04, 1.1, 0.0), ("#ffbe14", 0.17, 0.03, 0.9, 0.24)):
        group(_crayon(L, 0.085, col), loc=(x, y, 0), rot=(0, ry, 0))
    from kit import settle
    settle()


def _marker(L, body, cap, rz=0.0, loc=(0, 0, 0)):
    w, d = 0.17, 0.12
    b, c = mat(body, rough=0.3, coat=0.6), mat(cap, rough=0.3, coat=0.6)
    hb = L * 0.66; hc = L * 0.34
    p = [slab(rrect(w, d, 0.05), hb, b, loc=(0, 0, hb / 2), bevel=0.025, subsurf=1),
         slab(rrect(w + 0.012, d + 0.012, 0.055), hc, c, loc=(0, 0, hb + hc / 2 - 0.02), bevel=0.03, subsurf=1),
         slab(rrect(w + 0.014, d + 0.014, 0.056), 0.14, mat("#fff4e4", rough=0.4, coat=0.3), loc=(0, 0, hb * 0.5), bevel=0.01, subsurf=1),
         box((0.045, 0.03, hc * 0.8), loc=(0, -d / 2 - 0.02, hb + hc * 0.42), m=c, bevel=0.012),
         slab(rrect(w * 0.7, d * 0.7, 0.04), 0.05, c, loc=(0, 0, 0.02), bevel=0.015)]
    return group(p, loc=loc, rot=(0, 0, rz))


def v4():  # 형광펜 두 자루
    _marker(0.95, "#8fdc2c", "#4fae12", rz=0.25, loc=(-0.13, 0.03, 0))
    _marker(0.85, "#ff8a2a", "#f05f00", rz=-0.3, loc=(0.13, -0.04, 0))


def _front(o, x, z):
    """물체 o 앞면(-y에서 쏜 광선이 닿는 곳)의 점."""
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, nor, _ = o.ray_cast(Vector((x, -3, z)) - o.location, Vector((0, 1, 0)), depsgraph=dg)
    return (loc + o.location) if ok else Vector((x, -0.2, z))


def v5():  # 곰돌이 분홍 필통
    import bpy
    pink = mat("#ff6f9f", rough=0.75, sheen=0.15)
    cream = mat("#fff0e0", rough=0.6)
    ink = mat("#2e2320", rough=0.25, coat=0.5)
    group(_pencil(0.8, 0.06, "#ffc21a", "#7fc8ff"), loc=(0.2, 0.0, 0.22), rot=(0, 0.35, 0))
    group(_pen(0.82, 0.055, "#7a5cf0", "#5a3ed0"), loc=(0.06, 0.02, 0.22), rot=(0, 0.1, 0))
    body = puff(0.95, 0.6, 0.46, pink, loc=(0, 0, 0.30), rot=(math.pi / 2, 0, 0), pinch=0.06, edge=0.03)
    bpy.context.view_layer.update()
    zip_m = mat("#ffd23a", rough=0.25, metal=1.0)
    tube([(x, 0, 0.595) for x in (-0.42, -0.2, 0.0, 0.2, 0.42)], 0.018, mat("#d9406e", rough=0.6))
    box((0.055, 0.025, 0.11), loc=(-0.27, -0.05, 0.54), m=zip_m, bevel=0.012)
    for sx in (-1, 1):
        sphere(0.13, loc=(sx * 0.31, 0.02, 0.60), m=pink, scale=(1, 0.6, 0.92))
        sphere(0.075, loc=(sx * 0.31, -0.05, 0.61), m=mat("#ffc2d4", rough=0.7), scale=(1, 0.4, 0.9))
    p = _front(body, 0, 0.25)
    sphere(0.14, loc=(p.x, p.y + 0.03, p.z), m=cream, scale=(1.25, 0.45, 0.9))
    sphere(0.045, loc=(p.x, p.y - 0.035, p.z + 0.05), m=ink, scale=(1.35, 0.7, 0.9))
    for x in (-0.18, 0.18):
        e = _front(body, x, 0.37)
        sphere(0.038, loc=(e.x, e.y + 0.005, e.z), m=ink, scale=(1, 0.5, 1.2))
        b = _front(body, x * 1.45, 0.25)
        sphere(0.06, loc=(b.x, b.y + 0.01, b.z), m=mat("#ff4f80", rough=0.6), scale=(1.2, 0.3, 0.7))
