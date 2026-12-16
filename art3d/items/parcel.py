"""택배 상자 (게임 장치용, v1만): 테이프 붙은 닫힌 골판지 상자 + 송장 + 하트 스티커."""
import math
import bpy
from kit import mat, pattern, box, slab, heart_pts, rrect, group, settle


def v1():
    W, D, H = 0.92, 0.7, 0.64
    card = mat("#d99f62", rough=0.75, sheen=0.15)
    box((W, D, H), loc=(0, 0, H / 2), m=card, bevel=0.025)
    # 윗면 날개 이음새 (살짝 어두운 홈)
    seam = mat("#b77d45", rough=0.8)
    box((0.012, D - 0.02, 0.006), loc=(0, 0, H + 0.001), m=seam, bevel=0)
    # 테이프: 윗면 가로질러 앞·뒤로 내려온다
    tape = mat("#f1d9a6", rough=0.32, coat=0.35)
    tw = 0.2
    box((tw, D + 0.012, 0.012), loc=(0, 0, H + 0.004), m=tape, bevel=0.004)
    for s in (-1, 1):
        box((tw, 0.012, 0.22), loc=(0, s * (D / 2 + 0.004), H - 0.1), m=tape, bevel=0.004)
    # 송장 (앞면 왼쪽)
    y = -D / 2 - 0.008
    slab(rrect(0.3, 0.24, 0.025), 0.014, mat("#fffaf0", rough=0.5), loc=(-0.24, y, 0.25),
         rot=(math.pi / 2, 0, 0), bevel=0.004)
    grey = mat("#c4b3a2", rough=0.5)
    for dz, w in ((0.07, 0.18), (0.035, 0.22)):
        box((w, 0.01, 0.02), loc=(-0.24 - (0.22 - w) / 2, y - 0.01, 0.25 + dz), m=grey, bevel=0.004)
    bar = pattern("#fffaf0", "#4a3a33", "stripes", scale=55, rough=0.5, coat=0.0)
    box((0.07, 0.01, 0.2), loc=(-0.24, y - 0.01, 0.2), m=bar, bevel=0.0, rot=(0, math.pi / 2, 0))
    # 하트 스티커 (앞면 오른쪽)
    slab(heart_pts(0.2), 0.024, mat("#ff7f9e", rough=0.3, coat=0.6), loc=(0.24, y - 0.004, 0.25),
         rot=(math.pi / 2, 0, -0.15), bevel=0.008)
    g = group([o for o in bpy.context.scene.objects if o.parent is None])
    g.rotation_euler = (0, 0, math.radians(-28))
    settle()
