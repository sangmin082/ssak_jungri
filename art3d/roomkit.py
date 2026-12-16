"""방 3D 디오라마 공통 도구. 세 방이 같은 카메라·조명·좌표를 쓴다.

좌표 (Blender 단위 = 미터 느낌):
- 뒷벽: y = 0 평면, x ∈ [-W/2, W/2], z ∈ [0, H]   (W=5.0, H=3.2)
- 바닥: z = 0, y ∈ [-D, 0]  (D=4.2), 왼쪽·오른쪽 벽은 x = ∓W/2 (모서리만 살짝 보임)
- 카메라는 앞쪽 위에서 뒷벽을 바라본다. 화면 = 게임의 방 단위 1000 × 1350 (세로).

꾸미기 한 칸 = 컬렉션 하나: slot("sofa", 2) 안에서 만든 물체는 "sofa_2"에 들어간다.
굽기: render_room(room_id, slots, layers) → art3d/out/room_<방>_<칸>_<0..3>.png
  - wall·floor 칸은 불투명 배경, 나머지는 투명 + 바닥·벽에 지는 그림자 포함.
"""
import math, os
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

W, H, D = 5.0, 3.2, 4.2
RES = (1125, 1519)     # 1000 × 1350 비율 (앱은 방 단위로 늘려 그린다)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def setup():
    from kit import reset
    sc = reset()
    sc.cycles.samples = int(os.environ.get("SAMPLES", "48"))
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    # 카메라: 원근, 살짝 내려다봄
    # 지평선(벽과 바닥이 만나는 선) ≈ y 644, 벽 위쪽 ≈ 81, 바닥 앞 끝 ≈ 1342, 양옆 벽 모서리 x ≈ 49 / 951
    cam = bpy.data.cameras.new("cam"); cam.lens = 32; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24
    cam.shift_y = -0.09
    c = bpy.data.objects.new("cam", cam); sc.collection.objects.link(c); sc.camera = c
    c.location = (0, -8.0, 6.0); c.rotation_euler = (math.radians(56), 0, 0)
    # 조명: 왼쪽 위 큰 창빛(따뜻) + 오른쪽 채움(시원) + 천장 약한 빛
    def area(name, loc, energy, size, color, aim):
        d = bpy.data.lights.new(name, "AREA"); d.energy = energy; d.size = size; d.color = color
        o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area("key", (-3.6, -4.5, 4.6), 2600, 4.0, (1.0, 0.93, 0.84), (0.3, -1.2, 0.6))
    area("fill", (3.8, -5.0, 2.4), 900, 5.0, (0.86, 0.92, 1.0), (-0.5, -1.0, 1.0))
    area("top", (0, -2.0, 4.0), 500, 4.0, (1.0, 0.97, 0.92), (0, -2.0, 0))
    return sc


def slot(name, style):
    """with slot('sofa', 1): ... 안에서 만든 물체는 컬렉션 sofa_1에 들어간다."""
    class _C:
        def __enter__(self):
            col = bpy.data.collections.get(f"{name}_{style}") or bpy.data.collections.new(f"{name}_{style}")
            if col.name not in bpy.context.scene.collection.children:
                bpy.context.scene.collection.children.link(col)
            self.col = col
            self.before = set(bpy.data.objects)
            return col
        def __exit__(self, *a):
            for o in set(bpy.data.objects) - self.before:
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                self.col.objects.link(o)
    return _C()


def to_room(p):
    """3D 점 → 게임 방 단위 (x 0~1000 왼→오, y 0~1350 위→아래)."""
    sc = bpy.context.scene
    v = world_to_camera_view(sc, sc.camera, Vector(p))
    return (v.x * 1000.0, (1 - v.y) * 1350.0)


def surface_line(corners, weight, scale, note):
    """3D 사각형(물건 바닥이 놓일 면)의 꼭짓점들을 방 단위 Surface 한 줄로."""
    pts = [to_room(c) for c in corners]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (f"Surface(x0: {min(xs):.0f}, x1: {max(xs):.0f}, y0: {min(ys):.0f}, y1: {max(ys):.0f}, "
            f"weight: {weight}, scale: {scale}),  // {note}")


def _set_visible(only):
    for col in bpy.context.scene.collection.children:
        on = col.name in only
        col.hide_render = not on
        lc = bpy.context.view_layer.layer_collection.children.get(col.name)
        if lc:
            lc.exclude = not on


def render_room(room, slot_ids, catchers=("wall_0", "floor_0"), styles=range(4), only=None):
    """칸마다 스타일 0~3을 따로 굽는다.

    wall / floor: 그 컬렉션만 보이게 (불투명). 다른 칸: 그 컬렉션 + 벽·바닥을 그림자 받이로.
    catchers 컬렉션의 물체는 굽는 동안 is_shadow_catcher가 켜진다.
    """
    sc = bpy.context.scene
    os.makedirs(OUT, exist_ok=True)
    for sid in slot_ids:
        if only and sid not in only:
            continue
        for st in styles:
            name = f"{sid}_{st}"
            if name not in bpy.data.collections or not bpy.data.collections[name].objects:
                # 빈 스타일 (예: 러그 없음) → 투명 그림
                img = bpy.data.images.new("blank", RES[0], RES[1], alpha=True)
                img.pixels = [0.0] * (RES[0] * RES[1] * 4)
                img.filepath_raw = os.path.join(OUT, f"room_{room}_{name}.png")
                img.file_format = "PNG"; img.save()
                print("ok (blank)", img.filepath_raw, flush=True)
                continue
            base = sid in ("wall", "floor")
            vis = {name} if base else {name, *catchers}
            if sid == "floor":
                vis = {name}
            _set_visible(vis)
            for c in catchers:
                for o in bpy.data.collections[c].objects:
                    o.is_shadow_catcher = not base
            sc.render.film_transparent = sid != "wall"
            sc.render.filepath = os.path.join(OUT, f"room_{room}_{name}.png")
            bpy.ops.render.render(write_still=True)
            print("ok", sc.render.filepath, flush=True)


def render_preview(room, layers, style, path):
    """모든 칸을 한 스타일로 켜고 한 장 (확인용, 그림자·반사가 실제와 조금 다를 수 있다)."""
    sc = bpy.context.scene
    _set_visible({f"{l}_{style}" for l in layers})
    for col in bpy.context.scene.collection.children:
        for o in col.objects:
            o.is_shadow_catcher = False
    sc.render.film_transparent = False
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
