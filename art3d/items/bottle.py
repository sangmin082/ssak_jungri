"""병 5종: 물통, 우유병, 테이크아웃 컵, 오렌지 주스, 별빛 물약병."""
import math
from kit import mat, pattern, lathe, cyl, sphere, torus, tube, slab, group, heart_pts, star_pts

FRONT = (math.pi / 2, 0, 0)   # 판의 앞면이 카메라(-y)를 보게


def _drop_pts(s=1.0, n=40):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        pts.append((0.5 * s * math.sin(t) * math.sin(t / 2) ** 1.2, s * 0.55 * (-math.cos(t))))
    return pts


def _glass(prof, tint="#ffffff"):
    return lathe(prof, mat(tint, rough=0.05, trans=1.0))


def v1():  # 고리 달린 파란 물통
    blue = mat("#2a86e6", rough=0.3, coat=0.6)
    pink = mat("#f2457d", rough=0.3, coat=0.6)
    cream = mat("#fff4e4", rough=0.4, coat=0.3)
    lathe([(0, 0), (0.22, 0), (0.26, 0.04), (0.27, 0.12), (0.27, 0.66), (0.25, 0.74), (0.18, 0.80), (0.16, 0.82), (0, 0.82)], blue)
    lathe([(0.255, 0.26), (0.278, 0.27), (0.278, 0.53), (0.255, 0.54)], cream)
    slab(_drop_pts(0.17), 0.03, blue, loc=(0, -0.285, 0.40), rot=FRONT, bevel=0.012)
    lathe([(0, 0.80), (0.18, 0.80), (0.195, 0.82), (0.195, 0.93), (0.17, 0.96), (0, 0.96)], pink)
    cyl(0.06, 0.12, loc=(0, 0, 1.0), m=pink, bevel=0.025)
    torus(0.11, 0.032, loc=(0.25, 0, 0.88), m=pink, rot=(math.pi / 2, 0, 0))


def v2():  # 젖소 무늬 우유병
    milk = mat("#fff7ec", rough=0.12, coat=0.8)
    lathe([(0, 0), (0.23, 0), (0.26, 0.04), (0.265, 0.50), (0.24, 0.62), (0.17, 0.72), (0.0, 0.73)], milk)
    _glass([(0.175, 0.70), (0.15, 0.76), (0.14, 0.80), (0.152, 0.84), (0.137, 0.86), (0.122, 0.84), (0.122, 0.78), (0.15, 0.70)])
    lathe([(0, 0.82), (0.158, 0.82), (0.163, 0.87), (0.152, 0.91), (0, 0.92)], mat("#3d9cf0", rough=0.25, coat=0.6))
    for x, z, s in ((-0.17, 0.36, 0.09), (0.19, 0.22, 0.075), (0.10, 0.52, 0.06), (-0.2, 0.12, 0.05)):
        y = -math.sqrt(max(0.0, 0.268 ** 2 - x * x))
        o = sphere(s, loc=(x, y * 0.97, z), m=mat("#3a2c2a", rough=0.3, coat=0.5), scale=(1.2, 0.25, 0.9))
        o.rotation_euler = (0, 0, math.atan2(x, -y))
    # 분홍 코 스티커
    sphere(0.085, loc=(0, -0.268, 0.29), m=mat("#ff9eb5", rough=0.35, coat=0.4), scale=(1.25, 0.3, 0.8))
    for x in (-0.04, 0.04):
        sphere(0.018, loc=(x, -0.29, 0.29), m=mat("#c25670", rough=0.3), scale=(1, 0.5, 1.3))


def v3():  # 빨대 꽂은 하트 테이크아웃 컵
    pink = mat("#ff6f9c", rough=0.3, coat=0.6)
    cream = mat("#fff4e4", rough=0.35, coat=0.5)
    lathe([(0, 0), (0.19, 0), (0.205, 0.03), (0.28, 0.70), (0.29, 0.72), (0, 0.72)], pink)
    lathe([(0.21, 0.20), (0.237, 0.205), (0.268, 0.50), (0.245, 0.51)], cream)
    slab(heart_pts(0.17), 0.03, mat("#e8204f", rough=0.3, coat=0.6), loc=(0, -0.247, 0.35), rot=(math.pi / 2 - 0.1, 0, 0), bevel=0.012)
    lathe([(0, 0.70), (0.30, 0.70), (0.31, 0.73), (0.30, 0.76), (0.24, 0.78), (0.22, 0.83), (0.12, 0.87), (0, 0.875)], cream)
    straw = pattern("#fff4e4", "#ff4f7f", "stripes", scale=9, rough=0.3, coat=0.5)
    tube([(0.02, 0, 0.6), (0.04, 0, 1.0), (0.06, 0, 1.12), (0.13, 0, 1.18), (0.24, 0, 1.18)], 0.04, straw)


