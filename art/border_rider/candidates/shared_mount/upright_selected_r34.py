"""Upright attentive posture; connected spine rotations, never stretched limbs."""
import math
import numpy as np
from mathutils import Quaternion, Vector
import selected_stance_r33 as r33

UPRIGHT_BONES = ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head')


def forward_pitch(p, bone):
    """Sagittal tilt of the verified upward bone axis; not a gaze measurement."""
    axis = p.axis(bone, 1)
    return math.degrees(math.atan2(-axis.y, axis.z))


def frame(stage, selected):
    old = selected['pose']
    p = old.clone()
    # Probe verified rig/world frames coincide and the horse faces world -Y.
    # Remove each segment's sagittal lean through its connected hierarchy.
    # Keep lateral/yaw components; head look direction is inspected in renders.
    assert np.allclose(np.array(stage.sc.rig.matrix_world), np.eye(4), atol=2e-6)
    corrections = []
    for bone in UPRIGHT_BONES:
        angle = -forward_pitch(p, bone)
        assert abs(angle) < 25, (bone, angle)
        p.rotate(bone, Quaternion(Vector((1, 0, 0)), math.radians(angle)))
        corrections.append({'bone': bone, 'rotation_world_x_deg': angle,
                            'before_forward_pitch_deg': forward_pitch(old, bone),
                            'after_forward_pitch_deg': forward_pitch(p, bone)})
        assert abs(forward_pitch(p, bone)) < .001
    hand_delta = p.m['hand_l'] @ old.m['hand_l'].inverted()
    torso_delta = p.m['spine_03'] @ old.m['spine_03'].inverted()
    spear = torso_delta @ selected['spear']
    base = r33.r28.base
    out = {**selected, 'pose': p, 'bow_m': hand_delta @ selected['bow_m'],
           'spear': spear, 'strap': base.br.strap_path(p, stage.kit['anchors'], spear),
           'reins': []}
    basis0, basis1 = old.basis(), p.basis()
    max_local_error = 0.
    for n in p.order:
        # Only the named spine/neck/head local orientations may change.
        if n not in UPRIGHT_BONES:
            error = float(np.max(np.abs(np.array(basis0[n])-np.array(basis1[n]))))
            max_local_error = max(max_local_error, error)
            assert error < 4e-6, (n, error)
        if n not in p.subtree('spine_01'):
            assert np.allclose(np.array(p.m[n]),np.array(old.m[n]),atol=2e-6),n
        assert abs((p.tail(n)-p.head(n)).length-(old.tail(n)-old.head(n)).length)<2e-6,n
        assert np.allclose(np.linalg.svd(np.array(p.m[n])[:3,:3],compute_uv=False),
                           np.linalg.svd(np.array(old.m[n])[:3,:3],compute_uv=False),atol=2e-6),n
    socket0=old.m['hand_l'].inverted() @ selected['bow_m']
    socket1=p.m['hand_l'].inverted() @ out['bow_m']
    socket_error=float(np.max(np.abs(np.array(socket0)-np.array(socket1))))
    assert socket_error < 3e-6
    metrics=r33.r28.r26.r25.r22.joint_metrics
    a,b=metrics(old),metrics(p)
    for key in ('upper_segment_m','forearm_segment_m','upper_tail_elbow_gap_m',
                'lower_tail_wrist_gap_m','elbow_internal_deg','metacarpal_forearm_deg'):
        assert abs(a[key]-b[key]) < (.001 if key.endswith('_deg') else 2e-6),key
    return out, {'operation':'Straighten selected spine and neck/head sagittal axes; relaxed clip untouched.',
                 'corrections':corrections,'nonedited_local_basis_max_error':max_local_error,
                 'bow_hand_socket_error':socket_error,'before_joint_metrics':a,'after_joint_metrics':b,
                 'head_joint_shift_mm':[1000*x for x in p.head('Head')-old.head('Head')],
                 'protected':'Pelvis/legs world transforms, all other local bones, both wrists/fingers, grips, geometry and materials.',
                 'limit':'Axis alignment is a posture diagnostic, not a human joint or gaze certification. Static candidate only.'}
