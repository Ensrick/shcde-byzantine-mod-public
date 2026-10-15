from pathlib import Path
import json,hashlib,numpy as np
from mount_policy import *
H=Path(__file__).resolve().parent;cap=json.loads((H/'capture_receipt.json').read_text());p=json.loads((H.parent/'design_r109/scale_scene_receipt.json').read_text())['presets'];rows={}
for loadout,z in cap.items():
    errors={n:float(np.max(np.abs(np.array(z['mounts'][n])-np.array(p['scale_'+loadout+'_walk']['mounts'][n])))) for n in [SWORD,LANCE]}
    old=all(v<2e-5 for v in errors.values());new=accepted(loadout,errors)
    assert new and (old or loadout=='saber')
    for n in source_mounts(loadout):
        bad=dict(errors);bad[n]=1e-3;assert not accepted(loadout,bad)
    rows[loadout]={'actual_source_errors':errors,'old_blanket_source_gate':old,'selected_physical_source_gate':new,'mutated_active_or_stowed_mounts_rejected':source_mounts(loadout)}
assert not rows['saber']['old_blanket_source_gate'] and rows['lance']['old_blanket_source_gate']
for v in [float('nan'),float('inf'),2e-5]:assert not accepted('saber',{SWORD:v})
assert not accepted('saber',{})
(H/'mount_policy_regression.json').write_text(json.dumps({'rows':rows,'scope':'Actual R84 hidden lance is stale under its different saber carry. Canonical current hidden-lance parent still checked internally each native phase; only irrelevant donor comparison is excluded. No grip or source edits.','source_capture_sha256':hashlib.sha256((H/'capture_receipt.json').read_bytes()).hexdigest()},indent=2)+'\n',encoding='utf-8')
print('Actual hidden-gear false failure reproduced; active/stowed regression and missing/nonfinite/boundary rejection PASS.')
