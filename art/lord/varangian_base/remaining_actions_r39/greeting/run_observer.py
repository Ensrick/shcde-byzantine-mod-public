"""One bounded headless native process with owned PID and completion receipt."""
from pathlib import Path
import json,subprocess,time,hashlib
OWN=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_v1')
ROOT.mkdir(parents=True,exist_ok=False)
freeze=json.loads((OWN/'OBSERVER_FREEZE.json').read_text(encoding='utf-8'))
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert all(sha(path)==expected for path,expected in freeze['sha256'].items())
out=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_native_v1')
command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2',
         'C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend',
         '--python-exit-code','1','--python',str(OWN/'observe_contacts.py'),'--',str(out)]
started=time.time()
with (ROOT/'blender.log').open('w',encoding='utf-8') as log:
    process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
    receipt=dict(pid=process.pid,command=command,start_unix=started,freeze_sha256=sha(OWN/'OBSERVER_FREEZE.json'),completion='running')
    (ROOT/'RUN.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('Greeting owned Blender PID',process.pid,flush=True)
    try:code=process.wait(timeout=600)
    except subprocess.TimeoutExpired:
        process.terminate();code=process.wait(timeout=15)
        receipt['timeout']=True
    receipt.update(exit_code=code,elapsed_seconds=time.time()-started,completion='process exited',
                   frozen_inputs_unchanged=all(sha(path)==expected for path,expected in freeze['sha256'].items()))
    (ROOT/'COMPLETE.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt),flush=True)
raise SystemExit(code)
