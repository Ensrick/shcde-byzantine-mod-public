from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
S=json.loads((H/'scene_receipt.json').read_text());assert old.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update();rows=[]
for n in ['Shared_Humanoid_CC0_Rig','Mameluke_Dark_Metal_Lamellar_R8','Mameluke_R86_Full_Scale_Coat_Sleeves_Trousers','Mameluke_R86_Full_Scale_Gauntlets_Greaves_Boots']:
 o=bpy.data.objects[n];r=dict(name=n,world=list(map(list,o.matrix_world)),basis=list(map(list,o.matrix_basis)),render=o.hide_render)
 if o.type=='MESH':
  v,t=old.bulk_surface.surface(o);v=np.array(v);raw=np.array([q.co[:] for q in o.data.vertices]);r.update(raw_bounds=[raw.min(0).tolist(),raw.max(0).tolist()],evaluated_bounds=[v.min(0).tolist(),v.max(0).tolist()]);print('## BOUNDS',n,r['raw_bounds'],r['evaluated_bounds'],flush=True)
 rows.append(r)
(H/'first_fit_diagnostic.json').write_text(json.dumps(rows,indent=2))
