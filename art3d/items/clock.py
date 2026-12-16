"""시계 5종. 시계판은 정면(-y)을 본다."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab

INK = "#3a2a24"
FACE = "#fff6ea"

def dial(r, cx, cy, cz, hour=10, minute=8, ticks=12, hand_col=INK, accent="#ef6f6f", disc=True):
    """시계판 (원판 + 눈금 + 바늘). (cx, cy, cz)는 판 앞면 가운데."""
    if disc:
        cyl(r, 0.04, loc=(cx, cy + 0.02, cz), m=mat(FACE, rough=0.35, coat=0.3), rot=(math.pi / 2, 0, 0), bevel=0.012)
    y = cy - 0.005
    ink = mat(hand_col, rough=0.3)
    for i in range(ticks):
        a = 2 * math.pi * i / ticks
        big = i % 3 == 0
        rr = r * 0.80
        sphere(r * (0.075 if big else 0.04), loc=(cx + rr * math.sin(a), y, cz + rr * math.cos(a)),
               m=ink if big else mat("#b9a596", rough=0.4), scale=(1, 0.5, 1))
    for ang, ln, w in ((hour / 12 * 2 * math.pi + minute / 60 * math.pi / 6, r * 0.45, r * 0.11),
                       (minute / 60 * 2 * math.pi, r * 0.66, r * 0.08)):
        d = (math.sin(ang), math.cos(ang))
        box((w, 0.02, ln), loc=(cx + d[0] * ln / 2.4, y - 0.012, cz + d[1] * ln / 2.4), m=ink, bevel=w * 0.45, rot=(0, ang, 0))
    sphere(r * 0.09, loc=(cx, y - 0.025, cz), m=mat(accent, rough=0.3, coat=0.5), scale=(1, 0.6, 1))

def v1():  # 빨간 자명종 (종 두 개)
    red = mat("#ef6f6f", rough=0.3, coat=0.6)
    gold = mat("#f2c25a", metal=1.0, rough=0.25)
    cyl(0.38, 0.26, loc=(0, 0, 0.48), m=red, rot=(math.pi / 2, 0, 0), bevel=0.08)
    dial(0.30, 0, -0.155, 0.48, 10, 10)
    for s in (-1, 1):
        a = s * 0.62
        bx, bz = 0.37 * math.sin(a), 0.48 + 0.37 * math.cos(a)
        lathe([(0, 0), (0.15, 0), (0.15, 0.03), (0.12, 0.09), (0.06, 0.13), (0, 0.14)], red, loc=(bx, 0, bz)).rotation_euler = (0, a, 0)
        sphere(0.035, loc=(bx + 0.14 * math.sin(a), 0, bz + 0.14 * math.cos(a)), m=gold)
        tube([(s * 0.2, 0.0, 0.16), (s * 0.27, -0.02, 0.06), (s * 0.31, -0.03, 0.03)], 0.035, red)
    tube([(0, 0, 0.82), (0, 0, 0.9)], 0.025, gold)
    box((0.12, 0.04, 0.05), loc=(0, 0, 0.92), m=gold, bevel=0.02)

def v2():  # 초록 아치형 탁상시계
    green = mat("#6fc3a3", rough=0.3, coat=0.6)
    gold = mat("#f2c25a", metal=1.0, rough=0.25)
    box((0.86, 0.40, 0.12), loc=(0, 0, 0.06), m=mat("#4f9c80", rough=0.35, coat=0.5), bevel=0.04)
    box((0.62, 0.30, 0.36), loc=(0, 0, 0.30), m=green, bevel=0.06)
    cyl(0.31, 0.30, loc=(0, 0, 0.48), m=green, rot=(math.pi / 2, 0, 0), bevel=0.06)
    torus(0.225, 0.03, loc=(0, -0.175, 0.48), m=gold, rot=(math.pi / 2, 0, 0))
    dial(0.21, 0, -0.175, 0.48, 3, 0, accent="#f2c25a")
    sphere(0.06, loc=(0, 0, 0.82), m=gold)
    cyl(0.04, 0.05, loc=(0, 0, 0.78), m=gold, bevel=0.01)
    for x in (-0.18, 0.18):
        sphere(0.035, loc=(x, -0.155, 0.2), m=gold, scale=(1, 0.6, 1))

def v3():  # 나무 테두리 둥근 시계 + 받침
    wood = mat("#b0743f", rough=0.5)
    dark = mat("#8a5530", rough=0.5)
    lathe([(0, 0), (0.30, 0), (0.33, 0.03), (0.32, 0.07), (0.20, 0.10), (0.12, 0.20), (0, 0.21)], dark)
    cyl(0.44, 0.18, loc=(0, 0, 0.62), m=wood, rot=(math.pi / 2, 0, 0), bevel=0.07)
    dial(0.31, 0, -0.115, 0.62, 11, 0, accent="#b0743f")
    torus(0.325, 0.03, loc=(0, -0.10, 0.62), m=dark, rot=(math.pi / 2, 0, 0))

def v4():  # 보라 고양이 시계
    purple = mat("#a990e6", rough=0.35, coat=0.5)
    sphere(0.36, loc=(0, 0, 0.36), m=purple, scale=(1, 0.8, 1))
    dial(0.24, 0, -0.30, 0.34, 4, 0, accent="#f08aa6")
    sphere(0.27, loc=(0, -0.02, 0.84), m=purple, scale=(1.15, 0.9, 0.9))
    for s in (-1, 1):
        cyl(0.11, 0.18, loc=(s * 0.19, -0.02, 1.04), m=purple, r2=0.015, rot=(0, s * 0.35, 0), bevel=0.02)
        cyl(0.06, 0.1, loc=(s * 0.18, -0.07, 1.02), m=mat("#f6b8cc", rough=0.5), r2=0.01, rot=(0, s * 0.35, 0), bevel=0.01)
        # 감은 눈 (웃는 곡선)
        cx = s * 0.11
        tube([(cx - 0.045, -0.255, 0.86), (cx, -0.27, 0.89), (cx + 0.045, -0.255, 0.86)], 0.013, mat(INK, rough=0.3))
        sphere(0.045, loc=(s * 0.19, -0.225, 0.79), m=mat("#f6a3bb", rough=0.6), scale=(1, 0.4, 0.7))
    sphere(0.022, loc=(0, -0.265, 0.81), m=mat("#f08aa6", rough=0.3))
    tube([(0.3, 0.1, 0.15), (0.5, 0.1, 0.25), (0.52, 0.05, 0.5), (0.42, 0.0, 0.62)], 0.06, purple, radii=[1, 1, 0.95, 0.8])
    for s in (-1, 1):
        sphere(0.1, loc=(s * 0.17, -0.2, 0.06), m=purple, scale=(1, 1, 0.6))

def v5():  # 파란 네모 자명종
    blue = mat("#6aa6ea", rough=0.3, coat=0.6)
    box((0.80, 0.36, 0.74), loc=(0, 0, 0.47), m=blue, bevel=0.14)
    box((0.60, 0.04, 0.54), loc=(0, -0.17, 0.47), m=mat(FACE, rough=0.35, coat=0.3), bevel=0.1)
    dial(0.25, 0, -0.19, 0.47, 8, 0, disc=False)
    for s in (-1, 1):
        box((0.16, 0.22, 0.1), loc=(s * 0.27, 0, 0.05), m=mat("#4d86cc", rough=0.35, coat=0.4), bevel=0.04)
    cyl(0.08, 0.06, loc=(0.18, 0, 0.86), m=mat("#f6c64f", rough=0.3, coat=0.5), bevel=0.025)
    cyl(0.06, 0.05, loc=(-0.18, 0, 0.86), m=mat("#f6c64f", rough=0.3, coat=0.5), bevel=0.02)
