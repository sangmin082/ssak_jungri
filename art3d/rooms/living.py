"""자취방 거실 (living) — 3D 미니어처 디오라마.

  python rooms/living.py                 # 40장 굽기 + 미리보기 4장 + Surface 줄
  python rooms/living.py --preview       # 미리보기 4장만 (빠른 확인: SAMPLES=12 PCT=40)
  python rooms/living.py --only sofa,rug # 일부 칸만 굽기
환경변수: SAMPLES (기본 40), PCT (해상도 %, 기본 100)

배치 (뒷벽 y=0, 바닥 z=0):
  창문 왼쪽 뒤 (창턱 윗면 z=1.25), 액자 가운데 위, 벽 선반 오른쪽 (윗면 z=1.60),
  스탠드 왼쪽 구석, 소파 뒷벽 가운데 (앉는 면 z=0.48), 큰 화분 오른쪽 구석,
  러그 소파 앞, 탁자 (윗면 z=0.42) 러그 위 앞쪽 — 소파와 탁자 사이 바닥을 넉넉히 비운다.
"""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bpy, bmesh
from mathutils import Matrix, Vector
import colorsys
import kit
from kit import mat, pattern, box, cyl, sphere, torus, lathe, tube, slab, _finish
import roomkit as rk

_hexcol = kit.hexcol


def hexcol(h, a=1.0):
    """이 방 조명(공용 roomkit)에서 파스텔이 하얗게 날아가지 않게 채도는 조금 올리고 밝기는 조금 내린다."""
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb(hh, min(1.0, ss * 1.35 + 0.03), vv * 0.81)
    return _hexcol("#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255)), a)


kit.hexcol = hexcol   # 이 프로세스 안에서만 (kit.py 파일은 그대로)
from roomkit import slot

ROOM = "living"
LAYERS = ["wall", "floor", "window", "frame", "shelf", "lamp", "sofa", "plant", "rug", "table"]
CREAM = "#fff6ea"
INK = "#2e2320"

# 공통 치수 (스타일이 달라도 같은 값)
SILL_Z = 1.25                       # 창턱 윗면
WIN = (-2.02, -0.58, 1.34, 2.72)    # 창 유리 x0, x1, z0, z1
SHELF_Z = 1.60; SHELF_X = (1.02, 2.22); SHELF_D = 0.32
SEAT_Z = 0.48; SOFA_X = 1.36; SOFA_Y = (-0.08, -1.06)
TABLE_Z = 0.42; TABLE_C = (0.0, -2.55)
RUG_C = (0.0, -2.30)
LAMP_C = (-2.08, -0.78)
PLANT_C = (2.02, -0.95)
FRAME_C = (0.34, 2.2)


# ───────────────────────── 도우미 ─────────────────────────

def fab(color, rough=0.82, sheen=0.5):
    return mat(color, rough=rough, sheen=sheen)


def paint(color, rough=0.45, coat=0.25):
    return mat(color, rough=rough, coat=coat)


def wood(color, rough=0.5):
    return mat(color, rough=rough, coat=0.15)


def blocks(items, mats, bevel=0.01, seg=3, name="blocks"):
    """상자 여러 개를 한 메시로 (마루판·타일). items: (중심, 크기, z회전, 재질번호)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for (c, s, rz, mi) in items:
        M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((*s, 1))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=M)
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = mi
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"
    for p in o.data.polygons:
        p.use_smooth = True
    return o


class NB:
    """재질 노드 짜기 (벽지 무늬용)."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True
        self.nt = self.m.node_tree; self.N = self.nt.nodes; self.L = self.nt.links
        self.bsdf = self.N["Principled BSDF"]

    def math(self, op, a, b=None, c=None):
        n = self.N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "RGBA"
        if isinstance(fac, (int, float)):
            n.inputs[0].default_value = fac
        else:
            self.L.new(fac, n.inputs[0])
        for idx, v in ((6, a), (7, b)):
            if isinstance(v, str):
                n.inputs[idx].default_value = hexcol(v)
            else:
                self.L.new(v, n.inputs[idx])
        return n.outputs[2]

    def uz(self):
        """벽 위 좌표: u = x + y (뒷벽·옆벽 이어짐), z."""
        g = self.N.new("ShaderNodeNewGeometry")
        s = self.N.new("ShaderNodeSeparateXYZ"); self.L.new(g.outputs["Position"], s.inputs[0])
        u = self.math("ADD", s.outputs[0], s.outputs[1])
        return u, s.outputs[2], g.outputs["Position"]

    def done(self, col, rough=0.6):
        self.L.new(col, self.bsdf.inputs["Base Color"])
        self.bsdf.inputs["Roughness"].default_value = rough
        return self.m


def grime(nb, col, pos, ink, scale=1.6, thr=0.6, amt=0.55):
    """얼룩: 노이즈가 thr보다 크면 ink 쪽으로."""
    n = nb.N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 6
    nb.L.new(pos, n.inputs["Vector"])
    f = nb.math("SMOOTH_MIN", 1.0, nb.math("MULTIPLY", nb.math("SUBTRACT", n.outputs["Fac"], thr), 8.0), 0.2)
    f = nb.math("MAXIMUM", f, 0.0)
    f = nb.math("MULTIPLY", f, amt)
    return nb.mix(f, col, ink)


def wallpaper(kind, base, ink, ink2=None, s=3.0):
    nb = NB(f"wp_{kind}")
    u, z, pos = nb.uz()
    if kind == "plain":
        col = nb.mix(0.0, base, base)
    elif kind == "stripes":    # 세로 줄무늬
        f = nb.math("LESS_THAN", nb.math("FRACT", nb.math("MULTIPLY", u, s)), 0.42)
        col = nb.mix(f, base, ink)
    else:                      # 엇갈린 격자 위 물방울 / 꽃
        row = nb.math("FLOOR", nb.math("MULTIPLY", z, s))
        off = nb.math("MULTIPLY", nb.math("FLOORED_MODULO", row, 2.0), 0.5)
        px = nb.math("SUBTRACT", nb.math("FRACT", nb.math("ADD", nb.math("MULTIPLY", u, s), off)), 0.5)
        pz = nb.math("SUBTRACT", nb.math("FRACT", nb.math("MULTIPLY", z, s)), 0.5)
        r = nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", px, px), nb.math("MULTIPLY", pz, pz)))
        if kind == "dots":
            col = nb.mix(nb.math("LESS_THAN", r, 0.17), base, ink)
        else:
            th = nb.math("ARCTAN2", pz, px)
            petal = nb.math("ADD", 0.19, nb.math("MULTIPLY", nb.math("ABSOLUTE", nb.math("COSINE", nb.math("MULTIPLY", th, 2.5))), 0.12))
            f1 = nb.math("LESS_THAN", r, petal)
            col = nb.mix(f1, base, ink)
            col = nb.mix(nb.math("LESS_THAN", r, 0.085), col, ink2)
    return nb.done(col, rough=0.75)


def stained(base, ink, scale=1.4, thr=0.58, rough=0.8):
    nb = NB("stained")
    g = nb.N.new("ShaderNodeNewGeometry")
    col = grime(nb, nb.mix(0.0, base, base), g.outputs["Position"], ink, scale=scale, thr=thr)
    return nb.done(col, rough=rough)


def curtain(x_out, x_in, ztop, zbot, y, m, tie=None, folds=7, amp=0.045, name="curtain"):
    """주름진 커튼 한 폭. x_out: 벽 바깥쪽 끝(고정), x_in: 안쪽 끝. tie=(z, 묶은 폭 비율)."""
    nu, nv = 64, 40
    me = bpy.data.meshes.new(name); bm = bmesh.new(); grid = []
    for j in range(nv + 1):
        v = j / nv; z = ztop - v * (ztop - zbot)
        k = 1.0; a = amp
        if tie:
            tz, tk = tie
            d = abs(z - tz) / (ztop - zbot)
            k = tk + (1 - tk) * min(1.0, (d / 0.5) ** 1.4) if z > tz else tk + (0.55 - tk) * min(1.0, (d / 0.35) ** 1.2)
            a = amp * (1.0 + 1.2 * (1 - k))
        row = []
        for i in range(nu + 1):
            u = i / nu
            x = x_out + (x_in - x_out) * u * k
            yy = y - a * (0.5 + 0.5 * math.sin(u * folds * 2 * math.pi + 0.6))
            zz = z - (0.03 * math.sin(u * math.pi) if j == nv else 0)
            row.append(bm.verts.new((x, yy, zz)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    so = o.modifiers.new("sol", "SOLIDIFY"); so.thickness = 0.018; so.offset = 0
    sb = o.modifiers.new("sub", "SUBSURF"); sb.levels = sb.render_levels = 1
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def bulbs(p0, p1, sag, n, r, cols, emit=4.0, cord="#5a4a3e", y=None):
    """처진 줄에 매달린 알전구."""
    pts = []
    for i in range(21):
        t = i / 20
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    tube(pts, 0.008, mat(cord, rough=0.5))
    for i in range(n):
        t = (i + 0.5) / n
        x = p0[0] + (p1[0] - p0[0]) * t; yy = p0[1] + (p1[1] - p0[1]) * t
        z = p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)
        cyl(r * 0.45, r * 0.8, loc=(x, yy, z - r * 0.3), m=mat("#cbb79a", rough=0.35, metal=0.6), bevel=0.003, verts=16)
        sphere(r, loc=(x, yy, z - r * 1.3), m=mat(cols[i % len(cols)], rough=0.2, emit=emit), scale=(1, 1, 1.25))


def heart_pts(cx, cy, s, n=48):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy + y * s / 16))
    return pts


