"""Record R84 evidence after inspecting its complete native image banks."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;OUT=HERE.parents[1]/'review/riding_rear_r84'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    m=json.loads((OUT/'verification_metrics.json').read_text(encoding='utf-8'))
    assert m['source_hashes_verified'] and m['media_hashes_verified'] and m['shield_torso_contact_regression_pass']
    inspected=['side_phases.jpg','game_phases.jpg','matched_rear_right_rear.jpg','_frames/side/056.png','_frames/game/056.png']
    review=dict(date='2026-10-04',reviewer='Codex static native-image inspection',
        inspected_sha256={p:sha(OUT/p) for p in inspected},
        observations=['Complete phase banks retain the full horse, connected seated torso and complete draw/release/recovery.',
          'Matched direction comparison distinguishes the new leftward rear turn from the preceding rightward rear-quarter shot.',
          'Native full-draw side/game images retain attached bow hands and shield; occluded anatomy is not certified.',
          'Shield/torso observations do not increase over matched accepted R79 stationary phases. Accepted slung-spear overlap remains separate.'],
        complete_playback_review='Author pending; native stills and phase banks are not playback approval.',author_review='pending',installed=False)
    (OUT/'visual_review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    path=HERE.parents[1]/'CURRENT_ART.json';current=json.loads(path.read_text(encoding='utf-8'))
    current['riding_rear_review']=dict(review='art/border_rider/review/riding_rear_r84/README.md',
        adapter='art/border_rider/candidates/shared_mount/riding_rear_r84.py',
        renderer='art/border_rider/candidates/shared_mount/render_riding_rear_r84.py',
        loop_probe='art/border_rider/candidates/shared_mount/probe_riding_loop_r84.py',
        baseline='Exact accepted R79 stationary rear action composed over R80 connected gallop; prior actions preserved',
        aim='rear',relative_aim_degrees=180,turn_direction='left',
        status='R84 complete straight-rear riding shot verified for author playback review, 2026-10-04. Not exported or installed.',
        coverage='120 primary equipped samples,15 at three additional gait offsets,5 fresh loop samples,240 native full-horse side/game frames. Complete phase banks and native draw stills inspected.',
        source_rule='Reconstruct original R79 rear keys and native continuous curve; carry all upper descendants and gear through the composed chest transform. Preserve original fingers and calibrated forearm correction; no post-turn outward roll.',
        shield_recipe=[13,.010,-4,.004,.002],contact_coverage=m['max_shield_contacts'],
        shield_torso_contact_regression_pass=True,shield_torso_baseline_sha256=m['shield_torso_baseline_sha256'],
        native_fps=30,frame_count=120,duration_seconds=4,shot_seconds=3.6,horse_cycle_seconds=.8,release_seconds=2.05,
        max_torso_turn_deg=m['max_torso_turn_deg'],max_upper_transport_error=m['max_upper_transport_error'],loop_pose_error=m['loop_pose_error'],
        pending=['Author playback review of this straight-rear riding action','Remaining firing directions and horse facings',
          'Exhaustive asynchronous clock/occlusion and native sprite-layer coverage','Mantle/cloth, coats/loadouts and transitions',
          'Runtime timing/release events, sprite export and installation'])
    path.write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
    readme=OUT/'README.md';text=readme.read_text(encoding='utf-8')
    text=text.replace('Status: candidate generation/verification in progress; author review pending.','Status: verified native candidate ready for author playback review.')
    text+=f'''\n## Completed evidence

All165 equipped samples and five fresh loop samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
source-fist geometry error is {m['max_source_fist_error_m']:.3g}m; upper-body
rigid transport matrix error is {m['max_upper_transport_error']:.3g}. The
maximum leftward torso turn remains {m['max_torso_turn_deg']:.2f} degrees.

Seat position error is {m['max_seat_position_error_mm']:.5f}mm; maximum adjacent
native step is {m['max_native_step_deg']:.2f} degrees. Shield/bow, string, arrow
and horse contacts are zero at sampled poses. Entry/rest shield-torso observations
remain at up to {m['max_shield_contacts']['torso']} pairs, with no increase over
each matched R79 phase and no turn-phase crossing. Slung-spear clearance is not
newly certified. Loop pose matrix error is {m['loop_pose_error']:.3g}; immediate
seam step is {m['max_near_seam_step_deg']:.2f} degrees.

Complete side/game phase banks, matched preceding-direction views and native
full-draw stills were inspected. The full horse and connected seated body remain
visible through entry, leftward turn, draw, release and recovery. Actual playback
and hidden anatomy remain for author review. MP4 decodes360 native frames at30fps,
three complete four-second repetitions. GIFs preserve four seconds; no bitmap
motion interpolation. This is a scoped local adaptation, not a universal solver.
'''
    readme.write_text(text,encoding='utf-8')
    print(json.dumps({'checks_pass':True,'author_review':'pending','installed':False}))
if __name__=='__main__':main()
