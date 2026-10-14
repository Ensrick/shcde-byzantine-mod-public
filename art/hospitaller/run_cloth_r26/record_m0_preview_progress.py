"""Record the passed diagnostic pair without promoting it to final feedback."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    mantle = read(args.root / 'dense_t3_m0_bounds/pass.json')
    assert mantle['label'] == 'mantle_0' and mantle['native_frames'] == 961
    assert mantle['contact_phases'] == 1921 and mantle['original_assets_unchanged']
    bake = read(args.root / 'pair_t3_m0/bake.json')
    assert bake['diagnostic_pair'] and bake['sequential_feedback_passes'] == 0
    surfaces = read(args.root / 'pair_t3_m0/frozen_surfaces.json')
    assert surfaces['status'] == 'PASS actual frozen surfaces'
    assert surfaces['checked_phases'] == 961 and surfaces['check_step'] == .25
    media = read(args.root / 'pair_t3_m0_proof/media.json')
    assert len(media['audit_sheets']) == 42 and len(media['animations']) == 2
    assert not media['author_accepted']
    parent = read(args.root / 'pair_t3_m0_proof/parent_visual_review.json')
    reviewer = read(args.root / 'pair_t3_m0_proof/reviewer_visual_review.json')
    assert not parent['author_accepted'] and not reviewer['author_accepted']
    assert parent['candidate_sha256'] == reviewer['candidate_sha256'] == bake['candidate_sha256']
    process = read(args.root / 'dense_t3_c1_process.json')
    assert process['state'] == 'RUNNING' and process['pass_name'] == 'cloak_1'
    board = read(repo / 'PROJECT_WORK_ITEMS.json')
    item = next(item for parent in board['deliverables'] if parent['id'] == 'X-ORDERS'
                for item in parent['items'] if item['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    extra = (' Diagnostic update2026-10-14: full M0 native961/carrier1921 PASS with unchanged '
             'T3/Q physics; source assets unchanged. Explicit C0/M0 pair (zero completed '
             'feedback cycles) passes fresh saved readback481+480 and actual final961 quarter '
             'surface checks. Native six-angle ON/OFF render complete;42 chronological sheets '
             'cover61 phases121..241 per view. Parent and independent reviewer find no sampled '
             'mantle slip/helmet bunching/arm or sword snag; cape billow remains. Diagnostic '
             'right121/241 cape silhouette differs, so loop acceptance is OPEN. Actual GIFs '
             'in pair_t3_m0_proof; not final or author accepted. C1 started19:18:22UTC against '
             'passed M0; final C1/readback/contacts/appearance, author verdict and loop remain '
             'OPEN. No alert/game/install/sprite change.')
    old = item['evidence']
    assert extra not in old
    checklist = repo / 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow = next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow = ('| Run/sprint | R26 IN PROGRESS: R23 gait/head/gear and R16 colours protected. '
              'Failed native trials retained. Exact1921 input scope, C0/M0 native961/carrier1921 '
              'PASS. Diagnostic C0/M0 fresh readback and961 quarter actual surfaces PASS; '
              'six-angle ON/OFF GIFs rendered and all42 sheets inspected by parent/reviewer '
              'with no sampled snag/slip blocker. C1 against secured mantle running. '
              'run_cloth_r26/INCIDENT.md | Final C1/readback/quarter contacts and complete '
              'ON/OFF appearance with author verdict; loop seam (diagnostic endpoint mismatch), '
              'other combinations and game joins |')
    log = ('2026-10-14 Sol CHECKPOINT Hospitaller actual run preview: M0 native961/carrier1921 '
           'PASS unchanged T3/Q; explicit diagnostic C0/M0 saved readback481+480 and961 final '
           'quarter actual surfaces PASS. Six-angle native ON/OFF render and GIFs complete; '
           'parent/reviewer inspect all42 chronological sheets, no sampled scarf/slip/snag '
           'blocker. Right121/241 cape silhouette mismatch retained for loop review. C1 '
           'starts19:18:22UTC wrapper3232 against passed M0. Diagnostic is not completed '
           'feedback or author acceptance; all final gates OPEN. R23/R16/alerts/game untouched.')
    spec = dict(whole=[(here / name).relative_to(repo).as_posix()
                       for name in ('record_m0_preview_progress.py', 'INCIDENT.md')],
                rows=[dict(path='PROJECT_WORK_ITEMS.json', text='',
                           replace=[[json.dumps(old, ensure_ascii=False), json.dumps(old + extra, ensure_ascii=False)]]),
                      dict(path=checklist.relative_to(repo).as_posix(), text='', replace=[[oldrow, newrow]]),
                      dict(path='WORK_LOG.md', text=log)])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (args.out / 'message.txt').write_text(
        'art(hospitaller): record actual secured-mantle run preview\n\n'
        'Preserve diagnostic boundary and endpoint residual; final C1 remains pending.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')


if __name__ == '__main__':
    main()
