"""Update only owned action and shared-ledger rows with a private Git index."""
import json, subprocess, importlib.util, sys
from pathlib import Path
R=Path(__file__).absolute().parents[4];H=Path(__file__).parent;O=R/'art/varangian/review/sword_disease_r5'
complete='complete' in sys.argv;rows=[]
head=lambda p:subprocess.check_output(['git','show','HEAD:'+p],cwd=R).decode('utf-8')
def replace(path,old,new):
    assert head(path).count(old)==1 and (R/path).read_text(encoding='utf-8').count(old)==1,(path,'Owned anchor changed')
    if old!=new:rows.append({'path':path,'text':'','replace':[[old,new]]})
p='art/varangian/APPROVALS.md';old=next(x for x in head(p).splitlines() if x.startswith('| Sword-and-shield disease death R4 '))
new=old.replace('PROPOSED 2026-10-08; author verdict pending','REVISION REQUESTED 2026-10-08: "Pretty good, a little wonky"; try force before death').replace('Author review; sprite export/install/live acceptance remain separate','Preserved R4 proposal; R5 force-pulse trial')
replace(p,old,new);digest='pending'
if complete:
    digest=json.loads((H/'manifest.json').read_text(encoding='utf-8'))['candidate_sha256']
    rows.append({'path':p,'after':'| Sword-and-shield disease death R4 ','text':f'| Sword-and-shield disease death R5 (brief forward force pulse, passive shield, no blood) | PROPOSED 2026-10-08; author verdict pending | blend SHA-256 `{digest}` | review_tools/sword_disease_r5; complete game/quarter/side native previews | Author review; sprite export/install/live acceptance remain separate |'})
p='art/varangian/CHECKLIST_SWORD_SHIELD.md';old=next(x for x in head(p).splitlines() if x.startswith('| 6 |'))
replace(p,old,'| 6 | Death A (disease) | B3 backward fall | R5: brief native forward force pulse, guided settling, passive shield and fresh cloth ([round](review_tools/sword_disease_r5/README.md)); R4 revision requested | '+('PROPOSED 2026-10-08; author verdict pending' if complete else 'IN PROGRESS 2026-10-08')+' | Author review of complete fall and hold | [ ] |')
data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));par=next(d for d in data['deliverables'] if d['id']=='U-VAR');item=next(i for i in par['items'] if i['id']=='U-VAR-01')
current='Danish motion/death parts and static feet approved; sword overhead, horizontal and celebration R2 approved; disease R3 rejected, R4 revision requested, R5 '+('force-pulse preview proposed, author verdict pending' if complete else 'force-pulse trial in progress')+'; voice/install baselines retained.'
evidence='Overhead R4, horizontal R7 and celebration R2 remain 3D-approved. Disease R1/R2/R3 REJECTED and frozen; R4 preserved, revision requested: "Pretty good, a little wonky" and "maybe apply a force to the body before death". R5 '+(f'PROPOSED 2026-10-08, scene {digest}; complete three-view native preview self-reviewed, force-pulse/setup/asset and sampled equipment/floor gates. ' if complete else 'in progress: brief actual native horizontal acceleration pulse; no shield feedback. ')+'See art/varangian/review_tools/sword_disease_r5/README.md. Author acceptance, other sword actions and complete export/install/live review remain pending; no installation claimed.'
for obj,key,value in ((par,'current_parts',current),(item,'evidence',evidence)):
    fragment=lambda v:json.dumps(key)+': '+json.dumps(v,ensure_ascii=False)
    replace('PROJECT_WORK_ITEMS.json',fragment(obj[key]),fragment(value));obj[key]=value
spec=importlib.util.spec_from_file_location('board',R/'tools/project_work_items.py');board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
rendered=board.render(data).decode('utf-8').splitlines();p='ISSUES.md';work=(R/p).read_bytes()
for prefix in ('| U-VAR |','| U-VAR-01 -'):
    old=next(x for x in head(p).splitlines() if x.startswith(prefix));new=next(x for x in rendered if x.startswith(prefix));present=[x for x in work.splitlines() if x.startswith(prefix.encode())];assert len(present)==1
    work=work.replace(present[0],old.encode());rows.append({'path':p,'text':'','replace':[[old,new]]})
(R/p).write_bytes(work)
if complete:rows.append({'path':'WORK_LOG.md','after':None,'text':f'2026-10-08 Sol (ChatGPT Codex), Varangian sword death R5 PROPOSED: {digest}; actual native forward force pulse2..6, force-driven beginning0..18 followed by guided settling18..48, passive shield, fresh cloth, complete three-view self-review. R4 revision request and raw trial evidence preserved. Author verdict pending; no game/desktop/sprite/runtime/install changes. See art/varangian/review_tools/sword_disease_r5/README.md.'})
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ('.py','.md','.json')] if complete else [(H/n).relative_to(R).as_posix() for n in ('README.md','case.json','baseline_r4.json','INCIDENT.md','record.py')]
(O/'commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2),encoding='utf-8');(O/'commit_message.txt').write_text(('art(varangian): propose force-pulse sword death R5' if complete else 'art(varangian): record R4 revision and force-pulse R5 trial')+'\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('OWNED_R5_ROWS_PREPARED',complete,digest)