def star_pts(cx, cy, R, r, n=5, rot=0.0):
    pts = []
    for i in range(2 * n):
        a = rot + math.pi / 2 + math.pi * i / n
        rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def ellipse_pts(cx, cy, rx, ry, n=40):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def wall_slab(pts, depth, m, y, bevel=0.006):
    """벽면(xz)에 붙는 납작한 판: pts는 (x, z)."""
    return slab(pts, depth, m, loc=(0, y, 0), rot=(math.pi / 2, 0, 0), bevel=bevel)


def leaf(L, Wd, m, loc, rz=0.0, tilt=0.0, depth=0.018, bend=0.0):
    """잎 하나 (끝이 뾰족한 타원 판). 원점이 잎자루, +x 방향으로 뻗는다."""
    pts = []
    n = 14
    for i in range(n + 1):
        t = i / n
        pts.append((L * t, Wd * math.sin(math.pi * t) ** 0.8 * (1 - 0.25 * t)))
    for i in range(n - 1, 0, -1):
        t = i / n
        pts.append((L * t, -Wd * math.sin(math.pi * t) ** 0.8 * (1 - 0.25 * t)))
    o = slab(pts, depth, m, bevel=0.005)
    if bend:
        sd = o.modifiers.new("bend", "SIMPLE_DEFORM"); sd.deform_method = "BEND"; sd.angle = bend
        sd.deform_axis = "Y"
        o.modifiers.move(len(o.modifiers) - 1, 0)
    o.location = loc; o.rotation_euler = (0, -tilt, rz)
    return o


# ───────────────────────── 벽 ─────────────────────────

def build_wall(st):
    base, ink, ink2, panel, trim = [
        ("#d3c9b9", "#bdb19e", None, "#c2b6a4", "#ddd5c8"),
        ("#fdecd6", "#f6d9b8", None, "#f4d4b8", CREAM),
        ("#cdeedd", CREAM, None, "#a9dcc4", CREAM),
        ("#fadadf", CREAM, "#ffd36e", "#f2bfc8", CREAM),
    ][st]
    if st == 0:
        wm = stained(base, "#b3a690", scale=1.3, thr=0.55)
    else:
        wm = wallpaper([None, "stripes", "dots", "flowers"][st], base, ink, ink2, s=[0, 3.2, 3.6, 2.6][st])
    pm = stained(panel, "#a99d8a", scale=2.0, thr=0.6) if st == 0 else paint(panel, rough=0.55)
    tm = paint(trim, rough=0.4, coat=0.3)
    # 뒷벽 + 옆벽 (화면 위와 양옆을 빈틈없이)
    box((6.4, 0.2, 4.6), loc=(0, 0.1, 2.3), m=wm, bevel=0)
    for sx in (-1, 1):
        box((0.2, 1.9, 2.8), loc=(sx * (W2 + 0.1), -0.95, 1.4), m=wm, bevel=0)
    # 아래 판넬(웨인스코팅) + 몰딩 + 걸레받이
    PZ = 0.86
    box((6.4, 0.03, PZ), loc=(0, -0.015, PZ / 2), m=pm, bevel=0.004)
    for sx in (-1, 1):
        box((0.03, 1.9, PZ), loc=(sx * (W2 - 0.015), -0.95, PZ / 2), m=pm, bevel=0.004)
    for x in [-2.95 + 0.62 * i for i in range(10)]:
        box((0.5, 0.02, 0.5), loc=(x + 0.25, -0.035, 0.45), m=pm, bevel=0.012)
    for sx in (-1, 1):
        box((0.02, 0.5, 0.5), loc=(sx * (W2 - 0.035), -0.55, 0.45), m=pm, bevel=0.012)
    box((6.4, 0.06, 0.06), loc=(0, -0.03, PZ + 0.02), m=tm, bevel=0.018)
    box((6.4, 0.05, 0.1), loc=(0, -0.025, 0.05), m=tm, bevel=0.012)
    for sx in (-1, 1):
        box((0.06, 1.9, 0.06), loc=(sx * (W2 - 0.03), -0.95, PZ + 0.02), m=tm, bevel=0.018)
        box((0.05, 1.9, 0.1), loc=(sx * (W2 - 0.025), -0.95, 0.05), m=tm, bevel=0.012)
    # 천장 쪽 몰딩
    box((6.4, 0.08, 0.1), loc=(0, -0.04, 3.55), m=tm, bevel=0.02)
    if st == 0:
        # 금 + 덧댄 테이프 + 못 자국
        crack = mat("#8f8170", rough=0.8)
        tube([(0.95, -0.004, 2.95), (1.02, -0.004, 2.75), (0.96, -0.004, 2.6), (1.05, -0.004, 2.42), (1.0, -0.004, 2.3)], 0.008, crack)
        tube([(-0.45, -0.004, 1.35), (-0.38, -0.004, 1.22), (-0.44, -0.004, 1.12), (-0.36, -0.004, 1.0)], 0.007, crack)
        tape = mat("#eadfc4", rough=0.6)
        box((0.26, 0.006, 0.07), loc=(1.0, -0.006, 2.66), m=tape, bevel=0.002, rot=(0, math.radians(20), 0))
        box((0.24, 0.006, 0.07), loc=(1.02, -0.006, 2.5), m=tape, bevel=0.002, rot=(0, math.radians(-15), 0))
        for (x, z) in ((-0.6, 2.9), (1.6, 2.2), (-0.15, 3.1)):
            cyl(0.012, 0.01, loc=(x, -0.004, z), m=mat("#6f6355", rough=0.7), rot=(math.pi / 2, 0, 0), bevel=0, verts=12)
        # 벗겨진 벽지 조각
        wall_slab([(1.75, 2.9), (2.05, 2.95), (2.0, 2.7), (1.85, 2.62)], 0.006, mat("#e4dccd", rough=0.8), -0.005)


# ───────────────────────── 바닥 ─────────────────────────

