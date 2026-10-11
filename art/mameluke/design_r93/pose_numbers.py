"""Diagnose rejected native pose length assertion; never save/promote/render."""
from pathlib import Path
import json,sys,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit
fit.open_source();r=bpy.data.objects[fit.SOURCE['assembly']['actor_rig']]
def obs():
    return {n:dict(length=r.pose.bones[n].length, rest_length=r.data.bones[n].length,
                   scale=list(r.pose.bones[n].scale), matrix_basis=[list(z) for z in r.pose.bones[n].matrix_basis],
                   head=list(r.pose.bones[n].head),tail=list(r.pose.bones[n].tail)) for n in ['neck_01','Head']}
before=obs()
try:fit.upright_native_neck(.015)
except AssertionError:pass
after=obs()
out=dict(before=before,after=after,length_deltas={n:after[n]['length']-before[n]['length'] for n in before},
         coordinate_float32_ulps={n:float(np.spacing(np.float32(max(abs(x) for x in after[n]['head'])))) for n in after},
         static_only=True,authority='Diagnosis of failed 1e-7 world-length assertion; not candidate validation.')
(H/'pose_length_failure_v1.json').write_text(json.dumps(out,indent=2));print('## pose length assertion diagnosis',json.dumps(out),flush=True)
