"""과일 5종."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab

STEM = "#6b4630"

def leaf_pts(L, W, n=14):
    r = [(W * math.sin(math.pi * i / n) ** 0.9 * (1 - 0.25 * i / n), L * i / n) for i in range(n + 1)]
    return r + [(-x, y) for (x, y) in reversed(r[1:-1])]

def leaf(loc, L, W, rot, col="#5fb35f"):
    o = slab(leaf_pts(L, W), 0.02, mat(col, rough=0.4, coat=0.4), loc=loc, bevel=0.007)
    o.rotation_mode = "ZXY"; o.rotation_euler = rot
    return o

def v1():  # 빨간 사과
    red = mat("#e2414b", rough=0.25, coat=0.7)
    prof = [(0, 0.06), (0.12, 0.03), (0.28, 0.06), (0.40, 0.18), (0.44, 0.34), (0.42, 0.52),
            (0.34, 0.66), (0.22, 0.70), (0.10, 0.66), (0.03, 0.60), (0, 0.59)]
    lathe(prof, red)
    tube([(0, 0, 0.58), (0.01, 0, 0.70), (0.05, 0, 0.82)], 0.022, mat(STEM, rough=0.6))
    leaf((0.04, 0, 0.76), 0.26, 0.10, (0.9, 0, -1.9))

def v2():  # 연두 서양배
    green = mat("#b4d455", rough=0.3, coat=0.6)
    prof = [(0, 0.03), (0.14, 0.0), (0.30, 0.05), (0.38, 0.16), (0.39, 0.30), (0.33, 0.44), (0.22, 0.56),
            (0.17, 0.68), (0.15, 0.80), (0.11, 0.90), (0.04, 0.94), (0, 0.935)]
    lathe(prof, green)
    tube([(0, 0, 0.92), (0.02, 0, 1.02), (0.07, 0, 1.10)], 0.022, mat(STEM, rough=0.6))
    leaf((0.04, 0, 1.03), 0.24, 0.09, (0.8, 0, -1.6), col="#6fbf5c")

def _banana(y, z, rz, scale, col):
    pts, radii = [], []
    n = 9
    for i in range(n):
        t = i / (n - 1)
        a = math.radians(-15 - 140 * t)
        pts.append((0.55 * math.cos(a) * scale, 0, 0.62 * scale + 0.52 * math.sin(a) * scale))
        radii.append(0.35 + 0.75 * math.sin(math.pi * min(1, t * 1.1)) ** 0.6 if 0 < t else 0.4)
    radii[-1] = 0.3
    objs = [tube(pts, 0.11 * scale, mat(col, rough=0.35, coat=0.5), radii=radii)]
    tx, ty, tz = pts[-1]
    objs.append(sphere(0.035 * scale, loc=(tx, ty, tz), m=mat("#5a3a26", rough=0.5)))
    return group(objs, loc=(0, y, z), rot=(0, 0, rz))

def v3():  # 바나나 세 개 송이
    _banana(0.12, 0.12, 0.25, 1.0, "#f4cf3e")
    _banana(0.0, 0.05, 0.0, 1.0, "#f8d64a")
    _banana(-0.14, 0.0, -0.22, 1.0, "#f4cf3e")
    tube([(0.50, 0.0, 0.42), (0.56, 0.0, 0.52), (0.58, 0.0, 0.62)], 0.05, mat("#8fa24a", rough=0.5))
    sphere(0.05, loc=(0.58, 0, 0.64), m=mat("#5a3a26", rough=0.5))

def v4():  # 오렌지 + 반달 조각
    peel = pattern("#f59324", "#f8a83e", "dots", scale=40, rough=0.45, coat=0.4)
    lathe([(0, 0.02), (0.20, 0.0), (0.36, 0.08), (0.43, 0.26), (0.43, 0.42), (0.36, 0.60), (0.20, 0.69), (0.05, 0.69), (0, 0.67)], peel)
    cyl(0.03, 0.04, loc=(0, 0, 0.69), m=mat("#6a8a3a", rough=0.5), bevel=0.01)
    leaf((0.02, 0, 0.70), 0.22, 0.09, (1.0, 0, -2.2))
    # 조각: 반원 판(껍질) + 과육 + 결
    n = 20
    half = [(0.27 * math.cos(math.pi * i / n), 0.27 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    inner = [(0.235 * math.cos(math.pi * i / n), 0.235 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    objs = [slab(half, 0.08, mat("#f59324", rough=0.45, coat=0.4), bevel=0.015),
            slab(inner, 0.085, mat("#ffc75a", rough=0.25, coat=0.6), bevel=0.01)]
    for k in range(1, 5):
        a = math.pi * k / 5
        objs.append(box((0.21, 0.012, 0.09), loc=(0.105 * math.cos(a), 0.105 * math.sin(a), 0), m=mat("#fff0c8", rough=0.4),
                        bevel=0.004, rot=(0, 0, a)))
    group(objs, loc=(0.42, -0.32, 0.0), rot=(math.pi / 2, 0, -0.35))

def v5():  # 보라 포도송이
    grape = [mat("#8a5cc8", rough=0.2, coat=0.8), mat("#9a6ad6", rough=0.2, coat=0.8), mat("#7b4fb8", rough=0.2, coat=0.8)]
    rows = [(4, 0.80), (4, 0.64), (3, 0.48), (3, 0.33), (2, 0.19), (1, 0.07)]
    r = 0.105
    k = 0
    for ri, (n, z) in enumerate(rows):
        w = (n - 1) * r * 1.75
        for i in range(n):
            x = -w / 2 + i * r * 1.75 + (0.03 if ri % 2 else -0.02)
            for y in ((-0.07,) if n == 1 else (-0.08, 0.08)):
                sphere(r, loc=(x, y + (0.02 if i % 2 else 0), z), m=grape[k % 3], scale=(1, 1, 1.08)); k += 1
    tube([(0, 0.0, 0.84), (0.0, 0.0, 0.98), (0.06, 0.0, 1.06)], 0.025, mat("#7a5a3a", rough=0.6))
    leaf((0.02, 0.0, 0.96), 0.30, 0.14, (0.9, 0, -1.8), col="#6fbf5c")
