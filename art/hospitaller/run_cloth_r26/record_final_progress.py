"""Record completed cloth QA while keeping appearance and loop acceptance open."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    native = read(args.root / 'dense_t3_c1/pass.json')
    assert native['label'] == 'cloak_1' and native['native_frames'] == 961
    assert native['contact_phases'] == 1921 and native['original_assets_unchanged']
    process = read(args.root / 'dense_t3_c1_process.json')
    assert process['state'] == 'FINISHED' and process['native_exit_code'] == 0
    final = args.root / 'final_t3'
    bake = read(final / 'bake.json')
    candidate = sha(final / 'inspection_frozen.blend')
    assert not bake['diagnostic_pair'] and bake['sequential_feedback_passes'] == 1
    assert bake['candidate_sha256'] == candidate and not bake['original_asset_drift']
    assert bake['maximum_source_world_error'] == 0 and bake['final_live_physics'] == 0
    back = read(final / 'readback.json')
    assert back['status'] == 'PASS frozen readback' and back['candidate_sha256'] == candidate
    assert back['native_samples'] == 481 and back['intermediate_samples'] == 480
    assert back['source_world_error'] == 0 and not back['live_physics']
    surfaces = read(final / 'frozen_surfaces.json')
    assert surfaces['status'] == 'PASS actual frozen surfaces' and surfaces['candidate_sha256'] == candidate
    assert surfaces['checked_phases'] == 961 and surfaces['check_step'] == .25
    assert len(surfaces['fixture_names']) == 17 and not surfaces['failures'] and not surfaces['live_physics']
    proof = args.root / 'final_t3_proof'
    media = read(proof / 'media.json')
    assert media['candidate_sha256'] == candidate and not media['author_accepted']
    assert len(media['audit_sheets']) == 42 and len(media['animations']) == 2
    assert all(sha(Path(sheet['path'])) == sheet['sha256'] for sheet in media['audit_sheets'])
    assert all(animation['frames'] == 61 and sha(Path(animation['path'])) == animation['sha256']
               for animation in media['animations'])
    for name, media_key in (('parent_visual_review.json', 'media_receipt_sha256'),
                            ('reviewer_visual_review.json', 'media_sha256')):
        visual = read(proof / name)
        assert visual['candidate_sha256'] == candidate and not visual['author_accepted']
        assert visual[media_key] == sha(proof / 'media.json')
    board = read(repo / 'PROJECT_WORK_ITEMS.json')
    item = next(item for parent in board['deliverables'] if parent['id'] == 'X-ORDERS'
                for item in parent['items'] if item['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    extra = (' Completed cloth candidate2026-10-14: C1 native0 finishes19:43:38UTC; '
             'native961/carrier1921 PASS, original assets unchanged. Default C0/M0/C1 freeze '
             'records1 sequential feedback pass. Final SHA71539a506f7b3e8b2fcb89715976cd24ddf63d3a58099e244c4d22723f765a3e '
             'fresh481+480 readback PASS, source world error0, no live physics;961 actual '
             'quarter final surfaces/17 visible fixtures PASS. Native six-angle ON/OFF GIFs '
             'and42 chronological sheets complete; parent/reviewer inspect all61 supplied '
             'phases per view, no sampled scarf/slip/arm-sword snag blocker. Current media '
             'in final_t3_proof, author verdict pending. Raw cape/mantle endpoints121/241 '
             'do NOT match although protected actor matches: loop closure still OPEN, no '
             'seam filter/projection or finished gameplay-run claim. Other combinations, '
             'alert, export/game joins/install untouched and not newly verified.')
    old = item['evidence']
    assert extra not in old
    checklist = repo / 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow = next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow = ('| Run/sprint | R26 BAKED CLOTH CANDIDATE: R23 gait/head/gear and R16 colours '
              'protected. Exact1921 input scope and C0/M0/C1 native961/carrier1921 PASS. '
              'Final frozen481+480 readback and961 quarter actual surfaces/17 fixtures PASS, '
              'no live physics. Six-angle ON/OFF GIFs and all42 sheets reviewed by '
              'parent/reviewer; no sampled slip/bunch/snag blocker. '
              'run_cloth_r26/INCIDENT.md | Author clipping verdict; loop closure '
              '(raw garment endpoints differ); other combinations and game joins |')
    log = ('2026-10-14 Sol CHECKPOINT Hospitaller C1 cloth candidate: native0 finishes '
           '19:43:38UTC,961 native/1921 carrier PASS, source unchanged. Final71539a50 '
           'fresh481+480 readback/source error0 and961 quarter actual surfaces/17 fixtures '
           'PASS, no live physics. Native ON/OFF six-angle GIFs complete; parent/reviewer '
           'inspect all42 sheets, no sampled scarf/slip/arm-sword snag blocker. Garment '
           'endpoints do not match despite actor endpoint matching, so loop closure remains '
           'OPEN without seam filtering/projection. Author verdict pending; no source '
           'R23/R16/alert/sprite/runtime/install/game changes. Current preview final_t3_proof.')
    spec = dict(whole=[(here / name).relative_to(repo).as_posix()
                       for name in ('record_final_progress.py', 'INCIDENT.md')],
                rows=[dict(path='PROJECT_WORK_ITEMS.json', text='',
                           replace=[[json.dumps(old, ensure_ascii=False), json.dumps(old + extra, ensure_ascii=False)]]),
                      dict(path=checklist.relative_to(repo).as_posix(), text='', replace=[[oldrow, newrow]]),
                      dict(path='WORK_LOG.md', text=log)])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (args.out / 'message.txt').write_text(
        'art(hospitaller): record completed baked run cloth candidate\n\n'
        'Native, fresh readback and final displayed-surface checks pass.\n'
        'Author verdict and raw garment loop closure remain open.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')


if __name__ == '__main__':
    main()
