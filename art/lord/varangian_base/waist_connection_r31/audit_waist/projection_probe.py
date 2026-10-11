"""Locate actual front panel flare and its source drivers; no model edits."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
root=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31')
cap=root/'audit_waist/native_capture_v1'
meta=json.loads((cap/'native_capture.json').read_text()); data=np.load(cap/'native_motion.npz')
mapping=json.loads((root/'reference_review/mapping_v2/mount_map.json').read_text())
assert mapping['source_sha256']==meta['source_sha256']=='160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
q=data['raw_3']; native=data['native_3']; bones=meta['bones']; weights=data['weights_3']
mat=data['bone_matrices']; components=np.array([r['component'] for r in mapping['rows']])
lumbar_inverse=np.linalg.inv(mat[:,bones.index('spine_01')])
points=np.concatenate([native,np.ones((*native.shape[:2],1))],axis=2)
local=np.einsum('fij,fvj->fvi',lumbar_inverse,points)[:,:,:3]
front_plate=np.where((components==33)&(q[:,1]<0))[0]
front_all=np.where(q[:,1]<-.08)[0]
frames=[]
for phase in [240,270,280,284,300,330,342,360]:
    fi=phase-240; rows={}
    for name,ids in [('front_plate33',front_plate),('all_front_panel_and_trim',front_all)]:
        # Remove lumbar rigid motion and retain both raw-bind projection and
        # change from the cycle's starting phase; those are different claims.
        score=q[ids,1]-local[fi,ids,1]
        temporal=local[0,ids,1]-local[fi,ids,1]
        ordered=ids[np.argsort(score)[::-1][:12]]
        rows[name]=[dict(id=int(i),component=int(components[i]),raw=q[i].tolist(),actual_world=native[fi,i].tolist(),
             actual_lumbar_local=local[fi,i].tolist(),front_out_from_bind_m=float(q[i,1]-local[fi,i,1]),
             front_out_from_phase240_m=float(local[0,i,1]-local[fi,i,1]),protected_lower=bool(q[i,2]<=.80),
             weights={b:float(w) for b,w in zip(bones,weights[i]) if w>1e-8}) for i in ordered]
    frames.append(dict(frame=phase,ranked=rows))
aggregate=[]
for name,ids in [('front_plate33',front_plate),('all_front_panel_and_trim',front_all)]:
    delta=local[0,ids,1][None,:]-local[:,ids,1]
    f,v=np.unravel_index(np.argmax(delta),delta.shape);i=ids[v]
    aggregate.append(dict(selection=name,vertices=len(ids),maximum_temporal_front_out_m=float(delta[f,v]),
        worst_frame=int(data['frames'][f]),id=int(i),raw=q[i].tolist(),component=int(components[i]),
        protected_lower=bool(q[i,2]<=.80),weights={b:float(w) for b,w in zip(bones,weights[i]) if w>1e-8}))
report=dict(status='ACTUAL SAVED SOURCE FRONT PROJECTION DIAGNOSIS; NO CANDIDATE',source=meta['source'],source_sha256=meta['source_sha256'],
    map_sha256=hashlib.sha256((root/'reference_review/mapping_v2/mount_map.json').read_bytes()).hexdigest(),
    front_axis='Negative raw Y, matching root front camera; remove spine_01 affine transform before comparison',aggregate=aggregate,frames=frames,
    limits='Projection ranking is geometric and driver ownership is observed skin metadata; visible same-phase review must identify the offending surface. Exact <=.80 trajectory preservation necessarily preserves every projected point in that subset, so it cannot fix that subset itself.')
(out/'projection.json').write_text(json.dumps(report,indent=2))
print('## actual R30 front projection',aggregate,flush=True)
print('## actual phase280 top front plate',next(r for r in frames if r['frame']==280)['ranked']['front_plate33'][:4],flush=True)
