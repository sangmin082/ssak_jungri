"""화면에 쓰는 3D 아이콘. 함수 이름 = 그림 이름 (ui_<이름>)."""
import math
from kit import mat, pattern, lathe, cyl, torus, sphere, box, group

GOLD = dict(color="#f5bd3c", rough=0.28, metal=0.85)

def _gold(): return mat(**GOLD)

def coin():
    g = _gold()
    cyl(0.5, 0.14, loc=(0, 0, 0.5), m=g, rot=(math.pi / 2, 0, 0.35), bevel=0.05)
    cyl(0.34, 0.03, loc=(0.05, -0.08, 0.5), m=mat("#e9a72a", rough=0.3, metal=0.85), rot=(math.pi / 2, 0, 0.35), bevel=0.012)
    # 가운데 별
    star_shape(0.17, 0.08, (0.07, -0.11, 0.5), mat("#ffd970", rough=0.25, metal=0.8), rot=(math.pi / 2, 0, 0.35), depth=0.04)

def star_shape(R, r, loc, m, rot=(0, 0, 0), depth=0.18, n=5):
    import bpy, bmesh
    me = bpy.data.meshes.new("star"); bm = bmesh.new()
    top, bot = [], []
    for i in range(2 * n):
        a = math.pi / 2 + i * math.pi / n
        rr = R if i % 2 == 0 else r
        top.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), depth / 2)))
        bot.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), -depth / 2)))
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    for i in range(2 * n):
        j = (i + 1) % (2 * n)
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("star", me); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    o.data.materials.append(m)
    b = o.modifiers.new("b", "BEVEL"); b.width = depth * 0.35; b.segments = 5
    for p in o.data.polygons: p.use_smooth = True
    return o

def star():
    star_shape(0.55, 0.26, (0, 0, 0.55), mat("#ffc83d", rough=0.25, coat=0.8), rot=(math.pi / 2 - 0.15, 0, 0.1), depth=0.26)

def star_empty():
    star_shape(0.55, 0.26, (0, 0, 0.55), mat("#d9cbb8", rough=0.5), rot=(math.pi / 2 - 0.15, 0, 0.1), depth=0.26)

