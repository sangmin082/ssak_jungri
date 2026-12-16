"""안경 5종 — 탁자에 펼쳐 놓은 안경. 테는 둥근 관, 알은 반짝이는 얇은 판, 다리는 뒤로 뻗는다."""
import math
from kit import mat, pattern, slab, loop, tube, group, heart_pts, settle, sphere


def ellipse(w, h, n=48):
    return [(w / 2 * math.cos(2 * math.pi * i / n), h / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]


def squircle(w, h, p=4.0, n=64):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((w / 2 * math.copysign(abs(c) ** (2 / p), c), h / 2 * math.copysign(abs(s) ** (2 / p), s)))
    return out


def cateye(w, h, n=64):
    """오른쪽 알 기준: 바깥(+x) 위 모서리가 치켜 올라간 고양이 눈 모양."""
    out = []
    for x, y in squircle(w, h, p=3.0, n=n):
        u = (x / (w / 2) + 1) / 2          # 0 안쪽 .. 1 바깥
        if y > 0:
            y += h * 0.42 * u ** 3
            x += w * 0.12 * u ** 4
        else:
            y *= 1 - 0.25 * u
        out.append((x, y))
    return out


def glasses(shape, w, h, gap, frame_m, lens_m, fr=0.032, bridge_z=None, temple_m=None, double=False, lens_off=0.0):
    """shape: 오른쪽 알 외곽선 [(x,z)] (가운데 원점). 왼쪽은 거울."""
    o = []
    cx = gap / 2 + w / 2
    zc = h / 2 + fr
    for s in (-1, 1):
        pts = [(s * x, z) for x, z in shape]
        if s < 0:
            pts = pts[::-1]
        o.append(loop([(s * cx + x, 0, zc + z) for x, z in pts], fr, m=frame_m))
        o.append(slab([(s * cx + x * 0.97, z * 0.97) for x, z in pts], 0.014, m=lens_m,
                      loc=(0, lens_off, zc), rot=(math.pi / 2, 0, 0), bevel=0.005))
    bz = zc + (bridge_z if bridge_z is not None else h * 0.12)
    o.append(tube([(-gap / 2 - fr, 0, bz), (0, -0.015, bz + 0.045), (gap / 2 + fr, 0, bz)], fr * 0.75, m=frame_m))
    if double:
        tz = zc + h / 2 - fr * 0.5
        o.append(tube([(-cx * 0.6, 0, tz), (0, -0.01, tz + 0.01), (cx * 0.6, 0, tz)], fr * 0.6, m=frame_m))
    tm = temple_m or frame_m
    xo = gap / 2 + w + fr * 0.4
    hz = zc + h * 0.22
    for s in (-1, 1):
        o.append(sphere(fr * 1.35, loc=(s * xo, 0.01, hz), m=tm, scale=(1, 1.4, 1.2)))
        o.append(tube([(s * xo, 0.0, hz), (s * (xo + 0.02), 0.25, hz), (s * (xo + 0.03), 0.55, hz - 0.02),
                       (s * (xo + 0.03), 0.70, hz - 0.10), (s * (xo + 0.025), 0.76, fr)], fr * 0.8, m=tm))
    group(o, rot=(0, 0, math.radians(-18)))
    settle()


def tortoise():
    """대모갑: 꿀색 바탕에 진갈색 얼룩 (노이즈)."""
    import bpy
    from kit import hexcol
    m = bpy.data.materials.new("tort"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.22; b.inputs["Coat Weight"].default_value = 0.8
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 3.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.42; el[0].color = hexcol("#4a240f"); el[1].position = 0.62; el[1].color = hexcol("#c27a36")
    L.new(nz.outputs["Fac"], cr.inputs[0]); L.new(cr.outputs[0], b.inputs["Base Color"])
    return m


def clear(tint="#cbe6f4"):
    return mat(tint, rough=0.03, coat=1.0)


def v1():  # 갈색 대모갑 동그란 안경
    glasses(ellipse(0.40, 0.40), 0.40, 0.40, 0.12, tortoise(), clear(), fr=0.042, bridge_z=0.06)


def v2():  # 검은 네모 뿔테 안경
    glasses(squircle(0.46, 0.32, p=5), 0.46, 0.32, 0.12, mat("#2e2320", rough=0.22, coat=0.8), clear("#cfe3f2"),
            fr=0.046, bridge_z=0.06)


def v3():  # 분홍 고양이눈 안경
    glasses(cateye(0.44, 0.30), 0.44, 0.30, 0.11, mat("#f2689a", rough=0.25, coat=0.7), clear("#fbe0ea"),
            fr=0.040, bridge_z=0.05)


def v4():  # 금테 동그란 선글라스
    gold = mat("#e2b25a", metal=1.0, rough=0.25)
    glasses(ellipse(0.40, 0.40), 0.40, 0.40, 0.12, gold, mat("#2b2440", rough=0.06, coat=1.0),
            fr=0.022, bridge_z=0.08, double=True)


def v5():  # 빨간 하트 선글라스
    red = mat("#e8364f", rough=0.25, coat=0.7)
    hp = [(x, y - 0.0) for x, y in heart_pts(0.46)]
    glasses(hp, 0.46, 0.40, 0.08, red, mat("#8c1838", rough=0.04, coat=1.0), fr=0.040, bridge_z=0.08)
