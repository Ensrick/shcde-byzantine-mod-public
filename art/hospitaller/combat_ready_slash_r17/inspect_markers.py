"""Separate quaternion representation from actual native recovery geometry."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
rows={}
for f in (161,221,281,301):
    frame(f)
    rows[f]={b.name:dict(matrix=np.array(fit.world(rig,b)),q=np.array(b.rotation_quaternion),
        location=np.array(b.location),scale=np.array(b.scale)) for b in rig.pose.bones}
diff=[]
for f in (221,281,301):
    for n,r in rows[f].items():
        before=rows[161][n]
        diff.append(dict(frame=f,bone=n,matrix_error=float(np.max(np.abs(r['matrix']-before['matrix']))),
            q_component_error=float(np.max(np.abs(r['q']-before['q']))),
            location_error=float(np.max(np.abs(r['location']-before['location']))),
            scale_error=float(np.max(np.abs(r['scale']-before['scale'])))))
dump(a.out,dict(source_sha256=sha(a.source),differences=diff,
    maximum_world_matrix_error=max(r['matrix_error'] for r in diff)))
print(json.dumps(sorted(diff,key=lambda r:r['q_component_error'],reverse=True)[:10]),flush=True)
