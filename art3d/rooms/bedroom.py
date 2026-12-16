"""대학생 침실 (꿈 많은 대학생 소라) — 3D 미니어처 디오라마.

  python rooms/bedroom.py                 # 칸마다 스타일 0~3 굽기 + 미리보기 4장 + Surface 줄
  python rooms/bedroom.py --preview       # 미리보기 4장만 (빠른 확인)
  python rooms/bedroom.py --only bed,rug  # 일부 칸만 굽기
  환경변수: SAMPLES (기본 40), PCT (해상도 %, 기본 100)

배치 (뒷벽 y=0, 바닥 z=0, x −2.5~2.5):
  옷장 뒤 왼쪽 x −2.44~−1.58 (윗면 z 2.15) · 협탁+무드등 x −1.43~−0.89 (윗면 z 0.60)
  침대 가운데 x −0.75~1.05, y 0~−2.12 (이불 윗면 z ≈ 0.60) · 액자 침대 위 벽
  책상 오른쪽 x 1.30~2.44 (윗면 z 0.75) + 의자 · 창문 책상 위 (창턱 z 1.32)
  러그 침대 앞 (가운데 0.15, −3.15) · 화분 앞 왼쪽 (−1.65, −3.40)
"""
import argparse, math, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import numpy as np
import bpy
from kit import (mat, pattern, box, cyl, sphere, torus, lathe, lathe_mod, tube, slab, group, hexcol,
                 rrect, heart_pts, star_pts, puff, metablob, loop)
import roomkit
from roomkit import slot

ROOM = "bedroom"
LAYERS = ["wall", "floor", "window", "frame", "wardrobe", "desk", "bed", "lamp", "rug", "plant"]
SLOTS = ["bed", "wall", "floor", "wardrobe", "desk", "window", "rug", "lamp", "frame", "plant"]
PI = math.pi
WHITE, INK = "#fff6ea", "#2e2320"

# ───────────────────────── 재질 도구 ─────────────────────────

def _c(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


_imgs = {}

def img(name, n, fn, ss=2):
    """n×n 이음매 없는 무늬 그림. fn(u, v) → (m, m, 3 또는 4) sRGB 0~1 (u→오른쪽, v→위)."""
    if name in _imgs:
        return _imgs[name]
    m = n * ss
    v, u = np.mgrid[0:m, 0:m].astype(np.float32)
    u, v = (u + 0.5) / m, (v + 0.5) / m
    a = fn(u, v).astype(np.float32)
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((m, m, 1), np.float32)], axis=2)
    a = a.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    im = bpy.data.images.new(name, n, n, alpha=True)
    im.pixels.foreach_set(a.ravel())
    im.pack()
    _imgs[name] = im
    return im


def fill(u, col):
    return np.broadcast_to(_c(col), u.shape + (3,)).copy()


def paint(a, mask, col):
    k = mask[..., None].astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - k) + _c(col) * k
    return a


def wrap(d):
    return (d + 0.5) % 1.0 - 0.5


def m_circle(u, v, cx, cy, r, sx=1.0):
    return (wrap(u - cx) / sx) ** 2 + wrap(v - cy) ** 2 < r * r


def m_star(u, v, cx, cy, R, inner=0.45, rot=0.0):
    x, y = wrap(u - cx), wrap(v - cy)
    rho = np.hypot(x, y)
    a = np.arctan2(y, x) - PI / 2 - rot
    seg = 2 * PI / 5
    b = np.mod(a, seg)
    phi = np.abs(b - seg / 2)            # 0 = 오목한 곳, seg/2 = 꼭짓점
    phi = seg / 2 - phi                  # 0 = 꼭짓점
    px, py = rho * np.cos(phi), rho * np.sin(phi)
    tx, ty = R, 0.0
    vx, vy = R * inner * math.cos(seg / 2), R * inner * math.sin(seg / 2)
    cross_p = (vx - tx) * (py - ty) - (vy - ty) * (px - tx)
    cross_o = (vx - tx) * (0 - ty) - (vy - ty) * (0 - tx)
    return (np.sign(cross_p) == np.sign(cross_o)) | (rho < R * inner * 0.9)


