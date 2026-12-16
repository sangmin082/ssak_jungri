"""인형 5종 — 보들보들한 봉제 인형. 둥근 덩어리를 겹쳐 빚고, 얼굴은 반짝이는 단추 눈·볼터치만."""
import math
from kit import mat, pattern, sphere, cyl, torus, tube, group, surf, settle

INK = "#2e2320"


def fur(c, sheen=0.45):
    return mat(c, rough=0.88, sheen=sheen)


def ball(r, loc, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    o = sphere(r, loc=loc, m=m, scale=scale)
    o.rotation_euler = rot
    return o


def eyes(c, r, sc, az=26, el=10, er=0.038, sink=0.35):
    """단추 눈 두 개: 머리(c, r, sc) 겉면에 반쯤 묻는다."""
    em = mat(INK, rough=0.12, coat=1.0)
    out = []
    for s in (-1, 1):
        p = surf(c, r - er * sink, s * az, el, sc)
        out.append(ball(er, p, em, scale=(1, 0.75, 1.15)))
    return out


def cheeks(c, r, sc, az=44, el=-6, cr=0.05, col="#f59aa8"):
    return [ball(cr, surf(c, r - 0.012, s * az, el, sc), mat(col, rough=0.8, sheen=0.3),
                 scale=(1.25, 0.35, 0.8), rot=(0, 0, s * math.radians(az * 0.8))) for s in (-1, 1)]


def happy_eyes(c, r, sc, az=26, el=8, w=0.055):
    """^ ^ 웃는 눈 (짧은 호)."""
    out = []
    for s in (-1, 1):
        pts = []
        for k in (-1, 0, 1):
            p = surf(c, r + 0.004, s * az + k * math.degrees(w / r), el + (6 if k == 0 else 0), sc)
            pts.append(p)
        out.append(tube(pts, 0.013, m=mat(INK, rough=0.3)))
    return out


def v1():  # 갈색 곰 인형 + 빨간 나비넥타이
    brown, light = fur("#b5703f"), fur("#f4cfa2", 0.25)
    o = []
    body_c = (0, 0, 0.34)
    o.append(ball(0.31, body_c, brown, scale=(1.0, 0.9, 1.08)))
    o.append(ball(0.20, (0, -0.15, 0.32), light, scale=(0.95, 0.55, 1.0)))
    hc, hr, hs = (0, -0.03, 0.84), 0.29, (1.1, 0.95, 0.94)
    o.append(ball(hr, hc, brown, scale=hs))
    for s in (-1, 1):
        o.append(ball(0.105, (s * 0.25, 0.0, 1.06), brown, scale=(1, 0.62, 1)))
        o.append(ball(0.062, (s * 0.25, -0.05, 1.055), light, scale=(1, 0.4, 1)))
        # 팔
        o.append(ball(0.105, (s * 0.29, -0.10, 0.42), brown, scale=(0.85, 0.85, 1.45),
                      rot=(math.radians(-25), s * math.radians(-28), 0)))
        # 다리 (앉은 자세, 발바닥이 앞을 본다)
        o.append(ball(0.13, (s * 0.17, -0.20, 0.12), brown, scale=(0.95, 1.35, 0.9)))
        o.append(ball(0.085, (s * 0.17, -0.375, 0.125), light, scale=(1, 0.3, 1.05)))
    mz = surf(hc, hr * 0.78, 0, -18, hs)
    o.append(ball(0.12, mz, light, scale=(1.25, 0.8, 0.95)))
    o.append(ball(0.042, (mz[0], mz[1] - 0.085, mz[2] + 0.035), mat(INK, rough=0.15, coat=1.0), scale=(1.35, 0.8, 1)))
    o += eyes(hc, hr, hs, az=27, el=10)
    o += cheeks(hc, hr, hs, az=48, el=-8)
    red = mat("#e5384a", rough=0.6, sheen=0.3)
    for s in (-1, 1):
        o.append(cyl(0.02, 0.11, r2=0.075, loc=(s * 0.065, -0.26, 0.585), m=red, bevel=0.025,
                     rot=(0, s * math.pi / 2, 0)))
    o.append(ball(0.035, (0, -0.275, 0.585), red))
    settle()


def v2():  # 노란 오리 인형 + 하늘색 목도리
    yel = fur("#ffc425", 0.3)
    org = mat("#f58a2a", rough=0.6, sheen=0.2)
    o = []
    o.append(ball(0.35, (0, 0.02, 0.34), yel, scale=(1.08, 1.0, 0.95)))
    hc, hr, hs = (0, -0.04, 0.80), 0.27, (1, 0.95, 0.98)
    o.append(ball(hr, hc, yel, scale=hs))
    # 부리: 납작한 위·아래 두 장
    b = surf(hc, hr * 0.92, 0, -14, hs)
    o.append(ball(0.12, (b[0], b[1] - 0.02, b[2] + 0.015), org, scale=(1.15, 0.85, 0.36)))
    o.append(ball(0.09, (b[0], b[1] + 0.0, b[2] - 0.035), mat("#e9752a", rough=0.6), scale=(1.1, 0.8, 0.3)))
    o += eyes(hc, hr, hs, az=30, el=14, er=0.036)
    o += cheeks(hc, hr, hs, az=55, el=-6, col="#f7908f")
    for s in (-1, 1):  # 날개
        o.append(ball(0.15, (s * 0.35, -0.02, 0.38), yel, scale=(0.45, 0.95, 0.75),
                      rot=(0, s * math.radians(-20), 0)))
        o.append(ball(0.09, (s * 0.14, -0.24, 0.05), org, scale=(1.05, 1.6, 0.45)))  # 발
    # 머리 깃털 세 가닥
    for dx, a in ((-0.04, 0.4), (0.0, 0.0), (0.045, -0.4)):
        o.append(tube([(dx, -0.04, 1.03), (dx * 1.8, -0.04, 1.10), (dx * 3 + 0.02 * a, -0.05, 1.13)], 0.022, m=yel))
    o.append(torus(0.215, 0.055, loc=(0, -0.02, 0.585), m=fur("#77b8ef", 0.3)))
    o.append(ball(0.07, (0.13, -0.22, 0.54), fur("#77b8ef", 0.3), scale=(0.8, 0.6, 1.3), rot=(0, 0.4, 0)))
    settle()


def v3():  # 보라 공룡(트리케라톱스) 인형
    pur = fur("#9a74e0", 0.4)
    pink = fur("#f48fb8", 0.35)
    horn = mat("#fff3df", rough=0.5, coat=0.3)
    o = []
    o.append(ball(0.34, (-0.08, 0.04, 0.36), pur, scale=(1.25, 0.95, 0.92)))
    o.append(ball(0.22, (-0.06, -0.18, 0.30), fur("#c7b2f2", 0.4), scale=(1.15, 0.45, 0.8)))  # 배
    for x in (-0.30, 0.12):  # 다리 넷
        for y in (-0.16, 0.24):
            o.append(ball(0.11, (x, y, 0.10), pur, scale=(1, 1, 1.0)))
    # 꼬리
    o.append(tube([(-0.40, 0.08, 0.36), (-0.62, 0.12, 0.26), (-0.80, 0.1, 0.22), (-0.92, 0.05, 0.28)], 0.14, m=pur,
                  radii=[1.0, 0.75, 0.45, 0.2]))
    # 등 가시
    for i, (x, z) in enumerate(((-0.40, 0.58), (-0.20, 0.68), (0.02, 0.68))):
        o.append(cyl(0.06, 0.11, r2=0.01, loc=(x, 0.06, z), m=pink, bevel=0.02,
                     rot=(0, math.radians(-20 + i * 15), 0)))
    hc, hr, hs = (0.38, -0.10, 0.62), 0.25, (1.05, 0.95, 0.92)
    # 목도리 같은 프릴 (부채꼴 판)
    fr = ball(0.25, (0.33, 0.04, 0.72), pink, scale=(1.0, 0.22, 0.82), rot=(math.radians(-10), 0, math.radians(-38)))
    o.append(fr)
    o.append(ball(hr, hc, pur, scale=hs))
    o.append(ball(0.14, surf(hc, hr * 0.75, 18, -20, hs), fur("#b598ea", 0.4), scale=(1.15, 0.9, 0.8)))
    o.append(cyl(0.065, 0.20, r2=0.01, loc=surf(hc, hr * 0.92, 22, 8, hs), m=horn, bevel=0.02,
                 rot=(math.radians(55), 0, math.radians(18))))
    for s in (-1, 1):
        o.append(cyl(0.05, 0.20, r2=0.008, loc=surf(hc, hr * 0.95, 20 + s * 38, 38, hs), m=horn, bevel=0.015,
                     rot=(math.radians(30), s * math.radians(25), 0)))
    o += eyes(hc, hr, hs, az=10 + 0, el=12, er=0.034)[0:0]
    for a in (-18, 42):
        o.append(ball(0.034, surf(hc, hr - 0.012, a, 14, hs), mat(INK, rough=0.12, coat=1.0), scale=(1, 0.75, 1.15)))
    for a in (-34, 62):
        o.append(ball(0.045, surf(hc, hr - 0.012, a, -4, hs), mat("#f59aa8", rough=0.8), scale=(1.2, 0.35, 0.8),
                      rot=(0, 0, math.radians(a))))
    g = group(o, rot=(0, 0, math.radians(-12)))
    settle()


def v4():  # 하얀 토끼 인형 + 분홍 리본
    wht = fur("#fff4e6", 0.3)
    pink = fur("#f7a1b5", 0.35)
    o = []
    o.append(ball(0.27, (0, 0.02, 0.30), wht, scale=(1.0, 0.9, 1.1)))
    hc, hr, hs = (0, -0.02, 0.74), 0.27, (1.08, 0.95, 0.92)
    o.append(ball(hr, hc, wht, scale=hs))
    for s in (-1, 1):
        rot = (math.radians(-8), s * math.radians(12), 0)
        o.append(ball(0.095, (s * 0.11, 0.02, 1.13), wht, scale=(0.85, 0.55, 2.3), rot=rot))
        o.append(ball(0.058, (s * 0.112, -0.03, 1.12), pink, scale=(0.75, 0.35, 2.4), rot=rot))
        o.append(ball(0.09, (s * 0.25, -0.12, 0.36), wht, scale=(0.8, 0.8, 1.35),
                      rot=(math.radians(-25), s * math.radians(-25), 0)))
        o.append(ball(0.11, (s * 0.14, -0.20, 0.09), wht, scale=(0.9, 1.4, 0.8)))
    o += eyes(hc, hr, hs, az=28, el=6, er=0.034)
    o += cheeks(hc, hr, hs, az=46, el=-10, col="#f78fa8")
    mz = surf(hc, hr * 0.9, 0, -12, hs)
    o.append(ball(0.03, (mz[0], mz[1] - 0.02, mz[2]), mat("#f2708f", rough=0.4, coat=0.5), scale=(1.3, 0.7, 0.9)))
    # 귀에 리본
    bow = (0.13, -0.04, 1.02)
    for s in (-1, 1):
        o.append(cyl(0.015, 0.10, r2=0.06, loc=(bow[0] + s * 0.05, bow[1], bow[2]), m=pink, bevel=0.02,
                     rot=(0, s * math.pi / 2, 0)))
    o.append(ball(0.03, (bow[0], bow[1] - 0.02, bow[2]), pink))
    o.append(ball(0.06, (0, 0.27, 0.14), wht))  # 꼬리
    settle()


def v5():  # 주황 고양이 인형 (줄무늬 꼬리, 웃는 눈)
    org = fur("#f3923e", 0.4)
    cream = fur("#ffe9cc", 0.25)
    o = []
    o.append(ball(0.30, (0, 0.02, 0.33), org, scale=(1.0, 0.9, 1.05)))
    o.append(ball(0.19, (0, -0.15, 0.30), cream, scale=(0.95, 0.5, 1.0)))
    hc, hr, hs = (0, -0.03, 0.80), 0.29, (1.12, 0.95, 0.9)
    o.append(ball(hr, hc, org, scale=hs))
    for s in (-1, 1):
        o.append(cyl(0.11, 0.20, r2=0.015, loc=(s * 0.20, 0.0, 1.03), m=org, bevel=0.03,
                     rot=(0, s * math.radians(22), 0)))
        o.append(cyl(0.06, 0.12, r2=0.008, loc=(s * 0.195, -0.06, 1.02), m=fur("#f7a7b4", 0.3), bevel=0.015,
                     rot=(0, s * math.radians(22), 0)))
        o.append(ball(0.10, (s * 0.27, -0.10, 0.40), org, scale=(0.8, 0.8, 1.4),
                      rot=(math.radians(-25), s * math.radians(-25), 0)))
        o.append(ball(0.115, (s * 0.15, -0.21, 0.10), cream, scale=(0.95, 1.35, 0.8)))
    mz = surf(hc, hr * 0.8, 0, -20, hs)
    o.append(ball(0.12, mz, cream, scale=(1.3, 0.75, 0.75)))
    o.append(ball(0.03, (mz[0], mz[1] - 0.08, mz[2] + 0.04), mat("#f2708f", rough=0.4, coat=0.5), scale=(1.3, 0.7, 0.9)))
    o += happy_eyes(hc, hr, hs, az=27, el=12)
    o += cheeks(hc, hr, hs, az=50, el=-8)
    # 이마 줄무늬
    dark = fur("#d86a22", 0.3)
    for dx in (-0.06, 0.0, 0.06):
        o.append(ball(0.05, surf(hc, hr - 0.02, math.degrees(dx * 3.0), 48, hs), dark, scale=(0.35, 0.5, 1.1)))
    # 줄무늬 꼬리
    o.append(tube([(0.20, 0.20, 0.10), (0.45, 0.15, 0.12), (0.52, 0.0, 0.32), (0.46, -0.05, 0.58)], 0.065,
                  m=pattern("#f3923e", "#d86a22", "stripes", scale=6, rough=0.88, coat=0.0),
                  radii=[1.0, 1.0, 0.95, 0.85]))
    o.append(ball(0.055, (0.46, -0.05, 0.585), dark))
    settle()