def build_floor(st):
    rnd = random.Random(7 + st)
    X0, X1, Y0, Y1 = -3.2, 3.2, 0.05, -4.8
    T = 0.06
    items = []
    if st in (0, 1):
        cols = (["#a3957f", "#998b75", "#ab9e88", "#928470"] if st == 0 else
                ["#dba56b", "#d09961", "#e3b47c", "#c98f58"])
        mats = [wood(c, rough=0.7 if st == 0 else 0.42) for c in cols]
        pw = 0.27
        x = X0
        while x < X1:
            y = Y0 - rnd.uniform(0, 1.6)
            first = True
            while y > Y1:
                L = rnd.uniform(1.2, 2.2)
                y0 = Y0 if first else y
                yb = max(y - L, Y1 - 0.2)
                items.append(((x + pw / 2, (y0 + yb) / 2, -T / 2), (pw - 0.004, y0 - yb - 0.004, T), 0, rnd.randrange(len(mats))))
                y = yb; first = False
            x += pw
        blocks(items, mats, bevel=0.012 if st == 1 else 0.008)
        if st == 0:
            stain = mat("#b2a690", rough=0.95)
            for (x, y, rx, ry) in ((0.9, -1.5, 0.22, 0.14), (-1.4, -3.3, 0.3, 0.16), (1.7, -3.8, 0.18, 0.12)):
                slab(ellipse_pts(x, y, rx, ry), 0.002, stain, loc=(0, 0, 0.001), bevel=0)
            dust = fab("#9d968c", rough=1.0, sheen=1.0)
            for (x, y) in ((1.55, -1.25), (-0.4, -4.0), (-2.2, -1.6)):   # 먼지 뭉치
                for (dx, dy, r) in ((0, 0, 0.05), (0.04, 0.02, 0.035), (-0.03, 0.025, 0.03)):
                    sphere(r, loc=(x + dx, y + dy, r * 0.7), m=dust, scale=(1, 1, 0.75))
            scr = mat("#d6cbb8", rough=0.8)
            for (a, b) in (((-0.6, -3.6), (-0.1, -3.45)), ((0.4, -1.9), (0.95, -2.1)), ((-1.9, -1.5), (-1.55, -1.75))):
                tube([(a[0], a[1], 0.001), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.03, 0.001), (b[0], b[1], 0.001)], 0.006, scr)
    elif st == 2:
        cols = ["#efc996", "#e2b47e", "#f4d3a6", "#d9a872"]
        mats = [wood(c, rough=0.4) for c in cols]
        w, L = 0.12, 0.48
        pair = [((0, 0), (L, w)), ((0, w), (w, L))]
        c45 = math.cos(math.pi / 4)
        for a in range(-40, 41):
            for b in range(-12, 13):
                ox, oy = a * w + b * L, a * w - b * L
                for (px, py), (dx, dy) in pair:
                    cu, cv = ox + px + dx / 2, oy + py + dy / 2
                    x = (cu - cv) * c45; y = (cu + cv) * c45 - 2.4
                    if X0 - 0.4 < x < X1 + 0.4 and Y1 - 0.4 < y < Y0 + 0.4:
                        items.append(((x, y, -T / 2), (dx - 0.006, dy - 0.006, T), math.pi / 4, rnd.randrange(4)))
        blocks(items, mats, bevel=0.008)
        # 가장자리를 덮는 띠 (뒷벽 아래 빈틈 방지)
        box((6.6, 9.0, 0.02), loc=(0, -2.4, -0.07), m=wood("#c99a62"), bevel=0)
    else:
        mats = [paint("#bfe6d3", rough=0.3, coat=0.5), paint("#fff3e3", rough=0.3, coat=0.5)]
        tw = 0.46
        for i in range(-8, 8):
            for j in range(0, 12):
                x = i * tw + tw / 2; y = -j * tw - tw / 2
                items.append(((x, y, -T / 2), (tw - 0.012, tw - 0.012, T), 0, (i + j) % 2))
        blocks(items, mats, bevel=0.012)
        box((7.6, 6.0, 0.02), loc=(0, -2.9, -0.045), m=paint("#e6dccd", rough=0.8), bevel=0)  # 줄눈


# ───────────────────────── 창문 (커튼) ─────────────────────────

def build_window(st):
    x0, x1, z0, z1 = WIN
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    fcol = "#a99e91" if st == 0 else CREAM
    fm = paint(fcol, rough=0.5 if st == 0 else 0.35, coat=0.3)
    # 바깥 풍경 (하늘·구름·덤불)
    sky = mat("#a9dcff" if st else "#c5d3da", rough=0.8, emit=0.5)
    box((x1 - x0, 0.01, z1 - z0), loc=(cx, -0.012, cz), m=sky, bevel=0)
    cloud = mat("#fff8f0" if st else "#e6e6e2", rough=0.9, emit=0.35)
    for (x, z, r) in ((x0 + 0.3, z1 - 0.28, 0.12), (x0 + 0.44, z1 - 0.25, 0.15), (x0 + 0.58, z1 - 0.3, 0.1),
                      (x1 - 0.25, z1 - 0.55, 0.08), (x1 - 0.15, z1 - 0.53, 0.1)):
        sphere(r, loc=(x, -0.02, z), m=cloud, scale=(1, 0.08, 0.7))
    bush = mat("#8fd3a0" if st else "#a3b39a", rough=0.85)
    bush2 = mat("#72c08a" if st else "#94a48b", rough=0.85)
    for (x, z, r, mm) in ((x0 + 0.2, z0 + 0.02, 0.24, bush2), (x0 + 0.5, z0 + 0.0, 0.2, bush), (x1 - 0.34, z0 + 0.03, 0.26, bush2),
                          (x1 - 0.12, z0 + 0.0, 0.18, bush)):
        sphere(r, loc=(x, -0.025, z), m=mm, scale=(1, 0.06, 0.4))
    # 바깥 몸체가 창 밖으로 나오지 않게 창틀로 덮는다
    t = 0.09
    box((x1 - x0 + 2 * t, 0.09, t), loc=(cx, -0.045, z1 + t / 2 - 0.01), m=fm, bevel=0.02)
    box((x1 - x0 + 2 * t, 0.09, t), loc=(cx, -0.045, z0 - t / 2 + 0.01), m=fm, bevel=0.02)
    for xx in (x0 - t / 2 + 0.01, x1 + t / 2 - 0.01):
        box((t, 0.09, z1 - z0 + 2 * t), loc=(xx, -0.045, cz), m=fm, bevel=0.02)
    # 가림막: 풍경 구·덤불이 창틀 밖으로 비치지 않게 판 뒤에 벽색 테두리 없음 → 덤불은 창 안쪽에만 있도록 작게
    box((0.045, 0.05, z1 - z0), loc=(cx, -0.04, cz), m=fm, bevel=0.012)
    box((x1 - x0, 0.05, 0.045), loc=(cx, -0.04, cz + 0.08), m=fm, bevel=0.012)
    # 창턱 (물건 놓는 자리)
    box((x1 - x0 + 0.42, 0.22, 0.07), loc=(cx, -0.11, SILL_Z - 0.035), m=fm, bevel=0.022)
    box((x1 - x0 + 0.2, 0.05, 0.06), loc=(cx, -0.04, SILL_Z - 0.1), m=fm, bevel=0.015)
    if st == 0:
        # 부러진 블라인드 + 유리에 X 테이프
        slat = mat("#d2cabe", rough=0.55)
        for i, z in enumerate([z1 - 0.07 - 0.075 * k for k in range(8)]):
            tilt = {3: 0.22, 6: -0.3}.get(i, 0.0)
            o = box((x1 - x0 - 0.04, 0.05, 0.022), loc=(cx, -0.07, z), m=slat, bevel=0.006, rot=(0.35, tilt, 0))
        tube([(x0 + 0.1, -0.075, z1 - 0.02), (x0 + 0.1, -0.075, z1 - 0.65)], 0.006, mat("#9c9182"))
        tape = mat("#e9ddbc", rough=0.6)
        for a in (0.62, -0.62):
            box((0.42, 0.006, 0.06), loc=(x1 - 0.27, -0.035, z0 + 0.3), m=tape, bevel=0.002, rot=(0, a, 0))
        return
    # 커튼 봉
    rod = wood("#c98f5a", rough=0.4)
    cyl(0.025, x1 - x0 + 0.8, loc=(cx, -0.32, z1 + 0.22), m=rod, rot=(0, math.pi / 2, 0), bevel=0.008, verts=24)
    for sx in (x0 - 0.42, x1 + 0.42):
        sphere(0.045, loc=(sx, -0.32, z1 + 0.22), m=rod)
    for sx in (x0 - 0.3, x1 + 0.3):
        box((0.04, 0.3, 0.04), loc=(sx, -0.16, z1 + 0.22), m=rod, bevel=0.01)
    if st == 1:
        cm = fab("#ffb3c1", rough=0.75, sheen=0.6); tie = fab("#f08aa1")
    elif st == 2:
        cm = pattern("#ffd96e", "#fff3cc", "checker", scale=9, rough=0.8, coat=0.0)
        cm.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.5
        tie = fab("#f2b33e")
    else:
        cm = fab("#cbb0ff", rough=0.7, sheen=0.7); tie = fab("#ad8ef0")
    ztop, zbot = z1 + 0.2, SILL_Z - 0.3
    curtain(x0 - 0.38, x0 + 0.16, ztop, zbot, -0.27, cm, tie=(1.62, 0.5), name="curtL")
    curtain(x1 + 0.38, x1 - 0.16, ztop, zbot, -0.27, cm, tie=(1.62, 0.5), name="curtR")
    for sx in (x0 - 0.38 + 0.29, x1 + 0.38 - 0.29):
        torus(0.07, 0.022, loc=(sx, -0.31, 1.62), m=tie, rot=(math.pi / 2, 0, 0)).scale = (1.15, 1, 0.55)
    if st == 2:  # 짧은 주름 덮개 (발랑스)
        curtain(x0 - 0.42, x1 + 0.42, z1 + 0.26, z1 + 0.04, -0.36, cm, folds=12, amp=0.04, name="valance")
    if st == 3:  # 라일락 커튼 위에 알전구 줄
        bulbs((x0 - 0.38, -0.36, z1 + 0.18), (x1 + 0.38, -0.36, z1 + 0.18), 0.16, 10, 0.034,
              ["#ffe08a", "#ffb3c1", "#a9dcff", "#bff0d4", "#e2ccff"], emit=5.0)


