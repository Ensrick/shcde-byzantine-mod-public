"""Prepare a scoped proposal commit; no author approval or installation claim."""
import copy, importlib.util, json, subprocess
from pathlib import Path

R=Path(__file__).absolute().parents[4]
H=Path(__file__).parent
O=R/'art/varangian/review/sword_disease_r3'
review=json.loads((H/'self_review.json').read_text(encoding='utf-8'))
assert review['state']=='PROPOSED' and review['author_review']=='pending'
digest=review['candidate_sha256']
rows=[]

def head(path):
    return subprocess.check_output(['git','show','HEAD:'+path],cwd=R).decode('utf-8')

def replacement(path,old,new):
    assert head(path).count(old)==1,(path,old)
    assert (R/path).read_text(encoding='utf-8').count(old)==1,(path,'working anchor changed')
    rows.append({'path':path,'text':'','replace':[[old,new]]})

approval=(f'| Sword-and-shield disease death R3 (mass-balanced physical collapse, shield settles with arm, no blood) | '
          f'PROPOSED 2026-10-08; author verdict pending | blend SHA-256 `{digest}` | '
          'review_tools/sword_disease_r3; complete163-frame quarter/side/game MP4s, native Bullet/Cloth and saved-source gates | '
          'Author review; complete-unit export/install/live acceptance remain separate |')
rows.append({'path':'art/varangian/APPROVALS.md','after':'| Sword-and-shield disease death R2 (immediate physical collapse, no blood) |','text':approval})
path='art/varangian/CHECKLIST_SWORD_SHIELD.md'
old=next(line for line in head(path).splitlines() if line.startswith('| 6 |'))
new=('| 6 | Death A (disease) | B3 backward fall | R3: documented segment mass/COM, dynamic shield arm and passive straps, '
     'fresh native body/sword/cloth; full163-frame three-view preview ([round](review_tools/sword_disease_r3/README.md)) | '
     'PROPOSED 2026-10-08; R2 rejected, author verdict pending | Author review of complete R3 fall and hold | [ ] |')
replacement(path,old,new)

data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
parent=next(p for p in data['deliverables'] if p['id']=='U-VAR')
item=next(i for i in parent['items'] if i['id']=='U-VAR-01')
current=('Danish motion/death parts and static feet approved; sword overhead, horizontal and celebration R2 approved; '
         'disease death R3 source preview proposed, author verdict pending; voice/install baselines retained.')
evidence=('Overhead R4, horizontal R7 and celebration R2 remain 3D-approved. Disease deaths R1/R2 REJECTED and frozen. '
          f'R3 PROPOSED2026-10-08, exact scene {digest}: anthropometric segment mass/COM, coupled native Bullet body/sword '
          'and strapped shield, fresh native Cloth. Released325 rig/anchor/length/grip and163 actual equipped surface/ground samples, '
          '163 arm/body floor samples, saved cloth-scene15 equipment probes and complete original asset/decoded texture checks pass. '
          'All489 native render frames inspected across21 banks; three full163-frame30fps MP4s verified. Shield rest37.05deg versus '
          'R2 79.24deg; nominal45deg soft strap peak48.78deg with declared5deg solver allowance. Self-review only; author verdict '
          'pending. See art/varangian/review_tools/sword_disease_r3/README.md and evidence_inventory.json. '
          'Other sword actions and full export/install/live acceptance remain pending; no installation claimed.')
path='PROJECT_WORK_ITEMS.json'
for key,old,new in [('current_parts',parent['current_parts'],current),('evidence',item['evidence'],evidence)]:
    def fragment(value):return json.dumps(key)+': '+json.dumps(value,ensure_ascii=False)
    replacement(path,fragment(old),fragment(new))
parent['current_parts']=current
item['evidence']=evidence

# Reconcile only this session's two rendered board rows to their common HEAD
# anchors; unrelated dirty/staged board content is preserved by rowcommit.
module_spec=importlib.util.spec_from_file_location('board',R/'tools/project_work_items.py')
board=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(board)
rendered=board.render(data).decode('utf-8').splitlines()
path='ISSUES.md';old_lines=head(path).splitlines()
work=(R/path).read_bytes();nl=b'\r\n' if b'\r\n' in work else b'\n'
for prefix in ('| U-VAR |','| U-VAR-01 -'):
    old=next(line for line in old_lines if line.startswith(prefix))
    new=next(line for line in rendered if line.startswith(prefix))
    present=[line for line in work.splitlines() if line.startswith(prefix.encode('utf-8'))]
    assert len(present)==1
    work=work.replace(present[0],old.encode('utf-8'))
    rows.append({'path':path,'text':'','replace':[[old,new]]})
(R/path).write_bytes(work)

claim=next(line for line in (R/'WORK_LOG.md').read_text(encoding='utf-8').splitlines()
           if line.startswith('2026-10-08 CLAIM: Sol (ChatGPT Codex), Varangian sword disease R3:'))
rows.append({'path':'WORK_LOG.md','after':None,'text':claim})
rows.append({'path':'WORK_LOG.md','after':None,'text':
             f'2026-10-08 Sol (ChatGPT Codex), Varangian sword disease R3 PROPOSED: scene {digest}; '
             'full native163 frames/30fps/three views and all21 banks self-reviewed, physics/cloth/asset/equipment gates pass. '
             '80kg anthropometric body plus estimated20.8kg gear; shield rest37.05deg (R2 79.24), '
             'nominal45deg soft strap measured48.78deg with declared5deg native allowance. '
             'Failed A-G evidence retained; original R2 and unrelated approvals preserved. '
             'Author verdict pending; no game, desktop, sprites, runtime or installation changes. '
             'See art/varangian/review_tools/sword_disease_r3/README.md.'})
whole=[p.relative_to(R).as_posix() for p in sorted(H.iterdir()) if p.is_file() and p.suffix in ('.py','.md','.json')]
(O/'proposal_commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=2),encoding='utf-8')
(O/'proposal_commit_message.txt').write_text('art(varangian): propose balanced sword death with settling shield\n',encoding='utf-8')
print('PROPOSAL_COMMIT_PREPARED',digest,len(whole),len(rows))
