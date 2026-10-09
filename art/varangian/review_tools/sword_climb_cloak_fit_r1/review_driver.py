"""Owned serial review stages for a completed immutable cloak candidate."""
import json,os,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
progress=dict(revision=REVISION,runner_pid=os.getpid(),status='running_checks',stages=[],author_review='pending')
def save():record('review_progress.json',progress)
def stage(name,python=False):
 log=OUT/f'{name}_driver.log';assert not log.exists(),'Preserve existing stage log before another attempt'
 cmd=[sys.executable,str(H/(name+'.py'))] if python else [BLENDER,'--background','--threads','4','--python-exit-code','1','--python',str(H/(name+'.py'))]
 row=dict(name=name,status='running',log=log.name,start=time.time());progress['stages'].append(row);save()
 with log.open('w',encoding='utf-8') as f:
  child=subprocess.Popen(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);row['pid']=child.pid;save();code=child.wait()
 row.update(status='complete' if code==0 else 'failed',exit_code=code,end=time.time(),pid=None);save()
 if code:raise RuntimeError(f'Owned stage {name} failed; candidate/log preserved')
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256'];progress['candidate_sha256']=r['candidate_sha256'];save()
try:
 names=['angles','loop_checks','asset_checks','motion_checks','checks','shield_checks','cloth_checks','fit_camera']
 if r.get('physics_proxy_used',True):names.insert(4,'proxy_checks')
 else:progress['physics_proxy_check']='Not applicable to constrained display deformation; raw R10 proxy deficit preserved. Full displayed-surface checks still required.'
 for name in names:stage(name)
 cloth=json.loads((OUT/'cloth_checks.json').read_text());gear=json.loads((OUT/'native_checks.json').read_text());loop=json.loads((OUT/'loop_checks.json').read_text())
 progress['cloth_issue_rows']=len(cloth['issues']);progress['gear_issue_rows']=len(gear['issues']);progress['loop']=loop
 if cloth['issues'] or gear['issues'] or json.loads((OUT/'shield_checks.json').read_text())['issues'] or not loop['position_within_2mm'] or not loop['velocity_within_2mm']:
  progress['status']='contact_or_loop_correction_required';save();sys.exit(0)
 stage('render');stage('package',True);stage('inspect_chunks',True);stage('encode_video');stage('check_video',True)
 progress['status']='packaged_pending_visual_inspection';save()
except BaseException as e:
 if isinstance(e,SystemExit) and e.code==0:raise
 progress.update(status='failed_preserved',error=str(e));save();raise
finally:progress['runner_pid']=None;save()
