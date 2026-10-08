"""Prepare exact owned-row updates using the shared-ledger private-index tool."""
import json,subprocess,importlib.util,sys
from pathlib import Path
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r4'
complete='complete' in sys.argv
head=lambda p:subprocess.check_output(['git','show','HEAD:'+p],cwd=R).decode('utf-8')
rows=[]
def replace(p,old,new):
    assert head(p).count(old)==1 and (R/p).read_text(encoding='utf-8').count(old)==1,(p,'owned anchor changed')
    rows.append({'path':p,'text':'','replace':[[old,new]]})
p='art/varangian/APPROVALS.md'
old=next(l for l in head(p).splitlines() if l.startswith('| Sword-and-shield disease death R3 '))
new=old.replace('PROPOSED 2026-10-08; author verdict pending','REJECTED 2026-10-08: "The shield flung the body around"; body flailing unacceptable').replace('Author review; complete-unit export/install/live acceptance remain separate','R4: body-first collapse with passive shield and no shield solver feedback')
if old!=new:replace(p,old,new)
digest='pending'
if complete:
    m=json.loads((O/'manifest.json').read_text(encoding='utf-8'));digest=m['candidate_sha256']
    rows.append({'path':p,'after':'| Sword-and-shield disease death R3 ','text':f'| Sword-and-shield disease death R4 (body-first collapse, passive shield, no blood) | PROPOSED 2026-10-08; author verdict pending | blend SHA-256 `{digest}` | review_tools/sword_disease_r4; complete quarter/side/game previews and saved-source review | Author review; sprite export/install/live acceptance remain separate |'})
p='art/varangian/CHECKLIST_SWORD_SHIELD.md';old=next(l for l in head(p).splitlines() if l.startswith('| 6 |'))
new='| 6 | Death A (disease) | B3 backward fall | R4: body-first weighted fall with passive shield and fresh cloth ([round](review_tools/sword_disease_r4/README.md)) | '+('PROPOSED 2026-10-08; author verdict pending' if complete else 'IN PROGRESS 2026-10-08; R3 rejected for shield-driven body flailing')+' | Author review of the complete fall and hold | [ ] |'
replace(p,old,new)
data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));par=next(x for x in data['deliverables'] if x['id']=='U-VAR');item=next(x for x in par['items'] if x['id']=='U-VAR-01')
current='Danish motion/death parts and static feet approved; sword overhead, horizontal and celebration R2 approved; disease R3 rejected, R4 '+('source preview proposed, author verdict pending' if complete else 'body-first correction in progress')+'; voice/install baselines retained.'
evidence='Overhead R4, horizontal R7 and celebration R2 remain 3D-approved. Disease R1/R2/R3 REJECTED and frozen. R3 author report: shield flung the body around. R4 '+(f'PROPOSED2026-10-08, scene {digest}; complete three-view native preview self-reviewed with original rig/assets and sampled equipment/floor checks. ' if complete else 'in progress: declared segment masses, no shield feedback into body solve, passive shield follow and controlled settle. ')+'See art/varangian/review_tools/sword_disease_r4/README.md and rejected_r3_inventory.json. Self-review does not establish author acceptance; other sword actions and full export/install/live acceptance pending. No installation claimed.'
p='PROJECT_WORK_ITEMS.json'
for obj,key,new in ((par,'current_parts',current),(item,'evidence',evidence)):
    old=obj[key];fragment=lambda value:json.dumps(key)+': '+json.dumps(value,ensure_ascii=False)
    replace(p,fragment(old),fragment(new));obj[key]=new
sp=importlib.util.spec_from_file_location('board',R/'tools/project_work_items.py');board=importlib.util.module_from_spec(sp);sp.loader.exec_module(board)
rendered=board.render(data).decode('utf-8').splitlines();p='ISSUES.md';work=(R/p).read_bytes()
for prefix in ('| U-VAR |','| U-VAR-01 -'):
    old=next(l for l in head(p).splitlines() if l.startswith(prefix));new=next(l for l in rendered if l.startswith(prefix));present=[l for l in work.splitlines() if l.startswith(prefix.encode())];assert len(present)==1
    work=work.replace(present[0],old.encode());rows.append({'path':p,'text':'','replace':[[old,new]]})
(R/p).write_bytes(work)
claim=next(l for l in (R/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if l.startswith('2026-10-08 CLAIM: Sol (ChatGPT Codex), Varangian sword disease R4:'))
rows.append({'path':'WORK_LOG.md','after':None,'text':claim})
if complete:rows.append({'path':'WORK_LOG.md','after':None,'text':f'2026-10-08 Sol (ChatGPT Codex), Varangian sword disease R4 PROPOSED: {digest}; body-first collapse, passive shield without feedback, fresh cloth and complete three-view source review. R3 author rejection and original evidence preserved. Author verdict pending; no game, desktop, sprite, runtime or installation changes. See art/varangian/review_tools/sword_disease_r4/README.md.'})
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ('.py','.md','.json')] if complete else [str((H/n).relative_to(R)).replace('\\','/') for n in ('setup_round.py','record.py','README.md','case.json','rejected_r3_inventory.json')]
(O/'commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2),encoding='utf-8')
(O/'commit_message.txt').write_text(('art(varangian): propose body-first sword death R4' if complete else 'art(varangian): record rejected shield-driven death R3')+'\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('OWNED_ROWS_PREPARED',complete,digest)
