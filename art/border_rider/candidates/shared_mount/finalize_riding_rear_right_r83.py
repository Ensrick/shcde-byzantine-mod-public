"""Record R83 verified evidence after complete native phase-bank inspection."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;OUT=HERE.parents[1]/'review/riding_rear_right_r83'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    metrics=json.loads((OUT/'verification_metrics.json').read_text(encoding='utf-8'))
    receipt=json.loads((OUT/'review_receipt.json').read_text(encoding='utf-8'));rows=receipt['checks']
    assert receipt['checks_pass'] and metrics['source_hashes_verified'] and metrics['media_hashes_verified'] and metrics['shield_torso_contact_regression_pass']
    assert min(x['aim_yaw_deg'] for x in rows)==-135 and metrics['max_torso_turn_deg']<=120.00001
    images=['side_phases.jpg','game_phases.jpg','matched_right_rear_right.jpg','_frames/side/056.png','_frames/game/056.png']
    review=dict(date='2026-10-04',reviewer='Codex static native-image inspection',
        inspected_sha256={p:sha(OUT/p) for p in images},
        observations=['Complete side/game phase banks retain full-horse framing, a seated connected body and complete turn/recovery.',
          'Matched R82/R83 views show the larger rear-quarter aim while the original entry and return remain intact.',
          'Native full-draw side/game views show the coordinated bow arms and attached shield; occluded anatomy is not certified.',
          'Slung spear overlap remains separate. Shield/torso observations do not increase over the matched R82 baseline.'],
        complete_playback_review='Author review pending; phase banks and native stills do not substitute for playback review.',
        author_review='pending',installed=False)
    (OUT/'visual_review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    current_path=HERE.parents[1]/'CURRENT_ART.json';current=json.loads(current_path.read_text(encoding='utf-8'))
    current['riding_rear_right_review']=dict(
        review='art/border_rider/review/riding_rear_right_r83/README.md',
        adapter='art/border_rider/candidates/shared_mount/riding_rear_right_r83.py',
        renderer='art/border_rider/candidates/shared_mount/render_riding_rear_right_r83.py',
        loop_probe='art/border_rider/candidates/shared_mount/probe_riding_loop_r83.py',
        baseline='Complete R80 curve/horse source; accepted R80/R81/R82 riding and R79 stationary rear remain protected',
        aim='rear_right',relative_aim_degrees=-135,
        status='R83 complete rear-right riding shot verified for author playback review, 2026-10-04. No export or installation.',
        coverage='120 complete primary native poses plus15 at three extra gait offsets; five fresh seam samples;240 native frames from fixed side/game cameras. Complete phase banks, matched R82/R83 phases and native full-draw images inspected.',
        turn_rule='Bounded120-degree trunk turn with15 degrees of paired native arm aim. Common bow/wrist target block, calibrated complete arm chains, original finger bases and source-relative forearm twist. No world-space outward roll or independent shield turn.',
        max_torso_turn_deg=metrics['max_torso_turn_deg'],max_common_reach_correction_m=metrics['max_common_reach_correction_m'],
        max_hand_target_error=metrics['max_hand_target_error'],max_original_finger_local_error=metrics['max_original_finger_local_error'],
        shield_recipe=[13,.010,-4,.004,.002],contact_coverage=metrics['max_shield_contacts'],
        shield_torso_contact_regression_pass=True,shield_torso_baseline_sha256=metrics['shield_torso_baseline_sha256'],
        native_fps=30,frame_count=120,duration_seconds=4,shot_seconds=3.6,horse_cycle_seconds=.8,release_seconds=2.05,
        loop_pose_error=metrics['loop_pose_error'],
        pending=['Author playback review of this rear-right riding action','Other firing directions and horse facings',
          'Exhaustive asynchronous clock/occlusion and native sprite-layer coverage','Mantle/cloth, coats/loadouts and transitions',
          'Runtime timing/release events, sprite export and installation'])
    current_path.write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
    path=OUT/'README.md';text=path.read_text(encoding='utf-8')
    text=text.replace('Status: candidate generation/verification in progress; author review pending.','Status: verified native candidate ready for author playback review. Not installed.')
    text+=f'''\n## Completed evidence

All165 equipped samples and five fresh seam samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
actual wrist target matrix error is {metrics['max_hand_target_error']:.3g};
original finger-local error is {metrics['max_original_finger_local_error']:.3g}.
Maximum torso turn is {metrics['max_torso_turn_deg']:.2f} degrees. The paired
grips were reachable without any common translation (maximum measured reach
correction {metrics['max_common_reach_correction_m']:.3g}m).

Seat position error is {metrics['max_seat_position_error_mm']:.5f}mm;
maximum adjacent native step is {metrics['max_native_step_deg']:.2f} degrees.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
shield-torso observations remain at {metrics['max_shield_contacts']['torso']} pairs
in entry/rest; every matched R83 sample is no greater than its R82 baseline.
The verifier freezes that baseline's path/hash separately. Slung-spear
clearance is not newly certified. Loop matrix error is
{metrics['loop_pose_error']:.3g}, immediate seam step
{metrics['max_near_seam_step_deg']:.2f} degrees.

Complete phase banks, matched R82/R83 views and native full-draw side/game
frames were inspected. Horse framing and connected seated body are retained
through entry, draw, release, turn and recovery. Occluded anatomy and actual
playback remain for author review. MP4 decodes360 frames at30fps, three complete
four-second repetitions; GIFs preserve four seconds. No generated intermediates.

Process lesson: a larger relative aim need not increase the prior trunk-turn
ceiling. Use common weapon/real wrist targets and calibrated complete arm
chains for the remaining aim, then independently verify both wrists, original
finger bases, native lengths, twist/bend, actual skin contacts and recovery.
The added matched shield/torso regression distinguishes inherited entry/rest
fitting from new interference; a maximum contact count alone cannot do that.
This is a limited local result, not a universal human-motion solver.
'''
    path.write_text(text,encoding='utf-8')
    print(json.dumps(dict(author_review='pending',checks_pass=True,max_hand_target_error=metrics['max_hand_target_error'],max_finger_local_error=metrics['max_original_finger_local_error'])))
if __name__=='__main__':main()
