"""먼지 뭉치 (게임 장치용, v1만): 먼지 낀 물건 위에 덮어 그리는 보송보송 회색 털뭉치 + 졸린 얼굴."""
import math
import random
import bpy
from kit import mat, sphere, tube, surf

C = (0, 0, 0.44)
RAD = 0.5
SC = (1.12, 0.92, 0.88)


def _fur(o, length, count, col, mat_idx=0):
    ps = o.modifiers.new("fur", "PARTICLE_SYSTEM")
    st = ps.particle_system.settings
    st.type = "HAIR"; st.count = count; st.hair_length = length
    st.use_advanced_hair = True
    st.normal_factor = length; st.factor_random = length * 0.45
    st.emit_from = "FACE"; st.use_even_distribution = True
    st.child_type = "INTERPOLATED"; st.rendered_child_count = 18; st.child_percent = 18
    st.child_radius = 0.06; st.child_roundness = 0.6
    st.clump_factor = -0.2
    st.roughness_1 = 0.035; st.roughness_1_size = 0.6
    st.roughness_endpoint = 0.05; st.roughness_2 = 0.03
    st.root_radius = 1.0; st.tip_radius = 0.0; st.radius_scale = 0.006
    st.material = mat_idx + 1
    return ps


def _vgroup_face(o, center, radius):
    """얼굴 둘레는 털을 짧게 (길이 가중치)."""
    vg = o.vertex_groups.new(name="len")
    mw = o.matrix_world
    for v in o.data.vertices:
        p = mw @ v.co
        d = math.dist(p, center)
        w = min(1.0, 0.18 + max(0.0, d - radius * 0.55) / (radius * 0.6))
        vg.add([v.index], w, "REPLACE")
    return vg


def v1():
    body = mat("#bdb2a7", rough=0.85, sheen=0.7)
    furm = mat("#cfc6bc", rough=0.7, sheen=0.5)
    random.seed(7)
    # 몸통 + 위쪽 몽글몽글한 혹 몇 개 (하나로 합쳐 털을 고르게)
    parts = [sphere(RAD, loc=C, m=body, scale=SC)]
    for az, el, r in ((-55, 40, 0.24), (10, 58, 0.27), (65, 38, 0.23), (-95, 5, 0.22), (100, 8, 0.22),
                      (160, 40, 0.24), (-150, 35, 0.24)):
        p = surf(C, RAD * 0.82, az, el, SC)
        parts.append(sphere(r, loc=p, m=body))
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.join()
    blob = bpy.context.object
    rm = blob.modifiers.new("remesh", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.02
    sm = blob.modifiers.new("smooth", "SMOOTH"); sm.iterations = 12; sm.factor = 0.8
    bpy.ops.object.modifier_apply(modifier="remesh")
    bpy.ops.object.modifier_apply(modifier="smooth")
    # 바닥을 납작하게
    for v in blob.data.vertices:
        zw = v.co.z + C[2]
        if zw < 0.06:
            v.co.z = 0.06 - (0.06 - zw) * 0.25 - C[2]
    for p in blob.data.polygons:
        p.use_smooth = True
    blob.data.materials.clear(); blob.data.materials.append(body); blob.data.materials.append(furm)
    face_c = surf(C, RAD, 0, 2, SC)
    vg = _vgroup_face(blob, face_c, 0.3)
    ps = _fur(blob, 0.11, 2600, furm, mat_idx=1)
    ps.particle_system.vertex_group_length = vg.name
    # 화면 맞춤용 보이지 않는 겉껍질 (털 끝까지 포함)
    sh = sphere(RAD + 0.1, loc=(C[0], C[1], C[2] + 0.06), scale=(SC[0] * 1.02, SC[1], SC[2] * 1.02))
    sh.hide_render = True
    # 졸린 얼굴: 감은 눈(아래로 휜 선), 볼터치, 작은 입
    ink = mat("#4a3a33", rough=0.4)
    for s in (-1, 1):
        pts = [surf(C, RAD + 0.03, s * a, el, SC) for a, el in ((8, 4), (14, 2.5), (20, 4))]
        tube(pts, 0.016, ink)
        sphere(0.05, loc=surf(C, RAD + 0.02, s * 25, -6, SC), m=mat("#f4a3a8", rough=0.7, sheen=0.4),
               scale=(1.2, 0.35, 0.75)).rotation_euler = (0, 0, math.radians(s * 25))
    tube([surf(C, RAD + 0.03, a, el, SC) for a, el in ((-3.5, -7), (0, -8.5), (3.5, -7))], 0.012, ink)