# ───────────────────────── 액자 ─────────────────────────

def build_frame(st):
    cx, cz = FRAME_C
    w, h = 0.92, 0.72
    if st == 0:
        g0 = set(bpy.data.objects)
    fcol = ["#a89a8a", "#c98f5a", CREAM, "#ffd36e"][st]
    fm = wood(fcol, rough=0.45) if st in (0, 1) else paint(fcol, rough=0.35, coat=0.4)
    bw = 0.07; d = 0.05
    for (sx, sz, lx, lz) in ((w, bw, cx, cz + h / 2 - bw / 2), (w, bw, cx, cz - h / 2 + bw / 2),
                             (bw, h, cx - w / 2 + bw / 2, cz), (bw, h, cx + w / 2 - bw / 2, cz)):
        box((sx, d, sz), loc=(lx, -d / 2 - 0.004, lz), m=fm, bevel=0.018)
    iw, ih = w - 2 * bw, h - 2 * bw
    bg = ["#d9cfc0", "#fff1e6", "#cfeaff", "#ffe2ec"][st]
    box((iw + 0.01, 0.02, ih + 0.01), loc=(cx, -0.014, cz), m=mat(bg, rough=0.7), bevel=0)
    yb = -0.026
    if st == 0:
        # 바랜 사진 + 금 간 유리
        box((iw * 0.7, 0.004, ih * 0.6), loc=(cx, yb + 0.002, cz), m=mat("#c9bda9", rough=0.8), bevel=0)
        tube([(cx - 0.2, yb - 0.004, cz + 0.17), (cx - 0.05, yb - 0.004, cz + 0.02), (cx + 0.02, yb - 0.004, cz - 0.04),
              (cx + 0.22, yb - 0.004, cz - 0.15)], 0.004, mat("#efe8dc", rough=0.3))
        cyl(0.014, 0.03, loc=(cx, -0.02, cz + h / 2 + 0.06), m=mat("#6f6355", metal=0.6, rough=0.4), rot=(math.pi / 2, 0, 0), bevel=0.004, verts=16)
        # 기울어 걸린 액자
        objs = [o for o in set(bpy.data.objects) - g0]
        piv = bpy.data.objects.new("tilt", None); bpy.context.collection.objects.link(piv)
        piv.location = (cx, 0, cz)
        for o in objs:
            if o.name.startswith("Cylinder"):
                continue
            o.parent = piv; o.location = Vector(o.location) - Vector((cx, 0, cz))
        piv.rotation_euler = (0, math.radians(8), 0)
        return
    # 걸이 끈 + 못
    tube([(cx - 0.2, -0.01, cz + h / 2 - 0.02), (cx, -0.01, cz + h / 2 + 0.12), (cx + 0.2, -0.01, cz + h / 2 - 0.02)], 0.005,
         mat("#7a5a3a", rough=0.6))
    sphere(0.018, loc=(cx, -0.012, cz + h / 2 + 0.12), m=mat("#cbb79a", metal=0.8, rough=0.3))
    if st == 1:
        wall_slab(heart_pts(cx, cz - 0.01, 0.17), 0.03, paint("#ff8fa3", rough=0.3, coat=0.6), yb - 0.01, bevel=0.012)
        for (x, z) in ((cx - 0.17, cz + 0.13), (cx + 0.18, cz - 0.12), (cx + 0.16, cz + 0.14)):
            wall_slab(heart_pts(x, z, 0.035), 0.012, paint("#ffc2cf", rough=0.4), yb - 0.004, bevel=0.004)
    elif st == 2:
        x0, z0 = cx - iw / 2, cz - ih / 2
        wall_slab([(x0, z0), (x0 + 0.17, z0 + 0.25), (x0 + 0.26, z0 + 0.16), (x0 + 0.4, z0 + 0.33), (x0 + iw, z0 + 0.06), (x0 + iw, z0)],
                  0.02, paint("#8fd3b6", rough=0.5), yb - 0.006, bevel=0.006)
        wall_slab([(x0 + 0.33, z0 + 0.24), (x0 + 0.4, z0 + 0.33), (x0 + 0.47, z0 + 0.24), (x0 + 0.43, z0 + 0.26), (x0 + 0.4, z0 + 0.22)],
                  0.01, paint(CREAM, rough=0.4), yb - 0.018, bevel=0.003)
        wall_slab([(x0, z0), (x0, z0 + 0.1), (x0 + 0.2, z0 + 0.04), (x0 + 0.36, z0 + 0.11), (x0 + iw, z0 + 0.02), (x0 + iw, z0)],
                  0.012, paint("#6cbf95", rough=0.5), yb - 0.02, bevel=0.004)
        wall_slab(ellipse_pts(x0 + 0.1, z0 + ih - 0.1, 0.05, 0.05), 0.016, paint("#ffd36e", rough=0.3), yb - 0.006, bevel=0.005)
    else:
        orange = paint("#ffb648", rough=0.45, coat=0.3)
        hz = cz - 0.03
        wall_slab(ellipse_pts(cx, hz, 0.16, 0.12), 0.03, orange, yb - 0.01, bevel=0.012)
        for sx in (-1, 1):
            wall_slab([(cx + sx * 0.15, hz + 0.04), (cx + sx * 0.13, hz + 0.21), (cx + sx * 0.04, hz + 0.1)], 0.026, orange, yb - 0.01, bevel=0.008)
            wall_slab([(cx + sx * 0.13, hz + 0.08), (cx + sx * 0.125, hz + 0.16), (cx + sx * 0.08, hz + 0.1)], 0.01, paint("#ffc6d0"), yb - 0.026, bevel=0.003)
            sphere(0.022, loc=(cx + sx * 0.065, yb - 0.03, hz + 0.02), m=mat(INK, rough=0.2), scale=(1, 0.4, 1.2))
            sphere(0.022, loc=(cx + sx * 0.1, yb - 0.028, hz - 0.045), m=mat("#ff9aa8", rough=0.6), scale=(1.2, 0.3, 0.8))
            for dz in (-0.01, -0.04):
                tube([(cx + sx * 0.12, yb - 0.03, hz + dz), (cx + sx * 0.21, yb - 0.03, hz + dz * 1.6)], 0.003, mat("#8a5a3a"))
        sphere(0.016, loc=(cx, yb - 0.03, hz - 0.025), m=mat("#f2788f", rough=0.3), scale=(1.3, 0.4, 0.9))


# ───────────────────────── 선반 ─────────────────────────

