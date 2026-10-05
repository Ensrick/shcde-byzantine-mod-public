"""Record verified R82 review evidence after native-image inspection."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'review/riding_right_r82'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    metrics=json.loads((OUT/'verification_metrics.json').read_text(encoding='utf-8'))
    receipt=json.loads((OUT/'review_receipt.json').read_text(encoding='utf-8'))
    assert receipt['checks_pass'] and metrics['source_hashes_verified'] and metrics['media_hashes_verified']
    rows=receipt['checks'];arm=max(x['arm_transport_error'] for x in rows);lower=max(x['turn_lower_error'] for x in rows)
    assert arm<5e-6 and lower<5e-6
    assert min(x['aim_yaw_deg'] for x in rows)==-90
    images=['side_phases.jpg','game_phases.jpg','matched_diagonal_right.jpg','_frames/side/056.png','_frames/game/056.png']
    review=dict(date='2026-10-04',reviewer='Codex static native-image inspection',
        inspected_sha256={p:sha(OUT/p) for p in images},
        observations=['Both full native phase banks retain the horse within the fixed camera frame and a connected seated torso through the turn and recovery.',
            'Matched R81/R82 views preserve entry/return and show the larger rightward turn at draw/release.',
            'Native full-draw side/game views show the bow arm and shield following the equipped torso. Occluded anatomy is not certified.',
            'Inherited entry/rest shield-body fitting and slung-spear overlap are retained separately, not called zero.'],
        complete_playback_review='Author review pending; complete phase-bank and native-still inspection is distinct from animation playback.',
        max_arm_transport_error=arm,max_directional_lower_body_error=lower,author_review='pending',installed=False)
    (OUT/'visual_review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    path=HERE.parents[1]/'CURRENT_ART.json';current=json.loads(path.read_text(encoding='utf-8'))
    current['riding_right_review']=dict(
        review='art/border_rider/review/riding_right_r82/README.md',
        adapter='art/border_rider/candidates/shared_mount/riding_right_r82.py',
        renderer='art/border_rider/candidates/shared_mount/render_riding_right_r82.py',
        loop_probe='art/border_rider/candidates/shared_mount/probe_riding_loop_r82.py',
        baseline='R80 full forward riding shot through R81 connected turn recipe; accepted R80/R81 and R79 stationary rear preserved separately',
        aim='right',relative_aim_degrees=-90,
        status='R82 complete rightward riding shot verified for author playback review, 2026-10-04. No export or installation.',
        coverage='120 complete primary native poses plus 15 at each of three additional gait offsets; five fresh loop samples; 240 native images in fixed side/game cameras. Complete phase banks, matched R81/R82 views and native full-draw images inspected.',
        turn_rule='Connected spine yaw15/45/40 percent bottom-to-top; all arms/fingers/equipment carried by chest. No post-turn world-space roll/refit.',
        native_fps=30,frame_count=120,duration_seconds=4,shot_seconds=3.6,horse_cycle_seconds=.8,release_seconds=2.05,
        shield_recipe=[13,.010,-4,.004,.002],
        checks='Native seat/fist/limb/bend/twist/elbow/equipment/string/continuity guards plus measured arm transport and unchanged lower-body turn; frozen source and media hashes verified.',
        contact_coverage=metrics['max_shield_contacts'],max_arm_transport_error=arm,max_directional_lower_body_error=lower,
        loop_pose_error=metrics['loop_pose_error'],
        pending=['Author playback review of this rightward riding action','Other firing directions and horse facings',
            'Exhaustive asynchronous clock/occlusion and native sprite-layer coverage','Mantle/cloth, other coats/loadouts and transitions',
            'Runtime timing/release events, sprite export and installation'])
    path.write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
    readme=OUT/'README.md';text=readme.read_text(encoding='utf-8')
    text=text.replace('Status: candidate generation/verification in progress, author review pending.','Status: verified native candidate ready for author playback review. Not installed.')
    text+=f'''\n## Completed evidence

All 165 equipped samples and five fresh seam samples pass. All 240 native
672-pixel RGBA images, source hashes and media hashes verify. Maximum arm
transport error is {arm:.3g}; directional lower-body error is {lower:.3g}.
Seat error is {metrics['max_seat_position_error_mm']:.5f}mm. Maximum native
adjacent step is {metrics['max_native_step_deg']:.2f} degrees. Physical string
length error remains below {metrics['max_string_length_error_m']:.3g}m.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
entry/rest shield-torso observations remain at
{metrics['max_shield_contacts']['torso']} pairs; slung-spear clearance is not newly certified.
Loop error is {metrics['loop_pose_error']:.3g} with a
{metrics['max_near_seam_step_deg']:.2f}-degree maximum immediate seam step.

Complete side/game phase banks, matched R81/R82 phases and native full-draw
side/game images were inspected. Full horse framing and connected seated
upper body are retained through the complete turn/recovery. Occluded anatomy
and animation playback remain for author review. Decoded MP4 contains 360
native frames at 30fps, three four-second repetitions; GIFs retain four-second
timing. No generated motion intermediates.

This larger local turn retains the source arm chains with the chest, verified
by the same native transport and lower-body checks. That does not certify
larger rear aims or arbitrary loadouts without fresh equipped review.

Storage: completed ignored R78 frames were preserved at
`D:\\CodexArtReviews\\border_rider_review_scratch\\r78_frames`, with a junction
at the original `_frames` path. Tracked review/source files were unchanged.
'''
    readme.write_text(text,encoding='utf-8')
    print(json.dumps(dict(author_review='pending',checks_pass=True,max_arm_transport_error=arm,max_directional_lower_body_error=lower)))
if __name__=='__main__':main()
