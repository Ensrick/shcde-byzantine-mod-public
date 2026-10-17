"""Record only the author's scoped R37 approval and the next owned action claim."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
text=('R37 whole-arm overhead f596a2ea 3D BODY PREVIEW APPROVED2026-10-16, author: Good, move on to the next. '
    'Exact scene and shown GIF80f9d4a4/comparisoned39d660 preserved; whole_arm_overhead_r37/author_verdict_20261016.json. '
    'Approval covers shown Heater1 body/equipment swing and ready return only. Fresh garments, other combinations, joins/full bank/export/game OPEN. '
    'Next uncovered motion: opposite left-to-right descending diagonal, R38 body-first.')
board=REPO/'PROJECT_WORK_ITEMS.json'
data=json.loads(board.read_text(encoding='utf-8'))
item=next(i for p in data['deliverables'] for i in p['items'] if i['id']=='X-ORDERS-03')
assert item['status']=='open' and text not in item['evidence']
old='          "evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
assert board.read_text(encoding='utf-8').count(old)==1
new='          "evidence": '+json.dumps(item['evidence']+' '+text,ensure_ascii=False)+','
acceptance=' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
checklist='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
old_check=next(line for line in (REPO/checklist).read_text(encoding='utf-8').splitlines() if line.startswith('| Descending/overhead cut |'))
new_check=('| Descending/overhead cut | R37 f596a2ea 3D BODY PREVIEW APPROVED2026-10-16: author_verdict_20261016.json; '
    'shown Heater1 whole-arm body/equipment cut and ready return credited, exact scene/GIFs preserved. R36 rejection retained | '
    'Fresh cloak/mantle, other fits, action joins/full bank/export/game OPEN |')
claim=('2026-10-16 Sol CLAIM X-ORDERS-03 opposite diagonal R38 after scoped R37 body approval. '
    'Preserve exact f596a2ea/approved review, original grip/fingers/gear/native limits/body step and feet. '
    'Own art/hospitaller/diagonal_left_r38, D:/CodexArtProjects/hospitaller-diagonal-left-r38 and C:/CodexArtReviews/hospitaller-diagonal-left-r38. '
    'Prepare from left shoulder, descending cut to right side, supported shield and ready recovery, bounded torso/head adaptation as needed; '
    'fresh human-source inspection and full native six-view body review. No garments/runtime/install/game/desktop/Downloads.')
spec=dict(whole=['art/hospitaller/diagonal_left_r38/.gitignore','art/hospitaller/diagonal_left_r38/README.md',
    'art/hospitaller/diagonal_left_r38/record_start.py','art/hospitaller/whole_arm_overhead_r37/author_verdict_20261016.json'],
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[old,new]]),
        dict(path='ISSUES.md',text='',replace=[[acceptance,' '+text+acceptance]]),
        dict(path=checklist,text='',replace=[[old_check,new_check]]),
        dict(path='WORK_LOG.md',text='2026-10-16 Sol X-ORDERS-03 '+text),dict(path='WORK_LOG.md',text=claim),
        dict(path='DESIGN.md',text='\n### Hospitaller opposite diagonal R38 (2026-10-16)\n\nAuthor: Good, move on to the next. R37 whole-arm overhead shown body/equipment motion is approved in that scope only. Next opposite diagonal prepares at the left shoulder and cuts down toward the right, supported shield and ready recovery. Preserve grasp/gear/native bounds/feet, allow bounded torso/head coordination. Body-first native multi-angle review before fresh garments/export/game.')])
(HERE/'commit_start_spec.json').write_text(json.dumps(spec,indent=2)+'\n')
(HERE/'commit_start_message.txt').write_text('art: approve R37 body preview and claim opposite diagonal\n')
print('Scoped R37 approval and owned R38 claim prepared')
