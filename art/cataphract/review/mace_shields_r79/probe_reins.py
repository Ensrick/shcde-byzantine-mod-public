from pathlib import Path
import bpy,json,sys,numpy as np,itertools
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/review/shield_collision_r71')]
import gear_kit as gk
from contact_geometry import crossing_pairs
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rein=bpy.data.objects['Cataphract_R10_Leather_Reins'];base=np.array([v.co[:] for v in rein.data.vertices]);bind=next(m for m in rein.modifiers if m.type=='SURFACE_DEFORM')
bpy.ops.object.select_all(action='DESELECT');rein.select_set(True);bpy.context.view_layer.objects.active=rein
allshield={n for v in rec['variants'] for n in v['all_objects']}
parts=rec['variants'][0]['parts'];targets=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o.name not in allshield and o!=rein and o.name!='Ground']+[bpy.data.objects[n] for n in parts]
# Fixed bridle and pommel mount contacts at strip ends are inherited, not new.
exclude={'Cataphract_R10_Team_Leather_Bridle','Cataphract_R6_Curved_Pommel'}
targets=[o for o in targets if o.name not in exclude and 'Cataphract_Round_' not in o.name]
phases=[0,5,6,8,12,18,24,36,41,42,44,48,60,72];cached={}
for f in phases:
 s.frame_set(f);bpy.context.view_layer.update();cached[f]={o.name:gk.world_mesh(o) for o in targets}
# Second positive-X rein is on shield side. Keep 4 rings at each attachment fixed.
mask=np.zeros(len(base));start=len(base)//2;count=(len(base)-start)//2
for i in range(count):
 t=np.clip((i-4)/(count-9),0,1);mask[start+i*2:start+i*2+2]=np.sin(np.pi*t)**2
rows=[]
params=[(0.,0.,0.)]+[(x,y,z) for x,y,z in itertools.product([-.04,-.08,-.12],[-.05,0,.05],[0,.06,.12])]
for x,y,z in params:
 s.frame_set(0);bpy.context.view_layer.update()
 if bind.is_bound:bpy.ops.object.surfacedeform_bind(modifier=bind.name)
 changed=base+mask[:,None]*np.array([x,y,z])[None,:];rein.data.vertices.foreach_set('co',changed.ravel());rein.data.update();bpy.context.view_layer.update();bpy.ops.object.surfacedeform_bind(modifier=bind.name);assert bind.is_bound
 contacts={}
 for f in phases:
  s.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(rein);lo=v.min(0);hi=v.max(0);a=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  for name,(bv,bt) in cached[f].items():
   if np.any(hi<bv.min(0)) or np.any(bv.max(0)<lo):continue
   b=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True);n=crossing_pairs(v,t,bv,bt,a.overlap(b))
   if n:contacts[str(f)+'/'+name]=n
 row={'offset_m':[x,y,z],'contacts':contacts,'max_vertex_delta_m':float(np.linalg.norm(changed-base,axis=1).max())};rows.append(row);print('## REIN PROBE',row['offset_m'],'contacts',len(contacts),list(contacts.items())[:3],flush=True)
 if x!=0 and not contacts:
  np.savez_compressed(W/'selected_rein_fit.npz',base=base,coordinates=changed,mask=mask)
  (H/'rein_fit_probe.json').write_text(json.dumps({'scope':'14 selected phases; preliminary fit only, full saved production gate required','excluded_inherited_end_mounts':list(exclude),'selected':row,'rows':rows},indent=2)+'\n',encoding='utf-8')
  print('## PRELIMINARY REIN FIT SELECTED',flush=True);break
else:
 (H/'rein_fit_probe.json').write_text(json.dumps({'selected':None,'rows':rows},indent=2)+'\n',encoding='utf-8')
