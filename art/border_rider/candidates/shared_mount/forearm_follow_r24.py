"""Open the elbow with the hand and bow carried rigidly by the forearm."""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Quaternion, Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lower_forearm_r23 as r23
r22 = r23.r22
source, base, r14, r20 = r23.source, r23.base, r23.r14, r23.r20
OUT = base.ART / 'border_rider/review/forearm_follow_r24'


def frame(stage, f, socket):
    start, rejected, _ = r23.frame(stage, f, socket)
    p = start['pose'].clone()
    elbow = p.head('lowerarm_l')
    upper = (elbow - p.head('upperarm_l')).normalized()
    fore = (p.head('hand_l') - elbow).normalized()
    # Full descendant-chain rotation: no actor-space hand orientation restore.
    # This preserves the R22 wrist angle relative to the forearm, while the bow
    # follows the original hand socket and all original digits remain rigid.
    p.rotate('lowerarm_l', Quaternion(upper.cross(fore).normalized(),
             math.radians(-r23.EXTRA_ELBOW_OPEN_DEG)), pivot=elbow)
    out = r22.r21.carry(stage, start, p)
    out['reins'] = []
    a, b = r22.joint_metrics(start['pose']), r22.joint_metrics(p)
    assert abs(b['elbow_internal_deg'] - a['elbow_internal_deg'] - 18) < .001
    assert abs(b['metacarpal_forearm_deg'] - a['metacarpal_forearm_deg']) < .001
    local_before = start['pose'].m['lowerarm_l'].inverted() @ start['pose'].m['hand_l']
    local_after = p.m['lowerarm_l'].inverted() @ p.m['hand_l']
    wrist_error = float(np.max(np.abs(np.array(local_after) - np.array(local_before))))
    assert wrist_error < 3e-6, wrist_error
    bow_before = start['pose'].m['hand_l'].inverted() @ start['bow_m']
    bow_after = p.m['hand_l'].inverted() @ out['bow_m']
    socket_error = float(np.max(np.abs(np.array(bow_after) - np.array(bow_before))))
    assert socket_error < 3e-6, socket_error
    for k in ('upper_segment_m', 'forearm_segment_m', 'upper_tail_elbow_gap_m', 'lower_tail_wrist_gap_m'):
        assert abs(a[k] - b[k]) < 2e-6, k
    for n in p.order:
        if n not in p.subtree('lowerarm_l'):
            assert np.allclose(np.array(p.m[n]), np.array(start['pose'].m[n]), atol=2e-6), n
    old_basis, new_basis = start['pose'].basis(), p.basis()
    for n in p.subtree('hand_l'):
        assert np.allclose(np.array(old_basis[n]), np.array(new_basis[n]), atol=3e-6), n
    assert (p.head('hand_l') - rejected['pose'].head('hand_l')).length < 2e-6
    return rejected, out, {
        'r22_wrist_reference': a,
        'rejected_r23': r22.joint_metrics(rejected['pose']), 'after': b,
        'wrist_forearm_local_matrix_error': wrist_error,
        'bow_hand_local_matrix_error': socket_error,
        'hand_below_elbow_mm': (elbow.z - p.head('hand_l').z) * 1000,
        'bow_inclination_deg': math.degrees(out['bow_m'].to_3x3().col[2].angle(Vector((0, 0, 1))))
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref = source.reference_snapshot()
    stage, frames, frozen = r14.prepare()
    source.validate_reference(stage, ref)
    receipt = HERE / 'lower_forearm_r23_receipt.json'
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
        checks.append({'phase': f['p'], 'joint_check': rep, 'source_fist_error_m': error,
                       'contacts_before': oldcontacts, 'contacts_after': contacts,
                       'arm_body': arm, 'reins_vertices': len(stage.kit['reins'].data.vertices)})
    print('## R24 first check', json.dumps(checks[0]), flush=True)
    base.rs.setup_render(base.CFG, 20)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R24_Forearm_Hand_Chain')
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
    for path in (Path(__file__), Path(r23.__file__), receipt):
        frozen[str(path.relative_to(base.REPO))] = base.sha(path)
    result = {'operation': 'Same R23 elbow opening and no reins; preserve R22 wrist/forearm local transform and bow/hand socket rather than actor-space bow orientation.',
              'source_sha256': frozen, 'reference_sha256': ref['source_sha256'],
              'protected_meshes': protected, 'checks': checks, 'author_review': 'pending', 'installed': False,
              'coverage': '32 idle wrist-relative and grip-relative transforms, joint connections, rigid source-fist and sampled contacts; three static Cycles views. Other actions and continuous contacts untested; old source bow-mount fitting still pending.'}
    (OUT / 'proof.json').write_text(json.dumps(result, indent=2))
    (HERE / 'forearm_follow_r24_receipt.json').write_text(json.dumps(result, indent=2))
    print('## R24 review finished', len(checks), flush=True)


if __name__ == '__main__':
    main()
