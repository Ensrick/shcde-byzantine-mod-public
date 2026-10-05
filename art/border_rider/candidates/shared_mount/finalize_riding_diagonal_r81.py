"""Record independently verified R81 evidence and the actual inspected views."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'review/riding_diagonal_r81'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    metrics=json.loads((OUT/'verification_metrics.json').read_text())
    receipt=json.loads((OUT/'review_receipt.json').read_text())
    rows=receipt['checks']
    assert receipt['checks_pass'] and metrics['source_hashes_verified'] and metrics['media_hashes_verified']
    arm=max(x['arm_transport_error'] for x in rows)
    lower=max(x['turn_lower_error'] for x in rows)
    assert arm<5e-6 and lower<5e-6
    inspected=['side_phases.jpg','game_phases.jpg','matched_forward_diagonal.jpg','_frames/side/056.png','_frames/game/056.png']
    review=dict(date='2026-10-04',reviewer='Codex static native-image inspection',
        inspected_sha256={p:sha(OUT/p) for p in inspected},
        observations=['Complete side and game phase banks retain the full horse in frame, connected seated body and complete recovery.',
          'Matched R80/R81 views retain the same entry/return while the equipped upper body turns diagonally at draw/release.',
          'Native full-draw side and game views show the shield with the bow arm and a connected draw arm. Occluded anatomy is not certified by these views.',
          'Back-spear overlap and inherited shield-body fitting observations are retained separately; not called zero.'],
        complete_playback_review='Author review pending; phase-bank/native-still inspection is distinct from watching animation playback.',
        max_arm_transport_error=arm,max_directional_lower_body_error=lower,
        author_review='pending',installed=False)
    (OUT/'visual_review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    path=HERE.parents[1]/'CURRENT_ART.json';current=json.loads(path.read_text())
    current['riding_diagonal_review']=dict(
        review='art/border_rider/review/riding_diagonal_r81/README.md',
        adapter='art/border_rider/candidates/shared_mount/riding_diagonal_r81.py',
        renderer='art/border_rider/candidates/shared_mount/render_riding_diagonal_r81.py',
        loop_probe='art/border_rider/candidates/shared_mount/probe_riding_loop_r81.py',
        baseline='Author-accepted R80 forward riding action; R79 stationary rear preserved separately',
        aim='forward_right',relative_aim_degrees=-45,
        status='R81 complete forward-right riding shot verified for author playback review, 2026-10-04. No export or installation.',
        coverage='120 complete primary native poses plus 15 at each of three additional gait offsets; five fresh loop seam samples; 240 native images from fixed full-horse side and game cameras; complete phase banks, matched R80 comparison and native full-draw views inspected.',
        turn_rule='Connected spine yaw,15/45/40 percent bottom-to-top; complete arms/fingers/equipment carried by chest. No post-turn world-space arm roll/refit.',
        native_fps=30,frame_count=120,duration_seconds=4,
        shot_seconds=3.6,horse_cycle_seconds=.8,release_seconds=2.05,
        shield_recipe=[13,.010,-4,.004,.002],
        checks='R80 native seat/fist/limb/bend/twist/elbow/equipment/string/continuity guards plus arm-transport and unchanged-lower-body turn guards; source and media hashes verified.',
        contact_coverage=metrics['max_shield_contacts'],
        max_arm_transport_error=arm,max_directional_lower_body_error=lower,
        loop_pose_error=metrics['loop_pose_error'],
        pending=['Author playback review of this diagonal riding action',
            'Other firing directions and horse facings',
            'Exhaustive asynchronous clock/occlusion and native sprite-layer coverage',
            'Mantle and cloth baking; other coats/loadouts and transitions',
            'Runtime timing/release event integration, sprite export and installation'])
    path.write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
    readme=OUT/'README.md';text=readme.read_text(encoding='utf-8')
    text=text.replace('Status: candidate generation/verification in progress; author review pending.','Status: verified native candidate ready for author playback review. Not exported or installed.')
    text+=f'''\n## Completed evidence

All 165 equipped samples and five fresh seam samples pass. All 240 native
672-pixel RGBA images, source hashes and media hashes verify. Maximum arm
transport error is {arm:.3g}; directional lower-body error is {lower:.3g}.
Seat position error is {metrics['max_seat_position_error_mm']:.5f}mm; wrist bends
remain left {metrics['max_wrist_bend_deg']['l']:.2f}/right {metrics['max_wrist_bend_deg']['r']:.2f} degrees.
Maximum native adjacent step is {metrics['max_native_step_deg']:.2f} degrees.
Sampled shield/bow, string, arrow and horse contacts are zero; inherited
shield-torso observations remain at 94 pairs in entry/rest fitting. Slung-spear
clearance is not newly certified. Loop matrix error is
{metrics['loop_pose_error']:.3g} with a {metrics['max_near_seam_step_deg']:.2f}-degree maximum immediate seam step.

Both complete phase banks, matched R80/R81 game-camera phases and native
full-draw side/game images were inspected. The horse stays in frame and the
seated upper body stays connected through entry, turn and recovery. Occluded
anatomy and animation playback remain for author review. MP4 decoding verifies
360 native frames at 30fps (three four-second repetitions); GIF timing remains
four seconds. No generated motion intermediates.

Process lesson: for this moderate directional turn, carrying the complete
calibrated arm chains with the chest preserves their original local alignment.
Both this transport and unchanged pelvis/legs are measured in the new adapter.
Do not treat this limited pass as permission to rotate the shield independently
or to apply the old outward-roll rule again after a torso turn.

Storage: completed ignored R75 native frames were also preserved at
`D:\\CodexArtReviews\\border_rider_review_scratch\\r75_frames` with a junction
at their original path; tracked assets/source files were unchanged.
'''
    readme.write_text(text,encoding='utf-8')
    print(json.dumps(dict(author_review='pending',arm_transport_error=arm,turn_lower_error=lower,checks_pass=True)))
if __name__=='__main__':main()
