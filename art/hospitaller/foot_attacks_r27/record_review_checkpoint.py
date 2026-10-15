"""Bind actual failed-cloth diagnostic media and update only owned tracking rows."""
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
    root = args.root
    stage = read(root / 'cloth_l/prepare.json')
    source = read(root / 'input_scope_l/verify/receipt.json')
    hard = read(root / 'native_l_m0/mantle_hard_targets.json')
    goals = read(root / 'native_l_m0/mantle_0_goals.json')
    fail = read(root / 'native_l_m0/mantle_0_carrier.json')
    diagnosis = read(root / 'output_diag_l/diagnostic.json')
    diagnostic = read(root / 'diagnostic_l/bake.json')
    media = read(root / 'diagnostic_l_proof/media.json')
    review = read(here / 'review_self.json')
    assert stage['candidate_sha256'] == source['candidate_sha256'] == sha(root / 'cloth_l/inspection_native.blend')
    assert source['status'].startswith('PASS') and source['count'] == 1921
    assert hard['status'].startswith('PASS') and hard['frames'] == 1921 and hard['hard_vertices'] == 112
    assert goals['status'] == 'PASS' and goals['phases'] == 1921 and goals['positive_vertices'] == 283
    assert fail['status'].startswith('FAIL') and fail['rows'][-1]['phase'] == 764.5
    assert not (root / 'native_l_m0/pass.json').exists() and not (root / 'native_l_c1').exists()
    assert diagnosis['saved_native_cache_present']
    assert [r for r in diagnosis['rows'] if r['phase'] == 765.][0]['native_body_pairs'] == 4
    assert diagnostic['candidate_sha256'] == review['scene_sha256'] == sha(root / 'diagnostic_l/inspection_diagnostic.blend')
    assert diagnostic['maximum_source_world_error'] == 0 and not diagnostic['live_physics']
    assert media['candidate_sha256'] == diagnostic['candidate_sha256'] and 'MOTION STUDY ONLY' in media['label']
    outputs = []
    for item in media['animations']:
        path = Path(item['path'])
        assert item['sha256'] == sha(path) == review[item['state'] + '_gif_sha256']
        assert item['frames'] == 41 and item['playback_duration_seconds'] == 2.73
        outputs.append(dict(path=str(path), sha256=item['sha256'], state=item['state'], bytes=path.stat().st_size))
    evidence_paths = ['cloth_l/prepare.json', 'input_scope_l/verify/receipt.json', 'native_l_c0/pass.json',
        'native_l_m0/mantle_hard_targets.json', 'native_l_m0/mantle_0_goals.json',
        'native_l_m0/progress.json', 'native_l_m0/mantle_0_carrier.json', 'native_l_m0_console.log',
        'output_diag_l/diagnostic.json', 'diagnostic_l/bake.json', 'diagnostic_l_proof/media.json']
    checkpoint = dict(status='BODY MOTION STUDY; CLOTH OUTPUT FAILED; AUTHOR REVIEW PENDING',
        action='Shielded short descending chop and recovery, Heater1',
        body='art/hospitaller/foot_attacks_r27/motion_checkpoint.json',
        candidate_l_stage_sha256=stage['candidate_sha256'],
        inputs=dict(full_scope_poses=1921, maximum_garment_error=source['maximum_garment_input_world_error'],
            hard_body_targets='PASS112 anchors/1921 poses', mantle_cloak_goals='PASS283 positive points/1921 poses'),
        output=dict(c0='PASS exact previously validated attack cloak carried across mantle-only pin edit',
            m0='FAILED after completed native bake', first_failed_native_phase=764.5,
            first_failed_original_phase=142.75, first_failed_row=fail['rows'][-1],
            native_cache_also_fails=True, c1='NOT STARTED; invalid mantle never becomes a collider'),
        diagnostic=dict(scene=str(root / 'diagnostic_l/inspection_diagnostic.blend'),
            sha256=diagnostic['candidate_sha256'], source_world_error=0., source_bone_poses=481,
            live_physics=False, postfilter=False, projection=False, media=outputs,
            label='MOTION STUDY ONLY - mantle/body contact remains - not exportable'),
        evidence={name:sha(root / name) for name in evidence_paths},
        review='art/hospitaller/foot_attacks_r27/review_self.json',
        open=['Author motion verdict', 'Native free mantle/Body contacts', 'Final C1/readback/contacts',
              'Garment endpoints and attack-bank joins', 'Other actions and shield combinations',
              'Native mapping/timing, export/install/game acceptance'],
        protection='Original I body/equipment/grips/R16 colours and accepted-for-now R26 run unchanged; no game/runtime/install/Downloads changes.')
    (here / 'cloth_checkpoint.json').write_text(json.dumps(checkpoint, indent=2) + '\n', encoding='utf-8')
    board = read(repo / 'PROJECT_WORK_ITEMS.json')
    item = next(i for parent in board['deliverables'] for i in parent['items'] if i['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    extra = (' R27 MOTION REVIEW CHECKPOINT2026-10-14: cloth_checkpoint.json supersedes running notes. '
        'L ab766ca8 full1921 input/hard112/positive283 gates PASS, exact valid attack C0 carried; M0 native baked '
        'but actual output FAIL764.5 with4 Body pairs, also reproduced by real native cache at765/766. '
        'No M0 PASS/C1. Diagnostic6639c2da freezes exact failed outputs, zero source-world drift481, no live physics/filter. '
        'Six-view41-pose ON/OFF native RGB GIFs self-reviewed, explicitly MOTION STUDY ONLY/not exportable. '
        'Author, mantle contact, joins/full bank/game remain OPEN; R26 run/alert/runtime/install untouched.')
    assert extra not in item['evidence']
    checklist = repo / 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow = next(line for line in checklist.read_text(encoding='utf-8').splitlines()
                  if line.startswith('| Descending/overhead cut |'))
    newrow = ('| Descending/overhead cut | R27 I body motion161 half-poses PASS, exact ready return. '
        'L full1921 input/hard112/positive283 gates PASS; native M0 output FAIL764.5 (also real cache765/766). '
        'Diagnostic6639c2da exact failed cloth, source worlds0/481, six-angle41-pose ON/OFF study self-reviewed. '
        'cloth_checkpoint.json; review_self.json | Author motion verdict; mantle/Body contacts, final C1/readback/contacts, '
        'deeper windup/edge-plane fidelity, garment joins/full bank/game; NOT exportable |')
    note = ('2026-10-14 Sol R27 motion-review boundary: L ab766ca8 full1921 source inputs PASS0 drift,112 hard body '
        'anchors and283 positive mantle/cloak goals PASS; exact validated K attack C0 carried across11 mantle-only '
        'pin releases, both front fastening patches retained. Native M0 completes553.44s but output rejects764.5 '
        'with4 Body crossings. Read-only cached diagnosis reproduces4 at765/766, refuting interpolation-only cause. '
        'No invalid carrier/C1/promotion. Diagnostic6639c2da freezes exact failed C0/M0 outputs without filter/projection '
        'or live physics;481 source bone worlds exact. Both native RGB six-view41-pose GIFs and12 whole-action '
        'sheets self-reviewed, explicitly motion study/not exportable; author motion, free-cloth contacts, garment '
        'joins and full bank remain OPEN. cloth_checkpoint.json/review_self.json; no R26 run/alert/game/runtime/install '
        'or Downloads changes. Current task returns a review artifact, not a completed cloth correction.')
    whole = [f'art/hospitaller/foot_attacks_r27/{name}' for name in (
        'README.md', 'diagnose_output.py', 'freeze_diagnostic.py', 'run_diagnostic_review.ps1',
        'record_review_checkpoint.py', 'cloth_checkpoint.json', 'review_self.json')]
    spec = dict(whole=whole, rows=[dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[
        [json.dumps(item['evidence'], ensure_ascii=False), json.dumps(item['evidence'] + extra, ensure_ascii=False)]]),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md', text='', replace=[[oldrow, newrow]]),
        dict(path='WORK_LOG.md', text=note)])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    (args.out / 'message.txt').write_text('Record shielded chop motion study and unresolved native mantle contact\n', encoding='utf-8')


if __name__ == '__main__':
    main()
