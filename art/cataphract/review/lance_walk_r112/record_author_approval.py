"""Record the shown walking verdict, preserving existing shared tracker versions."""
from pathlib import Path
import json,hashlib,subprocess,shutil,os
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work/author_record';W.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'scene_receipt.json');media=read(H/'media_receipt.json');assert sha(R/rec['scene'])==rec['scene_sha256']
shown=['lance_walk.mp4','lance_arm_phase_000.jpg']
for name in shown:assert (H/name).exists()
approval={'date':'2026-10-13','author_quote':"Great, I don't think we have enough spear attack animations do swe?",'status':'3D-APPROVED shown R112 lance walking',
 'candidate_commit':'f68a952fa3','scene':rec['scene'],'scene_sha256':rec['scene_sha256'],
 'shown_media':[{'path':(H/name).relative_to(R).as_posix(),'sha256':sha(H/name)} for name in shown],
 'scope':'Shown complete steel/full-scale/lance/small-round/Black walking clip and close arm/hand views. Original source motion, approved cuff/wrist fitting and brighter helmet retained.',
 'remaining':'Lance canter/rest, high/upward attack, current-fit attack propagation, two-strike native combat routing, variant/export and author game acceptance remain separate. The attack question is not approval of a new attack or runtime change.'}
assert not (H/'author_approval.json').exists();(H/'author_approval.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with (H/'README.md').open('a',encoding='utf8') as f:f.write('\nAuthor verdict2026-10-13: **3D-APPROVED shown lance walking**, “Great”. Exact quote, candidate and shown media are pinned in `author_approval.json`. This approval does not complete canter/rest, attack coverage/native routing, other loadouts or sprite/game acceptance.\n')
case=read(H/'case.json');case['stage']='3D-APPROVED shown lance walking';case['author_approval']='author_approval.json';case['next']=case['next'][1:];case['next'].insert(1,'High/upward lance attack remains absent; two existing distinct attacks are forward/medium and downward.')
(H/'case.json').write_text(json.dumps(case,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
note=(' 2026-10-13 R112 shown lance walking 3D-APPROVED by author Great; art/cataphract/review/lance_walk_r112/author_approval.json pins native653cdc44556a and shown full walk/arm views. '+
 'Two distinct approved spear attacks exist: R93 forward/medium and R94 downward. High/upward attack remains absent; later forward-height fitting is not a third attack. Native two-strike routing, current cuff/helmet propagation to attacks, lance canter/rest, other loadouts, sprites/install/game acceptance remain OPEN. No new attack or runtime change authorized by this question.')
data=read(R/'PROJECT_WORK_ITEMS.json');cat=next(x for x in data['deliverables'] if x['id']=='U-CAT');replaces=[]
for obj,key in [(cat,'current_parts'),*[(x,'evidence') for x in cat['items'] if x['id'] in ['U-CAT-02','U-CAT-05']]]:
 old=obj[key];obj[key]=(note.strip()+' '+old) if obj.get('id')=='U-CAT-02' else old+note;replaces.append([json.dumps(old,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
snapshot=W/'board_snapshot';(snapshot/'tools').mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'tools/project_work_items.py',snapshot/'tools/project_work_items.py')
(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');shutil.copyfile(R/'ISSUES.md',snapshot/'ISSUES.md')
for parent in data['deliverables']:
 for ref in parent['sources']:
  src=R/ref;dst=snapshot/ref;dst.parent.mkdir(parents=True,exist_ok=True)
  if src.is_dir():dst.mkdir(parents=True,exist_ok=True)
  else:shutil.copyfile(src,dst)
checks=[]
for args in [['--render'],[]]:
 p=subprocess.run(['py','-3',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True,encoding='utf8');assert p.returncode==0,p.stdout+p.stderr;checks.append(p.stdout.strip())
(H/'author_board_validation.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,'all_statuses_and_foreign_rows_preserved':True},indent=2)+'\n',encoding='utf8')
old=(R/'ISSUES.md').read_text(encoding='utf8');new=(snapshot/'ISSUES.md').read_text(encoding='utf8');issues=[]
for prefix in ['| U-CAT |','| U-CAT-02 -','| U-CAT-05 -']:
 before=next(x for x in old.splitlines() if x.startswith(prefix));assert note in next(x for x in new.splitlines() if x.startswith(prefix));cells=before.split('|');index=5 if prefix=='| U-CAT |' else 3
 if prefix=='| U-CAT-02 -':
  versions=[old]+[subprocess.check_output(['git','show',v+':ISSUES.md'],cwd=R).decode('utf8') for v in ['HEAD','']]
  anchor=os.path.commonprefix([next(x for x in text.splitlines() if x.startswith(prefix)).split('|')[index].lstrip() for text in versions]).rstrip()
  assert len(anchor)>80 and all(text.count(anchor)==1 for text in versions);issues.append([anchor,note.strip()+' '+anchor])
 else:cells[index]=cells[index].rstrip()+note+' ';issues.append([before,'|'.join(cells)])
row='| R112 shown walking verdict | 3D-APPROVED shown2026-10-13 | art/cataphract/review/lance_walk_r112/author_approval.json | Author Great; exact full walking and close arm views | Canter/rest, high attack/current fitting/combat routing, variants/sprites/game remain separate |'
spec={'whole':['art/cataphract/review/lance_walk_r112/'+name for name in ['record_author_approval.py','author_approval.json','author_board_validation.json','README.md','case.json']],
 'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replaces},{'path':'ISSUES.md','after':None,'text':'','replace':issues},
 {'path':'art/cataphract/APPROVALS.md','after':None,'text':row},{'path':'WORK_LOG.md','after':None,'text':'2026-10-13 Codex AUTHOR VERDICT R112:'+note}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(W/'message.txt').write_text('art(cataphract): record shown lance walk approval and attack coverage\n\nPreserve the exact walking verdict separately from combat/variant/game stages.\nTwo distinct approved lance attacks exist; high/upward remains absent.\nKeep existing per-version tracker statuses and foreign notes intact.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8')
(W/'stdout.txt').write_text(p.stdout,encoding='utf8');(W/'stderr.txt').write_text(p.stderr,encoding='utf8');assert p.returncode==0,p.stdout+p.stderr;print(p.stdout)
