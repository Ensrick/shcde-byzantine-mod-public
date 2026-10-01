"""Lower the resting bow arm further; small inward wrist tilt, rigid source fist."""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Quaternion, Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import forearm_follow_r24 as r24
r22, r23 = r24.r22, r24.r23
source, base, r14, r20 = r24.source, r24.base, r24.r14, r24.r20
OUT = base.ART / 'border_rider/review/rest_lower_r25'
ELBOW_OPEN_DEG = 12.
WRIST_INWARD_DEG = 6.


def frame(stage, f, socket):
    _, before, _ = r24.frame(stage, f, socket)
    p = before['pose'].clone()
    elbow = p.head('lowerarm_l')
    upper = (elbow - p.head('upperarm_l')).normalized()
    fore = (p.head('hand_l') - elbow).normalized()
    p.rotate('lowerarm_l', Quaternion(upper.cross(fore).normalized(),
             math.radians(-ELBOW_OPEN_DEG)), pivot=elbow)
    # Carry the complete wrist/fist/bow first, preserving the accepted R24
    # relationship. Only then apply the separately requested modest wrist tilt.
    carried = r22.r21.carry(stage, before, p)
    relative_before = before['pose'].m['lowerarm_l'].inverted() @ before['pose'].m['hand_l']
    relative_carried = p.m['lowerarm_l'].inverted() @ p.m['hand_l']
    carry_error = float(np.max(np.abs(np.array(relative_before) - np.array(relative_carried))))
    assert carry_error < 3e-6, carry_error
    carried_metrics = r22.joint_metrics(p)
    inward = p.head('spine_03') - p.head('hand_l')
    inward.z = 0
    inward.normalize()
    shaft = carried['bow_m'].to_3x3().col[2].normalized()
    q = Quaternion(shaft.cross(inward).normalized(), math.radians(WRIST_INWARD_DEG))
    p.rotate('hand_l', q)
    after = r22.r21.carry(stage, before, p)
    after['reins'] = []
    a, b = r22.joint_metrics(before['pose']), r22.joint_metrics(p)
    assert abs(b['elbow_internal_deg'] - a['elbow_internal_deg'] - ELBOW_OPEN_DEG) < .001
    for k in ('upper_segment_m', 'forearm_segment_m', 'upper_tail_elbow_gap_m', 'lower_tail_wrist_gap_m'):
        assert abs(a[k] - b[k]) < 2e-6, k
    for n in p.order:
        if n not in p.subtree('lowerarm_l'):
            assert np.allclose(np.array(p.m[n]), np.array(before['pose'].m[n]), atol=2e-6), n
    old_basis, new_basis = before['pose'].basis(), p.basis()
    for n in source.digits(p):
        assert np.allclose(np.array(old_basis[n]), np.array(new_basis[n]), atol=3e-6), n
    socket_before = before['pose'].m['hand_l'].inverted() @ before['bow_m']
    socket_after = p.m['hand_l'].inverted() @ after['bow_m']
    socket_error = float(np.max(np.abs(np.array(socket_before) - np.array(socket_after))))
    assert socket_error < 3e-6, socket_error
    assert b['metacarpal_forearm_deg'] < 38, b
    return before, after, {'before': a, 'after_elbow_carry': carried_metrics, 'after': b,
                           'extra_elbow_open_deg': ELBOW_OPEN_DEG, 'extra_inward_wrist_deg': WRIST_INWARD_DEG,
                           'wrist_local_carry_error_before_separate_tilt': carry_error,
                           'bow_hand_socket_error': socket_error,
                           'hand_drop_mm': (before['pose'].head('hand_l').z - p.head('hand_l').z) * 1000,
                           'hand_below_elbow_mm': (elbow.z - p.head('hand_l').z) * 1000,
                           'bow_inward_direction_actor': list(inward)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref = source.reference_snapshot()
    stage, frames, frozen = r14.prepare()
    source.validate_reference(stage, ref)
    receipt = HERE / 'forearm_follow_r24_receipt.json'
    prior = json.loads(receipt.read_text())
    for rel, sha in prior['source_sha256'].items():
        assert base.sha(base.REPO / rel) == sha, rel
    socket = Matrix(json.loads((HERE / 'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    sel = r14.r9.r8.r7.selection()
    objects = [stage.kit[k] for k in ('bow', 'bow_string', 'quiver', 'tack')]
    objects += [stage.sc.horse_mesh, base.warrior._STATE['source'], bpy.data.objects[base.warrior.ARMS]]
    protected = {o.name: r20.fit.r12.fingerprint(o.data) for o in objects}
    checks = []
    for f in frames:
        before, after, rep = frame(stage, f, socket)
        r23.apply(stage, before, True)
        oldcontacts = r14.contacts(stage)
        r23.apply(stage, after, True)
        contacts, arm = r14.contacts(stage), r14.r9.r8.r7.contacts(sel)
        ids, pts = source.source_hand_local(stage)
        assert ids == ref['ids']
        error = float(np.max(np.abs(pts - np.array(ref['hand_local_coordinates']))))
        assert error < 3e-6, error
        assert rep['hand_drop_mm'] > 35
        checks.append({'phase': f['p'], 'joint_check': rep, 'source_fist_error_m': error,
                       'contacts_before': oldcontacts, 'contacts_after': contacts,
                       'arm_body': arm, 'reins_vertices': len(stage.kit['reins'].data.vertices)})
    print('## R25 first check', json.dumps(checks[0]), flush=True)
    base.rs.setup_render(base.CFG, 20)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R25_Lower_Resting_Bow_Arm')
    before, after, _ = frame(stage, frames[0], socket)
    focus = (before['pose'].head('upperarm_l') + before['pose'].head('hand_l')) * .5
    for label, f in [('before', before), ('after', after)]:
        r23.apply(stage, f, True)
        for view, d in {'front': (0, 1, -.12), 'left': (-1, 0, -.12), 'threequarter': (-1, 1, -.18)}.items():
            base.hc.gk.aim_camera(cam, stage.sc.rig.matrix_world @ focus, Vector(d), 1.2)
            base.hc.gk.render_png(cam, OUT / f'{label}_{view}.png', (640, 640))
    for name, sha in protected.items():
        assert r20.fit.r12.fingerprint(bpy.data.objects[name].data) == sha, name
    for rel, sha in frozen.items():
        assert base.sha(base.REPO / rel) == sha, rel
    for path in (Path(__file__), Path(r24.__file__), receipt):
        frozen[str(path.relative_to(base.REPO))] = base.sha(path)
    result = {'operation': 'R24 accepted pose: open elbow another 12 degrees with wrist/bow following; separately tilt wrist and bow 6 degrees inward for rest.',
              'source_sha256': frozen, 'reference_sha256': ref['source_sha256'],
              'protected_meshes': protected, 'checks': checks, 'author_review': 'pending', 'installed': False,
              'coverage': '32 existing idle pose samples, forearm/wrist carry then bounded wrist tilt, source fist, joint lengths and sampled contacts; three static Cycles comparisons. No new idle choreography, full motion clip or shooting/gait certification. Existing bow-mount fit remains pending.'}
    (OUT / 'proof.json').write_text(json.dumps(result, indent=2))
    (HERE / 'rest_lower_r25_receipt.json').write_text(json.dumps(result, indent=2))
    print('## R25 review finished', len(checks), flush=True)


if __name__ == '__main__':
    main()
