"""앱 아이콘 장면: 뚜껑 열린 정리 상자에 인형·화분·머그·공이 담겨 있다.
  BLENDER_PY python ui/appicon.py out/appicon_raw.png [px]
그다음 python3 ui/appicon_bg.py 가 배경을 깔아 1024 아이콘으로 만든다."""
import sys, os, importlib
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "items"))
import bpy
from mathutils import Vector
from kit import reset, studio, render, mat, box, group

def place(cat, v, height, loc, rotz=0.0):
    before = set(bpy.data.objects)
    getattr(importlib.import_module(cat), f"v{v}")()
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in new:
        if o.type == "MESH":
            me = o.evaluated_get(dg).to_mesh()
            zs += [(o.matrix_world @ v.co).z for v in me.vertices]
            o.evaluated_get(dg).to_mesh_clear()
    lo, hi = min(zs), max(zs)
    s = height / (hi - lo)
    e = bpy.data.objects.new(f"{cat}{v}", None); bpy.context.collection.objects.link(e)
    for o in roots:
        o.parent = e
    e.scale = (s,) * 3
    e.location = (loc[0], loc[1], loc[2] - lo * s)
    e.rotation_euler = (0, 0, rotz)

reset()
sc = bpy.context.scene
sc.cycles.samples = 128
# 상자 (가로 2.2, 깊이 1.5, 높이 0.9) — 앞으로 열린 덮개 날개
kraft = mat("#dba664", rough=0.7); inner = mat("#b07438", rough=0.85); tape = mat("#efd6a4", rough=0.35, coat=0.3)
W, D, H, T = 2.2, 1.5, 0.9, 0.08
parts = [box((W, D, T), loc=(0, 0, T / 2), m=inner, bevel=0.02),
         box((W, T, H), loc=(0, -D / 2, H / 2), m=kraft, bevel=0.025),
         box((W, T, H), loc=(0, D / 2, H / 2), m=kraft, bevel=0.025),
         box((T, D, H), loc=(-W / 2, 0, H / 2), m=kraft, bevel=0.025),
         box((T, D, H), loc=(W / 2, 0, H / 2), m=kraft, bevel=0.025),
         box((0.36, 0.012, H * 0.55), loc=(0, -D / 2 - T / 2, H * 0.72), m=tape, bevel=0)]
# 덮개 날개: 좌우로 벌어짐
import math
for sx in (-1, 1):
    f = box((0.75, D * 0.96, 0.05), m=kraft, bevel=0.015)
    f.location = (sx * (W / 2 + 0.34), 0, H + 0.12); f.rotation_euler = (0, sx * -0.45, 0)
    parts.append(f)
fb = box((W * 0.96, 0.5, 0.05), m=kraft, bevel=0.015)
fb.location = (0, D / 2 + 0.2, H + 0.2); fb.rotation_euler = (0.75, 0, 0); parts.append(fb)
group(parts)
# 담긴 물건들 (뒤에서 앞으로)
place("plant", 2, 2.0, (-0.6, 0.3, 0.08), 0.15)
place("toy", 1, 1.8, (0.22, 0.16, 0.08), -0.2)
place("ball", 3, 0.7, (0.68, -0.3, 0.2))
place("mug", 1, 0.7, (-0.36, -0.3, 0.32), 0.5)
studio()
render(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1024)
