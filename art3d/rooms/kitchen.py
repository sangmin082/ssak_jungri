"""할머니 주방 (요리하는 할머니 순자) — 3D 미니어처 디오라마.

실행 (Blender 파이썬):
  python rooms/kitchen.py              # 칸 10개 × 스타일 4 굽기 + 미리보기 4장 + Surface 줄
  python rooms/kitchen.py --preview    # 미리보기만 (빠른 확인)
  python rooms/kitchen.py --only counter,rug
  환경변수 SAMPLES(기본 48), 인자 --pct 40 (해상도 %), --styles 0,2 (미리보기 스타일)

배치 (뒷벽 y=0, 바닥 z=0, x −2.5~2.5)
  뒷벽 왼쪽 위 찬장 · 가운데 개수대 위 창 · 오른쪽 열린 선반 · 맨 오른쪽 냉장고
  뒷벽을 따라 조리대(왼쪽 화구, 가운데 개수대) · 가운데 앞 식탁+의자 2개 · 아래 러그 · 위 펜던트 등
물건 놓는 면 (스타일과 상관없이 같은 높이·위치)
  조리대 z 0.90 · 창턱 z 1.32 · 선반 z 1.42 / 2.02 · 냉장고 위 z 1.95 · 식탁 z 0.75 · 바닥
"""
import os, sys, math, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import numpy as np
import bpy, bmesh
from mathutils import Vector
from kit import mat, pattern, box, cyl, sphere, torus, lathe, lathe_mod, tube, slab, group
import roomkit as rk
from roomkit import slot

ROOM = "kitchen"
LAYERS = ["wall", "floor", "rug", "window", "cabinet", "counter", "fridge", "shelf", "table", "lamp"]
PI = math.pi

# 고정 치수 (물건 놓는 면)
CT_Z = 0.90          # 조리대 윗면
SILL_Z = 1.32        # 창턱 윗면
SH_Z = (1.42, 2.02)  # 선반 두 판 윗면
FR_Z = 1.95          # 냉장고 위
TB_Z = 0.75          # 식탁 윗면
TB = (-0.76, 0.76, -1.95, -2.85)   # 식탁 x0,x1,y0,y1
TB_C = (0.0, -2.40)
WIN_X = (-0.92, 0.42)  # 창 바깥틀
TILE_TOP = 2.62

# =====================================================================
# 텍스처 (numpy로 그려 이미지로) — 이음매 없이 반복되게
# =====================================================================
NPX = 512


