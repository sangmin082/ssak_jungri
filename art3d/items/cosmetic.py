"""화장품 5종: 립스틱, 손거울 콤팩트, 분홍 향수병, 민트 매니큐어, 펌프 로션."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab, heart_pts, rrect

CREAM = "#fff6ea"
GOLD = dict(color="#e9b949", rough=0.25, metal=1.0)


def gold():
    return mat(**GOLD)


def heart_front(s, loc, color, depth=0.03):
    return slab(heart_pts(s), depth, mat(color, rough=0.3, coat=0.5), loc=loc,
                rot=(math.pi / 2, 0, 0), bevel=min(0.012, depth * 0.4))


def _slant(o, z0, k):
    """z0보다 위 꼭짓점을 x에 따라 비스듬히 깎는다 (립스틱 끝)."""
    for v in o.data.vertices:
        if v.co.z > z0:
            v.co.z -= k * (v.co.x + 0.115)


def v1():  # 립스틱 (뚜껑은 옆에 눕힘)
    lilac = mat("#b99cf2", rough=0.3, coat=0.6)
    lathe([(0, 0), (0.17, 0), (0.2, 0.03), (0.2, 0.42), (0.18, 0.45), (0, 0.45)], lilac)
    lathe([(0, 0.44), (0.175, 0.44), (0.175, 0.56), (0, 0.56)], gold())
    lathe([(0, 0.55), (0.135, 0.55), (0.135, 0.68), (0, 0.68)], gold())
    o = lathe([(0, 0.66), (0.115, 0.66), (0.115, 0.9), (0.115, 1.02), (0.11, 1.06), (0, 1.06)],
              mat("#f0507a", rough=0.22, coat=0.7))
    _slant(o, 0.8, 1.1)
    heart_front(0.14, (0, -0.205, 0.23), CREAM, depth=0.03)


def v2():  # 열린 손거울 콤팩트
    pink = mat("#ffa3bd", rough=0.3, coat=0.6)
    deep = mat("#ee86a6", rough=0.3, coat=0.6)
    cyl(0.48, 0.14, loc=(0, 0, 0.07), m=pink, bevel=0.04)
    cyl(0.36, 0.03, loc=(0, 0, 0.14), m=mat("#f9cfb4", rough=0.7, sheen=0.4), bevel=0.01)
    torus(0.37, 0.02, loc=(0, 0, 0.145), m=gold())
    # 경첩
    cyl(0.05, 0.22, loc=(0, 0.47, 0.15), m=gold(), rot=(0, math.pi / 2, 0), bevel=0.01)
    t = math.radians(14)
    n = (0, -math.cos(t), math.sin(t))
    c = (0, 0.47 + 0.48 * math.sin(t), 0.15 + 0.48 * math.cos(t))
    rot = (math.pi / 2 - t, 0, 0)
    cyl(0.48, 0.09, loc=c, m=deep, rot=rot, bevel=0.035)
    mc = tuple(c[i] + n[i] * 0.046 for i in range(3))
    cyl(0.39, 0.02, loc=mc, m=mat("#cfe9f8", rough=0.04, coat=1.0), rot=rot, bevel=0.006)
    torus(0.40, 0.022, loc=mc, m=gold(), rot=rot)
    # 거울 반짝임 줄 두 개
    up = (0, math.sin(t), math.cos(t))
    def on(u, v):
        return (mc[0] + u, mc[1] + up[1] * v + n[1] * 0.015, mc[2] + up[2] * v + n[2] * 0.015)
    shine = mat(CREAM, rough=0.2, emit=0.8)
    tube([on(-0.24, -0.02), on(-0.06, 0.2)], 0.022, shine)
    tube([on(-0.2, -0.16), on(0.06, 0.14)], 0.022, shine)


def v3():  # 분홍 향수병 + 공 모양 분무기
    glass = mat("#ffe3ec", rough=0.06, trans=1.0)
    box((0.62, 0.36, 0.56), loc=(0, 0, 0.30), m=glass, bevel=0.12)
    box((0.52, 0.27, 0.40), loc=(0, 0, 0.255), m=mat("#ff8fb0", rough=0.15, coat=0.5), bevel=0.09)
    heart_front(0.17, (0, -0.19, 0.30), CREAM, depth=0.03)
    cyl(0.09, 0.08, loc=(0, 0, 0.61), m=gold(), bevel=0.02)
    box((0.22, 0.2, 0.16), loc=(0, 0, 0.72), m=mat("#ffd36e", rough=0.3, coat=0.6), bevel=0.05)
    pink = mat("#ff7aa2", rough=0.35, coat=0.4)
    tube([(-0.08, 0, 0.75), (-0.25, 0, 0.86), (-0.42, 0, 0.84)], 0.022, pink)
    sphere(0.12, loc=(-0.5, 0, 0.78), m=pink, scale=(0.95, 0.95, 1.15))
    cyl(0.015, 0.12, loc=(-0.5, 0, 0.6), m=gold(), bevel=0)
    cyl(0.045, 0.1, loc=(-0.5, 0, 0.52), m=mat("#ffd36e", rough=0.6, sheen=0.5), r2=0.015, bevel=0)


def v4():  # 민트 매니큐어
    glass = mat("#effaf6", rough=0.05, trans=1.0)
    box((0.58, 0.42, 0.46), loc=(0, 0, 0.23), m=glass, bevel=0.12)
    box((0.5, 0.34, 0.36), loc=(0, 0, 0.21), m=mat("#7fd4b2", rough=0.12, coat=0.8), bevel=0.1)
    cyl(0.1, 0.08, loc=(0, 0, 0.49), m=mat(CREAM, rough=0.3), bevel=0.02)
    lathe([(0, 0.5), (0.115, 0.5), (0.125, 0.53), (0.125, 0.93), (0.1, 0.97), (0, 0.97)],
          mat("#6c5590", rough=0.28, coat=0.6))
    # 반짝이 별(작은 네모 둘을 엇갈려)
    for r in (0, math.pi / 4):
        box((0.06, 0.012, 0.06), loc=(-0.12, -0.215, 0.26), m=mat(CREAM, rough=0.2, emit=0.4),
            bevel=0.005, rot=(0, r, 0))


def v5():  # 펌프 로션
    peach = mat("#ffaa78", rough=0.3, coat=0.6)
    lathe([(0, 0), (0.25, 0), (0.29, 0.04), (0.3, 0.12), (0.3, 0.58), (0.27, 0.66),
           (0.17, 0.72), (0.12, 0.74), (0, 0.74)], peach)
    ivory = mat("#fbf3e6", rough=0.3, coat=0.5)
    cyl(0.13, 0.1, loc=(0, 0, 0.78), m=ivory, bevel=0.03)
    cyl(0.04, 0.16, loc=(0, 0, 0.9), m=ivory, bevel=0.01)
    box((0.16, 0.16, 0.09), loc=(0, 0, 1.0), m=ivory, bevel=0.035)
    tube([(0.04, 0, 1.0), (-0.12, 0, 1.0), (-0.27, 0, 0.98)], 0.035, ivory)
    # 라벨 + 초록 잎
    lab = slab(rrect(0.34, 0.3, 0.06), 0.03, mat("#fff4dc", rough=0.5), loc=(0, -0.3, 0.34),
               rot=(math.pi / 2, 0, 0), bevel=0.01)
    leaf = [(0.075 * math.sin(math.pi * i / 16), -0.11 + 0.22 * i / 16) for i in range(17)]
    leaf += [(-0.075 * math.sin(math.pi * i / 16), -0.11 + 0.22 * i / 16) for i in range(15, 0, -1)]
    slab(leaf, 0.025, mat("#6fc59c", rough=0.35, coat=0.4), loc=(0, -0.325, 0.34),
         rot=(math.pi / 2, 0.35, 0), bevel=0.008)
