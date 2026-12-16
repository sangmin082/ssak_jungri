"""쿠션 5종 — 빵빵한 천 쿠션. 앞면이 카메라를 보도록 세우고 살짝 뒤로 기댄다."""
import math
import bpy
from kit import loop, lathe_mod, mat, pattern, cyl, sphere, torus, slab, lathe, group, puff, heart_pts, settle, hexcol

LEAN = (math.radians(74), 0, math.radians(-24))   # 세운 쿠션: 살짝 뒤로 기대고 3/4로 돈다


def cloth(c, sheen=0.15):
    return mat(c, rough=0.8, sheen=sheen)


def star_pts(R, r, n=5):
    pts = []
    for i in range(2 * n):
        a = math.pi / 2 + math.pi * i / n
        rr = R if i % 2 == 0 else r
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def gingham(base, ink, scale=7.0):
    """깅엄 체크: 가로·세로 띠가 겹친 곳이 진하다 (물체 x·y 좌표)."""
    m = bpy.data.materials.new("gingham"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.82
    b.inputs["Sheen Weight"].default_value = 0.5
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    bands = []
    for ax in ("X", "Y"):
        s = N.new("ShaderNodeMath"); s.operation = "SINE"
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = scale * math.pi
        L.new(sep.outputs[ax], k.inputs[0]); L.new(k.outputs[0], s.inputs[0])
        g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.0
        L.new(s.outputs[0], g.inputs[0]); bands.append(g)
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    L.new(bands[0].outputs[0], add.inputs[0]); L.new(bands[1].outputs[0], add.inputs[1])
    half = N.new("ShaderNodeMath"); half.operation = "MULTIPLY"; half.inputs[1].default_value = 0.5
    L.new(add.outputs[0], half.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = hexcol(base); mix.inputs[7].default_value = hexcol(ink)
    L.new(half.outputs[0], mix.inputs[0]); L.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def button(z, color, r=0.06):
    b = cyl(r, 0.03, loc=(0, 0, z - 0.012), m=mat(color, rough=0.35, coat=0.5), bevel=0.012)
    holes = [sphere(0.011, loc=(x, y, z + 0.004), m=mat("#2e2320", rough=0.5))
             for x, y in ((-0.018, 0.018), (0.018, 0.018), (-0.018, -0.018), (0.018, -0.018))]
    return [b] + holes


def v1():  # 분홍 하트 쿠션
    w, h, t = 1.0, 0.95, 0.52
    p = puff(w, h, t, m=cloth("#f4628a"))
    hz = t / 2 - 0.02
    hrt = slab(heart_pts(0.46), 0.06, m=mat("#e02a4c", rough=0.6, sheen=0.2), loc=(0, -0.02, hz), bevel=0.025, subsurf=1)
    group([p, hrt], rot=LEAN); settle()


def v2():  # 술 달린 민트 쿠션 + 크림 띠
    w, h, t = 1.0, 0.95, 0.50
    mint = cloth("#34bc93")
    objs = [puff(w, h, t, m=mint)]
    objs += button(t / 2 + 0.015, "#f3b54a", r=0.07)
    gold = mat("#f3c25a", rough=0.75, sheen=0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * w / 2 * 0.99, sy * h / 2 * 0.99
            ang = math.atan2(sy, sx)
            objs.append(sphere(0.045, loc=(cx, cy, 0), m=gold))
            d = 0.10
            objs.append(cyl(0.025, 0.17, r2=0.065, loc=(cx + math.cos(ang) * d, cy + math.sin(ang) * d, 0),
                            m=gold, bevel=0.02, rot=(0, math.pi / 2, ang)))
    group(objs, rot=LEAN); settle()


def v3():  # 노란 동그란 방석
    yel = cloth("#ffc81e")
    R, H = 0.60, 0.40
    prof = [(0.0, 0.05), (0.2, 0.03), (0.42, 0.0), (R - 0.05, 0.02), (R + 0.03, H * 0.5),
            (R - 0.05, H - 0.02), (0.42, H), (0.2, H - 0.03), (0.08, H - 0.07), (0.0, H - 0.08)]
    body = lathe_mod(prof, lambda a, z: 1 + 0.022 * math.cos(8 * a), m=yel, steps=128)
    btn = button(H - 0.055, "#e8405e", r=0.11)
    rr = lambda a, R0: R0 * (1 + 0.022 * math.cos(8 * a))
    pipe = loop([(rr(a, R + 0.035) * math.cos(a), rr(a, R + 0.035) * math.sin(a), H * 0.5)
                 for a in [2 * math.pi * i / 96 for i in range(96)]], 0.03, m=cloth("#f39a1e"))
    seam = loop([(rr(a, 0.36) * math.cos(a), rr(a, 0.36) * math.sin(a), H - 0.004)
                 for a in [2 * math.pi * i / 96 for i in range(96)]], 0.012, m=cloth("#f39a1e"))
    group([body, pipe, seam] + btn, rot=(math.radians(10), 0, 0)); settle()


def v4():  # 파란 깅엄 체크 쿠션 + 단추
    w, h, t = 1.0, 0.95, 0.52
    p = puff(w, h, t, m=gingham("#f4f6ff", "#2f6ad4", scale=7.0))
    group([p] + button(t / 2 + 0.005, "#fff6ea", r=0.075), rot=LEAN); settle()


def v5():  # 보라 별 쿠션
    w, h, t = 1.0, 0.95, 0.52
    p = puff(w, h, t, m=cloth("#8a62e6"))
    st = slab(star_pts(0.30, 0.14), 0.06, m=mat("#ffc93a", rough=0.6, sheen=0.2), loc=(0, -0.01, t / 2 - 0.02),
              bevel=0.025, subsurf=1)
    group([p, st], rot=LEAN); settle()
