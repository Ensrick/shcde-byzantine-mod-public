"""Bounded R79-style shield-side loose-rein route; no actor/hand edits."""
from pathlib import Path
import bpy,sys,json,numpy as np,itertools
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(H.parent/'shield_collision_r71')]
import gear_kit as gk,common as c
from contact_geometry import crossing_pairs
rec=json.loads((H/'medium_receipt.json').read_text(encoding='utf8'));p=R/rec['candidate'];assert c.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rein=bpy.data.objects['Cataphract_R10_Leather_Reins'];base=np.array([v.co[:] for v in rein.data.vertices]);assert len(base)==564
bind=next(m for m in rein.modifiers if m.type=='SURFACE_DEFORM');assert bind.is_bound
bpy.ops.object.select_all(action='DESELECT');rein.select_set(True);bpy.context.view_layer.objects.active=rein
start=282;count=141;mask=np.zeros(564)
for i in range(count):
 t=np.clip((i-4)/(count-9),0,1);mask[start+i*2:start+i*2+2]=np.sin(np.pi*t)**2
names=json.loads((H.parent/'current_shield_lance_r103/checks.json').read_text(encoding='utf8'))['body_surfaces']+rec['parts']
exclude={rein.name,'Cataphract_R10_Team_Leather_Bridle','Cataphract_R6_Curved_Pommel'}
names=[n for n in names if n not in exclude];phases=[0,10,16,18,20,23.5,25,30,50,75,100];cached={}
for f in phases:
 s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();cached[f]={n:gk.world_mesh(bpy.data.objects[n]) for n in names}
params=[(0,0,0),(-.12,-.05,0)]+[(x,y,z) for x,y,z in itertools.product([-.04,-.08,-.12],[-.05,0,.05],[0,.06]) if np.linalg.norm((x,y,z))<=.130001]
rows=[];chosen=None
for xyz in params:
 s.frame_set(0);bpy.context.view_layer.update()
 if bind.is_bound:bpy.ops.object.surfacedeform_bind(modifier=bind.name)
 changed=base+mask[:,None]*np.array(xyz)[None,:]
 assert np.array_equal(base[:282],changed[:282]) and np.array_equal(base[282:290],changed[282:290]) and np.array_equal(base[-8:],changed[-8:])
 rein.data.vertices.foreach_set('co',changed.ravel());rein.data.update();bpy.context.view_layer.update();bpy.ops.object.surfacedeform_bind(modifier=bind.name);assert bind.is_bound
 contacts={}
 for f in phases:
  s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();v,t=gk.world_mesh(rein);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);lo=v.min(0);hi=v.max(0)
  for n,(bv,bt) in cached[f].items():
   if np.any(hi<bv.min(0)) or np.any(bv.max(0)<lo):continue
   other=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True);hit=crossing_pairs(v,t,bv,bt,tree.overlap(other))
   if hit:contacts[f'{f}/{n}']=hit
 row={'offset_m':list(xyz),'contacts':contacts,'max_rest_delta_m':float(np.linalg.norm(changed-base,axis=1).max())};rows.append(row);print('## R105 rein route probe',xyz,'contact rows',len(contacts),flush=True)
 if xyz!=(0,0,0) and not contacts:chosen=row;break
(H/'medium_rein_probe.json').write_text(json.dumps({'candidate_sha256':rec['candidate_sha256'],'method':'R79 shield-side middle span, original opposite rein and four endpoint rings unchanged; native surface binding renewed at frame0','phases':phases,'excluded_fixed_mounts':sorted(exclude),'selected':chosen,'rows':rows,'scope':'Preliminary bounded geometry probe only, not full-action or visual approval'},indent=2)+'\n',encoding='utf8')
assert chosen is not None,'No route passed bounded probe; do not promote'
