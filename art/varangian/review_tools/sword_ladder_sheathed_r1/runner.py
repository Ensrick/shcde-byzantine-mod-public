"""Serial owned native review, isolated and resumable; no game/export changes."""
import os,json,subprocess,sys,time,datetime
from pathlib import Path
from common import *
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
progress=OUT/'progress.json'
state=json.loads(progress.read_text()) if progress.exists() else dict(stages={},author_review='pending')
state['runner_pid']=os.getpid();state['started_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
def save():record('progress.json',state)
save()
steps=[('asset_checks','blender'),('checks','blender'),('cloth_checks','blender'),('pin_anchor_checks','blender'),('fit_camera','blender'),('render','blender'),('package','python'),('encode_video','blender'),('check_video','python')]
if REVISION=='r2':steps=[('fit_camera','blender'),('quickproof','blender')]+[x for x in steps if x[0]!='fit_camera']
for stage,engine in steps:
    if state['stages'].get(stage,{}).get('status')=='complete':continue
    assert not state['stages'].get(stage,{}).get('status')=='failed','Archive failed stage before resuming'
    cmd=([BLENDER,'--background','--threads','2','--python-exit-code','1','--python',str(H/f'{stage}.py')] if engine=='blender' else [sys.executable,str(H/f'{stage}.py')])
    log=OUT/f'{stage}.log';assert not log.exists(),'Preserve prior logs before retry'
    state['stages'][stage]=dict(status='running',command=cmd,log=str(log));save()
    with log.open('w') as out:
        p=subprocess.Popen(cmd,cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        state['child_pid']=p.pid;save();code=p.wait()
    state['stages'][stage].update(status='complete' if code==0 else 'failed',exit_code=code)
    state['child_pid']=None;save()
    if code:raise SystemExit(code)
state['status']='packaged_pending_visual_review';state['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