def heart_shape(s, loc, m, rot=(math.pi / 2, 0, 0), depth=0.3):
    import bpy, bmesh
    me = bpy.data.meshes.new("heart"); bm = bmesh.new()
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 17 * s, y / 17 * s))
    top = [bm.verts.new((x, y, depth / 2)) for x, y in pts]
    bot = [bm.verts.new((x, y, -depth / 2)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("heart", me); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.data.materials.append(m)
    b = o.modifiers.new("b", "BEVEL"); b.width = depth * 0.45; b.segments = 6
    for p in o.data.polygons: p.use_smooth = True
    return o

def heart():
    heart_shape(0.55, (0, 0, 0.52), mat("#ff5a6e", rough=0.22, coat=0.9), rot=(math.pi / 2 - 0.12, 0, 0.12))

def hint():  # 돋보기
    torus(0.3, 0.07, loc=(-0.08, 0, 0.62), m=mat("#f7c24a", rough=0.3, metal=0.7), rot=(math.pi / 2 - 0.1, 0, 0))
    cyl(0.29, 0.03, loc=(-0.08, 0.0, 0.62), m=mat("#cfe8ff", rough=0.02, trans=1.0), rot=(math.pi / 2 - 0.1, 0, 0), bevel=0)
    cyl(0.075, 0.5, loc=(0.27, 0.02, 0.2), m=mat("#e8696f", rough=0.35, coat=0.5), rot=(0, 0.75, 0), bevel=0.03)

def settings():  # 톱니바퀴
    g = mat("#9fb3c8", rough=0.3, metal=0.6)
    cyl(0.4, 0.2, loc=(0, 0, 0.5), m=g, rot=(math.pi / 2 - 0.2, 0, 0), bevel=0.04)
    for i in range(8):
        a = i * math.pi / 4
        box((0.16, 0.2, 0.16), loc=(0.47 * math.cos(a), 0, 0.5 + 0.47 * math.sin(a)), m=g, bevel=0.04, rot=(0, -a, 0))
    cyl(0.15, 0.24, loc=(0, -0.01, 0.5), m=mat("#5e6f82", rough=0.4, metal=0.5), rot=(math.pi / 2 - 0.2, 0, 0), bevel=0.03)

def shop():  # 쇼핑백
    box((0.8, 0.4, 0.75), loc=(0, 0, 0.375), m=mat("#ff8fa3", rough=0.45, coat=0.3), bevel=0.05)
    box((0.82, 0.42, 0.12), loc=(0, 0, 0.7), m=mat("#f26f8a", rough=0.45, coat=0.3), bevel=0.04)
    for x in (-0.18, 0.18):
        torus(0.14, 0.03, loc=(x, 0, 0.78), m=mat("#fff1e0", rough=0.6), rot=(math.pi / 2, 0, 0))
    heart_shape(0.17, (0, -0.21, 0.38), mat("#fff1e0", rough=0.4), depth=0.05)

def gift():
    box((0.8, 0.7, 0.6), loc=(0, 0, 0.3), m=mat("#7fc8f0", rough=0.4, coat=0.4), bevel=0.05)
    box((0.9, 0.8, 0.16), loc=(0, 0, 0.66), m=mat("#5aaee0", rough=0.4, coat=0.4), bevel=0.05)
    r = mat("#ffd25e", rough=0.35, coat=0.5)
    box((0.16, 0.82, 0.78), loc=(0, 0, 0.38), m=r, bevel=0.02)
    box((0.92, 0.16, 0.78), loc=(0, 0, 0.38), m=r, bevel=0.02)
    for s in (-1, 1):
        torus(0.14, 0.06, loc=(s * 0.14, 0, 0.84), m=r, rot=(math.pi / 2, s * 0.5, 0))

def daily():  # 달력
    box((0.85, 0.16, 0.85), loc=(0, 0, 0.45), m=mat("#fff3e4", rough=0.5), bevel=0.06)
    box((0.87, 0.18, 0.25), loc=(0, 0, 0.78), m=mat("#ff7f8f", rough=0.4, coat=0.4), bevel=0.06)
    for x in (-0.22, 0.22):
        cyl(0.05, 0.2, loc=(x, -0.03, 0.92), m=mat("#8a7a70", rough=0.3, metal=0.6))
    for i in range(3):
        for j in range(3):
            c = "#ff7f8f" if (i, j) == (1, 1) else "#e4d6c6"
            box((0.13, 0.04, 0.1), loc=(-0.22 + i * 0.22, -0.09, 0.53 - j * 0.15), m=mat(c, rough=0.5), bevel=0.02)

def collection():  # 앨범 책
    box((0.72, 0.22, 0.88), loc=(0, 0, 0.44), m=mat("#9b7fe0", rough=0.45, coat=0.4), bevel=0.06, rot=(0, 0, 0.18))
    box((0.66, 0.2, 0.82), loc=(0.03, 0.02, 0.44), m=mat("#fff3e4", rough=0.6), bevel=0.03, rot=(0, 0, 0.18))
    star_shape(0.18, 0.08, (0.02, -0.14, 0.5), mat("#ffc83d", rough=0.25, coat=0.8), rot=(math.pi / 2, 0, 0.18), depth=0.06)

def decor():  # 페인트 롤러
    cyl(0.17, 0.75, loc=(0, 0, 0.75), m=mat("#7fd4b0", rough=0.85, sheen=0.4), rot=(0, math.pi / 2, 0), bevel=0.06)
    m = mat("#b9a48c", rough=0.3, metal=0.7)
    cyl(0.025, 0.25, loc=(0.42, 0, 0.66), m=m, rot=(0, 0, 0))
    cyl(0.025, 0.42, loc=(0.21, 0, 0.53), m=m, rot=(0, math.pi / 2, 0))
    cyl(0.07, 0.48, loc=(0.0, 0, 0.27), m=mat("#f6b84a", rough=0.4, coat=0.5), rot=(0, 0, 0), bevel=0.03)

def lock():
    torus(0.22, 0.07, loc=(0, 0, 0.72), m=mat("#b8c2cc", rough=0.25, metal=0.9), rot=(math.pi / 2, 0, 0))
    box((0.7, 0.32, 0.55), loc=(0, 0, 0.33), m=mat("#f5bd3c", rough=0.3, metal=0.8), bevel=0.08)
    cyl(0.07, 0.05, loc=(0, -0.17, 0.36), m=mat("#5a4632", rough=0.4), rot=(math.pi / 2, 0, 0), bevel=0.01)

def flame():
    lathe([(0.0, 0.0), (0.3, 0.05), (0.38, 0.25), (0.3, 0.5), (0.15, 0.75), (0.0, 0.95)], mat("#ff7a3d", rough=0.3, emit=0.6))
    lathe([(0.0, 0.0), (0.18, 0.05), (0.22, 0.2), (0.15, 0.4), (0.0, 0.58)], mat("#ffd34d", rough=0.3, emit=0.8), loc=(0, -0.2, 0.02))

def chest():
    import bpy
    wood = mat("#c4723c", rough=0.5)
    box((1.0, 0.62, 0.48), loc=(0, 0, 0.24), m=wood, bevel=0.05)
    # 둥근 뚜껑: 반원통
    lid = cyl(0.31, 1.0, loc=(0, 0, 0.48), m=mat("#d9894c", rough=0.5), rot=(0, math.pi / 2, 0), bevel=0.04)
    lid.scale = (1, 1, 1)
    g = mat("#f5bd3c", rough=0.3, metal=0.85)
    for x in (-0.33, 0.33):
        box((0.1, 0.66, 0.5), loc=(x, 0, 0.25), m=g, bevel=0.02)
        torus(0.31, 0.05, loc=(x, 0, 0.48), m=g, rot=(0, math.pi / 2, 0))
    box((0.2, 0.08, 0.24), loc=(0, -0.33, 0.46), m=g, bevel=0.03)
    for i in range(5):
        sphere(0.09, loc=(-0.25 + i * 0.12, 0.0, 0.76 + 0.03 * (i % 2)), m=mat("#ffd24a", rough=0.25, metal=0.9))


def noads():  # 광고 없는 TV
    box((0.9, 0.3, 0.65), loc=(0, 0, 0.42), m=mat("#7fc8f0", rough=0.4, coat=0.4), bevel=0.08)
    box((0.68, 0.05, 0.45), loc=(0, -0.15, 0.42), m=mat("#2e3b4a", rough=0.2), bevel=0.03)
    r = mat("#ff5a6e", rough=0.3, coat=0.6)
    cyl(0.05, 0.75, loc=(0, -0.22, 0.42), m=r, rot=(0, math.pi / 4, 0), bevel=0.02)
    for x in (-0.25, 0.25):
        cyl(0.04, 0.2, loc=(x, 0, 0.08), m=mat("#5e6f82", rough=0.4), bevel=0.01)

def order_box():  # 주문 상자: 위가 열린 골판지 상자, 안이 보이게 앞으로 기울임
    import bpy
    kraft = mat("#dba664", rough=0.7)
    inner = mat("#b57a3c", rough=0.85)
    parts = [box((1.0, 0.8, 0.06), loc=(0, 0, 0.03), m=inner, bevel=0.01)]
    for (sz, lc) in [((1.0, 0.07, 0.6), (0, -0.37, 0.3)), ((1.0, 0.07, 0.6), (0, 0.37, 0.3)),
                     ((0.07, 0.8, 0.6), (-0.47, 0, 0.3)), ((0.07, 0.8, 0.6), (0.47, 0, 0.3))]:
        parts.append(box(sz, loc=lc, m=kraft, bevel=0.015))
    # 안쪽 면은 진하게 (그림자 느낌)
    for (sz, lc) in [((0.86, 0.01, 0.56), (0, 0.33, 0.32)), ((0.01, 0.72, 0.56), (-0.43, 0, 0.32)), ((0.01, 0.72, 0.56), (0.43, 0, 0.32))]:
        parts.append(box(sz, loc=lc, m=inner, bevel=0))
    # 앞면 테이프 자국
    parts.append(box((0.16, 0.01, 0.6), loc=(0, -0.41, 0.3), m=mat("#edd3a0", rough=0.35, coat=0.3), bevel=0))
    group(parts, rot=(0.55, 0, 0))