def build_shelf(st):
    sx0, sx1 = SHELF_X; L = sx1 - sx0; cx = (sx0 + sx1) / 2
    th = 0.07
    if st == 0:
        bm = stained("#a8987f", "#8a7c66", scale=6, thr=0.5, rough=0.75)
    else:
        bm = [None, paint(CREAM, rough=0.35, coat=0.4), wood("#d9a46c", rough=0.45), paint("#a9e0c8", rough=0.35, coat=0.4)][st]
    box((L, SHELF_D, th), loc=(cx, -SHELF_D / 2, SHELF_Z - th / 2), m=bm, bevel=0.022)
    brm = [mat("#8c8174", metal=0.7, rough=0.55), paint("#f3e6d3", rough=0.4), wood("#b8804a"), paint("#8fcdb2", rough=0.4)][st]
    brackets = (sx0 + 0.2, sx1 - 0.2) if st else (sx0 + 0.2,)
    for bx in brackets:
        pts = [(0, 0), (-0.24, 0), (-0.24, -0.03), (-0.05, -0.22), (0, -0.22)]
        slab([(z, y) for (y, z) in [(0, 0), (-0.26, 0), (-0.26, -0.04), (-0.05, -0.24), (0, -0.24)]], 0.035, brm,
             loc=(bx, 0, SHELF_Z - th), rot=(0, -math.pi / 2, 0), bevel=0.008)
    if st == 0:
        # 한쪽 받침이 없어 테이프로 버팀
        tape = mat("#e2d3b0", rough=0.6)
        for i, a in enumerate((0.5, -0.4)):
            box((0.05, 0.006, 0.3), loc=(sx1 - 0.22 + i * 0.07, -0.004, SHELF_Z - 0.1), m=tape, bevel=0.002, rot=(0, a, 0))
        tube([(sx1 - 0.3, -0.004, SHELF_Z - 0.12), (sx1 - 0.25, -0.004, SHELF_Z - 0.3), (sx1 - 0.32, -0.004, SHELF_Z - 0.42)], 0.006,
             mat("#8f8170"))
    elif st == 2:
        rnd = random.Random(3)
        stem = mat("#4f8f5a", rough=0.6)
        lm = [paint("#6cbf7e", rough=0.4, coat=0.3), paint("#4fa265", rough=0.4, coat=0.3)]
        for k, x in enumerate([sx0 + 0.12 + i * 0.17 for i in range(7)]):
            drop = 0.25 + 0.3 * ((k * 37) % 5) / 4
            pts = [(x, -SHELF_D - 0.01, SHELF_Z - 0.01)]
            for j in range(1, 6):
                t = j / 5
                pts.append((x + 0.05 * math.sin(t * 5 + k), -SHELF_D - 0.03 - 0.02 * t, SHELF_Z - 0.03 - drop * t))
            tube(pts, 0.007, stem)
            for j in range(1, 6):
                t = j / 5.2
                px = x + 0.05 * math.sin(t * 5 + k); pz = SHELF_Z - 0.04 - drop * t
                side = 1 if j % 2 else -1
                o = slab(heart_pts(0, 0, 0.05), 0.012, lm[j % 2], loc=(px + side * 0.03, -SHELF_D - 0.06, pz),
                         rot=(math.pi / 2 + rnd.uniform(-0.3, 0.3), 0, math.pi + side * 0.5 + rnd.uniform(-0.3, 0.3)), bevel=0.004)
        # 선반 위 가장자리를 따라 기는 잎
        for i in range(9):
            x = sx0 + 0.08 + i * 0.13
            slab(heart_pts(0, 0, 0.045), 0.012, lm[i % 2], loc=(x, -SHELF_D + 0.01, SHELF_Z + 0.004),
                 rot=(0.1, 0, rnd.uniform(-0.6, 0.6)), bevel=0.004)
    elif st == 3:
        bulbs((sx0 + 0.02, -SHELF_D - 0.02, SHELF_Z - 0.06), (sx1 - 0.02, -SHELF_D - 0.02, SHELF_Z - 0.06), 0.2, 8, 0.034,
              ["#ffe08a", "#ffb3c1", "#a9dcff", "#bff0d4"], emit=5.0)


# ───────────────────────── 스탠드 ─────────────────────────

def build_lamp(st):
    x, y = LAMP_C
    warm = "#fff0c8"
    if st == 0:
        metal = mat("#8c8174", metal=0.7, rough=0.5)
        cyl(0.17, 0.04, loc=(x, y, 0.02), m=metal, bevel=0.012)
        tube([(x, y, 0.03), (x, y, 0.8), (x + 0.02, y, 1.25), (x + 0.12, y + 0.02, 1.45), (x + 0.24, y + 0.03, 1.4)], 0.018, metal)
        cyl(0.03, 0.06, loc=(x + 0.26, y + 0.03, 1.36), m=metal, bevel=0.006, verts=16)
        sphere(0.07, loc=(x + 0.27, y + 0.03, 1.27), m=mat("#f2ead6", rough=0.25, emit=0.6), scale=(1, 1, 1.2))
        tube([(x, y, 0.1), (x + 0.25, y + 0.15, 0.01), (x + 0.6, y + 0.1, 0.01)], 0.009, mat("#4a4038"))
        tape = mat("#e2d3b0", rough=0.6)
        cyl(0.03, 0.08, loc=(x + 0.01, y, 0.95), m=tape, bevel=0.005, verts=20)
        return
    if st == 1:
        w = wood("#c98f5a", rough=0.4)
        cyl(0.19, 0.05, loc=(x, y, 0.025), m=w, bevel=0.018)
        cyl(0.022, 1.3, loc=(x, y, 0.7), m=w, bevel=0.006, verts=24)
        lathe([(0.19, 1.22), (0.2, 1.23), (0.2, 1.58), (0.19, 1.59), (0.18, 1.59), (0.185, 1.23)],
              mat("#fff1d6", rough=0.7, sheen=0.3, emit=0.5), loc=(x, y, 0))
        sphere(0.07, loc=(x, y, 1.3), m=mat(warm, emit=6.0))
        return
    if st == 2:
        w = wood("#d9a46c", rough=0.4)
        for a in (90, 210, 330):
            t = math.radians(a)
            tube([(x + 0.3 * math.cos(t), y + 0.3 * math.sin(t), 0.0), (x + 0.03 * math.cos(t), y + 0.03 * math.sin(t), 1.15)], 0.02, w)
        sphere(0.04, loc=(x, y, 1.16), m=mat("#cbb79a", metal=0.8, rough=0.3))
        shade = paint("#ffd36e", rough=0.35, coat=0.5)
        o = lathe([(0.0, 1.5), (0.08, 1.49), (0.17, 1.42), (0.23, 1.3), (0.245, 1.22), (0.225, 1.22), (0.21, 1.29), (0.155, 1.4),
                   (0.07, 1.465), (0.0, 1.47)], shade)
        o.location = (x, y, 0)
        sphere(0.06, loc=(x, y, 1.25), m=mat(warm, emit=6.0))
        return
    # 버섯 램프
    stem = paint("#fff1dc", rough=0.45, coat=0.3)
    o = lathe([(0.0, 0.0), (0.2, 0.0), (0.21, 0.03), (0.17, 0.08), (0.1, 0.16), (0.085, 0.4), (0.08, 0.9), (0.09, 1.08), (0.0, 1.08)], stem)
    o.location = (x, y, 0)
    cap = paint("#ff8fa3", rough=0.35, coat=0.5)
    o = lathe([(0.0, 1.55), (0.12, 1.53), (0.24, 1.44), (0.31, 1.3), (0.325, 1.16), (0.3, 1.11), (0.2, 1.12), (0.0, 1.1)], cap)
    o.location = (x, y, 0)
    o = lathe([(0.0, 1.105), (0.3, 1.115), (0.0, 1.12)], mat("#fff0d0", rough=0.6, emit=3.0))
    o.location = (x, y, 0)
    dm = paint(CREAM, rough=0.4)
    for (a, e, r) in ((0.3, 0.55, 0.05), (1.6, 0.35, 0.04), (2.6, 0.7, 0.045), (-0.9, 0.5, 0.04), (-2.2, 0.3, 0.05), (4.0, 0.85, 0.035)):
        rr = 0.31 * math.cos(e) + 0.02; zz = 1.16 + 0.37 * math.sin(e)
        p = Vector((x + rr * math.cos(a), y + rr * math.sin(a), zz))
        n = (p - Vector((x, y, 1.12))).normalized()
        s = sphere(r, loc=p, m=dm, scale=(1, 1, 0.35))
        s.rotation_euler = n.to_track_quat("Z", "Y").to_euler()