def C(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def uvgrid(n=NPX):
    v, u = np.mgrid[0:n, 0:n] / n
    return u, v


def pnoise(cells, seed, n=NPX, octaves=3):
    """주기적인 값 노이즈 (0~1)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        g = rng.random((c, c))
        t = np.arange(n) * c / n
        i0 = np.floor(t).astype(int) % c; f = t - np.floor(t); f = f * f * (3 - 2 * f); i1 = (i0 + 1) % c
        a = g[np.ix_(i0, i0)]; b = g[np.ix_(i0, i1)]; cc = g[np.ix_(i1, i0)]; d = g[np.ix_(i1, i1)]
        fx = f[None, :]; fy = f[:, None]
        out += amp * (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + cc * (1 - fx) * fy + d * fx * fy)
        tot += amp; amp *= 0.5
    return out / tot


def lerp(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) else t
    return a * (1 - t) + b * t


def deepen_arr(rgb, sat=1.22, val=0.92):
    """방 조명이 밝아 파스텔이 하얗게 날아가므로 채도를 올리고 살짝 어둡게."""
    lum = (rgb * np.array([0.3, 0.59, 0.11])).sum(-1, keepdims=True)
    return np.clip((lum + (rgb - lum) * sat) * val, 0, 1)


def D(h):
    """hex → 진하게 한 hex."""
    c = deepen_arr(C(h)[None, :])[0]
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


def mkimg(name, rgb, alpha=None, noncolor=False, deep=True):
    if deep and not noncolor:
        rgb = deepen_arr(rgb)
    n_h, n_w = rgb.shape[:2]
    img = bpy.data.images.new(name, n_w, n_h, alpha=True)
    a = np.ones((n_h, n_w)) if alpha is None else alpha
    px = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    if noncolor:
        img.colorspace_settings.name = "Non-Color"
    img.pack()
    return img


def tiles(cols, rows, tile_colors, grout_col, grout=0.006, edge=0.018, offset=0.0, motif=None, n=NPX):
    """타일 그림. tile_colors: (rows, cols, 3). motif(tu, tv, col, row) -> [(mask, rgb)]."""
    u, v = uvgrid(n)
    rr = v * rows; row = np.floor(rr).astype(int); tv = rr - row
    uu = u * cols + offset * (row % 2); col = np.floor(uu).astype(int); tu = uu - col; col %= cols
    d = np.minimum(np.minimum(tu, 1 - tu) / cols, np.minimum(tv, 1 - tv) / rows)
    h = np.clip((d - grout) / edge, 0, 1) ** 0.5
    rgb = tile_colors[row % rows, col]
    if motif:
        for mask, mc in motif(tu, tv, col, row):
            rgb = lerp(rgb, mc, mask)
    rgb = rgb * (0.93 + 0.07 * h)[..., None]
    inside = (d > grout)[..., None]
    rgb = np.where(inside, rgb, grout_col)
    return rgb, h


def tile_cols(rows, cols, fn, seed=3):
    rng = np.random.default_rng(seed)
    out = np.zeros((rows, cols, 3))
    for r in range(rows):
        for c in range(cols):
            out[r, c] = fn(r, c, rng)
    return out


def flower_mask(tu, tv, R=0.30, petals=5, cx=0.5, cy=0.5, rot=0.0, soft=0.02):
    x, y = tu - cx, tv - cy
    r = np.hypot(x, y); th = np.arctan2(y, x) + rot
    edge = R * (0.55 + 0.45 * np.abs(np.cos(petals / 2 * th)))
    pet = np.clip((edge - r) / soft, 0, 1)
    cen = np.clip((R * 0.28 - r) / soft, 0, 1)
    return pet, cen


def wood_img(base, dark, n=NPX, seed=5, planks=0, grain=26.0, light=None):
    """나뭇결 (결은 u 방향). planks>0 이면 v 방향으로 판자 나눔."""
    u, v = uvgrid(n)
    nz = pnoise(4, seed, n, 4)
    nz2 = pnoise(16, seed + 1, n, 2)
    g = np.sin((v * grain + nz * 1.1 + nz2 * 0.25) * 2 * PI) * 0.5 + 0.5
    g = g ** 3
    rgb = lerp(C(base), C(dark), 0.45 * g + 0.25 * (nz2 - 0.5))
    if light is not None:
        rgb = lerp(rgb, C(light), 0.25 * (1 - g) * nz)
    h = 1 - 0.3 * g
    if planks:
        pv = v * planks; pi_ = np.floor(pv).astype(int); pt = pv - pi_
        rng = np.random.default_rng(seed)
        tone = rng.uniform(-0.06, 0.06, planks)
        rgb = rgb * (1 + tone[pi_ % planks])[..., None]
        seam = np.minimum(pt, 1 - pt) / planks
        sh = np.clip(seam / 0.004, 0, 1)
        rgb = rgb * (0.65 + 0.35 * sh)[..., None]
        h = h * sh
    return rgb, h


def floor_planks(base, dark, n=1024, cols=6, seed=8):
    """마루 판자: 판자는 v 방향(깊이)으로 길고, u 방향으로 cols개."""
    u, v = uvgrid(n)
    rng = np.random.default_rng(seed)
    cu = u * cols; ci = np.floor(cu).astype(int); tu = cu - ci; ci %= cols
    nz = pnoise(6, seed, n, 4); nz2 = pnoise(24, seed + 2, n, 2)
    # 판자 이음매 (열마다 다른 자리)
    offs = rng.random(cols); lens = rng.choice([1.0, 0.5, 0.5], cols)
    pos = (v + offs[ci]) / lens[ci]
    seg = np.floor(pos).astype(int); tv = pos - seg
    tone = rng.uniform(-0.08, 0.08, (cols, 8))[ci, seg % 8]
    g = np.sin((u * cols * 9 + nz * 1.0 + nz2 * 0.3 + seg * 0.37) * 2 * PI) * 0.5 + 0.5
    g = g ** 4
    rgb = lerp(C(base), C(dark), 0.4 * g + 0.3 * (nz2 - 0.5)) * (1 + tone)[..., None]
    du = np.minimum(tu, 1 - tu) / cols; dv = np.minimum(tv, 1 - tv) * lens[ci]
    sh = np.clip(np.minimum(du / 0.004, dv / 0.003), 0, 1)
    rgb = rgb * (0.6 + 0.4 * sh)[..., None]
    return rgb, sh * (1 - 0.15 * g)


def gingham(colr, base="#fff6ea", n=256, bands=8):
    u, v = uvgrid(n)
    bx = (np.floor(u * bands) % 2); by = (np.floor(v * bands) % 2)
    t = (bx + by) / 2
    rgb = lerp(C(base), C(colr), t * 0.92)
    th = (np.sin(u * n * PI * 0.5) * np.sin(v * n * PI * 0.5)) * 0.04
    return rgb * (1 + th)[..., None]


def lace(base="#fffaf0", n=256):
    """레이스: 구멍(alpha) 무늬."""
    u, v = uvgrid(n)
    k = 4
    tu = u * k % 1; tv = v * k % 1
    r = np.hypot(tu - 0.5, tv - 0.5)
    hole = (r < 0.17)
    ring = (np.abs(r - 0.32) < 0.035)
    th = np.arctan2(tv - 0.5, tu - 0.5)
    dots = (np.abs(r - 0.32) < 0.07) & (np.cos(th * 8) > 0.6) & ~ring
    rc = np.hypot((tu + 0.5) % 1 - 0.5, (tv + 0.5) % 1 - 0.5)
    hole2 = rc < 0.08
    a = np.ones_like(u)
    a[hole | dots | hole2] = 0.0
    rgb = np.ones((n, n, 3)) * C(base)
    rgb = rgb * (1 - 0.06 * ring)[..., None]
    return rgb, a


def floral(base, petal, center, leaf, n=512, k=4, seed=11, R=0.17):
    u, v = uvgrid(n)
    rgb = np.ones((n, n, 3)) * C(base)
    rng = np.random.default_rng(seed)
    for (ox, oy) in ((0, 0), (0.5, 0.5)):
        tu = (u * k + ox) % 1; tv = (v * k + oy) % 1
        jx, jy = rng.uniform(0.42, 0.58, 2)
        # 잎
        lx, ly = tu - jx - 0.16, tv - jy + 0.1
        lf = ((lx * 1.0) ** 2 / 0.012 + (ly * 2.2) ** 2 / 0.012) < 1
        rgb = np.where(lf[..., None], C(leaf), rgb)
        pet, cen = flower_mask(tu, tv, R=R, cx=jx, cy=jy, rot=rng.uniform(0, 3))
        rgb = lerp(rgb, C(petal), pet)
        rgb = lerp(rgb, C(center), cen)
    return rgb


def marble(n=1024, seed=21):
    u, v = uvgrid(n)
    nz = pnoise(3, seed, n, 5); nz2 = pnoise(5, seed + 3, n, 5)
    s = np.abs(np.sin(((u + v) * 2 + nz * 3.2) * PI))
    s2 = np.abs(np.sin(((u - v * 2) * 1 + nz2 * 4.0) * PI))
    vein = (1 - s) ** 18 * 0.8 + (1 - s2) ** 30 * 0.5
    rgb = lerp(C("#fbf7f1"), C("#efe9e2"), pnoise(8, seed + 5, n, 3))
    rgb = lerp(rgb, C("#a7a7ad"), np.clip(vein, 0, 1))
    return rgb


def weave(base, dark, n=512, k=8):
    """라탄 바구니 짜임."""
    u, v = uvgrid(n)
    cu = u * k; cv = v * k
    iu = np.floor(cu); iv = np.floor(cv)
    horiz = ((iu + iv) % 2) == 0
    fu = cu - iu; fv = cv - iv
    prof = np.where(horiz, np.sin(fv * PI), np.sin(fu * PI))
    strand = np.where(horiz, np.sin(fv * 3 * PI) ** 2, np.sin(fu * 3 * PI) ** 2)
    t = 0.55 * (1 - prof) + 0.2 * (1 - strand)
    return lerp(C(base), C(dark), np.clip(t, 0, 1)), prof * (0.7 + 0.3 * strand)


def sky_img(n=512):
    u, v = uvgrid(n)
    rgb = lerp(C("#eaf6ff"), C("#8fcdf3"), np.clip(v * 1.1 - 0.05, 0, 1))
    cl = np.zeros_like(u)
    for cx, cy, r in ((0.25, 0.72, 0.09), (0.34, 0.75, 0.12), (0.44, 0.72, 0.08), (0.72, 0.85, 0.07),
                      (0.80, 0.87, 0.09), (0.88, 0.84, 0.06)):
        cl = np.maximum(cl, np.clip((r - np.hypot((u - cx) * 0.8, v - cy)) / 0.02, 0, 1))
    rgb = lerp(rgb, C("#ffffff"), cl * 0.9)
    # 멀리 나무·덤불
    hill = 0.20 + 0.05 * np.sin(u * 11) + 0.03 * np.sin(u * 23 + 1)
    tree = np.clip((0.09 - np.hypot((u - 0.78) * 1.0, v - 0.36)) / 0.01, 0, 1)
    bush = np.clip((hill - v) / 0.01, 0, 1)
    rgb = lerp(rgb, C("#b5e3a8"), np.maximum(tree * 0.95, 0))
    rgb = lerp(rgb, C("#8fcf8a"), bush)
    rgb = lerp(rgb, C("#77bb77"), bush * np.clip((hill - 0.06 - v) / 0.04, 0, 1) * 0.5)
    return rgb


# =====================================================================
# 재질
# =====================================================================

def _dirt(nt, color_socket_or_val, dirt):
    """dirt=(색, 양 0~1, 크기): 노이즈 얼룩을 섞는다."""
    N = nt.nodes; L = nt.links
    dcol, amt, sc = dirt
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = sc
    nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 1 - amt
    mr.inputs["From Max"].default_value = 1 - amt + 0.22
    mr.inputs["To Max"].default_value = 0.42
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    L.new(mr.outputs["Result"], mix.inputs[0])
    if isinstance(color_socket_or_val, tuple):
        mix.inputs[6].default_value = color_socket_or_val
    else:
        L.new(color_socket_or_val, mix.inputs[6])
    mix.inputs[7].default_value = rk_hex(dcol)
    return mix.outputs[2]


def rk_hex(h):
    from kit import hexcol
    return hexcol(h)


_mc = {}


def M(color, rough=0.45, coat=0.0, sheen=0.0, metal=0.0, dirt=None, bumpn=0.0, bscale=40.0, trans=0.0, emit=0.0):
    """단색 재질 + 선택: 얼룩(dirt), 잔결(bumpn)."""
    color = D(color)
    if not dirt and not bumpn:
        return mat(color, rough=rough, metal=metal, coat=coat, sheen=sheen, trans=trans, emit=emit)
    key = (color, rough, coat, sheen, metal, dirt, bumpn, bscale)
    if key in _mc:
        return _mc[key]
    m = bpy.data.materials.new("dm"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Metallic"].default_value = metal
    if dirt:
        L.new(_dirt(nt, rk_hex(color), dirt), b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = rk_hex(color)
    if bumpn:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bscale
        nz.inputs["Detail"].default_value = 4
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bumpn
        bp.inputs["Distance"].default_value = 0.02
        L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    _mc[key] = m
    return m


def IM(img, size, rough=0.45, coat=0.0, sheen=0.0, height=None, bump=0.3, alpha=None, metal=0.0,
       dirt=None, uv=False, emit=0.0, rot=0.0):
    """이미지 재질. size: 이미지 한 장이 덮는 길이 (m). 물체 좌표 상자 투영 (uv=True면 UV)."""
    m = bpy.data.materials.new("im"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Metallic"].default_value = metal
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    s = 1.0 / size
    mp.inputs["Scale"].default_value = (s, s, s)
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    L.new(tc.outputs["UV" if uv else "Object"], mp.inputs["Vector"])

    def tex(im):
        t = N.new("ShaderNodeTexImage"); t.image = im
        if not uv:
            t.projection = "BOX"; t.projection_blend = 0.12
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    t = tex(img)
    col = t.outputs["Color"]
    if dirt:
        col = _dirt(nt, col, dirt)
    L.new(col, b.inputs["Base Color"])
    if emit:
        L.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if height is not None:
        th = tex(height)
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.01
        L.new(th.outputs["Color"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    if alpha:
        L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m


# =====================================================================
# 도형 도우미
# =====================================================================

def bx(x0, x1, y0, y1, z0, z1, m, bevel=0.015, rot=(0, 0, 0)):
    return box((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
               m, bevel=bevel, rot=rot)


def mesh(verts, faces, m, name="mesh", uvs=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    if uvs:
        lay = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                lay.data[li].uv = uvs[me.loops[li].vertex_index]
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m:
        o.data.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def quad(p0, p1, p2, p3, m, uv=False):
    return mesh([p0, p1, p2, p3], [(0, 1, 2, 3)], m, "quad",
                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)] if uv else None)


def solidify(o, t, offset=0.0):
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = t; s.offset = offset
    return o


def subsurf(o, lv=1):
    s = o.modifiers.new("sub", "SUBSURF"); s.levels = lv; s.render_levels = lv
    return o


def cut(o, cutter):
    """o에서 cutter를 빼고 cutter는 지운다."""
    bm_ = o.modifiers.get("bevel")
    bev = None
    if bm_:
        bev = (bm_.width, bm_.segments); o.modifiers.remove(bm_)
    md = o.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter
    md.solver = "EXACT"
    bpy.context.view_layer.objects.active = o
    for s_ in bpy.context.selected_objects:
        s_.select_set(False)
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(cutter, do_unlink=True)
    if bev:
        b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments = bev; b.limit_method = "ANGLE"
    return o


def heart_pts(r, n=48):
    pts = []
    for i in range(n):
        t = 2 * PI * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 17 * r, (y + 2) / 17 * r))
    return pts


def star_pts(r, k=5, inner=0.5, n=None):
    pts = []
    for i in range(2 * k):
        a = PI / 2 + PI * i / k
        rr = r if i % 2 == 0 else r * inner
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def flower_pts(r, petals=6, depth=0.25, n=96, sx=1.0, sy=1.0):
    pts = []
    for i in range(n):
        a = 2 * PI * i / n
        rr = r * (1 - depth + depth * abs(math.cos(petals / 2 * a)))
        pts.append((rr * math.cos(a) * sx, rr * math.sin(a) * sy))
    return pts


def wall_slab(pts, depth, m, x, z, y=-0.004, rot=0.0, bevel=0.006):
    """벽(y=0)에 붙이는 납작한 판. pts는 (가로, 세로)."""
    return slab(pts, depth, m, loc=(x, y - depth / 2, z), rot=(PI / 2, rot, 0), bevel=bevel)


def front_slab(pts, depth, m, loc, rot_y=0.0, bevel=0.006):
    """앞(−y)을 보는 판 (가구 앞면 장식)."""
    return slab(pts, depth, m, loc=loc, rot=(PI / 2, rot_y, 0), bevel=bevel)


def cloth(x0, x1, ztop, zbot, y, m, waves=6, amp=0.03, scallop=0.0, nscal=8, thick=0.008, nx=120, nz=14,
          flare=1.6, tilt=0.0, gather=True):
    """주름 잡힌 천 (커튼·식탁보 자락). y는 천의 기준 깊이."""
    vs = []; fs = []; uvs = []
    for j in range(nz + 1):
        t = j / nz
        for i in range(nx + 1):
            s = i / nx
            x = x0 + (x1 - x0) * s
            a = amp * ((1 - t) * flare + t * (0.6 if gather else 1.0))
            yy = y - a * (0.5 + 0.5 * math.sin(2 * PI * waves * s))
            z = zbot + (ztop - zbot) * t
            if j == 0 and scallop:
                z -= scallop * (1 - abs(math.sin(PI * nscal * s)))
            z += tilt * (s - 0.5) * (1 - t)
            vs.append((x, yy, z)); uvs.append((s * (x1 - x0), z))
    w = nx + 1
    for j in range(nz):
        for i in range(nx):
            fs.append((j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i))
    o = mesh(vs, fs, m, "cloth", smooth=True)
    solidify(o, thick)
    return o


def skirt(x0, x1, y0, y1, ztop, drop, m, waves_per_m=9, amp=0.025, scallop=0.0, thick=0.008, n_per_m=90):
    """식탁보 자락: 사각형 둘레를 따라 늘어진 주름 띠."""
    # 둘레 점 (앞(y1) → 오른쪽 → 뒤 → 왼쪽)
    corners = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    path = []
    per = 0.0
    for k in range(4):
        a = corners[k]; b = corners[(k + 1) % 4]
        L_ = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(4, int(L_ * n_per_m))
        for i in range(steps):
            t = i / steps
            path.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, per + L_ * t))
        per += L_
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    vs = []; fs = []; nz = 8
    for j in range(nz + 1):
        t = j / nz   # 0 = 위, 1 = 아래
        for (px, py, s) in path:
            dx, dy = px - cx, py - cy
            # 바깥 방향 (사각형이라 가장 가까운 변의 법선)
            ex = (abs(dx) / ((x1 - x0) / 2)); ey = (abs(dy) / ((y0 - y1) / 2))
            nxv, nyv = (math.copysign(1, dx), 0) if ex > ey else (0, math.copysign(1, dy))
            if abs(ex - ey) < 0.02:
                nxv, nyv = math.copysign(0.7, dx), math.copysign(0.7, dy)
            off = 0.006 + t * t * 0.03 + amp * t * (0.5 + 0.5 * math.sin(2 * PI * waves_per_m * s))
            z = ztop - drop * t
            if j == nz and scallop:
                z -= scallop * abs(math.sin(PI * s / 0.12))
            vs.append((px + nxv * off, py + nyv * off, z))
    w = len(path)
    for j in range(nz):
        for i in range(w):
            i2 = (i + 1) % w
            fs.append((j * w + i, j * w + i2, (j + 1) * w + i2, (j + 1) * w + i))
    o = mesh(vs, fs, m, "skirt", smooth=True)
    solidify(o, thick)
    subsurf(o, 1)
    return o


def ering(a, b, r, z, m, cx=0.0, cy=0.0, n=160, k=12, zs=0.55):
    """타원 고리 (땋은 러그 한 줄)."""
    vs = []; fs = []
    for i in range(n):
        t = 2 * PI * i / n
        px, py = cx + a * math.cos(t), cy + b * math.sin(t)
        nx_, ny_ = b * math.cos(t), a * math.sin(t)
        ln = math.hypot(nx_, ny_); nx_ /= ln; ny_ /= ln
        for j in range(k):
            p = 2 * PI * j / k
            vs.append((px + nx_ * r * math.cos(p), py + ny_ * r * math.cos(p), z + r * zs * math.sin(p)))
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(k):
            j2 = (j + 1) % k
            fs.append((i * k + j, i2 * k + j, i2 * k + j2, i * k + j2))
    return mesh(vs, fs, m, "ring", smooth=True)


def tape(x, z, w, h, rot=0.0, y=-0.003, col="#d9cfb2"):
    """벽에 붙은 테이프 (스타일 0)."""
    return wall_slab([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.004,
                     M(col, rough=0.55, coat=0.2), x, z, y=y, rot=rot, bevel=0.0015)


def front_tape(x, y, z, w, h, rot=0.0, col="#d9cfb2"):
    return front_slab([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.004,
                      M(col, rough=0.55, coat=0.2), (x, y - 0.002, z), rot_y=rot, bevel=0.0015)


CHROME = None


def glint():
    """유리창 반사 줄무늬: 반투명 흰색."""
    m = bpy.data.materials.new("glint"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1, 1, 1, 1); b.inputs["Alpha"].default_value = 0.35
    b.inputs["Roughness"].default_value = 0.2
    return m


def chrome():
    return mat("#dfe3e8", rough=0.18, metal=1.0)


def brass():
    return mat("#d9b06a", rough=0.25, metal=1.0)


def rusty():
    return M("#a8a49c", rough=0.5, metal=0.6, dirt=("#9a6a44", 0.45, 18))


# =====================================================================
# 벽 (타일 벽) — 뒷벽 + 옆벽, 화면 위·양옆을 다 덮는다
# =====================================================================

def wall_geom(tile_m, paint_m, rail_m, base_m, crown_m):
    ZT, ZE, YE = TILE_TOP, 6.5, -7.0
    X = 2.5
    # 뒷벽
    quad((-X, 0, 0), (X, 0, 0), (X, 0, ZT), (-X, 0, ZT), tile_m)
    quad((-X, 0, ZT), (X, 0, ZT), (X, 0, ZE), (-X, 0, ZE), paint_m)
    # 옆벽 (안쪽을 본다)
    quad((-X, YE, 0), (-X, 0, 0), (-X, 0, ZT), (-X, YE, ZT), tile_m)
    quad((-X, YE, ZT), (-X, 0, ZT), (-X, 0, ZE), (-X, YE, ZE), paint_m)
    quad((X, 0, 0), (X, YE, 0), (X, YE, ZT), (X, 0, ZT), tile_m)
    quad((X, 0, ZT), (X, YE, ZT), (X, YE, ZE), (X, 0, ZE), paint_m)
    # 띠 (몰딩), 걸레받이, 천장 몰딩
    for (z0, z1, d, m) in ((ZT - 0.02, ZT + 0.05, 0.035, rail_m), (0, 0.11, 0.03, base_m), (3.02, 3.16, 0.06, crown_m)):
        bx(-X, X, 0, -d, z0, z1, m, bevel=0.01)
        bx(-X, -X + d, 0, YE, z0, z1, m, bevel=0.01)
        bx(X - d, X, 0, YE, z0, z1, m, bevel=0.01)


def build_wall():
    # 0: 낡은 회색빛 정사각 타일, 누런 줄눈, 얼룩·금·테이프
    tc = tile_cols(3, 3, lambda r, c, g: C("#c4bcab") * g.uniform(0.94, 1.03), seed=2)
    def crack(tu, tv, col, row):
        mk = ((col == 1) & (row == 2)) * np.clip(1 - np.abs(tv - 0.5 - 0.25 * np.sin(tu * 9)) / 0.012, 0, 1)
        return [(mk * 0.8, C("#8f8576"))]
    rgb, h = tiles(3, 3, tc, C("#a99b80"), grout=0.008, motif=crack)
    rgb = rgb * (0.9 + 0.12 * pnoise(5, 9))[..., None]
    t0 = IM(mkimg("t0", rgb), 0.6, rough=0.45, coat=0.15, height=mkimg("t0h", np.dstack([h] * 3), noncolor=True),
            bump=0.35, dirt=("#9b8463", 0.42, 2.2))
    with slot("wall", 0):
        wall_geom(t0, M("#bdb4a3", rough=0.8, dirt=("#9a8b72", 0.45, 1.6), bumpn=0.15, bscale=12),
                  M("#b2a58e", rough=0.6, dirt=("#7a6a52", 0.5, 6)), M("#a69a85", rough=0.6, dirt=("#6e604c", 0.5, 6)),
                  M("#c4bcac", rough=0.7))
        # 테이프·얼룩 자국 (드러나는 곳에)
        tape(-0.98, 1.12, 0.16, 0.05, rot=0.4)
        tape(-0.98, 1.12, 0.16, 0.05, rot=-0.4)
        tape(1.95, 2.25, 0.18, 0.05, rot=0.15)
        tape(-1.7, 2.82, 0.2, 0.05, rot=-0.2)
        # 기름 얼룩 (조리대 위 백스플래시)
        for (x, z, rx, rz) in ((-1.95, 1.15, 0.22, 0.12), (-1.55, 1.3, 0.12, 0.08), (0.95, 1.05, 0.18, 0.08)):
            sphere(1.0, loc=(x, 0.0, z), m=M("#a8916c", rough=0.4, coat=0.3), scale=(rx, 0.006, rz))

    # 1: 크림 서브웨이 타일 + 복숭아빛 벽
    tc = tile_cols(4, 2, lambda r, c, g: C("#fdf3df") * g.uniform(0.975, 1.02), seed=4)
    rgb, h = tiles(2, 4, tc, C("#eadfcd"), grout=0.005, edge=0.02, offset=0.5)
    t1 = IM(mkimg("t1", rgb), 0.6, rough=0.18, coat=0.7, height=mkimg("t1h", np.dstack([h] * 3), noncolor=True), bump=0.45)
    with slot("wall", 1):
        wall_geom(t1, M("#f4c2a4", rough=0.85, bumpn=0.08, bscale=14), M("#c98f5c", rough=0.45, coat=0.3),
                  M("#c98f5c", rough=0.45, coat=0.3), M("#fff3e6", rough=0.5, coat=0.2))

    # 2: 하늘 꽃타일 (하늘 바탕 흰 꽃 / 흰 바탕 하늘 꽃 번갈아)
    def fc(r, c, g):
        return C("#93c9ef") if (r + c) % 2 == 0 else C("#fdf8ee")
    tc = tile_cols(3, 3, lambda r, c, g: fc(r, c, g) * g.uniform(0.98, 1.02), seed=6)
    def fl(tu, tv, col, row):
        alt = ((col + row) % 2 == 0)[..., None]
        pet, cen = flower_mask(tu, tv, R=0.3, petals=4, rot=PI / 4)
        pc = np.where(alt, C("#fdf8ee"), C("#86bfe8"))
        corner = np.clip((0.16 - np.minimum.reduce([np.hypot(tu - a, tv - b) for a in (0, 1) for b in (0, 1)])) / 0.02, 0, 1)
        return [(pet, pc), (cen, np.ones_like(pc) * C("#ffd56b")), (corner * 0.9, np.ones_like(pc) * C("#f7b4c4"))]
    rgb, h = tiles(3, 3, tc, C("#f2ede4"), grout=0.006, edge=0.02, motif=fl)
    t2 = IM(mkimg("t2", rgb), 0.6, rough=0.2, coat=0.7, height=mkimg("t2h", np.dstack([h] * 3), noncolor=True), bump=0.45)
    with slot("wall", 2):
        wall_geom(t2, M("#e3f1fb", rough=0.85, bumpn=0.08, bscale=14), M("#ffffff", rough=0.4, coat=0.4),
                  M("#9fcdee", rough=0.45, coat=0.3), M("#fffaf2", rough=0.5, coat=0.2))

    # 3: 레몬 체크 타일 + 크림 바탕에 작은 레몬 점무늬 벽
    tc = tile_cols(4, 4, lambda r, c, g: (C("#ffd95c") if (r + c) % 2 == 0 else C("#fff7e2")) * g.uniform(0.98, 1.02), seed=8)
    rgb, h = tiles(4, 4, tc, C("#f4ead2"), grout=0.005, edge=0.018)
    t3 = IM(mkimg("t3", rgb), 0.6, rough=0.2, coat=0.7, height=mkimg("t3h", np.dstack([h] * 3), noncolor=True), bump=0.45)
    rgbp = floral("#fffbe9", "#ffe58a", "#ffd04d", "#b9dca0", k=3, R=0.07, seed=4)
    with slot("wall", 3):
        wall_geom(t3, IM(mkimg("p3", rgbp), 0.9, rough=0.85), M("#8ccf9a", rough=0.45, coat=0.3),
                  M("#f6cf4a", rough=0.45, coat=0.3), M("#fffaf0", rough=0.5, coat=0.2))


# =====================================================================
# 바닥
# =====================================================================

def floor_geom(m, extra=None):
    quad((-2.5, -7.0, 0), (2.5, -7.0, 0), (2.5, 0, 0), (-2.5, 0, 0), m)


def build_floor():
    # 0: 빛바랜 리놀륨 체크, 긁힘·얼룩, 들뜬 타일
    tc = tile_cols(4, 4, lambda r, c, g: (C("#bab1a0") if (r + c) % 2 == 0 else C("#958d7e")) * g.uniform(0.95, 1.03), seed=12)
    rgb, h = tiles(4, 4, tc, C("#8d8576"), grout=0.002, edge=0.006)
    sc_ = pnoise(10, 31, octaves=4)
    rgb = rgb * (0.88 + 0.16 * sc_)[..., None]
    m0 = IM(mkimg("f0", rgb), 1.2, rough=0.55, coat=0.1, height=mkimg("f0h", np.dstack([h] * 3), noncolor=True),
            bump=0.2, dirt=("#857256", 0.45, 1.3))
    with slot("floor", 0):
        floor_geom(m0)
        # 들뜬 타일 한 장 (왼쪽 앞)
        o = bx(-1.95, -1.65, -3.2, -3.5, 0.0, 0.012, m0, bevel=0.003, rot=(0.0, 0.05, 0.0))
        o.location.z += 0.006
        # 구석의 테이프
        slab([(-0.1, -0.025), (0.1, -0.025), (0.1, 0.025), (-0.1, 0.025)], 0.003, M("#d9cfb2", rough=0.55),
             loc=(1.6, -3.6, 0.002), rot=(0, 0, 0.5), bevel=0.001)

    # 1: 원목 마루
    rgb, h = floor_planks("#cf9055", "#8f5530", seed=8, cols=8)
    rgb = rgb.transpose(1, 0, 2).copy(); h = h.T.copy()
    with slot("floor", 1):
        floor_geom(IM(mkimg("f1", rgb), 2.4, rough=0.38, coat=0.35, height=mkimg("f1h", np.dstack([h] * 3), noncolor=True), bump=0.35))

    # 2: 테라코타 타일
    tc = tile_cols(4, 4, lambda r, c, g: C("#d98258") * g.uniform(0.88, 1.08) + np.array([0, g.uniform(-0.03, 0.03), 0]), seed=14)
    rgb, h = tiles(4, 4, tc, C("#efe2cc"), grout=0.006, edge=0.02)
    rgb = rgb * (0.92 + 0.12 * pnoise(12, 41, octaves=3))[..., None]
    with slot("floor", 2):
        floor_geom(IM(mkimg("f2", rgb), 1.3, rough=0.6, coat=0.15, height=mkimg("f2h", np.dstack([h] * 3), noncolor=True), bump=0.45))

    # 3: 하늘 다이아 (45° 돌린 체크)
    u, v = uvgrid(NPX)
    k = 3
    s = (u + v) * k; t = (u - v) * k
    fs_, ft_ = s % 1, t % 1
    chk = ((np.floor(s) + np.floor(t)) % 2 == 0)
    d = np.minimum(np.minimum(fs_, 1 - fs_), np.minimum(ft_, 1 - ft_))
    hh = np.clip((d - 0.02) / 0.05, 0, 1) ** 0.5
    rgb = np.where(chk[..., None], C("#9fd0f1"), C("#fff5e3"))
    # 작은 별 장식 (크림 칸 가운데)
    cc = np.hypot(fs_ - 0.5, ft_ - 0.5)
    dot = (~chk) & (cc < 0.09)
    rgb = np.where(dot[..., None], C("#ffd77a"), rgb)
    rgb = rgb * (0.93 + 0.07 * hh)[..., None]
    rgb = np.where((d > 0.02)[..., None], rgb, C("#f7f2ea"))
    with slot("floor", 3):
        floor_geom(IM(mkimg("f3", rgb), 1.3, rough=0.25, coat=0.6, height=mkimg("f3h", np.dstack([hh] * 3), noncolor=True), bump=0.4))


# =====================================================================
# 러그 (식탁 아래)
# =====================================================================

def build_rug():
    cx, cy = TB_C
    with slot("rug", 0):
        pass   # 없음 → roomkit이 빈 그림을 굽는다
    # 1: 무지개 땋은 타원 러그
    with slot("rug", 1):
        cols = ["#f2837d", "#ffb36e", "#ffd95a", "#94d482", "#7fc0ea", "#a993e3", "#f394bf", "#fff0d8"]
        r = 0.052
        a0, b0 = 0.55, 0.12
        n = 9
        for i in range(n):
            ering(a0 + i * 2 * r * 0.98, b0 + i * 2 * r * 0.98, r, r * 0.55, M(cols[i % len(cols)], rough=0.85, sheen=0.5,
                  bumpn=0.4, bscale=90), cx=cx, cy=cy - 0.05)
        sphere(1.0, loc=(cx, cy - 0.05, 0.02), m=M("#fff3e0", rough=0.85, sheen=0.5, bumpn=0.4, bscale=90),
               scale=(a0, b0, 0.022))
    # 2: 줄무늬 러그 (술 달린 직사각형)
    with slot("rug", 2):
        n = 512
        u, v = uvgrid(n)
        bands = [("#fff4e2", 3), ("#7fbfa8", 2), ("#fff4e2", 1), ("#f39a86", 2), ("#fff4e2", 1), ("#f6c65b", 2)]
        tot = sum(b for _, b in bands)
        edges = np.cumsum([0] + [b / tot for _, b in bands])
        rgb = np.zeros((n, n, 3))
        for (c_, _), e0, e1 in zip(bands, edges, edges[1:]):
            sel = (u >= e0) & (u < e1)
            rgb[sel] = C(c_)
        rgb = rgb * (0.93 + 0.07 * np.abs(np.sin(v * n * PI / 3)) * np.abs(np.sin(u * n * PI / 3)))[..., None]
        m = IM(mkimg("rug2", rgb), 0.75, rough=0.85, sheen=0.5)
        x0, x1, y0, y1 = cx - 1.45, cx + 1.45, cy + 0.78, cy - 0.86
        bx(x0, x1, y0, y1, 0.0, 0.028, m, bevel=0.01)
        for xe in (x0, x1):
            for k_ in range(22):
                y = y1 + 0.04 + k_ * (y0 - y1 - 0.08) / 21
                d = -1 if xe == x0 else 1
                cyl(0.009, 0.1, loc=(xe + d * 0.05, y, 0.012), m=M("#fff4e2", rough=0.9, sheen=0.4), rot=(0, PI / 2, 0), bevel=0)
    # 3: 꽃잎 러그
    with slot("rug", 3):
        slab(flower_pts(1.0, petals=8, depth=0.22, sx=1.55, sy=0.92), 0.03,
             M("#f7b3c2", rough=0.85, sheen=0.5, bumpn=0.35, bscale=80), loc=(cx, cy - 0.05, 0.015), bevel=0.012)
        slab(flower_pts(0.66, petals=8, depth=0.22, sx=1.55, sy=0.92), 0.02,
             M("#fff1e6", rough=0.85, sheen=0.5, bumpn=0.35, bscale=80), loc=(cx, cy - 0.05, 0.037), bevel=0.008)
        slab(flower_pts(0.3, petals=8, depth=0.2, sx=1.55, sy=0.92), 0.02,
             M("#ffd76e", rough=0.85, sheen=0.5, bumpn=0.35, bscale=80), loc=(cx, cy - 0.05, 0.052), bevel=0.008)


# =====================================================================
# 창 (개수대 위) + 카페 커튼
# =====================================================================
SKY = None


def build_window():
    global SKY
    x0, x1 = WIN_X
    z0, z1 = SILL_Z + 0.0, 2.44
    cxw = (x0 + x1) / 2
    sky = IM(mkimg("sky", sky_img()), 1.0, rough=0.9, uv=True, emit=0.8)

    def frame(fm, sill_m, glass_m, mun=0.035):
        # 하늘 판 (벽 바로 앞)
        quad((x0 + 0.05, -0.012, z0 + 0.05), (x1 - 0.05, -0.012, z0 + 0.05), (x1 - 0.05, -0.012, z1 - 0.05),
             (x0 + 0.05, -0.012, z1 - 0.05), sky, uv=True)
        w = 0.085
        bx(x0, x1, -0.005, -0.10, z1 - w, z1, fm, bevel=0.02)
        bx(x0, x1, -0.005, -0.10, z0, z0 + w, fm, bevel=0.02)
        bx(x0, x0 + w, -0.005, -0.10, z0, z1, fm, bevel=0.02)
        bx(x1 - w, x1, -0.005, -0.10, z0, z1, fm, bevel=0.02)
        # 창살 (십자)
        bx(cxw - mun / 2, cxw + mun / 2, -0.02, -0.07, z0, z1, fm, bevel=0.008)
        bx(x0, x1, -0.02, -0.07, (z0 + z1) / 2 + 0.06 - mun / 2, (z0 + z1) / 2 + 0.06 + mun / 2, fm, bevel=0.008)
        # 유리 (굴절 없이 빛 반사 줄무늬만)
        if glass_m is not None:
            for (dx, ww) in ((0.12, 0.05), (0.2, 0.02)):
                slab([(-ww / 2, -0.32), (ww / 2, -0.32), (ww / 2, 0.32), (-ww / 2, 0.32)], 0.002, glass_m,
                     loc=(x0 + 0.25 + dx, -0.045, (z0 + z1) / 2 + 0.15), rot=(PI / 2, 0.6, 0), bevel=0)
        # 창턱 (물건 놓는 면 z = SILL_Z)
        bx(x0 - 0.08, x1 + 0.08, -0.0, -0.21, SILL_Z - 0.06, SILL_Z, sill_m, bevel=0.018)
        bx(x0 - 0.02, x1 + 0.02, -0.0, -0.06, SILL_Z - 0.16, SILL_Z - 0.06, sill_m, bevel=0.012)

    def rod(rm, z):
        cyl(0.013, x1 - x0 + 0.22, loc=(cxw, -0.16, z), m=rm, rot=(0, PI / 2, 0), bevel=0)
        for xe in (x0 - 0.12, x1 + 0.12):
            sphere(0.028, loc=(xe, -0.16, z), m=rm)
        for xe in (x0 - 0.04, x1 + 0.04):
            bx(xe - 0.012, xe + 0.012, -0.0, -0.16, z - 0.012, z + 0.012, rm, bevel=0.005)

    def cafe(cm, scallop=0.0, valance=True, vm=None, trim=None):
        zr = 1.86
        rod(M("#c98f5c", rough=0.4, coat=0.3) if not trim else trim, zr)
        # 아래 카페 커튼 (양쪽 두 폭, 가운데 살짝 벌어짐)
        cloth(x0 - 0.06, cxw - 0.02, zr - 0.01, SILL_Z + 0.05, -0.17, cm, waves=5, amp=0.035, scallop=scallop, nscal=5)
        cloth(cxw + 0.02, x1 + 0.06, zr - 0.01, SILL_Z + 0.05, -0.17, cm, waves=5, amp=0.035, scallop=scallop, nscal=5)
        for xx in (x0 - 0.06, cxw - 0.02, cxw + 0.02, x1 + 0.06):
            pass
        if valance:
            zv = 2.50
            rod(M("#c98f5c", rough=0.4, coat=0.3) if not trim else trim, zv)
            cloth(x0 - 0.1, x1 + 0.1, zv - 0.01, 2.22, -0.17, vm or cm, waves=10, amp=0.03, scallop=scallop or 0.03,
                  nscal=8, flare=1.2)

    # 0: 먼지 낀 창, 칠 벗겨진 틀, 처진 누런 커튼, 금 간 유리에 테이프
    with slot("window", 0):
        fm = M("#c9c2b2", rough=0.6, dirt=("#8f8068", 0.5, 7))
        frame(fm, M("#cfc7b6", rough=0.6, dirt=("#857558", 0.55, 6)), None)
        # 유리는 뿌옇게 (반투명 먼지막)
        gm = bpy.data.materials.new("dusty"); gm.use_nodes = True
        bsd = gm.node_tree.nodes["Principled BSDF"]
        bsd.inputs["Base Color"].default_value = rk_hex("#e0dccd"); bsd.inputs["Alpha"].default_value = 0.42
        bsd.inputs["Roughness"].default_value = 0.7
        bx(x0 + 0.08, x1 - 0.08, -0.048, -0.052, z0 + 0.08, z1 - 0.08, gm, bevel=0)
        # 처진 커튼 한쪽만, 기울어진 봉
        cm = M("#d9cfae", rough=0.85, sheen=0.3, dirt=("#9c8a62", 0.5, 5))
        o = cyl(0.012, x1 - x0 + 0.2, loc=(cxw, -0.16, 1.86), m=rusty(), rot=(0, PI / 2 + 0.03, 0), bevel=0)
        cloth(x0 - 0.05, cxw + 0.1, 1.87, SILL_Z + 0.06, -0.17, cm, waves=3, amp=0.03, tilt=0.12, scallop=0.03, nscal=3)
        # 금 간 유리 테이프 X
        for r_ in (0.6, -0.6):
            front_tape(x1 - 0.28, -0.055, 2.12, 0.22, 0.04, rot=r_)

    # 1: 빨간 깅엄
    with slot("window", 1):
        frame(M("#fff6ea", rough=0.35, coat=0.4), M("#fff3e2", rough=0.35, coat=0.4), glint())
        g = IM(mkimg("ging_r", gingham("#d93f3f")), 0.16, rough=0.8, sheen=0.5)
        cafe(g, scallop=0.0)
    # 2: 레몬 레이스
    with slot("window", 2):
        frame(M("#ffd95c", rough=0.35, coat=0.45), M("#fff3c8", rough=0.35, coat=0.4), glint())
        rgb, a = lace("#fffbea")
        lm = IM(mkimg("lace_y", rgb, alpha=a), 0.12, rough=0.75, sheen=0.5, alpha=True)
        cafe(lm, scallop=0.035, vm=IM(mkimg("lace_y2", rgb * C("#fff0a8"), alpha=a), 0.12, rough=0.75, sheen=0.5, alpha=True),
             trim=M("#f2c94c", rough=0.3, coat=0.4))
    # 3: 민트 꽃무늬
    with slot("window", 3):
        frame(M("#86d3b8", rough=0.35, coat=0.45), M("#e9f8f1", rough=0.35, coat=0.4), glint())
        fm = IM(mkimg("flor_m", floral("#b9e8d6", "#fff8f0", "#f7a8b8", "#7fc9a5", k=3, R=0.2)), 0.42, rough=0.8, sheen=0.5)
        cafe(fm, scallop=0.0, vm=IM(mkimg("flor_m2", floral("#fff8f0", "#86d3b8", "#f7a8b8", "#7fc9a5", k=3, R=0.2)), 0.42,
                                     rough=0.8, sheen=0.5), trim=M("#fff6ea", rough=0.35, coat=0.4))


# =====================================================================
# 찬장 (왼쪽 위)
# =====================================================================
CB = (-2.46, -1.22, -0.005, -0.40, 1.66, 2.52)


def build_cabinet():
    x0, x1, y0, y1, z0, z1 = CB
    xm = (x0 + x1) / 2

    def carcass(m, inner=None, crown=None, bottom=None):
        t = 0.035
        bx(x0, x1, y0, y0 - t, z0, z1, inner or m, bevel=0.005)        # 뒤판
        bx(x0, x0 + t, y0, y1, z0, z1, m, bevel=0.01)
        bx(x1 - t, x1, y0, y1, z0, z1, m, bevel=0.01)
        bx(x0, x1, y0, y1, z1 - t, z1, m, bevel=0.01)
        bx(x0, x1, y0, y1, z0, z0 + t, m, bevel=0.01)
        bx(x0 + t, x1 - t, y0, y1 + 0.03, (z0 + z1) / 2 - 0.012, (z0 + z1) / 2 + 0.012, inner or m, bevel=0.004)
        # 윗 몰딩
        bx(x0 - 0.04, x1 + 0.04, y0, y1 - 0.06, z1, z1 + 0.06, crown or m, bevel=0.018)
        bx(x0 - 0.01, x1 + 0.01, y0, y1 - 0.03, z0 - 0.03, z0, bottom or crown or m, bevel=0.01)

    def doors(dm, pm, km, ajar=0.0, panel=True, knob="ball", glass=None, frame_w=0.07):
        gap = 0.012
        dw = (x1 - x0) / 2
        for i, (a, b) in enumerate(((x0 + gap, xm - gap / 2), (xm + gap / 2, x1 - gap))):
            objs = []
            if glass is not None:
                fw = frame_w
                objs.append(bx(a, b, y1, y1 - 0.035, z0 + gap, z0 + gap + fw, dm, bevel=0.012))
                objs.append(bx(a, b, y1, y1 - 0.035, z1 - gap - fw, z1 - gap, dm, bevel=0.012))
                objs.append(bx(a, a + fw, y1, y1 - 0.035, z0 + gap, z1 - gap, dm, bevel=0.012))
                objs.append(bx(b - fw, b, y1, y1 - 0.035, z0 + gap, z1 - gap, dm, bevel=0.012))
                objs.append(bx(a + fw, b - fw, y1 - 0.012, y1 - 0.018, z0 + fw, z1 - fw, glass, bevel=0))
                # 가로 창살
                zz = (z0 + z1) / 2
                objs.append(bx(a + fw, b - fw, y1 - 0.01, y1 - 0.03, zz - 0.012, zz + 0.012, dm, bevel=0.006))
            else:
                objs.append(bx(a, b, y1, y1 - 0.035, z0 + gap, z1 - gap, dm, bevel=0.014))
                if panel:
                    objs.append(bx(a + 0.07, b - 0.07, y1 - 0.035, y1 - 0.045, z0 + 0.09, z1 - 0.09, pm, bevel=0.012))
            kx = b - 0.06 if i == 0 else a + 0.06
            kz = z0 + 0.12
            if knob == "ball":
                objs.append(sphere(0.026, loc=(kx, y1 - 0.06, kz), m=km))
                objs.append(cyl(0.012, 0.03, loc=(kx, y1 - 0.045, kz), m=km, rot=(PI / 2, 0, 0), bevel=0))
            elif knob == "heart":
                objs.append(front_slab(heart_pts(0.05), 0.022, km, (kx, y1 - 0.055, kz - 0.02), bevel=0.006))
            if ajar and i == 0:
                # 경첩(왼쪽 끝) 기준으로 살짝 열림
                piv = Vector((a, y1, 0))
                for o in objs:
                    o.location = piv + (Matrix_rotz(-ajar) @ (o.location - piv))
                    o.rotation_euler.z += -ajar

    # 0: 칙칙한 베이지, 문 하나 비뚤게 열림, 테이프
    with slot("cabinet", 0):
        m = M("#bfb5a1", rough=0.65, dirt=("#857356", 0.5, 6))
        carcass(m, inner=M("#a89c86", rough=0.7))
        doors(m, M("#c4baa6", rough=0.65, dirt=("#857356", 0.5, 6)), rusty(), ajar=0.22)
        front_tape(xm + 0.2, CB[3] - 0.047, 2.25, 0.2, 0.05, rot=0.3)
        # 안에 보이는 낡은 그릇 몇 개
        for k_ in range(3):
            cyl(0.1, 0.018, loc=(x0 + 0.25, -0.2, z0 + 0.04 + k_ * 0.02), m=M("#e6dfd0", rough=0.4, dirt=("#9a8a6a", 0.5, 9)), bevel=0.006)
    # 1: 크림 원목 (크림 칠 + 나무 몰딩·손잡이)
    rgb, h = wood_img("#d39a62", "#a8683c", seed=7)
    wood = IM(mkimg("wd_cab", rgb), 0.5, rough=0.4, coat=0.35)
    with slot("cabinet", 1):
        m = M("#fff1dc", rough=0.4, coat=0.35)
        carcass(m, inner=M("#f3e2c8", rough=0.5), crown=wood)
        doors(m, M("#fbe8cf", rough=0.4, coat=0.35), wood)
        # 문 아래 작은 꽃 장식? → 대신 몰딩 위 작은 나무 장식 줄
    # 2: 민트 유리문 (안에 접시·컵)
    with slot("cabinet", 2):
        m = M("#86d3b8", rough=0.35, coat=0.45)
        carcass(m, inner=M("#fff6ea", rough=0.5), crown=M("#fff6ea", rough=0.35, coat=0.4))
        glass = mat("#ffffff", rough=0.04, trans=1.0)
        doors(m, None, brass(), glass=glass)
        zs = [(z0 + 0.035), (z0 + z1) / 2 + 0.012]
        plate_cols = ["#f6b3c0", "#fff6ea", "#93c9ef", "#ffd95c"]
        for zi, zb in enumerate(zs):
            # 세워 둔 접시
            for k_ in range(3):
                px = x0 + 0.16 + k_ * 0.13
                cyl(0.13, 0.025, loc=(px, -0.1, zb + 0.13), m=M(plate_cols[(k_ + zi) % 4], rough=0.3, coat=0.6),
                    rot=(PI / 2 - 0.15, 0, 0), bevel=0.01)
            # 컵 두 개
            for k_ in range(2):
                px = xm + 0.18 + k_ * 0.2
                lathe([(0.0, 0), (0.055, 0), (0.065, 0.02), (0.07, 0.12), (0.06, 0.12), (0.055, 0.03), (0.0, 0.03)],
                      M(plate_cols[(k_ + zi + 1) % 4], rough=0.3, coat=0.6), loc=(px, -0.22, zb))
                torus(0.035, 0.012, loc=(px + 0.075, -0.22, zb + 0.065), m=M(plate_cols[(k_ + zi + 1) % 4], rough=0.3, coat=0.6),
                      rot=(PI / 2, 0, 0))
    # 3: 핑크 하트
    with slot("cabinet", 3):
        m = M("#f4a3b9", rough=0.35, coat=0.45)
        carcass(m, inner=M("#fff0f3", rough=0.5), crown=M("#fff4f0", rough=0.35, coat=0.4))
        doors(m, M("#fbd0db", rough=0.35, coat=0.45), M("#e8607e", rough=0.3, coat=0.5), knob="heart", panel=True)
        for xc in ((x0 + xm) / 2, (xm + x1) / 2):
            front_slab(heart_pts(0.15), 0.014, M("#ef8aa4", rough=0.35, coat=0.5), (xc, CB[3] - 0.05, 2.05), bevel=0.006)
        # 아래 물결 장식 띠
        n_ = 9
        for k_ in range(n_):
            xx = x0 + 0.04 + k_ * (x1 - x0 - 0.08) / (n_ - 1)
            cyl(0.035, 0.02, loc=(xx, CB[3] - 0.02, z0 - 0.03), m=M("#fff4f0", rough=0.35, coat=0.4),
                rot=(PI / 2, 0, 0), bevel=0.006)


def Matrix_rotz(a):
    from mathutils import Matrix
    return Matrix.Rotation(a, 3, "Z")


# =====================================================================
# 조리대 (뒷벽을 따라: 왼쪽 화구·오븐, 가운데 개수대)
# =====================================================================
CX = (-2.49, 1.35)
CY = (-0.04, -0.64)
SINK = (-0.55, 0.05, -0.15, -0.53)   # 구멍 x0,x1,y0,y1


def build_counter():
    def body(cm, top_m, kick_m, door_m, panel_m, knob, stove_m, burner_m, metal_m, towel=None, ajar=False, top_edge=None,
             knob_kind="ball", handle_m=None):
        x0, x1 = CX
        y0, y1 = CY
        bx(x0, x1, y0, y1, 0.1, CT_Z - 0.05, cm, bevel=0.01)
        bx(x0, x1, y0, y1 + 0.05, 0.0, 0.1, kick_m, bevel=0.005)
        # 상판 (개수대 구멍)
        top = bx(x0, x1 + 0.02, y0, y1 - 0.06, CT_Z - 0.055, CT_Z, top_m, bevel=0.018)
        bpy.ops.mesh.primitive_cube_add(size=1, location=((SINK[0] + SINK[1]) / 2, (SINK[2] + SINK[3]) / 2, CT_Z))
        cu = bpy.context.object; cu.scale = (SINK[1] - SINK[0], SINK[2] - SINK[3], 0.3)
        cut(top, cu)
        if top_edge:
            bx(x0, x1 + 0.02, y1 - 0.06, y1 - 0.075, CT_Z - 0.06, CT_Z - 0.005, top_edge, bevel=0.006)
        # 개수대 통
        sx0, sx1, sy0, sy1 = SINK
        tub = bx(sx0 - 0.02, sx1 + 0.02, sy0 + 0.02, sy1 - 0.02, CT_Z - 0.24, CT_Z - 0.012, metal_m, bevel=0.01)
        bpy.ops.mesh.primitive_cube_add(size=1, location=((sx0 + sx1) / 2, (sy0 + sy1) / 2, CT_Z - 0.02))
        cu = bpy.context.object; cu.scale = (sx1 - sx0 - 0.02, sy0 - sy1 - 0.02, 0.4)
        cu.location.z = CT_Z - 0.22 + 0.2
        cut(tub, cu)
        cyl(0.028, 0.004, loc=((sx0 + sx1) / 2, (sy0 + sy1) / 2, CT_Z - 0.218), m=M("#5d5852", rough=0.4, metal=0.6), bevel=0)
        # 수도꼭지 (거위목)
        fx = (sx0 + sx1) / 2
        tube([(fx, -0.09, CT_Z), (fx, -0.09, CT_Z + 0.22), (fx, -0.12, CT_Z + 0.31), (fx, -0.24, CT_Z + 0.30),
              (fx, -0.30, CT_Z + 0.22)], 0.018, metal_m)
        cyl(0.04, 0.03, loc=(fx, -0.09, CT_Z + 0.015), m=metal_m, bevel=0.008)
        for dx in (-0.14, 0.14):
            cyl(0.022, 0.06, loc=(fx + dx, -0.09, CT_Z + 0.03), m=metal_m, bevel=0.006)
            sphere(0.032, loc=(fx + dx, -0.09, CT_Z + 0.075), m=handle_m or metal_m, scale=(1, 1, 0.6))
        # 앞면: 구역별 문·서랍
        yf = y1
        def door(a, b, zb, zt, open_=False):
            objs = [bx(a, b, yf, yf - 0.03, zb, zt, door_m, bevel=0.014)]
            objs.append(bx(a + 0.06, b - 0.06, yf - 0.03, yf - 0.04, zb + 0.07, zt - 0.07, panel_m, bevel=0.012))
            return objs
        def kn(x, z, horiz=False):
            if knob_kind == "bar":
                if horiz:
                    cyl(0.01, 0.16, loc=(x, yf - 0.07, z), m=knob, rot=(0, PI / 2, 0), bevel=0)
                    for d in (-0.06, 0.06):
                        cyl(0.007, 0.04, loc=(x + d, yf - 0.05, z), m=knob, rot=(PI / 2, 0, 0), bevel=0)
                else:
                    cyl(0.01, 0.16, loc=(x, yf - 0.07, z), m=knob, bevel=0)
                    for d in (-0.06, 0.06):
                        cyl(0.007, 0.04, loc=(x, yf - 0.05, z + d), m=knob, rot=(PI / 2, 0, 0), bevel=0)
            elif knob_kind == "cherry":
                for d in (-0.022, 0.022):
                    sphere(0.026, loc=(x + d, yf - 0.06, z - 0.01), m=knob)
                tube([(x - 0.022, yf - 0.06, z + 0.01), (x, yf - 0.07, z + 0.05), (x + 0.022, yf - 0.06, z + 0.01)], 0.005,
                     M("#5f9f4f", rough=0.5))
                slab([(0, 0), (0.035, 0.012), (0.05, 0), (0.035, -0.012)], 0.006, M("#7cc46a", rough=0.45, coat=0.3),
                     loc=(x + 0.002, yf - 0.07, z + 0.05), rot=(PI / 2, 0.3, 0), bevel=0.002)
            else:
                sphere(0.026, loc=(x, yf - 0.06, z), m=knob)
                cyl(0.012, 0.03, loc=(x, yf - 0.045, z), m=knob, rot=(PI / 2, 0, 0), bevel=0)
        g = 0.012
        DZ = (0.7, CT_Z - 0.065)       # 서랍 줄
        BZ = (0.13, 0.68)              # 문
        # A: 좁은 판 + 행주걸이
        bx(x0 + 0.01, -2.25 - g, yf, yf - 0.03, BZ[0], DZ[1], door_m, bevel=0.012)
        if towel:
            cyl(0.008, 0.2, loc=(-2.37, yf - 0.07, DZ[0] - 0.02), m=metal_m, rot=(0, PI / 2, 0), bevel=0)
            cloth(-2.45, -2.29, DZ[0] - 0.01, 0.36, yf - 0.06, towel, waves=2, amp=0.012, nx=24, nz=8, flare=1.0)
        # B: 오븐 + 화구
        ox0, ox1 = -2.25, -1.55
        bx(ox0, ox1, yf, yf - 0.03, BZ[0], DZ[1], stove_m, bevel=0.014)
        bx(ox0 + 0.07, ox1 - 0.07, yf - 0.03, yf - 0.04, 0.22, 0.56, M("#3a302c", rough=0.1, coat=1.0), bevel=0.02)
        tube([(ox0 + 0.08, yf - 0.05, 0.62), (ox0 + 0.08, yf - 0.1, 0.62), (ox1 - 0.08, yf - 0.1, 0.62), (ox1 - 0.08, yf - 0.05, 0.62)],
             0.012, metal_m)
        for k_ in range(4):
            xk = ox0 + 0.12 + k_ * (ox1 - ox0 - 0.24) / 3
            cyl(0.03, 0.035, loc=(xk, yf - 0.05, DZ[0] + 0.07), m=handle_m or metal_m, rot=(PI / 2, 0, 0), bevel=0.01)
        bx(ox0 + 0.02, ox1 - 0.02, y0 - 0.06, yf + 0.04, CT_Z, CT_Z + 0.012, stove_m, bevel=0.008)
        for (bxx, byy) in ((-2.07, -0.22), (-1.73, -0.22), (-2.07, -0.47), (-1.73, -0.47)):
            torus(0.085, 0.014, loc=(bxx, byy, CT_Z + 0.02), m=burner_m)
            cyl(0.045, 0.02, loc=(bxx, byy, CT_Z + 0.02), m=burner_m, bevel=0.006)
        # C: 서랍 2 + 문 2
        for (a, b) in ((-1.55 + g, -1.075 - g / 2), (-1.075 + g / 2, -0.6 - g)):
            bx(a, b, yf, yf - 0.03, DZ[0], DZ[1], door_m, bevel=0.012)
            kn((a + b) / 2, (DZ[0] + DZ[1]) / 2, True)
            door(a, b, BZ[0], BZ[1])
            kn(b - 0.07 if a < -1.1 else a + 0.07, BZ[1] - 0.09)
        # D: 개수대 아래 문 2 (위는 가짜 판)
        bx(-0.6 + g, 0.1 - g, yf, yf - 0.03, DZ[0], DZ[1], door_m, bevel=0.012)
        for i, (a, b) in enumerate(((-0.6 + g, -0.25 - g / 2), (-0.25 + g / 2, 0.1 - g))):
            if ajar and i == 1:
                objs = door(a, b, BZ[0], BZ[1])
                for o in objs:
                    piv = Vector((b, yf, 0))
                    o.location = piv + (Matrix_rotz(0.25) @ (o.location - piv))
                    o.rotation_euler.z += 0.25
            else:
                door(a, b, BZ[0], BZ[1])
                kn(b - 0.07 if i == 0 else a + 0.07, BZ[1] - 0.09)
        # E: 서랍 3단
        zs = [BZ[0], 0.37, 0.56, DZ[1]]
        for k_ in range(3):
            za, zb = (zs[k_] + (g if k_ else 0), zs[k_ + 1] - g / 2) if k_ < 2 else (zs[2] + g / 2, BZ[1])
            bx(0.1 + g, 0.72 - g / 2, yf, yf - 0.03, za, zb, door_m, bevel=0.012)
            kn(0.41, (za + zb) / 2, True)
        bx(0.1 + g, 0.72 - g / 2, yf, yf - 0.03, DZ[0], DZ[1], door_m, bevel=0.012)
        kn(0.41, (DZ[0] + DZ[1]) / 2, True)
        # F: 서랍 + 문
        bx(0.72 + g / 2, x1 - g, yf, yf - 0.03, DZ[0], DZ[1], door_m, bevel=0.012)
        kn((0.72 + x1) / 2, (DZ[0] + DZ[1]) / 2, True)
        door(0.72 + g / 2, x1 - g, BZ[0], BZ[1])
        kn(0.72 + 0.08, BZ[1] - 0.09)

    # 0: 낡은 회색 상판, 바랜 문, 열린 문짝, 테이프, 녹슨 수도
    with slot("counter", 0):
        dm = M("#bcb29c", rough=0.65, dirt=("#857356", 0.5, 5))
        body(dm, M("#b9b3a6", rough=0.55, dirt=("#7f6e55", 0.5, 4)), M("#8d8474", rough=0.7),
             dm, M("#c2b8a3", rough=0.65, dirt=("#857356", 0.5, 5)), rusty(),
             M("#b5ada0", rough=0.55, dirt=("#6e5f48", 0.5, 7)), M("#4f4842", rough=0.6), rusty(), ajar=True)
        front_tape(-1.3, CY[1] - 0.04, 0.5, 0.22, 0.05, rot=0.25)
        front_tape(0.6, CY[1] - 0.04, 0.33, 0.18, 0.05, rot=-0.3)
    # 1: 원목 상판 (도마 같은 나무 상판 + 크림 문 + 나무 손잡이)
    rgb, h = wood_img("#dca46c", "#b0703e", seed=3, planks=6, grain=18)
    wtop = IM(mkimg("ct_w", rgb), 0.9, rough=0.4, coat=0.3, height=mkimg("ct_wh", np.dstack([h] * 3), noncolor=True), bump=0.3)
    rgbk, _ = wood_img("#c98a52", "#9a5f33", seed=4)
    wk = IM(mkimg("ct_k", rgbk), 0.3, rough=0.4, coat=0.3)
    with slot("counter", 1):
        dm = M("#fff1dc", rough=0.4, coat=0.35)
        body(dm, wtop, M("#c98a52", rough=0.45), dm, M("#fbe6cb", rough=0.4, coat=0.35), wk,
             M("#fff6ea", rough=0.3, coat=0.5), M("#3e3632", rough=0.35), chrome(),
             towel=IM(mkimg("tw1", gingham("#d93f3f")), 0.16, rough=0.85, sheen=0.5), handle_m=wk)
    # 2: 민트 대리석 (흰 대리석 상판 + 민트 문 + 황동 손잡이)
    with slot("counter", 2):
        dm = M("#86d3b8", rough=0.35, coat=0.45)
        body(dm, IM(mkimg("marble", marble()), 1.6, rough=0.12, coat=0.8), M("#6fbfa4", rough=0.45), dm,
             M("#b4e6d4", rough=0.35, coat=0.45), brass(), M("#fffaf2", rough=0.25, coat=0.6), M("#3e3632", rough=0.35),
             brass(), towel=M("#fff6ea", rough=0.85, sheen=0.5), knob_kind="bar", handle_m=brass())
    # 3: 체리 레몬 (레몬 문 + 체리 빨간 상판 + 체리 손잡이)
    with slot("counter", 3):
        dm = M("#ffd95c", rough=0.35, coat=0.5)
        body(dm, M("#e2475a", rough=0.25, coat=0.7), M("#f0b93c", rough=0.45), dm, M("#fff2b8", rough=0.35, coat=0.5),
             M("#e2364c", rough=0.2, coat=0.8), M("#fff6ea", rough=0.3, coat=0.5), M("#3e3632", rough=0.35), chrome(),
             towel=IM(mkimg("tw3", gingham("#f6c443")), 0.16, rough=0.85, sheen=0.5), top_edge=M("#fff6ea", rough=0.3, coat=0.5),
             knob_kind="cherry", handle_m=M("#e2364c", rough=0.2, coat=0.8))


# =====================================================================
# 냉장고 (오른쪽, 둥근 레트로)
# =====================================================================
FX = (1.43, 2.41)
FY = (-0.05, -0.80)


def build_fridge():
    x0, x1 = FX; y0, y1 = FY
    xm = (x0 + x1) / 2

    def body(bm, dm, hm, trim=None, kick=None):
        b = bx(x0, x1, y0, y1, 0.08, FR_Z, bm, bevel=0.14)
        b.modifiers["bevel"].segments = 8
        # 문 둘 (위 냉동실·아래 냉장실), 살짝 도드라진 판
        zsplit = 1.40
        for (za, zb) in ((0.16, zsplit - 0.012), (zsplit + 0.012, FR_Z - 0.07)):
            d = bx(x0 + 0.04, x1 - 0.04, y1 + 0.01, y1 - 0.035, za, zb, dm, bevel=0.06)
            d.modifiers["bevel"].segments = 6
        # 손잡이 (크롬 레버, 왼쪽)
        for (za, zb) in ((0.92, 1.24), (1.5, 1.72)):
            tube([(x0 + 0.12, y1 - 0.03, za), (x0 + 0.12, y1 - 0.09, za + 0.03), (x0 + 0.12, y1 - 0.09, zb - 0.03),
                  (x0 + 0.12, y1 - 0.03, zb)], 0.018, hm)
        # 아래 받침
        bx(x0 + 0.06, x1 - 0.06, y0 - 0.04, y1 + 0.04, 0.0, 0.09, kick or hm, bevel=0.02)
        for xx in (x0 + 0.12, x1 - 0.12):
            cyl(0.035, 0.03, loc=(xx, y1 + 0.08, 0.015), m=hm, bevel=0.01)
        if trim:
            # 크롬 배지 (냉동실 문)
            sphere(1.0, loc=(xm + 0.12, y1 - 0.04, 1.66), m=trim, scale=(0.13, 0.02, 0.04))

    # 0: 누렇게 바랜 냉장고, 녹, 테이프로 붙인 문, 빛바랜 메모
    with slot("fridge", 0):
        bm = M("#d4cbb3", rough=0.5, coat=0.2, dirt=("#8f7a58", 0.5, 4))
        body(bm, M("#cfc6ad", rough=0.5, coat=0.2, dirt=("#8f7a58", 0.5, 4)), rusty())
        front_tape(x1 - 0.18, y1 - 0.04, 1.40, 0.06, 0.24, rot=0.1, col="#9a9a92")
        front_slab([(-0.09, -0.11), (0.09, -0.11), (0.09, 0.11), (-0.09, 0.11)], 0.004, M("#e8e0b8", rough=0.7),
                   (xm + 0.12, y1 - 0.04, 1.05), rot_y=0.12, bevel=0.001)
        front_tape(xm + 0.12, y1 - 0.045, 1.16, 0.08, 0.03, rot=0.12)
        for (xx, zz) in ((xm + 0.3, 0.5), (x0 + 0.25, 0.3)):
            sphere(1.0, loc=(xx, y1 - 0.035, zz), m=M("#a0703e", rough=0.6), scale=(0.05, 0.01, 0.03))
    # 1: 민트 레트로
    with slot("fridge", 1):
        bm = M("#86d3b8", rough=0.3, coat=0.6)
        body(bm, M("#93d9c0", rough=0.3, coat=0.6), chrome(), trim=chrome())
        bx(x0 + 0.02, x1 - 0.02, y1 + 0.02, y1 - 0.03, 1.395, 1.405, chrome(), bevel=0.003)
    # 2: 딸기 우유 (분홍 + 크림 냉동실 + 딸기 자석)
    with slot("fridge", 2):
        bm = M("#f5a9ba", rough=0.3, coat=0.6)
        body(bm, M("#f7b5c4", rough=0.3, coat=0.6), M("#fff6ea", rough=0.25, coat=0.6), trim=M("#e85a72", rough=0.25, coat=0.7))
        d = bx(x0 + 0.05, x1 - 0.05, y1 - 0.03, y1 - 0.04, 1.42, FR_Z - 0.08, M("#fff3e6", rough=0.3, coat=0.6), bevel=0.05)
        # 딸기 자석 둘
        for (xx, zz, s) in ((xm + 0.2, 1.0, 1.0), (xm - 0.05, 0.62, 0.8)):
            sphere(0.07 * s, loc=(xx, y1 - 0.07, zz), m=pattern("#e84a5f", "#ffe9a8", "dots", scale=60, rough=0.3, coat=0.6),
                   scale=(1, 0.6, 1.15))
            for k_ in range(5):
                a = 2 * PI * k_ / 5
                sphere(0.025 * s, loc=(xx + 0.03 * s * math.cos(a), y1 - 0.07, zz + 0.07 * s + 0.012 * math.sin(a)),
                       m=M("#6fbf5f", rough=0.4, coat=0.3), scale=(1.4, 0.5, 0.6))
    # 3: 하늘 스티커
    with slot("fridge", 3):
        bm = M("#8cc8ef", rough=0.3, coat=0.6)
        body(bm, M("#99cff2", rough=0.3, coat=0.6), M("#fff6ea", rough=0.25, coat=0.6), trim=M("#fff6ea", rough=0.25, coat=0.6))
        yy = y1 - 0.04
        front_slab(star_pts(0.09, inner=0.48), 0.008, M("#ffd65c", rough=0.3, coat=0.5), (xm + 0.18, yy, 1.08), rot_y=0.2)
        front_slab(heart_pts(0.08), 0.008, M("#f58fa8", rough=0.3, coat=0.5), (xm - 0.05, yy, 0.62), rot_y=-0.2)
        front_slab(flower_pts(0.08, petals=5, depth=0.35), 0.008, M("#fff6ea", rough=0.3, coat=0.5), (xm + 0.25, yy, 0.42))
        sphere(0.025, loc=(xm + 0.25, yy - 0.006, 0.42), m=M("#ffc94d", rough=0.3, coat=0.5), scale=(1, 0.4, 1))
        # 무지개 (냉동실 문)
        for k_, c_ in enumerate(("#f48a8a", "#ffc46b", "#ffe680", "#9fdc9a")):
            r_ = 0.12 - k_ * 0.022
            torus(r_, 0.011, loc=(xm + 0.15, yy, 1.55), m=M(c_, rough=0.3, coat=0.5), rot=(PI / 2, 0, 0))
        bx(xm + 0.0, xm + 0.3, yy + 0.02, yy - 0.02, 1.47, 1.55, M("#99cff2", rough=0.3, coat=0.6), bevel=0.0)  # 아래 반 가림
        sphere(1.0, loc=(xm + 0.03, yy - 0.01, 1.555), m=M("#fffaf2", rough=0.5), scale=(0.05, 0.012, 0.032))
        sphere(1.0, loc=(xm + 0.27, yy - 0.01, 1.555), m=M("#fffaf2", rough=0.5), scale=(0.05, 0.012, 0.032))
        front_slab(star_pts(0.05, inner=0.5), 0.008, M("#f58fa8", rough=0.3, coat=0.5), (xm - 0.12, yy, 0.98), rot_y=-0.3)


# =====================================================================
# 선반 (창과 냉장고 사이, 두 판)
# =====================================================================
SX = (0.55, 1.32)
SD = -0.27


def build_shelf():
    x0, x1 = SX

    def boards(bm, brm, bracket="L", edge=None):
        for z in SH_Z:
            bx(x0, x1, -0.0, SD, z - 0.045, z, bm, bevel=0.012)
            for xx in (x0 + 0.08, x1 - 0.08):
                if bracket == "L":
                    bx(xx - 0.012, xx + 0.012, -0.0, -0.012, z - 0.2, z - 0.045, brm, bevel=0.003)
                    bx(xx - 0.012, xx + 0.012, -0.0, SD + 0.05, z - 0.057, z - 0.045, brm, bevel=0.003)
                    tube([(xx, -0.012, z - 0.17), (xx, SD + 0.07, z - 0.057)], 0.006, brm)
                else:
                    slab([(0, 0), (0.0, 0.16), (-0.2, 0.16), (-0.2, 0.13), (-0.08, 0.08), (-0.02, 0.0)], 0.03, brm,
                         loc=(xx, -0.0, z - 0.205), rot=(PI / 2, 0, PI / 2), bevel=0.008)
            if edge:
                edge(z)

    # 0: 휜 회색 판, 녹슨 꺾쇠, 테이프
    with slot("shelf", 0):
        bm = M("#a9a296", rough=0.7, dirt=("#6f604a", 0.5, 8), bumpn=0.2, bscale=30)
        boards(bm, rusty())
        front_tape(x1 - 0.12, SD - 0.003, SH_Z[0] - 0.02, 0.14, 0.035, rot=0.2)
        # 거미줄 대신 걸린 낡은 행주 조각
        cloth(x0 + 0.1, x0 + 0.3, SH_Z[0] - 0.045, SH_Z[0] - 0.2, SD + 0.02, M("#bdb39c", rough=0.85, dirt=("#857356", 0.5, 6)),
              waves=2, amp=0.01, nx=24, nz=8, flare=1.0)
    # 1: 원목 컵걸이 (아래 판 밑 고리에 작은 머그 3개)
    rgb, h = wood_img("#d8a067", "#a8683a", seed=17)
    wd = IM(mkimg("sh_w", rgb), 0.5, rough=0.4, coat=0.3)
    with slot("shelf", 1):
        boards(wd, wd, bracket="S")
        cols = ["#f28c8c", "#8cc8ee", "#ffd56b"]
        for k_, xx in enumerate((x0 + 0.2, (x0 + x1) / 2, x1 - 0.2)):
            z = SH_Z[0] - 0.045
            torus(0.018, 0.004, loc=(xx, -0.2, z - 0.025), m=brass(), rot=(PI / 2, 0, PI / 2))
            cm = M(cols[k_], rough=0.3, coat=0.6)
            lathe([(0.0, 0), (0.045, 0), (0.055, 0.015), (0.058, 0.11), (0.05, 0.11), (0.046, 0.02), (0.0, 0.02)],
                  cm, loc=(xx + 0.05, -0.2, z - 0.2))
            torus(0.03, 0.009, loc=(xx, -0.2, z - 0.07), m=cm, rot=(PI / 2, 0, 0))
    # 2: 허브 다발 (말린 허브를 거꾸로 매단)
    with slot("shelf", 2):
        bm = M("#f3ede0", rough=0.45, coat=0.3)
        boards(bm, M("#b9c9a6", rough=0.45, coat=0.3), bracket="S")
        greens = ["#7db66a", "#a3c97f", "#6aa58a"]
        for k_, xx in enumerate((x0 + 0.17, (x0 + x1) / 2, x1 - 0.17)):
            z = SH_Z[0] - 0.045
            yy = SD + 0.06
            tube([(xx, yy, z), (xx, yy, z - 0.07)], 0.004, M("#c9a46a", rough=0.8))
            torus(0.018, 0.008, loc=(xx, yy, z - 0.08), m=M("#d8b273", rough=0.8))
            rng = np.random.default_rng(k_ + 3)
            for s in range(9):
                a = rng.uniform(-0.5, 0.5)
                tip = (xx + math.sin(a) * 0.09, yy + rng.uniform(-0.03, 0.03), z - 0.08 - math.cos(a) * 0.16)
                tube([(xx, yy, z - 0.08), tip], 0.004, M("#8a9a5b", rough=0.7))
                for t in (0.45, 0.7, 0.95):
                    p = (xx + (tip[0] - xx) * t, yy + (tip[1] - yy) * t, z - 0.08 + (tip[2] - z + 0.08) * t)
                    sphere(0.022, loc=p, m=M(greens[(s + k_) % 3], rough=0.6, sheen=0.3), scale=(1, 0.8, 1.6))
            for s in range(3):
                sphere(0.014, loc=(xx + (s - 1) * 0.03, yy - 0.03, z - 0.24), m=M("#b9a0e0", rough=0.5), scale=(1, 1, 1.4))
    # 3: 하트 가랜드 (분홍 판 + 늘어진 하트 줄)
    with slot("shelf", 3):
        pm = M("#f5afc2", rough=0.35, coat=0.45)
        def scallop(z):
            for k_ in range(7):
                xx = x0 + 0.06 + k_ * (x1 - x0 - 0.12) / 6
                cyl(0.035, 0.012, loc=(xx, SD - 0.008, z - 0.05), m=M("#fff4f0", rough=0.35, coat=0.4), rot=(PI / 2, 0, 0), bevel=0.004)
        boards(pm, M("#fff4f0", rough=0.35, coat=0.4), bracket="S", edge=scallop)
        z = SH_Z[1] - 0.05
        pts = []
        for k_ in range(13):
            t = k_ / 12
            pts.append((x0 - 0.02 + (x1 - x0 + 0.04) * t, SD - 0.03, z - 0.16 * math.sin(PI * t)))
        tube(pts, 0.004, M("#fff6ea", rough=0.6))
        hc = ["#ef6f8f", "#ffb3c6", "#ff8fa3", "#ffd2dc", "#ef6f8f"]
        for k_ in range(5):
            t = (k_ + 0.5) / 5
            xx = x0 - 0.02 + (x1 - x0 + 0.04) * t
            zz = z - 0.16 * math.sin(PI * t)
            front_slab(heart_pts(0.055), 0.012, M(hc[k_], rough=0.4, coat=0.4, sheen=0.2), (xx, SD - 0.035, zz - 0.05), bevel=0.005)


# =====================================================================
# 식탁 + 의자 두 개
# =====================================================================

def chair(x, y, rotz, seat_m, leg_m, back="spindle", cushion=None, back_m=None, tape_=False, wobble=0.0):
    objs = []
    sw, sd, sh = 0.44, 0.42, 0.46
    objs.append(bx(-sw / 2, sw / 2, -sd / 2, sd / 2, sh - 0.05, sh, seat_m, bevel=0.02))
    for (lx, ly) in ((-0.18, -0.17), (0.18, -0.17), (-0.18, 0.17), (0.18, 0.17)):
        objs.append(cyl(0.022, sh - 0.05, loc=(lx, ly, (sh - 0.05) / 2), m=leg_m, r2=0.016, bevel=0.005))
    bm = back_m or leg_m
    for lx in (-0.18, 0.18):
        objs.append(cyl(0.02, 0.56, loc=(lx, -0.18, sh + 0.26), m=bm, bevel=0.005))
        objs.append(sphere(0.028, loc=(lx, -0.18, sh + 0.555), m=bm))
    if back == "spindle":
        objs.append(bx(-0.2, 0.2, -0.205, -0.155, sh + 0.42, sh + 0.52, bm, bevel=0.02))
        for lx in (-0.09, 0.0, 0.09):
            objs.append(cyl(0.012, 0.36, loc=(lx, -0.18, sh + 0.24), m=bm, bevel=0.003))
    elif back == "round":
        o = torus(0.17, 0.028, loc=(0, -0.18, sh + 0.33), m=bm, rot=(PI / 2, 0, 0)); objs.append(o)
        objs.append(bx(-0.2, 0.2, -0.2, -0.16, sh + 0.08, sh + 0.13, bm, bevel=0.015))
    elif back == "heart":
        o = slab(heart_pts(0.2), 0.035, bm, loc=(0, -0.18, sh + 0.26), rot=(PI / 2, 0, 0), bevel=0.012)
        objs.append(o)
        objs.append(slab(heart_pts(0.1), 0.04, back_m and M("#f39ab0", rough=0.35, coat=0.4) or bm, loc=(0, -0.18, sh + 0.3),
                         rot=(PI / 2, 0, 0), bevel=0.01))
    elif back == "broken":
        objs.append(bx(-0.2, 0.2, -0.205, -0.155, sh + 0.42, sh + 0.52, bm, bevel=0.02))
        objs.append(cyl(0.012, 0.36, loc=(-0.09, -0.18, sh + 0.24), m=bm, bevel=0.003))
        objs.append(cyl(0.012, 0.2, loc=(0.09, -0.18, sh + 0.16), m=bm, bevel=0.003, rot=(0, 0.2, 0)))
    if cushion:
        o = bx(-0.19, 0.19, -0.16, 0.19, sh, sh + 0.05, cushion, bevel=0.025)
        o.modifiers["bevel"].segments = 6
        objs.append(o)
    if tape_:
        objs.append(slab([(-0.12, -0.025), (0.12, -0.025), (0.12, 0.025), (-0.12, 0.025)], 0.004, M("#c9c1a3", rough=0.55),
                         loc=(0.02, 0.02, sh + 0.003), rot=(0, 0, 0.7), bevel=0.001))
        objs.append(slab([(-0.12, -0.025), (0.12, -0.025), (0.12, 0.025), (-0.12, 0.025)], 0.004, M("#c9c1a3", rough=0.55),
                         loc=(0.02, 0.02, sh + 0.005), rot=(0, 0, -0.7), bevel=0.001))
    group(objs, loc=(x, y, 0), rot=(wobble, 0, rotz))


def build_table():
    x0, x1, y0, y1 = TB
    cx, cy = TB_C

    def table(top_m, leg_m, apron_m=None):
        bx(x0, x1, y0, y1, TB_Z - 0.055, TB_Z, top_m, bevel=0.02)
        bx(x0 + 0.08, x1 - 0.08, y0 - 0.08, y1 + 0.08, TB_Z - 0.17, TB_Z - 0.055, apron_m or leg_m, bevel=0.01)
        for (lx, ly) in ((x0 + 0.1, y0 - 0.1), (x1 - 0.1, y0 - 0.1), (x0 + 0.1, y1 + 0.1), (x1 - 0.1, y1 + 0.1)):
            lathe([(0.0, 0.0), (0.028, 0.0), (0.03, 0.02), (0.024, 0.1), (0.04, 0.22), (0.026, 0.34), (0.034, 0.44),
                   (0.045, 0.52), (0.045, TB_Z - 0.17), (0.0, TB_Z - 0.17)], leg_m, loc=(lx, ly, 0))

    def chairs(**kw):
        chair(-1.0, cy + 0.02, -PI / 2 - 0.3, **kw)
        chair(1.0, cy + 0.02, PI / 2 + 0.3, **kw)

    # 0: 회색빛 바랜 나무 식탁, 짝 안 맞는 의자, 테이프 붙은 의자
    with slot("table", 0):
        wm = M("#a8957c", rough=0.6, dirt=("#6d5a44", 0.5, 5), bumpn=0.15, bscale=25)
        table(wm, M("#9a876f", rough=0.6, dirt=("#6d5a44", 0.5, 5)))
        # 컵 자국 얼룩
        torus(0.07, 0.006, loc=(0.42, cy + 0.2, TB_Z + 0.0005), m=M("#7d6a52", rough=0.5), rot=(0, 0, 0)).scale = (1, 1, 0.1)
        # 짧은 다리 밑에 접은 종이
        bx(x1 - 0.16, x1 - 0.04, y1 + 0.04, y1 + 0.16, 0.0, 0.012, M("#e6dcc0", rough=0.7), bevel=0.002)
        chair(-1.0, cy + 0.02, -PI / 2 - 0.3, seat_m=M("#a39079", rough=0.6, dirt=("#6d5a44", 0.5, 5)),
              leg_m=M("#958168", rough=0.6, dirt=("#6d5a44", 0.5, 5)), back="broken", tape_=True)
        chair(1.0, cy + 0.02, PI / 2 + 0.3, seat_m=M("#b8b1a3", rough=0.6, dirt=("#6d5a44", 0.5, 5)),
              leg_m=M("#a8a194", rough=0.6, dirt=("#6d5a44", 0.5, 5)), back="spindle")
    # 1: 깅엄 식탁보 (꿀빛 나무 + 빨간 깅엄 + 흰 의자에 깅엄 방석)
    rgb, h = wood_img("#d9a066", "#a8683a", seed=23)
    honey = IM(mkimg("tb_w1", rgb), 0.6, rough=0.4, coat=0.35)
    g = IM(mkimg("ging_t", gingham("#d93f3f")), 0.22, rough=0.85, sheen=0.5)
    with slot("table", 1):
        table(honey, honey)
        bx(x0 + 0.005, x1 - 0.005, y0 - 0.005, y1 + 0.005, TB_Z, TB_Z + 0.008, g, bevel=0.004)
        skirt(x0, x1, y0, y1, TB_Z + 0.008, 0.24, g, scallop=0.0)
        chairs(seat_m=M("#fff6ea", rough=0.4, coat=0.35), leg_m=M("#fff6ea", rough=0.4, coat=0.35), back="spindle",
               cushion=g)
    # 2: 민트 런너 (밝은 원목 + 가로로 늘어진 민트 런너 + 민트 의자)
    rgb, h = wood_img("#e8c39a", "#c4935f", seed=29)
    oak = IM(mkimg("tb_w2", rgb), 0.6, rough=0.4, coat=0.35)
    n = 256
    u, v = uvgrid(n)
    rr = np.ones((n, n, 3)) * C("#86d3b8")
    band = (np.abs(v - 0.5) > 0.36) & (np.abs(v - 0.5) < 0.42)
    rr[band] = C("#fff6ea")
    rr = rr * (0.95 + 0.05 * np.sin(u * n * PI / 2) ** 2)[..., None]
    runner = IM(mkimg("runner", rr), 0.36, rough=0.85, sheen=0.5)
    with slot("table", 2):
        table(oak, oak)
        ry0, ry1 = cy + 0.18, cy - 0.18
        bx(x0 - 0.0, x1 + 0.0, ry0, ry1, TB_Z, TB_Z + 0.008, runner, bevel=0.003)
        for xe, d in ((x0, -1), (x1, 1)):
            bx(xe - 0.006 * (d < 0) - 0.0, xe + 0.006 * (d > 0), ry0, ry1, TB_Z - 0.2, TB_Z + 0.008, runner, bevel=0.003) \
                if False else None
            # 늘어진 끝
            o = bx(xe + d * 0.006, xe + d * 0.014, ry0, ry1, TB_Z - 0.18, TB_Z + 0.006, runner, bevel=0.003)
            for k_ in range(7):
                yy = ry1 + 0.02 + k_ * (ry0 - ry1 - 0.04) / 6
                cyl(0.007, 0.05, loc=(xe + d * 0.01, yy, TB_Z - 0.205), m=M("#fff6ea", rough=0.9, sheen=0.4), bevel=0)
        chairs(seat_m=M("#86d3b8", rough=0.35, coat=0.45), leg_m=M("#86d3b8", rough=0.35, coat=0.45), back="round",
               cushion=M("#fff6ea", rough=0.85, sheen=0.5))
    # 3: 레이스 원목 (짙은 원목 + 레이스 식탁보 + 크림 하트 의자)
    rgb, h = wood_img("#b9764a", "#844a2a", seed=31)
    cherry = IM(mkimg("tb_w3", rgb), 0.6, rough=0.35, coat=0.45)
    rgbl, al = lace("#fffaf0")
    lm = IM(mkimg("lace_t", rgbl, alpha=al), 0.14, rough=0.75, sheen=0.5, alpha=True)
    with slot("table", 3):
        table(cherry, cherry)
        bx(x0 + 0.16, x1 - 0.16, y0 - 0.0, y1 + 0.0, TB_Z, TB_Z + 0.006, lm, bevel=0.002)
        skirt(x0 + 0.16, x1 - 0.16, y0 + 0.0, y1 - 0.0, TB_Z + 0.006, 0.16, lm, scallop=0.025, amp=0.01)
        chairs(seat_m=M("#fff3e2", rough=0.4, coat=0.35), leg_m=cherry, back="heart", back_m=M("#fff3e2", rough=0.4, coat=0.35),
               cushion=M("#f5afc2", rough=0.85, sheen=0.5))


# =====================================================================
# 펜던트 등 (식탁 위, 높게)
# =====================================================================
LZ = (1.64, 1.98)   # 갓 아래·위


def build_lamp():
    cx, cy = TB_C
    zb, zt = LZ

    def cord(m, z0=zt):
        tube([(cx, cy, 6.5), (cx, cy, z0)], 0.009, m)

    def bulb(power=4.0, col="#fff1c9"):
        sphere(0.06, loc=(cx, cy, zb + 0.06), m=mat(col, rough=0.3, emit=power), scale=(1, 1, 1.15))

    # 0: 찌그러진 회색 양철 갓, 테이프 감긴 줄, 희미한 전구
    with slot("lamp", 0):
        cord(M("#5a534c", rough=0.6))
        m = M("#9c9890", rough=0.45, metal=0.6, dirt=("#7a5a3a", 0.45, 9))
        o = lathe_mod([(0.03, zt), (0.06, zt - 0.02), (0.08, zt - 0.08), (0.2, zb + 0.02), (0.215, zb), (0.2, zb + 0.01),
                   (0.07, zt - 0.09), (0.02, zt - 0.03)],
                  lambda a, z: 1 + 0.06 * math.sin(3 * a) * (zt - z) + 0.04 * math.sin(7 * a + 1), m, loc=(0, 0, 0))
        o.data.transform(__import__("mathutils").Matrix.Translation((0, 0, -zt)))
        o.location = (cx, cy, zt)
        o.rotation_euler = (0.06, 0.04, 0)
        bulb(1.2, "#f1e2b0")
        for dz in (0.3, 0.36):
            cyl(0.016, 0.04, loc=(cx, cy, zt + dz), m=M("#d9cfb2", rough=0.55), bevel=0.004, rot=(0.2, 0, 0))
    # 1: 라탄 돔
    rgb, h = weave("#e2b679", "#9a6532", k=6)
    rt = IM(mkimg("rattan", rgb), 0.24, rough=0.75, height=mkimg("rattan_h", np.dstack([h] * 3), noncolor=True), bump=0.6)
    with slot("lamp", 1):
        cord(M("#c9a46a", rough=0.7))
        prof = [(0.03, zt + 0.02)]
        for k_ in range(1, 13):
            a = k_ / 12 * PI / 2
            prof.append((0.03 + 0.24 * math.sin(a), zt + 0.02 - 0.32 * (1 - math.cos(a))))
        prof += [(0.255, zb - 0.0), (0.24, zb + 0.01)]
        inner = [(r * 0.94, z - 0.005) for (r, z) in reversed(prof[1:])]
        lathe(prof + inner, rt, loc=(cx, cy, 0))
        torus(0.255, 0.014, loc=(cx, cy, zb + 0.0), m=M("#b88a4e", rough=0.7))
        bulb(5.0)
        cyl(0.04, 0.06, loc=(cx, cy, zt + 0.04), m=M("#b88a4e", rough=0.6), bevel=0.01)
    # 2: 법랑 갓 (민트 법랑 + 크림 안쪽 + 남색 테두리)
    with slot("lamp", 2):
        cord(M("#3e3632", rough=0.5))
        outer = [(0.035, zt + 0.02), (0.06, zt), (0.08, zt - 0.08), (0.15, zt - 0.2), (0.26, zb + 0.02), (0.27, zb)]
        inner = [(0.26, zb + 0.005), (0.25, zb + 0.02), (0.14, zt - 0.2), (0.07, zt - 0.08), (0.03, zt - 0.02)]
        lathe(outer, M("#8fd3bd", rough=0.2, coat=0.9), loc=(cx, cy, 0))
        lathe(inner, M("#fff6ea", rough=0.25, coat=0.6, emit=0.0), loc=(cx, cy, -0.004))
        torus(0.268, 0.01, loc=(cx, cy, zb + 0.002), m=M("#2f4a6e", rough=0.25, coat=0.8))
        cyl(0.045, 0.05, loc=(cx, cy, zt + 0.035), m=brass(), bevel=0.012)
        bulb(5.0)
    # 3: 튤립 (분홍 꽃잎 다섯 장 + 잎)
    with slot("lamp", 3):
        cord(M("#7fbf7a", rough=0.5))
        cyl(0.035, 0.06, loc=(cx, cy, zt + 0.02), m=M("#7fbf7a", rough=0.4, coat=0.4), bevel=0.012)
        pms = (M("#f47f9c", rough=0.35, coat=0.5, sheen=0.2), M("#f9b3c4", rough=0.35, coat=0.5, sheen=0.2))
        for k_ in range(6):
            a = 2 * PI * k_ / 6
            r_ = 0.12 if k_ % 2 else 0.135
            o = sphere(1.0, loc=(cx + r_ * math.cos(a), cy + r_ * math.sin(a), (zb + zt) / 2 - 0.03), m=pms[k_ % 2],
                       scale=(0.085, 0.03, 0.19))
            # 바깥으로 기울게 (꽃잎 끝이 아래·바깥)
            o.rotation_euler = (0.0, 0.0, a + PI / 2)
            o.rotation_euler.rotate_axis("X", 0.0)
            o.rotation_mode = "ZYX"; o.rotation_euler = (0.3, 0.0, a + PI / 2)
        sphere(0.12, loc=(cx, cy, zt - 0.06), m=M("#f39ab0", rough=0.35, coat=0.5), scale=(1, 1, 0.7))
        for d in (-1, 1):
            slab([(0, 0), (0.08, 0.03), (0.16, 0.0), (0.08, -0.025)], 0.008, M("#8ccf8a", rough=0.4, coat=0.4),
                 loc=(cx, cy, zt + 0.25 + 0.06 * d), rot=(PI / 2, -0.5 * d, 0 if d > 0 else PI), bevel=0.003)
        bulb(5.0)


# =====================================================================
# 물건 놓는 자리
# =====================================================================

def surfaces():
    def R(x0, x1, y0, y1, z):
        return [(x0, y0, z), (x1, y0, z), (x0, y1, z), (x1, y1, z)]
    S = [
        (R(-0.72, 0.22, -0.10, -0.13, SILL_Z), 0.6, 0.85, "창턱"),
        (R(0.68, 1.19, -0.12, -0.15, SH_Z[1]), 0.4, 0.85, "선반 윗칸"),
        (R(0.68, 1.19, -0.12, -0.15, SH_Z[0]), 0.4, 0.85, "선반 아랫칸"),
        (R(1.66, 2.12, -0.38, -0.46, FR_Z), 0.5, 0.85, "냉장고 위"),
        (R(-2.15, -0.72, -0.22, -0.40, CT_Z), 1.2, 0.95, "조리대 왼쪽 (화구 포함)"),
        (R(0.22, 1.22, -0.22, -0.40, CT_Z), 1.0, 0.95, "조리대 오른쪽"),
        (R(-0.55, 0.55, -2.18, -2.62, TB_Z), 1.5, 0.95, "식탁 위"),
        (R(-2.15, -1.62, -0.95, -1.25, 0.0), 1.0, 1.0, "조리대 앞 바닥"),
        (R(1.62, 2.15, -1.05, -1.3, 0.0), 1.0, 1.0, "냉장고 앞 바닥"),
        (R(-1.72, -1.52, -1.95, -3.7, 0.0), 1.2, 1.05, "왼쪽 바닥"),
        (R(1.52, 1.72, -1.95, -3.7, 0.0), 1.2, 1.05, "오른쪽 바닥"),
        (R(-1.1, 1.1, -3.45, -3.95, 0.0), 1.7, 1.05, "식탁 앞 바닥"),
    ]
    bpy.context.view_layer.update()
    return [rk.surface_line(c, w, s, n) for (c, w, s, n) in S]


# =====================================================================

def build():
    rk.setup()
    build_wall(); build_floor(); build_rug(); build_window(); build_cabinet()
    build_counter(); build_fridge(); build_shelf(); build_table(); build_lamp()
    bpy.context.view_layer.update()


KEY = Vector((-3.6, -4.5, 4.6))   # roomkit.setup()의 key 빛 자리 (그림자 방향 계산용)


def slot_border(sid, margin=0.045):
    """칸(스타일 0~3 전부)의 물체 + 바닥·벽에 지는 그림자 자리를 덮는 굽기 테두리 (0~1, y는 아래부터)."""
    pts = []
    for st in range(4):
        col = bpy.data.collections.get(f"{sid}_{st}")
        if not col:
            continue
        for o in col.objects:
            if o.type != "MESH":
                continue
            for c in o.bound_box:
                p = o.matrix_world @ Vector(c)
                pts.append(p)
                d = p - KEY
                for (ax, plane) in ((2, 0.0), (1, 0.0)):   # 바닥 z=0, 뒷벽 y=0
                    if abs(d[ax]) > 1e-6:
                        t = (plane - p[ax]) / d[ax]
                        if t > 0:
                            q = p + d * t
                            if -2.5 <= q.x <= 2.5 and q.y <= 0.0 and q.z >= 0.0:
                                pts.append(q)
    if not pts:
        return None
    xy = [rk.to_room(p) for p in pts]
    x0 = min(x for x, _ in xy) / 1000 - margin; x1 = max(x for x, _ in xy) / 1000 + margin
    yt = min(y for _, y in xy) / 1350 - margin; yb = max(y for _, y in xy) / 1350 + margin
    return (max(0.0, x0), min(1.0, x1), max(0.0, 1 - yb), min(1.0, 1 - yt))


def finish_png(path, px=36, shadow=0.45):
    """칸 PNG 마무리.
    1) 그림자 받이(벽·바닥)의 그림자는 실제 방(미리보기)보다 훨씬 짙게 나온다 (상자 방의 되비침 빛이 빠지므로).
       그림자만 있는 픽셀(검정, 반투명)의 알파에 shadow를 곱해 미리보기와 비슷하게 맞춘다.
    2) 테두리 굽기 가장자리에 남은 옅은 그림자가 칼같이 끊기지 않게, 테두리 안쪽 px만큼 알파를 0으로 서서히 줄인다.
       화면 끝에 닿은 쪽은 그대로 둔다."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    al = a[..., 3]
    ys, xs = np.nonzero(al > 0)
    if len(xs) == 0:
        bpy.data.images.remove(img); return
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    f = np.ones((h, w), dtype=np.float32)
    cols = np.arange(w)[None, :]; rows = np.arange(h)[:, None]
    if x0 > 0:
        f = np.minimum(f, np.clip((cols - x0) / px, 0, 1))
    if x1 < w - 1:
        f = np.minimum(f, np.clip((x1 - cols) / px, 0, 1))
    if y0 > 0:
        f = np.minimum(f, np.clip((rows - y0) / px, 0, 1))
    if y1 < h - 1:
        f = np.minimum(f, np.clip((y1 - rows) / px, 0, 1))
    f = f * f * (3 - 2 * f)
    shadow_only = (a[..., :3].max(-1) < 6 / 255) & (al < 0.999)
    al = np.where(shadow_only, al * shadow, al)
    a[..., 3] = al * f
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)


