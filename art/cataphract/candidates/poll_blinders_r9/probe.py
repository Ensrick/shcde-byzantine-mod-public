import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/poll_blinders_r9'
sys.path.insert(0,str(R/'art/cataphract/candidates/barding_r3'));from fitted_armor import components
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];rig=next(m.object for m in horse.modifiers if m.type=='ARMATURE')
head=rig.data.bones['Head'].matrix_local;inv=head.inverted();names={g.index:g.name for g in horse.vertex_groups}
ids=next(p for p in components(horse.data) if len(p)==1624)
q=np.array([list(inv@horse.data.vertices[i].co) for i in ids]);out={'bone_names':[b.name for b in rig.data.bones],
 'head_matrix':list(map(list,head)),'groups':{},'head_points_local':q.tolist(),
 'head_vertex_indices':ids,'slice_top':[]}
for name in names.values():
 if not any(s in name.lower() for s in ['ear','head']):continue
 g=horse.vertex_groups[name];sel=[v.index for v in horse.data.vertices if any(x.group==g.index and x.weight>.01 for x in v.groups)]
 p=np.array([list(inv@horse.data.vertices[i].co) for i in sel])
 out['groups'][name]={'count':len(sel),'min':p.min(0).tolist(),'max':p.max(0).tolist()} if len(sel) else {'count':0}
for y in [-.10,-.075,-.05,-.025,0,.025,.05,.075]:
 sel=q[(abs(q[:,1]-y)<.012)&(q[:,2]>0)];central=sel[abs(sel[:,0])<.020]
 out['slice_top'].append({'Y':y,'all_z_top':float(sel[:,2].max()) if len(sel) else None,
  'central_z_top':float(central[:,2].max()) if len(central) else None,
  'high_points':sel[sel[:,2]>.085].tolist()})
OUT.mkdir(parents=True,exist_ok=True);(OUT/'probe.json').write_text(json.dumps(out,indent=2))
print('## poll anatomy',json.dumps({k:v for k,v in out.items() if k not in ['head_points_local','head_vertex_indices','slice_top']}),flush=True)
print('## poll slices',json.dumps([{k:v for k,v in p.items() if k!='high_points'} for p in out['slice_top']]),flush=True)
