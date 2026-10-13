"""Precise owned art evidence only, committed through the private-index row tool."""
from pathlib import Path
import json,subprocess,shutil,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work/delivery_record'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert read(H/'self_review.json')['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
assert read(H/'backup_manifest.json')['all_entries_read_back']
for prefix in ['', 'rare_']:
    rec=read(H/(prefix+'scene_receipt.json'));check=read(H/(prefix+'saved_checks.json'))
    assert sha(R/rec['scene'])==rec['scene_sha256']==check['candidate_sha256']
    assert check['maximum_fist_crossings']==0 and check['maximum_rim_wrist_distance_m']<.010
W.mkdir(parents=True,exist_ok=True);rel=H.relative_to(R).as_posix()
note=(' 2026-10-13 CAT-WRIST-R111: author rejects R110 right hand/sleeve connection; exact failed natives/media/backup retained. '+
      'Source-matched Mameluke R101 fitting restores80 original right wrist visibility entries and fits134 inner/190 outer cuff coordinates; complete cuff sources and1409 actual right hand/wrist bind vertices verified. '+
      'Unrelated Mameluke left twist remains excluded; bilateral refusal preserved. Original fist/UV/deform weights, joint poses, stronger rest motion, horse/seat, grips, shaders and secondary caches retained. '+
      'Both saved rest actions checked at289 half phases: widest fitted rim distance6.41mm versus failed frame0 source45.61mm; zero checked fist crossings. '+
      'Complete gentle rest three-view playback, matched wrist loop and native front/right/quarter/unobstructed proof self-reviewed; verified private native/evidence backup. '+
      rel+'/INCIDENT.md, README.md and self_review.json. PROPOSED author review; wrist incident OPEN. Other actions/outfits/sprites/game remain separate; no install or acceptance inferred.')
data=read(R/'PROJECT_WORK_ITEMS.json');cat=next(x for x in data['deliverables'] if x['id']=='U-CAT');replacements=[]
for obj,key in [(cat,'current_parts'),*[(x,'evidence') for x in cat['items'] if x['id'] in ['U-CAT-01','U-CAT-05']]]:
    old=obj[key];assert note not in old;obj[key]+=note
    replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
snapshot=W/'board_snapshot';(snapshot/'tools').mkdir(parents=True,exist_ok=True)
shutil.copyfile(R/'tools/project_work_items.py',snapshot/'tools/project_work_items.py')
(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
shutil.copyfile(R/'ISSUES.md',snapshot/'ISSUES.md')
for parent in data['deliverables']:
    for ref in parent['sources']:
        src=R/ref;assert src.exists(),src;dst=snapshot/ref;dst.parent.mkdir(parents=True,exist_ok=True)
        if src.is_dir():dst.mkdir(parents=True,exist_ok=True)
        else:shutil.copyfile(src,dst)
checks=[]
for args in [['--render'],[]]:
    p=subprocess.run(['py','-3',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True,encoding='utf8')
    assert p.returncode==0,p.stdout+p.stderr;checks.append(p.stdout.strip())
old=(R/'ISSUES.md').read_text(encoding='utf8');new=(snapshot/'ISSUES.md').read_text(encoding='utf8');issues=[]
for prefix in ['| U-CAT |','| U-CAT-01 -','| U-CAT-05 -']:
    before=next(x for x in old.splitlines() if x.startswith(prefix));rendered=next(x for x in new.splitlines() if x.startswith(prefix))
    assert note in rendered and note not in before;cells=before.split('|');index=5 if prefix=='| U-CAT |' else 3
    cells[index]=cells[index].rstrip()+note+' ';issues.append([before,'|'.join(cells)])
for ref in ['HEAD','']:
    raw=subprocess.check_output(['git','show',ref+':PROJECT_WORK_ITEMS.json'],cwd=R).decode('utf8')
    for before,after in replacements:assert raw.count(before)==1,'Owned JSON evidence row changed; prepare again.'
    raw=subprocess.check_output(['git','show',ref+':ISSUES.md'],cwd=R).decode('utf8')
    for before,after in issues:assert raw.count(before)==1,'Owned ISSUES row changed; prepare again.'
(H/'delivery_board_checks.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,
    'shared_row_scope':['U-CAT','U-CAT-01','U-CAT-05'],'all_statuses_and_foreign_rows_preserved':True},indent=2)+'\n',encoding='utf8')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix not in ['.pyc','.index']]
claim=next(x for x in (R/'WORK_LOG.md').read_text(encoding='utf8').splitlines() if x.startswith('2026-10-13 Codex CLAIM Cataphract R111'))
failed=next(x for x in (R/'art/cataphract/APPROVALS.md').read_text(encoding='utf8').splitlines() if x.startswith('| R110 wrist/sleeve author report |'))
result='2026-10-13 Codex Cataphract R111 RESULT / claim released:'+note
proposal='| R111 original wrist/cuff fit | PROPOSED author review2026-10-13 | '+rel+'/README.md; self_review.json; backup_manifest.json | Source-matched original wrist visibility and two cuff fittings; both rest natives checked289 half phases, complete gentle/wrist native playback and multi-angle proof self-reviewed | CAT-WRIST-R111 stays OPEN; author verdict, other actions/outfits, sprites/game remain separate; not installed |'
spec={'whole':whole,'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},
    {'path':'ISSUES.md','after':None,'text':'','replace':issues},
    {'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':result},
    {'path':'art/cataphract/APPROVALS.md','after':None,'text':failed},{'path':'art/cataphract/APPROVALS.md','after':None,'text':proposal}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(W/'message.txt').write_text('art(cataphract): fit original right wrist inside both sleeve layers\n\nPreserve the author-rejected R110 source and reproduce its cuff gap.\nVerify shared original cuff sources and the actual right hand native bind\nbefore transferring the approved Mameluke visibility/cuff fitting.\nKeep all original fists, joint poses, grips, stronger rest motion and appearance.\nReopen both complete native actions; inspect native matched wrist playback and\nwhole gentle rest loop. Retain failed guards/proof/import evidence.\nVerified private backup and precise owned delivery rows; author review remains\npending, no sprite export or game installation.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8')
assert p.returncode==0,p.stdout+p.stderr;(W/'commit_output.txt').write_text(p.stdout,encoding='utf8');print(p.stdout)
