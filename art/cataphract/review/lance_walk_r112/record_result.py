"""Commit only owned native-review files and exact delivery/approval/log rows."""
from pathlib import Path
import json,subprocess,shutil,hashlib,os
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work/delivery_record';W.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'scene_receipt.json');check=read(H/'saved_checks_A.json')
assert sha(R/rec['scene'])==rec['scene_sha256']==check['candidate_sha256']
assert read(H/'self_review.json')['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
assert read(H/'backup_manifest.json')['all_entries_read_back']
note=(' 2026-10-13 R112 upright-carry lance walking PROPOSED native author review: art/cataphract/review/lance_walk_r112/README.md, scene_receipt.json, saved_checks_A.json and self_review.json. '+
 'Exact approved R92 complete128frame/40fps/four-stride gait, approved R93 palm-relative proportional lance mount; source-matched R111 original wrist/cuffs and exact R108 brighter textured helmet slots propagated. '+
 'Original fists/UVs/deform weights/joint poses, horse/seat, shield, barding, cape/plume retained.257 saved half phases: exact original whole rider/horse pose and secondary geometry, maximum cuff/wrist6.41mm, zero checked cuff/fist or lance/equipment surface crossings. '+
 'Complete native quarter/right/rear/wrist and30degree game-camera playback decoded and visually self-reviewed, plus front/side/quarter/unobstructed arm proofs. Verified private native/evidence backup. '+
 'Author verdict pending; lance canter/rest, other loadouts, single-gait secondary cadence, action-transition/runtime routing and sprite/game acceptance remain OPEN. No install or whole-unit approval.')
data=read(R/'PROJECT_WORK_ITEMS.json');cat=next(x for x in data['deliverables'] if x['id']=='U-CAT');replacements=[]
for obj,key in [(cat,'current_parts'),*[(x,'evidence') for x in cat['items'] if x['id'] in ['U-CAT-02','U-CAT-05']]]:
 old=obj[key];assert note not in old
 obj[key]=(note.strip()+' '+old) if obj.get('id')=='U-CAT-02' else old+note
 replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
snapshot=W/'board_snapshot';(snapshot/'tools').mkdir(parents=True,exist_ok=True)
shutil.copyfile(R/'tools/project_work_items.py',snapshot/'tools/project_work_items.py')
(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');shutil.copyfile(R/'ISSUES.md',snapshot/'ISSUES.md')
for parent in data['deliverables']:
 for ref in parent['sources']:
  src=R/ref;dst=snapshot/ref;dst.parent.mkdir(parents=True,exist_ok=True)
  if src.is_dir():dst.mkdir(parents=True,exist_ok=True)
  else:shutil.copyfile(src,dst)
checks=[]
for args in [['--render'],[]]:
 p=subprocess.run(['py','-3',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True,encoding='utf8');assert p.returncode==0,p.stdout+p.stderr;checks.append(p.stdout.strip())
old=(R/'ISSUES.md').read_text(encoding='utf8');new=(snapshot/'ISSUES.md').read_text(encoding='utf8');issues=[]
for prefix in ['| U-CAT |','| U-CAT-02 -','| U-CAT-05 -']:
 before=next(x for x in old.splitlines() if x.startswith(prefix));rendered=next(x for x in new.splitlines() if x.startswith(prefix));assert note in rendered and note not in before
 cells=before.split('|');index=5 if prefix=='| U-CAT |' else 3
 if prefix=='| U-CAT-02 -':
  # The shared Markdown row still has an older HEAD/index status/evidence.
  # Insert only our note at a unique common evidence prefix in every version;
  # do not publish the working copy's staged status or another owner's notes.
  versions=[old]+[subprocess.check_output(['git','show',v+':ISSUES.md'],cwd=R).decode('utf8') for v in ['HEAD','']]
  rows=[next(x for x in text.splitlines() if x.startswith(prefix)) for text in versions]
  anchor=os.path.commonprefix([x.split('|')[index].lstrip() for x in rows]).rstrip()
  assert len(anchor)>80 and all(text.count(anchor)==1 for text in versions)
  issues.append([anchor,note.strip()+' '+anchor])
 else:
  cells[index]=cells[index].rstrip()+note+' ';issues.append([before,'|'.join(cells)])
(H/'delivery_board_checks.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,'shared_row_scope':['U-CAT','U-CAT-02','U-CAT-05'],'all_statuses_and_foreign_rows_preserved':True},indent=2)+'\n',encoding='utf8')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()]
whole+=['art/cataphract/review/wrist_connection_r111/INCIDENT.md','art/cataphract/review/sprite_pilot_r96/NEXT_ACTIONS.md']
claim=next(x for x in (R/'WORK_LOG.md').read_text(encoding='utf8').splitlines() if x.startswith('2026-10-13 Codex CLAIM Cataphract R112'))
result='2026-10-13 Codex Cataphract R112 RESULT / claim released:'+note
row='| R112 upright-carry lance walking | PROPOSED native author review2026-10-13 | art/cataphract/review/lance_walk_r112/README.md; self_review.json; backup_manifest.json | Complete approved gait plus exact rigid lance grip, source-matched approved wrist and brighter helmet;257 half-phase checks and complete native multi-angle playback self-reviewed | Shown scale/steel/lance/small-round/Black only; author verdict/canter/rest/variants/export/runtime/game remain separate |'
spec={'whole':whole,'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},{'path':'ISSUES.md','after':None,'text':'','replace':issues},{'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':result},{'path':'art/cataphract/APPROVALS.md','after':None,'text':row}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(W/'message.txt').write_text('art(cataphract): prepare complete lance walking native review\n\nUse the approved full R92 rider/horse gait and R93 calibrated lance mount.\nVerify original source compatibility before propagating the approved wrist/cuffs\nand brighter helmet. Preserve all source action, fist and cloth/armor motion.\nReopen and check257 integer/half phases; inspect complete native playback and\nclose front/side/quarter hand-to-shoulder views. Verify private native backup.\nRecord proposal and remaining coverage in exact owned delivery rows.\nNo sprites, runtime changes, game installation or author acceptance inferred.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8')
(W/'last_stdout.txt').write_text(p.stdout,encoding='utf8');(W/'last_stderr.txt').write_text(p.stderr,encoding='utf8')
assert p.returncode==0,p.stdout+p.stderr
(W/'commit_output.txt').write_text(p.stdout,encoding='utf8');print(p.stdout)
