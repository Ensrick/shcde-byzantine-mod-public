"""Record only owned Cataphract shoulder evidence and ledger rows with a private index."""
from pathlib import Path
import json,subprocess,shutil,os
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/record';W.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'))
check=read(H/'checks.json');review=read(H/'self_review.json');assert check['status'].startswith('PASS') and review['status']=='SELF-REVIEWED; author verdict pending'
note=(' 2026-10-14 R115 shoulder-follow: author flagged static/deforming upper trim in D preview. Actual upper collar hip-only fallback reproduced, max42.58 edge stretch. '
      'F037d94bc repairs complete27-vertex skin islands, retains source entry/UV/materials/actions/rigs/fists/cuffs/cloth. Fresh201-half-frame saved checks and complete three-view self-review; '
      'art/cataphract/production/r115/shoulder_follow/INCIDENT.md and self_review.json. Prior E rejected, preserved. Author F review pending; first one-appearance/two-weapon test build still pending, game unchanged.')
data=read(R/'PROJECT_WORK_ITEMS.json');p=next(x for x in data['deliverables'] if x['id']=='U-CAT');versions=[data]+[json.loads(subprocess.check_output(['git','show',v+':PROJECT_WORK_ITEMS.json'],cwd=R).decode('utf8')) for v in ['HEAD','']];replacements=[]
targets=[(p,'current_parts')]+[(i,'evidence') for i in p['items'] if i['id'] in ['U-CAT-02','U-CAT-05']]
for obj,key in targets:
 old=obj[key];assert note not in old
 for d in versions:
  par=next(x for x in d['deliverables'] if x['id']=='U-CAT');ref=par if obj is p else next(x for x in par['items'] if x['id']==obj['id']);assert ref[key]==old,('Inspect concurrent owned row',obj['id'])
 obj[key]=old+note;replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
snapshot=W/'snapshot';(snapshot/'tools').mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'tools/project_work_items.py',snapshot/'tools/project_work_items.py');(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');shutil.copyfile(R/'ISSUES.md',snapshot/'ISSUES.md')
for parent in data['deliverables']:
 for ref in parent['sources']:
  src=R/ref;dst=snapshot/ref;dst.parent.mkdir(parents=True,exist_ok=True)
  if src.is_dir():dst.mkdir(parents=True,exist_ok=True)
  else:shutil.copyfile(src,dst)
validation=[]
for args in [['--render'],[]]:
 run=subprocess.run(['py','-3','-X','utf8',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True,encoding='utf8');assert run.returncode==0,run.stdout+run.stderr;validation.append(run.stdout.strip())
old=(R/'ISSUES.md').read_text(encoding='utf8');new=(snapshot/'ISSUES.md').read_text(encoding='utf8');issue_replacements=[]
texts=[old]+[subprocess.check_output(['git','show',v+':ISSUES.md'],cwd=R).decode('utf8') for v in ['HEAD','']]
for prefix in ['| U-CAT |','| U-CAT-02 -','| U-CAT-05 -']:
 rows=[next(x for x in t.splitlines() if x.startswith(prefix)) for t in texts];rendered=next(x for x in new.splitlines() if x.startswith(prefix));assert note in rendered
 if len(set(rows))==1:issue_replacements.append([rows[0],rendered])
 else:
  anchor=os.path.commonprefix(rows).rstrip()
  if len(anchor)>60 and all(t.count(anchor)==1 for t in texts):issue_replacements.append([anchor,anchor+note+' '])
  else:
   # An unrelated staged/open status change belongs to its current owner. Edit
   # only the exact common evidence suffix, retaining each version's status.
   suffix=os.path.commonprefix([x[::-1] for x in rows])[::-1];assert len(suffix)>100 and all(t.count(suffix)==1 for t in texts)
   cells=suffix.split('|');assert len(cells)>=3 and not cells[-1].strip();cells[-3]=cells[-3].rstrip()+note+' ';issue_replacements.append([suffix,'|'.join(cells)])
(H/'board_validation.json').write_text(json.dumps({'official_isolated_render_and_validation':validation,'only_owned_rows_changed':True,'foreign_index_worktree_preserved':True},indent=2)+'\n',encoding='utf8')
spec={'whole':[x.relative_to(R).as_posix() for x in H.iterdir() if x.is_file()]+['art/cataphract/production/r115/CURRENT_STAGE.json'],
 'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},{'path':'ISSUES.md','after':None,'text':'','replace':issue_replacements},{'path':'WORK_LOG.md','after':None,'text':'2026-10-14 Codex Cataphract shoulder source correction:'+note}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(W/'message.txt').write_text('art(cataphract): correct hip-bound shoulder trim on forward thrust\n\nPreserve exact original hands, motion and native physics. Retain rejected trials.\nAuthor 3D verdict and first in-game build remain pending.\n',encoding='utf8')
run=subprocess.run(['py','-3','-X','utf8',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8');(W/'stdout.txt').write_text(run.stdout,encoding='utf8');(W/'stderr.txt').write_text(run.stderr,encoding='utf8');assert run.returncode==0,run.stdout+run.stderr;print(run.stdout.strip())