def v4():  # 잎사귀 오렌지 주스
    lathe([(0, 0), (0.22, 0), (0.25, 0.04), (0.255, 0.48), (0.22, 0.60), (0.15, 0.68), (0.0, 0.69)], mat("#ff8a0a", rough=0.1, coat=0.8))
    _glass([(0.16, 0.66), (0.13, 0.72), (0.12, 0.80), (0.105, 0.80), (0.105, 0.72), (0.135, 0.66)])
    lathe([(0, 0.76), (0.135, 0.76), (0.14, 0.92), (0.12, 0.94), (0, 0.945)], mat("#3db552", rough=0.3, coat=0.6))
    slab([(0.10 * math.sin(math.pi * t), 0.22 * t) for t in [i / 16 for i in range(17)]] +
         [(-0.10 * math.sin(math.pi * t), 0.22 * t) for t in [i / 16 for i in range(15, 0, -1)]],
         0.03, mat("#5fcf5a", rough=0.4, coat=0.4), loc=(0.02, 0, 0.93), rot=(math.pi / 2, -0.7, 0), bevel=0.012)
    lathe([(0.24, 0.14), (0.262, 0.15), (0.262, 0.40), (0.24, 0.41)], mat("#fff4e4", rough=0.4, coat=0.3))
    # 오렌지 단면
    rot = (math.pi / 2, 0, 0)
    cyl(0.115, 0.03, loc=(0, -0.27, 0.275), m=mat("#ff8a0a", rough=0.3, coat=0.5), rot=rot, bevel=0.01)
    cyl(0.092, 0.03, loc=(0, -0.278, 0.275), m=mat("#ffc24a", rough=0.3, coat=0.5), rot=rot, bevel=0.01)
    for k in range(4):
        a = math.pi * k / 4
        cyl(0.008, 0.17, loc=(0, -0.294, 0.275), m=mat("#fff4e4", rough=0.4), rot=(0, a, 0), bevel=0)


def v5():  # 코르크 마개 별빛 물약병
    _glass([(0, 0), (0.14, 0), (0.28, 0.08), (0.34, 0.26), (0.30, 0.46), (0.17, 0.58), (0.10, 0.64), (0.09, 0.80),
            (0.105, 0.82), (0.095, 0.84), (0.075, 0.82), (0.075, 0.64), (0.15, 0.57), (0.28, 0.45), (0.32, 0.26),
            (0.26, 0.09), (0.13, 0.025), (0, 0.025)], "#e9e4ff")
    lathe([(0, 0.03), (0.13, 0.03), (0.255, 0.1), (0.315, 0.26), (0.30, 0.38), (0.0, 0.39)], mat("#5560f0", rough=0.1, emit=0.25))
    lathe([(0, 0.76), (0.07, 0.76), (0.085, 0.82), (0.09, 0.92), (0.075, 0.95), (0, 0.955)], mat("#c58a55", rough=0.75))
    ribbon = mat("#ff5c8d", rough=0.45, coat=0.3)
    torus(0.105, 0.022, loc=(0, 0, 0.66), m=ribbon)
    for sx in (-1, 1):
        s = sphere(0.07, loc=(sx * 0.075, -0.10, 0.67), m=ribbon, scale=(1.1, 0.45, 0.75))
        s.rotation_euler = (0, sx * 0.4, 0)
        s = sphere(0.035, loc=(sx * 0.045, -0.11, 0.59), m=ribbon, scale=(0.8, 0.4, 1.5))
        s.rotation_euler = (0, -sx * 0.4, 0)
    sphere(0.035, loc=(0, -0.12, 0.665), m=ribbon)
    gold = mat("#ffd23a", rough=0.25, coat=0.6, emit=0.6)
    for (x, z, s, rz) in ((-0.13, 0.27, 0.075, 0.2), (0.12, 0.18, 0.055, -0.3), (0.10, 0.40, 0.045, 0.1)):
        y = -math.sqrt(max(0.0, 0.335 ** 2 - x * x - (z - 0.26) ** 2 * 0.9)) - 0.01
        slab(star_pts(s, 0.45), 0.025, gold, loc=(x, y, z), rot=(math.pi / 2, 0, rz), bevel=0.008)
