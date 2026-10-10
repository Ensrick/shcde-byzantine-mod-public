"""Freeze current appearance and idle sources before private native authoring."""
from pathlib import Path
import hashlib,json,subprocess
H=Path(__file__).resolve().parent; W=H.parents[2]
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
approved=load(H.parent/'design_r73/scene_receipt.json');media=load(H.parent/'design_r73/media_receipt.json')
approval=H.parent/'design_r73/AUTHOR_APPROVAL_2026-10-09.json'
assert sha(approved['scene'])==approved['sha256'] and sha(media['gif'])==media['gif_sha256']
if not approval.exists():approval.write_text(json.dumps({'date':'2026-10-09','author_quote':'Grand! Next?','source_commit':'3b3cb553','scene':approved['scene'],'sha256':approved['sha256'],'preview':media['gif'],'preview_sha256':media['gif_sha256'],'status':'AUTHOR APPROVED shown native lance arrow death','scope':'Shown native action only; no sprite/runtime/game acceptance'},indent=2),encoding='utf-8')
else:assert load(approval)['sha256']==approved['sha256']
up=load(H.parent/'design_r69/upward/bake_receipt.json');lance=load(H.parent/'design_r67/medium/bake_receipt.json')
static=load(H.parent/'design_r42/manifest.json')['variants'][0]
motion=R/'art/cataphract/review/rest_current_r44/_work/source_motion.json'
motion_info=load(motion)
sources={'appearance':{'scene':up['scene'],'sha256':up['sha256']},'static_pose':{'scene':static['candidate'],'sha256':static['candidate_sha256']},'lance_reference':{'scene':lance['scene'],'sha256':lance['sha256']}}
for d in sources.values():assert sha(d['scene'])==d['sha256']
deps=[motion,R/'art/cataphract/review/separate_head_idles_r46/timing.py',R/'art/cataphract/b3/cat_idle.py',R/'art/hoplite/sprites/sprite_config.json',H.parent/'design_r42/manifest.json']
for k in ['source_scene','source_poses','source_recipe']:
 p=R/motion_info[k];assert sha(p)==motion_info[k+'_sha256'];deps.append(p)
I={'request':'Relaxed mounted idle for both saber and lance loadouts; subtle coordinated rider/horse movement, original fists and safe grip/shield, multi-angle review before export.','sources':sources,'idle_motion':str(motion),'dependency_hashes':{str(p):sha(p) for p in deps},'output':'C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r74','period_seconds':3.6,'fps':40,'frames':[1,145],'allowed_changes':'Separate native idle actions and rigid equipment mounts; preserve current original meshes/materials/rest/constraints/fists; restore protected static carry bases rather than attack stance. Horse uses original Quaternius CC0 Idle; rider uses inherited complete mounted idle spine/head motion with current limb fittings, not human mounted mocap.','installed':False}
(H/'intake.json').write_text(json.dumps(I,indent=2),encoding='utf-8')
claim='2026-10-09 Sol CLAIM Mameluke R74: author approves shown R73; own private worktree art/mameluke/design_r74 for relaxed native mounted idle, saber/lance. Source and protections frozen in intake.json; headless review only. No shared builders, runtime, install, game or desktop changes. Owned X-MAMELUKE-01 evidence only at completion.'
if claim not in (R/'WORK_LOG.md').read_text(encoding='utf-8'):
 with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+claim+'\n')
board=load(R/'PROJECT_WORK_ITEMS.json')
def walk(x):
 if isinstance(x,dict):
  if str(x.get('id','')).startswith('X-MAMELUKE'):print(x['id'],x.get('status'),x.get('title'))
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(board)
for name,args in [('doctor',['doctor']),('routes',['routes','--unit','mameluke']),('sources',['sources','--source','ual2','--query','Idle_Shield'])]:
 p=subprocess.run(['pwsh','-NoProfile','-File',str(R/'tools/animation.ps1'),*args],cwd=R,capture_output=True,text=True)
 (H/(name+'.log')).write_text(p.stdout+p.stderr,encoding='utf-8')
 if name=='routes' and p.returncode==2:assert json.loads(p.stdout)['routes']==[], 'Unexpected route failure'
 else:assert p.returncode==0,(name,p.returncode)
 print(name,p.returncode,'saved scoped discovery log')
print('Frozen relaxed-idle inputs and recorded shown R73 approval')
