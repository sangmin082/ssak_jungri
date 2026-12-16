"""신발 5종: 운동화, 물방울 장화, 별 하이탑, 로퍼, 리본 플랫슈즈. 앞코는 -x, 세운 뒤 돌려 앞코가 카메라 쪽."""
import math
from mathutils import Vector
from kit import mat, pattern, metablob, slab, sphere, torus, tube, box, cyl, lathe, group, star_pts, rrect

TURN = 0.55   # 앞코를 카메라 쪽으로


def ell(c, ax, neg=False, rot=None, stiff=2.0):
    m = max(ax)
    d = dict(co=c, r=m / 0.573, size=tuple(a / m for a in ax), neg=neg, stiff=stiff)
    if rot:
        d["rot"] = rot
    return d


def sole_pts(L=0.56, W=0.2, n=48, xoff=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = L * math.cos(t)
        k = 1 - 0.16 * math.exp(-((x - 0.08) / 0.16) ** 2) - 0.08 * max(0.0, x / L) ** 2
        y = W * math.sin(t) * k * (1.06 if x < 0 else 1.0)
        pts.append((x + xoff, y))
    return pts


def sole(m, h=0.12, L=0.5, W=0.175, z0=0.0, bevel=0.035, stripe=None):
    parts = [slab(sole_pts(L, W), h, m, loc=(0, 0, z0 + h / 2), bevel=bevel)]
    if stripe:
        parts.append(slab(sole_pts(L + 0.006, W + 0.006), h * 0.22, stripe, loc=(0, 0, z0 + h * 0.55), bevel=0.008))
    return parts


def line_inside(o, c, ax, m_idx, k=1.12):
    """파낸 자리(발 들어가는 곳) 안쪽 면을 안감 재질로."""
    for p in o.data.polygons:
        q = p.center
        if sum(((q[i] - c[i]) / (ax[i] * k)) ** 2 for i in range(3)) < 1.0 and p.normal.z > -0.2:
            p.material_index = m_idx


def top_at(o, x, y, z=3.0):
    ok, loc, nor, _ = o.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)))
    return loc if ok else None


def side_at(o, x, z, y=-3.0):
    ok, loc, nor, _ = o.ray_cast(Vector((x, y, z)), Vector((0, 1, 0)))
    return (loc, nor) if ok else (None, None)


