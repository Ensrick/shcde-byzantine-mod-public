"""Isolated Sprint_Loop alternative to the rejected airborne B3 jog.

Keep the existing Hoplite jog's spear/shield carry with the Sprint_Loop donor.
Set posture before locking feet and omit the old jog's 9 cm pelvis raise.
Save action data and checks, never the base model or game.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import b1_common as b1
import b2_common as b2
import b3_jog as jog
import b3_walk as locomotion


def main():
    spec = dict(jog.JOG, state='run', name='Run', donor=('UAL1', 'Sprint_Loop'),
                pelvis_up=0.0, align_lowest_sole=True, plant_height=0.04, plant_speed=0.04,
                keep=dict(jog.JOG['keep'], legs=0.75), pelvis_bob_keep=0.45)
    ctx, frames, poses, reports, checks, ppm = locomotion.build(
        spec, grip_offset=jog.grip_offset, axis_of=jog.axis_of, pre_lock_adjust=jog.shield_up)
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
            'carrier': 'private movement candidate; no installed game slots or timing',
            'recipe': 'Sprint_Loop legs at 75%, pelvis bob at 45%; B3 carry, posture before foot lock and ground alignment; approved walk untouched',
            'builder_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    b1.DATA = HERE
    path = b2.save_state('run', {
        'Hoplite_Run': (times + [last], poses + [poses[0]]),
        'Hoplite_Run_Phases': (list(range(16)), poses[0::2]),
        'Hoplite_Run_X': (list(range(16)), poses[1::2])}, meta)
    (HERE / 'checks.json').write_text(json.dumps(checks, indent=2) + '\n')
    print('## candidate', path)
    print('## run', {k: checks[k] for k in ('pelvis_vertical_range_mm',
        'closest_sole_above_ground_mm_max', 'stride_per_cycle_m', 'feet', 'props')})
    print('## donor', first, last)


if __name__ == '__main__':
    main()
