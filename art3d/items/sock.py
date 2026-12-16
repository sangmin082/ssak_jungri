"""양말 5종 — 납작한 천 관(다리·발)을 세워 정면을 보게 한다. 줄·뒤꿈치·발끝은 관을 따라 칠한다."""
import math
import bpy
from mathutils import Vector
from kit import mat, hexcol, sphere, cyl, slab, lathe_mod, group, heart_pts, settle, _finish

FLAT = 0.58          # 앞뒤로 눌린 정도
PATH = [(0, 0, 1.0), (0, 0, 0.62), (0.0, 0, 0.30), (0.08, 0, 0.14), (0.30, 0, 0.13), (0.50, 0, 0.14)]


def _curve(pts, r, radii):
    cu = bpy.data.curves.new("sock", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 8; cu.use_fill_caps = True; cu.resolution_u = 16
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1); sp.points[i].radius = radii[i]
    sp.order_u = 4; sp.use_endpoint_u = True
    o = bpy.data.objects.new("sock", cu); bpy.context.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    cu.bevel_depth = 0
    dg = bpy.context.evaluated_depsgraph_get()
    line = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    cen = [v.co.copy() for v in line.vertices]
    return me, cen


def sock_mat(body, heel, ink=None, kind=None, scale=10.0):
    """body 바탕 + (줄/물방울 ink) + 뒤꿈치·발끝(heel). 'zone'·'s' 속성을 읽는다."""
    m = bpy.data.materials.new("sockm"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Sheen Weight"].default_value = 0.2
    col = N.new("ShaderNodeRGB"); col.outputs[0].default_value = hexcol(body)
    cur = col.outputs[0]
    if kind:
        if kind == "stripes":
            a = N.new("ShaderNodeAttribute"); a.attribute_name = "s"
            k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = scale
            sn = N.new("ShaderNodeMath"); sn.operation = "SINE"
            g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.0
            L.new(a.outputs["Fac"], k.inputs[0]); L.new(k.outputs[0], sn.inputs[0]); L.new(sn.outputs[0], g.inputs[0])
        else:
            tc = N.new("ShaderNodeTexCoord")
            vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale
            vo.inputs["Randomness"].default_value = 0.0
            L.new(tc.outputs["Object"], vo.inputs["Vector"])
            g = N.new("ShaderNodeMath"); g.operation = "LESS_THAN"; g.inputs[1].default_value = 0.3
            L.new(vo.outputs["Distance"], g.inputs[0])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[7].default_value = hexcol(ink)
        L.new(g.outputs[0], mx.inputs[0]); L.new(cur, mx.inputs[6]); cur = mx.outputs[2]
    z = N.new("ShaderNodeAttribute"); z.attribute_name = "zone"
    zg = N.new("ShaderNodeMath"); zg.operation = "GREATER_THAN"; zg.inputs[1].default_value = 0.5
    L.new(z.outputs["Fac"], zg.inputs[0])
    mz = N.new("ShaderNodeMix"); mz.data_type = "RGBA"; mz.inputs[7].default_value = hexcol(heel)
    L.new(zg.outputs[0], mz.inputs[0]); L.new(cur, mz.inputs[6])
    L.new(mz.outputs[2], b.inputs["Base Color"])
    return m


def sock(m, r=0.165, path=PATH, heel=True, toe=True, loc=(0, 0, 0)):
    """다리+발 관 하나. 발끝은 둥글게 막는다. 반환: [몸, 발끝 공], 위쪽 끝 높이"""
    radii = [1.0, 1.0, 1.02, 1.04, 0.98, 0.92]
    me, cen = _curve(path, r, radii)
    acc = [0.0]
    for a, b in zip(cen, cen[1:]):
        acc.append(acc[-1] + (b - a).length)
    total = acc[-1]
    s_attr = me.attributes.new("s", "FLOAT", "POINT")
    z_attr = me.attributes.new("zone", "FLOAT", "POINT")
    hp = Vector((path[2][0] - r * 0.9, 0, path[3][2] - r * 0.9))   # 뒤꿈치 바깥쪽
    for i, v in enumerate(me.vertices):
        j = min(range(len(cen)), key=lambda k: (cen[k] - v.co).length_squared)
        s_attr.data[i].value = acc[j]
        zone = 0.0
        if toe and acc[j] > total - 0.13:
            zone = 1.0
        if heel and (v.co - hp).length < r * 1.45:
            zone = 1.0
        z_attr.data[i].value = zone
    o = bpy.data.objects.new("sock", me); bpy.context.collection.objects.link(o)
    _finish(o, m)
    end = Vector(path[-1])
    tip = sphere(r * radii[-1] * 0.995, loc=end, m=m, scale=(1, 1, 1))
    tm = tip.data
    sa = tm.attributes.new("s", "FLOAT", "POINT"); za = tm.attributes.new("zone", "FLOAT", "POINT")
    for i in range(len(tm.vertices)):
        sa.data[i].value = total; za.data[i].value = 1.0 if toe else 0.0
    for ob in (o, tip):
        ob.location = Vector(ob.location) + Vector(loc)
    return [o, tip]


def cuff(r, h, z, color, ink=None, loc=(0, 0, 0), bands=7.0):
    """골지 발목 밴드 (세로 골)."""
    m = mat(color, rough=0.85, sheen=0.2)
    if ink:
        from kit import pattern
        m = pattern(color, ink, "stripes", scale=bands, rough=0.85, coat=0.0)
    prof = [(r * 0.86, z - h * 0.02), (r * 1.06, z), (r * 1.10, z + h * 0.5), (r * 1.08, z + h),
            (r * 0.94, z + h + 0.02), (r * 0.82, z + h - 0.01), (r * 0.80, z + h - 0.10), (0, z + h - 0.10)]
    c = lathe_mod(prof, lambda a, zz: 1 + 0.035 * math.cos(28 * a), m=m, steps=112)
    c.location = loc
    hole = cyl(r * 0.80, 0.01, loc=(loc[0], loc[1], loc[2] + z + h - 0.09), m=mat("#6a5550", rough=0.9), bevel=0)
    return [c, hole]


def finish(objs, zrot=-16):
    g = group(objs, rot=(0, 0, math.radians(zrot)))
    g.scale = (1, FLAT, 1)
    settle()


def v1():  # 빨강·하양 줄무늬 긴 양말
    m = sock_mat("#fff3e4", "#e63446", ink="#e63446", kind="stripes", scale=22)
    objs = sock(m)
    objs += cuff(0.165, 0.16, 0.95, "#e63446")
    finish(objs)


def v2():  # 민트 물방울 양말
    m = sock_mat("#3fc59a", "#f57d9a", ink="#fff6ea", kind="dots", scale=6.5)
    objs = sock(m)
    objs += (cuff(0.165, 0.16, 0.95, "#fff6ea", ink="#5fcfa6", bands=30))
    finish(objs)


def v3():  # 노란 발목 양말 한 켤레
    path = [(0, 0, 0.52), (0, 0, 0.36), (0.0, 0, 0.24), (0.08, 0, 0.13), (0.30, 0, 0.12), (0.50, 0, 0.13)]
    m = sock_mat("#ffd02e", "#f6961e")
    objs = []
    for dx, dy, dz in ((-0.14, 0.32, 0.10), (0.10, -0.05, 0.0)):
        sk = sock(m, r=0.16, path=path, loc=(dx, dy, dz))
        objs += sk
        objs += (cuff(0.16, 0.12, 0.48, "#fff6ea", ink="#f39a2a", loc=(dx, dy, dz), bands=26))
    finish(objs, zrot=-12)


def v4():  # 보라 하트 양말
    m = sock_mat("#9572ec", "#f2608e")
    objs = sock(m)
    objs += (cuff(0.165, 0.18, 0.95, "#fff6ea", ink="#c8b8f2", bands=30))
    objs.append(slab(heart_pts(0.20), 0.05, m=mat("#f2557f", rough=0.6, sheen=0.2),
                     loc=(0, -0.165, 0.66), rot=(math.pi / 2, 0, 0), bevel=0.018, subsurf=1))
    finish(objs)


def v5():  # 고양이 양말
    m = sock_mat("#6f8fd6", "#f58fac")
    path = [(0, 0, 0.98)] + PATH[1:]
    objs = sock(m, path=path)
    # 위 끝을 둥글게 막고 귀를 세운다
    objs.append(sphere(0.165, loc=(0, 0, 0.98), m=m, scale=(1, 1, 0.55)))
    for sx in (-1, 1):
        objs.append(cyl(0.095, 0.22, r2=0.014, loc=(sx * 0.10, 0, 1.10), m=mat("#6f8fd6", rough=0.85, sheen=0.2),
                        bevel=0.02, rot=(0, sx * 0.30, 0)))
        objs.append(cyl(0.050, 0.13, r2=0.006, loc=(sx * 0.098, -0.055, 1.08), m=mat("#f58fac", rough=0.8),
                        bevel=0.01, rot=(0, sx * 0.30, 0)))
    ink = mat("#2e2320", rough=0.25, coat=0.5)
    for sx in (-1, 1):
        objs.append(sphere(0.026, loc=(sx * 0.07, -0.158, 0.80), m=ink, scale=(1, 0.6, 1.2)))
        objs.append(sphere(0.032, loc=(sx * 0.11, -0.150, 0.73), m=mat("#f58fac", rough=0.8), scale=(1.2, 0.4, 0.8)))
    objs.append(sphere(0.022, loc=(0, -0.165, 0.745), m=mat("#f2557f", rough=0.4), scale=(1.3, 0.6, 0.9)))
    finish(objs)
