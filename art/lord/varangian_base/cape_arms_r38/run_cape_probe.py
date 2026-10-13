from pathlib import Path
import json, hashlib, subprocess, time, datetime
own=Path(__file__).resolve().parent
repo=own.parents[3]
recipe=own/'cape_probe/build_probe.py'
freeze=json.loads((own/'cape_probe/FREEZE.json').read_text())
assert hashlib.sha256(recipe.read_bytes()).hexdigest()==freeze['recipe_sha256']
root=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_probe_v1')
root.mkdir(parents=True,exist_ok=False)
command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--factory-startup','-b','C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend','-t','2','--python-exit-code','1','--python',str(recipe),'--','C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1',str(root/'native')]
start=time.monotonic()
with (root/'stdout.log').open('wb') as out,(root/'stderr.log').open('wb') as err:
    p=subprocess.Popen(command,cwd=repo,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
    result={'command':command,'pid':p.pid,'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-source241-step diagnostic; no native save/source edit.'}
    (root/'STARTED.json').write_text(json.dumps(result,indent=2))
    print('R38 diagnostic PID',p.pid,flush=True)
    try: code=p.wait(timeout=600)
    except subprocess.TimeoutExpired:
        p.kill();code=p.wait();result['timeout']='Only own diagnostic child stopped at600sec'
result.update(exit_code=code,elapsed_seconds=time.monotonic()-start)
(root/'COMPLETED.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
raise SystemExit(code)
