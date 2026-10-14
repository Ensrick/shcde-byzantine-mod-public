"""Source-reset numerical fit probes; each delta retained, no candidate saved."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
f.open_source();ob=bpy.data.objects[f.CUFF];original=np.array([v.co[:] for v in ob.data.vertices],np.float32)
rows=[];source=f.contacts()
for radial,lip in [(.004,.010),(.006,.012),(.008,.015),(.010,.015)]:
 for v,p in zip(ob.data.vertices,original):v.co=p
 ob.data.update();bpy.context.view_layer.update();delta=f.apply(radial,lip);row={'radial':radial,'lip':lip,'contact':f.contacts(),'delta':delta};rows.append(row)
 print('## measured fit trial',radial,lip,row['contact'],flush=True)
(H/'fitting_trials.json').write_text(json.dumps({'source':source,'source_sha256':f.S['scene_sha256'],'trials':rows,'reset_to_source_each_trial':True},indent=2),encoding='utf-8')
