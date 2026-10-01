"""Isolated Sprint_Loop alternative to the rejected airborne B3 jog.

Round 2: preserve the accepted stride, lower right arm and spear, slow cycle.
Set posture before locking feet and omit the old jog's 9 cm pelvis raise.
Save action data and checks, never the base model or game.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import b1_common as b1
import b2_common as b2
import b3_jog as jog
import b3_walk as locomotion


CYCLE_MS = 900
LIFT, FORWARD, TILT = -0.07, 0.05, 40.0


def grip_offset(ctx, pose):
    return b2.UP * LIFT + b2.FRONT * FORWARD


def axis_of(ctx, pose):
    tilt = math.radians(TILT)
    return (b2.UP * math.cos(tilt) + b2.FRONT * math.sin(tilt)).normalized()


def main():
    spec = dict(jog.JOG, state='run', name='Run', donor=('UAL1', 'Sprint_Loop'),
                pelvis_up=0.0, align_lowest_sole=True, plant_height=0.04, plant_speed=0.04,
                keep=dict(jog.JOG['keep'], legs=0.75), pelvis_bob_keep=0.45)
    ctx, frames, poses, reports, checks, ppm = locomotion.build(
        spec, grip_offset=grip_offset, axis_of=axis_of, pre_lock_adjust=jog.shield_up)
    heights, soles = [], []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        heights.append((ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head).z)
        soles.append({side: round(b1.sole_min(ctx, side) * 1000, 3) for side in 'lr'})
    checks['pelvis_vertical_range_mm'] = round((max(heights) - min(heights)) * 1000, 3)
    checks['sole_height_world_mm'] = soles
    checks['closest_sole_above_ground_mm_max'] = round(
        max(min(row.values()) - b1.GROUND_Z * 1000 for row in soles), 3)
    print('## final contact', checks['feet'], checks['pelvis_vertical_range_mm'],
          checks['closest_sole_above_ground_mm_max'], checks.get('ground_alignment_dz_m'))
    assert checks['grip']['wrist_bend_deg_max'] <= 8
    assert checks['grip']['knuckle_deg_max'] <= 5
    assert checks['feet']['sole_min_mm'] >= 0.5
    assert checks['feet']['planted_drift_mm'] <= 1
    assert all(checks['feet']['plants'][side] for side in 'lr')
    assert min(min(row.values()) for row in soles) - b1.GROUND_Z * 1000 <= 2
    assert checks['pelvis_vertical_range_mm'] <= 80
    assert not any(checks['shield_overlap_pairs_max'].values())
    assert checks['spear_body_pairs_max'] == 0
    first, last, times = frames
    meta = {'base': b2.BASE.name, 'grip_file': b2.GRIP_FILE.name, 'carry': b2.CARRY,
            'donor': {'library': 'UAL1', 'clip': 'Sprint_Loop', 'frames': [first, last]},
            'keep': spec['keep'], 'swing_share': spec['swing'],
            'pelvis_bob_keep': spec['pelvis_bob_keep'],
            'sample_times': [round(t, 4) for t in times], 'checks': checks,
            'preview_cycle_ms': CYCLE_MS,
            'carry_revision': {'hand_drop_from_round1_m': 0.15, 'spear_forward_from_vertical_deg': TILT},
            'carrier': 'private movement candidate; no installed game slots or timing',
            'recipe': 'Round 1 stride unchanged; right grip lowered 15 cm, shaft 40 degrees forward from vertical; cycle retimed from 667 to 900 ms',
            'builder_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    b1.DATA = HERE
    path = b2.save_state('run', {
        'Hoplite_Run': ([t * CYCLE_MS / (1000 * last / b1.FPS) for t in times + [last]], poses + [poses[0]]),
        'Hoplite_Run_Phases': (list(range(16)), poses[0::2]),
        'Hoplite_Run_X': (list(range(16)), poses[1::2])}, meta)
    source = json.loads(path.read_text())
    baseline = json.loads((HERE.parent / 'run.json').read_text())
    changed = []
    for action, rows in source['actions'].items():
        old = baseline['actions'][action]
        for channel in ('rotation_quaternion', 'location'):
            for bone, values in rows.get(channel, {}).items():
                if values != old[channel][bone]:
                    changed.append((action, channel, bone))
                    assert channel == 'rotation_quaternion' and bone in ('upperarm_r', 'lowerarm_r', 'hand_r'), (channel, bone)
    assert source['digit_pose_wxyz'] == baseline['digit_pose_wxyz']
    checks['protected_motion'] = {'baseline_sha256': hashlib.sha256((HERE.parent / 'run.json').read_bytes()).hexdigest(),
        'unchanged': 'all body channels except right upper arm, forearm and hand rotations; original fingers',
        'changed_channels': changed}
    source['meta']['checks'] = checks
    path.write_text(json.dumps(source, indent=1))
    (HERE / 'checks.json').write_text(json.dumps(checks, indent=2) + '\n')
    print('## candidate', path)
    print('## run', {k: checks[k] for k in ('pelvis_vertical_range_mm',
        'closest_sole_above_ground_mm_max', 'stride_per_cycle_m', 'feet', 'props')})
    print('## donor', first, last)


if __name__ == '__main__':
    main()
