"""R93 explicit anatomical corrections, always applied to frozen rejected R92.

No finger edits, face sculpting, detached head motion or fabricated neck bridge.
This module is intentionally separate from rendering/approval/save operations.
"""
from pathlib import Path
import json, math, sys
import bpy, numpy as np
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent/'design_r88'), str(H.parent/'design_r74')]
import guard as g
import idle as old

SOURCE = json.loads((H.parent/'design_r92/scene_receipt.json').read_text())
HEAD = 'CC0_Head_Only'
TORSO = 'Mameluke_R88_Cataphract_R83_Full_Original_Torso'
HELMET = 'Mameluke_Lower_Helmet_R14'
WRAP = 'Mameluke_Folded_Helmet_Rim_Wrap_R24'

def open_source():
    assert g.sha(SOURCE['scene']) == SOURCE['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=SOURCE['scene'])
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

def face_points(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    ids = sorted({i for p in me.polygons for i in p.vertices})
    pts = [o.matrix_world @ me.vertices[i].co for i in ids]
    e.to_mesh_clear()
    return pts

def restore_original_neck_and_skull():
    head = bpy.data.objects[HEAD]
    ids = SOURCE['assembly']['lower_neck_changed']
    assert len(ids) == 170 and len(SOURCE['assembly']['lower_neck_original']) == 170
    for i, p in zip(ids, SOURCE['assembly']['lower_neck_original']):
        head.data.vertices[i].co = p
    head.data.update()
    mask = head.modifiers['Hide_scalp_covered_by_helmet_R26']
    assert mask.type == 'MASK' and mask.vertex_group == 'Keep_exposed_face_ears_neck_R26'
    # Keep historical modifier membership as evidence, but explicitly remove it
    # from actual evaluated/rendered anatomy in this replacement.
    mask.show_viewport = False
    mask.show_render = False
    bpy.context.view_layer.update()
    return dict(restored_original_neck_vertex_ids=ids, stale_scalp_mask_disabled=mask.name)

def upright_native_neck(seat_m):
    assert 0 <= seat_m <= .020
    r = bpy.data.objects[SOURCE['assembly']['actor_rig']]
    n, h = r.pose.bones['neck_01'], r.pose.bones['Head']
    old_n, old_h = r.matrix_world @ n.matrix, r.matrix_world @ h.matrix
    old_pos = old_h.translation.copy()
    lengths = (n.length, h.length)
    original_scales = (n.scale.copy(), h.scale.copy())
    rest_lengths = (r.data.bones[n.name].length,r.data.bones[h.name].length)
    d = (r.matrix_world.to_3x3() @ (n.tail - n.head)).normalized()
    angle = -math.atan2(-d.y, d.z)
    target = Matrix.Translation(old_n.translation) @ Matrix.Rotation(angle, 4, 'X') @ Matrix.Translation(-old_n.translation) @ old_n
    target.translation.z -= seat_m
    n.matrix = r.matrix_world.inverted() @ target
    n.scale = original_scales[0]
    bpy.context.view_layer.update()
    new_pos = (r.matrix_world @ h.matrix).translation.copy()
    target = old_h.copy()
    target.translation = new_pos
    d = old_h.to_3x3().col[1].normalized()
    head_angle = -math.atan2(-d.y, d.z)
    target = Matrix.Translation(new_pos) @ Matrix.Rotation(head_angle, 4, 'X') @ Matrix.Translation(-new_pos) @ target
    h.matrix = r.matrix_world.inverted() @ target
    h.scale = original_scales[1]
    bpy.context.view_layer.update()
    assert tuple(n.scale) == tuple(original_scales[0]) and tuple(h.scale) == tuple(original_scales[1])
    assert rest_lengths == (r.data.bones[n.name].length,r.data.bones[h.name].length)
    # Endpoint-derived lengths are float32 at ~2m world elevation: one endpoint
    # ULP is .238 micrometres. The failed v1 0.1-micrometre check rejected a
    # .119-micrometre contraction below that representable precision. Protect
    # scale/rest data exactly, and separately disclose the endpoint-ULP bound.
    coordinate_ulp=max(float(np.spacing(np.float32(abs(x)))) for p in [n.head,n.tail,h.head,h.tail] for x in p)
    length_deltas=[n.length-lengths[0],h.length-lengths[1]]
    assert max(abs(z) for z in length_deltas) <= 2*coordinate_ulp
    nd = (r.matrix_world.to_3x3() @ (n.tail-n.head)).normalized()
    hd = (r.matrix_world.to_3x3() @ (h.tail-h.head)).normalized()
    assert abs(nd.y) < 1e-5 and abs(hd.y) < 1e-5
    return dict(native_neck_rotation_degrees=math.degrees(angle), native_head_rotation_degrees=math.degrees(head_angle),
                neck_seat_m=seat_m, head_origin_delta=list(new_pos-old_pos), fixed_native_lengths=list(lengths),
                original_pose_scales_exact=True, original_rest_lengths_exact=True,
                endpoint_derived_length_deltas_m=length_deltas, float32_endpoint_ulp_m=coordinate_ulp,
                neck_up_axis=list(nd), head_up_axis=list(hd),
                neck_basis=[list(z) for z in n.matrix_basis], head_basis=[list(z) for z in h.matrix_basis])

def head_frame():
    r = bpy.data.objects[SOURCE['assembly']['actor_rig']]
    # Quaternius bones use Y along their length. Gear/anatomy frames use Z up
    # and +Y toward the back; identify this basis rather than calling bone Y
    # "rear". This is the same permutation carried by the existing helmet kit.
    return r.matrix_world @ r.pose.bones['Head'].matrix @ Matrix.Rotation(-math.pi/2,4,'X')

def setup_render(samples=10):
    cfg = json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text())
    old.rs.setup_render(cfg, samples)
    old.rs.setup_lights(cfg, 'hoplite-b')
    s = bpy.context.scene
    s.render.threads = 1
    s.cycles.device = 'CPU'
    return old.gk.ensure_camera('R93 fixed anatomical review camera')

def render(cam, dest, direction, ortho=.60, target=(0,-.315,2.04), px=560):
    dest = Path(dest)
    assert not dest.exists(), 'Preserve prior evidence; use a fresh trial directory'
    old.gk.aim_camera(cam, target, direction, ortho)
    old.gk.render_png(cam, dest, (px, px))
    return dict(path=str(dest), sha256=g.sha(dest))
