"""Commit only owned R109 files and precise delivery evidence; preserve foreign work."""
from pathlib import Path
import json,sys,subprocess,shutil,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'/'delivery_record'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=read(H/'self_review.json');assert review['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
assert read(H/'backup_manifest.json')['all_entries_read_back']
for mode in ['head_turn','head_shake']:
    r=read(H/f'{mode}_scene_receipt.json');assert sha(R/r['scene'])==r['scene_sha256']
    q=read(H/f'{mode}_sewn_clearance_N.json');assert not any(q['outside_authored_sewn_region_maxima'].values())
    m=read(H/f'{mode}_media_receipt.json');assert m['decoded_frames']==72
W.mkdir(parents=True,exist_ok=True)
rel=H.relative_to(R).as_posix()
note=(' 2026-10-13 R109 complete current scale/mace relaxed-idle native review prepared: '+
      'gentle horse head turn and separate rare lift/shake/lower, original3.6s timing and R46/R48 full-body motion. '+
      'Approved R108 helmet shaders, all103 original meshes/UVs/weights/shapes,98 original shaders,85 image signatures,18 actions,2 rest rigs and attachments retained. '+
      'R90 hanging cape fit retains complete original chest-local secondary displacement; idle plume uses a shared verified original-root spring-chain cache. '+
      'Fresh cloth A-M failures preserved and excluded. Each native checked at289 half phases; all16 actual target surfaces checked, no contacts outside original authored sewn neckline. '+
      'Nonzero tucked shoulder contacts and exact-static RED report remain documented; not zero-contact or continuous-contact proof. '+
      'Two complete three-view native movies and four-angle rider closeups self-reviewed. '+
      rel+'/README.md and self_review.json; verified private native/review ZIP. '+
      'PROPOSED author review only; other loadouts/outfits/variants/facings/sprites/routing/export/game remain open. No install or acceptance inferred.')
data=read(R/'PROJECT_WORK_ITEMS.json');cat=next(p for p in data['deliverables'] if p['id']=='U-CAT')
replacements=[]
for obj,key in [(cat,'current_parts'),*[(i,'evidence') for i in cat['items'] if i['id'] in ['U-CAT-01','U-CAT-05']]]:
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
    p=subprocess.run(['py','-3',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True)
    assert p.returncode==0,p.stdout+p.stderr;checks.append(p.stdout.strip())
old=(R/'ISSUES.md').read_text(encoding='utf8');new=(snapshot/'ISSUES.md').read_text(encoding='utf8');issue_replaces=[]
for prefix in ['| U-CAT |','| U-CAT-01 -','| U-CAT-05 -']:
    before=next(x for x in old.splitlines() if x.startswith(prefix))
    rendered=next(x for x in new.splitlines() if x.startswith(prefix));assert note in rendered and note not in before
    cells=before.split('|');index=5 if prefix=='| U-CAT |' else 3
    cells[index]=cells[index].rstrip()+note+' ';after='|'.join(cells)
    issue_replaces.append([before,after])
for ref in ['HEAD','']:
    raw=subprocess.check_output(['git','show',ref+':PROJECT_WORK_ITEMS.json'],cwd=R).decode('utf8')
    for before,after in replacements:assert raw.count(before)==1,'Owned JSON row changed; prepare again.'
    raw=subprocess.check_output(['git','show',ref+':ISSUES.md'],cwd=R).decode('utf8')
    for before,after in issue_replaces:assert raw.count(before)==1,'Owned ISSUES row changed; prepare again.'
(H/'delivery_board_checks.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,'shared_row_scope':['U-CAT','U-CAT-01','U-CAT-05'],'foreign_rows_and_all_statuses_preserved':True},indent=2)+'\n',encoding='utf8')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix not in ['.index','.pyc']]
claim=next(x for x in (R/'WORK_LOG.md').read_text(encoding='utf8').splitlines() if x.startswith('2026-10-13 Sol RESUME CLAIM Cataphract R109'))
row='2026-10-13 Codex Cataphract R109 RESULT / claim released:'+note
approval_row=('| Current-outfit relaxed idles R109 | PROPOSED author review2026-10-13 | '+rel+
              '/README.md; self_review.json; backup_manifest.json | Two complete native idles, R108 helmet, R90 drape fit and original motion;289 half phases per action and complete multi-angle agent review | Author verdict, other outfits/loadouts/variants/sprites/game remain open; not installed |')
spec={'whole':whole,'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},
      {'path':'ISSUES.md','after':None,'text':'','replace':issue_replaces},
      {'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':row},
      {'path':'art/cataphract/APPROVALS.md','after':None,'text':approval_row}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(W/'message.txt').write_text('art(cataphract): prepare complete current-outfit relaxed idle review\n\nPreserve original full-body motion and R108 helmet finish.\nFit approved hanging cape with original secondary displacement;\nseparate gentle rest and rare horse head-shake native scenes.\nComplete saved-native/contact checks, three-camera playback and closeups.\nRetain failed fresh solves and seam diagnostics; no source/game acceptance.\nVerified private backup, precise owned delivery rows, no installation.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True)
assert p.returncode==0,p.stdout+p.stderr
(W/'commit_output.txt').write_text(p.stdout,encoding='utf8');print(p.stdout)