def upper(elems, m, carve=None, lining=None, collar=None, collar_r=0.03):
    """메타볼 갑피. carve=(가운데, 반지름3)으로 발 넣는 구멍을 불리언으로 파고, 안쪽은 lining, 테두리는 둥근 깃."""
    import bpy
    from kit import loop
    o = metablob(elems, m, res=0.012)
    if not carve:
        return o
    c, ax = carve
    cut = sphere(1.0, loc=c, scale=ax)
    bo = o.modifiers.new("cut", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = cut; bo.solver = "EXACT"
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(cut)
    if lining:
        o.data.materials.append(lining)
        line_inside(o, c, ax, 1, k=1.02)
    # 테두리: 파낸 면 위 가장자리 점을 각도별로 모아 고리
    rim = {}
    for v in o.data.vertices:
        q = v.co
        d = sum(((q[i] - c[i]) / ax[i]) ** 2 for i in range(3))
        if abs(d - 1) < 0.06:
            a = int((math.atan2((q.y - c[1]) / ax[1], (q.x - c[0]) / ax[0]) + math.pi) / (2 * math.pi) * 36) % 36
            if a not in rim or q.z > rim[a].z:
                rim[a] = q.copy()
    pts = [rim[k] for k in sorted(rim)]
    ring = None
    if len(pts) > 8:
        ring = loop([tuple(p) for p in pts], collar_r, collar or m)
    return o


def laces(o, xs, m, r=0.022, half=0.11):
    out = []
    for x in xs:
        pts = []
        for y in (-half, -half / 2, 0, half / 2, half):
            h = top_at(o, x, y)
            if h:
                pts.append((h.x, h.y, h.z + r * 0.6))
        if len(pts) >= 3:
            out.append(tube(pts, r, m))
    return out


def decal(o, pts2d, x, z, m, depth=0.03, angle=0.0, bevel=0.01):
    loc, nor = side_at(o, x, z)
    yaw = math.atan2(nor.x, -nor.y) if nor else 0.0
    return slab(pts2d, depth, m, loc=(loc.x, loc.y + 0.004, loc.z), rot=(math.pi / 2, angle, -yaw * 0.8), bevel=bevel)


def _bow(loc, m, s=1.0):
    parts = []
    for sx in (-1, 1):
        parts.append(sphere(0.085 * s, loc=(0, sx * 0.08 * s, 0.01 * s), m=m, scale=(0.5, 1.1, 0.7)))
        parts[-1].rotation_euler = (-sx * 0.35, 0, 0)
    parts.append(sphere(0.042 * s, loc=(0, 0, 0.0), m=m))
    return group(parts, loc=loc)


def v1():  # 분홍 줄 하얀 운동화
    cream = mat("#fff4e6", rough=0.45, coat=0.3)
    pink = mat("#ff5f8f", rough=0.4, coat=0.4)
    parts = sole(mat("#fff0e0", rough=0.5, coat=0.2), stripe=pink)
    carve = ((0.24, 0, 0.52), (0.19, 0.12, 0.2))
    o = upper([ell((-0.24, 0, 0.16), (0.27, 0.17, 0.13)), ell((0.0, 0, 0.2), (0.27, 0.175, 0.2)),
               ell((0.26, 0, 0.24), (0.21, 0.165, 0.22))], cream, carve, mat("#ffb3c6", rough=0.7), pink)
    parts.append(o)
    parts.append(sphere(0.09, loc=(0.06, 0, 0.40), m=cream, scale=(1.3, 0.85, 0.45)))
    parts[-1].rotation_euler = (0, -0.5, 0)
    parts += laces(o, (-0.19, -0.10, -0.01), pink, r=0.022, half=0.12)
    for x in (0.05, 0.16):
        parts.append(decal(o, rrect(0.24, 0.06, 0.03), x, 0.2, pink, angle=-1.0))
    group(parts, rot=(0, 0, TURN))


def v2():  # 빨간 물방울 장화
    dots = pattern("#e8323f", "#fff4e6", "dots", scale=11, rough=0.25, coat=0.7)
    parts = sole(mat("#7a4a32", rough=0.6), h=0.09, L=0.44, W=0.165)
    parts[0].location.x = -0.03
    shaft = lathe([(0, 0.08), (0.185, 0.08), (0.20, 0.3), (0.19, 0.84), (0.205, 0.86), (0.19, 0.885), (0.165, 0.87), (0.165, 0.80), (0, 0.80)], dots)
    shaft.location = (0.15, 0, 0); shaft.scale = (1.0, 0.88, 1.0)
    parts.append(shaft)
    parts.append(cyl(0.16, 0.02, loc=(0.15, 0, 0.80), m=mat("#8f1f2a", rough=0.6), bevel=0))
    parts[-1].scale = (1, 0.88, 1)
    o = upper([ell((-0.22, 0, 0.15), (0.24, 0.165, 0.14)), ell((0.06, 0, 0.2), (0.25, 0.175, 0.19)), ell((0.15, 0, 0.3), (0.2, 0.17, 0.25))], dots)
    parts.append(o)
    parts.append(torus(0.06, 0.02, loc=(0.36, 0, 0.84), m=mat("#e8323f", rough=0.25, coat=0.7), rot=(math.pi / 2, 0, 0)))
    group(parts, rot=(0, 0, TURN))


def v3():  # 별 노란 하이탑
    yel = mat("#ffc21a", rough=0.45, coat=0.3)
    cream = mat("#fff4e6", rough=0.45, coat=0.3)
    parts = sole(cream, h=0.13, stripe=mat("#ff5a5a", rough=0.4))
    carve = ((0.25, 0, 0.78), (0.16, 0.115, 0.2))
    o = upper([ell((-0.24, 0, 0.16), (0.27, 0.17, 0.13)), ell((0.0, 0, 0.22), (0.27, 0.175, 0.2)),
               ell((0.24, 0, 0.36), (0.2, 0.165, 0.36))], yel, carve, mat("#e09000", rough=0.7), cream)
    parts.append(o)
    parts.append(sphere(0.2, loc=(-0.33, 0, 0.15), m=cream, scale=(0.95, 0.9, 0.66)))
    parts += laces(o, (-0.14, -0.04, 0.06, 0.15), cream, r=0.022, half=0.12)
    parts.append(decal(o, star_pts(0.11, 0.48), 0.25, 0.47, cream, depth=0.035, bevel=0.012))
    group(parts, rot=(0, 0, TURN))


def v4():  # 갈색 로퍼
    brown = mat("#a85a2a", rough=0.3, coat=0.6)
    dark = mat("#5a3222", rough=0.45, coat=0.3)
    parts = sole(dark, h=0.07)
    parts.append(slab(rrect(0.18, 0.28, 0.07), 0.09, dark, loc=(0.36, 0, 0.045), bevel=0.02))
    carve = ((0.2, 0, 0.36), (0.25, 0.125, 0.16))
    o = upper([ell((-0.24, 0, 0.14), (0.27, 0.17, 0.13)), ell((0.0, 0, 0.17), (0.27, 0.172, 0.16)),
               ell((0.26, 0, 0.18), (0.21, 0.162, 0.15))], brown, carve, mat("#e8c39a", rough=0.6), dark, 0.025)
    parts.append(o)
    # 새들 띠
    pts = []
    for y in [i / 8 * 0.28 - 0.14 for i in range(9)]:
        h = top_at(o, -0.06, y)
        if h:
            pts.append((h.x, h.y, h.z + 0.005))
    parts.append(tube(pts, 0.04, dark))
    parts.append(box((0.03, 0.1, 0.02), loc=(pts[len(pts) // 2][0], 0, pts[len(pts) // 2][2] + 0.03), m=mat("#2e2320", rough=0.5), bevel=0.008))
    group(parts, rot=(0, 0, TURN))


def v5():  # 리본 민트 플랫슈즈
    mint = mat("#2fcf9f", rough=0.35, coat=0.5)
    parts = sole(mat("#fff0e0", rough=0.5), h=0.05)
    carve = ((0.12, 0, 0.22), (0.33, 0.135, 0.14))
    o = upper([ell((-0.24, 0, 0.11), (0.27, 0.172, 0.13)), ell((0.18, 0, 0.1), (0.28, 0.162, 0.12))], mint, carve, mat("#ffc2d2", rough=0.6), None, 0.022)
    parts.append(o)
    h = top_at(o, -0.25, 0)
    parts.append(_bow((h.x, 0, h.z + 0.02), mat("#ff5f8f", rough=0.4, coat=0.4), s=1.3))
    group(parts, rot=(0, 0, TURN))
