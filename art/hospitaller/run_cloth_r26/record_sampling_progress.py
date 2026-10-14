"""Owned-row checkpoint for exact source sampling and still-open native cloth."""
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
    tree=ast.parse((here/'record_native_progress.py').read_text())
    previous=[ast.literal_eval(node.value) for node in ast.walk(tree) if isinstance(node,ast.Assign)
              and any(isinstance(target,ast.Name) and target.id=='addition' for target in node.targets)]
    assert len(previous)==1
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    item=next(item for parent in board['deliverables'] if parent['id']=='X-ORDERS'
              for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open' and item['evidence'].count(previous[0])==1
    stage=json.loads((args.root/'sampling_t3/prepare.json').read_text())
    assert stage['native_sampling']['references']==1921
    assert stage['native_sampling']['maximum_source_bone_error']==0.
    assert stage['native_sampling']['maximum_source_surface_error']==0.
    assert stage['native_sampling']['maximum_fixture_copy_error']==0.
    assert sha(args.root/'sampling_t3/inspection_native.blend')==stage['candidate_sha256']
    addition=(' R26 PHYSICAL RUN IN PROGRESS2026-10-14: author also reports cloak/arm catching. '
        'Original R23 body/head/gait/gear and R16 appearance protected; alert untouched/unreviewed. '
        'P feasible123hard/171graded sewing and481 body/gear/cape input proofs retained. Native P194 '
        'arm/self/layer, Q437/438 collar self fold, R2 bending166 self fold and S quality194 self/layer '
        'remain rejected; no C1 or corrected visual result. Independent tests find no local collar '
        'target squeeze or rest winding defect. J integer cape carrier fails real fractional Body '
        'contacts368.5 in native cache and frozen carrier; calf/hem attribution does not prove the '
        'mantle cause. Eighteen hardened geometry fixtures and seven actual native API regressions '
        'pass, including exact old/batched goal reports and half-phase rejection. T3 native60fps '
        'preparation preserves all1921 actual source quarter poses/canonical17 surfaces/copies with '
        'exact0 drift; raw quaternion sign-only copy fixes a reproduced preparation re-encoding '
        'error without weakening2e-6 guards. Original source/action data unchanged. Actual R23/Q '
        'reference inputs, private Body and isolated wind6/noise0 independently sampled; fresh '
        'saved T3 full input/dressing/action/RNA scope still pending. Cape positive body/gear goals '
        'are batched over all1921 samples, native T3 physics not yet run. Old J never reused at the '
        'new clock. Complete valid C0/M0/C1, final quarter contacts, full ON/OFF multi-angle '
        'appearance and author verdict remain OPEN. No sprites/runtime/install/game/desktop; '
        'work media owned on D, no Downloads scratch. art/hospitaller/run_cloth_r26/INCIDENT.md.')
    old=item['evidence']
    new=old.replace(previous[0],addition)
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow=next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow=('| Run/sprint | R26 IN PROGRESS: R23 gait/head/gear and R16 colours protected. P/Q/R2/S '
        'native folds remain rejected; J cape fails fractional Body contact. T3 denser native clock '
        'prep preserves1921 actual source poses/canonical17 surfaces exactly; saved input scope and '
        'batched cape goals pending, no T3 bake yet. Eighteen geometry/seven native API regressions '
        'PASS; run_cloth_r26/INCIDENT.md | Valid two-garment C0/M0/C1 and final quarter contacts, '
        'complete ON/OFF material views and author verdict; loop seam, other combinations and game joins |')
    names=['accuracy_s/mantle_0_carrier.json','reviewer/collar_room_v1/receipt.json',
        'reviewer/mantle_rest_topology_v1/receipt.json','reviewer/cloak_j_halfclock_v1/comparison.json',
        'reviewer/dense_clock_actions_v1/receipt.json','reviewer/dense_quaternion_copy_v1/receipt.json',
        'sampling_t3/prepare.json','sampling_t3/source_pose_check.json',
        'fixtures_dense_api/tests.json','dense_api_batch_v2/tests.json']
    receipt=dict(issue='X-ORDERS-03',status='SOURCE PREPARATION CHECKPOINT; native correction incomplete',
        witnesses={name:sha(args.root/name) for name in names},candidate_sha256=stage['candidate_sha256'],
        independent_reviewer='run_cloth_review',no_game=True,no_install=True,author_status='OPEN')
    (args.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    log=('2026-10-14 Sol CHECKPOINT Hospitaller R26 run cloth: preserve rejected P/Q/R2/S native '
        'folds and independently reproduced J fractional cape/Body contact. T3 native60fps input '
        'preparation has exact0 source drift over1921 actual quarters/17 surfaces. Sign-only raw '
        'quaternion copy and18 geometry/7 native API regressions retained. Full saved scope and '
        'batched positive cape targets pending; no T3 native solve or corrected appearance claimed. '
        'R23/R16 and alerts protected, continuing claimed run_cloth_r26 work only. No sprites, '
        'runtime, install, game, desktop or Downloads scratch.')
    spec=dict(whole=[p.relative_to(repo).as_posix() for p in here.iterdir() if p.suffix in ('.py','.md')],
        rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]),
              dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[oldrow,newrow]]),
              dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): preserve exact dense run inputs and fractional QA\n\n'
        'R26 source preparation checkpoint after83a52bbdca; native correction remains OPEN.\n'
        'All1921 actual source poses match exactly;18 geometry and7 native API fixtures pass.\n'
        'Keep failed native banks and original R23/R16 sources. No export or install.\n\n'
        'Agent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
