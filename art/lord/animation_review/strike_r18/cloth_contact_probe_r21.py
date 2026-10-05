"""Locate actual cape/arm crossings and distinguish sewn pins from free cloth."""
import bpy,json,sys,numpy as np
from pathlib import Path
P=Path(__file__).parent;sys.path.insert(0,str(P.parents[2]/'tools'))
import gear_kit as gk
OUT=Path(bpy.data.filepath).parent;raw=np.load(OUT/'cloth_raw.npz');pins=set(raw['pins'].tolist())
cape=bpy.data.objects['Lord_R21_Simulated_Cape_Bake'];rows=[]
for f in [60,80,100,120,140,160,180,190,200,210,220]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();q,ct=gk.world_mesh(cape);cb=gk.world_bvh(cape)
 for name in ['Male_Peasant_Arms','Lord_Varangian_Bracer_R','Lord_Varangian_Bracer_L']:
  ob=bpy.data.objects[name];pairs=cb.overlap(gk.world_bvh(ob));ids=set(int(v) for i,j in pairs for v in ct[i]);base={i%1225 for i in ids}
  if pairs:rows.append(dict(frame=f,object=name,pairs=len(pairs),vertices=sorted(base),pinned=sorted(base&pins),bounds=[q[list(ids)].min(0).tolist(),q[list(ids)].max(0).tolist()]))
(OUT/'cape_arm_contacts.json').write_text(json.dumps(rows,indent=2));print('## contact locations',json.dumps(rows),flush=True)
