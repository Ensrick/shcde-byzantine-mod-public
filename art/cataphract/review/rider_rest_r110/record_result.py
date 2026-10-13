"""Commit owned R110 evidence and precise shared rows with a private index."""
from pathlib import Path
import json,subprocess,shutil,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work/delivery_record'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert read(H/'self_review.json')['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
assert read(H/'backup_manifest.json')['all_entries_read_back']
for prefix in ['', 'rare_']:
    rec=read(H/(prefix+'scene_receipt.json'));checks=read(H/(prefix+'saved_checks.json'))
    assert sha(R/rec['scene'])==rec['scene_sha256']==checks['candidate_sha256']
    assert not checks['faults'] and not any(checks['outside_original_sewn_zone_maxima'].values())
W.mkdir(parents=True,exist_ok=True);rel=H.relative_to(R).as_posix()
note=(' 2026-10-13 R110 stronger rider rest prepared at author request: existing source-relative spine motion x3 in gentle rest and separate rare horse idle; original3.6s timing, horse actions, seat, all local limb/finger poses, meshes/UVs/materials and grips preserved. '+
      'Original cape/plume motion fitted through new chest/helmet frames with supported hem; not fresh cloth simulation. '+
      'Each saved action checked at289 integer/half phases and16 cape/equipment target surfaces; no contacts outside original sewn neckline. '+
      'Arm/torso diagnostic contacts identical to original; nested source contacts remain. '+
      'Complete three-view movies, matched before/after and rider closeups self-reviewed; verified private native/review backup. '+
      rel+'/README.md and self_review.json. PROPOSED author review; no sprite export/install or game acceptance. All other parts/statuses retained.')
data=read(R/'PROJECT_WORK_ITEMS.json');cat=next(x for x in data['deliverables'] if x['id']=='U-CAT')
replacements=[]
for obj,key in [(cat,'current_parts'),*[(x,'evidence') for x in cat['items'] if x['id'] in ['U-CAT-01','U-CAT-05']]]:
    before=obj[key];assert note not in before;obj[key]+=note
    replacements.append([json.dumps(before,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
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
old=(R/'ISSUES.md').read_text(encoding='utf8');new=(snapshot/'ISSUES.md').read_text(encoding='utf8');issue_replaces=[]
for prefix in ['| U-CAT |','| U-CAT-01 -','| U-CAT-05 -']:
    before=next(x for x in old.splitlines() if x.startswith(prefix))
    rendered=next(x for x in new.splitlines() if x.startswith(prefix));assert note in rendered and note not in before
    cells=before.split('|');index=5 if prefix=='| U-CAT |' else 3
    cells[index]=cells[index].rstrip()+note+' ';issue_replaces.append([before,'|'.join(cells)])
for ref in ['HEAD','']:
    raw=subprocess.check_output(['git','show',ref+':PROJECT_WORK_ITEMS.json'],cwd=R).decode('utf8')
    for before,after in replacements:assert raw.count(before)==1,'Owned JSON row changed; prepare again.'
    raw=subprocess.check_output(['git','show',ref+':ISSUES.md'],cwd=R).decode('utf8')
    for before,after in issue_replaces:assert raw.count(before)==1,'Owned ISSUES row changed; prepare again.'
(H/'delivery_board_checks.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,
    'shared_row_scope':['U-CAT','U-CAT-01','U-CAT-05'],'foreign_rows_and_all_statuses_preserved':True},indent=2)+'\n',encoding='utf8')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix not in ['.index','.pyc']]
claim=next(x for x in (R/'WORK_LOG.md').read_text(encoding='utf8').splitlines() if x.startswith('2026-10-13 Codex CLAIM Cataphract R110'))
result='2026-10-13 Codex Cataphract R110 RESULT / claim released:'+note
approval=('| Stronger rider rest R110 | PROPOSED author review2026-10-13 | '+rel+
    '/README.md; self_review.json; backup_manifest.json | Threefold source-relative torso motion in gentle and rare rest; original horse/seat/limbs/fists preserved;289 half phases per action and complete native multi-angle self-review | Author verdict, other loadouts, sprites/routing/game remain open; not installed |')
spec={'whole':whole,'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},
    {'path':'ISSUES.md','after':None,'text':'','replace':issue_replaces},
    {'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':result},
    {'path':'art/cataphract/APPROVALS.md','after':None,'text':approval}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(W/'message.txt').write_text('art(cataphract): increase coordinated rider movement in rest idles\n\nAmplify the original torso motion while retaining native horse and seat timing,\nall limb/finger poses, grips and original appearance. Carry the same correction\ninto the rare horse idle with matched-source proof. Preserve cape/plume secondary\nmotion, verify whole equipped actions and inspect complete native multi-angle\nplayback with matched before/after. Private backup and precise delivery evidence;\nauthor review remains pending, no export or game installation.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8')
assert p.returncode==0,p.stdout+p.stderr
(W/'commit_output.txt').write_text(p.stdout,encoding='utf8');print(p.stdout)
