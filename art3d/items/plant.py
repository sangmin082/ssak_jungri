"""화분·식물 5종."""
import math
from kit import mat, pattern, lathe, lathe_mod, cyl, torus, sphere, box, group, tube, slab
from candle import heart_pts

SOIL = "#6b4630"

def pot(r_bot, r_top, h, m, rim_m=None, rim=0.05, loc=(0, 0, 0)):
    prof = [(0, 0), (r_bot - 0.03, 0), (r_bot, 0.03), (r_top, h - rim), (r_top + 0.035, h - rim + 0.01),
            (r_top + 0.04, h), (r_top - 0.02, h + 0.005), (r_top - 0.04, h - 0.06), (0, h - 0.06)]
    lathe(prof, m, loc=loc)
    if rim_m:
        torus(r_top + 0.015, rim * 0.55, loc=(loc[0], loc[1], loc[2] + h - rim * 0.5), m=rim_m)
    cyl(r_top - 0.03, 0.03, loc=(loc[0], loc[1], loc[2] + h - 0.05), m=mat(SOIL, rough=0.9), bevel=0.01)

def flower(loc, petal_col, r=0.07, n=5, center="#f6c64f"):
    x, y, z = loc
    pm = mat(petal_col, rough=0.45, coat=0.3)
    for i in range(n):
        a = 2 * math.pi * i / n
        o = sphere(r, loc=(x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), z), m=pm, scale=(1.0, 0.75, 0.45))
        o.rotation_euler = (0, 0, a)
    sphere(r * 0.55, loc=(x, y, z + r * 0.15), m=mat(center, rough=0.4))

def v1():  # 보라 화분 선인장 + 분홍 꽃
    pot(0.22, 0.30, 0.38, mat("#a990e6", rough=0.35, coat=0.5), rim_m=mat("#8f74d6", rough=0.35, coat=0.5))
    cm = pattern("#5fb784", "#eaf6d8", "dots", scale=16, rough=0.5, coat=0.2)
    prof = [(0.0, 0.30), (0.20, 0.30), (0.22, 0.45), (0.22, 0.75), (0.19, 0.90), (0.12, 0.98), (0.0, 1.0)]
    lathe_mod(prof, lambda a, z: 1 + 0.07 * math.cos(8 * a), cm)
    flower((0.0, -0.03, 1.0), "#f27aa3", r=0.1)

def _monstera_leaf(L, W):
    right, n = [], 30
    cuts = (0.28, 0.44, 0.60, 0.76)
    for i in range(n + 1):
        t = i / n
        w = W * (math.sin(math.pi * (0.12 + 0.88 * t)) ** 0.55) * (1 - 0.15 * t)
        right.append((w, t * L))
        for c in cuts:
            if abs(t - c) < 0.5 / n:
                right[-1] = (w * 0.38, t * L + 0.012)
    right.append((0.0, L))
    left = [(-x, y) for (x, y) in reversed(right[1:-1])]
    return [(0, 0.04 * L)] + right + left

def v2():  # 테라코타 화분 몬스테라
    pot(0.20, 0.28, 0.42, mat("#d9804e", rough=0.6), rim_m=mat("#c56f40", rough=0.6))
    green = mat("#3f9e64", rough=0.4, coat=0.4)
    light = mat("#56b676", rough=0.4, coat=0.4)
    stem = mat("#5f9e5a", rough=0.5)
    # (부채 각, 앞뒤 기울기, 잎 길이, 줄기 끝 높이, 앞뒤 위치)
    leaves = [(-1.05, 1.15, 0.36, 0.32, 0.10), (1.05, 1.15, 0.36, 0.32, 0.10), (-0.5, 1.25, 0.42, 0.50, 0.02),
              (0.55, 1.25, 0.42, 0.48, 0.02), (0.0, 1.30, 0.44, 0.62, -0.06)]
    for i, (fan, tilt, L, top, yy) in enumerate(leaves):
        bx, bz = 0.55 * top * math.sin(fan), 0.36 + top * math.cos(fan) * 0.9
        tube([(0, 0, 0.34), (bx * 0.4, yy, 0.36 + top * 0.5), (bx, yy, bz)], 0.018, stem)
        o = slab(_monstera_leaf(L, L * 0.48), 0.02, green if i % 2 else light, loc=(bx, yy, bz), bevel=0.006)
        o.rotation_euler = (tilt, fan, 0)

def v3():  # 민트 그릇 다육이 (작은 얼굴)
    bowl = mat("#8fd8c0", rough=0.35, coat=0.5)
    lathe([(0, 0), (0.24, 0), (0.30, 0.03), (0.40, 0.14), (0.44, 0.30), (0.46, 0.34), (0.42, 0.35), (0.38, 0.26), (0, 0.24)], bowl)
    cyl(0.40, 0.03, loc=(0, 0, 0.30), m=mat(SOIL, rough=0.9), bevel=0.01)
    cols = [mat("#7fbf9c", rough=0.4, coat=0.4), mat("#9ad0a0", rough=0.4, coat=0.4), mat("#c3e6a6", rough=0.4, coat=0.4)]
    prof = [(0, 0), (0.05, 0.02), (0.075, 0.08), (0.07, 0.15), (0.04, 0.21), (0, 0.24)]
    for ring, (n, rad, sc, tilt) in enumerate([(9, 0.20, 1.15, 1.15), (7, 0.11, 1.0, 0.75), (5, 0.04, 0.85, 0.35)]):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * ring) / n
            o = lathe([(r * sc, h * sc) for r, h in prof], cols[ring],
                      loc=(rad * math.cos(a), rad * math.sin(a), 0.30 + ring * 0.03))
            o.scale = (0.6, 1, 1)
            o.rotation_euler = (0, tilt, a)
    ink = mat("#3a2a24", rough=0.3)
    for s in (-1, 1):
        tube([(s * 0.11 - 0.035, -0.425, 0.19), (s * 0.11, -0.44, 0.165), (s * 0.11 + 0.035, -0.425, 0.19)], 0.012, ink)
        sphere(0.04, loc=(s * 0.2, -0.40, 0.14), m=mat("#f6a3bb", rough=0.6), scale=(1, 0.4, 0.7))

