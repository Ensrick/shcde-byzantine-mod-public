"""Pin owned R26 evidence and exact shared-ledger replacements only."""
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
    tree=ast.parse((here/'checkpoint.py').read_text())
    additions=[ast.literal_eval(node.value) for node in ast.walk(tree) if isinstance(node,ast.Assign)
               and any(isinstance(target,ast.Name) and target.id=='addition' for target in node.targets)]
    assert len(additions)==1
    old_addition=additions[0]
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open' and item['evidence'].count(old_addition)==1
    addition=(' R26 PHYSICAL RUN IN PROGRESS2026-10-13: complete dressed native output preserved; fresh readback '
              '241 integer/240 half poses exact, zero live physics, protected R23 body/head/gear and R16 colours. '
              'Full241 output checks find both garments arm/shield0 but cape leg26frames and self/layer defects; '
              'complete three-view ON/OFF diagnostic shown, not accepted. Fixed/soft goal and modifier-stage probes '
              'isolate infeasible graded cape targets and added extrusion. C0 full481 native bootstrap completed but '
              'full shell carrier rejected at86; no M0 followed. Separate481-pose actual17 input fixture gate passes. '
              'Native raw/Subsurf clear in11 sparse attribution phases; thin/clamp shells still fail. Independent '
              'read-only feedback audit addresses fixed/soft face interiors, closed-gear containment and invalid '
              'surface rejection; eight geometric fixtures pass. F surface-only cape/secured seam/two-sided padded '
              'feedback experiment in progress with full input gates first; complete new native/frozen/contact/pixel '
              'and author review pending. Alert unchanged/unreviewed; no sprites/runtime/install/game/desktop. '
              'art/hospitaller/run_cloth_r26/INCIDENT.md.')
    old=item['evidence']
    new=old.replace(old_addition,addition)
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow=next(row for row in checklist.read_text().splitlines() if row.startswith('| Run/sprint |'))
    newrow=('| Run/sprint | R26 IN PROGRESS: R23 motion/head/gear/R16 colours protected. Full dressed diagnostic '
            'arm/shield0 but cape leg/self/layer FAIL; exact frozen readback passes. Invalid graded targets and added '
            'shell isolated. Full C0 bootstrap shell rejected; F native surface-only/secured seam feedback experiment '
            'with strict input/actual carrier gates pending. Eight fixtures pass; run_cloth_r26/INCIDENT.md | '
            'Complete corrected native/frozen contacts, multi-angle ON/OFF appearance and author verdict; periodic '
            'seam, alternate combinations and runtime joins |')
    witnesses=['dressing_e/initial_goals/preflight.json','dressing_f/prepare.json',
               'feedback_e/cloak_0_carrier.json','feedback_e/bootstrap_clamp_surfaces.json',
               'regression_carrier/tests.json','dressed_native/frozen_readback.json']
    receipt=dict(status='INVESTIGATION CHECKPOINT; correction/author acceptance pending',issue='X-ORDERS-03',
                 witnesses={name:sha(args.root/name) for name in witnesses},
                 active_experiment='feedback_f; no native output claimed',independent_reviewer='run_cloth_review',
                 no_install=True,no_game=True)
    (args.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    log=('2026-10-13 Sol PROGRESS Hospitaller R26 run cloth: exact frozen readback and complete3-angle diagnostic '
         'preserved; arm/shield0 but cape leg/self/layer rejected. Completed C0 native bootstrap rejected added '
         'extrusion at86; native/Subsurf0 in11 sparse attribution samples, not whole-run acceptance. All17 actual '
         'input fixture targets clear481 integers; independent read-only feedback review and eight synthetic '
         'geometry gates retained. New F surface-only native feedback experiment input checks in progress, '
         'body/head/gait/gear/R16 colours protected. Claim active; no sprites/runtime/install/game/desktop.')
    spec=dict(whole=[f.relative_to(repo).as_posix() for f in here.iterdir() if f.suffix in ('.py','.md')],
              rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]),
                    dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[oldrow,newrow]]),
                    dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('record(hospitaller): preserve rejected shell and exact native feedback gates\n\n'
          'Run correction remains open; no export, installation or game changes.\n\nAgent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
