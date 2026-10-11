"""Fail before Blender for incomplete saves and stale source receipts."""
from pathlib import Path
import subprocess,sys,json,uuid
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent
source=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend')
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
rows=[]
for name,path,expected in [('missing_source',out/'not_saved.blend','Source scene is not saved'),('stale_receipt',source,'Source scene hash does not match selected receipt')]:
    tag='lord_r30_dispatch_rejection_'+uuid.uuid4().hex
    target=out/(name+'_no_output')
    args=['pwsh','-NoProfile','-File',str(own/'run_checked.ps1'),'-Scene',str(path),'-SourceHash','0'*64,'-Script',str(own/'audit.py'),'-Out',str(target),'-Tag',tag]
    r=subprocess.run(args,cwd=repo,capture_output=True,text=True,timeout=30)
    (out/(name+'.txt')).write_text(r.stdout+r.stderr)
    assert r.returncode!=0 and expected in r.stderr and not target.exists(),(name,r.returncode,r.stderr)
    log=repo/'art/varangian/_scratch/logs'/(tag+'.log');assert not log.exists(),('Unexpected Blender dispatch',log)
    rows.append(dict(case=name,rejected=True,blender_dispatched=False,output_created=False))
(out/'tests.json').write_text(json.dumps(dict(status='PASS dispatch rejection',cases=rows),indent=2));print(json.dumps(rows))
