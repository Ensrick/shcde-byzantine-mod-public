"""Bind the reviewed body-only study without promoting cloth or the whole bank."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    scene = args.root / 'body_i/inspection_precloth.blend'
    build = read(scene.with_name('build.json'))
    audit_path = scene.with_name('audit_motion.json')
    audit = read(audit_path)
    digest = sha(scene)
    assert digest == build['candidate_sha256'] == audit['candidate_sha256']
    assert audit['status'] == 'PASS equipped motion' and audit['samples'] == 161
    assert not audit['failures'] and not audit['original_asset_deficits']
    media_path = args.root / 'body_i_proof/media.json'
    media = read(media_path)
    assert media['candidate_sha256'] == digest and len(media['outputs']) == 41
    assert not media['author_accepted'] and len(media['animations']) == 1
    animation = media['animations'][0]
    assert animation['state'] == 'bare' and animation['frames'] == 41
    assert sha(Path(animation['path'])) == animation['sha256']
    sheets_path = args.root / 'body_i_review_sheets/sheets.json'
    sheets = read(sheets_path)
    assert sheets['candidate_sha256'] == digest and len(sheets['outputs']) == 6
    assert all(sha(Path(row['path'])) == row['sha256'] and row['frames'] == 41 for row in sheets['outputs'])
    checkpoint = dict(status='BODY-ONLY MOTION STUDY; AUTHOR AND CLOTH PENDING',
        scene=str(scene), candidate_sha256=digest, source=str(build['source']), source_sha256=build['source_sha256'],
        donor=build['donor'], active_frames=[121, 201], fps=30,
        equipped_motion_gate=dict(path=str(audit_path), sha256=sha(audit_path),
            samples=161, maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
            maximum_grip_error=audit['maximum_mount_matrix_error'], recovery_error=audit['recovery_world_error'],
            actual_surface_failures=0, original_asset_deficits=0),
        media=dict(path=str(media_path), sha256=sha(media_path), animation=animation),
        visual_review=dict(reviewer='Codex root self-review; not independent',
            coverage='All41 supplied native phases in all6 views; source render and chronology inspected.',
            sheets=str(sheets_path), sheets_sha256=sha(sheets_path),
            observations=['Blade lifts on the sword side and descends to a low guard; shield remains supported.',
                'Explicit arm recovery removes the isolated58.62deg final reset; original fitted grip retained.'],
            limitations=['Modest head-side preparation, not a deep behind-head windup or exact donor technique.',
                'Blade-axis calibration regression is not a complete cutting-edge-plane fidelity proof.',
                'No new cloth baked or ON/OFF garment review; no action joins or game cadence proof.']),
        author_review='PENDING', installation='NONE; no runtime/sprites/game writes')
    (here / 'motion_checkpoint.json').write_text(json.dumps(checkpoint, indent=2) + '\n', encoding='utf-8')
    case_path = repo / 'art/reference_workflow/cases/hospitaller_shield_overhead_r27/case.json'
    case = read(case_path)
    case['candidate'] = dict(path=str(scene), sha256=digest)
    case['evidence'] = ['art/hospitaller/foot_attacks_r27/motion_checkpoint.json']
    case['visual_review'] = dict(status='BODY-ONLY SELF-REVIEW; CLOTH AND AUTHOR PENDING',
        candidate_sha256=digest, **checkpoint['visual_review'])
    case_path.write_text(json.dumps(case, indent=2) + '\n', encoding='utf-8')
    board = read(repo / 'PROJECT_WORK_ITEMS.json')
    item = next(item for parent in board['deliverables'] for item in parent['items'] if item['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    extra = (' R27 BODY CHECKPOINT2026-10-14 supersedes C-running note: C numeric pass rejected shallow pixels; '
        'measured actual source grip-slot rotation and reproduced/fixed world/local blade-axis mapping. '
        'E contact/speed failures and interrupted F retained. G clear surfaces but isolated181 forearm reset58.62deg. '
        'I003c5594 preserves cut and adds explicit native recovery to201;161 saved half poses PASS, max6.83116deg, '
        'grip3.8147e-6, exact ready return, no actual equipped intersections or original-asset deficit. '
        'All41 phases/six native bare views self-reviewed and shown as body-only study. '
        'Current motion_checkpoint.json binds scene/media; author verdict, fresh cloth and ON/OFF review pending. '
        'Fresh Q-garment attack input preparation J running, no physics output yet. '
        'No R26 run/alert/sprites/runtime/install/game change; full bank and joins remain OPEN.')
    assert extra not in item['evidence']
    checklist = repo / 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow = next(line for line in checklist.read_text(encoding='utf-8').splitlines() if line.startswith('| Descending/overhead cut |'))
    newrow = ('| Descending/overhead cut | R27 BODY-ONLY STUDY I003c5594: complete chop/recovery,161 saved half poses '
        'PASS, original assets/grips/limits intact, max6.83116deg, no actual equipped intersections and exact ready return. '
        'All41 phases/six native bare views self-reviewed; motion_checkpoint.json. Fresh Q-garment attack preparation J running; '
        'no new cloth baked | Author motion verdict, native ON/OFF cloth review, deeper windup/edge-plane fidelity if needed; joins/game open |')
    note = ('2026-10-14 Sol CHECKPOINT R27 sword/shield body study I003c5594: complete chop/recovery121..201,161 half poses '
        'PASS max6.83116deg, grip3.8147e-6, exact ready return, actual equipped contacts0 and original art unchanged. '
        'Actual source slot and129-axis production regression fix reproduced mapping error0.345126 to1.72268e-6. '
        'E/G failures, F interruption and H serialization error retained; I explicit recovery fixes isolated G181 reset. '
        'All41 native phases/six bare views self-reviewed and shown, not author-approved or full technique fidelity. '
        'Fresh attack cloth preparation J running on unchanged Q garments; NO NEW BAKE/ON-OFF yet. '
        'No source R26/run/alert/sprite/runtime/install/game changes; full-bank/joins remain OPEN.')
    whole = [path.relative_to(repo).as_posix() for path in here.iterdir() if path.suffix in ('.py', '.md', '.json')]
    whole.append(case_path.relative_to(repo).as_posix())
    spec = dict(whole=sorted(whole), rows=[
        dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[json.dumps(item['evidence'], ensure_ascii=False),
            json.dumps(item['evidence'] + extra, ensure_ascii=False)]]),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md', text='', replace=[[oldrow, newrow]]),
        dict(path='WORK_LOG.md', text=note)])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (args.out / 'message.txt').write_text('Checkpoint shielded chop body study and fresh cloth preparation\n')


if __name__ == '__main__':
    main()
