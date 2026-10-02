"""Static selected stance layered on the reviewed relaxed mounted pose."""
import math
import numpy as np
from mathutils import Quaternion
import rest_fidget_r28 as r28

ELBOW_FLEX_DEG = 26.


def frame(stage, relaxed):
    p = relaxed['pose'].clone()
    elbow = p.head('lowerarm_l')
    upper = (elbow-p.head('upperarm_l')).normalized()
    fore = (p.head('hand_l')-elbow).normalized()
    # Raise the whole connected forearm/rigid hand/bow at its existing elbow
    # hinge. Do not translate the wrist or add a finger pose for selection.
    p.rotate('lowerarm_l', Quaternion(upper.cross(fore).normalized(), math.radians(ELBOW_FLEX_DEG)), pivot=elbow)
    delta = p.m['hand_l'] @ relaxed['pose'].m['hand_l'].inverted()
    out = {**relaxed, 'pose':p, 'bow_m':delta@relaxed['bow_m'], 'reins':[]}
    metrics = r28.r26.r25.r22.joint_metrics
    a,b = metrics(relaxed['pose']),metrics(p)
    assert abs(a['elbow_internal_deg']-b['elbow_internal_deg']-ELBOW_FLEX_DEG)<.001
    assert 50 < b['elbow_internal_deg'] < 165
    for key in ('upper_segment_m','forearm_segment_m','upper_tail_elbow_gap_m','lower_tail_wrist_gap_m'):
        assert abs(a[key]-b[key])<2e-6,key
    assert abs(a['metacarpal_forearm_deg']-b['metacarpal_forearm_deg'])<.001
    for n in p.order:
        if n not in p.subtree('lowerarm_l'):
            assert np.allclose(np.array(p.m[n]),np.array(relaxed['pose'].m[n]),atol=2e-6),n
    old_basis,new_basis=relaxed['pose'].basis(),p.basis()
    for n in p.subtree('hand_l'):
        assert np.allclose(np.array(old_basis[n]),np.array(new_basis[n]),atol=3e-6),n
    old_socket=relaxed['pose'].m['hand_l'].inverted()@relaxed['bow_m']
    new_socket=p.m['hand_l'].inverted()@out['bow_m']
    socket_error=float(np.max(np.abs(np.array(old_socket)-np.array(new_socket))))
    assert socket_error<3e-6
    return out,{'elbow_flex_deg':ELBOW_FLEX_DEG,'relaxed_joint_metrics':a,'selected_joint_metrics':b,
                'bow_hand_socket_error':socket_error,
                'palm_rise_mm':1000*(p.head('hand_l').z-relaxed['pose'].head('hand_l').z),
                'protected':'Only left forearm descendant world transforms change; local wrist/fingers, other bones, horse and geometry preserved.'}
