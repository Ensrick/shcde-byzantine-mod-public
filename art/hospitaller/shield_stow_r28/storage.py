"""Seat the actual shield assembly against evaluated front-left horse surfaces."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--top', type=float, default=1.75)
p.add_argument('--center-y', type=float, default=-.65)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == 'c4c8dcea0564fb01d50954235de166330ca1b5a7132e573fe183899b1e9d18ca'
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
board = bpy.data.objects['R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss']
assembly = [o for o in scene.objects if o.name.startswith('R21 transfer | ')
            and not any(s in o.name.lower() for s in ('lance', 'pennon', 'pennant', 'swallowtail'))]
visible = [o for o in assembly if not o.hide_render]
supports = [bpy.data.objects[n] for n in (
    'Kenchoo_Body_CC0_Gaits_PROOF', 'R12 | front dark cloth equal print',
    'R12 | turned neck seam', 'Crusader R6 | layered saddle underside',
    'Crusader R6 | saddle-tucked front split mail hem')]
scene.frame_set(1)
fit.update()
original = {o.name: o.matrix_world.copy() for o in assembly}
points, faces = fit.evaluated(board)
center = Vector(np.mean(np.array(points), axis=0))
# Inspected source: local -Y is the painted front, local Z is the long axis.
orientation = Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))).to_quaternion()
rotation = orientation @ board.matrix_world.to_quaternion().inverted()
delta = Matrix.Translation(center) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-center)
turned = [delta @ v for v in points]
delta.translation.y += a.center_y - (min(v.y for v in turned) + max(v.y for v in turned)) / 2
delta.translation.z += a.top - max(v.z for v in turned)
hp, hf = [], []
support_reports = []
for o in supports:
    pts, fs = fit.evaluated(o)
    offset = len(hp)
    hp.extend(pts)
    hf.extend(tuple(i + offset for i in f) for f in fs)
    support_reports.append(dict(object=o.name, vertices=len(pts), triangles=len(fs)))
tree = BVHTree.FromPolygons(hp, hf, all_triangles=True)
assert hp and hf

def samples(obj):
    pts, fs = fit.evaluated(obj)
    return pts + [sum((pts[i] for i in f), Vector()) / 3 for f in fs]

sample_points = [p for o in visible for p in samples(o)]
ray_offsets = []
for point in sample_points:
    q = delta @ point
    hit, normal, index, distance = tree.ray_cast(Vector((2, q.y, q.z)), Vector((-1, 0, 0)), 3)
    if hit is not None:
        ray_offsets.append(hit.x - q.x)
assert len(ray_offsets) > 20, 'Storage selection has no meaningful flank coverage'
delta.translation.x += max(ray_offsets) + .006

def measurements(transform):
    distances = [tree.find_nearest(transform @ q)[3] for q in sample_points]
    crossings = []
    for o in visible:
        pts, fs = fit.evaluated(o)
        pairs = fit.crossings([transform @ v for v in pts], fs, hp, hf)
        crossings.append(dict(object=o.name, pairs=len(pairs)))
    board_points = [transform @ v for v in points]
    return dict(minimum_support_distance_m=min(distances),
                samples=len(sample_points), supported_rays=len(ray_offsets),
                board_bounds=[list(Vector((min(v[i] for v in board_points) for i in range(3)))),
                              list(Vector((max(v[i] for v in board_points) for i in range(3))))],
                assembly_support_crossings=crossings)

before = measurements(Matrix.Identity(4))
after = measurements(delta)
assert after['minimum_support_distance_m'] < .015
assert not any(row['pairs'] for row in after['assembly_support_crossings'])
transforms = {o.name: [] for o in assembly}
for frame in range(1, 145):
    scene.frame_set(frame)
    fit.update()
    for o in assembly:
        old = o.matrix_world.copy()
        if frame <= 101:
            target = delta @ original[o.name]
        elif frame < 111:
            t = (frame - 101) / 10
            amount = t * t * (3 - 2 * t)
            location = delta.translation * (1 - amount)
            q = delta.to_quaternion().slerp(Matrix.Identity(4).to_quaternion(), amount)
            target = Matrix.LocRotScale(location, q, Vector((1, 1, 1))) @ old
        else:
            target = old
        transforms[o.name].append(target)
for o in assembly:
    o.animation_data.action.use_fake_user = True
    o.animation_data.action = o.animation_data.action.copy()
    o.animation_data.action.name = 'R28 | Stored shield fitting | ' + o.name
previous = {}
for frame in range(1, 145):
    scene.frame_set(frame)
    for o in assembly:
        o.matrix_world = transforms[o.name][frame - 1]
        if o.name in previous and o.rotation_quaternion.dot(previous[o.name]) < 0:
            o.rotation_quaternion = -o.rotation_quaternion
        previous[o.name] = o.rotation_quaternion.copy()
        o.keyframe_insert('location', frame=frame)
        o.keyframe_insert('rotation_quaternion', frame=frame)
for o in assembly:
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation = 'LINEAR'
scene.frame_set(1)
fit.update()
scene['r28_storage'] = json.dumps(dict(state='PROPOSED', support='Horse-relative evaluated flank', pickup='Not yet adapted'))
a.out.mkdir(parents=True, exist_ok=False)
candidate = a.out / 'crusader_shield_storage_r28.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
(a.out / 'storage.json').write_text(json.dumps(dict(source_sha256=sha(a.scene), candidate_sha256=sha(candidate),
    top_m=a.top, center_y_m=a.center_y, delta=[list(r) for r in delta], supports=support_reports,
    before=before, after=after, scope='Storage proof only; pickup adaptation pending'), indent=2))
print('STORAGE', json.dumps(after), flush=True)
