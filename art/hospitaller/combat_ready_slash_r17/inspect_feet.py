"""Actual sole/ankle observations across entry and the source-supported cut."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--dense',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
body=bpy.data.objects['Foot R1 | body']
rows=[]
initial={}
frames=np.arange(121,301.01,.5) if a.dense else list(range(121,162,4))+list(range(221,282,3))
for f in frames:
    f=float(f)
    frame(f)
    row=dict(frame=f,feet={})
    for side in ('Right','Left'):
        foot=rig.pose.bones[P+side+'Foot']
        region=prior.regions.selection(body,[side+'Foot',side+'ToeBase'],.35)
        assert region[2]['vertices']>20
        ankle=fit.position(rig,foot)
        if f==121:
            initial[side]=ankle.copy()
        indices={i for triangle in region[1] for i in triangle}
        row['feet'][side]=dict(ankle=list(ankle),minimum_surface_z=min(region[0][i].z for i in indices),
            entry_ankle_drift=(ankle-initial[side]).length if f<=161 else None,
            selection=region[2])
    rows.append(row)
minimum=min(v['minimum_surface_z'] for r in rows for v in r['feet'].values())
drift=max(v['entry_ankle_drift'] for r in rows for v in r['feet'].values() if v['entry_ankle_drift'] is not None)
dump(a.out,dict(source_sha256=sha(a.source),samples=rows,dense=a.dense,
    minimum_surface_z=minimum,sole_clear=minimum>=-2e-5,entry_planted=drift<2e-5,
    maximum_entry_drift=max(v['entry_ankle_drift'] for r in rows for v in r['feet'].values() if v['entry_ankle_drift'] is not None),
    limitations='Actual weighted boot/sole samples; no ground-plane containment, physical units or game movement routing assumed.'))
print('ACTUAL FEET OBSERVED',len(rows),flush=True)
assert minimum>=-2e-5 and drift<2e-5, (minimum,drift)
