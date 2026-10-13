"""Frozen equipped V5 pattern native job; headless, bounded, private artifacts."""
from pathlib import Path
import json, hashlib, subprocess, time, datetime
own=Path(__file__).resolve().parent; repo=own.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
input_path=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
gate_path=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/pattern_equipped_input_v5/INPUT_GATE.json')
assert sha(source)=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
assert sha(input_path)=='cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a'
gate=json.loads(gate_path.read_text()); assert gate['status']=='PASS' and gate['source_sha256']==sha(source) and gate['input_sha256']==sha(input_path)
deps=[own/'build_pattern_native_v2.py',repo/'art/tools/gear_kit.py',repo/'art/reference_workflow/checks/compare_preservation.py',repo/'art/lord/varangian_base/donor_arms_r30/stable_signature.py',repo/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',own/'cape_pattern/FREEZE.json',own/'cape_pattern/SELECTED.json',own/'arm_fit/v2/FREEZE.json',Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/fit_audit_v2/AUDIT.json'),Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/fit_coverage_v2/COVERAGE.json'),Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/fit_witness_v2/WITNESS_RESULT.json')]
root=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38'); job=root/'dispatch_pattern_v5_v2'; job.mkdir(parents=True,exist_ok=False)
freeze={'source':str(source),'source_sha256':sha(source),'input':str(input_path),'input_sha256':sha(input_path),'input_gate':str(gate_path),'input_gate_sha256':sha(gate_path),'out':str(root/'pattern_v5_native_v2'),'warmup':120,'final_step':600,'colliders':list(gate['targets']),'dependencies':{str(p):sha(p) for p in deps},'status':'FROZEN proposed equipped native walk; actor/fittings/cloth/contact/pixels/author separate gates','scope':'True flat pattern, original8bindings, staticwarmup then unchanged carry. No original model/action/material edits or native output projection.'}
freeze_path=job/'FREEZE.json'; freeze_path.write_text(json.dumps(freeze,indent=2))
(own/'PATTERN_NATIVE_FREEZE_V2.json').write_text(json.dumps(freeze,indent=2))
command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--factory-startup','-b',str(source),'-t','2','--python-exit-code','1','--python',str(own/'build_pattern_native_v2.py'),'--',str(freeze_path)]
start=time.monotonic()
with (job/'stdout.log').open('wb') as out,(job/'stderr.log').open('wb') as err:
    p=subprocess.Popen(command,cwd=repo,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
    result={'command':command,'pid':p.pid,'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'freeze_sha256':sha(freeze_path)}
    (job/'STARTED.json').write_text(json.dumps(result,indent=2)); print('R38 pattern native PID',p.pid,flush=True)
    try: code=p.wait(timeout=1200)
    except subprocess.TimeoutExpired:
        p.kill();code=p.wait(); result['timeout']='Own native child stopped at20minute bound; evidence retained'
result.update(exit_code=code,elapsed_seconds=time.monotonic()-start)
(job/'COMPLETED.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result),flush=True)
raise SystemExit(code)
