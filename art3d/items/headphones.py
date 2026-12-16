"""헤드폰 5종: 분홍 하트, 고양이 귀, 게이밍, 레트로, 이어폰 케이스."""
import math
from kit import mat, cyl, sphere, box, torus, tube, slab, group, heart_pts, rrect

OUT_R = (math.pi / 2, 0, math.pi / 2)    # 판의 앞면이 +x를 보게
OUT_L = (math.pi / 2, 0, -math.pi / 2)   # 판의 앞면이 -x를 보게


def _band_pts(w=0.46, z0=0.36, top=1.0):
    pts = []
    for i in range(13):
        t = math.pi * i / 12
        x = w * math.cos(t) * (1.0 if i in (0, 12) else 1.02)
        z = z0 + 0.16 + (top - z0 - 0.16) * math.sin(t) ** 0.85
        pts.append((x, 0, z))
    return [(w, 0, z0)] + pts + [(-w, 0, z0)]


def _phones(band, cup, pad, r=0.22, depth=0.16, w=0.46, cz=0.26, top=1.0, band_r=0.05, slider=None):
    parts = [tube(_band_pts(w, cz + 0.08, top), band_r, band)]
    # 정수리 쿠션
    arc = [((w - 0.05) * math.cos(t), 0, cz + 0.24 + (top - 0.07 - cz - 0.24) * math.sin(t) ** 0.85)
           for t in [math.pi * (0.28 + 0.44 * i / 8) for i in range(9)]]
    parts.append(tube(arc, band_r * 1.25, pad))
    for s in (1, -1):
        x = s * w
        parts.append(cyl(r, depth, loc=(x, 0, cz), m=cup, rot=(0, math.pi / 2, 0), bevel=0.05))
        parts.append(cyl(r * 0.92, 0.09, loc=(x - s * (depth / 2 + 0.03), 0, cz), m=pad, rot=(0, math.pi / 2, 0), bevel=0.04))
        parts.append(box((0.06, 0.07, 0.14), loc=(x, 0, cz + r + 0.02), m=slider or band, bevel=0.025))
    return parts


def v1():  # 하트 분홍 헤드폰
    pink = mat("#f24f88", rough=0.32, coat=0.6)
    cream = mat("#fff0df", rough=0.8, sheen=0.2)
    parts = _phones(pink, pink, cream)
    for s, rot in ((1, OUT_R), (-1, OUT_L)):
        parts.append(slab(heart_pts(0.22), 0.04, cream, loc=(s * 0.545, 0, 0.255), rot=rot, bevel=0.015))
    group(parts, rot=(0, 0, -0.5))


def v2():  # 고양이 귀 헤드폰
    cream = mat("#fff2e4", rough=0.5, coat=0.3)
    pink = mat("#ff7096", rough=0.4, coat=0.4)
    fluffy = mat("#ffd8e0", rough=0.85, sheen=0.3)
    parts = _phones(cream, cream, fluffy)
    ear = [(-0.15, 0), (0.15, 0), (0.025, 0.25), (-0.025, 0.25)]
    inner = [(-0.09, 0.015), (0.09, 0.015), (0.015, 0.17), (-0.015, 0.17)]
    for s in (1, -1):
        a = math.radians(55)
        x, z = s * 0.47 * math.cos(a), 0.52 + 0.48 * math.sin(a) ** 0.85 - 0.04
        rot = (math.pi / 2, -s * 0.55, 0)
        parts.append(slab(ear, 0.07, cream, loc=(x, 0, z), rot=rot, bevel=0.03, subsurf=1))
        parts.append(slab(inner, 0.03, pink, loc=(x, -0.035, z + 0.01), rot=rot, bevel=0.012, subsurf=1))
    # 발바닥 젤리
    for s, rot in ((1, OUT_R), (-1, OUT_L)):
        x = s * 0.545
        parts.append(slab([(0.075 * math.cos(t), 0.06 * math.sin(t)) for t in [2 * math.pi * i / 24 for i in range(24)]],
                          0.035, pink, loc=(x, 0, 0.22), rot=rot, bevel=0.014))
        for dy, dz in ((-0.085, 0.07), (0, 0.11), (0.085, 0.07)):
            parts.append(sphere(0.032, loc=(x, dy * s, 0.26 + dz * 0.75), m=pink, scale=(0.5, 1, 1.15)))
    group(parts, rot=(0, 0, -0.5))


