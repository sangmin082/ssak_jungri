"""우산 5종: 접힌 장우산, 빨간 물방울 우산, 노란 오리 어린이 우산, 투명 버블 우산, 파우치 속 미니 우산."""
import math
import bpy
import bmesh
from kit import (mat, pattern, lathe, cyl, torus, sphere, box, group, tube, slab, loop,
                 puff, settle, _finish)

CREAM = "#fff6ea"
INK = "#2e2320"


def _tops():
    return [o for o in bpy.context.scene.objects if o.parent is None]


def _tilt(deg, back=0.0):
    """지금까지 만든 것 전체를 y축으로 기울이고 바닥에 내려놓는다 (+면 위가 오른쪽으로).
    back: 위를 뒤로 젖히는 각도 (우산 안쪽이 보이게)."""
    g = group(_tops())
    g.rotation_mode = "YXZ"; g.rotation_euler = (-math.radians(back), math.radians(deg), 0)
    settle()


def _grid(rings, m, cap_bottom=False, cap_top=False, subsurf=1, solid=0.0):
    """rings: [[(x,y,z) * n] ...] 아래에서 위로 닫힌 고리들로 면을 만든다."""
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(vr, vr[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bottom:
        bm.faces.new(list(reversed(vr[0])))
    if cap_top:
        bm.faces.new(vr[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("grid"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("grid", me); bpy.context.collection.objects.link(o)
    if solid:
        s = o.modifiers.new("solid", "SOLIDIFY"); s.thickness = solid; s.offset = 0
    return _finish(o, m, subsurf=subsurf)


def _canopy_pt(R, H, a, t, ribs, scallop, z0):
    f = abs(math.cos(ribs * a / 2))            # 살 위 1, 살 사이 0
    th = t * math.pi / 2
    r = R * math.sin(th) * (1 - 0.035 * f * math.sin(th))
    z = z0 + H * math.cos(th) + scallop * (1 - f) ** 1.5 * t ** 6
    return (r * math.cos(a), r * math.sin(a), z)


def canopy(R, H, m, z0, ribs=8, scallop=0.08, tmax=1.0, steps=160, K=28, solid=0.02):
    rings = []
    for k in range(K, 0, -1):          # 가장자리(아래)에서 꼭대기로
        t = tmax * k / K
        rings.append([_canopy_pt(R, H, 2 * math.pi * i / steps, t, ribs, scallop, z0) for i in range(steps)])
    rings.append([_canopy_pt(R, H, 2 * math.pi * i / steps, 0.004, ribs, scallop, z0) for i in range(steps)])
    o = _grid(rings, m, cap_top=True, solid=solid)
    hem = [_canopy_pt(R, H, 2 * math.pi * i / steps, tmax, ribs, scallop, z0) for i in range(0, steps, 2)]
    tips = [_canopy_pt(R, H, 2 * math.pi * (i + 0.5) / ribs * 1 + math.pi / ribs * 0, tmax, ribs, 0, z0)
            for i in range(ribs)]
    tips = [_canopy_pt(R, H, (2 * i) * math.pi / ribs, tmax, ribs, scallop, z0) for i in range(ribs)]
    return o, hem, tips


def j_handle(m, top=0.36, r=0.045, x=0.17, flip=1):
    tube([(0, 0, top), (0, 0, 0.16), (0, 0, 0.06), (flip * x * 0.45, 0, -0.01),
          (flip * x, 0, 0.04), (flip * x * 1.05, 0, 0.12)], r, m)


def v1():  # 접힌 장우산 (하늘색, 분홍 끈)
    blue = mat("#7db8f0", rough=0.6, sheen=0.4, coat=0.15)
    steps = 96
    rings = []
    z0, L = 0.46, 1.08
    for k in range(25):
        t = k / 24
        base = 0.23 * (t / 0.22) ** 0.6 if t < 0.22 else 0.23 * (1 - (t - 0.22) / 0.78) ** 0.85
        base = max(base, 0.012) if k else 0.05
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            rr = base * (1 + 0.16 * math.cos(6 * a + 2.5 * t))
            ring.append((rr * math.cos(a), rr * math.sin(a), z0 + L * t))
        rings.append(ring)
    _grid(rings, blue, cap_bottom=True, cap_top=True)
    cyl(0.03, 0.2, loc=(0, 0, z0 + L + 0.08), m=mat("#ffd36e", rough=0.3, coat=0.5), bevel=0.012)
    cyl(0.032, 0.2, loc=(0, 0, z0 - 0.06), m=mat("#ddd6c8", rough=0.3, metal=0.8), bevel=0.01)
    j_handle(mat("#c98b5e", rough=0.45, coat=0.4), top=z0 - 0.12, r=0.055, x=0.2)
    # 분홍 끈 + 단추
    zb = z0 + 0.5
    cyl(0.2, 0.12, loc=(0, 0, zb), m=mat("#ff9fbc", rough=0.55, sheen=0.4), bevel=0.03)
    cyl(0.05, 0.035, loc=(0.07, -0.19, zb), m=mat("#ffd36e", rough=0.3, coat=0.6), rot=(math.pi / 2, 0, 0), bevel=0.012)
    _tilt(34)


def _open(R, H, zc, cm, ribs=8, scallop=0.08, tip_m=None, shaft_m=None, tmax=1.0, solid=0.02, spokes=True):
    o, hem, tips = canopy(R, H, cm, zc, ribs=ribs, scallop=scallop, tmax=tmax, solid=solid)
    if spokes:
        for p in tips:
            tube([(0, 0, zc + H - 0.04), (p[0] * 0.5, p[1] * 0.5, (zc + H + p[2]) / 2 - 0.02), (p[0] * 0.97, p[1] * 0.97, p[2] - 0.01)],
                 0.009, mat("#cfc6b8", rough=0.3, metal=0.7))
            tube([(0, 0, zc + 0.12), (p[0] * 0.45, p[1] * 0.45, (zc + H + p[2]) / 2 - 0.03)], 0.007,
                 mat("#cfc6b8", rough=0.3, metal=0.7))
    for p in tips:
        sphere(0.028, loc=p, m=tip_m or mat(CREAM, rough=0.3, coat=0.5))
    cyl(0.03, 0.12, loc=(0, 0, zc + H + 0.06), m=mat("#ffd36e", rough=0.3, coat=0.6), bevel=0.012)
    sphere(0.045, loc=(0, 0, zc + H + 0.13), m=mat("#ffd36e", rough=0.3, coat=0.6))
    cyl(0.022, zc + H - 0.3, loc=(0, 0, (zc + H) / 2 + 0.15), m=shaft_m or mat("#ddd6c8", rough=0.3, metal=0.7), bevel=0)
    return hem


def v2():  # 빨간 물방울무늬 우산
    red = pattern("#f2655f", "#fff4e2", "dots", scale=5.5, rough=0.45, coat=0.3)
    _open(0.78, 0.5, 0.8, red)
    j_handle(mat("#a0694a", rough=0.45, coat=0.4), top=0.4, r=0.055, x=0.2)
    _tilt(8, back=22)


def v3():  # 노란 오리 어린이 우산
    yellow = mat("#ffc21e", rough=0.4, coat=0.4)
    hem = _open(0.72, 0.46, 0.86, yellow, scallop=0.1, tip_m=mat("#ff9f5a", rough=0.3, coat=0.5))
    loop(hem[::2], 0.022, mat(CREAM, rough=0.4, coat=0.3))
    # 손잡이: 오리 머리
    duck = mat("#ffe27a", rough=0.35, coat=0.4)
    sphere(0.19, loc=(0, 0, 0.19), m=duck, scale=(1, 0.95, 0.95))
    sphere(0.075, loc=(0, -0.2, 0.15), m=mat("#ff9f5a", rough=0.3, coat=0.5), scale=(1.3, 0.8, 0.45))
    for x in (-0.075, 0.075):
        sphere(0.025, loc=(x, -0.165, 0.25), m=mat(INK, rough=0.2))
        sphere(0.03, loc=(x * 1.55, -0.14, 0.17), m=mat("#ffa3a3", rough=0.6), scale=(1, 0.4, 0.7))
    tube([(0, 0, 0.36), (0.02, 0, 0.42), (0.06, 0, 0.43)], 0.014, duck)
    _tilt(-10, back=22)


def v4():  # 투명 버블 우산
    glass = mat("#d4ecff", rough=0.1, coat=1.0, name="bubble")
    glass.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.38
    R, H, zc = 0.58, 0.56, 0.78
    hem = _open(R, H, zc, glass, ribs=8, scallop=0.0, tmax=1.08, solid=0.012, spokes=False,
                tip_m=mat("#ff9fbc", rough=0.3, coat=0.5), shaft_m=mat("#e7e0d4", rough=0.3, metal=0.6))
    rib = mat("#9fcbe8", rough=0.3, coat=0.4)
    for i in range(8):
        a = 2 * math.pi * i / 8
        tube([_canopy_pt(R * 1.01, H * 1.01, a, t / 10 * 1.08, 8, 0, zc) for t in range(1, 11)], 0.008, rib)
    loop(hem[::2], 0.024, mat("#ff9fbc", rough=0.35, coat=0.4))
    j_handle(mat("#ff9fbc", rough=0.35, coat=0.5), top=0.34, r=0.05, x=-0.2, flip=-1)
    drop = mat("#6fb2f0", rough=0.1, coat=0.8)
    for a, t, s in ((-125, 0.6, 1.5), (-60, 0.85, 1.2)):
        p = _canopy_pt(R * 1.03, H * 1.03, math.radians(a), t, 8, 0, zc)
        o = lathe([(0, 0), (0.035, 0.01), (0.045, 0.04), (0.03, 0.08), (0.0, 0.11)], drop)
        o.scale = (s, s * 0.6, s); o.location = p
        o.rotation_euler = (math.radians(-60), 0, math.radians(a + 90))
    _tilt(8, back=10)


def v5():  # 파우치에 든 미니 우산
    mint = mat("#8fd6b8", rough=0.75, sheen=0.5)
    puff(0.66, 0.72, 0.46, mint, loc=(0, 0, 0.36), rot=(math.pi / 2, 0, 0), pinch=0.05)
    # 파우치 입구 테
    torus(0.2, 0.035, loc=(0, 0, 0.68), m=mat("#6fbb98", rough=0.7, sheen=0.5))
    # 접힌 우산 몸통 (연보라 주름)
    lilac = mat("#c3a4ff", rough=0.6, sheen=0.4)
    steps, rings = 72, []
    for k in range(9):
        t = k / 8
        base = 0.15 * (1 - 0.25 * t)
        rings.append([((base * (1 + 0.14 * math.cos(6 * a))) * math.cos(a),
                       (base * (1 + 0.14 * math.cos(6 * a))) * math.sin(a), 0.6 + 0.34 * t)
                      for a in (2 * math.pi * i / steps for i in range(steps))])
    _grid(rings, lilac, cap_bottom=True, cap_top=True)
    # 빨간 손잡이 + 끈 고리
    red = mat("#ff7f7f", rough=0.3, coat=0.6)
    cyl(0.1, 0.34, loc=(0, 0, 1.1), m=red, bevel=0.06)
    tube([(0, 0, 1.24), (0.1, 0, 1.4), (0.25, 0, 1.38), (0.24, 0, 1.24), (0.08, 0, 1.2)], 0.02,
         mat("#a98ae8", rough=0.6, sheen=0.4))
    # 앞면 우산 그림 (작은 반원 + 손잡이)
    ic = mat(CREAM, rough=0.4)
    half = [(0.13 * math.cos(math.pi * i / 16), 0.13 * math.sin(math.pi * i / 16)) for i in range(17)]
    slab(half, 0.02, ic, loc=(0, -0.235, 0.4), rot=(math.pi / 2, 0, 0), bevel=0.006)
    tube([(0, -0.24, 0.4), (0, -0.24, 0.26), (0.03, -0.24, 0.23), (0.055, -0.24, 0.26)], 0.012, ic)
    _tilt(-16)