def _tulip(x, y, z, col, tilt=(0, 0)):
    m = mat(col, rough=0.4, coat=0.4)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.3
        o = sphere(0.09, loc=(x + 0.038 * math.cos(a), y + 0.038 * math.sin(a), z + 0.09), m=m, scale=(0.75, 0.55, 1.25))
        o.rotation_mode = "ZXY"
        o.rotation_euler = (0.18, 0, a + math.pi / 2)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.3 + math.pi / 3
        o = sphere(0.087, loc=(x + 0.028 * math.cos(a), y + 0.028 * math.sin(a), z + 0.085), m=m, scale=(0.7, 0.5, 1.15))
        o.rotation_mode = "ZXY"
        o.rotation_euler = (0.1, 0, a + math.pi / 2)

def v4():  # 파란 꽃병 튤립
    vase = mat("#6aa6ea", rough=0.25, coat=0.6)
    lathe([(0, 0), (0.18, 0), (0.22, 0.03), (0.26, 0.14), (0.25, 0.28), (0.15, 0.42), (0.11, 0.5),
           (0.13, 0.56), (0.15, 0.58), (0.12, 0.59), (0.09, 0.52), (0, 0.5)], vase)
    stem = mat("#5f9e5a", rough=0.5)
    heads = [((0.0, -0.02, 0.98), "#f07a8f"), ((-0.2, 0.02, 0.86), "#f6c64f"), ((0.21, 0.0, 0.88), "#f59ab8")]
    for (x, y, z), col in heads:
        tube([(0, 0, 0.5), (x * 0.4, y, 0.7), (x, y, z)], 0.017, stem)
        _tulip(x, y, z - 0.02, col)
    lm = mat("#6fbf73", rough=0.45, coat=0.3)
    for s in (-1, 1):
        pts = [(0, 0)] + [(0.045 * math.sin(math.pi * t / 10) * (1 if k == 0 else -1), 0.42 * t / 10) for k in (0,) for t in range(1, 10)]
        blade = [(0.05 * math.sin(math.pi * t / 12), 0.42 * t / 12) for t in range(13)]
        blade += [(-0.05 * math.sin(math.pi * t / 12), 0.42 * t / 12) for t in range(11, 0, -1)]
        blade = [(x * 1.6, y * 1.25) for x, y in blade]
        o = slab(blade, 0.015, lm, loc=(s * 0.05, -0.06, 0.50), bevel=0.005)
        o.rotation_euler = (1.35, s * 0.6, 0)

def v5():  # 매달린 화분과 하트 잎 덩굴
    pm = pattern("#fff1e0", "#7fb6e8", "stripes", scale=6, rough=0.35, coat=0.5)
    lathe([(0, 0.55), (0.14, 0.55), (0.24, 0.60), (0.32, 0.72), (0.34, 0.80), (0.31, 0.81), (0, 0.78)], pm)
    rope = mat("#c8a27a", rough=0.8, sheen=0.3)
    for i in range(3):
        a = 2 * math.pi * i / 3 - math.pi / 2
        tube([(0.31 * math.cos(a), 0.31 * math.sin(a), 0.78), (0, 0, 1.22)], 0.01, rope)
    torus(0.05, 0.014, loc=(0, 0, 1.26), m=mat("#c9a56a", metal=1.0, rough=0.3), rot=(math.pi / 2, 0, 0))
    green = mat("#6cc074", rough=0.45, coat=0.3)
    dark = mat("#4fa15c", rough=0.45, coat=0.3)
    vine = mat("#5f9e5a", rough=0.5)
    # 위로 솟은 잎
    for i, a in enumerate((0.2, 1.4, 2.6, 3.8, 5.0)):
        x, y = 0.15 * math.cos(a), 0.15 * math.sin(a)
        o = slab(heart_pts(0.15), 0.02, green if i % 2 else dark, loc=(x, y, 0.84), bevel=0.006)
        o.rotation_mode = "ZXY"; o.rotation_euler = (-1.0, 0, a + math.pi / 2 + math.pi)
    # 아래로 늘어진 덩굴
    for k, (x0, ln, ph) in enumerate(((-0.26, 0.62, 0.0), (0.0, 0.78, 1.0), (0.26, 0.55, 2.0))):
        y0 = -0.18
        pts = [(x0 * 0.9, y0, 0.78)] + [(x0 + 0.05 * math.sin(ph + j), y0 - 0.06, 0.70 - ln * j / 5) for j in range(1, 6)]
        tube(pts, 0.012, vine)
        for j in range(1, 6):
            px, py, pz = pts[j]
            s = 1 if j % 2 else -1
            o = slab(heart_pts(0.13), 0.02, green if (j + k) % 2 else dark, loc=(px + s * 0.05, py - 0.03, pz), bevel=0.006)
            o.rotation_euler = (math.pi / 2 - 0.2, 0, s * 0.5 + math.pi)
