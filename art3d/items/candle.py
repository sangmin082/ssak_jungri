"""양초 5종."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab

CREAM = "#ffe2b4"

def heart_pts(s=1.0, n=40):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x * s / 17, (y + 2) * s / 17))
    return pts

def heart_front(s, loc, color, depth=0.03, rot_z=0.0):
    """정면(-y)을 보는 하트 판."""
    return slab(heart_pts(s), depth, mat(color, rough=0.3, coat=0.5), loc=loc,
                rot=(math.pi / 2, 0, rot_z), bevel=min(0.012, depth * 0.4))

def flame(x, y, z, s=1.0):
    """심지 + 물방울 모양 불꽃: 바깥 주황 + 앞으로 내민 노란 속불."""
    cyl(0.012 * s, 0.07 * s, loc=(x, y, z + 0.03 * s), m=mat("#3a2a22", rough=0.6), bevel=0)
    prof = [(0.0, 0.0), (0.035, 0.01), (0.06, 0.05), (0.062, 0.09), (0.045, 0.14), (0.02, 0.19), (0.0, 0.22)]
    lathe([(r * s, h * s) for r, h in prof], mat("#ff8c00", emit=0.35, rough=0.35, coat=0.5), loc=(x, y, z + 0.04 * s))
    core = [(0.0, 0.0), (0.026, 0.01), (0.036, 0.045), (0.025, 0.09), (0.0, 0.125)]
    lathe([(r * s, h * s) for r, h in core], mat("#ffe24a", emit=0.8, rough=0.35), loc=(x, y - 0.03 * s, z + 0.05 * s))

def pillar(r, h, m):
    prof = [(0, 0), (r - 0.04, 0), (r, 0.04), (r, h - 0.03), (r - 0.03, h), (0, h - 0.015)]
    lathe(prof, m)

def drips(r, h, m, angles_lens, thick=0.045):
    """윗가장자리에 흘러내린 촛농: 둥근 테 + 아래로 늘어진 방울들."""
    torus(r - 0.01, thick * 0.8, loc=(0, 0, h - 0.02), m=m)
    cyl(r - 0.01, 0.03, loc=(0, 0, h - 0.005), m=m, bevel=0.012)
    for a, ln in angles_lens:
        a = math.radians(a)
        x, y = (r + 0.005) * math.cos(a), (r + 0.005) * math.sin(a)
        tube([(x, y, h - 0.01), (x, y, h - ln * 0.5), (x, y, h - ln)], thick * 0.9, m, radii=[1.0, 0.85, 1.15])
        sphere(thick * 1.05, loc=(x, y, h - ln), m=m)

def v1():  # 크림색 기둥 초, 촛농
    wax = mat(CREAM, rough=0.45, coat=0.2)
    pillar(0.30, 0.78, wax)
    drips(0.30, 0.78, mat("#fff1da", rough=0.35, coat=0.3), [(-90, 0.22), (-125, 0.12), (-55, 0.32), (-20, 0.14), (200, 0.2), (40, 0.18)])
    flame(0, 0, 0.80, 1.35)

def v2():  # 보라 유리병 초 + 하트 라벨
    glass = mat("#f4ecff", rough=0.05, trans=1.0)
    prof = [(0, 0), (0.30, 0), (0.33, 0.04), (0.34, 0.62), (0.31, 0.66), (0.30, 0.62), (0.30, 0.05), (0, 0.05)]
    lathe(prof, glass)
    lathe([(0, 0.05), (0.295, 0.05), (0.298, 0.50), (0.28, 0.52), (0, 0.51)], mat("#a98ee8", rough=0.35, coat=0.3))
    # 라벨
    cyl(0.17, 0.03, loc=(0, -0.335, 0.30), m=mat(CREAM, rough=0.5), rot=(math.pi / 2, 0, 0), bevel=0.01)
    heart_front(0.17, (0, -0.355, 0.26), "#ef6f8a", depth=0.025)
    flame(0, 0, 0.51, 1.35)

def v3():  # 받침대 위 분홍 줄무늬 가는 초
    gold = mat("#f2c25a", metal=1.0, rough=0.25)
    lathe([(0, 0), (0.44, 0), (0.47, 0.03), (0.46, 0.07), (0.40, 0.06), (0.12, 0.08), (0.10, 0.18),
           (0.13, 0.22), (0.13, 0.26), (0, 0.26)], gold)
    torus(0.09, 0.025, loc=(0.48, 0, 0.08), m=gold, rot=(math.pi / 2, 0, 0))
    pink = mat("#f59ab8", rough=0.4, coat=0.3)
    lathe([(0, 0.24), (0.085, 0.24), (0.085, 0.98), (0.07, 1.01), (0, 1.01)], pink)
    pts = []
    for i in range(60):
        t = i / 59
        a = t * 2 * math.pi * 3.2
        pts.append((0.083 * math.cos(a), 0.083 * math.sin(a), 0.28 + 0.70 * t))
    tube(pts, 0.018, mat("#e2537f", rough=0.4, coat=0.3), res=4)
    flame(0, 0, 1.01, 1.3)

def _tealight(x, y, color):
    cup = mat(color, rough=0.3, coat=0.5)
    lathe([(0, 0), (0.17, 0), (0.19, 0.02), (0.2, 0.17), (0.18, 0.18), (0.175, 0.03), (0, 0.03)], cup, loc=(x, y, 0))
    cyl(0.178, 0.12, loc=(x, y, 0.09), m=mat(CREAM, rough=0.45), bevel=0.02)
    flame(x, y, 0.15, 1.1)

def v4():  # 작은 티라이트 세 개
    _tealight(-0.22, 0.12, "#f2a7b8")
    _tealight(0.22, 0.12, "#7fb6e8")
    _tealight(0.0, -0.22, "#f6c64f")

def v5():  # 민트 기둥 초 + 하얀 촛농 + 하트
    mint = mat("#7fd1b4", rough=0.4, coat=0.3)
    pillar(0.36, 0.62, mint)
    drips(0.36, 0.62, mat("#fff6ea", rough=0.3, coat=0.4), [(-90, 0.18), (-125, 0.26), (-60, 0.12), (-25, 0.22), (-160, 0.14), (20, 0.2), (160, 0.2)], thick=0.05)
    heart_front(0.17, (0, -0.37, 0.24), "#f07a8f", depth=0.04)
    flame(0, 0, 0.64, 1.35)
