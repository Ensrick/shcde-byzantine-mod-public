"""Re-evaluate the approved rigid clasp fit on the actual downward armor motion."""
from pathlib import Path
import json, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
R = H.parents[4]
W = H / '_work'
sys.path.insert(0, str(R / 'art/cataphract/review/relaxed_idle_r109'))
import native as n

appearance = n.read(H / 'appearance_receipt.json')
wrist = n.read(H / 'wrist_checks.json')
assert wrist['scene_sha256'] == appearance['scene_sha256']
assert wrist['status'].startswith('PASS')
path = R / appearance['scene']
assert n.sha(path) == appearance['scene_sha256']
fit = n.read(H.parent / 'clasp_seating/surface_fit.json')
original_fit = n.read(H.parent / 'clasp_seating/fit_probe.json')['candidates'][0]
approved = n.read(H.parent / 'clasp_seating/author_approval.json')
bpy.ops.wm.open_mainfile(filepath=str(path))
s = bpy.context.scene
s.frame_set(0)
bpy.context.view_layer.update()
clasp = next(o for o in s.objects if not o.hide_render and o.name.endswith('Cloak_Brooch'))
torso = next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'))
assert not clasp.animation_data or not clasp.animation_data.action
before = n.protected()
states = {o.name: n.c.state(o) for o in s.objects}
ids = np.array([b['vertices'] for b in fit['bindings']])
bar = np.array([b['barycentric'] for b in fit['bindings']])
reference_q = np.load(H.parent / 'shoulder_follow/_work/candidate_torso.npz')['q'][0]
assert reference_q.shape == (len(torso.data.vertices), 3)
reference = np.einsum('ij,ijk->ik', bar, reference_q[ids])
source = reference - reference.mean(0)
N = np.array(original_fit['normal'])
B = np.array(original_fit['basis'])
disk = [np.zeros(2)]
for radius in [.5, .95]:
    for a in np.linspace(0, 2*np.pi, 24, endpoint=False):
        disk.append(.032*radius*np.array([np.cos(a), np.sin(a)]))
disk = np.array(disk)
clasp.rotation_mode = 'QUATERNION'
previous = None
frames, records, baseline = [], [], []
for i in range(201):
    frame = i*.5
    s.frame_set(int(frame), subframe=frame % 1)
    bpy.context.view_layer.update()
    q, t = n.gk.world_mesh(torso)
    baseline.append(q)
    tree = BVHTree.FromPolygons(q.tolist(), t.tolist(), all_triangles=True)
    anchors = np.einsum('ij,ijk->ik', bar, q[ids])
    target = anchors - anchors.mean(0)
    u, _, vh = np.linalg.svd(source.T @ target)
    rot = vh.T @ u.T
    if np.linalg.det(rot) < 0:
        vh[-1] *= -1
        rot = vh.T @ u.T
    _, _, vh = np.linalg.svd(target)
    normal = vh[-1].copy()
    normal *= 1 if normal @ (rot @ N) > 0 else -1
    axis = rot @ B[:, 0]
    axis -= normal * (axis @ normal)
    axis /= np.linalg.norm(axis)
    basis = np.column_stack([axis, np.cross(normal, axis), normal])
    base = anchors[0]
    height = float(((anchors-base) @ normal).max())
    center = base + normal*(height+.0015+.006)
    gaps = []
    for xy in disk:
        back = center + basis[:, :2] @ xy - normal*.006
        hit = tree.ray_cast(Vector(back+normal*.12), Vector(-normal), .24)
        assert hit[0] is not None
        gaps.append(float((back-np.array(hit[0])) @ normal))
    raise_by = max(0, .0015-min(gaps))
    # Same approved 64mm face and 4mm thickness; no geometry edits.
    center += normal*(raise_by-.004)
    world = np.eye(4)
    world[:3, :3] = basis
    world[:3, 2] *= 1/3
    world[:3, 3] = center
    clasp.matrix_world = Matrix(world)
    loc, quat, scale = clasp.matrix_basis.decompose()
    if previous is not None and previous.dot(quat) < 0:
        quat.negate()
    previous = quat.copy()
    clasp.location, clasp.rotation_quaternion, clasp.scale = loc, quat, scale
    for prop in ['location', 'rotation_quaternion', 'scale']:
        clasp.keyframe_insert(prop, frame=frame)
    frames.append({'frame': frame, 'world': world.tolist()})
    records.append({'frame': frame, 'anchors': len(anchors), 'surface_raise_m': raise_by,
                    'ray_gap_min_m': min(gaps)+raise_by, 'ray_gap_max_m': max(gaps)+raise_by})
    if i % 40 == 0:
        print('## Downward clasp surface', frame, flush=True)
action = clasp.animation_data.action
action.name = 'Cataphract_R115_Downward_Clasp_Local_Armor_Surface_Only'
for fc in action.fcurves:
    for key in fc.keyframe_points:
        key.interpolation = 'LINEAR'
s.frame_set(0)
bpy.context.view_layer.update()
after = n.protected()
for key, values in before.items():
    assert all(after[key].get(name) == val for name, val in values.items()), key
assert set(after['actions']) - set(before['actions']) == {action.name}
assert all(n.c.state(bpy.data.objects[name]) == val for name, val in states.items() if name != clasp.name)
dest = W / 'Cataphract_Downward_Current_A.blend'
assert not dest.exists()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
np.savez_compressed(W / 'current_torso.npz', q=np.array(baseline))
record = {'source': appearance['scene'], 'source_sha256': appearance['scene_sha256'],
          'scene': dest.relative_to(R).as_posix(), 'scene_sha256': n.sha(dest),
          'clasp': clasp.name, 'action': action.name, 'source_protected': before,
          'source_object_states': states, 'expected': frames, 'surface_samples': records,
          'appearance_receipt_sha256': n.sha(H / 'appearance_receipt.json'),
          'wrist_checks_sha256': n.sha(H / 'wrist_checks.json'),
          'approved_reference': appearance['approved_reference'],
          'anchor_definition_sha256': n.sha(H.parent / 'clasp_seating/surface_fit.json'),
          'depth_m': .004, 'face_diameter_m': .064,
          'scope': 'Approved source-local appearance and clasp fit on unchanged complete downward action; all original body actions/rig/physics/fists/materials preserved. Saved full-action contact and visual review pending.'}
(H / 'candidate_receipt.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf8')
assert n.sha(path) == appearance['scene_sha256']
print('## Downward native candidate', record['scene_sha256'], flush=True)
