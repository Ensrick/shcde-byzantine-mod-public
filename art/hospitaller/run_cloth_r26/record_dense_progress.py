"""Row-owned checkpoint for the actual dense C0 and still-pending mantle."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    here=Path(__file__).resolve().parent
    repo=here.parents[2]
    tree=ast.parse((here/'record_sampling_progress.py').read_text())
    previous=[ast.literal_eval(node.value) for node in ast.walk(tree) if isinstance(node,ast.Assign)
              and any(isinstance(target,ast.Name) and target.id=='addition' for target in node.targets)]
    assert len(previous)==1
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    item=next(item for parent in board['deliverables'] if parent['id']=='X-ORDERS'
              for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open' and item['evidence'].count(previous[0])==1
    c0=json.loads((args.root/'dense_t3_c0/pass.json').read_text())
    assert c0['status'].startswith('PASS') and c0['native_frames']==961 and c0['contact_phases']==1921
    assert sha(args.root/'dense_t3_c0/cloak_0_carrier.json')==c0['carrier_gate_sha256']
    process=json.loads((args.root/'dense_t3_c0_process.json').read_text(encoding='utf-8-sig'))
    assert process['state']=='FINISHED' and process['native_exit_code']==0
    containment=json.loads((args.root/'reviewer/dense_c0_goal_containment_v1/result_fast/receipt.json').read_text())
    assert containment['status'].startswith('PASS') and containment['phases']==1921
    addition=(' R26 PHYSICAL RUN IN PROGRESS2026-10-14: original R23 gait/body/raised head/gear and '
        'R16 colours protected; alert untouched/unreviewed. P/Q/R2/S failed native folds and J '
        'fractional cape/Body failure remain preserved. T3 native60fps preparation and independent '
        'saved input scope preserve all1921 actual source quarter references/full garment/dressing/'
        'private Body/wind with exact0 drift. Fresh C0 completes native exit0,961 samples/1921 actual '
        'carrier contact poses clear, maximum readback4.768e-7; original assets unchanged. Independent '
        'actual41 sewn goals x17 fixtures x1921 poses pass closed containment/ambiguity; open Body '
        'has no solid-volume authority. Reproduced zero-face goal containment and unbound carrier '
        'gate digest defects corrected with RED/GREEN production tests, without changing physical '
        'parameters or clearance. Seven native timing regressions retain exact legacy field '
        'equivalence. New cached C0 proofs must include containment coverage. M0 begins against '
        'the valid dense C0 with unchanged Q physics; full input/native/carrier checks pending. '
        'No complete corrected two-garment result or appearance acceptance. Valid M0/C1, final '
        'quarter contacts, full ON/OFF views and author verdict remain OPEN. No sprites/runtime/'
        'install/game/desktop or Downloads scratch. art/hospitaller/run_cloth_r26/INCIDENT.md.')
    old=item['evidence']
    new=old.replace(previous[0],addition)
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow=next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow=('| Run/sprint | R26 IN PROGRESS: R23 gait/head/gear and R16 colours protected. '
        'Failed native trials retained. T3 exact1921 source/input scope PASS; C0 native961/'
        'carrier1921 PASS, independent full seam containment PASS. Two preflight defects now '
        'RED/GREEN guarded; M0 against dense C0 running, no corrected two-garment preview. '
        'run_cloth_r26/INCIDENT.md | Valid M0/C1, final quarter contacts and complete ON/OFF '
        'appearance with author verdict; loop seam, other combinations and game joins |')
    names=['dense_t3_c0/pass.json','dense_t3_c0_process.json',
        'reviewer/scope_t3/receipt.json','reviewer/dense_c0_goal_containment_v1/result_fast/receipt.json',
        'goal_containment_red/tests.json','goal_containment_green/tests.json',
        'dense_receipts_red/tests.json','dense_receipts_green/tests.json','dense_api_containment_green/tests.json']
    receipt=dict(issue='X-ORDERS-03',status='C0 PASSED; two-garment correction incomplete',
        witnesses={name:sha(args.root/name) for name in names},candidate_sha256=c0['prepared_source_sha256'],
        independent_reviewer='run_cloth_review',no_game=True,no_install=True,author_status='OPEN')
    (args.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    log=('2026-10-14 Sol CHECKPOINT Hospitaller T3 dense C0: actual native961/full1921 carrier '
        'contact checks PASS, max readback4.768e-7, original assets unchanged. Independent '
        '41goal/17fixture/1921pose containment audit PASS (open Body has no solid-interior authority). '
        'Two real preflight gaps reproduced RED and corrected GREEN: zero-face positive containment '
        'and predecessor gate digest binding. Seven native regression cases retain legacy fields. '
        'Fresh M0 running against dense C0, unchanged Q physics; M0/C1/final contacts/appearance '
        'and author verdict remain OPEN. R23/R16/alerts preserved. No runtime/install/game/desktop.')
    owned=('feedback.py','dense_native_bake.py','dense_freeze.py','test_dense_clock.py',
           'test_goal_containment.py','test_dense_receipts.py','record_dense_progress.py','INCIDENT.md')
    spec=dict(whole=[(here/name).relative_to(repo).as_posix() for name in owned],
        rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]),
              dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[oldrow,newrow]]),
              dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): preserve valid dense cape and close preflight gaps\n\n'
        'C0 actual native/carrier checks pass; M0 and appearance remain OPEN.\n'
        'Reproduce and guard zero-face goal containment and altered predecessor gate receipts.\n'
        'Protect R23/R16 and foreign shared edits; no deployment.\n\nAgent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