# ───────────────────────── 소파 ─────────────────────────

def build_sofa(st):
    yb, yf = SOFA_Y
    X = SOFA_X
    col, deep, light = [("#a39280", "#8f7e6b", "#b6a693"), ("#9fd0ff", "#7fb6ee", "#c4e3ff"),
                        ("#ffb81a", "#e89a00", "#ffc93d"), ("#f7a0b6", "#e88aa4", "#ffc0d0")][st]
    sheen = 0.9 if st == 3 else 0.5
    c, dk, lt = fab(col, sheen=sheen), fab(deep, sheen=sheen), fab(light, sheen=sheen)
    legm = [wood("#6f5a48"), wood("#c98f5a"), wood("#a86d3c"), mat("#e0b85a", metal=1.0, rough=0.25)][st]
    # 다리
    for lx in (-X + 0.14, X - 0.14):
        for ly in (yb - 0.12, yf + 0.12):
            if st == 3:
                cyl(0.03, 0.12, loc=(lx, ly, 0.06), m=legm, r2=0.018, bevel=0.006, verts=24)
            else:
                cyl(0.04, 0.12, loc=(lx, ly, 0.06), m=legm, r2=0.03, bevel=0.01, verts=24)
    # 몸통 (앉는 받침)
    box((2 * X - 0.1, yb - yf, 0.24), loc=(0, (yb + yf) / 2, 0.23), m=dk, bevel=0.07)
    # 등받이
    back_top = 0.98
    if st == 3:  # 둥근 가리비 등받이
        box((2 * X - 0.2, 0.24, back_top - 0.3), loc=(0, yb - 0.12, (back_top + 0.3) / 2 - 0.04), m=c, bevel=0.1)
        for i in range(5):
            xx = -0.9 + 0.45 * i
            sphere(0.24, loc=(xx, yb - 0.13, back_top - 0.1), m=c, scale=(1, 0.5, 0.55))
    else:
        box((2 * X - 0.2, 0.24, back_top - 0.3), loc=(0, yb - 0.12, (back_top + 0.3) / 2), m=c, bevel=0.1)
    # 팔걸이
    for sx in (-1, 1):
        ax = sx * (X - 0.16)
        if st == 2:
            box((0.3, yb - yf, 0.5), loc=(ax, (yb + yf) / 2, 0.39), m=c, bevel=0.08)
        else:
            box((0.28, yb - yf - 0.04, 0.46), loc=(ax, (yb + yf) / 2, 0.33), m=c, bevel=0.08)
            cyl(0.16, yb - yf - 0.02, loc=(ax + sx * 0.02, (yb + yf) / 2, 0.58), m=c, rot=(math.pi / 2, 0, 0), bevel=0.08, verts=40)
    # 앉는 쿠션 두 개 (윗면 SEAT_Z, 모든 스타일 같다)
    cw = (2 * (X - 0.3)) / 2
    for sx in (-1, 1):
        box((cw - 0.02, yb - yf - 0.26, 0.17), loc=(sx * cw / 2, yf + (yb - yf - 0.26) / 2 + 0.005, SEAT_Z - 0.085), m=lt, bevel=0.07)
    # 등 쿠션
    for sx in (-1, 1):
        if st == 2:  # 세로 골 등받이
            for k in range(4):
                xx = sx * (0.13 + 0.26 * k)
                box((0.25, 0.16, 0.5), loc=(xx, yb - 0.31, 0.72), m=lt, bevel=0.1, rot=(-0.12, 0, 0))
        else:
            box((cw - 0.04, 0.17, 0.44), loc=(sx * cw / 2, yb - 0.31, 0.72), m=lt, bevel=0.09, rot=(-0.14, 0, 0))
    if st == 3:  # 단추 누빔
        bt = paint("#d9668c", rough=0.4)
        for sx in (-1, 1):
            for (bx, bz) in ((0.25, 0.8), (0.65, 0.8), (0.45, 0.62), (0.05, 0.62), (0.85, 0.62)):
                if bx > cw - 0.08:
                    continue
                sphere(0.034, loc=(sx * bx, yb - 0.395 + (bz - 0.72) * 0.14, bz), m=bt)
    if st == 1:  # 쿠션 두 개 (구석)
        pm = fab("#fff1d0", sheen=0.6)
        for sx in (-1, 1):
            o = sphere(0.2, loc=(sx * 0.86, yb - 0.5, 0.66), m=pm if sx < 0 else fab("#ffd0da", sheen=0.6), scale=(0.9, 0.42, 0.85))
            o.rotation_euler = (-0.25, sx * 0.25, sx * 0.2)
    if st == 2:  # 체크 담요 걸침 (오른쪽 팔걸이)
        bl = pattern(CREAM, "#9ccbe8", "checker", scale=14, rough=0.85, coat=0.0)
        box((0.36, yb - yf - 0.1, 0.04), loc=(X - 0.16, (yb + yf) / 2, 0.76), m=bl, bevel=0.015)
        box((0.04, yb - yf - 0.1, 0.32), loc=(X + 0.01, (yb + yf) / 2, 0.6), m=bl, bevel=0.015)
    if st == 0:
        # 덧댄 헝겊 + 바느질 + 빠져나온 솜
        patch = fab("#c9b08f")
        box((0.3, 0.02, 0.22), loc=(0.42, yb - 0.4, 0.74), m=patch, bevel=0.006, rot=(-0.14, 0.15, 0))
        st_m = mat("#5a4a3e", rough=0.6)
        for i in range(5):
            box((0.035, 0.012, 0.008), loc=(0.29 + i * 0.065, yb - 0.415 - 0.0, 0.855 + 0.01 * i), m=st_m, bevel=0.002, rot=(-0.14, 0.15, 0))
        stuff = fab(CREAM, sheen=0.3)
        for (dx, dz, r) in ((0, 0, 0.05), (0.04, 0.015, 0.035), (-0.035, 0.01, 0.03)):
            sphere(r, loc=(-1.1 + dx, yf + 0.25, 0.73 + dz), m=stuff)
        box((0.16, 0.006, 0.05), loc=(-0.6, yf - 0.002, 0.24), m=mat("#e2d3b0", rough=0.6), bevel=0.002, rot=(0, 0.3, 0))


# ───────────────────────── 큰 화분 ─────────────────────────

def pot(colr, rough=0.35, crack=False):
    pm = paint(colr, rough=rough, coat=0.4)
    o = lathe([(0.0, 0.0), (0.17, 0.0), (0.19, 0.02), (0.25, 0.36), (0.28, 0.37), (0.29, 0.45), (0.27, 0.46), (0.245, 0.42), (0.0, 0.42)], pm)
    o.location = (*PLANT_C, 0)
    cyl(0.245, 0.02, loc=(*PLANT_C, 0.41), m=mat("#6b4a33", rough=0.9), bevel=0)
    if crack:
        x, y = PLANT_C
        tube([(x - 0.08, y - 0.27, 0.42), (x - 0.04, y - 0.25, 0.3), (x - 0.08, y - 0.235, 0.2)], 0.007, mat("#5d5246"))


