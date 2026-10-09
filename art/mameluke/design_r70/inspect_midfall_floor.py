"""Read-only focused floor diagnostic of the exact saved equipped candidate."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r67'));import bulk_surface
S=json.loads((H/'scene_receipt.json').read_text());assert hashlib.sha256(Path(S['scene']).read_bytes()).hexdigest()==S['sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;obs=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render];rows=[]
for j in range(58,90):
    f=1+j/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();low={}
    for o in obs:
        v,t=bulk_surface.surface(o)
        if len(t):
            z=float(v[np.unique(t),2].min())
            if z<-.002:low[o.name]=z
    if low:rows.append({'frame':f,'floor':low})
(H/'midfall_floor_diagnostic.json').write_text(json.dumps({'scene_sha256':S['sha256'],'failures':rows,'read_only':True},indent=2))
print('## exact midfall floor failures',json.dumps(rows),flush=True)
