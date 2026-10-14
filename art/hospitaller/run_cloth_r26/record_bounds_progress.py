"""Record a conservative checker speedup without claiming a physics result."""
import argparse
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    here=Path(__file__).resolve().parent
    repo=here.parents[2]
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    item=next(item for parent in board['deliverables'] if parent['id']=='X-ORDERS'
              for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open'
    tests=json.loads((args.root/'bounds_regression_final/tests.json').read_text())
    assert tests['status']=='PASS' and tests['tests']==18 and tests['synthetic_nine_phase_grid_equivalent']
    process=json.loads((args.root/'dense_t3_m0_bounds_process.json').read_text(encoding='utf-8-sig'))
    assert process['state']=='RUNNING' and process['pass_name']=='mantle_0'
    extra=(' Conservative-bounds update2026-10-14: slow initial M0 input-only process explicitly '
        'root-interrupted, last printed360 clear; no native bank or PASS. Preserved log/helpers/'
        'exit/interruption reason. Actual archived profile identifies repeated globally separated '
        'fixtures. Independent reviewer approves strict finite actual-point AABB rejection: ALL '
        'hard corners only in hard-only audit; ALL garment/target points in carrier. Current '
        'geometry still evaluated every pose; self/degen/equality and other contact checks '
        'unchanged.18 bounds/native-input equivalence cases,7 native clock,4 goal containment '
        'and18 geometry cases PASS; synthetic coverage explicitly limited. Full1921-phase M0 '
        'restarted in dense_t3_m0_bounds with unchanged source/Q physics and same C0. Native '
        'result and all final appearance/author gates still OPEN; no game/install/alert change.')
    old=item['evidence']
    assert extra not in old
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow=next(line for line in checklist.read_text().splitlines() if line.startswith('| Run/sprint |'))
    newrow=oldrow.replace('M0 against dense C0 running','Full M0 restarted against dense C0; conservative bounds checked without reducing poses/targets')
    assert newrow!=oldrow
    owned=('geometry.py','feedback.py','sewn_contact_trial.py','profile_sewn_arrays.py','test_bounds.py',
           'record_bounds_progress.py','INCIDENT.md')
    log=('2026-10-14 Sol CHECKPOINT Hospitaller conservative bounds: root-interrupted only verified '
        'input-only M0 child39340, no native bank; printed360 clear retained with exact process/log/'
        'helper evidence. Archived profile finds most work on globally separated gear. Independent '
        'source review approves strict actual finite AABB rejection with all original non-separated '
        'checks, thresholds and full1921/17 coverage.18 bounds/7 native clock/4 goal/18 geometry '
        'cases PASS, synthetic scope explicit. Full M0 restarted18:05:31UTC against valid C0, same '
        'T3/Q inputs/physics; native and appearance pending. R23/R16/alerts/game untouched.')
    spec=dict(whole=[(here/name).relative_to(repo).as_posix() for name in owned],
        rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(old+extra,ensure_ascii=False)]]),
              dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[oldrow,newrow]]),
              dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('art(hospitaller): avoid provably separated contact queries\n\n'
        'Retain full current geometry/time coverage and all remaining native checks.\n'
        'Independent conservative-bounds review and scoped synthetic regressions pass.\n'
        'Preserve input-only interruption; no corrected mantle or appearance claimed.\n\nAgent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
