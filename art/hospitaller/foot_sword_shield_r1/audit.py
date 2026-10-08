"""Reopened full-loop native rig, attachment and actual surface diagnostics."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'mounted_posture_r14'))
import fit

root = Path(sys.argv[sys.argv.index('--') + 1])
r = json.loads((root / 'build.json').read_text())
bake = json.loads((root / 'bake.json').read_text())
source = root / 'foot_shield_frozen.blend'
assert hashlib.sha256(source.read_bytes()).hexdigest() == bake['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
for name, rest in r['rest'].items():
    assert np.abs(np.array(rig.data.bones[name].matrix_local) - rest).max() < 1e-7
for name, counts in r['original_mesh_counts'].items():
    obj = bpy.data.objects[name]
    assert len(obj.data.vertices) == counts['vertices'] and len(obj.data.loops) == counts['loops']
assert set(r['original_actions']) <= set(bpy.data.actions.keys())
assert not any(m.show_viewport or m.show_render for obj in scene.objects
               for m in obj.modifiers if m.type in ('CLOTH', 'COLLISION'))

body = bpy.data.objects[r['body']]
board = bpy.data.objects[r['gear'][0]['object']]
sword = bpy.data.objects[next(g['object'] for g in r['gear'] if g['bone'] == 'RightHand')]
garments = [bpy.data.objects[n] for n in bake['displays']]
hand_groups = {g.index for g in body.vertex_groups if 'Hand' in g.name}
nonhand_ids = {v.index for v in body.data.vertices
               if sum(g.weight for g in v.groups if g.group in hand_groups) < .1}
contacts, positions, previous, steps = [], [], {}, []
connection = grip_error = finger_error = 0.0
native = np.load(root / 'native_cloth.npz')
display_error = 0.0
start, end = r['frames']
for i in range((end - start) * 2 + 1):
    frame = start + i / 2
    scene.frame_set(int(frame), subframe=frame - int(frame))
    for name, q in r['fingers'].items():
        actual = rig.pose.bones[name].rotation_quaternion
        finger_error = max(finger_error, abs(abs(actual.dot(Quaternion(q))) - 1))
    for side in ('Left', 'Right'):
        for proximal, distal in (('Arm', 'ForeArm'), ('ForeArm', 'Hand'),
                                 ('UpLeg', 'Leg'), ('Leg', 'Foot')):
            a, b = [rig.pose.bones['mixamorig:' + side + n] for n in (proximal, distal)]
            connection = max(connection, (rig.matrix_world @ a.tail - rig.matrix_world @ b.head).length)
    for gear in r['gear']:
        expected = rig.matrix_world @ rig.pose.bones['mixamorig:' + gear['bone']].matrix @ Matrix(gear['mount'])
        actual = bpy.data.objects[gear['object']].matrix_world
        grip_error = max(grip_error, float(np.abs(np.array(expected) - np.array(actual)).max()))
    points = {name: list(rig.matrix_world @ rig.pose.bones['mixamorig:' + name].head)
              for name in ('LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftForeArm', 'RightForeArm')}
    positions.append(points)
    for name, point in points.items():
        if name in previous:
            steps.append(np.linalg.norm(np.array(point) - previous[name]))
        previous[name] = np.array(point)
    # Every five source frames plus the endpoint: actual equipped triangle surfaces.
    if i % 10 == 0 or frame == end:
        bp, bf = fit.evaluated(body)
        nonhand_faces = [t for t in bf if set(t) <= nonhand_ids]
        assert nonhand_faces
        sp, sf = fit.evaluated(sword)
        shield_points, shield_faces = fit.evaluated(board)
        row = dict(frame=frame, sword_vs_nonhand_body=len(fit.crossings(sp, sf, bp, nonhand_faces)),
                   garment_body=[], shield_garment=[], bounds={})
        for garment in garments:
            gp, gf = fit.evaluated(garment)
            row['garment_body'].append(len(fit.crossings(gp, gf, bp, bf)))
            row['shield_garment'].append(len(fit.crossings(gp, gf, shield_points, shield_faces)))
            row['bounds'][garment.name] = [np.array(gp).min(axis=0).tolist(), np.array(gp).max(axis=0).tolist()]
        contacts.append(row)
    if frame == int(frame):
        for garment, name in zip(garments, r['garments']):
            after = [m for m in garment.modifiers if m.type in ('SMOOTH', 'SUBSURF', 'SOLIDIFY')]
            for mod in after:
                mod.show_viewport = False
            ev = garment.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = ev.to_mesh()
            actual = np.array([tuple(v.co) for v in mesh.vertices])
            ev.to_mesh_clear()
            assert actual.shape == native[name][int(frame) - 1].shape
            display_error = max(display_error, float(np.abs(actual - native[name][int(frame) - 1]).max()))
            for mod in after:
                mod.show_viewport = True
assert connection < .002, connection
assert grip_error < .0001, grip_error
assert finger_error < 1e-5, finger_error
assert display_error < .00001, display_error
report = dict(candidate_sha256=bake['candidate_sha256'], half_frame_samples=len(positions),
              segment_connection_error=connection, rigid_hand_frame_error=grip_error,
              original_finger_quaternion_dot_error=finger_error, original_rest_and_mesh_counts=True,
              original_actions_retained=True, final_live_physics=0,
              native_to_frozen_coordinate_error=display_error,
              max_hand_foot_half_frame_step=float(max(steps)),
              body_loop_endpoint_delta=float(max(np.linalg.norm(np.array(positions[0][n]) - positions[-1][n]) for n in positions[0])),
              contact_surface_samples=len(contacts), contacts=contacts,
              max_sword_nonhand_crossings=max(c['sword_vs_nonhand_body'] for c in contacts),
              max_garment_body_crossings=[max(c['garment_body'][i] for c in contacts) for i in range(2)],
              max_shield_garment_crossings=[max(c['shield_garment'][i] for c in contacts) for i in range(2)],
              limitations=['Self-review, not independent anatomical review', 'Joint-axis/clinical limits not calibrated',
                           'Rigid frame agreement preserves original grasp but does not certify every finger contact',
                           'Triangle checks exclude coplanar/contained-volume contacts; intended pin contacts included',
                           'No attack, alternate shield, export, runtime or game verification'])
(root / 'audit.json').write_text(json.dumps(report, indent=2))
print('REOPENED_AUDIT', json.dumps({k: v for k, v in report.items() if k != 'contacts'}), flush=True)
