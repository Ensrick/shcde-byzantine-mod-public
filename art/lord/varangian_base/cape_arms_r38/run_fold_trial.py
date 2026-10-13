"""Frozen follow-up: lower only angular damping from completed mass4 experiment."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import time
import mass_recipe_guard

own=Path(__file__).resolve().parent; repo=own.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
mass_recipe=own/'build_pattern_mass_trial.py'
assert sha(mass_recipe)=='68f4d472a1602ef68a1c9767c94179f7ecd44ff57f750d5e66e4620e914e90fd'
deps=mass_recipe_guard.dependencies(own)
text=mass_recipe.read_text()
old='cs.bending_stiffness=.006; cs.bending_damping=.02;'
new='cs.bending_stiffness=.006; cs.bending_damping=.002;'
assert text.count(old)==1
text=text.replace(old,new)
recipe=own/'build_pattern_fold_trial.py'
assert not recipe.exists(); recipe.write_text(text)
completed=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1/build.json')
baseline=json.loads(completed.read_text())
assert baseline['candidate_sha256']=='48a17bb7d19b54ff79c5eed3bf10ffa7efc32eec2268e84d497da9a8f59befe0'
assert sha(baseline['candidate'])==baseline['candidate_sha256']
mass_freeze=own/'MASS4_V1_FREEZE.json'
assert sha(mass_freeze)=='7d18756c03dbaf3dc8c01ede12b29bc6649b345fdf16350f133677b53b50e055'
freeze=json.loads(mass_freeze.read_text())
root=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38')
job=root/'dispatch_fold002_v1'; job.mkdir(parents=True,exist_ok=False)
freeze['out']=str(root/'pattern_fold002_v1'); assert not Path(freeze['out']).exists()
freeze['dependencies']=deps
freeze['dependencies'][str(recipe)]=sha(recipe)
freeze['dependencies'][str(completed)]=sha(completed)
freeze['dependencies'][str(mass_freeze)]=sha(mass_freeze)
freeze['status']='FROZEN fold-resistance follow-up; prior mass4 visual failure retained'
freeze['changed_parameter']={'parent':'mass4_v1','bending_damping_old':.02,'bending_damping_new':.002}
freeze['scope']='One angular-damping change from mass4; same flat garment, heaviermass4, headwind2, sources/rig/action/8bindings/clock/protection. No filtering or closure.'
assert freeze['mass_scale']==4 and freeze['warmup']==120 and freeze['final_step']==600
fp=job/'FREEZE.json'; fp.write_text(json.dumps(freeze,indent=2))
(own/'FOLD002_V1_FREEZE.json').write_text(json.dumps(freeze,indent=2))
record={'parent_recipe':str(mass_recipe),'parent_sha256':sha(mass_recipe),'new_recipe':str(recipe),
        'new_sha256':sha(recipe),'replacement':[old,new],'baseline_build_sha256':sha(completed),
        'restored_baseline_evidence_guards':True,'new_dependency_count':len(freeze['dependencies'])}
(own/'FOLD_TRIAL_DERIVATION.json').write_text(json.dumps(record,indent=2))
command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--factory-startup','-b',freeze['source'],
         '-t','2','--python-exit-code','1','--python',str(recipe),'--',str(fp)]
start=time.monotonic()
with (job/'stdout.log').open('wb') as out,(job/'stderr.log').open('wb') as err:
    child=subprocess.Popen(command,cwd=repo,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
    result={'command':command,'pid':child.pid,'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'freeze_sha256':sha(fp)}
    (job/'STARTED.json').write_text(json.dumps(result,indent=2)); print('R38 fold trial PID',child.pid,flush=True)
    try: code=child.wait(timeout=1200)
    except subprocess.TimeoutExpired:
        child.kill(); code=child.wait(); result['timeout']='Own native child stopped at20minute bound; evidence retained'
result.update(exit_code=code,elapsed_seconds=time.monotonic()-start)
(job/'COMPLETED.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
raise SystemExit(code)
