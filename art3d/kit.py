"""싹정리 3D 그림 공통 도구 (Blender bpy).

물건 하나 = 함수 하나. 함수는 원점(바닥 가운데)에 물건을 만든다. 높이는 대략 1.0 단위.
render_item()이 조명·카메라·그림자 받는 바닥을 깔고 투명 배경 PNG로 굽는다.
"""
import math, os
import bpy
import bmesh
from mathutils import Vector

# ---------- 장면 ----------

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    if TOON:
        # 카툰 스타일: 진한 색 + 외곽선
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "RELATIVE"
        vl = sc.view_layers[0]
        vl.use_freestyle = True
        fs = vl.freestyle_settings
        fs.crease_angle = math.radians(120)
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
        ls.select_silhouette = True; ls.select_border = True; ls.select_crease = False
        ls.select_contour = True; ls.select_external_contour = True
        st = ls.linestyle or bpy.data.linestyles.new("ink")
        ls.linestyle = st
        st.color = (0.16, 0.08, 0.05)
        st.thickness = float(os.environ.get("TOON_LINE", "2.2"))
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1.0, 0.96, 0.92, 1)
    bg.inputs[1].default_value = 0.55
    return sc


TOON = os.environ.get("TOON", "1") == "1"
TOON_SAT = float(os.environ.get("TOON_SAT", "1.35"))

def _punch(r, g, b):
    """카툰 스타일: 채도를 올리고 살짝 진하게"""
    import colorsys
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    s = min(1.0, s * TOON_SAT)
    l = l * 0.94 if l > 0.35 else l
    return colorsys.hls_to_rgb(h, l, s)


def hexcol(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if TOON:
        r, g, b = _punch(r, g, b)
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


_mats = {}

def mat(color, rough=0.45, metal=0.0, coat=0.0, sheen=0.0, trans=0.0, emit=0.0, name=None):
    key = (color, rough, metal, coat, sheen, trans, emit)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name or f"m{len(_mats)}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Transmission Weight"].default_value = trans
    if trans:
        b.inputs["IOR"].default_value = 1.45
    if emit:
        b.inputs["Emission Color"].default_value = hexcol(color)
        b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m
    return m


def pattern(base, ink, kind="dots", scale=8.0, rough=0.4, coat=0.4):
    """칠한 무늬: dots(물방울), stripes(가로줄), checker(체크). 물체 좌표 기준."""
    m = bpy.data.materials.new(f"p{len(_mats)}"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    tc = N.new("ShaderNodeTexCoord")
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = hexcol(base); mix.inputs[7].default_value = hexcol(ink)
    if kind == "dots":
        v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = scale
        v.inputs["Randomness"].default_value = 0.55
        L.new(tc.outputs["Object"], v.inputs["Vector"])
        r = N.new("ShaderNodeMath"); r.operation = "LESS_THAN"; r.inputs[1].default_value = 0.22
        L.new(v.outputs["Distance"], r.inputs[0]); L.new(r.outputs[0], mix.inputs[0])
    elif kind == "stripes":
        w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
        w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 0
        L.new(tc.outputs["Object"], w.inputs["Vector"])
        r = N.new("ShaderNodeMath"); r.operation = "GREATER_THAN"; r.inputs[1].default_value = 0.5
        L.new(w.outputs["Color"], r.inputs[0]); L.new(r.outputs[0], mix.inputs[0])
    else:
        c = N.new("ShaderNodeTexChecker"); c.inputs["Scale"].default_value = scale
        c.inputs["Color1"].default_value = (1, 1, 1, 1); c.inputs["Color2"].default_value = (0, 0, 0, 1)
        L.new(tc.outputs["Object"], c.inputs["Vector"]); L.new(c.outputs["Fac"], mix.inputs[0])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def _finish(o, m, bevel=0.0, subsurf=0, smooth=True):
    if m:
        o.data.materials.append(m)
    if bevel:
        bm = o.modifiers.new("bevel", "BEVEL")
        bm.width = bevel; bm.segments = 4; bm.limit_method = "ANGLE"
    if subsurf:
        s = o.modifiers.new("sub", "SUBSURF"); s.levels = subsurf; s.render_levels = subsurf
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(size, loc=(0, 0, 0), m=None, bevel=0.04, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, m, bevel=bevel)


def cyl(r, h, loc=(0, 0, 0), m=None, bevel=0.03, verts=64, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=verts, location=loc, rotation=rot)
    return _finish(bpy.context.object, m, bevel=bevel)


def sphere(r, loc=(0, 0, 0), m=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
    o = bpy.context.object
    o.scale = scale
    return _finish(o, m)


def torus(R, r, loc=(0, 0, 0), m=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=64, minor_segments=24)
    return _finish(bpy.context.object, m)


def lathe(profile, m=None, steps=64, loc=(0, 0, 0)):
    """profile: [(반지름, 높이), ...] 아래에서 위로. 회전체(컵·병·화분)."""
    me = bpy.data.meshes.new("lathe")
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if profile[0][0] > 0:
        bm.faces.new(list(reversed(rings[0])))
    if profile[-1][0] > 0:
        bm.faces.new(rings[-1])
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("lathe", me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return _finish(o, m, subsurf=1)


def group(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    e = bpy.data.objects.new("grp", None)
    bpy.context.collection.objects.link(e)
    for o in objs:
        o.parent = e
    e.location = loc; e.rotation_euler = rot; e.scale = (scale,) * 3
    return e

# ---------- 조명·카메라·굽기 ----------

def studio(shadow=False):
    sc = bpy.context.scene
    def area(name, loc, energy, size, color=(1, 1, 1)):
        d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.size = size; d.color = color
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.45)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area("key", (-2.6, -3.0, 4.2), 520, 3.0, (1.0, 0.95, 0.88))
    area("fill", (3.2, -2.2, 1.8), 160, 4.0, (0.86, 0.92, 1.0))
    area("rim", (0.8, 3.4, 3.2), 260, 2.0, (1.0, 0.97, 0.94))
    # 그림자만 받는 바닥 (물건 그림에는 안 쓴다: 앱이 그림자를 따로 그린다)
    p = None
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=20)
        p = bpy.context.object; p.is_shadow_catcher = True
    # 카메라: 살짝 내려다보는 3/4 시점
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"
    c = bpy.data.objects.new("cam", cam); sc.collection.objects.link(c); sc.camera = c
    c.rotation_euler = (math.radians(90 - 24), 0, 0)
    frame(c, p)
    return c


def frame(c, skip, margin=0.07):
    """카메라 화면에 물건 전체가 여백 margin으로 꽉 차고, 바닥 가운데가 아래쪽에 오게 맞춘다."""
    bpy.context.view_layer.update()
    rot = c.rotation_euler.to_matrix()
    right, up, fwd = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, -1))
    pts = []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o is skip:
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        me = o.evaluated_get(dg).to_mesh()
        pts += [o.matrix_world @ v.co for v in me.vertices]
        o.evaluated_get(dg).to_mesh_clear()
    xs = [p.dot(right) for p in pts]; ys = [p.dot(up) for p in pts]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    size = max(w, h) / (1 - 2 * margin)
    cx = (max(xs) + min(xs)) / 2
    # 바닥(물건 아래쪽)을 화면 아래 여백에 붙인다 — 앱에서 물건 바닥 정렬을 쓰기 때문
    cy = min(ys) - margin * size + size / 2
    c.data.ortho_scale = size
    c.location = right * cx + up * cy - fwd * 20


