"""Owned hidden serial native build/check/phase/render/package/encode runner."""
from pathlib import Path
import sys, subprocess, os, json, datetime, hashlib
R=Path(__file__).resolve().parents[4]; H=Path(__file__).resolve().parent
O=R/'art/varangian/review/sword_weighted_sword_idle_r5'
P=O/'progress_a.json'; assert not P.exists()
r={'state':'RUNNING','runner_pid':os.getpid(),'scope':H.relative_to(R).as_posix(),'stages':{},'active_stage':None,'author_motion':'PENDING'}
def save(): P.write_text(json.dumps(r,indent=2)+'\n')
save()
for name in ['build','check','proof','render','package','encode']:
    script=H/(name+'_a.py')
    cmd=([sys.executable,'-X','utf8',str(script)] if name=='package' else
         ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','--threads','4','--python-exit-code','1','--python',str(script)])
    log=O/(name+'_a.log'); err=O/(name+'_a.err'); assert not log.exists() and not err.exists()
    r['active_stage']=name; r['stages'][name]={'state':'RUNNING','command':cmd,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}; save()
    with log.open('wb') as out,err.open('wb') as stderr:
        child=subprocess.Popen(cmd,cwd=R,stdout=out,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
        r['stages'][name]['pid']=child.pid;save();code=child.wait()
    r['stages'][name].update(state='COMPLETE' if code==0 else 'FAILED',exit_code=code,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());save()
    if code:r['state']='FAILED';save();raise SystemExit(code)
    receipt={'build':'build_receipt_a.json','check':'manifest_a.json','proof':'proof_receipt_a.json','render':'render_receipt_a.json','package':'media_receipt_a.json','encode':'video_receipt_a.json'}[name]
    assert (O/receipt).exists(),receipt
    if name=='check':assert not json.loads((O/receipt).read_text())['failures']
    if name=='build':
        b=json.loads((O/receipt).read_text());assert hashlib.file_digest((O/b['candidate']).open('rb'),'sha256').hexdigest()==b['candidate_sha256'];r['candidate_sha256']=b['candidate_sha256'];save()
r.update(state='COMPLETE_MEDIA_READY_FOR_SELF_REVIEW',active_stage=None);save()