def m_heart(u, v, cx, cy, s):
    x, y = wrap(u - cx) / s, wrap(v - cy) / s + 0.15
    return (x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0


def m_cloud(u, v, cx, cy, s):
    m = np.zeros(u.shape, bool)
    for dx, dy, r in ((-0.9, 0, 0.55), (-0.25, 0.35, 0.7), (0.5, 0.2, 0.6), (1.0, -0.05, 0.45), (0.1, -0.1, 0.6)):
        m |= m_circle(u, v, cx + dx * s, cy + dy * s, r * s)
    m |= (np.abs(wrap(u - cx)) < 1.0 * s) & (wrap(v - cy) > -0.45 * s) & (wrap(v - cy) < 0)
    return m


def M(color=WHITE, im=None, tile=1.0, rough=0.5, coat=0.0, sheen=0.0, metal=0.0, emit=0.0,
      grime=0.0, grime_col="#8a7a62", bump=0.0, bump_scale=60.0, space="object", offset=(0, 0, 0),
      alpha=False, proj="BOX", wood=None, wood_scale=5.0, name="M"):
    """만능 재질: 단색/무늬 그림(im)/나뭇결(wood=(밝은, 어두운)) + 얼룩(grime) + 천 결(bump) + 빛(emit)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    if space == "world":
        vec = N.new("ShaderNodeNewGeometry").outputs["Position"]
    else:
        vec = N.new("ShaderNodeTexCoord").outputs["Object"]
    col = None
    if im is not None:
        mul = N.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = (1 / tile, 1 / tile, 1 / tile)
        add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"; add.inputs[1].default_value = offset
        L.new(vec, mul.inputs[0]); L.new(mul.outputs[0], add.inputs[0])
        t = N.new("ShaderNodeTexImage"); t.image = im; t.projection = proj
        t.projection_blend = 0.15; t.interpolation = "Cubic"; t.extension = "REPEAT"
        L.new(add.outputs[0], t.inputs["Vector"])
        col = t.outputs["Color"]
        if alpha:
            L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    elif wood is not None:
        oi = N.new("ShaderNodeObjectInfo")
        r = N.new("ShaderNodeVectorMath"); r.operation = "MULTIPLY"; r.inputs[1].default_value = (7.0, 13.0, 3.0)
        L.new(oi.outputs["Random"], r.inputs[0])
        add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"
        L.new(vec, add.inputs[0]); L.new(r.outputs[0], add.inputs[1])
        sc = N.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = (1.0, 0.12, 1.0)
        L.new(add.outputs[0], sc.inputs[0])
        w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "X"
        w.inputs["Scale"].default_value = wood_scale; w.inputs["Distortion"].default_value = 6.0
        w.inputs["Detail"].default_value = 3.0; w.inputs["Detail Scale"].default_value = 1.5
        L.new(sc.outputs[0], w.inputs["Vector"])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = hexcol(wood[0]); mix.inputs[7].default_value = hexcol(wood[1])
        mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.35; mr.inputs[2].default_value = 0.95
        L.new(w.outputs["Fac"], mr.inputs[0]); L.new(mr.outputs[0], mix.inputs[0])
        col = mix.outputs[2]
    if grime:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2
        nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.6
        g = N.new("ShaderNodeNewGeometry"); L.new(g.outputs["Position"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.52; mr.inputs[2].default_value = 0.72
        mr.inputs[3].default_value = 0.0; mr.inputs[4].default_value = grime
        L.new(nz.outputs["Fac"], mr.inputs[0])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        if col is None:
            mix.inputs[6].default_value = hexcol(color)
        else:
            L.new(col, mix.inputs[6])
        mix.inputs[7].default_value = hexcol(grime_col)
        L.new(mr.outputs[0], mix.inputs[0])
        col = mix.outputs[2]
    if col is None:
        b.inputs["Base Color"].default_value = hexcol(color)
        if emit:
            b.inputs["Emission Color"].default_value = hexcol(color)
    else:
        L.new(col, b.inputs["Base Color"])
        if emit:
            L.new(col, b.inputs["Emission Color"])
    if emit:
        b.inputs["Emission Strength"].default_value = emit
    if bump:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bump_scale
        nz.inputs["Detail"].default_value = 4.0
        L.new(vec, nz.inputs["Vector"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def cloth(color, im=None, tile=1.0, grime=0.0, sheen=0.45, **kw):
    return M(color, im=im, tile=tile, rough=0.82, sheen=sheen, grime=grime, bump=0.12, bump_scale=90, **kw)


def plastic(color, rough=0.32, coat=0.5, **kw):
    return M(color, rough=rough, coat=coat, **kw)


def _mixhex(a, b, t):
    ca, cb = _c(a), _c(b)
    c = ca + (cb - ca) * t
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


def wood_m(light, dark, rough=0.5, coat=0.15, grime=0.0, scale=5.0, contrast=0.5):
    """나뭇결 (가구용은 결이 너무 진하지 않게 contrast로 줄인다)."""
    return M(wood=(light, _mixhex(light, dark, contrast)), rough=rough, coat=coat, grime=grime, wood_scale=scale)


def gold():
    return mat("#e8bd66", rough=0.25, metal=1.0)


def soften(o, k=2, displace=0.0, dscale=0.35):
    """천처럼: 잘게 나누고(subsurf) 살짝 울퉁불퉁하게."""
    s = o.modifiers.new("sub2", "SUBSURF"); s.levels = k; s.render_levels = k
    if displace:
        t = bpy.data.textures.new("wr", "CLOUDS"); t.noise_scale = dscale
        d = o.modifiers.new("disp", "DISPLACE"); d.texture = t; d.strength = displace; d.mid_level = 0.5
        d.texture_coords = "GLOBAL"
    return o


def wall_slab(pts, depth, m, x, z, y=0.0, bevel=0.015, subsurf=0):
    """벽에 붙은 판: 2D 외곽선(x 오른쪽, y 위)을 벽 앞(−y)으로 depth만큼. 뒷면이 y 에 닿는다."""
    return slab(pts, depth, m=m, loc=(x, y - depth / 2, z), rot=(PI / 2, 0, 0), bevel=bevel, subsurf=subsurf)


def curtain(x0, x1, zt, zb, y, m, folds=5, amp=0.035, tie=None, outer="L", thick=0.018, nu=64, nv=40, droop=0.0):
    """주름진 커튼 한 폭. tie=(묶는 높이, 그 높이에서 폭 비율) → 바깥쪽으로 모아 묶은 모양."""
    import bmesh
    bm = bmesh.new(); grid = []
    W = x1 - x0
    for j in range(nv + 1):
        t = j / nv; z = zt + (zb - zt) * t
        f = 1.0
        if tie:
            zt_, fr = tie
            if z >= zt_:
                d = (z - zt_) / max(zt - zt_, 1e-3)
                f = fr + (1 - fr) * (3 * d * d - 2 * d ** 3)
            else:
                d = min(1.0, (zt_ - z) / max(zt_ - zb, 1e-3))
                f = fr + (0.78 - fr) * (3 * d * d - 2 * d ** 3)
        row = []
        for i in range(nu + 1):
            s = i / nu
            uu = s * f
            x = x0 + W * uu if outer == "L" else x1 - W * uu
            a = amp * (1.4 - 0.4 * f)
            yy = y - a * math.sin(2 * PI * folds * s) - a
            zz = z + (droop * math.sin(PI * s) if j == nv else 0) + 0.012 * math.sin(2 * PI * folds * s) * t
            row.append(bm.verts.new((x, yy, zz)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new("curtain"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("curtain", me); bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    so = o.modifiers.new("sol", "SOLIDIFY"); so.thickness = thick; so.offset = 0
    s = o.modifiers.new("sub", "SUBSURF"); s.levels = 1; s.render_levels = 2
    for p in o.data.polygons:
        p.use_smooth = True
    return o


class scaled:
    """with scaled(center, k): 안에서 만든 (부모 없는) 물체들을 center 기준으로 k배."""
    def __init__(self, center, k):
        self.c, self.k = center, k
    def __enter__(self):
        self.before = set(bpy.data.objects)
    def __exit__(self, *a):
        from mathutils import Vector
        c = Vector(self.c)
        for o in set(bpy.data.objects) - self.before:
            if o.parent is None:
                o.location = c + (o.location - c) * self.k
                o.scale = o.scale * self.k


def tri_pts(w, h):
    return [(-w / 2, 0), (0, -h), (w / 2, 0)]


def bunting(x0, x1, z, y, sag, cols, n=7, fw=0.12, fh=0.15):
    pts = []
    for i in range(13):
        t = i / 12
        pts.append((x0 + (x1 - x0) * t, y, z - sag * 4 * t * (1 - t)))
    objs = [tube(pts, 0.006, m=mat("#f3e6d0", rough=0.8))]
    for i in range(n):
        t = (i + 0.5) / n
        x = x0 + (x1 - x0) * t; zz = z - sag * 4 * t * (1 - t)
        ang = math.atan2(-sag * 4 * (1 - 2 * t), (x1 - x0))
        objs.append(slab(tri_pts(fw, fh), 0.012, m=cloth(cols[i % len(cols)], sheen=0.3),
                         loc=(x, y - 0.008, zz), rot=(PI / 2, ang, 0), bevel=0.004))
    return objs


# ───────────────────────── 치수 ─────────────────────────
WALL_H = 5.0
FY = -0.06                      # 가구 뒷면 (벽 장식 레일 앞)
WARD = dict(x0=-2.44, x1=-1.58, y0=-0.66, y1=FY, top=2.15)
NIGHT = dict(x0=-1.43, x1=-0.89, y0=-0.52, y1=FY, top=0.60)
BED = dict(x0=-0.75, x1=1.05, y0=-2.12, y1=-0.08, top=0.60)
DESK = dict(x0=1.30, x1=2.44, y0=-0.64, y1=FY, top=0.75)
WIN = dict(x0=1.36, x1=2.24, zb=1.32, zt=2.42)
FRAME_C = (0.15, 2.05)
RUG_C = (0.15, -3.15)
PLANT_C = (-1.32, -3.32)


def cx(d):
    return (d["x0"] + d["x1"]) / 2


def cy(d):
    return (d["y0"] + d["y1"]) / 2


# ───────────────────────── 벽 ─────────────────────────

def tex_stars(u, v):
    a = fill(u, "#d8cbf4")
    for (x, y, r) in ((0.06, 0.05, 0.11), (0.62, 0.56, 0.035), (0.35, 0.82, 0.016), (0.84, 0.17, 0.016)):
        a = paint(a, m_circle(u, v, x, y, r), "#eadff9" if r > 0.05 else "#fbf3d0")
    for (x, y, R, rot) in ((0.28, 0.28, 0.11, 0.2), (0.78, 0.78, 0.09, -0.3), (0.13, 0.7, 0.055, 0.5), (0.6, 0.08, 0.05, 0.0)):
        a = paint(a, m_star(u, v, x, y, R, 0.48, rot), "#fff0b8")
    return a


def tex_clouds(u, v):
    a = fill(u, "#bfe2f8")
    a = paint(a, m_cloud(u, v, 0.27, 0.68, 0.11), "#fbfcff")
    a = paint(a, m_cloud(u, v, 0.76, 0.22, 0.085), "#fbfcff")
    for (x, y) in ((0.75, 0.75), (0.2, 0.2), (0.5, 0.45)):
        a = paint(a, m_circle(u, v, x, y, 0.012), "#e2f2fc")
    return a


def tex_gingham(base, mid, dark, k=4):
    def f(u, v):
        a = fill(u, base)
        bu = (np.mod(u * k, 1.0) < 0.5); bv = (np.mod(v * k, 1.0) < 0.5)
        a = paint(a, bu ^ bv, mid)
        a = paint(a, bu & bv, dark)
        return a
    return f


def tex_beadboard(base, line):
    def f(u, v):
        a = fill(u, base)
        return paint(a, np.mod(u * 4, 1.0) < 0.05, line)
    return f


def walls(m_back, m_side, wains=None, rail=None, base_m=None):
    o = [box((5.4, 0.2, WALL_H), loc=(0, 0.1, WALL_H / 2), m=m_back, bevel=0)]
    for s in (-1, 1):
        o.append(box((0.2, 7.0, WALL_H), loc=(s * 2.6, -3.3, WALL_H / 2), m=m_side, bevel=0))
    bm = base_m or plastic(WHITE, rough=0.4, coat=0.2)
    o.append(box((5.0, 0.04, 0.14), loc=(0, -0.02, 0.07), m=bm, bevel=0.01))
    for s in (-1, 1):
        o.append(box((0.04, 6.8, 0.14), loc=(s * 2.48, -3.4, 0.07), m=bm, bevel=0.01))
    if wains:
        h = 0.92
        o.append(box((5.0, 0.03, h), loc=(0, -0.015, h / 2), m=wains, bevel=0.005))
        for s in (-1, 1):
            o.append(box((0.03, 6.8, h), loc=(s * 2.485, -3.4, h / 2), m=wains, bevel=0.005))
    if rail:
        o.append(box((5.0, 0.05, 0.05), loc=(0, -0.025, 0.93), m=rail, bevel=0.015))
        for s in (-1, 1):
            o.append(box((0.05, 6.8, 0.05), loc=(s * 2.475, -3.4, 0.93), m=rail, bevel=0.015))
    return o


def wall_0():
    m = M("#cfc7b8", rough=0.75, grime=0.55, grime_col="#a99a7c", bump=0.05, bump_scale=8, space="world")
    walls(m, m, base_m=M("#b7ad9c", rough=0.6, grime=0.5))
    # 금 간 자국
    ink = mat("#6f6252", rough=0.8)
    tube([(-0.85, -0.003, 3.05), (-0.72, -0.003, 2.98), (-0.66, -0.003, 3.06), (-0.52, -0.003, 2.96), (-0.45, -0.003, 2.85)], 0.007, m=ink)
    tube([(0.95, -0.003, 0.75), (1.03, -0.003, 0.6), (0.97, -0.003, 0.45), (1.05, -0.003, 0.3)], 0.007, m=ink)
    # 누런 물 얼룩 (얇은 판)
    for (x, z, s) in ((-1.0, 2.9, 0.34),):
        pts = [(s * math.cos(a) * (1 + 0.15 * math.sin(3 * a)), s * 0.6 * math.sin(a) * (1 + 0.2 * math.cos(2 * a)))
               for a in np.linspace(0, 2 * PI, 40, endpoint=False)]
        wall_slab(pts, 0.002, M("#c9bc9f", rough=0.9, grime=0.4, grime_col="#b8a983"), x, z, bevel=0)
    # 테이프 (금 위에 붙인)
    tape = M("#e9d9a8", rough=0.55, coat=0.2)
    wall_slab(rrect(0.24, 0.07, 0.01), 0.006, tape, -0.62, 3.0, bevel=0.002)
    box((0.22, 0.006, 0.065), loc=(1.0, -0.003, 0.5), m=tape, bevel=0.002, rot=(0, 0.5, 0))


def wall_1():
    im = img("wstars", 256, tex_stars)
    m_b = M(im=im, tile=1.1, rough=0.7, space="world", bump=0.03, bump_scale=10)
    wains = M("#b6a3e6", rough=0.6, coat=0.1)
    walls(m_b, m_b, wains=wains, rail=plastic("#fff3dd", rough=0.4, coat=0.3), base_m=plastic("#fff3dd"))
    # 판자 줄 (웨인스코팅 세로 홈)
    for i in range(-12, 13):
        box((0.012, 0.012, 0.86), loc=(i * 0.2, -0.032, 0.45), m=M("#a592da", rough=0.6), bevel=0.004)


def wall_2():
    im = img("wclouds", 256, tex_clouds)
    m_b = M(im=im, tile=1.3, rough=0.7, space="world", bump=0.03, bump_scale=10)
    bb = img("bead", 128, tex_beadboard("#fff6ea", "#e8dccb"))
    walls(m_b, m_b, wains=M(im=bb, tile=0.8, rough=0.5, coat=0.2, space="world"),
          rail=plastic("#9fd0f0", rough=0.4), base_m=plastic("#9fd0f0"))


def wall_3():
    im = img("wging", 256, tex_gingham("#ffe6d8", "#ffcdb8", "#ffb498", k=4))
    m_b = M(im=im, tile=0.7, rough=0.75, space="world", bump=0.05, bump_scale=40)
    walls(m_b, m_b, wains=plastic("#fff2e3", rough=0.5, coat=0.15),
          rail=plastic("#f49a86", rough=0.4), base_m=plastic("#f49a86"))
    # 웨인스코팅 액자 몰딩
    trim = plastic("#ffe2cf", rough=0.45)
    for i in range(-5, 5):
        x = i * 0.5 + 0.25
        loop([(x - 0.18, -0.035, 0.18), (x + 0.18, -0.035, 0.18), (x + 0.18, -0.035, 0.76), (x - 0.18, -0.035, 0.76)], 0.01, m=trim)


# ───────────────────────── 바닥 ─────────────────────────

def planks(m_list, gap=0.008, w=0.3, seed=1, grime_m=None):
    rng = np.random.default_rng(seed)
    xs = np.arange(-2.46, 2.46, w)
    o = []
    for i, x0 in enumerate(xs):
        x1 = min(x0 + w, 2.46)
        y = -0.04 - rng.uniform(0, 1.6)
        ys = [-0.04]
        while y > -6.0:
            ys.append(y); y -= rng.uniform(1.4, 2.2)
        ys.append(-6.0)
        for a, b in zip(ys, ys[1:]):
            m = m_list[int(rng.integers(len(m_list)))]
            o.append(box((x1 - x0 - gap, a - b - gap, 0.06), loc=((x0 + x1) / 2, (a + b) / 2, -0.03), m=m, bevel=0.012))
    # 이음매 그늘
    box((4.92, 6.0, 0.02), loc=(0, -3.02, -0.05), m=mat("#4a3426", rough=0.9), bevel=0)
    return o


def floor_0():
    ms = [M(wood=("#a99f92", "#958b7d"), rough=0.7, grime=0.6, grime_col="#7a7062", wood_scale=1.6),
          M(wood=("#9e9487", "#8c8274"), rough=0.7, grime=0.6, grime_col="#7a7062", wood_scale=1.6),
          M(wood=("#b0a698", "#9d9385"), rough=0.7, grime=0.5, grime_col="#7a7062", wood_scale=1.6)]
    planks(ms, gap=0.014, seed=3)
    # 긁힌 자국·얼룩
    sc = mat("#c9c0b2", rough=0.8)
    for (x, y, a) in ((-1.0, -2.6, 0.3), (0.9, -3.6, -0.4), (-0.2, -1.2, 0.1), (1.6, -2.4, 0.8)):
        box((0.35, 0.012, 0.004), loc=(x, y, 0.001), m=sc, bevel=0, rot=(0, 0, a))


def floor_1():
    ms = [wood_m("#eab66c", "#d79a52", coat=0.35, scale=1.6, contrast=1.0), wood_m("#f0c07a", "#dca35c", coat=0.35, scale=1.6, contrast=1.0),
          wood_m("#e3ab62", "#cc8f4a", coat=0.35, scale=1.6, contrast=1.0)]
    planks(ms, seed=5)


def floor_2():
    ms = [wood_m("#f7efe4", "#ece0cf", coat=0.25, scale=1.6, contrast=1.0), wood_m("#f3e9dc", "#e6d8c5", coat=0.25, scale=1.6, contrast=1.0),
          wood_m("#faf3ea", "#efe5d6", coat=0.25, scale=1.6, contrast=1.0)]
    planks(ms, w=0.24, seed=7)


def tex_diamond(u, v):
    k = 2
    p, q = (u + v) * k, (u - v) * k
    a = fill(u, "#fff1e6")
    par = (np.floor(p) + np.floor(q)) % 2 == 0
    a = paint(a, par, "#c9e6e0")
    fp, fq = np.mod(p, 1), np.mod(q, 1)
    # 가운데 작은 마름모
    a = paint(a, (np.abs(fp - 0.5) + np.abs(fq - 0.5) < 0.16) & ~par, "#f6c9cf")
    grout = (fp < 0.03) | (fp > 0.97) | (fq < 0.03) | (fq > 0.97)
    return paint(a, grout, "#e2d6c8")


def floor_3():
    im = img("fdiamond", 512, tex_diamond)
    m = M(im=im, tile=1.0, rough=0.25, coat=0.6, space="world")
    nt = m.node_tree
    t = [n for n in nt.nodes if n.type == "TEX_IMAGE"][0]
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(t.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    box((4.92, 5.96, 0.06), loc=(0, -3.02, -0.03), m=m, bevel=0)


# ───────────────────────── 옷장 ─────────────────────────

def wardrobe(body, door, knob, trim=None, foot=None, door_fn=None, ajar=0.0, crown=None):
    d = WARD; x, y = cx(d), cy(d)
    w, dp = d["x1"] - d["x0"], d["y1"] - d["y0"]
    o = []
    o.append(box((w, dp, 1.97), loc=(x, y, 0.12 + 1.97 / 2), m=body, bevel=0.035))
    o.append(box((w + 0.06, dp + 0.04, 0.08), loc=(x, y - 0.01, d["top"] - 0.04), m=crown or trim or body, bevel=0.03))
    o.append(box((w + 0.02, dp + 0.02, 0.08), loc=(x, y - 0.005, 0.15), m=trim or body, bevel=0.025))
    for fx in (d["x0"] + 0.1, d["x1"] - 0.1):
        for fy in (d["y0"] + 0.1, d["y1"] - 0.1):
            if foot == "bun":
                sphere(0.06, loc=(fx, fy, 0.06), m=trim or body, scale=(1, 1, 0.9))
            else:
                cyl(0.04, 0.12, loc=(fx, fy, 0.06), m=trim or body, bevel=0.01, r2=0.03)
    # 문 두 짝
    dw = w / 2 - 0.035
    for side in (-1, 1):
        hx = x + side * (w / 2 - 0.02)        # 경첩 (바깥쪽)
        parts = []
        parts.append(box((dw, 0.035, 1.8), loc=(-side * dw / 2, -0.0175, 0), m=door, bevel=0.02))
        if door_fn:
            parts += door_fn(-side * dw / 2, side, dw)
        parts.append(knob(-side * (dw - 0.07), side))
        rot = (0, 0, side * ajar) if (side == 1 and ajar) else (0, 0, 0)
        group(parts, loc=(hx, d["y0"] - 0.002, 1.09), rot=rot)
    return o


def knob_round(c, r=0.035):
    def f(x, side):
        return sphere(r, loc=(x, -0.05, 0), m=c, scale=(1, 0.8, 1))
    return f


def knob_bar(c):
    def f(x, side):
        objs = [cyl(0.013, 0.34, loc=(x, -0.075, 0), m=c, bevel=0.005)]
        for z in (-0.15, 0.15):
            objs.append(cyl(0.011, 0.05, loc=(x, -0.05, z), m=c, rot=(PI / 2, 0, 0), bevel=0.003))
        return group(objs)
    return f


def wardrobe_0():
    body = M(wood=("#a6927c", "#8c7865"), rough=0.7, grime=0.55, grime_col="#6c5f50", wood_scale=3)
    door = M(wood=("#ae9a83", "#93806b"), rough=0.7, grime=0.6, grime_col="#6c5f50", wood_scale=3)
    knobs = [mat("#8d8f91", rough=0.5, metal=0.8), mat("#c46a4f", rough=0.5)]
    tape = M("#e9d9a8", rough=0.55, coat=0.2)

    def dfn(xc, side, dw):
        o = [box((dw - 0.12, 0.012, 1.55), loc=(xc, -0.04, 0), m=M("#9a8670", rough=0.7, grime=0.5), bevel=0.01)]
        if side == -1:
            o.append(box((0.26, 0.006, 0.06), loc=(xc + 0.05, -0.05, 0.35), m=tape, bevel=0.002, rot=(0, 0.6, 0)))
            o.append(box((0.26, 0.006, 0.06), loc=(xc + 0.05, -0.051, 0.35), m=tape, bevel=0.002, rot=(0, -0.6, 0)))
        return o

    def kn(x, side):
        return sphere(0.03 if side < 0 else 0.04, loc=(x, -0.05, 0), m=knobs[side > 0], scale=(1, 0.8, 1))
    wardrobe(body, door, kn, door_fn=dfn, ajar=0.22)
    # 문틈으로 삐져나온 회색 양말
    tube([(-1.66, -0.66, 1.0), (-1.62, -0.76, 0.92), (-1.6, -0.8, 0.8), (-1.64, -0.82, 0.74)], 0.03,
         m=cloth("#9c9a96", grime=0.3))


def wardrobe_1():
    body = plastic("#fff4e4", rough=0.35, coat=0.4)
    g = gold()

    def dfn(xc, side, dw):
        o = []
        for (zc, h) in ((0.42, 0.72), (-0.42, 0.72)):
            o.append(loop([(xc - dw / 2 + 0.07, -0.04, zc - h / 2), (xc + dw / 2 - 0.07, -0.04, zc - h / 2),
                           (xc + dw / 2 - 0.07, -0.04, zc + h / 2), (xc - dw / 2 + 0.07, -0.04, zc + h / 2)], 0.008, m=g))
        return o
    wardrobe(body, plastic("#fffaf0", rough=0.3, coat=0.5), knob_bar(g), trim=body, foot="bun", door_fn=dfn)
    # 금색 띠 (윗장식·아래)
    d = WARD
    box((d["x1"] - d["x0"] + 0.07, 0.02, 0.025), loc=(cx(d), d["y0"] - 0.035, 2.03), m=g, bevel=0.008)
    for fx in (d["x0"] + 0.1, d["x1"] - 0.1):
        for fy in (d["y0"] + 0.1, d["y1"] - 0.1):
            sphere(0.065, loc=(fx, fy, 0.06), m=g, scale=(1, 1, 0.9))


def wardrobe_2():
    body = plastic("#a9e3cf", rough=0.35, coat=0.4)
    pink = plastic("#f7a3b8", rough=0.3, coat=0.5)

    def dfn(xc, side, dw):
        o = [box((dw - 0.1, 0.01, 1.62), loc=(xc, -0.04, 0), m=plastic("#c4eedf", rough=0.35), bevel=0.02)]
        o.append(slab(heart_pts(0.24), 0.03, m=pink, loc=(xc, -0.055, 0.5), rot=(PI / 2, 0, 0), bevel=0.012, subsurf=1))
        o.append(slab(heart_pts(0.13), 0.03, m=plastic("#fff1f2"), loc=(xc, -0.055, -0.45), rot=(PI / 2, 0, 0), bevel=0.01, subsurf=1))
        return o

    def kn(x, side):
        return slab(heart_pts(0.08), 0.03, m=pink, loc=(x, -0.06, 0.0), rot=(PI / 2, 0, 0), bevel=0.01, subsurf=1)
    wardrobe(body, plastic("#b8eadb", rough=0.3, coat=0.5), kn, trim=plastic(WHITE, rough=0.35), door_fn=dfn)


def arch_pts(w, h, n=16):
    r = w / 2
    pts = [(r, -h / 2), (r, h / 2 - r)]
    for i in range(1, n):
        a = PI * i / n
        pts.append((r * math.cos(a), h / 2 - r + r * math.sin(a)))
    pts += [(-r, h / 2 - r), (-r, -h / 2)]
    return pts


def wardrobe_3():
    body = plastic("#cbb5ec", rough=0.35, coat=0.4)
    brass = mat("#e0b86a", rough=0.3, metal=1.0)

    def dfn(xc, side, dw):
        return [slab(arch_pts(dw - 0.12, 1.5), 0.025, m=plastic("#e4d6f7", rough=0.3, coat=0.5),
                     loc=(xc, -0.045, -0.02), rot=(PI / 2, 0, 0), bevel=0.012),
                slab(arch_pts(dw - 0.2, 1.38), 0.02, m=M("#f4eefc", rough=0.08, metal=0.6),
                     loc=(xc, -0.06, -0.02), rot=(PI / 2, 0, 0), bevel=0.006)]
    wardrobe(body, plastic("#d6c4f1", rough=0.3, coat=0.5), knob_round(brass, 0.03), trim=plastic("#b59ce0"), door_fn=dfn)
    # 아래 물결 장식
    d = WARD
    for i in range(6):
        x = d["x0"] + 0.07 + i * (d["x1"] - d["x0"] - 0.14) / 5
        sphere(0.05, loc=(x, d["y0"] - 0.012, 0.11), m=plastic("#b59ce0"), scale=(1, 0.35, 0.8))


# ───────────────────────── 책상 + 의자 ─────────────────────────

def desk(top, body, drawer, knob, leg, chair_fn, chip=False):
    d = DESK; x, y = cx(d), cy(d)
    w, dp = d["x1"] - d["x0"], d["y1"] - d["y0"]
    o = [box((w, dp, 0.06), loc=(x, y, d["top"] - 0.03), m=top, bevel=0.02)]
    px0, px1 = 1.95, 2.40
    o.append(box((px1 - px0, dp - 0.06, 0.66), loc=((px0 + px1) / 2, y, 0.36), m=body, bevel=0.025))
    for z in (0.53, 0.25):
        o.append(box((px1 - px0 - 0.06, 0.03, 0.22), loc=((px0 + px1) / 2, d["y0"] + 0.015, z), m=drawer, bevel=0.015))
        o.append(knob(((px0 + px1) / 2, d["y0"] - 0.03, z)))
    for ly in (d["y0"] + 0.07, d["y1"] - 0.07):
        o.append(cyl(0.035, d["top"] - 0.06, loc=(d["x0"] + 0.08, ly, (d["top"] - 0.06) / 2), m=leg, bevel=0.01))
    # 서랍 아래 받침
    o.append(box((px1 - px0, dp - 0.06, 0.04), loc=((px0 + px1) / 2, y, 0.02), m=leg, bevel=0.01))
    chair_fn(1.62, -1.08)
    return o


def chair(cxp, cyp, seat, frame, back_fn=None, legs="round", cushion=None):
    # 의자: 앉는 면 z 0.44, 등받이는 카메라 쪽(−y), 꼭대기 z ≤ 0.80
    sw, sd = 0.44, 0.42
    box((sw, sd, 0.05), loc=(cxp, cyp, 0.42), m=frame, bevel=0.02)
    if cushion:
        puff(sw - 0.04, sd - 0.04, 0.07, m=cushion, loc=(cxp, cyp, 0.465))
    for lx in (-1, 1):
        for ly in (-1, 1):
            p = (cxp + lx * (sw / 2 - 0.05), cyp + ly * (sd / 2 - 0.05))
            if legs == "metal":
                cyl(0.014, 0.40, loc=(p[0], p[1], 0.2), m=frame, bevel=0.004)
            else:
                cyl(0.03, 0.40, loc=(p[0], p[1], 0.2), m=frame, bevel=0.01, r2=0.022)
    by = cyp - sd / 2 + 0.02
    for lx in (-1, 1):
        cyl(0.022, 0.32, loc=(cxp + lx * (sw / 2 - 0.05), by, 0.6), m=frame, bevel=0.006)
    if back_fn:
        back_fn(cxp, by - 0.005, 0.7)


def desk_0():
    top = M("#c3c0b8", rough=0.55, grime=0.5, grime_col="#8d877b")
    body = M("#b4b0a6", rough=0.55, grime=0.5, grime_col="#8d877b")
    metal = mat("#8f9396", rough=0.45, metal=0.7)
    def kn(p):
        return box((0.12, 0.02, 0.025), loc=p, m=metal, bevel=0.008)

    def back(xb, yb, z):
        box((0.42, 0.03, 0.14), loc=(xb, yb, z), m=M("#7f8486", rough=0.5, grime=0.4), bevel=0.02)
    desk(top, body, M("#bab6ad", rough=0.55, grime=0.5), kn, metal,
         lambda a, b: chair(a, b, None, metal, back, legs="metal",
                            cushion=cloth("#8c8e8a", grime=0.3)))
    # 떨어져 나간 귀퉁이 + 테이프
    d = DESK
    box((0.25, 0.006, 0.06), loc=(1.55, d["y0"] - 0.003, d["top"] - 0.03), m=M("#e9d9a8", rough=0.55), bevel=0.002)
    # 다리 밑에 접은 종이
    box((0.1, 0.08, 0.015), loc=(d["x0"] + 0.08, d["y0"] + 0.07, 0.0075), m=M(WHITE, rough=0.8), bevel=0.003)


def desk_1():
    top = wood_m("#e4b878", "#c99256", coat=0.3, scale=3)
    cream = plastic("#fbefd9", rough=0.4, coat=0.3)
    wk = wood_m("#d8a462", "#b9803f")
    def kn(p):
        return sphere(0.035, loc=p, m=wk)

    def back(xb, yb, z):
        box((0.44, 0.04, 0.16), loc=(xb, yb, z), m=wk, bevel=0.03)
    desk(top, cream, cream, kn, wk, lambda a, b: chair(a, b, None, wk, back, cushion=cloth("#f7e3c2")))


def desk_2():
    wh = plastic("#fff5ef", rough=0.3, coat=0.5)
    pink = plastic("#f6b2c4", rough=0.3, coat=0.5)
    g = gold()
    def kn(p):
        return sphere(0.03, loc=p, m=g)

    def back(xb, yb, z):
        slab(heart_pts(0.36), 0.05, m=pink, loc=(xb, yb, z - 0.08), rot=(PI / 2, 0, 0), bevel=0.02, subsurf=1)
    desk(wh, wh, pink, kn, wh, lambda a, b: chair(a, b, None, wh, back, cushion=cloth("#f7b6c8")))


def desk_3():
    sky = plastic("#a6d8f4", rough=0.32, coat=0.5)
    yel = plastic("#ffd862", rough=0.3, coat=0.5)
    def kn(p):
        return cyl(0.035, 0.03, loc=p, m=sky, rot=(PI / 2, 0, 0), bevel=0.01)

    def back(xb, yb, z):
        box((0.44, 0.045, 0.15), loc=(xb, yb, z), m=yel, bevel=0.04)
    desk(sky, sky, yel, kn, yel, lambda a, b: chair(a, b, None, yel, back, cushion=cloth("#8cc8ee")))


# ───────────────────────── 침대 ─────────────────────────

def bed(frame_m, mattress_m, blanket_m, pillow_m, head_fn, wrinkle=0.012, fold_m=None, legs_m=None):
    d = BED; x = cx(d)
    w = d["x1"] - d["x0"]
    o = []
    o.append(box((w, -d["y0"] - 0.14, 0.22), loc=(x, (d["y0"] - 0.06) / 2 - 0.02, 0.24), m=frame_m, bevel=0.04))
    for lx in (d["x0"] + 0.1, d["x1"] - 0.1):
        for ly in (d["y0"] + 0.1, -0.2):
            cyl(0.045, 0.14, loc=(lx, ly, 0.07), m=legs_m or frame_m, bevel=0.012, r2=0.035)
    mz0, mz1 = 0.35, 0.51
    mat_ = box((w - 0.1, -d["y0"] - 0.2, mz1 - mz0), loc=(x, (d["y0"] - 0.08) / 2 - 0.02, (mz0 + mz1) / 2), m=mattress_m, bevel=0.06)
    # 이불: 침대 발치까지 덮고 양옆으로 늘어진다
    bl = box((w + 0.06, 1.38, 0.30), loc=(x, d["y0"] + 0.66, 0.445), m=blanket_m, bevel=0.1)
    soften(bl, 2, displace=wrinkle, dscale=0.3)
    fold = box((w + 0.07, 0.26, 0.06), loc=(x, d["y0"] + 1.38, 0.59), m=fold_m or blanket_m, bevel=0.03)
    soften(fold, 1, displace=wrinkle * 0.6, dscale=0.25)
    for px in (x - 0.42, x + 0.42):
        p = puff(0.72, 0.44, 0.2, m=pillow_m, loc=(px, -0.42, 0.6), rot=(0.25, 0, 0))
    head_fn(x)
    return o


def bed_0():
    metal = M("#8b9a95", rough=0.45, metal=0.6, grime=0.4, grime_col="#6c6a60")
    def head(x):
        d = BED
        for s in (-1, 1):
            cyl(0.03, 1.12, loc=(x + s * 0.88, -0.12, 0.56), m=metal, bevel=0.008)
            sphere(0.045, loc=(x + s * 0.88, -0.12, 1.13), m=metal)
        tube([(x - 0.88, -0.12, 1.05), (x, -0.12, 1.02), (x + 0.88, -0.12, 1.05)], 0.022, m=metal)
        tube([(x - 0.88, -0.12, 0.62), (x + 0.88, -0.12, 0.62)], 0.02, m=metal)
        for i in range(-3, 4):
            off = 0.03 if i == 1 else 0
            tube([(x + i * 0.22, -0.12, 0.62), (x + i * 0.22 + off, -0.12, 0.8), (x + i * 0.22, -0.12, 1.03)], 0.012, m=metal)
    blanket = cloth("#8d989d", grime=0.7, grime_col="#7a6f5c", sheen=0.2)
    bed(M("#8b9a95", rough=0.5, grime=0.4), M("#d6ccb4", rough=0.85, grime=0.6, grime_col="#b39f74"),
        blanket, cloth("#d3c9b0", grime=0.7, sheen=0.2), head, wrinkle=0.05, legs_m=metal, fold_m=cloth("#c9c3b4", grime=0.6))
    # 이불에 덧댄 헝겊
    box((0.3, 0.28, 0.02), loc=(0.55, -1.5, 0.605), m=cloth("#b9a48a", grime=0.3), bevel=0.01, rot=(0, 0, 0.2))


def tex_hearts(u, v):
    a = fill(u, "#ffd3de")
    a = paint(a, m_heart(u, v, 0.25, 0.25, 0.1), "#f47f9f")
    a = paint(a, m_heart(u, v, 0.75, 0.75, 0.1), "#fff1ec")
    a = paint(a, m_circle(u, v, 0.75, 0.25, 0.03) | m_circle(u, v, 0.25, 0.75, 0.03), "#ffb3c6")
    return a


def bed_1():
    pink = plastic("#f59bb6", rough=0.45, coat=0.25)
    def head(x):
        slab(heart_pts(1.55), 0.12, m=cloth("#f7a6be", sheen=0.5), loc=(x, -0.14, 0.55), rot=(PI / 2, 0, 0), bevel=0.05, subsurf=1)
        slab(heart_pts(1.22), 0.05, m=cloth("#ffd0dc", sheen=0.5), loc=(x, -0.215, 0.62), rot=(PI / 2, 0, 0), bevel=0.025, subsurf=1)
        for (bx, bz) in ((-0.3, 1.05), (0.3, 1.05), (0, 0.85), (-0.45, 0.8), (0.45, 0.8)):
            sphere(0.022, loc=(x + bx, -0.24, bz), m=plastic("#f487a6"), scale=(1, 0.5, 1))
    im = img("bhearts", 256, tex_hearts)
    bed(pink, cloth("#fff3f4"), cloth("#ffd3de", im=im, tile=0.45), cloth("#fff6f2"), head,
        fold_m=cloth("#fff6f2"))
    puff(0.34, 0.3, 0.13, m=cloth("#f05f86"), loc=(0.15, -0.66, 0.75), rot=(1.1, 0, 0))
    slab(heart_pts(0.36), 0.12, m=cloth("#f05f86"), loc=(0.15, -0.66, 0.78), rot=(1.25, 0, 0), bevel=0.04, subsurf=1)


def tex_starsnavy(u, v):
    a = fill(u, "#3f5196")
    a = paint(a, m_star(u, v, 0.27, 0.3, 0.12, 0.46, 0.2), "#ffd45e")
    a = paint(a, m_star(u, v, 0.76, 0.74, 0.09, 0.46, -0.3), "#ffe9a6")
    for (x, y) in ((0.7, 0.2), (0.2, 0.8), (0.48, 0.55)):
        a = paint(a, m_circle(u, v, x, y, 0.02), "#cfd8ff")
    return a


def bed_2():
    wd = wood_m("#e8c08a", "#cf9d62", coat=0.3, scale=3)
    def head(x):
        wall_slab(arch_pts(1.86, 1.12, 24), 0.1, wd, x, 0.74, y=-0.1, bevel=0.03)
        wall_slab(arch_pts(1.56, 0.9, 24), 0.04, cloth("#41539b"), x, 0.8, y=-0.2, bevel=0.015)
        slab(star_pts(0.14, 0.48), 0.03, m=plastic("#ffd45e"), loc=(x, -0.255, 1.05), rot=(PI / 2, 0, 0), bevel=0.01, subsurf=1)
    im = img("bstars", 256, tex_starsnavy)
    bed(wd, cloth("#fff3e2"), cloth("#3f5196", im=im, tile=0.5), cloth("#fff1c9"), head, fold_m=cloth("#fff1c9"))
    slab(star_pts(0.22, 0.5), 0.12, m=cloth("#ffd45e"), loc=(-0.2, -0.66, 0.78), rot=(1.25, 0, 0.2), bevel=0.04, subsurf=1)


def tex_quilt(u, v):
    cols = ["#f6b8b0", "#fbe3b5", "#bfe3d3", "#c9d6f2", "#f7d2e2", "#e9dcc4"]
    k = 4
    iu, iv = np.floor(u * k).astype(int), np.floor(v * k).astype(int)
    a = fill(u, cols[0])
    for i in range(k):
        for j in range(k):
            c = cols[(i * 2 + j * 3 + (i * j) % 2) % len(cols)]
            a = paint(a, (iu == i) & (iv == j), c)
    fu, fv = np.mod(u * k, 1), np.mod(v * k, 1)
    # 작은 체크가 든 칸
    sub = ((iu + iv) % 3 == 0) & ((np.mod(fu * 4, 1) < 0.5) ^ (np.mod(fv * 4, 1) < 0.5))
    a = paint(a, sub, "#fff6ea")
    # 바느질 선 (점선)
    st = ((np.abs(fu - 0.06) < 0.012) | (np.abs(fv - 0.06) < 0.012)) & (np.mod((u + v) * 40, 1) < 0.55)
    a = paint(a, st, "#fff8ef")
    seam = (fu < 0.015) | (fv < 0.015)
    return paint(a, seam, "#d8c6ad")


def bed_3():
    wd = wood_m("#c98b55", "#a96b3c", coat=0.3, scale=3)
    def head(x):
        d = BED
        for s in (-1, 1):
            cyl(0.06, 1.2, loc=(x + s * 0.88, -0.14, 0.6), m=wd, bevel=0.02)
            sphere(0.085, loc=(x + s * 0.88, -0.14, 1.24), m=wd)
        box((1.82, 0.08, 0.14), loc=(x, -0.14, 1.08), m=wd, bevel=0.035)
        box((1.82, 0.08, 0.1), loc=(x, -0.14, 0.62), m=wd, bevel=0.03)
        for i in range(-3, 4):
            cyl(0.03, 0.4, loc=(x + i * 0.22, -0.14, 0.85), m=plastic("#fff1dc", rough=0.4), bevel=0.01)
    im = img("bquilt", 512, tex_quilt)
    bed(wd, cloth("#fff3e2"), cloth(WHITE, im=im, tile=0.9), cloth("#fff4e4"), head, fold_m=cloth("#f6b8b0"))
    puff(0.36, 0.32, 0.13, m=cloth("#bfe3d3"), loc=(0.15, -0.66, 0.75), rot=(1.1, 0, 0))


# ───────────────────────── 협탁 + 무드등 ─────────────────────────

def nightstand(body, top=None, drawer=None, knob=None, round_=False):
    d = NIGHT; x, y = cx(d), cy(d)
    w, dp = d["x1"] - d["x0"], d["y1"] - d["y0"]
    if round_:
        cyl(w / 2, 0.05, loc=(x, y, d["top"] - 0.025), m=top or body, bevel=0.02)
        cyl(0.05, d["top"] - 0.1, loc=(x, y, (d["top"] - 0.05) / 2 + 0.02), m=body, bevel=0.01)
        cyl(0.18, 0.04, loc=(x, y, 0.02), m=body, bevel=0.015)
        return
    box((w, dp, d["top"] - 0.06), loc=(x, y, (d["top"] - 0.06) / 2 + 0.06), m=body, bevel=0.03)
    box((w + 0.02, dp + 0.02, 0.04), loc=(x, y, d["top"] - 0.02), m=top or body, bevel=0.015)
    for fx in (d["x0"] + 0.06, d["x1"] - 0.06):
        for fy in (d["y0"] + 0.06, d["y1"] - 0.06):
            cyl(0.025, 0.06, loc=(fx, fy, 0.03), m=top or body, bevel=0.006)
    if drawer:
        box((w - 0.08, 0.025, 0.2), loc=(x, d["y0"] - 0.005, 0.42), m=drawer, bevel=0.015)
        if knob:
            sphere(0.028, loc=(x, d["y0"] - 0.035, 0.42), m=knob)


LAMP_XY = (-1.2, -0.24)


def lamp_0():
    d = NIGHT; x, y = cx(d), cy(d)
    kraft = M("#c9a173", rough=0.8, grime=0.35, grime_col="#9a774c")
    w, dp = d["x1"] - d["x0"], d["y1"] - d["y0"]
    box((w, dp, d["top"]), loc=(x, y, d["top"] / 2), m=kraft, bevel=0.012)
    tape = M("#d9c08e", rough=0.4, coat=0.3)
    box((0.1, dp + 0.012, 0.004), loc=(x, y, d["top"] + 0.001), m=tape, bevel=0.001)
    box((0.1, 0.004, 0.2), loc=(x, d["y0"] - 0.001, d["top"] - 0.1), m=tape, bevel=0.001)
    box((0.2, 0.004, 0.12), loc=(x - 0.05, d["y0"] - 0.002, 0.22), m=M("#fff6ea", rough=0.8), bevel=0.002, rot=(0, 0.1, 0))
    # 찌그러진 회색 스탠드
    lx, ly = LAMP_XY
    metal = M("#9a9a92", rough=0.45, metal=0.5, grime=0.3)
    cyl(0.09, 0.03, loc=(lx, ly, d["top"] + 0.015), m=metal, bevel=0.01)
    tube([(lx, ly, d["top"]), (lx + 0.02, ly, d["top"] + 0.22), (lx + 0.06, ly, d["top"] + 0.4)], 0.012, m=metal)
    sh = lathe([(0.16, 0.0), (0.155, 0.02), (0.09, 0.2), (0.085, 0.21)], M("#c8c1ae", rough=0.8, grime=0.5),
               loc=(lx + 0.07, ly, d["top"] + 0.32))
    sh.rotation_euler = (0.12, -0.3, 0)
    sh.scale = (1, 0.85, 1)
    sphere(0.05, loc=(lx + 0.07, ly, d["top"] + 0.35), m=mat("#f3e7c4", rough=0.3, emit=0.8))


def tex_mushroom(u, v):
    a = fill(u, "#f0646f")
    for (x, y, r) in ((0.2, 0.25, 0.09), (0.7, 0.3, 0.07), (0.45, 0.75, 0.1), (0.9, 0.8, 0.06), (0.05, 0.62, 0.05)):
        a = paint(a, m_circle(u, v, x, y, r), "#fff4e4")
    return a


def lamp_1():
    nightstand(plastic(WHITE, rough=0.35), top=wood_m("#e8c08a", "#cf9d62"), round_=True)
    lx, ly = LAMP_XY; z = NIGHT["top"]
    k = 1.3
    stem = lathe([(0.0, 0), (0.1 * k, 0), (0.105 * k, 0.02 * k), (0.075 * k, 0.05 * k), (0.06 * k, 0.16 * k), (0.07 * k, 0.22 * k), (0.0, 0.22 * k)],
                 M("#fff1dc", rough=0.4, emit=0.6), loc=(lx, ly, z))
    cap = lathe([(0.0, 0.0), (0.2 * k, 0.0), (0.21 * k, 0.025 * k), (0.19 * k, 0.09 * k), (0.14 * k, 0.15 * k), (0.07 * k, 0.185 * k), (0.0, 0.195 * k)],
                M(im=img("mush", 128, tex_mushroom), tile=0.3, rough=0.35, coat=0.4, emit=0.5), loc=(lx, ly, z + 0.2 * k))
    cyl(0.17 * k, 0.01, loc=(lx, ly, z + 0.2 * k), m=mat("#fff1c8", rough=0.4, emit=3.0), bevel=0)


def lamp_2():
    nightstand(plastic("#5c6bb4", rough=0.35), top=plastic("#7a88cc"), drawer=plastic("#6e7dc4"), knob=gold())
    lx, ly = LAMP_XY; z = NIGHT["top"]
    with scaled((lx, ly, z), 1.3):
        _moon(lx, ly, z)


def _moon(lx, ly, z):
    wd = wood_m("#e8c08a", "#cf9d62")
    cyl(0.1, 0.04, loc=(lx, ly, z + 0.02), m=wd, bevel=0.015)
    moon = sphere(0.15, loc=(lx, ly, z + 0.19), m=M("#ffe7a0", rough=0.55, emit=1.6, bump=0.6, bump_scale=9))
    for (az, el, r) in ((35, 30, 0.04), (-40, -25, 0.022), (-75, 40, 0.018), (60, -10, 0.016)):
        a, e = math.radians(az), math.radians(el)
        sphere(r, loc=(lx + 0.145 * math.sin(a) * math.cos(e), ly - 0.145 * math.cos(a) * math.cos(e), z + 0.19 + 0.145 * math.sin(e)),
               m=M("#f3d98a", rough=0.6, emit=1.2), scale=(1, 0.45, 1)).rotation_euler = (PI / 2 - e, 0, a)
    slab(star_pts(0.05, 0.48), 0.02, m=plastic("#ffd45e", emit=0.4), loc=(lx + 0.17, ly - 0.08, z + 0.035),
         rot=(PI / 2 - 0.2, 0, 0.3), bevel=0.006, subsurf=1)


def lamp_3():
    nightstand(plastic("#b3dcf5", rough=0.35), top=plastic(WHITE), drawer=plastic("#d5ecfa"), knob=plastic("#ffd862"))
    lx, ly = LAMP_XY; z = NIGHT["top"]
    with scaled((lx, ly, z), 1.35):
        _cloudlamp(lx, ly, z)


def _cloudlamp(lx, ly, z):
    cyl(0.09, 0.04, loc=(lx, ly, z + 0.02), m=plastic(WHITE), bevel=0.015)
    cyl(0.012, 0.24, loc=(lx, ly + 0.03, z + 0.14), m=plastic(WHITE), bevel=0.004)
    cz = z + 0.32
    metablob([dict(co=(lx - 0.13, ly, cz - 0.01), r=0.09), dict(co=(lx - 0.04, ly, cz + 0.06), r=0.11),
              dict(co=(lx + 0.08, ly, cz + 0.04), r=0.1), dict(co=(lx + 0.16, ly, cz - 0.01), r=0.08),
              dict(co=(lx + 0.01, ly, cz - 0.04), r=0.1, size=(2.2, 0.9, 0.6))],
             m=M("#fff3d6", rough=0.5, emit=1.6, sheen=0.3), res=0.012)
    for (dx, ln) in ((-0.1, 0.06), (0.03, 0.1), (0.12, 0.05)):
        tube([(lx + dx, ly - 0.02, cz - 0.08), (lx + dx, ly - 0.02, cz - 0.08 - ln)], 0.003, m=mat("#e8d8b0", rough=0.6))
        sphere(0.022, loc=(lx + dx, ly - 0.02, cz - 0.1 - ln), m=plastic("#a6d8f4", emit=0.4), scale=(1, 1, 1.3))


# ───────────────────────── 창문 + 커튼 ─────────────────────────

def tex_sky(dull):
    def f(u, v):
        top, bot = (_c("#9fb1bb"), _c("#c9cfcc")) if dull else (_c("#8fd0f5"), _c("#e3f5fc"))
        a = (bot + (top - bot) * v[..., None]).astype(np.float32)
        a = paint(a, m_cloud(u, v, 0.3, 0.35, 0.09), "#d8dcd8" if dull else "#ffffff")
        a = paint(a, m_cloud(u, v, 0.78, 0.7, 0.06), "#d8dcd8" if dull else "#ffffff")
        return a
    return f


def window(frame_m, sky_dull=False, cross=True, sill_m=None):
    d = WIN; x = (d["x0"] + d["x1"]) / 2; z = (d["zb"] + d["zt"]) / 2
    w, h = d["x1"] - d["x0"], d["zt"] - d["zb"]
    sky = box((w, 0.01, h), loc=(x, -0.006, z), bevel=0,
              m=M(im=img("sky%d" % sky_dull, 128, tex_sky(sky_dull)), tile=1.0, offset=(0.5, 0.5, 0.5), rough=0.9,
                  emit=0.9, proj="BOX"))
    sky.scale = (1, 1, 1)
    # 하늘이 창 크기에 맞게 (물체 좌표 → 0~1)
    nt = sky.data.materials[0].node_tree
    mul = [n for n in nt.nodes if n.type == "VECT_MATH" and n.operation == "MULTIPLY"][0]
    mul.inputs[1].default_value = (1 / w, 1, 1 / h)
    fw = 0.07
    for (sx, sz, px, pz) in ((w + 2 * fw, fw, x, d["zt"] + fw / 2), (fw, h, d["x0"] - fw / 2, z), (fw, h, d["x1"] + fw / 2, z)):
        box((sx, 0.08, sz), loc=(px, -0.04, pz), m=frame_m, bevel=0.02)
    if cross:
        box((0.035, 0.04, h), loc=(x, -0.03, z), m=frame_m, bevel=0.01)
        box((w, 0.04, 0.035), loc=(x, -0.03, z + 0.1), m=frame_m, bevel=0.01)
    # 창턱 (물건 자리) z 1.32
    box((w + 0.26, 0.22, 0.07), loc=(x, -0.11, d["zb"] - 0.035), m=sill_m or frame_m, bevel=0.02)
    box((w + 0.1, 0.04, 0.08), loc=(x, -0.02, d["zb"] - 0.1), m=sill_m or frame_m, bevel=0.015)
    return x


def rod(m, z=2.62, finial=None):
    tube([(1.0, -0.17, z), (2.44, -0.17, z)], 0.017, m=m)
    for bx in (1.12, 2.36):
        cyl(0.012, 0.13, loc=(bx, -0.1, z), m=m, rot=(PI / 2, 0, 0), bevel=0.004)
    if finial:
        finial(1.0, z)


def window_0():
    fm = M("#b9b5aa", rough=0.6, grime=0.55, grime_col="#8c8574")
    window(fm, sky_dull=True)
    # 기울어진 봉, 한쪽 커튼만 축 처짐
    m = M("#8b8f8e", rough=0.5, metal=0.5)
    tube([(1.0, -0.17, 2.66), (2.44, -0.17, 2.56)], 0.015, m=m)
    for bx, bz in ((1.12, 2.655), (2.36, 2.565)):
        cyl(0.012, 0.13, loc=(bx, -0.1, bz), m=m, rot=(PI / 2, 0, 0), bevel=0.004)
    c = cloth("#c9b892", grime=0.5, sheen=0.2)
    curtain(1.02, 1.5, 2.64, 1.2, -0.17, c, folds=4, amp=0.03, droop=-0.05)
    o = curtain(2.12, 2.42, 2.57, 1.9, -0.17, c, folds=3, amp=0.03, outer="R")
    # 유리에 붙인 테이프 X
    tape = M("#e9d9a8", rough=0.5, coat=0.2)
    for a in (0.6, -0.6):
        box((0.32, 0.004, 0.05), loc=(2.03, -0.016, 2.18), m=tape, bevel=0.0015, rot=(0, a, 0))


def tex_lace(u, v):
    a = np.zeros(u.shape + (4,), np.float32)
    a[..., :3] = _c("#fff7ec"); a[..., 3] = 0.78
    for (cxp, cyp) in ((0.25, 0.25), (0.75, 0.75)):
        ring = m_circle(u, v, cxp, cyp, 0.17) & ~m_circle(u, v, cxp, cyp, 0.13)
        a[..., 3] = np.where(ring, 1.0, a[..., 3])
        for k in range(8):
            t = 2 * PI * k / 8
            hole = m_circle(u, v, cxp + 0.08 * math.cos(t), cyp + 0.08 * math.sin(t), 0.028)
            a[..., 3] = np.where(hole, 0.25, a[..., 3])
        a[..., 3] = np.where(m_circle(u, v, cxp, cyp, 0.035), 1.0, a[..., 3])
    for (cxp, cyp) in ((0.75, 0.25), (0.25, 0.75)):
        a[..., 3] = np.where(m_circle(u, v, cxp, cyp, 0.05), 1.0, a[..., 3])
    return a


def window_1():
    fm = plastic(WHITE, rough=0.35)
    window(fm)
    rod(gold(), finial=lambda x, z: [sphere(0.035, loc=(x, -0.17, z), m=gold()), sphere(0.035, loc=(2.44, -0.17, z), m=gold())])
    lace = M(im=img("lace", 256, tex_lace), tile=0.3, rough=0.85, sheen=0.5, alpha=True)
    curtain(1.0, 1.62, 2.6, 1.22, -0.17, lace, folds=6, amp=0.03, tie=(1.65, 0.5))
    curtain(1.98, 2.44, 2.6, 1.22, -0.17, lace, folds=5, amp=0.03, tie=(1.65, 0.55), outer="R")
    # 물결 주름 장식 (발랑스)
    val = curtain(1.0, 2.44, 2.68, 2.46, -0.2, cloth("#fff4e6", sheen=0.5), folds=12, amp=0.02, droop=-0.0)
    for i in range(12):
        sphere(0.06, loc=(1.06 + i * 0.12, -0.21, 2.46), m=cloth("#fff4e6", sheen=0.5), scale=(1, 0.3, 0.55))
    for (tx, s) in ((1.12, 1), (2.32, -1)):
        torus(0.05, 0.016, loc=(tx, -0.2, 1.65), m=cloth("#f6c1cf"), rot=(PI / 2, 0, 0))


def tex_curtain_stars(u, v):
    a = fill(u, "#34427e")
    a = paint(a, m_star(u, v, 0.25, 0.3, 0.12, 0.46, 0.1), "#ffd45e")
    a = paint(a, m_star(u, v, 0.75, 0.78, 0.08, 0.46, -0.4), "#ffe7a0")
    a = paint(a, m_circle(u, v, 0.72, 0.22, 0.025) | m_circle(u, v, 0.2, 0.8, 0.02), "#dbe2ff")
    return a


def window_2():
    fm = plastic("#f6efe4", rough=0.35)
    window(fm)
    g = gold()
    rod(g, finial=lambda x, z: [slab(star_pts(0.06, 0.5), 0.03, m=g, loc=(x - 0.02, -0.17, z), rot=(PI / 2, 0, 0), bevel=0.008),
                                slab(star_pts(0.06, 0.5), 0.03, m=g, loc=(2.46, -0.17, z), rot=(PI / 2, 0, 0), bevel=0.008)])
    c = cloth("#34427e", im=img("cstars", 256, tex_curtain_stars), tile=0.28, sheen=0.5)
    curtain(1.0, 1.62, 2.6, 1.2, -0.17, c, folds=5, amp=0.035, tie=(1.7, 0.42))
    curtain(1.98, 2.44, 2.6, 1.2, -0.17, c, folds=4, amp=0.035, tie=(1.7, 0.45), outer="R")
    for tx in (1.12, 2.33):
        torus(0.05, 0.014, loc=(tx, -0.2, 1.7), m=g, rot=(PI / 2, 0, 0))
    # 별 매달린 줄
    for (sx, ln) in ((1.6, 0.3), (1.8, 0.45), (2.0, 0.25)):
        tube([(sx, -0.12, 2.45), (sx, -0.12, 2.45 - ln)], 0.003, m=mat("#e8d8b0", rough=0.6))
        slab(star_pts(0.05, 0.5), 0.02, m=plastic("#ffd45e", emit=0.3), loc=(sx, -0.12, 2.45 - ln - 0.04), rot=(PI / 2, 0, 0.2), bevel=0.006, subsurf=1)


def window_3():
    fm = plastic(WHITE, rough=0.35)
    window(fm)
    rod(plastic("#f6efe4", rough=0.4))
    mint = cloth("#9fdcc8", sheen=0.5)
    curtain(1.0, 1.58, 2.6, 1.2, -0.17, mint, folds=5, amp=0.035, tie=(1.62, 0.45))
    curtain(2.02, 2.44, 2.6, 1.2, -0.17, mint, folds=4, amp=0.035, tie=(1.62, 0.5), outer="R")
    for tx in (1.12, 2.33):
        torus(0.05, 0.016, loc=(tx, -0.2, 1.62), m=cloth("#fff4e4"), rot=(PI / 2, 0, 0))
    bunting(1.08, 2.4, 2.5, -0.22, 0.12, ["#f6a6b8", "#ffd862", "#a6d8f4", "#fff4e4", "#c9b5ec"], n=8)


# ───────────────────────── 액자 ─────────────────────────

def frame_0():
    x, z = FRAME_C
    wd = M(wood=("#a6927c", "#8c7865"), rough=0.7, grime=0.5, wood_scale=3)
    o = [box((0.8, 0.05, 0.6), loc=(0, -0.025, 0), m=wd, bevel=0.015),
         box((0.66, 0.02, 0.46), loc=(0, -0.05, 0), m=M("#cfc8b6", rough=0.8, grime=0.6, grime_col="#a39778"), bevel=0.004),
         slab([(-0.18, -0.12), (0.05, 0.12), (0.2, -0.1)], 0.008, m=M("#b9b09b", rough=0.8), loc=(0, -0.062, -0.02), rot=(PI / 2, 0, 0), bevel=0.002)]
    group(o, loc=(x - 0.1, 0, z), rot=(0, 0.12, 0))
    # 귀퉁이 찢어진 포스터 + 테이프
    wall_slab([(-0.2, -0.28), (0.2, -0.28), (0.2, 0.2), (0.05, 0.28), (-0.2, 0.28)], 0.004, M("#d8cfbd", rough=0.85, grime=0.5), x + 0.62, z + 0.02, bevel=0.001)
    box((0.12, 0.006, 0.04), loc=(x + 0.45, -0.006, z + 0.28), m=M("#e9d9a8", rough=0.5), bevel=0.002, rot=(0, 0.6, 0))


def crescent_pts(R=0.22, off=(0.09, 0.05), r=0.19, n=160):
    """C1(원점, R) − C2(off, r) 초승달 외곽선 (반시계)."""
    ox, oy = off
    base = math.atan2(oy, ox) + PI
    outer = []
    for i in range(n + 1):
        t = base - PI + 2 * PI * i / n
        p = (R * math.cos(t), R * math.sin(t))
        if (p[0] - ox) ** 2 + (p[1] - oy) ** 2 > r * r:
            outer.append(p)
    inner = []
    base2 = math.atan2(-oy, -ox)
    for i in range(n + 1):
        t = base2 - PI + 2 * PI * i / n
        p = (ox + r * math.cos(t), oy + r * math.sin(t))
        if p[0] ** 2 + p[1] ** 2 < R * R:
            inner.append(p)
    return outer + inner[::-1]


def frame_1():
    x, z = FRAME_C
    wall_slab(rrect(1.08, 0.84, 0.1), 0.06, plastic("#fff1dc", rough=0.35), x, z, bevel=0.02)
    wall_slab(rrect(0.94, 0.7, 0.06), 0.02, gold(), x, z, y=-0.04, bevel=0.006)
    wall_slab(rrect(0.88, 0.64, 0.05), 0.01, M("#34427e", rough=0.7, bump=0.15, bump_scale=30), x, z, y=-0.055, bevel=0.003)
    wall_slab(crescent_pts(0.22, (0.1, 0.06), 0.19), 0.05, plastic("#ffe08a", rough=0.35), x - 0.16, z, y=-0.06, bevel=0.012)
    for (sx, sz, s) in ((0.18, 0.12, 0.09), (0.3, -0.16, 0.06), (0.05, -0.2, 0.04), (0.34, 0.2, 0.035), (-0.32, 0.22, 0.03)):
        wall_slab(star_pts(s, 0.48), 0.035, plastic("#ffd45e", rough=0.35), x + sx, z + sz, y=-0.06, bevel=0.008)


def polaroid(x, z, a, photo_fn):
    o = [box((0.26, 0.015, 0.31), loc=(0, -0.008, 0), m=plastic("#fffaf2", rough=0.5), bevel=0.006)]
    o += photo_fn()
    o.append(box((0.025, 0.03, 0.07), loc=(0, -0.02, 0.15), m=wood_m("#e8c08a", "#cf9d62"), bevel=0.006))
    return group(o, loc=(x, -0.012, z), rot=(0, a, 0))


def frame_2():
    x, z = FRAME_C
    # 꼬마전구 줄
    pts = [(x - 0.8 + 1.6 * t, -0.02, z + 0.3 - 0.16 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 11)]
    tube(pts, 0.006, m=mat("#d9c7a8", rough=0.7))
    for t in np.linspace(0.05, 0.95, 8):
        p = (x - 0.8 + 1.6 * t, -0.03, z + 0.3 - 0.16 * 4 * t * (1 - t) - 0.035)
        sphere(0.022, loc=p, m=mat("#ffe7a0", rough=0.3, emit=2.0), scale=(1, 1, 1.25))
    for (cxp, cz) in ((x - 0.8, z + 0.3), (x + 0.8, z + 0.3)):
        sphere(0.025, loc=(cxp, -0.02, cz), m=gold())

    def ph(sky, ground, extra):
        def f():
            o = [box((0.22, 0.008, 0.2), loc=(0, -0.016, 0.03), m=M(sky, rough=0.4, coat=0.5), bevel=0.003),
                 box((0.22, 0.009, 0.07), loc=(0, -0.017, -0.035), m=M(ground, rough=0.4, coat=0.5), bevel=0.003)]
            return o + extra()
        return f
    sun = lambda: [cyl(0.035, 0.01, loc=(0.05, -0.022, 0.08), m=M("#ffd45e", rough=0.4), rot=(PI / 2, 0, 0), bevel=0.003)]
    hrt = lambda: [slab(heart_pts(0.09), 0.01, m=M("#f05f86", rough=0.4), loc=(0, -0.023, 0.04), rot=(PI / 2, 0, 0), bevel=0.003)]
    tree = lambda: [cyl(0.045, 0.01, loc=(-0.02, -0.022, 0.04), m=M("#6fbf8f", rough=0.4), rot=(PI / 2, 0, 0), bevel=0.003)]
    starf = lambda: [slab(star_pts(0.045, 0.48), 0.01, m=M("#ffd45e", rough=0.4), loc=(0.02, -0.023, 0.06), rot=(PI / 2, 0, 0), bevel=0.003)]
    for i, (t, fn, a) in enumerate(((0.14, ph("#9fd8f5", "#a8dba0", sun), 0.08), (0.38, ph("#ffd3de", "#fff1ec", hrt), -0.06),
                                     (0.62, ph("#e9f7ff", "#9fdcc8", tree), 0.05), (0.86, ph("#3f5196", "#5c6bb4", starf), -0.08))):
        px = x - 0.8 + 1.6 * t; pz = z + 0.3 - 0.16 * 4 * t * (1 - t) - 0.19
        polaroid(px, pz, a, fn)


def frame_3():
    x, z = FRAME_C
    cols = ["#f58f8f", "#ffbf73", "#ffe17a", "#9fdcb0", "#96c6f0", "#c3a6ea"]
    zb = z - 0.32
    for i, c in enumerate(cols):
        R = 0.55 - i * 0.075
        pts = [(x + R * math.cos(a), -0.05, zb + R * math.sin(a)) for a in np.linspace(0, PI, 25)]
        tube(pts, 0.036, m=cloth(c, sheen=0.4))
    for sx in (-1, 1):
        cxp = x + sx * 0.36
        metablob([dict(co=(cxp - 0.09, -0.08, zb - 0.01), r=0.09), dict(co=(cxp + 0.02, -0.08, zb + 0.04), r=0.11),
                  dict(co=(cxp + 0.12, -0.08, zb - 0.01), r=0.085), dict(co=(cxp, -0.08, zb - 0.04), r=0.09, size=(1.7, 1, 0.6))],
                 m=cloth("#fffaf2", sheen=0.5), res=0.012)
    # 매다는 끈
    tube([(x - 0.55, -0.03, zb + 0.02), (x, -0.02, zb + 0.78), (x + 0.55, -0.03, zb + 0.02)], 0.005, m=mat("#d9c7a8", rough=0.7))
    sphere(0.025, loc=(x, -0.02, zb + 0.66), m=gold())


# ───────────────────────── 러그 ─────────────────────────

def rug_1():
    x, y = RUG_C
    m = cloth("#fbefd9", sheen=0.6)
    o = cyl(1.0, 0.03, loc=(x, y, 0.015), m=m, bevel=0.012, verts=96); o.scale = (1.0, 0.85, 1)
    t = torus(0.97, 0.035, loc=(x, y, 0.03), m=cloth("#f2d9b8", sheen=0.6)); t.scale = (1.0, 0.85 * 0.97 / 0.97, 0.7)
    r2 = torus(0.62, 0.018, loc=(x, y, 0.03), m=cloth("#f6b8b0", sheen=0.5)); r2.scale = (1, 0.85, 0.5)
    r3 = torus(0.3, 0.015, loc=(x, y, 0.03), m=cloth("#f2d9b8", sheen=0.5)); r3.scale = (1, 0.85, 0.5)
    for k in range(24):
        a = 2 * PI * k / 24
        sphere(0.045, loc=(x + 1.03 * math.cos(a), y + 0.85 * 1.03 * math.sin(a), 0.02), m=cloth("#f2d9b8", sheen=0.6), scale=(1, 1, 0.4))


def cloud_pts(sx, sy, n=96):
    circles = [(-0.55, -0.05, 0.42), (-0.1, 0.2, 0.5), (0.45, 0.12, 0.45), (0.8, -0.1, 0.32), (0.15, -0.22, 0.45), (-0.85, -0.2, 0.28)]
    pts = []
    for i in range(n):
        a = 2 * PI * i / n
        dx, dy = math.cos(a), math.sin(a)
        best = 0
        for (cx_, cy_, r) in circles:
            b = dx * cx_ + dy * cy_
            c = cx_ * cx_ + cy_ * cy_ - r * r
            disc = b * b - c
            if disc >= 0:
                best = max(best, b + math.sqrt(disc))
        pts.append((best * dx * sx, best * dy * sy))
    return pts


def rug_2():
    x, y = RUG_C
    slab(cloud_pts(1.05, 1.05), 0.03, m=cloth("#fbfcff", sheen=0.6), loc=(x, y, 0.015), bevel=0.012)
    slab(cloud_pts(0.9, 0.9), 0.01, m=cloth("#cfe8f8", sheen=0.6), loc=(x, y, 0.033), bevel=0.004)
    slab(cloud_pts(0.78, 0.78), 0.012, m=cloth("#fbfcff", sheen=0.6), loc=(x, y, 0.037), bevel=0.004)


def rug_3():
    x, y = RUG_C
    slab(star_pts(1.12, 0.55), 0.03, m=cloth("#ffd862", sheen=0.6), loc=(x, y + 0.05, 0.015), rot=(0, 0, 0), bevel=0.012)
    slab(star_pts(0.9, 0.55), 0.01, m=cloth("#ffe9a6", sheen=0.6), loc=(x, y + 0.05, 0.033), bevel=0.004)
    slab(star_pts(0.75, 0.55), 0.012, m=cloth("#ffd862", sheen=0.6), loc=(x, y + 0.05, 0.037), bevel=0.004)


# ───────────────────────── 화분 ─────────────────────────

def pot(m, r=0.22, h=0.36, rim_m=None):
    x, y = PLANT_C
    lathe([(0.0, 0), (r * 0.75, 0), (r * 0.8, 0.02), (r, h - 0.06), (r + 0.03, h - 0.05), (r + 0.035, h), (r - 0.01, h),
           (r - 0.03, h - 0.05), (0.0, h - 0.05)], m, loc=(x, y, 0))
    cyl(r - 0.03, 0.02, loc=(x, y, h - 0.06), m=M("#6b4a32", rough=0.95, bump=0.4, bump_scale=40), bevel=0)
    return x, y, h - 0.05


def leaf(length, width, m, loc, yaw, pitch, roll=0.0, notch=0):
    pts = []
    n = 40
    for i in range(n):
        t = 2 * PI * i / n
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        px, py = hx / 32 * width, -(hy + 5) / 32 * length
        pts.append([px, py])
    if notch:
        out = []
        for i, (px, py) in enumerate(pts):
            out.append((px, py))
            if i % 4 == 2 and abs(px) > width * 0.2:
                out.append((px * 0.45, py + 0.02 * length))
        pts = out
    o = slab(pts, 0.012, m=m, bevel=0.004)
    o.location = loc; o.rotation_euler = (pitch, roll, yaw)
    return o


def plant_0():
    with scaled((PLANT_C[0], PLANT_C[1], 0), 1.25):
        x, y, top = pot(M("#b5a796", rough=0.7, grime=0.5, grime_col="#86776a"))
        # 이 빠진 화분 테
        sphere(0.05, loc=(x + 0.2, y - 0.1, 0.33), m=mat("#6b5a48", rough=0.9), scale=(1, 0.6, 0.7))
        brown, olive = M("#a68a5b", rough=0.8), M("#8f9a5a", rough=0.75)
        for (a, ln, m) in ((0.3, 0.45, olive), (2.2, 0.4, brown), (4.0, 0.5, olive), (5.3, 0.35, brown)):
            dx, dy = math.cos(a), math.sin(a)
            pts = [(x, y, top), (x + dx * 0.08, y + dy * 0.08, top + 0.3), (x + dx * 0.25, y + dy * 0.25, top + 0.32),
                   (x + dx * 0.33, y + dy * 0.33, top + 0.12)]
            tube(pts, 0.012, m=m)
            leaf(0.16, 0.12, m, (x + dx * 0.33, y + dy * 0.33, top + 0.12), a - PI / 2, -1.3)
        # 떨어진 잎
        leaf(0.14, 0.11, brown, (x + 0.35, y - 0.25, 0.01), 0.8, 0)


def plant_1():
    with scaled((PLANT_C[0], PLANT_C[1], 0), 1.3):
        x, y, top = pot(plastic("#fbefd9", rough=0.35), r=0.24)
        torus(0.25, 0.02, loc=(x, y, 0.18), m=plastic("#d9a07a"))
        g1, g2 = M("#1f7a4c", rough=0.45, coat=0.3), M("#2c8f57", rough=0.45, coat=0.3)
        specs = ((0.0, 0.55, 0.9, 0.38), (1.5, 0.45, 0.55, 0.32), (2.6, 0.5, 0.7, 0.36), (3.9, 0.52, 0.6, 0.34),
                 (5.1, 0.48, 0.8, 0.33), (0.8, 0.6, 1.15, 0.3))
        for i, (a, ln, ht, sz) in enumerate(specs):
            dx, dy = math.cos(a), math.sin(a)
            end = (x + dx * ln * 0.6, y + dy * ln * 0.6, top + ht)
            tube([(x, y, top), (x + dx * 0.05, y + dy * 0.05, top + ht * 0.6), end], 0.012, m=g1)
            leaf(sz * 1.35, sz * 1.15, g1 if i % 2 else g2, end, a - PI / 2, -0.25 - 0.1 * (i % 3), roll=0.25 * (1 if i % 2 else -1), notch=1)


def plant_2():
    with scaled((PLANT_C[0], PLANT_C[1], 0), 1.3):
        x, y, top = pot(M("#d9825a", rough=0.6, coat=0.2), r=0.22)
        torus(0.235, 0.018, loc=(x, y, 0.08), m=plastic("#fff4e4"))
        gm = M("#6fbf7f", rough=0.45, coat=0.35)
        lathe_mod([(0.0, top), (0.15, top), (0.17, top + 0.2), (0.16, top + 0.45), (0.11, top + 0.6), (0.0, top + 0.64)],
                  lambda a, z: 1 + 0.08 * math.cos(8 * a), m=gm, loc=(x, y, 0))
        for (s, h, L) in ((1, 0.28, 0.14), (-1, 0.36, 0.12)):
            tube([(x + s * 0.12, y, top + h), (x + s * 0.24, y, top + h), (x + s * 0.26, y, top + h + 0.18)], 0.055, m=gm)
        # 분홍 꽃
        for k in range(5):
            a = 2 * PI * k / 5
            sphere(0.035, loc=(x + 0.04 * math.cos(a), y + 0.04 * math.sin(a), top + 0.66), m=plastic("#f487a6"), scale=(1, 1, 0.6))
        sphere(0.025, loc=(x, y, top + 0.68), m=plastic("#ffd862"))
        # 가시 점
        for k in range(16):
            a = 2 * PI * k / 8 + (0.2 if k >= 8 else 0)
            z = top + (0.2 if k < 8 else 0.4)
            sphere(0.008, loc=(x + 0.175 * math.cos(a), y + 0.175 * math.sin(a), z), m=mat(WHITE, rough=0.5))


def plant_3():
    with scaled((PLANT_C[0], PLANT_C[1], 0), 1.45):
        x, y, top = pot(plastic("#a6d8f4", rough=0.35), r=0.22)
        torus(0.235, 0.018, loc=(x, y, 0.22), m=plastic("#ffd862"))
        st = M("#5fae6e", rough=0.5, coat=0.2)
        cols = ["#f5718f", "#ffd862", "#f7a8c0", "#f58f6f", "#c9a6ea"]
        heads = ((-0.08, 0.04, 0.55), (0.1, -0.02, 0.62), (0.0, -0.1, 0.48), (0.14, 0.1, 0.5), (-0.13, -0.08, 0.42))
        for i, (dx, dy, h) in enumerate(heads):
            tip = (x + dx * 1.6, y + dy * 1.6, top + h)
            tube([(x + dx * 0.4, y + dy * 0.4, top), (x + dx, y + dy, top + h * 0.5), tip], 0.012, m=st)
            lathe_mod([(0.0, 0), (0.05, 0.01), (0.075, 0.05), (0.075, 0.11), (0.06, 0.15), (0.0, 0.1)],
                      lambda a, z: 1 + (0.12 * math.cos(3 * a) if z > 0.1 else 0), m=M(cols[i], rough=0.4, coat=0.4, sheen=0.3),
                      loc=(tip[0], tip[1], tip[2] - 0.02))
        for a in (0.6, 2.4, 4.3):
            lf = slab([(0.0, 0), (0.06, 0.12), (0.04, 0.3), (0.0, 0.38), (-0.04, 0.3), (-0.06, 0.12)], 0.012, m=st, bevel=0.004)
            lf.location = (x + 0.06 * math.cos(a), y + 0.06 * math.sin(a), top)
            lf.rotation_euler = (0.35, 0, a + PI / 2)


    # ───────────────────────── 장면 ─────────────────────────

def catchers():
    """그림자 받이: 이음매 없는 평평한 벽·바닥 (나무판 틈·걸레받이가 다른 칸 그림에 줄로 찍히지 않게)."""
    m = mat("#f4ede4", rough=0.8)
    box((5.0, 6.0, 0.02), loc=(0, -3.0, -0.01), m=m, bevel=0)
    box((5.0, 0.02, 5.0), loc=(0, 0.01, 2.5), m=m, bevel=0)
    for sx in (-1, 1):
        box((0.02, 6.0, 5.0), loc=(sx * 2.51, -3.0, 2.5), m=m, bevel=0)


def build():
    roomkit.setup()
    sc = bpy.context.scene
    sc.cycles.samples = int(os.environ.get("SAMPLES", "40"))
    sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
    g = globals()
    with slot("catch", 0):
        catchers()
    for sid in SLOTS:
        for st in range(4):
            fn = g.get(f"{sid}_{st}")
            if fn is None:
                continue
            with slot(sid, st):
                fn()


def surfaces():
    d = WARD
    S = []
    S.append(roomkit.surface_line([(d["x0"] + 0.3, -0.5, d["top"]), (d["x1"] - 0.12, -0.5, d["top"]),
                                   (d["x0"] + 0.3, -0.3, d["top"]), (d["x1"] - 0.12, -0.3, d["top"])], 0.5, 0.85, "옷장 위"))
    S.append(roomkit.surface_line([(1.44, -0.12, WIN["zb"]), (2.16, -0.12, WIN["zb"])], 0.5, 0.85, "창턱"))
    S.append(roomkit.surface_line([(1.42, -0.48, DESK["top"]), (2.32, -0.48, DESK["top"]),
                                   (1.42, -0.26, DESK["top"]), (2.32, -0.26, DESK["top"])], 1.1, 0.9, "책상 위"))
    S.append(roomkit.surface_line([(-1.36, -0.42, NIGHT["top"]), (-0.98, -0.42, NIGHT["top"])], 0.4, 0.85, "협탁 위"))
    S.append(roomkit.surface_line([(-0.48, -1.05, 0.62), (0.78, -1.05, 0.62), (-0.48, -1.9, 0.6), (0.78, -1.9, 0.6)], 2.3, 1.0, "침대 이불 위"))
    S.append(roomkit.surface_line([(-2.2, -0.95, 0), (-1.15, -0.95, 0), (-2.05, -2.1, 0), (-1.1, -2.1, 0)], 1.4, 1.0, "옷장·협탁 앞 바닥"))
    S.append(roomkit.surface_line([(1.4, -1.65, 0), (2.0, -1.65, 0), (1.4, -3.0, 0), (1.75, -3.0, 0)], 1.8, 1.05, "책상 앞 오른쪽 바닥"))
    S.append(roomkit.surface_line([(-0.85, -2.5, 0), (1.15, -2.5, 0), (-0.8, -3.85, 0), (1.1, -3.85, 0)], 3.0, 1.05, "침대 앞 바닥 (러그)"))
    return S


def slot_border(sid, pad=(0.08, 0.15, 0.08, 0.10)):
    """칸 sid(스타일 0~3 전부)가 화면에서 차지하는 사각형 + 그림자 여백 (왼, 오른, 위, 아래 / 화면 비율).
    그 밖은 굽지 않는다 (투명) → 빠르고, 그림자 받이의 먼 곳 잡티도 안 생긴다."""
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; bpy.context.view_layer.update()
    xs, ys = [], []
    for st in range(4):
        col = bpy.data.collections.get(f"{sid}_{st}")
        if not col:
            continue
        for o in col.objects:
            if o.type != "MESH":
                continue
            for c in o.bound_box:
                v = world_to_camera_view(sc, sc.camera, o.matrix_world @ Vector(c))
                xs.append(v.x); ys.append(v.y)
    if not xs:
        return None
    cl = lambda v: max(0.0, min(1.0, v))
    return (cl(min(xs) - pad[0]), cl(max(xs) + pad[1]), cl(min(ys) - pad[3]), cl(max(ys) + pad[2]))


def clean_alpha(path, border=None, t=0.025, band=5):
    """그림자 받이의 아주 옅은 잡티(알파 < t)와 굽는 사각형 가장자리 줄을 지운다."""
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)            # 0번 줄 = 아래
    a[..., 3] = np.clip((a[..., 3] - t) / (1 - t), 0, 1)
    if border:
        x0, x1, y0, y1 = border
        px0, px1, py0, py1 = int(x0 * w), int(round(x1 * w)), int(y0 * h), int(round(y1 * h))
        if x0 > 0: a[:, max(0, px0 - 1):px0 + band, 3] = 0
        if x1 < 1: a[:, px1 - band:px1 + 1, 3] = 0
        if y0 > 0: a[max(0, py0 - 1):py0 + band, :, 3] = 0
        if y1 < 1: a[py1 - band:py1 + 1, :, 3] = 0
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)


def feather_alpha(path, border, ramp=80):
    """굽는 사각형 가장자리로 갈수록 알파를 0으로 부드럽게 줄인다 (넓고 옅은 그림자가 칼같이 잘린 줄이 안 보이게).
    그림 끝에 닿은 변은 건드리지 않는다."""
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    x0, x1, y0, y1 = border
    X = np.arange(w, dtype=np.float32); Y = np.arange(h, dtype=np.float32)
    fx = np.ones(w, np.float32); fy = np.ones(h, np.float32)
    if x0 > 0: fx = np.minimum(fx, np.clip((X - x0 * w) / ramp, 0, 1))
    if x1 < 1: fx = np.minimum(fx, np.clip((x1 * w - X) / ramp, 0, 1))
    if y0 > 0: fy = np.minimum(fy, np.clip((Y - y0 * h) / ramp, 0, 1))
    if y1 < 1: fy = np.minimum(fy, np.clip((y1 * h - Y) / ramp, 0, 1))
    f = fy[:, None] * fx[None, :]
    f = f * f * (3 - 2 * f)
    a[..., 3] *= f
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)


def render_slots(only=None):
    """roomkit.render_room을 칸마다 부르되, 벽·바닥이 아닌 칸은 그 칸 둘레만 굽는다 (그림 크기는 그대로)."""
    sc = bpy.context.scene
    for sid in SLOTS:
        if only and sid not in only:
            continue
        b = None if sid in ("wall", "floor") else slot_border(sid)
        sc.render.use_border = b is not None
        sc.render.use_crop_to_border = False
        if b:
            sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b
        roomkit.render_room(ROOM, SLOTS, only={sid}, catchers=("catch_0",))
        if sid not in ("wall", "floor"):
            for st in range(4):
                p = os.path.join(roomkit.OUT, f"room_{ROOM}_{sid}_{st}.png")
                if os.path.exists(p):
                    clean_alpha(p, b)
                    feather_alpha(p, b)
    sc.render.use_border = False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--styles", default="0,1,2,3")
    args = ap.parse_args()
    build()
    only = set(filter(None, args.only.split(",")))
    styles = [int(s) for s in args.styles.split(",")]
    if not args.preview:
        render_slots(only or None)
    if args.preview or not only:
        if not args.preview and os.environ.get("PREVIEW_SAMPLES"):
            bpy.context.scene.cycles.samples = int(os.environ["PREVIEW_SAMPLES"])
        for st in styles:
            roomkit.render_preview(ROOM, LAYERS, st, os.path.join(roomkit.OUT, f"preview_{ROOM}_{st}.png"))
            print("ok preview", st, flush=True)
    print("\n        layers: [" + ", ".join(f'"{l}"' for l in LAYERS) + "],")
    print("        surfaces: [")
    for s in surfaces():
        print("            " + s)
    print("        ]")


if __name__ == "__main__":
    main()
