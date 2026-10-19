"""Record only this action's pending-review rows through shared rowcommit."""
import json,subprocess,sys
from common import *
sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
x=json.loads((H/'REVIEW_RECEIPT.json').read_text());assert not x['author_approved']
assert sha(x['candidate'])==x['candidate_sha256']
def head(path):return subprocess.check_output(['git','-C',str(R),'show','HEAD:'+path],text=True,encoding='utf-8')
def row(path,prefix):
    rows=[q for q in head(path).splitlines() if q.startswith(prefix)];assert len(rows)==1;return rows[0]
cp='art/varangian/CHECKLIST_ONE_HAND_AXE.md';old=row(cp,'| 9 | Ladder climb |')
new=('| 9 | Ladder climb | none | [Axe belt carry climb R1](review_tools/axe_ladder_climb_r1/README.md): approved R25 four-limb ascent/30-degree lean, back shield and fitted connected cloak; current axe rigidly suspended in a leather belt loop. Complete native game/quarter/side clips | PROPOSED complete preview; author pending. Actual half-frame gear contacts and protected-motion checks, native frame banks and carry/hand proofs self-inspected; declared source/fitting limits retained | Author verdict on complete climb and belt carry; shared walk/shield fitting follows. No export/install/game acceptance | [ ] |')
ap='art/varangian/APPROVALS.md'
addition=('| 2026-10-19 | Sol, axe/shield ladder climb R1 | PROPOSED; author pending | Approved four-limb R25 climb, axe in fitted belt loop, back shield and original fitted cloak retained | [Preview and scoped checks](review_tools/axe_ladder_climb_r1/README.md), [receipt](review_tools/axe_ladder_climb_r1/REVIEW_RECEIPT.json) | Prior sword9/9 and axe7/9 displayed motion approvals retained; no export/install/game acceptance |')
board='PROJECT_WORK_ITEMS.json';lines=head(board).splitlines();i=next(i for i,q in enumerate(lines) if '"id": "U-VAR-02"' in q)
j=next(j for j in range(i+1,len(lines)) if lines[j].strip().startswith('"evidence":'));a=lines[j]
value=json.loads('{'+a.strip().rstrip(',')+'}')['evidence']
value+=(' October19 complete axe/shield ladder climb R1 prepared for author review, candidate '+x['candidate_sha256']+'. '
        'Exact R25 four-limb climb/fitted cloak and back shield retained; axe belt carry fitted against actual equipped surfaces. '
        'Three complete native game/quarter/side clips and all native chronological banks self-inspected. '
        'See art/varangian/review_tools/axe_ladder_climb_r1/README.md and REVIEW_RECEIPT.json for measured coverage, hand audit and remaining source/fitting limits. '
        'Author pending; sword9/9 and axe7/9 displayed required motion approvals unchanged. Shared walk/shield fitting, export/install/runtime and in-game acceptance stay open.')
b=a[:len(a)-len(a.lstrip())]+'"evidence": '+json.dumps(value,ensure_ascii=False)+','
claim=row('WORK_LOG.md','2026-10-19 Sol CLAIM axe/shield ladder climb R1:')
finish=('2026-10-19 Sol COMPLETE/RELEASE axe/shield ladder climb R1 preview: candidate '+x['candidate_sha256']+'; '
        'complete native three-angle media, equipped contact and source preservation checks plus all frame-bank visual self-review recorded. '
        'Author review pending, prior approvals retained; no export/install/runtime/desktop work. '
        'Editable scenes/checks/failures outside disposable review root; raw frames removed after verified clips/banks; storage guards passed.')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()]
commit(R,{'whole':whole,'rows':[{'path':cp,'text':'','replace':[[old,new]]},
    {'path':ap,'after':None,'text':addition},{'path':board,'text':'','replace':[[a,b]]},
    {'path':'WORK_LOG.md','text':'','replace':[[claim,claim.replace(' Sol CLAIM ',' Sol RELEASED CLAIM ',1)]]},
    {'path':'WORK_LOG.md','after':None,'text':finish}]},
    'art(varangian): prepare complete axe ladder climb review\n\nThree native angles and complete equipped-motion self-review; author pending. No export/install or automatic approval.\n\nAgent: Sol (ChatGPT Codex)\n')
