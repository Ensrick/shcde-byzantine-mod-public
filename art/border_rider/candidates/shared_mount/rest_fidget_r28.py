"""Readable coordinated rest gesture over the R28 full-body mounted idle."""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rest_fidget_r27 as r27
r26 = r27.r26
base, source, r14, r23 = r26.base, r26.source, r26.r14, r26.r23
OUT = base.ART / 'border_rider/review/rest_fidget_r28'
MOTION_WEIGHT = .50


def build(stage, originals, socket, weight):
    return r27.build(stage, originals, socket, weight)


def gesture(stage, f):
    """Whole-body layer: settle shoulders, glance down and readjust the bow.

    The carrier walks phases 12..24 forward and back. Its smooth envelope
    returns to the approved R25 rest without changing wrists, hands or the seat.
    """
    t = max(0., min(1., (f['p'] - 12) / 12))
    w = t * t * (3 - 2 * t)
    p = f['pose'].clone()
    # Shared upper-body shift, distributed over the spine rather than yanking
    # one shoulder. Feet/pelvis keep the synchronized underlying clip.
    for bone, fraction in [('spine_01', .30), ('spine_02', .35), ('spine_03', .35)]:
        p.rotate(bone, Quaternion(Vector((0, 0, 1)), math.radians(3 * w * fraction)))
    for bone in ('neck_01', 'Head'):
        p.rotate(bone, Quaternion(Vector((0, 0, 1)), math.radians(6 * w / 2)))
    # Bend at the actual elbow plane. The rigid wrist/fist and attached bow
    # follow the connected limb; no independent hand translations or digit edit.
    elbow = p.head('lowerarm_l')
    upper = (elbow - p.head('upperarm_l')).normalized()
    fore = (p.head('hand_l') - elbow).normalized()
    hinge = upper.cross(fore).normalized()
    p.rotate('upperarm_l', Quaternion(hinge, math.radians(3 * w)))
    elbow = p.head('lowerarm_l')
    upper = (elbow - p.head('upperarm_l')).normalized()
    fore = (p.head('hand_l') - elbow).normalized()
    p.rotate('lowerarm_l', Quaternion(upper.cross(fore).normalized(), math.radians(18 * w)))
    hand_delta = p.m['hand_l'] @ f['pose'].m['hand_l'].inverted()
    torso_delta = p.m['spine_03'] @ f['pose'].m['spine_03'].inverted()
    spear = torso_delta @ f['spear']
    a, b = r26.r25.r22.joint_metrics(f['pose']), r26.r25.r22.joint_metrics(p)
    for key in ('upper_segment_m', 'forearm_segment_m', 'upper_tail_elbow_gap_m', 'lower_tail_wrist_gap_m', 'metacarpal_forearm_deg'):
        assert abs(a[key] - b[key]) < (0.001 if key.endswith('_deg') else 2e-6), (key, a[key], b[key])
    local0, local1 = f['pose'].basis(), p.basis()
    for n in p.order:
        if n.startswith(('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_')):
            assert np.allclose(np.array(local0[n]), np.array(local1[n]), atol=3e-6), n
    return {**f, 'pose': p, 'bow_m': hand_delta @ f['bow_m'], 'spear': spear,
            'strap': base.br.strap_path(p, stage.kit['anchors'], spear),
            'gesture_weight': w, 'reins': []}


def synchronize_seat(stage, f):
    horse = stage.sc.horse
    rig = stage.sc.rig
    S = base.br.saddle_frame(f['hp'], stage.s0, stage.torso_rest)
    # Track both position and orientation in the actual world frames of the two
    # rigs. Chest/head/arm fidgets remain coordinated above this seated pelvis.
    world_seat = horse.matrix_world @ S @ Matrix.Translation(stage.rider.pelvis) @ stage.rest_rot['pelvis'].to_4x4()
    p = f['pose'].clone()
    p.set('pelvis', rig.matrix_world.inverted() @ world_seat)
    hand_delta = p.m['hand_l'] @ f['pose'].m['hand_l'].inverted()
    torso_delta = p.m['spine_03'] @ f['pose'].m['spine_03'].inverted()
    spear = torso_delta @ f['spear']
    return {**f, 'pose': p, 'bow_m': hand_delta @ f['bow_m'], 'spear': spear,
            'strap': base.br.strap_path(p, stage.kit['anchors'], spear), 'reins': []}


