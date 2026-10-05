import bpy,json,numpy as np
from pathlib import Path
OUT=Path(__file__).resolve().parents[2]/'review/mantle_motion_r89'
raw=bpy.data.objects['BR_R58_Mantle | native cloth']
display=bpy.data.objects['BR_R58_Mantle | baked native cloth display']
a=np.array([tuple(v.co) for v in raw.data.vertices]);b=np.array([tuple(v.co) for v in display.data.shape_keys.key_blocks[-1].data])
group=raw.vertex_groups[0]
ids=[v.index for v in raw.data.vertices if any(g.group==group.index and g.weight>.99 for g in v.groups)]
r=dict(raw_pin_points=a[ids].tolist(),display_pin_points=b[ids].tolist(),
    pin_drift=np.linalg.norm(a[ids]-b[ids],axis=1).tolist(),raw_first_bounds=[a[:49].min(axis=0).tolist(),a[:49].max(axis=0).tolist()],
    display_first_bounds=[b[:49].min(axis=0).tolist(),b[:49].max(axis=0).tolist()])
(OUT/'donor_pin_diagnosis.json').write_text(json.dumps(r,indent=2))
print('## R89 donor pin maximum drift',max(r['pin_drift']),'raw',r['raw_first_bounds'],'display',r['display_first_bounds'],flush=True)
