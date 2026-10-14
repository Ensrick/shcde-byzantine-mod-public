"""Own-row checkpoint for validated cape and unresolved mantle sewing."""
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
    tree=ast.parse((here/'record_progress.py').read_text())
    previous=[ast.literal_eval(node.value) for node in ast.walk(tree) if isinstance(node,ast.Assign)
              and any(isinstance(target,ast.Name) and target.id=='addition' for target in node.targets)]
    assert len(previous)==1
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    item=next(item for parent in board['deliverables'] if parent['id']=='X-ORDERS' for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open' and item['evidence'].count(previous[0])==1
    addition=(' R26 PHYSICAL RUN IN PROGRESS2026-10-13: J native cape and exact immutable carrier pass all481 '
        'integer actual surfaces, body/gear/self/containment/degeneracy gates; two-sided original R16 shader, '
        'no display extrusion/subdivision or cached-coordinate repair. R23 output motion/head/gear and colours '
        'protected. Full ON/OFF three-view uncoupled diagnostic retained, frozen readback241/240 exact, full '
        'surface regression RED; not accepted. K complete native mantle rejected added shell at1 and actual '
        'fixed Helmet contact at161/401. Independent audit confirms fully pinned collar conflict inside visible '
        'run, exact Head-bound Helmet, and no cache/clock/shader defect. L selective support150hard/172graded '
        'passes481 cape-input poses; no L bake. Bounded rest and Neck/Head transport screens rejected without '
        'guard expansion. Localized O sewing feasibility trial in progress against all17 actual body/gear '
        'fixtures; both front ends/collar must stay secured, collision mask rebuilt from retained real pins, '
        'rest/source geometry and wind/mass unchanged. Eight geometric fixtures pass, per-phase component '
        'reuse independently checked. Complete corrected native/frozen/appearance/author verdict remains '
        'pending. Alert untouched/unreviewed; no sprites/runtime/install/game/desktop. '
        'art/hospitaller/run_cloth_r26/INCIDENT.md.')
    old=item['evidence']
    new=old.replace(previous[0],addition)
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow=next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow=('| Run/sprint | R26 IN PROGRESS: protected R23 motion/head/gear/R16 colours. J native cape all481 '
        'actual carrier gates PASS; mantle K display/native fixed Helmet conflicts rejected. L selective '
        'supports clear cape, bounded collar/bone screens rejected. O localized sewing feasibility pending '
        'before native bake; originals/rest geometry/wind/mass unchanged. Exact ON/OFF uncoupled diagnostic '
        'and RED full-surface checker preserved; eight fixtures pass. run_cloth_r26/INCIDENT.md | '
        'Complete corrected two-garment native/frozen contacts, multi-angle ON/OFF appearance and author '
        'verdict; periodic seam, alternate combinations and runtime joins |')
    witnesses=['accuracy_j/bootstrap.json','accuracy_j/cloak_0_carrier.json','feedback_k/mantle_0_carrier.json',
        'feedback_k/mantle_stages.json','support_k/saved_scope.json','support_l/retained_goals.json',
        'uncoupled_j/frozen_readback.json','uncoupled_j/final_surfaces_red.json',
        'reviewer/mantle_hard_clock_k_v1/receipt.json','reviewer/helmet_anatomical_bind_v1/receipt.json',
        'reviewer/frozen_audit_performance_v1/receipt.json','collar_m_screen/screen.json',
        'collar_n_screen/screen.json','collar_bone_screen.json','fixtures_l/tests.json']
    receipt=dict(issue='X-ORDERS-03',status='INVESTIGATION CHECKPOINT; complete correction not achieved',
        witnesses={name:sha(args.root/name) for name in witnesses},active_trial='sewing_o input feasibility',
        independent_reviewer='run_cloth_review',no_game=True,no_install=True)
    (args.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    log=('2026-10-13 Sol PROGRESS Hospitaller R26 run cloth: J native cape all481 actual carrier checks pass. '
        'K mantle native bake complete but display extrusion and true pinned Helmet contacts rejected; '
        'independent exact161/401 proof shows visible-run fixed collar conflict. L selective soft support '
        'cape-input gate passes; bounded translation/Head/Neck screens not promotable. O localized sewing '
        'feasibility in progress, substantial collar/both front fastening coverage required and real-hard '
        'collision mask rebuilt. Protected R23/R16/source assets retained; complete corrected media/author '
        'acceptance still pending. Eight fixtures PASS, exact uncoupled playback and full-surface RED '
        'preserved. Claim active; no sprites/runtime/install/game/desktop.')
    spec=dict(whole=[file.relative_to(repo).as_posix() for file in here.iterdir() if file.suffix in ('.py','.md')],
        rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(new,ensure_ascii=False)]]),
              dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[oldrow,newrow]]),
              dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('record(hospitaller): validate native cape and isolate infeasible collar sewing\n\n'
        'Preserve failed native/display evidence; complete run correction remains open.\n\nAgent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