def seat_check(stage, f):
    actual_hp = {b.name: b.matrix.copy() for b in stage.sc.horse.pose.bones}
    S = base.br.saddle_frame(actual_hp, stage.s0, stage.torso_rest)
    expected = stage.sc.horse.matrix_world @ S @ Matrix.Translation(stage.rider.pelvis) @ stage.rest_rot['pelvis'].to_4x4()
    actual = stage.sc.rig.matrix_world @ stage.sc.rig.pose.bones['pelvis'].matrix
    position_error = (actual.translation - expected.translation).length
    angle_error = math.degrees(actual.to_quaternion().rotation_difference(expected.to_quaternion()).angle)
    assert position_error < .0001 and angle_error < .01, (f['p'], position_error, angle_error)
    return {'evaluated_world_position_error_mm': position_error * 1000,
            'evaluated_world_rotation_error_deg': angle_error}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref = source.reference_snapshot()
    stage, originals, frozen = r14.prepare()
    source.validate_reference(stage, ref)
    receipt = HERE / 'rest_fidget_r27_receipt.json'
    prior = json.loads(receipt.read_text())
    for rel, sha in prior['source_sha256'].items():
        assert base.sha(base.REPO / rel) == sha, rel
    socket = Matrix(json.loads((HERE / 'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    old_frames, _, _ = build(stage, originals, socket, .50)
    old_frames = [synchronize_seat(stage, f) for f in old_frames]
    frames, rest, _ = build(stage, originals, socket, MOTION_WEIGHT)
    frames = [gesture(stage, synchronize_seat(stage, f)) for f in frames]
    assert np.allclose(np.array(frames[0]['pose'].m['pelvis']), np.array(rest['pose'].m['pelvis']), atol=3e-6)
    sel = r14.r9.r8.r7.selection()
    objects = [stage.kit[k] for k in ('bow', 'bow_string', 'quiver', 'tack')]
    objects += [stage.sc.horse_mesh, base.warrior._STATE['source'], bpy.data.objects[base.warrior.ARMS]]
    protected = {o.name: r26.r25.r20.fit.r12.fingerprint(o.data) for o in objects}
    materials = {m.name: r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    r26.install_horse_samples(stage, frames)
    checks = []
    for f in frames:
        r23.apply(stage, f, True)
        seat = seat_check(stage, f)
        contacts, arm = r14.contacts(stage), r14.r9.r8.r7.contacts(sel)
        ids, pts = source.source_hand_local(stage)
        assert ids == ref['ids']
        error = float(np.max(np.abs(pts - np.array(ref['hand_local_coordinates']))))
        assert error < 3e-6, error
        bad = {k: v for k, v in contacts.items() if k.endswith('_pairs') and k != 'bow_visible_hands_pairs' and v}
        assert not bad and arm['forearm_body_pairs'] == 0, (f['p'], bad, arm)
        checks.append({'phase': f['p'], 'gesture_weight': f['gesture_weight'], 'seat_sync': seat, 'source_fist_error_m': error,
                       'joint_metrics': r26.r25.r22.joint_metrics(f['pose']),
                       'contacts': contacts, 'arm_body': arm, 'reins_vertices': len(stage.kit['reins'].data.vertices)})
    steps = r26.continuity(frames)
    # A readable additive elbow gesture has a bounded native per-entry step.
    # Playback speed and rest pause are not accelerated.
    assert max(r['hand_step_mm'] for r in steps) < 35, steps
    assert max(r['head_rotation_step_deg'] for r in steps) < 3, steps
    assert max(r['bow_rotation_step_deg'] for r in steps) < 4, steps
    assert steps[-1]['hand_step_mm'] < 2 and steps[-1]['head_rotation_step_deg'] < .5, steps[-1]
    print('## R28 checked', len(checks), 'poses; seat sync max mm', max(r['seat_sync']['evaluated_world_position_error_mm'] for r in checks), 'seam', json.dumps(steps[-1]), flush=True)
    base.rs.setup_render(base.CFG, 12)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('R28_Readable_Rest_Idle')
    phases = sorted(set(base.bid.IDLE_TABLE))
    probe = '--probe' in sys.argv
    if probe:
        phases = [1, 18, 24]
    # Both amplitudes get the same true 57.37 px/m sprite camera and canvas.
    for label, sequence in [('before', old_frames), ('after', frames)]:
        r26.install_horse_samples(stage, sequence)
        for f in sequence:
            if f['p'] not in phases:
                continue
            r23.apply(stage, f, True)
            stage.sc.tt.rotation_euler.z = base.hc.facing_turn(1)
            bpy.context.view_layer.update()
            base.hc.gk.aim_camera(cam, Vector((0, 0, 1.40)), Vector(base.hc.GAME_DIR), 360 / base.hc.GAME_PPM)
            dest = OUT / 'frames' / label / f'{f["p"]:02d}.png'
            dest.parent.mkdir(parents=True, exist_ok=True)
            base.hc.gk.render_png(cam, dest, (360, 360))
            stage.sc.tt.rotation_euler.z = 0
            bpy.context.view_layer.update()
            if label == 'after':
                base.hc.gk.aim_camera(cam, stage.sc.rig.matrix_world @ Vector((0, -.10, 1.79)), Vector((-1, 1, -.18)), 1.60)
                dest = OUT / 'frames/close' / f'{f["p"]:02d}.png'
                dest.parent.mkdir(parents=True, exist_ok=True)
                base.hc.gk.render_png(cam, dest, (432, 432))
            if label == 'after' and f['p'] in (1, 24):
                for view, direction in {'front': (0, 1, -.12), 'left': (-1, 0, -.12)}.items():
                    base.hc.gk.aim_camera(cam, stage.sc.rig.matrix_world @ Vector((0, -.10, 1.79)), Vector(direction), 1.60)
                    base.hc.gk.render_png(cam, OUT / f'{view}_{f["p"]:02d}.png', (432, 432))
            print('## R28 rendered', label, 'phase', f['p'], 'of', len(phases), flush=True)
    for name, sha in protected.items():
        assert r26.r25.r20.fit.r12.fingerprint(bpy.data.objects[name].data) == sha, name
    for m in base.warrior._STATE['source'].data.materials:
        assert r14.r6.material_signature(m) == materials[m.name], m.name
    for rel, sha in frozen.items():
        assert base.sha(base.REPO / rel) == sha, rel
    for path in (Path(__file__), Path(r27.__file__), Path(r26.__file__), receipt):
        frozen[str(path.relative_to(base.REPO))] = base.sha(path)
    result = {'operation': 'Layer coordinated 3-degree torso turn, 6-degree head glance and 18-degree elbow bow readjustment over R27; preserve approved R25 neutral, rigid fists/local wrists and evaluated saddle sync.',
              'source_sha256': frozen, 'reference_sha256': ref['source_sha256'], 'protected_meshes': protected,
              'material_signatures': materials, 'checks': checks, 'continuity': steps,
              'motion_weight': MOTION_WEIGHT, 'baseline_motion_weight': .50, 'gesture_layer_degrees': {'torso_yaw': 3, 'head_yaw': 6, 'left_shoulder_hinge': 3, 'left_elbow_bend': 18},
              'idle_table': base.bid.IDLE_TABLE, 'entry_duration_ms': 150,
              'duration_ms': len(base.bid.IDLE_TABLE) * 150, 'phases_rendered': phases,
              'native_scale_review_px_per_m': base.hc.GAME_PPM,
              'timing_evidence': 'Existing statically measured Horse Archer carrier table/delay; no fresh live-game trace.',
              'author_review': 'pending', 'installed': False,
              'coverage': '32 source-fist, local wrist/digit, joint, evaluated world saddle position/orientation and sampled contacts; 71 carrier transitions. R27 and R28 rendered at matching native scale plus R28 close loop and front/left neutral/peak views. Saddle surface fit, hoof locking, continuous contacts, other facings and shooting/gaits untested.'}
    (OUT / 'manifest.json').write_text(json.dumps(result, indent=2))
    if not probe:
        (HERE / 'rest_fidget_r28_receipt.json').write_text(json.dumps(result, indent=2))
    print('## R28 review finished', flush=True)


if __name__ == '__main__':
    main()
