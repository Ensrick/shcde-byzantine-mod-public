import json,subprocess,sys
from common import *
sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'))
from safe_rows import commit
x=json.loads((H/'REVIEW_RECEIPT.json').read_text());assert sha(x['candidate'])==x['candidate_sha256'] and not x['author_approved']
def head(path):return subprocess.check_output(['git','-C',str(R),'show','HEAD:'+path],text=True,encoding='utf-8')
def row(path,prefix):
    found=[s for s in head(path).splitlines() if s.startswith(prefix)];assert len(found)==1;return found[0]
cp='art/varangian/CHECKLIST_ONE_HAND_AXE.md';old=row(cp,'| 9 | Ladder climb |')
new=('| 9 | Ladder climb | none | [Right-hip forward axe carry R2](review_tools/axe_ladder_climb_r2/README.md): complete R1 body/fists/cloak/back-shield/climb preserved; axe and loop moved to right hip, blade forward in body plane. Three complete native game/quarter/side clips and matched carry proofs | PROPOSED complete corrected preview; author pending. R1 carry revision requested: other side, head forward.289 actual gear surface samples;65 bones/40 fingers and original appearance/actions preserved;435 native frames self-inspected | Author verdict on corrected carry/climb; shared walk/shield fitting follows. No export/install/game acceptance | [ ] |')
ap='art/varangian/APPROVALS.md';olda=row(ap,'| 2026-10-19 | Sol, axe/shield ladder climb R1 |')
newa=olda.replace('PROPOSED; author pending','CARRY REVISION REQUESTED: other side, head forward; body motion not rejected')
addition=('| 2026-10-19 | Sol, axe ladder right-hip carry R2 | PROPOSED; author pending | Axe/suspension on right hip, cutting edge forward; exact R1 body/fists/cloak/shield/climb preserved | [Preview and checks](review_tools/axe_ladder_climb_r2/README.md), [receipt](review_tools/axe_ladder_climb_r2/REVIEW_RECEIPT.json) | Prior sword9/9 and axe7/9 displayed motion approvals retained; no export/install/game acceptance |')
board='PROJECT_WORK_ITEMS.json';lines=head(board).splitlines();i=next(i for i,s in enumerate(lines) if '"id": "U-VAR-02"' in s);j=next(j for j in range(i+1,len(lines)) if lines[j].strip().startswith('"evidence":'));a=lines[j]
value=json.loads('{'+a.strip().rstrip(',')+'}')['evidence']
value+=(' October19 author requested R1 axe on the other/right hip and head forward. Corrected R2 candidate '+x['candidate_sha256']+' has forward blade plane, narrower lateral head projection, complete65-bone/40-finger/R1 cloak/shield/body preservation,289 actual gear surface samples and435 native three-angle frames self-inspected. Exact evidence art/varangian/review_tools/axe_ladder_climb_r2/README.md. R1 carry revision requested; R2 author pending. Axe7/9 and sword9/9 displayed motion approvals retained; shared gait fit/export/install/game acceptance open.')
b=a[:len(a)-len(a.lstrip())]+'"evidence": '+json.dumps(value,ensure_ascii=False)+','
claim=row('WORK_LOG.md','2026-10-19 Sol CLAIM axe ladder carry R2:')
done=('2026-10-19 Sol COMPLETE/RELEASE axe ladder carry R2 preview: '+x['candidate_sha256']+'; right hip, blade forward, head lateral projection reduced without changing mesh. All65 bones/40 digits, cloak/shield/source actions and appearance protected;289 actual contact samples clear; complete435 native three-angle frames plus carry comparisons self-inspected. Author pending; R1 carry request recorded and prior approvals retained. No game/desktop/export/install/runtime work; raw frames removed after verified clips; storage guards passed.')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()]
commit(R,{'whole':whole,'rows':[{'path':cp,'text':'','replace':[[old,new]]},{'path':ap,'text':'','replace':[[olda,newa]]},{'path':ap,'after':None,'text':addition},{'path':board,'text':'','replace':[[a,b]]},{'path':'WORK_LOG.md','text':'','replace':[[claim,claim.replace(' Sol CLAIM ',' Sol RELEASED CLAIM ',1)]]},{'path':'WORK_LOG.md','after':None,'text':done}]},'art(varangian): move climbing axe to right hip facing forward\n\nComplete corrected carry review; author pending. Preserve all body/finger/cloak motion and original gear meshes.\n\nAgent: Sol (ChatGPT Codex)\n')