def main():
    argv = sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--pct", type=int, default=100)
    ap.add_argument("--styles", default="0,1,2,3")
    ap.add_argument("--finish", default="", help="굽기 없이, 이미 구운 칸 PNG를 마무리만 (그림자 옅게·테두리 다듬기; 한 번만!)")
    a = ap.parse_args(argv)
    if a.finish:
        for sid in a.finish.split(","):
            for st in range(4):
                finish_png(os.path.join(rk.OUT, f"room_{ROOM}_{sid}_{st}.png"))
        return
    build()
    sc = bpy.context.scene
    sc.render.resolution_percentage = a.pct
    only = [s for s in a.only.split(",") if s] or None
    slots = LAYERS
    if not a.preview:
        # 칸마다 그 칸이 보이는 자리만 굽는다 (나머지는 투명) — 같은 기계를 나눠 쓰므로 시간 절약
        for sid in slots:
            if only and sid not in only:
                continue
            b = None if sid in ("wall", "floor") else slot_border(sid)
            sc.render.use_border = b is not None
            sc.render.use_crop_to_border = False
            if b:
                sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b
                print("border", sid, ["%.2f" % v for v in b], flush=True)
            rk.render_room(ROOM, [sid])
            if b:
                for st in range(4):
                    finish_png(os.path.join(rk.OUT, f"room_{ROOM}_{sid}_{st}.png"))
        sc.render.use_border = False
    if not only or a.preview:
        for st in [int(s) for s in a.styles.split(",")]:
            rk.render_preview(ROOM, LAYERS, st, os.path.join(rk.OUT, f"preview_{ROOM}_{st}.png"))
            print("preview", st, flush=True)
    print("layers: " + str(LAYERS).replace("'", '"'))
    for line in surfaces():
        print(line)


if __name__ == "__main__":
    main()
