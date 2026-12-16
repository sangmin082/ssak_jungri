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


def _vcol_mat(rough=0.4, coat=0.4, sheen=0.0):
    """꼭짓점 색(col)을 그대로 쓰는 재질."""
    m = bpy.data.materials.new("vcol"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    return m


def _painted_ball(classify, cols, seam_col, groove=0.018, rot=(0, 0, 0), r=R, sub=7, **mk):
    """구의 꼭짓점마다 classify(P) -> (색 번호, 솔기 0~1)로 칠하고(꼭짓점 색, 부드러운 경계) 솔기는 살짝 파낸다."""
    from kit import hexcol
    bm = _ico(sub)
    me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free()
    n = len(me.vertices)
    P = np.empty(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(n, 3)
    P /= np.linalg.norm(P, axis=1, keepdims=True)
    cls, seam = classify(P)
    C = np.array([hexcol(c) for c in cols])[cls]
    S = np.array(hexcol(seam_col))
    C = C * (1 - seam[:, None]) + S[None, :] * seam[:, None]
    me.vertices.foreach_set("co", (P * r * (1 - groove * seam)[:, None]).ravel())
    at = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", C.ravel())
    o = bpy.data.objects.new("ball", me); bpy.context.collection.objects.link(o)
    o.data.materials.append(_vcol_mat(**mk))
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
        seam = np.clip(1 - (gap - 0.004) / 0.006, 0, 1)
        return (K[best] == 5).astype(int), seam
    _painted_ball(cl, ["#fff4e6", "#2e2838"], "#b9aea4", groove=0.012, rot=(0.35, 0.2, 0.5), rough=0.35, coat=0.5)


def v2():  # 농구공
    def cl(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        c = math.cos(math.radians(48))
        d = np.minimum.reduce([np.abs(x), np.abs(z), np.abs(np.abs(x) - c) * 1.3])
        seam = np.clip(1 - (d - 0.016) / 0.006, 0, 1)
        return np.zeros(len(P), int), seam
    _painted_ball(cl, ["#f2600c"], "#3a2422", groove=0.02, rot=(0.25, 0, -0.45), rough=0.6, coat=0.15)


def v3():  # 비치볼
    cols = ["#ff3048", "#fff4e6", "#ffbf0f", "#1f8ff0", "#fff4e6", "#1fc488"]
    mats = [mat(c, rough=0.22, coat=0.7) for c in cols]
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=48, radius=R)
    for f in bm.faces:
        c = f.calc_center_median()
        if abs(c.z) > R * 0.94:
            f.material_index = 1
        else:
            a = (math.atan2(c.y, c.x) + math.pi) / (2 * math.pi)
            f.material_index = int(a * 6) % 6
    me = bpy.data.meshes.new("beach"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("beach", me); bpy.context.collection.objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    o.location = (0, 0, R); o.rotation_euler = (0.75, 0, 0.3)
    cap = cyl(0.06, 0.04, m=mats[1], bevel=0.015)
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
        seam = np.clip(1 - (d - 0.028) / 0.008, 0, 1)
        return np.zeros(len(P), int), seam
    _painted_ball(cl, ["#b4d800"], "#fff4e6", groove=-0.006, rot=(0.5, 0.3, 0.4), rough=0.95, sheen=0.25)


def v5():  # 뜨개바늘 꽂은 분홍 털실 뭉치
    rnd = random.Random(7)
    pink = mat("#f2608f", rough=0.85, sheen=0.25)
    pink2 = mat("#f7779f", rough=0.85, sheen=0.25)
    r = 0.40
    sphere(r - 0.02, loc=(0, 0, r), m=pink)
    for i in range(46):
        rot = (rnd.uniform(0, math.pi), rnd.uniform(0, math.pi), rnd.uniform(0, math.pi))
        torus(r - 0.012 + 0.012 * (i / 46), 0.024, loc=(0, 0, r), m=pink if i % 2 else pink2, rot=rot)
    # 풀린 실
    tube([(0.25, -0.30, 0.05), (0.40, -0.42, 0.03), (0.62, -0.38, 0.03), (0.70, -0.22, 0.03), (0.60, -0.12, 0.03)], 0.028, pink)
    # 뜨개바늘
    wood = mat("#d9a56a", rough=0.45, coat=0.3)
    knob = mat("#45c4a8", rough=0.3, coat=0.6)
    for ang, y in ((0.55, -0.05), (-0.45, 0.05)):
        d = (math.sin(ang), 0, math.cos(ang))
        base = (0, y, r + 0.05)
        p0 = tuple(base[k] - d[k] * 0.43 for k in range(3)); p1 = tuple(base[k] + d[k] * 0.72 for k in range(3))
        cyl(0.028, 1.15, loc=tuple((p0[k] + p1[k]) / 2 for k in range(3)), m=wood, rot=(0, ang, 0), bevel=0.008)
        sphere(0.065, loc=p1, m=knob)
