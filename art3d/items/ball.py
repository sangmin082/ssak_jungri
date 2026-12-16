"""공 5종: 축구공, 농구공, 비치볼, 테니스공, 털실 뭉치."""
import math, random
import bpy, bmesh
import numpy as np
from kit import mat, sphere, torus, cyl, tube, group

R = 0.45


def _ico(sub=6):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    return bm


def _painted_ball(classify, mats, groove=0.018, rot=(0, 0, 0), r=R):
    """구의 꼭짓점마다 classify(p[N,3]) -> (면 번호용 값, 솔기 0~1)로 칠하고 솔기는 살짝 파낸다."""
    bm = _ico(6)
    bm.verts.ensure_lookup_table()
    P = np.array([v.co[:] for v in bm.verts])
    P /= np.linalg.norm(P, axis=1, keepdims=True)
    cls, seam = classify(P)
    for v, p, s in zip(bm.verts, P, seam):
        v.co = tuple(p * r * (1 - groove * s))
    for f in bm.faces:
        idx = [v.index for v in f.verts]
        sm = np.mean(seam[idx])
        f.material_index = len(mats) - 1 if sm > 0.5 else int(np.bincount(cls[idx]).argmax())
    me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("ball", me); bpy.context.collection.objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    o.location = (0, 0, r); o.rotation_euler = rot
    return o


def _soccer_faces():
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bmesh.ops.bevel(bm, geom=list(bm.verts), offset=33.3333, offset_type="PERCENT", segments=1, affect="VERTICES")
    out = []
    for f in bm.faces:
        n = f.normal.copy(); n.normalize()
        d = f.calc_center_median().dot(n)
        out.append((n[:], d, len(f.verts)))
    bm.free()
    return out


def v1():  # 축구공
    faces = _soccer_faces()
    N = np.array([f[0] for f in faces]); D = np.array([f[1] for f in faces]); K = np.array([f[2] for f in faces])
    def cl(P):
        s = (P @ N.T) / D
        o = np.sort(s, axis=1)
        best = np.argmax(s, axis=1)
        gap = (o[:, -1] - o[:, -2]) / o[:, -1]
        seam = np.clip(1 - gap / 0.012, 0, 1)
        return (K[best] == 5).astype(int), seam
    _painted_ball(cl, [mat("#fff4e6", rough=0.35, coat=0.5), mat("#2f2a3a", rough=0.35, coat=0.5),
                       mat("#cfc3b6", rough=0.6)], groove=0.012, rot=(0.35, 0.2, 0.5))


def v2():  # 농구공
    def cl(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        c = math.cos(math.radians(48))
        d = np.minimum.reduce([np.abs(x), np.abs(z), np.abs(np.abs(x) - c) * 1.3])
        seam = np.clip(1 - (d - 0.012) / 0.012, 0, 1)
        return np.zeros(len(P), int), seam
    _painted_ball(cl, [mat("#f2741f", rough=0.6, coat=0.15), mat("#3a2422", rough=0.5)], groove=0.02, rot=(0.25, 0, -0.45))


def v3():  # 비치볼
    cols = ["#ff4d5e", "#fff4e6", "#ffc928", "#2f9df0", "#fff4e6", "#33cc95"]
    mats = [mat(c, rough=0.25, coat=0.7) for c in cols] + [mat("#fff4e6", rough=0.25, coat=0.7)]
    def cl(P):
        a = (np.arctan2(P[:, 1], P[:, 0]) + math.pi) / (2 * math.pi)
        c = (a * 6).astype(int) % 6
        seam = (np.abs(P[:, 2]) > 0.93).astype(float)   # 양 끝 흰 뚜껑
        return c, seam
    o = _painted_ball(cl, mats, groove=0.0, rot=(0.75, 0, 0.3))
    cap = cyl(0.07, 0.04, loc=(0, 0, R + 0.005), m=mat("#fff4e6", rough=0.3, coat=0.6), bevel=0.015)
    cap.parent = o; cap.location = (0, 0, R)


def v4():  # 테니스공
    a, b = 0.6, 0.4
    c = 2 * math.sqrt(a * b)
    t = np.linspace(0, 2 * math.pi, 400)
    C = np.stack([a * np.cos(t) + b * np.cos(3 * t), a * np.sin(t) - b * np.sin(3 * t), c * np.sin(2 * t)], 1)
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    def cl(P):
        d = np.full(len(P), 9.0)
        for i in range(0, len(C), 50):
            d = np.minimum(d, np.min(np.linalg.norm(P[:, None, :] - C[None, i:i + 50, :], axis=2), axis=1))
        seam = np.clip(1 - (d - 0.03) / 0.012, 0, 1)
        return np.zeros(len(P), int), seam
    _painted_ball(cl, [mat("#c4e021", rough=0.95, sheen=0.35), mat("#fff4e6", rough=0.6)], groove=-0.008, rot=(0.5, 0.3, 0.4))


def v5():  # 뜨개바늘 꽂은 분홍 털실 뭉치
    rnd = random.Random(7)
    pink = mat("#f2608f", rough=0.85, sheen=0.25)
    pink2 = mat("#f7779f", rough=0.85, sheen=0.25)
    r = 0.40
    sphere(r - 0.02, loc=(0, 0, r), m=pink)
    for i in range(22):
        rot = (rnd.uniform(0, math.pi), rnd.uniform(0, math.pi), rnd.uniform(0, math.pi))
        torus(r - 0.005, 0.03, loc=(0, 0, r), m=pink if i % 2 else pink2, rot=rot)
    # 풀린 실
    tube([(0.25, -0.30, 0.05), (0.40, -0.42, 0.03), (0.62, -0.38, 0.03), (0.70, -0.22, 0.03), (0.60, -0.12, 0.03)], 0.028, pink)
    # 뜨개바늘
    wood = mat("#d9a56a", rough=0.45, coat=0.3)
    knob = mat("#45c4a8", rough=0.3, coat=0.6)
    for ang, y in ((0.55, -0.05), (-0.45, 0.05)):
        d = (math.sin(ang), 0, math.cos(ang))
        base = (0, y, r + 0.05)
        p0 = tuple(base[k] - d[k] * 0.35 for k in range(3)); p1 = tuple(base[k] + d[k] * 0.55 for k in range(3))
        cyl(0.022, 0.9, loc=tuple((p0[k] + p1[k]) / 2 for k in range(3)), m=wood, rot=(0, ang, 0), bevel=0.008)
        sphere(0.05, loc=p1, m=knob)
