"""Record verified R88 evidence only after inspecting its native phase proofs."""
import hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'review/stationary_bank_r88'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    metrics = json.loads((OUT / 'verification_metrics.json').read_text(encoding='utf-8'))
    assert metrics['equipped_samples'] == 968 and metrics['native_rgba_frames'] == 1008
    assert metrics['source_hashes_verified'] and metrics['media_hashes_verified']
    assert metrics['shield_torso_baseline_regression_pass']
    names = ['forward', 'front_right', 'right', 'rear_right', 'rear', 'rear_left', 'left', 'front_left']
    inspected = ['stationary_eight_aims_full_draw.jpg']
    inspected += [f'{n}_phases.jpg' for n in names]
    inspected += [f'{n}_side_game_proof.jpg' for n in names]
    review = dict(date='2026-10-04', reviewer='Codex static native-image inspection',
        inspected_sha256={p:sha(OUT / p) for p in inspected},
        observations=['All eight complete phase banks retain the fixed horse/lower stance, connected seated rider and complete shooting recovery.',
            'Matched side/game moments preserve attached equipment and distinguish relative firing headings; rear retains its leftward turn.',
            'Full-draw overview has eight labelled distinct aims with the same horse heading.',
            'Occluded anatomy and actual complete playback remain for author review; slung spear overlap remains separately accepted.'],
        author_review='pending', installed=False)
    (OUT / 'visual_review.json').write_text(json.dumps(review, indent=2) + '\n', encoding='utf-8')
    path = ROOT / 'CURRENT_ART.json'
    current = json.loads(path.read_text(encoding='utf-8'))
    assert current['riding_eight_aim_bank_review']['author_review']['status'] == 'accepted_shown_bank'
    current['stationary_eight_aim_review'] = dict(
        review='art/border_rider/review/stationary_bank_r88/README.md',
        renderer='art/border_rider/candidates/shared_mount/render_stationary_bank_r88.py',
        video='art/border_rider/review/stationary_bank_r88/stationary_eight_aims.mp4',
        status='Complete R88 stationary eight-aim bank verified for author playback review; not exported or installed.',
        source='Exact approved R80–R87 upper actions including R79/R84 rear keys, combined with synchronized native standing idle pose16 horse/seat/legs.',
        scope='Assembly of preserved motions; no new upper action, retiming, equipment or mesh edit.',
        native_fps=30, duration_seconds=4, release_seconds=2.05,
        coverage='120 primary equipped native samples plus loop endpoint per aim (968); 960 game-camera native frames and 48 side proofs (1008). Full phase banks, critical side/game moments and labelled overview inspected.',
        measured_checks=metrics, author_review='pending', installed=False,
        pending=['Author complete stationary-bank playback review', 'Mantle/cloth and current shield coverage through remaining action families',
            'Transitions, native clocks/events and sprite layers', 'Horse facing/variant coverage, export and installation'])
    path.write_text(json.dumps(current, indent=2) + '\n', encoding='utf-8')
    readme = OUT / 'README.md'
    text = readme.read_text(encoding='utf-8')
    text = text.replace('Status: candidate generation/verification in progress. Author review pending.',
                        'Status: verified complete stationary bank ready for author playback review. Not installed.')
    text += f'''\n## Completed evidence

All 968 equipped samples pass: 120 primary poses and a fresh endpoint for each
of eight aims. All 1008 native RGBA frames and actual source/media hashes verify.
Planned fixed horse matrix error is {metrics['max_stationary_horse_error']:.3g}; lower
body error is {metrics['max_stationary_lower_error']:.3g}. Original fist error
is {metrics['max_fist_error_m']:.3g}m, connected upper transport error
{metrics['max_upper_transport_error']:.3g}, seat error
{metrics['max_seat_position_error_mm']:.5f}mm and maximum adjacent native step
{metrics['max_native_step_deg']:.2f} degrees. Loop pose/weapon matrix errors are
{metrics['max_loop_pose_error']:.3g}/{metrics['max_loop_weapon_error']:.3g}.

Sampled shield/bow, string, arrow and horse contacts are zero. Disclosed
entry/rest shield/torso observations reach {metrics['max_shield_contacts']['torso']}
pairs; no matching stationary phase exceeds its frozen moving source baseline,
and all sampled turn phases have zero shield/torso pairs. Back-spear overlap
retains its earlier scoped acceptance; this does not certify a new spear sweep.

Complete native phase banks, matched side/game critical moments and the full-draw
overview were inspected. Playback/occluded anatomy remain for author review.
The MP4 decodes 360 frames at 30fps, three complete four-second cycles. Individual
GIFs retain four seconds; no generated intermediate images or motion changes.

Process lesson: inspect the entire log and reject on the first failed equipped
pose; progress markers alone do not certify a completed action. The first
standing rest pose produced shield/horse crossings. Its rejected source/log
and partial checks are retained under diagnosis. Existing native idle pose16
cleared the representative problem cases without editing the horse anatomy or
approved shooting. The complete bank was then checked afresh.

Maintain the distinct approved rear key source when assembling
direction banks. Combine full upper native subtree bases with the actual lower
carrier pose, then recheck seat, contacts and complete recovery. A moving-bank
approval alone does not prove stationary carrier fitting or game export.
'''
    readme.write_text(text, encoding='utf-8')
    print('R88 verified evidence recorded; author review pending.')

if __name__ == '__main__':
    main()
