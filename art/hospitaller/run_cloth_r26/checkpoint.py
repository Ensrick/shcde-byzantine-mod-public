"""Prepare exact owned ledger rows and private-index source checkpoint."""
import argparse
import json
from pathlib import Path


def nodes(value):
    if isinstance(value,dict):
        yield value
        for child in value.values():
            yield from nodes(child)
    elif isinstance(value,list):
        for child in value:
            yield from nodes(child)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    here=Path(__file__).resolve().parent
    repo=here.parents[2]
    board=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    matches=[n for n in nodes(board) if n.get('id')=='X-ORDERS-03']
    assert len(matches)==1 and matches[0]['status']=='open'
    old=matches[0]['evidence']
    addition=(' R26 PHYSICAL RUN IN PROGRESS2026-10-13: independent actual-cloth review isolates228 soft vertices '
              'in old328 collision exclusion, invalid old sewn lines and a deformed-quad diagonal changing into the arm. '
              'Exact source copies pass961 fractional input samples; actual geometry, not convex shield proxies. '
              'Stable native triangles and .006 visible shell/.009 combined mantle clearance; original R23 body/head/gear '
              'and R16 colour protected. Local initial fitting and old seam repairs fail and are preserved. '
              'New shoulder seam preserves all40 original material edges, actual body/gear/mantle segment crossings0. '
              'Original self-clean fabric rest metrics retained; separated initial garment and gradual unseen native '
              'dressing targets end161 before capture241..481. Both initial geometry/contact gates pass; complete '
              'native bake, final surfaces/multi-angle pixels/author review pending. No corrected clip or installation '
              'claimed. Alert unchanged/unreviewed; no sprites/runtime/game/desktop. art/hospitaller/run_cloth_r26/INCIDENT.md.')
    assert addition.strip() not in old
    checklist=repo/'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    rows=[s for s in checklist.read_text().splitlines() if s.startswith('| Run/sprint |')]
    assert len(rows)==1
    newrow=('| Run/sprint | R26 IN PROGRESS: original R23 motion/head/gear/R16 colours protected; independent mask, '
            'seam and retessellation defects reproduced. Stable native triangles/thickness; new rest-metric shoulder '
            'attachment and separated native dressing start pass initial gates. Full native run bake pending; '
            'R25 failures preserved; run_cloth_r26/INCIDENT.md | Final native/frozen surfaces, complete multi-angle '
            'appearance and author verdict; periodic seam, alternate combinations and runtime joins |')
    log=('2026-10-13 Sol PROGRESS Hospitaller R26 run cloth: private investigation checkpoint; actual source17 '
         'copies match961 fractional phases. Independent review reproduces stale collision mask228 soft vertices, '
         'invalid fixed seam and changing cloth quad diagonal. Failed original/relocated/local fits preserved. '
         'Stable triangles, matched visible thickness and a rest-length shoulder seam plus separated gradual native '
         'dressing start pass static gates. Full native481-frame both-garment bake running; final contact/pixel '
         'proof still pending. Original R23 gait/head/gear/R16 colours and alert unchanged; claim remains active. '
         'No sprites/runtime/install/game/desktop changes.')
    spec=dict(whole=[f.relative_to(repo).as_posix() for f in here.iterdir() if f.suffix in ('.py','.md')],
              rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False),json.dumps(old+addition,ensure_ascii=False)]]),
                    dict(path=checklist.relative_to(repo).as_posix(),text='',replace=[[rows[0],newrow]]),
                    dict(path='WORK_LOG.md',text=log)])
    (args.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (args.out/'message.txt').write_text('record(hospitaller): checkpoint sewn run cloth candidate\n\n'
       'Native dressing and complete render review pending; protect original movement and colours.\n\n'
       'Agent: Sol (ChatGPT Codex)\n')


if __name__=='__main__':
    main()
