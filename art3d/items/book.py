"""책 5종."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab
from candle import heart_pts

PAGE = "#fff0d4"

def pages_mat():
    return pattern(PAGE, "#ead6b8", "stripes", scale=60, rough=0.6, coat=0.0)

def star_pts(R, r, n=5):
    return [((R if i % 2 == 0 else r) * math.sin(math.pi * i / n), (R if i % 2 == 0 else r) * math.cos(math.pi * i / n))
            for i in range(2 * n)]

def upright(w, d, h, cover, board=0.035):
    """서 있는 책: 앞표지가 -y, 책등이 -x. 물체 목록을 돌려준다."""
    objs = []
    objs.append(box((w, board, h), loc=(0, -d / 2 + board / 2, h / 2), m=cover, bevel=0.015))
    objs.append(box((w, board, h), loc=(0, d / 2 - board / 2, h / 2), m=cover, bevel=0.015))
    objs.append(cyl(d / 2, h, loc=(-w / 2 + 0.01, 0, h / 2), m=cover, bevel=0.015))
    # 종이: 물체 z가 세계 -y가 되도록 눕혀서 줄무늬가 낱장처럼 보이게
    objs.append(box((w - 0.03, h - 0.06, d - 2 * board), loc=(0.005, 0, h / 2), m=pages_mat(), bevel=0.01,
                    rot=(math.pi / 2, 0, 0)))
    return objs

def flat(w, d, h, cover, z0, rotz=0.0, dx=0.0, dy=0.0):
    """누운 책: 책등이 -y(정면), 종이는 옆(±x)과 뒤로 보인다."""
    b = 0.03
    objs = [box((w, d, b), loc=(0, 0, b / 2), m=cover, bevel=0.012),
            box((w, d, b), loc=(0, 0, h - b / 2), m=cover, bevel=0.012),
            cyl(h / 2, w, loc=(0, -d / 2 + 0.01, h / 2), m=cover, rot=(0, math.pi / 2, 0), bevel=0.012),
            box((w - 0.04, d - 0.03, h - 2 * b), loc=(0, 0.01, h / 2), m=pages_mat(), bevel=0.008)]
    return group(objs, loc=(dx, dy, z0), rot=(0, 0, rotz))

def v1():  # 분홍 하드커버 + 하트 + 책갈피 끈
    pink = mat("#ec6474", rough=0.4, coat=0.4)
    objs = upright(0.62, 0.20, 0.88, pink)
    objs.append(slab(heart_pts(0.2), 0.03, mat("#fff1e4", rough=0.35, coat=0.4), loc=(0.03, -0.105, 0.36),
                     rot=(math.pi / 2, 0, 0), bevel=0.01))
    objs.append(box((0.30, 0.02, 0.12), loc=(0.03, -0.105, 0.68), m=mat("#fff1e4", rough=0.4), bevel=0.02))
    objs.append(box((0.06, 0.012, 0.2), loc=(0.12, 0.0, 0.03), m=mat("#f6c64f", rough=0.5, sheen=0.4), bevel=0.004,
                    rot=(0, 0.15, 0)))
    group(objs, rot=(0, 0, 0.5))

def v2():  # 세 권 쌓인 책
    gold = mat("#f2c25a", metal=1.0, rough=0.3)
    for (w, d, h, col, z0, rz, dx) in ((0.86, 0.56, 0.17, "#5b97e6", 0.0, 0.04, 0.0),
                                       (0.76, 0.52, 0.15, "#f5b93a", 0.17, -0.10, 0.03),
                                       (0.70, 0.48, 0.14, "#9a7ee0", 0.32, 0.08, -0.03)):
        bands = [cyl(h / 2 + 0.006, 0.025, loc=(x, -d / 2 + 0.01, h / 2), m=gold, rot=(0, math.pi / 2, 0), bevel=0.008)
                 for x in (-w / 2 + 0.1, w / 2 - 0.1)]
        g = flat(w, d, h, mat(col, rough=0.4, coat=0.4), z0, rotz=rz, dx=dx)
        for b in bands:
            b.parent = g
    box((0.07, 0.02, 0.16), loc=(0.2, -0.26, 0.38), m=mat("#ef6f8a", rough=0.6, sheen=0.4), bevel=0.005, rot=(0, 0, 0.08))

def _page_z(t):
    return 0.05 + 0.10 * math.sin(math.pi * (0.15 + 0.85 * t)) * (1 - 0.3 * t) + 0.02 * (1 - t)

def _page_half(sign, m):
    pts = []
    n = 16
    for i in range(n + 1):
        t = i / n
        x = sign * (0.02 + t * 0.50)
        z = 0.05 + 0.10 * math.sin(math.pi * (0.15 + 0.85 * t)) * (1 - 0.3 * t) + 0.02 * (1 - t)
        pts.append((x, z))
    pts += [(sign * 0.52, 0.02), (sign * 0.02, 0.02)]
    if sign < 0:
        pts.reverse()
    return slab(pts, 0.72, m, rot=(math.pi / 2, 0, 0), bevel=0.01)

def v3():  # 펼친 책 (민트 표지)
    teal = mat("#5fbfa6", rough=0.4, coat=0.4)
    objs = []
    for s in (-1, 1):
        objs.append(box((0.56, 0.78, 0.035), loc=(s * 0.27, 0, 0.03), m=teal, bevel=0.012, rot=(0, -s * 0.10, 0)))
        objs.append(_page_half(s, mat(PAGE, rough=0.6)))
        # 글자 대신 줄: 종이 곡면을 따라가는 가는 관
        for k in range(5):
            t1 = 0.82 if k < 4 else 0.55
            pts = [(s * (0.02 + t * 0.50), 0.24 - k * 0.11, _page_z(t) + 0.004) for t in [0.18 + (t1 - 0.18) * j / 6 for j in range(7)]]
            objs.append(tube(pts, 0.008, mat("#c9ad8a", rough=0.6), bres=2))
    objs.append(box((0.05, 0.3, 0.012), loc=(0.0, -0.42, 0.06), m=mat("#ef6f8a", rough=0.6, sheen=0.4), bevel=0.004,
                    rot=(0.5, 0, 0)))
    group(objs, loc=(0, 0, 0.25), rot=(0.55, 0, 0))

def v4():  # 주황 스프링 수첩 + 별
    orange = mat("#f5a742", rough=0.4, coat=0.4)
    w, d, h = 0.62, 0.14, 0.86
    objs = [box((w, 0.03, h), loc=(0, -d / 2, h / 2), m=orange, bevel=0.015),
            box((w, 0.03, h), loc=(0, d / 2, h / 2), m=orange, bevel=0.015),
            box((w - 0.04, h - 0.05, d - 0.03), loc=(0.01, 0, h / 2), m=pages_mat(), bevel=0.008, rot=(math.pi / 2, 0, 0))]
    metal = mat("#c9ccd6", metal=1.0, rough=0.25)
    for i in range(7):
        objs.append(torus(0.075, 0.016, loc=(-w / 2 + 0.03, 0, 0.12 + i * 0.105), m=metal))
    objs.append(box((0.34, 0.02, 0.14), loc=(0.04, -d / 2 - 0.02, 0.66), m=mat("#fff1e4", rough=0.4), bevel=0.025))
    objs.append(box((0.24, 0.02, 0.025), loc=(0.04, -d / 2 - 0.032, 0.66), m=mat("#6aa6ea", rough=0.4), bevel=0.008))
    objs.append(slab(star_pts(0.13, 0.06), 0.035, mat("#fff1e4", rough=0.35, coat=0.4), loc=(0.06, -d / 2 - 0.025, 0.30),
                     rot=(math.pi / 2, 0, 0), bevel=0.012))
    objs.append(box((0.05, d + 0.07, h - 0.02), loc=(w / 2 - 0.1, 0, h / 2), m=mat("#e07b4f", rough=0.5), bevel=0.02))
    group(objs, rot=(0, 0, 0.35))

def v5():  # 갈색 가죽 책 + 금장식 + 잠금
    brown = mat("#8a5530", rough=0.55, coat=0.15)
    gold = mat("#f2c25a", metal=1.0, rough=0.25)
    objs = upright(0.64, 0.26, 0.86, brown, board=0.045)
    objs.append(slab([(0, 0.17), (0.12, 0), (0, -0.17), (-0.12, 0)], 0.03, gold, loc=(0.02, -0.14, 0.45),
                     rot=(math.pi / 2, 0, 0), bevel=0.01))
    objs.append(slab([(0, 0.1), (0.07, 0), (0, -0.1), (-0.07, 0)], 0.03, mat("#ef6f6f", rough=0.15, coat=1.0),
                     loc=(0.02, -0.16, 0.45), rot=(math.pi / 2, 0, 0), bevel=0.01))
    # 금박 테
    for z in (0.12, 0.78):
        objs.append(box((0.5, 0.02, 0.03), loc=(0.02, -0.135, z), m=gold, bevel=0.01))
    # 잠금 띠
    objs.append(box((0.14, 0.30, 0.12), loc=(0.30, 0, 0.45), m=mat("#6b3f22", rough=0.55), bevel=0.03))
    objs.append(box((0.08, 0.05, 0.08), loc=(0.30, -0.15, 0.45), m=gold, bevel=0.02))
    group(objs, rot=(0, 0, 0.45))
