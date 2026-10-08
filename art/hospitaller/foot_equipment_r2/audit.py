"""Compare saved candidate against the failed source across every half-frame."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe_fit import torso
sys.path.insert(0, str(HERE.parent / 'mounted_posture_r14'))
import fit


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def mesh_signature(obj):
    mesh = obj.data
    a = np.array([list(v.co) for v in mesh.vertices], dtype=np.float32)
    uv = np.array([list(d.uv) for layer in mesh.uv_layers for d in layer.data], dtype=np.float32)
    faces = [list(p.vertices) for p in mesh.polygons]
    return sha_bytes(a.tobytes() + uv.tobytes() + json.dumps(faces).encode())


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def pose_record(rig):
    return {b.name: dict(q=list(b.rotation_quaternion), loc=list(b.location), scale=list(b.scale),
                        head=list(rig.matrix_world @ b.head), tail=list(rig.matrix_world @ b.tail))
            for b in rig.pose.bones}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--candidate-root', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    config = json.loads((args.candidate_root / 'fit.json').read_text())
    assert sha(args.baseline) == config['baseline_sha256']
    candidate = args.candidate_root / 'foot_equipment_r2.blend'
    assert sha(candidate) == config['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.baseline))
    rig, scene = bpy.data.objects['Templar'], bpy.context.scene
    original_meshes = {o.name: mesh_signature(o) for o in scene.objects if o.type == 'MESH'}
    original_actions = set(bpy.data.actions.keys())
    original_rest = {b.name: np.array(b.matrix_local) for b in rig.data.bones}
    base_pose, baseline_contacts = [], []
    for i in range(151):
        frame = 270 + i / 2
        scene.frame_set(int(frame), subframe=frame % 1)
        base_pose.append(pose_record(rig))
        if i % 10 == 0:
            bp, bf, count = torso(bpy.data.objects['Foot R1 | body'])
            sp, sf = fit.evaluated(bpy.data.objects['Foot R1 | clean mounted heater'])
            baseline_contacts.append(dict(frame=frame, torso_vertices=count, torso_faces=len(bf),
                                          shield_torso_crossings=len(fit.crossings(sp, sf, bp, bf))))
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    mesh_changes = [name for name, digest in original_meshes.items() if mesh_signature(bpy.data.objects[name]) != digest]
    lost_actions = sorted(original_actions - set(bpy.data.actions.keys()))
    rest_error = max(np.abs(np.array(rig.data.bones[name].matrix_local) - matrix).max() for name, matrix in original_rest.items())
    q_error = position_error = socket_error = mount_error = local_channel_error = raw_q_error = 0
    source_q_norm_error = grip_anchor_error = 0
    contacts = []
    body = bpy.data.objects['Foot R1 | body']
    grip = bpy.data.objects[next(n for n in config['sword_objects'] if 'leather grip' in n)]
    grip_local = np.array([tuple(v.co) for v in grip.data.vertices])
    grip_anchor_local = Vector((grip_local.min(axis=0) + grip_local.max(axis=0)) / 2)
    hand_groups = {g.index for g in body.vertex_groups if 'Hand' in g.name}
    nonhand = {v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in hand_groups) < .1}
    for i in range(151):
        frame = 270 + i / 2
        scene.frame_set(int(frame), subframe=frame % 1)
        current = pose_record(rig)
        for name, before in base_pose[i].items():
            after = current[name]
            if name != 'mixamorig:LeftForeArm':
                qa, qb = Quaternion(before['q']), Quaternion(after['q'])
                source_q_norm_error = max(source_q_norm_error, abs(qa.magnitude - 1))
                qa.normalize()
                qb.normalize()
                q_error = max(q_error, abs(abs(qa.dot(qb)) - 1))
                raw_q_error = max(raw_q_error, min(np.max(np.abs(np.array(before['q']) - after['q'])),
                                                  np.max(np.abs(np.array(before['q']) + after['q']))))
            local_channel_error = max(local_channel_error, np.max(np.abs(np.array(before['loc']) - after['loc'])),
                                      np.max(np.abs(np.array(before['scale']) - after['scale'])))
            if not name.startswith('mixamorig:LeftHand'):
                position_error = max(position_error, np.linalg.norm(np.array(before['head']) - after['head']),
                                      np.linalg.norm(np.array(before['tail']) - after['tail']))
        for side in ('Left', 'Right'):
            for proximal, distal in [('Arm', 'ForeArm'), ('ForeArm', 'Hand'), ('UpLeg', 'Leg'), ('Leg', 'Foot')]:
                a, b = [current['mixamorig:' + side + n] for n in (proximal, distal)]
                socket_error = max(socket_error, np.linalg.norm(np.array(a['tail']) - b['head']))
        for gear in config['gear']:
            expected = rig.matrix_world @ rig.pose.bones['mixamorig:' + gear['bone']].matrix @ Matrix(gear['mount'])
            actual = bpy.data.objects[gear['object']].matrix_world
            mount_error = max(mount_error, np.abs(np.array(actual) - np.array(expected)).max())
        gp, _ = fit.evaluated(grip)
        hand = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
        actual_anchor = grip.matrix_world @ grip_anchor_local
        expected_anchor = hand @ Vector(config['original_grip_anchor_in_hand'])
        grip_anchor_error = max(grip_anchor_error, (actual_anchor - expected_anchor).length)
        assert .03 < np.ptp(np.array(gp), axis=0).max() < 1, 'Grip scale must be in character units, not raw source units'
        if i % 10 == 0:
            bp, bf, count = torso(body)
            sp, sf = fit.evaluated(bpy.data.objects['Foot R1 | clean mounted heater'])
            pairs = fit.crossings(sp, sf, bp, bf)
            allbody, allfaces = fit.evaluated(body)
            bodyfaces = [f for f in allfaces if set(f) <= nonhand]
            assert bodyfaces
            sword_contacts = {}
            for name in config['sword_objects']:
                pp, ff = fit.evaluated(bpy.data.objects[name])
                sword_contacts[name] = len(fit.crossings(pp, ff, allbody, bodyfaces))
            contacts.append(dict(frame=frame, torso_vertices=count, torso_faces=len(bf), shield_faces=len(sf),
                                 shield_torso_crossings=len(pairs), sword_nonhand_crossings=sword_contacts))
    result = dict(candidate_sha256=config['candidate_sha256'], half_frame_samples=151,
                  contact_samples=len(contacts), baseline_contacts=baseline_contacts, candidate_contacts=contacts,
                  baseline_max_shield_torso=max(c['shield_torso_crossings'] for c in baseline_contacts),
                  candidate_max_shield_torso=max(c['shield_torso_crossings'] for c in contacts),
                  candidate_max_sword_nonhand=max(max(c['sword_nonhand_crossings'].values()) for c in contacts),
                  original_mesh_changes=mesh_changes, original_actions_lost=lost_actions, original_rest_error=float(rest_error),
                  unchanged_local_q_dot_error=float(q_error), original_loc_scale_error=float(local_channel_error),
                  raw_local_quaternion_error=float(raw_q_error), source_unnormalized_q_norm_error=float(source_q_norm_error),
                  protected_head_tail_error=float(position_error), joint_socket_error=float(socket_error),
                  physical_hand_mount_error=float(mount_error),
                  actual_grip_anchor_error=float(grip_anchor_error),
                  limits=['Nonempty weighted torso selector, native BVH segment/triangle crossings only.',
                          'Coplanar and contained-volume contacts are not certified.',
                          'Rigid mounts retain the grasp frame, not proof of skin-to-leather contact.',
                          'Inherited cloth was not rebaked; contacts/loop remain OPEN.',
                          'Static fitted views do not establish full-action visual acceptance.'])
    passed = (result['baseline_max_shield_torso'] > 0 and result['candidate_max_shield_torso'] == 0
              and result['candidate_max_sword_nonhand'] == 0 and not mesh_changes and not lost_actions
              and rest_error < 1e-7 and q_error < 1e-5 and raw_q_error < 1e-6 and local_channel_error < 1e-6
              and position_error < 1e-5 and socket_error < .002 and mount_error < .0001 and grip_anchor_error < .0001)
    result['bounded_equipment_gate'] = 'PASS' if passed else 'FAIL'
    (args.candidate_root / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print('AUDIT', json.dumps({k: v for k, v in result.items() if k not in ('baseline_contacts', 'candidate_contacts')}), flush=True)
    assert passed, 'Candidate refused: inspect saved audit, not a certified correction.'


if __name__ == '__main__':
    main()
