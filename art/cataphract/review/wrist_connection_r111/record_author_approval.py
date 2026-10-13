"""Record only the latest shown native wrist verdict and claim the next action."""
from pathlib import Path
import json, hashlib, subprocess, shutil
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work/author_record'
W.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
scene=read(H/'scene_receipt.json'); media=read(H/'media_receipt.json')
assert sha(R/scene['scene'])==scene['scene_sha256']==media['candidate_sha256']
shown=['wrist_before_after.jpg','wrist_before_after.mp4']
for name in shown: assert sha(H/name)==media['media'][name]['sha256']
approval={'date':'2026-10-13','author_quote':'Good, now let\'s continue with tracked process',
 'source_commit':'cfb5bec182','candidate':scene['scene'],'candidate_sha256':scene['scene_sha256'],
 'shown_media':{name:media['media'][name] for name in shown},
 'status':'3D-APPROVED shown right-wrist visibility and two-layer cuff fitting',
 'scope':'Shown fitted wrist/native gentle-rest comparison only. Original fist, grip and motion retained. Rare action has complete saved checks, but no separately shown new rare video or blanket approval.',
 'remaining':'Propagation to other native actions/outfits/loadouts, sprite export, installation and game acceptance remain separate.'}
assert not (H/'author_approval.json').exists()
(H/'author_approval.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with (H/'README.md').open('a',encoding='utf8') as f: f.write('\nAuthor verdict 2026-10-13: **3D-APPROVED shown original wrist/cuff fitting**, “Good, now let\'s continue with tracked process.” Exact candidate and shown media are in `author_approval.json`. Propagation, other loadouts/actions, sprites and game acceptance remain separate.\n')
with (H/'INCIDENT.md').open('a',encoding='utf8') as f: f.write('\n## Author verdict 2026-10-13\n\nThe shown native wrist/cuff correction is **3D-APPROVED** (“Good, now let\'s continue with tracked process”), pinned in `author_approval.json`. The original failure remains above as history. This resolves the shown native fitting; broader propagation and in-game acceptance remain OPEN and are not inferred. No separate new rare-rest playback was shown in R111.\n')
note=' 2026-10-13 R111 shown native wrist/cuff fitting 3D-APPROVED: author says Good and continue the tracked process; art/cataphract/review/wrist_connection_r111/author_approval.json pins the exact gentle-rest candidate and shown wrist comparison. Other actions/loadouts, rare playback, sprite export/install/game acceptance remain separate. Next owned art step R112 upright-lance walking on approved R92 complete gait; no gameplay changes.'
data=read(R/'PROJECT_WORK_ITEMS.json'); cat=next(x for x in data['deliverables'] if x['id']=='U-CAT'); replacements=[]
for obj,key in [(cat,'current_parts'),*[(x,'evidence') for x in cat['items'] if x['id'] in ['U-CAT-01','U-CAT-05']]]:
 old=obj[key]; obj[key]+=note; replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
snapshot=W/'board_snapshot'; (snapshot/'tools').mkdir(parents=True,exist_ok=True)
shutil.copyfile(R/'tools/project_work_items.py',snapshot/'tools/project_work_items.py')
(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
shutil.copyfile(R/'ISSUES.md',snapshot/'ISSUES.md')
for parent in data['deliverables']:
 for ref in parent['sources']:
  src=R/ref; dst=snapshot/ref; dst.parent.mkdir(parents=True,exist_ok=True)
  if src.is_dir(): dst.mkdir(parents=True,exist_ok=True)
  else: shutil.copyfile(src,dst)
checks=[]
for args in [['--render'],[]]:
 p=subprocess.run(['py','-3',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True,encoding='utf8'); assert p.returncode==0,p.stdout+p.stderr; checks.append(p.stdout.strip())
old=(R/'ISSUES.md').read_text(encoding='utf8'); new=(snapshot/'ISSUES.md').read_text(encoding='utf8'); issues=[]
for prefix in ['| U-CAT |','| U-CAT-01 -','| U-CAT-05 -']:
 before=next(x for x in old.splitlines() if x.startswith(prefix)); rendered=next(x for x in new.splitlines() if x.startswith(prefix))
 assert note in rendered and note not in before; cells=before.split('|'); index=5 if prefix=='| U-CAT |' else 3
 cells[index]=cells[index].rstrip()+note+' '; issues.append([before,'|'.join(cells)])
(H/'author_board_validation.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,'all_statuses_and_foreign_rows_preserved':True},indent=2)+'\n',encoding='utf8')
claim='2026-10-13 Codex CLAIM Cataphract R112 upright-lance walking: owned art/cataphract/review/lance_walk_r112 only plus exact U-CAT evidence/log/approval rows. Freeze approved R92 walk154b09929f7dfc724ac8083ad03e8ad60ff185a8ac02fd08c2ed38a77b3353fe and approved lance source; keep complete horse/rider gait, shield arm, original fists/UV/materials/caches. Allowed rigid lance carry fitting, source-compatible R111 wrist/cuff propagation and approved R108 helmet finish. Inspect actual evaluated gear/contact/full-action native views before proposing. Native128frame/40fps timing retained; production single-gait cloth/cadence remains separate. Headless bounded jobs only; no game/runtime/desktop or foreign paths.'
verdict='2026-10-13 Codex AUTHOR VERDICT R111:'+note
row='| R111 wrist/cuff shown verdict | 3D-APPROVED shown fitting2026-10-13 | art/cataphract/review/wrist_connection_r111/author_approval.json | “Good, now let\'s continue with tracked process”; exact native wrist comparison | Shown gentle fitting only; rare playback/other actions/loadouts, sprites and game acceptance separate |'
spec={'whole':['art/cataphract/review/wrist_connection_r111/'+x for x in ['record_author_approval.py','author_approval.json','author_board_validation.json','README.md','INCIDENT.md']],
 'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},{'path':'ISSUES.md','after':None,'text':'','replace':issues},{'path':'art/cataphract/APPROVALS.md','after':None,'text':row},{'path':'WORK_LOG.md','after':None,'text':verdict},{'path':'WORK_LOG.md','after':None,'text':claim}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(W/'message.txt').write_text('art(cataphract): record shown wrist approval and claim lance walk\n\nLimit author approval to the exact shown native wrist fitting.\nPreserve the original failure and pending propagation/game stages.\nClaim the missing upright-lance walking action from approved native gait.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8'); assert p.returncode==0,p.stdout+p.stderr
(W/'commit_output.txt').write_text(p.stdout,encoding='utf8'); print(p.stdout)
