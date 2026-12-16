"""머그컵 5종 — 다른 종류를 만들 때 기준이 되는 예시."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube

def _cup(body_m, rim_m=None, h=0.78, r=0.40, drink="#5a3424"):
    prof = [(0.0, 0), (r - 0.06, 0), (r - 0.02, 0.04), (r, 0.12), (r + 0.01, h - 0.08),
            (r + 0.02, h), (r - 0.03, h), (r - 0.04, 0.12), (0.0, 0.12)]
    lathe(prof, body_m)
    if drink:
        cyl(r - 0.035, 0.02, loc=(0, 0, h - 0.12), m=mat(drink, rough=0.12), bevel=0)

def v1():  # 분홍 물방울 머그
    _cup(pattern("#f07a7a", "#fff4e6", "dots", scale=9, rough=0.3, coat=0.6))
    torus(0.17, 0.055, loc=(0.43, 0, 0.4), m=mat("#f07a7a", rough=0.3, coat=0.6), rot=(math.pi / 2, 0, 0))

def v2():  # 파란 줄무늬 머그 + 우유
    _cup(pattern("#ffffff", "#5b8fe0", "stripes", scale=7, rough=0.3, coat=0.5), drink="#fbf5ec")
    torus(0.17, 0.055, loc=(0.43, 0, 0.4), m=mat("#5b8fe0", rough=0.3, coat=0.5), rot=(math.pi / 2, 0, 0))

def v3():  # 곰돌이 머그
    brown = mat("#b67a4e", rough=0.4, coat=0.3)
    _cup(brown, drink="#6b3d27")
    torus(0.17, 0.055, loc=(0.43, 0, 0.4), m=brown, rot=(math.pi / 2, 0, 0))
    for a in (-42, 42):  # 귀: 바깥 테두리 위에 서 있게
        t = math.radians(a)
        x, y = 0.40 * math.sin(t), -0.40 * math.cos(t)
        e = sphere(0.125, loc=(x, y, 0.85), m=brown, scale=(1, 0.55, 1)); e.rotation_euler = (0, 0, t)
        x2, y2 = 0.43 * math.sin(t), -0.43 * math.cos(t)
        i = sphere(0.07, loc=(x2, y2, 0.86), m=mat("#f3dcc0", rough=0.45), scale=(1, 0.3, 1)); i.rotation_euler = (0, 0, t)
    sphere(0.12, loc=(0, -0.37, 0.34), m=mat("#f3dcc0", rough=0.45), scale=(1.1, 0.5, 0.85))
    sphere(0.035, loc=(0, -0.43, 0.38), m=mat("#3a2418", rough=0.2))
    for x in (-0.14, 0.14):
        sphere(0.03, loc=(x, -0.39, 0.52), m=mat("#3a2418", rough=0.2))

def v4():  # 빨대 꽂은 유리 라떼잔
    glass = mat("#ffffff", rough=0.05, trans=1.0)
    prof = [(0.0, 0), (0.30, 0), (0.33, 0.05), (0.36, 0.95), (0.33, 0.95), (0.30, 0.07), (0.0, 0.07)]
    lathe(prof, glass)
    lathe([(0.0, 0.07), (0.30, 0.07), (0.335, 0.55), (0.0, 0.55)], mat("#8a5536", rough=0.2))
    lathe([(0.0, 0.55), (0.335, 0.55), (0.345, 0.82), (0.0, 0.82)], mat("#f4e6d2", rough=0.35))
    # 빨대: 잔 밖으로 확실히 솟게 (굵고 길게, 오른쪽으로 기울여 꺾인 끝)
    straw = pattern("#fff6ea", "#ef6f8a", "stripes", scale=11, rough=0.3, coat=0.5)
    tube([(0.06, 0.04, 0.25), (0.16, 0.04, 1.05), (0.22, 0.04, 1.28), (0.34, 0.04, 1.36)], 0.042, straw)

def v5():  # 노란 찻잔과 받침
    yellow = mat("#f6c64f", rough=0.3, coat=0.6)
    cyl(0.48, 0.05, loc=(0, 0, 0.025), m=mat("#fff7ea", rough=0.3, coat=0.5), bevel=0.02)
    prof = [(0.0, 0.05), (0.18, 0.05), (0.22, 0.09), (0.34, 0.30), (0.40, 0.52), (0.36, 0.52), (0.30, 0.32), (0.0, 0.14)]
    lathe(prof, yellow)
    cyl(0.33, 0.02, loc=(0, 0, 0.44), m=mat("#9b5a2e", rough=0.1), bevel=0)
    torus(0.11, 0.035, loc=(0.40, 0, 0.32), m=yellow, rot=(math.pi / 2, 0, 0))
