"""Own-row checkpoint for exact sewn inputs and rejected native free folds."""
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
    tree=ast.parse((here/'record_current.py').read_text())
    previous=[ast.literal_eval(node.value) for node in ast.walk(tree) if isinstance(node,ast.Assign)
              and any(isinstance(target,ast.Name) and target.id=='addition' for target in node.targets)]
    assert len(previous)==1
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    item=next(item for parent in board['deliverables'] if parent['id']=='X-ORDERS'
              for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open' and item['evidence'].count(previous[0])==1
    addition=(' R26 PHYSICAL RUN IN PROGRESS2026-10-14: exact J native cape passes481 actual integer carrier '
        'checks. P feasible sewing retains123 hard collar/front pins and171 graded supports, with exact '
        'hard-only exclusion; all481 retained hard body/gear and positive cape target checks PASS. Original '
        'rest geometry/UVs/R16 colours and R23 motion/head/gear protected. P native full bake rejected: '
        'first shield ambiguity was duplicate grazing BVH hit, independently reproduced and corrected '
        'with float64 winding; same cached recheck then RED194 real free arm/self/layer fold. Q one-flag '
        'Body normal response native bake clears through436 but RED437/438 free-band self fold through '
        'stable hard collar, no Body/gear/C0 contact at failed phase. Independent exact native attribution '
        'and complete P ON/OFF diagnostic plus Q focused production-material chronology preserved; '
        'upper mantle bunching remains, neither is a corrected candidate. Fifteen geometry fixtures '
        'PASS including actual old-ray RED/new-outside GREEN, boundary and nonunit failure cases. '
        'R2 isolated angular bending .5to2 (coupled unused max1.5to2) native trial in progress; no mass, '
        'wind, quality, shape, sewing or other physics change. Complete two-garment native/C1/frozen/half '
        'contact and multi-angle appearance/author verdict pending. Alert untouched/unreviewed; no '
        'sprites/runtime/install/game/desktop. art/hospitaller/run_cloth_r26/INCIDENT.md.')
    old=item['evidence']
    new=old.replace(previous[0],addition)
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow=next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow=('| Run/sprint | R26 IN PROGRESS: protected R23 motion/head/gear/R16 colours. J cape481 actual '
        'carrier PASS; P123hard/171graded sewing and full body/gear/cape input gates PASS. Native P194 '
        'arm/self/layer fold rejected; Q Body response clears through436 then437/438 collar self fold '
        'rejected. Exact native independent attribution and diagnostic pixels preserved. R2 isolated '
        'bending resistance trial pending; mass/wind/quality/geometry/pins unchanged. Fifteen geometry '
        'fixtures pass; run_cloth_r26/INCIDENT.md | Complete corrected two-garment native/C1/frozen '
        'integer/half contacts, multi-angle ON/OFF appearance and author verdict; periodic seam, '
        'alternate combinations and runtime joins |')
    witnesses=['sewing_p/prepare.json','sewing_p/corrected_hard_targets.json','feedback_p/mantle_0_goals.json',
        'feedback_p/mantle_0_carrier.json','recheck_p/mantle_0_carrier.json',
        'reviewer/mantle_p_ambiguity_v1/receipt.json','reviewer/mantle_p_phase194_v1/receipt.json',
        'reviewer/mantle_p_phase194_v1/positive_goal_complement.json',
        'reviewer/sewing_p_scope_v6/receipt.json','response_q/prepare.json','response_q/mantle_0_carrier.json',
        'reviewer/mantle_q_phase437_v1/receipt.json','fixtures_winding_edges/tests.json',
        'pair_p/proof/media.json','pair_q/proof_focus/media.json']
    receipt=dict(issue='X-ORDERS-03',status='INVESTIGATION CHECKPOINT; complete correction not achieved',
        witnesses={name:sha(args.root/name) for name in witnesses},active_trial='bending_r2 native',
        independent_reviewer='run_cloth_review',no_game=True,no_install=True)
    (args.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    log=('2026-10-14 Sol PROGRESS Hospitaller R26 run cloth: exact P sewn inputs123hard/171graded pass481 '
        'body/gear/cape target gates; source geometry/UV/R16/R23 motion/gear preserved. Actual cached P194 '
        'arm/self/layer fold remains after independently proven shield classifier correction. Q native '
        'Body response clears through436 but real free collar self fold437/438 rejected; exact independent '
        'attribution and diagnostic production-material media retained. Fifteen fixtures PASS; R2 isolated '
        'bending trial in progress, same mass/wind/quality/pins/rest. No complete corrected result/author '
        'verdict claimed; alert untouched. Claim active; no sprites/runtime/install/game/desktop.')
    spec=dict(whole=[file.relative_to(repo).as_posix() for file in here.iterdir() if file.suffix in ('.py','.md')],
        rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]),
              dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[oldrow,newrow]]),
              dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): isolate native collar folds and repair containment QA\n\n'
        'Preserve P/Q native failures and diagnostic media; full run correction remains open.\n'
        'Fifteen geometric fixtures pass. No sprite export or installation.\n\nAgent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