def build_plant(st):
    x, y = PLANT_C
    rnd = random.Random(11 + st)
    if st == 0:
        pot("#a89884", rough=0.6, crack=True)
        stem = mat("#8f8655", rough=0.7)
        lm = mat("#c7b46e", rough=0.7)
        for (dx, dy, top, ex) in ((-0.05, 0.0, 0.85, -0.25), (0.05, 0.03, 0.75, 0.22), (0.0, -0.05, 0.95, 0.05)):
            pts = [(x + dx, y + dy, 0.42), (x + dx, y + dy, top), (x + dx + ex * 0.6, y + dy - 0.05, top + 0.05), (x + dx + ex, y + dy - 0.1, top - 0.12)]
            tube(pts, 0.012, stem)
            leaf(0.18, 0.06, lm, (x + dx + ex, y + dy - 0.1, top - 0.12), rz=math.atan2(-0.1, ex) + 0.3, tilt=-1.0)
        leaf(0.16, 0.06, mat("#b39a5e", rough=0.8), (x - 0.45, y - 0.25, 0.012), rz=0.6, tilt=0.0)
        return
    if st == 1:  # 고무나무
        pot("#d9845a", rough=0.4)
        trunk = wood("#7a5a3a", rough=0.6)
        tube([(x, y, 0.4), (x - 0.02, y, 0.8), (x + 0.02, y, 1.15), (x, y, 1.4)], 0.025, trunk)
        tube([(x, y, 0.75), (x + 0.12, y - 0.05, 0.95), (x + 0.22, y - 0.08, 1.12)], 0.016, trunk)
        lm = [paint("#3f8f5a", rough=0.25, coat=0.7), paint("#56a56c", rough=0.25, coat=0.7)]
        spec = [(1.42, 0.0, 1.35), (1.3, 1.9, 0.9), (1.25, 4.0, 0.9), (1.12, 0.8, 0.7), (1.05, 3.0, 0.75), (0.95, 5.2, 0.8),
                (0.86, 2.2, 0.7), (0.8, 4.6, 0.75), (0.7, 1.2, 0.8), (0.62, 3.6, 0.7), (1.15, 5.8, 0.6)]
        for i, (z, a, tilt) in enumerate(spec):
            ox = x + (0.18 if 0.95 < z < 1.2 and i % 2 else 0)
            leaf(0.4, 0.14, lm[i % 2], (ox, y, z), rz=a + rnd.uniform(-0.2, 0.2), tilt=tilt - 1.0, depth=0.02, bend=0.5)
        return
    if st == 2:  # 산세베리아
        pot(CREAM, rough=0.3)
        lm = [paint("#3f8a58", rough=0.4, coat=0.4), paint("#5aa86e", rough=0.4, coat=0.4)]
        edge = paint("#d9e98a", rough=0.4)
        for i, (dx, dy, h, rz, lean) in enumerate(((-0.1, 0.02, 0.95, 0.3, -0.12), (-0.03, -0.06, 1.15, -0.2, 0.0), (0.06, 0.03, 1.05, 0.6, 0.1),
                                                    (0.12, -0.05, 0.85, -0.5, 0.2), (0.0, 0.08, 0.8, 1.3, 0.05), (-0.13, -0.08, 0.7, 2.0, -0.2))):
            w = 0.085
            pts = [(-w, 0), (-w * 1.1, h * 0.35), (-w * 0.7, h * 0.8), (0, h), (w * 0.7, h * 0.8), (w * 1.1, h * 0.35), (w, 0)]
            o = slab(pts, 0.05, lm[i % 2], loc=(x + dx, y + dy, 0.38), rot=(math.pi / 2 - lean * 0.0, lean, rz), bevel=0.012)
            o.rotation_euler = (math.pi / 2, lean, rz)
            e = slab([(p[0] * 1.08, p[1] * 0.99) for p in pts], 0.03, edge, loc=(x + dx, y + dy, 0.381), bevel=0.006)
            e.rotation_euler = (math.pi / 2, lean, rz)
        return
    # 야자
    pot("#8ec5ff", rough=0.3)
    trunk = wood("#9a7048", rough=0.7)
    tpts = [(x, y, 0.4), (x - 0.03, y, 0.7), (x - 0.02, y, 0.95), (x + 0.02, y, 1.12)]
    tube(tpts, 0.035, trunk)
    for k in range(5):
        torus(0.038, 0.01, loc=(x - 0.025 + 0.01 * k / 5, y, 0.5 + 0.12 * k), m=wood("#7a5a3a"))
    lm = [paint("#5fb47a", rough=0.4, coat=0.3), paint("#7cc490", rough=0.4, coat=0.3)]
    top = Vector((x + 0.02, y, 1.12))
    for f in range(7):
        a = f * 2 * math.pi / 7 + 0.3
        d = Vector((math.cos(a), math.sin(a) * 0.8, 0))
        L = 0.55 + 0.08 * (f % 2)
        pts = []
        for j in range(6):
            t = j / 5
            p = top + d * (L * t) + Vector((0, 0, 0.2 * math.sin(t * math.pi * 0.8) - 0.45 * t * t))
            pts.append(tuple(p))
        tube(pts, 0.01, lm[0])
        for j in range(2, 12):
            t = j / 12
            p = top + d * (L * t) + Vector((0, 0, 0.2 * math.sin(t * math.pi * 0.8) - 0.45 * t * t))
            ll = 0.2 * (1 - 0.6 * t)
            for side in (-1, 1):
                leaf(ll, 0.03, lm[(j + side) % 2], tuple(p), rz=a + side * 1.1, tilt=-0.5 - 0.8 * t, depth=0.01)
    # 꼭대기 잎이 선반에 닿지 않게: 잎 끝 높이 확인은 build 후 check()


# ───────────────────────── 러그 ─────────────────────────

def build_rug(st):
    cx, cy = RUG_C
    if st == 0:
        return  # 러그 없음 (빈 그림)
    if st == 1:  # 동그란 베이지 (땋은 러그)
        cols = ["#f1dbb0", "#e2c690", "#ead1a0", "#d9b97f"]
        n = 9
        for i in range(n):
            R = 0.12 + i * 0.165
            o = torus(R, 0.085, loc=(cx, cy, 0.021), m=fab(cols[i % 4], rough=0.9, sheen=0.4))
            o.scale = (1.0, 0.68, 0.25)
        cyl(1.0, 0.02, loc=(cx, cy, 0.01), m=fab(cols[0], rough=0.9), bevel=0.006).scale = (0.12 + (n - 1) * 0.165, (0.12 + (n - 1) * 0.165) * 0.68, 1)
        return
    if st == 2:  # 민트 줄무늬 + 술
        w, d = 3.0, 2.05
        nb = NB("rugstripe")
        g = nb.N.new("ShaderNodeNewGeometry")
        sx = nb.N.new("ShaderNodeSeparateXYZ"); nb.L.new(g.outputs["Position"], sx.inputs[0])
        f = nb.math("LESS_THAN", nb.math("FRACT", nb.math("MULTIPLY", sx.outputs[0], 2.4)), 0.45)
        col = nb.mix(f, "#e6f6ec", "#86d4b2")
        col = grime(nb, col, g.outputs["Position"], "#fff3e3", scale=30, thr=0.6, amt=0.25)
        rm = nb.done(col, rough=0.9); rm.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.6
        box((w, d, 0.03), loc=(cx, cy, 0.015), m=rm, bevel=0.012)
        fm = fab(CREAM, rough=0.9)
        for side in (-1, 1):
            for i in range(24):
                yy = cy - d / 2 + 0.06 + i * (d - 0.12) / 23
                box((0.1, 0.02, 0.012), loc=(cx + side * (w / 2 + 0.045), yy, 0.006), m=fm, bevel=0.004)
        return
    # 우주
    w, d = 3.0, 2.05
    box((w, d, 0.03), loc=(cx, cy, 0.015), m=fab("#27305c", rough=0.85, sheen=0.5), bevel=0.014)
    box((w - 0.12, d - 0.12, 0.004), loc=(cx, cy, 0.031), m=fab("#323d74", rough=0.85), bevel=0.0)
    sm = paint("#ffd36e", rough=0.4)
    for (x, y, r) in ((-1.15, -1.55, 0.1), (-0.6, -3.05, 0.08), (1.1, -1.6, 0.09), (1.25, -2.95, 0.11), (-1.25, -2.6, 0.07),
                      (0.75, -3.15, 0.06), (-0.2, -1.45, 0.06), (0.4, -1.75, 0.05), (-0.9, -2.15, 0.05)):
        slab(star_pts(x, y, r, r * 0.45), 0.012, sm, loc=(0, 0, 0.039), bevel=0.003)
    for (x, y) in ((-0.4, -2.1), (0.9, -2.3), (-1.3, -3.1), (0.2, -3.2), (1.35, -2.1)):
        cyl(0.02, 0.008, loc=(x, y, 0.036), m=paint(CREAM), bevel=0, verts=12)
    sphere(0.17, loc=(1.05, -2.0, 0.04), m=paint("#ffb648", rough=0.5), scale=(1, 1, 0.12))
    o = torus(0.27, 0.025, loc=(1.05, -2.0, 0.05), m=paint("#ff8f8f", rough=0.5)); o.scale = (1, 0.7, 0.3); o.rotation_euler = (0, 0, -0.3)
    sphere(0.1, loc=(-0.95, -1.85, 0.036), m=paint("#e9e4ff", rough=0.5), scale=(1, 1, 0.12))


