"""리모컨 5종 — 눕혀 만든 뒤 앞으로 기울여(버튼이 카메라를 보게) 비스듬히 세운다."""
import math
from kit import mat, slab, cyl, box, sphere, torus, group, rrect, settle


def plastic(c, rough=0.3, coat=0.6):
    return mat(c, rough=rough, coat=coat)


def btn(x, y, top, r, c, h=0.03, coat=0.6):
    return cyl(r, h, loc=(x, y, top + h / 2 - 0.008), m=plastic(c, 0.3, coat), bevel=min(r, h) * 0.45)


def pill(x, y, top, w, d, c, h=0.03):
    return slab(rrect(w, d, d / 2 - 0.002, 6), h, m=plastic(c), loc=(x, y, top + h / 2 - 0.008), bevel=0.01)


def stand(objs, spin=-28, tilt=50):
    g = group(objs, rot=(0, 0, math.radians(spin)))
    group([g], rot=(math.radians(tilt), 0, 0))
    settle()


def v1():  # 회색 TV 리모컨: 동그란 방향키 + 색 버튼
    T = 0.12; top = T / 2
    o = [slab(rrect(0.34, 1.05, 0.15, 10), T, m=plastic("#a9b3c2"), bevel=0.045, subsurf=1)]
    o.append(btn(0.09, 0.40, top, 0.04, "#ef4e5a"))
    o.append(torus(0.10, 0.03, loc=(0, 0.16, top + 0.005), m=plastic("#6f7a8c")))
    o.append(btn(0, 0.16, top, 0.055, "#eef1f6"))
    for (x, y), c in zip(((-0.07, -0.05), (0.07, -0.05), (-0.07, -0.16), (0.07, -0.16)),
                         ("#ef4e5a", "#5cc77a", "#4f8fe6", "#f6c440")):
        o.append(btn(x, y, top, 0.04, c))
    for y in (-0.28, -0.37):
        for x in (-0.08, 0, 0.08):
            o.append(btn(x, y, top, 0.028, "#6f7a8c", h=0.024))
    stand(o)


def v2():  # 하얀 에어컨 리모컨: 초록 화면 + 분홍 버튼
    T = 0.14; top = T / 2
    o = [slab(rrect(0.42, 0.95, 0.14, 10), T, m=plastic("#fff4e6"), bevel=0.05, subsurf=1)]
    o.append(slab(rrect(0.30, 0.24, 0.05, 6), 0.03, m=plastic("#7d8c86", 0.4, 0.2), loc=(0, 0.26, top - 0.004), bevel=0.01))
    o.append(slab(rrect(0.26, 0.20, 0.035, 6), 0.03, m=mat("#bfe8c4", rough=0.15, coat=1.0), loc=(0, 0.26, top + 0.004), bevel=0.008))
    o.append(box((0.10, 0.03, 0.02), loc=(-0.04, 0.29, top + 0.02), m=mat("#5d8f6a", rough=0.4), bevel=0.008))
    o.append(box((0.03, 0.10, 0.02), loc=(0.07, 0.26, top + 0.02), m=mat("#5d8f6a", rough=0.4), bevel=0.008))
    o.append(box((0.10, 0.03, 0.02), loc=(0.07, 0.26, top + 0.02), m=mat("#5d8f6a", rough=0.4), bevel=0.008))
    o.append(btn(-0.08, -0.03, top, 0.065, "#f37e9b"))
    o.append(btn(0.08, -0.03, top, 0.065, "#7fb6ef"))
    for y in (-0.20, -0.31):
        o.append(pill(-0.08, y, top, 0.12, 0.06, "#e4d8c8"))
        o.append(pill(0.08, y, top, 0.12, 0.06, "#e4d8c8"))
    stand(o, spin=-24)


def v3():  # 검은 날씬한 리모컨
    T = 0.10; top = T / 2
    o = [slab(rrect(0.27, 1.15, 0.12, 10), T, m=plastic("#3a3a46", 0.25, 0.8), bevel=0.04, subsurf=1)]
    o.append(btn(0, 0.45, top, 0.04, "#ff4b4b"))
    o.append(torus(0.085, 0.026, loc=(0, 0.22, top + 0.004), m=plastic("#5d5e6e")))
    o.append(btn(0, 0.22, top, 0.045, "#7a7b8c"))
    for y in (0.04, -0.06, -0.16, -0.26, -0.36):
        for x in (-0.065, 0.065):
            o.append(btn(x, y, top, 0.03, "#666778", h=0.022))
    stand(o, spin=-34)


def v4():  # 분홍 게임 패드
    pink = plastic("#f58ab2")
    T = 0.16; top = T / 2
    o = [slab(rrect(0.82, 0.42, 0.2, 10), T, m=pink, bevel=0.06, subsurf=1)]
    for s in (-1, 1):
        g = sphere(0.21, loc=(s * 0.34, -0.12, 0.0), m=pink, scale=(1.0, 1.25, 0.42))
        g.rotation_euler = (0, 0, s * math.radians(25))
        o.append(g)
    wht = plastic("#fff4e6")
    o.append(box((0.17, 0.055, 0.04), loc=(-0.25, 0.02, top + 0.01), m=wht, bevel=0.015))
    o.append(box((0.055, 0.17, 0.04), loc=(-0.25, 0.02, top + 0.01), m=wht, bevel=0.015))
    for (dx, dy), c in zip(((0, 0.07), (0.07, 0), (0, -0.07), (-0.07, 0)),
                           ("#5cc77a", "#ef4e5a", "#4f8fe6", "#f6c440")):
        o.append(btn(0.25 + dx, 0.02 + dy, top, 0.036, c))
    for x in (-0.06, 0.06):
        o.append(pill(x, 0.08, top, 0.07, 0.03, "#c76e92", h=0.025))
    stand(o, spin=-14, tilt=46)


def v5():  # 민트 동그란 음악 리모컨: 가운데 재생 버튼
    T = 0.16; top = T / 2
    o = [cyl(0.50, T, m=plastic("#5ccbb0"), bevel=0.06, verts=96)]
    o.append(cyl(0.38, 0.03, loc=(0, 0, top), m=plastic("#fff4e6"), bevel=0.014, verts=96))
    o.append(cyl(0.16, 0.04, loc=(0, 0, top + 0.012), m=plastic("#5ccbb0"), bevel=0.02, verts=64))
    tri = [(0.075 * math.cos(a), 0.075 * math.sin(a)) for a in (0, 2.094, 4.189)]
    o.append(slab(tri, 0.03, m=plastic("#fff4e6"), loc=(0.012, 0, top + 0.045), bevel=0.012))
    arrow = [(0.04, 0), (-0.025, 0.04), (-0.025, -0.04)]
    for k in range(4):
        a = k * math.pi / 2
        pts = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in arrow]
        o.append(slab(pts, 0.025, m=plastic("#3aa68e"), loc=(0.27 * math.cos(a), 0.27 * math.sin(a), top + 0.02),
                      bevel=0.008))
    stand(o, spin=0, tilt=42)
