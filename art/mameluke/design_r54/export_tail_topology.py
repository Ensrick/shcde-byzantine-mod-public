"""Read native R52 assembly topology, not unevaluated R42 source mesh order."""
from pathlib import Path
import json,bpy,numpy as np
H=Path(__file__).resolve().parent
s=(H/'render.py').read_text(encoding='utf-8').split("new_r13=dict",1)[0]
exec(compile(s,str(H/'render.py'),'exec'),globals())
poses=[]
for ph in np.arange(0,32,.5):
 oldpose=pose;pose(float(ph),True)
 # Install captured high-croup weights using identical native group indices.
 saved=np.load(OUT/'horse_bind_original.npz');probe=np.load(OUT/'horse_weight_probe.npz');ob=g['horse_mesh'];weights=saved['weights'];names=saved['names'];moved=probe['moved'];fade=probe['fade']
 for i in np.where(moved>0)[0]:
  for n in names:
   if n.startswith(('BackShoulder.','BackLeg.','BackUpperLeg.')):
    vg=ob.vertex_groups[str(n)];vg.add([int(i)],float(weights[i,vg.index]*(1-fade[i])),'REPLACE')
  vg=ob.vertex_groups['Back'];vg.add([int(i)],float(weights[i,vg.index]+moved[i]),'REPLACE')
 bpy.context.view_layer.update();v,t=g['surface'](ob);poses.append(v)
native={}
for n in original_r13:
 ob=g['TAIL'][n][0];native[n]={'vertices':len(ob.data.vertices),'faces':[list(p.vertices) for p in ob.data.polygons],'modifiers':[{'type':m.type,'thickness':getattr(m,'thickness',None)} for m in ob.modifiers]}
(H/'native_tail_topology.json').write_text(json.dumps(native,indent=2)+'\n')
np.savez_compressed(OUT/'actual_horse_half_phases.npz',body=np.array(poses))
print('## native tail topology exported',[(n,x['vertices'],len(x['faces'])) for n,x in native.items()],flush=True)