# ───────────────────────── 탁자 ─────────────────────────

def build_table(st):
    cx, cy = TABLE_C
    if st == 0:  # 종이 상자 탁자
        cb = mat("#d3a971", rough=0.75)
        cb2 = mat("#c39760", rough=0.75)
        box((1.2, 0.72, TABLE_Z - 0.01), loc=(cx, cy, (TABLE_Z - 0.01) / 2), m=cb, bevel=0.01)
        box((1.2, 0.72, 0.012), loc=(cx, cy, TABLE_Z - 0.006), m=cb2, bevel=0.004)
        tape = mat("#e9d8ae", rough=0.35, coat=0.3)
        box((0.12, 0.74, 0.006), loc=(cx, cy, TABLE_Z + 0.002), m=tape, bevel=0.002)
        box((0.12, 0.006, 0.12), loc=(cx, cy - 0.363, TABLE_Z - 0.06), m=tape, bevel=0.002)
        # 옆으로 늘어진 덮개
        for sx in (-1, 1):
            box((0.012, 0.7, 0.22), loc=(cx + sx * 0.615, cy, TABLE_Z - 0.12), m=cb2, bevel=0.004, rot=(0, sx * 0.12, 0))
        # 스티커 + 찌그러진 자국
        box((0.26, 0.006, 0.13), loc=(cx - 0.3, cy - 0.362, 0.2), m=mat("#f3e6cf", rough=0.6), bevel=0.003)
        box((0.07, 0.008, 0.07), loc=(cx - 0.38, cy - 0.365, 0.2), m=mat("#e88a7a", rough=0.6), bevel=0.003)
        tube([(cx + 0.25, cy - 0.362, 0.32), (cx + 0.32, cy - 0.362, 0.2), (cx + 0.42, cy - 0.362, 0.16)], 0.006, mat("#a87d4c"))
        return
    if st == 1:  # 원목
        w = wood("#d9a46c", rough=0.4); w2 = wood("#c08550", rough=0.45)
        box((1.42, 0.78, 0.075), loc=(cx, cy, TABLE_Z - 0.0375), m=w, bevel=0.03)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl(0.04, TABLE_Z - 0.07, loc=(cx + sx * 0.6, cy + sy * 0.3, (TABLE_Z - 0.07) / 2), m=w2, r2=0.05, bevel=0.01, verts=24)
        box((1.2, 0.62, 0.035), loc=(cx, cy, 0.13), m=w2, bevel=0.012)
        return
    if st == 2:  # 하얀 원형
        wm = paint("#fff4e8", rough=0.3, coat=0.6)
        cyl(0.58, 0.06, loc=(cx, cy, TABLE_Z - 0.03), m=wm, bevel=0.025, verts=96)
        cyl(0.5, 0.02, loc=(cx, cy, TABLE_Z - 0.07), m=wood("#e8c89a"), bevel=0.008, verts=96)
        lw = wood("#e8c89a", rough=0.4)
        for a in (90, 210, 330):
            t = math.radians(a)
            tube([(cx + 0.36 * math.cos(t), cy + 0.36 * math.sin(t), TABLE_Z - 0.07),
                  (cx + 0.6 * math.cos(t), cy + 0.6 * math.sin(t), 0.0)], 0.028, lw)
        return
    # 민트 서랍
    mm = paint("#a9e0c8", rough=0.35, coat=0.5); top = paint("#cdeedd", rough=0.3, coat=0.5)
    box((1.36, 0.74, 0.05), loc=(cx, cy, TABLE_Z - 0.025), m=top, bevel=0.02)
    box((1.26, 0.66, 0.2), loc=(cx, cy, TABLE_Z - 0.15), m=mm, bevel=0.02)
    for sx in (-1, 1):
        box((0.5, 0.03, 0.14), loc=(cx + sx * 0.29, cy - 0.33, TABLE_Z - 0.15), m=top, bevel=0.015)
        sphere(0.028, loc=(cx + sx * 0.29, cy - 0.36, TABLE_Z - 0.15), m=mat("#e0b85a", metal=1.0, rough=0.25))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(0.035, 0.18, loc=(cx + sx * 0.56, cy + sy * 0.26, 0.09), m=mm, r2=0.025, bevel=0.008, verts=24)


# ───────────────────────── 조립 ─────────────────────────

W2 = rk.W / 2
BUILD = {"wall": build_wall, "floor": build_floor, "window": build_window, "frame": build_frame, "shelf": build_shelf,
         "lamp": build_lamp, "sofa": build_sofa, "plant": build_plant, "rug": build_rug, "table": build_table}


def surfaces():
    sx0, sx1 = SHELF_X
    x0, x1 = WIN[0], WIN[1]
    tx, ty = TABLE_C
    lines = [
        rk.surface_line([(sx0 + 0.16, -0.16, SHELF_Z), (sx1 - 0.16, -0.16, SHELF_Z)], 0.6, 0.85, "선반 위"),
        rk.surface_line([(x0 + 0.16, -0.1, SILL_Z), (x1 - 0.16, -0.1, SILL_Z)], 0.6, 0.85, "창턱"),
        rk.surface_line([(-0.62, -0.62, SEAT_Z), (0.62, -0.62, SEAT_Z), (-0.62, -0.78, SEAT_Z), (0.62, -0.78, SEAT_Z)], 1.8, 0.9, "소파 위"),
        rk.surface_line([(-1.05, -1.32, 0), (1.05, -1.32, 0), (-1.05, -1.6, 0), (1.05, -1.6, 0)], 1.8, 1.0, "소파 앞 바닥"),
        rk.surface_line([(tx - 0.38, ty + 0.12, TABLE_Z), (tx + 0.38, ty + 0.12, TABLE_Z), (tx - 0.38, ty - 0.14, TABLE_Z),
                         (tx + 0.38, ty - 0.14, TABLE_Z)], 1.5, 0.9, "탁자 위"),
        rk.surface_line([(-1.75, -2.0, 0), (-1.05, -2.0, 0), (-1.5, -3.75, 0), (-1.05, -3.75, 0)], 1.5, 1.05, "왼쪽 바닥"),
        rk.surface_line([(1.05, -2.0, 0), (1.75, -2.0, 0), (1.05, -3.75, 0), (1.5, -3.75, 0)], 1.5, 1.05, "오른쪽 바닥"),
        rk.surface_line([(-0.75, -3.4, 0), (0.75, -3.4, 0), (-0.75, -3.85, 0), (0.75, -3.85, 0)], 1.6, 1.05, "탁자 앞 바닥"),
    ]
    return lines


def main():
    args = sys.argv[1:]
    preview = "--preview" in args
    only = None
    if "--only" in args:
        only = set(args[args.index("--only") + 1].split(","))
    os.environ.setdefault("SAMPLES", "40")
    sc = rk.setup()
    sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
    sc.render.use_persistent_data = True
    for sid in LAYERS:
        for st in range(4):
            with slot(sid, st):
                BUILD[sid](st)
    bpy.context.view_layer.update()
    if not preview:
        rk.render_room(ROOM, LAYERS, only=only)
    if not only:
        for st in range(4):
            rk.render_preview(ROOM, LAYERS, st, os.path.join(rk.OUT, f"preview_{ROOM}_{st}.png"))
            print("ok preview", st, flush=True)
    print(f'layers: {LAYERS}')
    for l in surfaces():
        print(l)


if __name__ == "__main__":
    main()