def v3():  # 빨간 불빛 게이밍 헤드폰
    dark = mat("#3a3548", rough=0.35, coat=0.5)
    soft = mat("#4a4458", rough=0.85, sheen=0.2)
    glow = mat("#ff4458", rough=0.3, emit=2.5)
    parts = _phones(dark, dark, soft, r=0.25, depth=0.2, w=0.5, cz=0.28, top=1.02, band_r=0.06,
                    slider=mat("#ff5a6a", rough=0.3, coat=0.5))
    for s in (1, -1):
        parts.append(torus(0.17, 0.028, loc=(s * 0.605, 0, 0.28), m=glow, rot=(0, math.pi / 2, 0)))
        parts.append(cyl(0.12, 0.03, loc=(s * 0.6, 0, 0.28), m=mat("#2e2a3a", rough=0.3, coat=0.6), rot=(0, math.pi / 2, 0), bevel=0.012))
    # 마이크
    parts.append(tube([(-0.6, 0, 0.22), (-0.62, -0.15, 0.14), (-0.52, -0.33, 0.10), (-0.38, -0.40, 0.11)], 0.022, dark))
    parts.append(sphere(0.05, loc=(-0.37, -0.40, 0.11), m=glow))
    group(parts, rot=(0, 0, -0.5))


def v4():  # 은색 테 레트로 헤드폰
    metal = mat("#c9ccd6", rough=0.25, metal=1.0)
    mint = mat("#3fd0b0", rough=0.32, coat=0.6)
    foam = mat("#ff9a3d", rough=0.95, sheen=0.25)
    parts = [tube(_band_pts(0.47, 0.42, 1.0), 0.025, metal)]
    parts.append(tube([(0.47 * math.cos(t), 0, 0.58 + 0.39 * math.sin(t) ** 0.85) for t in [math.pi * (0.3 + 0.4 * i / 8) for i in range(9)]],
                      0.045, mint))
    for s in (1, -1):
        x = s * 0.47
        parts.append(cyl(0.16, 0.12, loc=(x, 0, 0.27), m=mint, rot=(0, math.pi / 2, 0), bevel=0.04))
        parts.append(sphere(0.23, loc=(x - s * 0.13, 0, 0.27), m=foam, scale=(0.4, 1, 1.12)))
        parts.append(torus(0.075, 0.016, loc=(x, 0, 0.45), m=metal, rot=(math.pi / 2, 0, 0)))
    group(parts, rot=(0, 0, -0.5))


def v5():  # 보라색 이어폰 케이스
    purple = mat("#9d78f2", rough=0.3, coat=0.6)
    inside = mat("#7652d6", rough=0.5)
    bud = mat("#fff6ea", rough=0.25, coat=0.7)
    parts = [slab(rrect(0.66, 0.38, 0.19), 0.42, purple, loc=(0, 0, 0.21), bevel=0.09, subsurf=1)]
    parts[-1].rotation_euler = (0, 0, 0)
    parts.append(slab(rrect(0.56, 0.28, 0.14), 0.02, inside, loc=(0, 0, 0.42), bevel=0.008))
    # 뒤로 젖힌 뚜껑
    parts.append(slab(rrect(0.66, 0.38, 0.19), 0.13, purple, loc=(0, 0.27, 0.53), rot=(math.radians(-100), 0, 0), bevel=0.06, subsurf=1))
    parts.append(sphere(0.026, loc=(0, -0.19, 0.30), m=mat("#9dffb8", rough=0.2, emit=3.0)))
    for s in (1, -1):
        x = s * 0.14
        b = [cyl(0.042, 0.30, loc=(0, 0, 0.0), m=bud, bevel=0.02),
             sphere(0.095, loc=(0, -0.02, 0.17), m=bud, scale=(1, 1.05, 0.95)),
             sphere(0.05, loc=(-s * 0.06, -0.06, 0.2), m=mat("#cfc7da", rough=0.5), scale=(0.8, 0.8, 0.8))]
        parts.append(group(b, loc=(x, 0, 0.47), rot=(0.12, s * 0.22, 0)))
    group(parts, rot=(0, 0, -0.35))
