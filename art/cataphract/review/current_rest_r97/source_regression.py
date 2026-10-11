from pathlib import Path
import json,hashlib,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];report=[]
for mode,review in [('head_turn','separate_head_idles_r46'),('head_shake','lift_lower_shake_r48')]:
    p=H.parent/review/'manifest.json';old=json.loads(p.read_text());descriptor=old['observations'];observations=p.parent/descriptor['local_file']
    assert hashlib.sha256(observations.read_bytes()).hexdigest()==descriptor['sha256']
    values=json.loads(observations.read_text());assert len(values)==descriptor['count']
    obs=[r for r in values if r['idle']==mode];assert len(obs)==72
    capture=np.load(H/'_work'/(mode+'_native_motion.npz'))
    diffs=[]
    for r in obs:
        phase=round((r['phase']-1)*2);diffs.append(float(np.max(np.abs(capture['head_world'][phase]-np.array(r['horse_head_world'])))))
    assert max(diffs)<2e-6,(mode,max(diffs))
    report.append({'action':mode,'source_manifest':p.relative_to(R).as_posix(),'source_manifest_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'original_observations':72,'native_head_world_max_error':max(diffs)})
(H/'source_regression.json').write_text(json.dumps({'actions':report,'coverage':'Exact captured native horse head matrices against all original published observations. This verifies the shared evaluator reproduces R46/R48, not just similarly named clocks. Source identity/rest/limbs are separate capture guards; no new appearance or game verdict.'},indent=2)+'\n');print('R46/R48 native original-observation comparison passed',report)
