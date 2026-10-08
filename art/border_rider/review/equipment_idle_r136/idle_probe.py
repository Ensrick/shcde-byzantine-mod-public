"""Measure actual preserved palm surface for a rigid spear socket."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world,fit,coords
rows=json.loads((O/'inputs.json').read_text());native=next(x for x in rows if x['id']=='riding_native');bpy.ops.wm.open_mainfile(filepath=str(R/native['source']));bpy.context.scene.frame_set(1)
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render:print('## group inventory',o.name,[g.name for g in o.vertex_groups if any(s in g.name.lower() for s in ('hand','arm','finger'))],flush=True)
choices=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render and 'hand_r' in o.vertex_groups:
  g=o.vertex_groups['hand_r'].index;vs=[v.index for v in o.data.vertices if any(w.group==g and w.weight>.98 for w in v.groups)];choices.append((len(vs),o.name,vs));print('## rigid hand group count',o.name,len(vs),flush=True)
count,name,ids=max(choices);ob=bpy.data.objects[name];group=ob.vertex_groups['hand_r'].index
ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
ids=[v.index for v in me.vertices if any(g.group==group and g.weight>.98 for g in v.groups)];ev.to_mesh_clear();assert len(ids)>=3
ref=world(ob)[ids];singular=np.linalg.svd(ref-ref.mean(0),compute_uv=False);assert singular[1]>.001,'Palm points must span a real surface, not a line'
pole=world(bpy.data.objects['BR_Spear']);np.savez(O/'_work/palm_reference.npz',ids=ids,palm=ref,pole=pole)
upper_name='BR_R89_Display_'+ob.name
out={'reference':native,'native_upper':ob.name,'display_upper':upper_name,'right_palm_vertices':ids,'palm_singular_values_m':singular.tolist(),'selection':'All actual hand_r vertices above0.98 skin weight; real non-collinear surface, no forearm/finger geometry or joint edits.','poses':[]}
for name in ('relaxed','selected'):
 row=next(x for x in rows if x['id']==name);bpy.ops.wm.open_mainfile(filepath=str(R/row['source']));sc=bpy.context.scene;sc.frame_set(sc.frame_start);upper=bpy.data.objects[upper_name];a=world(upper)[ids];q,t,e=fit(ref,a);new=pole@q.T+t
 out['poses'].append({'id':name,'rigid_palm_fit_error_m':e,'grip':list(np.mean(a,0)),'spear_direction':list(q@(pole[-1]-pole[0])),'pole_min':new.min(0).tolist(),'pole_max':new.max(0).tolist(),'pole_points':new.tolist()})
(O/'idle_palm_probe.json').write_text(json.dumps(out,indent=2)+'\n');print('## actual palm vertex count',len(ids),'idle rigid socket fits',[(x['id'],x['rigid_palm_fit_error_m']) for x in out['poses']],flush=True)