def render(path, px=512):
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------- 더한 도구 (candle/clock/book/plant/fruit/slipper 담당) ----------

def tube(pts, r, m=None, radii=None, caps=True, res=12, bres=6):
    """pts를 지나는 둥근 관(부드러운 NURBS). radii: 점마다 굵기 배율. 메시로 바꿔 돌려준다."""
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = bres; cu.use_fill_caps = caps
    cu.resolution_u = res
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
        sp.points[i].radius = radii[i] if radii else 1.0
    sp.order_u = min(4, len(pts)); sp.use_endpoint_u = True
    o = bpy.data.objects.new("tube", cu); bpy.context.collection.objects.link(o)
    for s in bpy.context.selected_objects:
        s.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.object
    return _finish(o, m)


def slab(pts2d, depth, m=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.02, subsurf=0):
    """2D 다각형 pts2d(x,y)를 z로 depth만큼 두께를 준 판 (잎·라벨·귀). 가운데가 z=0."""
    me = bpy.data.meshes.new("slab"); bm = bmesh.new()
    vs = [bm.verts.new((x, y, -depth / 2)) for x, y in pts2d]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in ext["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("slab", me); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    _finish(o, m, bevel=bevel, subsurf=subsurf, smooth=False)
    if bevel:
        o.modifiers["bevel"].harden_normals = False
    return o


def lathe_mod(profile, rfun, m=None, steps=96, loc=(0, 0, 0), subsurf=1):
    """lathe와 같지만 반지름에 rfun(각도, 높이) 배율을 곱한다 (골 진 선인장·호박 등)."""
    me = bpy.data.meshes.new("lathe"); bm = bmesh.new(); rings = []
    for (r, z) in profile:
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            k = rfun(a, z)
            ring.append(bm.verts.new((r * k * math.cos(a), r * k * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if profile[0][0] > 0:
        bm.faces.new(list(reversed(rings[0])))
    if profile[-1][0] > 0:
        bm.faces.new(rings[-1])
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("lathe", me); bpy.context.collection.objects.link(o)
    o.location = loc
    return _finish(o, m, subsurf=subsurf)


# ---------- 더한 도구 (sock/toy/cushion/glasses/remote/bag 담당) ----------

def rrect(w, h, r, n=8):
    """가운데가 원점인 둥근 네모 외곽선 [(x, y), ...] (반시계)."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def heart_pts(s=1.0, n=48):
    """가운데가 원점, 폭 약 s인 하트 외곽선 [(x, y), ...] (반시계)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 32 * s, (y + 2) / 32 * s))
    return pts


def loop(pts, r, m=None, res=8, bres=6):
    """닫힌 둥근 관: pts(3D)를 지나는 고리 (안경테·가방 끈 고리)."""
    cu = bpy.data.curves.new("loop", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = bres; cu.resolution_u = res
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    sp.order_u = 4; sp.use_cyclic_u = True
    o = bpy.data.objects.new("loop", cu); bpy.context.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new("loop", me); bpy.context.collection.objects.link(o)
    return _finish(o, m)


def puff(w, h, t, m=None, loc=(0, 0, 0), rot=(0, 0, 0), pinch=0.08, p=4.0, n=40, edge=0.015, subsurf=1, dome=0.6):
    """빵빵한 쿠션 덩어리: 폭 w(x)·높이 h(y)·두께 t(z). 가장자리는 솔기처럼 얇아지고 변은 살짝 오목.
    rot=(pi/2,0,0)이면 앞면이 카메라(-y)를 본다."""
    bm = bmesh.new()
    def xy(u, v):
        x = u * w / 2 * (1 - pinch * (1 - v * v))
        y = v * h / 2 * (1 - pinch * (1 - u * u))
        return x, y
    def thick(u, v):
        a = max(0.0, 1 - abs(u) ** p); b = max(0.0, 1 - abs(v) ** p)
        return edge + (t / 2 - edge) * (a * b) ** dome
    us = [-1 + 2 * i / n for i in range(n + 1)]
    front, back = {}, {}
    for i, u in enumerate(us):
        for j, v in enumerate(us):
            x, y = xy(u, v)
            if i in (0, n) or j in (0, n):
                vv = bm.verts.new((x, y, 0)); front[i, j] = back[i, j] = vv
            else:
                d = thick(u, v)
                front[i, j] = bm.verts.new((x, y, d)); back[i, j] = bm.verts.new((x, y, -d))
    for i in range(n):
        for j in range(n):
            bm.faces.new((front[i, j], front[i + 1, j], front[i + 1, j + 1], front[i, j + 1]))
            bm.faces.new((back[i, j + 1], back[i + 1, j + 1], back[i + 1, j], back[i, j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("puff"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("puff", me); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return _finish(o, m, subsurf=subsurf)


def surf(c, r, az, el, scale=(1, 1, 1)):
    """타원체(가운데 c, 반지름 r, 배율 scale) 겉면의 점. az: 정면(-y)에서 +x 쪽 각도, el: 위로 각도 (도)."""
    a, e = math.radians(az), math.radians(el)
    return (c[0] + r * scale[0] * math.sin(a) * math.cos(e),
            c[1] - r * scale[1] * math.cos(a) * math.cos(e),
            c[2] + r * scale[2] * math.sin(e))


def settle():
    """장면의 모든 물체를 함께 올리거나 내려 가장 낮은 점이 z=0에 닿게 한다."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            zs += [(o.matrix_world @ v.co).z for v in me.vertices]
            ev.to_mesh_clear()
    if not zs:
        return
    dz = -min(zs)
    for o in bpy.context.scene.objects:
        if o.parent is None and o.type in ("MESH", "EMPTY"):
            o.location.z += dz


# ---------- 더한 도구 (hat/headphones/ball/bottle/pencil/shoe 담당) ----------

def metablob(elems, m=None, res=0.02, thresh=0.6):
    """메타볼로 빚은 매끈한 덩어리 (신발·모자). elems: dict(co, r, size=(x,y,z), rot=(x,y,z), neg, type).
    음수(neg=True) 요소는 파낸다. 메시로 바꿔 돌려준다."""
    from mathutils import Euler
    mb = bpy.data.metaballs.new("blob"); mb.resolution = res; mb.render_resolution = res
    mb.threshold = thresh
    for e in elems:
        el = mb.elements.new(type=e.get("type", "ELLIPSOID"))
        el.co = e["co"]; el.radius = e.get("r", 0.3)
        sx, sy, sz = e.get("size", (1, 1, 1))
        el.size_x, el.size_y, el.size_z = sx, sy, sz
        if "rot" in e:
            el.rotation = Euler(e["rot"]).to_quaternion()
        el.use_negative = e.get("neg", False)
        el.stiffness = e.get("stiff", 2.0)
    o = bpy.data.objects.new("blob", mb); bpy.context.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new("blob", me); bpy.context.collection.objects.link(o)
    return _finish(o, m)


def star_pts(s=1.0, inner=0.5, n=5):
    """가운데가 원점, 바깥 반지름 s인 별 외곽선 [(x, y), ...] (반시계, 꼭짓점 위)."""
    pts = []
    for i in range(2 * n):
        a = math.pi / 2 + math.pi * i / n
        r = s if i % 2 == 0 else s * inner
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts
