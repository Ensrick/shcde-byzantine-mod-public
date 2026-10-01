"""Damp the existing coordinated mounted idle around the approved R25 rest."""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rest_lower_r25 as r25
base, source, r14, r23 = r25.base, r25.source, r25.r14, r25.r23
OUT = base.ART / 'border_rider/review/rest_fidget_r26'
MOTION_WEIGHT = .25


def rigid_blend_basis(a, b, weight):
    """Normalize slerp inputs/result so tiny quaternion drift cannot shrink limbs."""
    out = {}
    for n in a:
        ta, qa, _ = a[n].decompose()
        tb, qb, _ = b[n].decompose()
        qa.normalize()
        qb.normalize()
        if qa.dot(qb) < 0:
            qb = -qb
        q = qa.slerp(qb, weight)
        q.normalize()
        out[n] = Matrix.Translation(ta.lerp(tb, weight)) @ q.to_matrix().to_4x4()
    return out


def evaluate_horse(stage, basis):
    stage.sc.horse.animation_data.action = None
    for bone in stage.sc.horse.pose.bones:
        bone.matrix_basis = basis[bone.name]
    bpy.context.view_layer.update()
    return {b.name: b.matrix.copy() for b in stage.sc.horse.pose.bones}


def build_frames(stage, originals, socket):
    approved = [r25.frame(stage, f, socket)[1] for f in originals]
    rest = approved[0]
    rest_basis = rest['pose'].basis()
    bow_socket = rest['pose'].m['hand_l'].inverted() @ rest['bow_m']
    horse_rest = base.br.Pose(stage.sc.horse)
    horse_rest.m = {n: m.copy() for n, m in rest['hp'].items()}
    horse_basis0 = horse_rest.basis()
    frames = []
    for old in approved:
        basis = rigid_blend_basis(rest_basis, old['pose'].basis(), MOTION_WEIGHT)
        # Damping the whole existing body clip retains its coordinated movement.
        # Keep each accepted wrist profile and original mitten pose fixed locally.
        for n in rest['pose'].order:
            if n.startswith(('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_')):
                basis[n] = rest_basis[n].copy()
        p = base.br.Pose(stage.sc.rig).fk(basis)
        # Soften the whole horse clip too, deriving the seat from the result.
        horse_source = base.br.Pose(stage.sc.horse)
        horse_source.m = {n: m.copy() for n, m in old['hp'].items()}
        horse_basis = rigid_blend_basis(horse_basis0, horse_source.basis(), MOTION_WEIGHT)
        # Plan the seat with Blender's actual evaluated horse, not the simple
        # humanoid FK helper's approximation of the horse rig inheritance.
        hp = evaluate_horse(stage, horse_basis)
        S = base.br.saddle_frame(hp, stage.s0, stage.torso_rest)
        seat = S @ stage.rider.pelvis
        p.apply('pelvis', Matrix.Translation(seat - p.head('pelvis')))
        torso_delta = p.m['spine_03'] @ old['pose'].m['spine_03'].inverted()
        spear = torso_delta @ old['spear']
        out = {**old, 'pose': p, 'bow_m': p.m['hand_l'] @ bow_socket,
               'hp': hp, 'horse_basis': horse_basis, 'S': S,
               'spear': spear, 'strap': base.br.strap_path(p, stage.kit['anchors'], spear), 'reins': []}
        local = p.basis()
        for n in basis:
            if n.startswith(('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_')):
                assert np.allclose(np.array(local[n]), np.array(rest_basis[n]), atol=3e-6), n
        assert (p.head('pelvis') - seat).length < 2e-6
        metrics = r25.r22.joint_metrics(p)
        rest_metrics = r25.r22.joint_metrics(rest['pose'])
        for k in ('upper_segment_m', 'forearm_segment_m'):
            assert abs(metrics[k] - rest_metrics[k]) < 2e-6, (old['p'], k, metrics, rest_metrics)
        assert metrics['upper_tail_elbow_gap_m'] < 2e-6 and metrics['lower_tail_wrist_gap_m'] < 2e-6
        assert abs(metrics['metacarpal_forearm_deg'] - rest_metrics['metacarpal_forearm_deg']) < .001
        frames.append(out)
    return frames, rest, bow_socket


def install_horse_samples(stage, frames):
    """Candidate horse samples in this process only; no source action edits."""
    samples = {(f['action'], round(f['frame'], 8)): f for f in frames}
    def horse_pose(action, frame, rear=0, lift_to_ground=False):
        assert not rear and not lift_to_ground
        f = samples[(action, round(frame, 8))]
        actual = evaluate_horse(stage, f['horse_basis'])
        for n in actual:
            assert np.allclose(np.array(actual[n]), np.array(f['hp'][n]), atol=3e-6), n
        return actual, Matrix.Identity(4)
    stage.horse_pose = horse_pose


def continuity(frames):
    by_phase = {f['p']: f for f in frames}
    table = base.bid.IDLE_TABLE
    rows = []
    for a, b in zip(table, table[1:] + table[:1]):
        pa, pb = by_phase[a]['pose'], by_phase[b]['pose']
        rows.append({'from': a, 'to': b,
                     'hand_step_mm': (pa.head('hand_l') - pb.head('hand_l')).length * 1000,
                     'head_step_mm': (pa.head('Head') - pb.head('Head')).length * 1000,
                     'head_rotation_step_deg': math.degrees(pa.m['Head'].to_quaternion().rotation_difference(pb.m['Head'].to_quaternion()).angle),
                     'bow_rotation_step_deg': math.degrees(by_phase[a]['bow_m'].to_quaternion().rotation_difference(by_phase[b]['bow_m'].to_quaternion()).angle)})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref = source.reference_snapshot()
    stage, originals, frozen = r14.prepare()
    source.validate_reference(stage, ref)
    receipt = HERE / 'rest_lower_r25_receipt.json'
    prior = json.loads(receipt.read_text())
    for rel, sha in prior['source_sha256'].items():
        assert base.sha(base.REPO / rel) == sha, rel
    socket = Matrix(json.loads((HERE / 'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    frames, rest, bow_socket = build_frames(stage, originals, socket)
    install_horse_samples(stage, frames)
    sel = r14.r9.r8.r7.selection()
    objects = [stage.kit[k] for k in ('bow', 'bow_string', 'quiver', 'tack')]
    objects += [stage.sc.horse_mesh, base.warrior._STATE['source'], bpy.data.objects[base.warrior.ARMS]]
    protected = {o.name: r25.r20.fit.r12.fingerprint(o.data) for o in objects}
    material_signatures = {m.name: r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    checks = []
    for f in frames:
        r23.apply(stage, f, True)
        contacts, arm = r14.contacts(stage), r14.r9.r8.r7.contacts(sel)
        ids, pts = source.source_hand_local(stage)
        assert ids == ref['ids']
        error = float(np.max(np.abs(pts - np.array(ref['hand_local_coordinates']))))
        assert error < 3e-6, error
        bad = {k: v for k, v in contacts.items() if k.endswith('_pairs') and k != 'bow_visible_hands_pairs' and v}
        assert not bad, (f['p'], bad)
        assert arm['forearm_body_pairs'] == 0, (f['p'], arm)
        checks.append({'phase': f['p'], 'joint_metrics': r25.r22.joint_metrics(f['pose']),
                       'source_fist_error_m': error, 'contacts': contacts, 'arm_body': arm,
                       'reins_vertices': len(stage.kit['reins'].data.vertices)})
    steps = continuity(frames)
    assert max(r['hand_step_mm'] for r in steps) < 15, steps
    assert max(r['head_rotation_step_deg'] for r in steps) < 3, steps
    assert max(r['bow_rotation_step_deg'] for r in steps) < 3, steps
    assert steps[-1]['hand_step_mm'] < 2 and steps[-1]['head_rotation_step_deg'] < .5, steps[-1]
    print('## R26 checked', len(checks), 'poses; table seam', json.dumps(steps[-1]), flush=True)
    base.rs.setup_render(base.CFG, 12)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R26_Rest_Fidget_Review')
    close_focus = stage.sc.rig.matrix_world @ Vector((0, -.10, 1.79))
    phases = sorted(set(base.bid.IDLE_TABLE))
    for f in frames:
        if f['p'] not in phases:
            continue
        r23.apply(stage, f, True)
        # Same facing and 30-degree elevation as the existing sprite review.
        stage.sc.tt.rotation_euler.z = base.hc.facing_turn(1)
        bpy.context.view_layer.update()
        base.hc.gk.aim_camera(cam, Vector((0, 0, 1.40)), Vector((0, 1, -math.tan(math.radians(30)))), 3.9)
        dest = OUT / 'frames/game' / f'{f["p"]:02d}.png'
        dest.parent.mkdir(parents=True, exist_ok=True)
        base.hc.gk.render_png(cam, dest, (360, 360))
        stage.sc.tt.rotation_euler.z = 0
        bpy.context.view_layer.update()
        base.hc.gk.aim_camera(cam, close_focus, Vector((-1, 1, -.18)), 1.60)
        dest = OUT / 'frames/close' / f'{f["p"]:02d}.png'
        dest.parent.mkdir(parents=True, exist_ok=True)
        base.hc.gk.render_png(cam, dest, (432, 432))
        print('## R26 rendered phase', f['p'], 'of', len(phases), flush=True)
    for name, sha in protected.items():
        assert r25.r20.fit.r12.fingerprint(bpy.data.objects[name].data) == sha, name
    for m in base.warrior._STATE['source'].data.materials:
        assert r14.r6.material_signature(m) == material_signatures[m.name], m.name
    for rel, sha in frozen.items():
        assert base.sha(base.REPO / rel) == sha, rel
    for path in (Path(__file__), Path(r25.__file__), receipt):
        frozen[str(path.relative_to(base.REPO))] = base.sha(path)
    result = {'operation': 'Damp existing coordinated rider and retargeted horse idle to 25 percent around approved R25 neutral; preserve local wrists/digits, gear and carrier table.',
              'source_sha256': frozen, 'reference_sha256': ref['source_sha256'], 'protected_meshes': protected,
              'material_signatures': material_signatures, 'checks': checks, 'continuity': steps,
              'motion_weight': MOTION_WEIGHT, 'idle_table': base.bid.IDLE_TABLE, 'entry_duration_ms': 150,
              'duration_ms': len(base.bid.IDLE_TABLE) * 150, 'phases_rendered': phases,
              'timing_evidence': 'Existing statically measured Horse Archer carrier table/delay; preview reproduces it, no live game trace.',
              'motion_source': 'Existing local full-body procedural mounted idle; horse uses authored Quaternius CC0 Idle/Idle_Headlow clips on the current retargeted mount. No claim of a human-authored rider donor.',
              'author_review': 'pending', 'installed': False,
              'coverage': '32 pose shape/joint/local wrist, evaluated horse matrix and sampled equipment/body contacts; pelvis tracks candidate saddle anchor by construction; all 71 carrier transitions including seam; 24 unique poses rendered in two views. No continuous collision, horse hoof-lock, full eight-facing loop, current saddle surface-contact or shooting/gait certification. Existing source bow-mount fit remains pending.'}
    (OUT / 'manifest.json').write_text(json.dumps(result, indent=2))
    (HERE / 'rest_fidget_r26_receipt.json').write_text(json.dumps(result, indent=2))
    print('## R26 review finished', result['duration_ms'], 'ms', flush=True)


if __name__ == '__main__':
    main()
