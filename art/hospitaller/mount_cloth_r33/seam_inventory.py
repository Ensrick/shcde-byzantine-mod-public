"""Read the actual mantle's preserved coarse-prefix hem at entry."""
import argparse
import json
from pathlib import Path
import sys
import bpy
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s=bpy.context.scene
s.frame_set(1)
bank=json.loads(s['r12_bank'])
o=bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']]
ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh=ev.to_mesh()
co=np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
n=len(co)//2
mid=(co[:n]+co[n:])/2
rows=[dict(row=r,points=mid[r*29:(r+1)*29].tolist()) for r in (0,6,12)]
a.out.write_text(json.dumps(rows,indent=2)+'\n')
print('ACTUAL_MANTLE_HEM',json.dumps(rows),flush=True)
