"""Disposable trunk-only barding skin with exact protected-rest compensation.

The long armor hems must not inherit horse leg/tail articulation. Keep original
weights and coordinates for restoration; do not edit the protected .blend.
This is skinning repair, not a substitute for heavy cloth physics.
"""
import bpy,numpy as np
from mathutils import Matrix,Vector
TRUNK={'Body','Torso','Torso2','Torso3','Back'}
def install(horse):
 result=[]
 for name in ['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor']:
  ob=bpy.data.objects[name]
  modifiers=[m for m in ob.modifiers if m.type=='ARMATURE' and m.object==horse]
  assert len(modifiers)==1 and not modifiers[0].vertex_group
  assert not modifiers[0].use_deform_preserve_volume
  original=np.array([list(v.co) for v in ob.data.vertices])
  weights=[{ob.vertex_groups[g.group].name:g.weight for g in v.groups} for v in ob.data.vertices]
  transforms={b.name:ob.matrix_world.inverted()@horse.matrix_world@horse.pose.bones[b.name].matrix@b.matrix_local.inverted()@horse.matrix_world.inverted()@ob.matrix_world for b in horse.data.bones}
  changed=0;fit_error=0.;fallback=0
  for i,all_weights in enumerate(weights):
   row={n:w for n,w in all_weights.items() if n in horse.data.bones}
   total=sum(row.values())
   if total<1e-6:continue
   row={n:w/total for n,w in row.items()}
   keep={n:w for n,w in row.items() if n in TRUNK};s=sum(keep.values())
   if s>1e-5:keep={n:w/s for n,w in keep.items()}
   else:keep={'Back' if 'Hind' in name else 'Torso3':1.};fallback+=1
   if sum(w for n,w in row.items() if n not in TRUNK)<1e-6:continue
   old=sum((np.array(transforms[n])*w for n,w in row.items()),np.zeros((4,4)))
   new=sum((np.array(transforms[n])*w for n,w in keep.items()),np.zeros((4,4)))
   target=old@np.r_[original[i],1.]
   co=np.linalg.solve(new,target)
   fit_error=max(fit_error,float(np.abs(new@co-target).max()))
   ob.data.vertices[i].co=co[:3]
   for n in row:ob.vertex_groups[n].remove([i])
   for n,w in keep.items():ob.vertex_groups[n].add([i],w,'REPLACE')
   changed+=1
  assert fit_error<1e-6
  ob.data.update();result.append({'name':name,'original_co':original,'weights':weights,'changed_vertices':changed,'fallback_vertices':fallback,'protected_rest_fit_error':fit_error})
 bpy.context.view_layer.update()
 return result
def restore(rows,horse):
 for item in rows:
  ob=bpy.data.objects[item['name']]
  for group in ob.vertex_groups:group.remove(list(range(len(ob.data.vertices))))
  for i,row in enumerate(item['weights']):
   for n,w in row.items():ob.vertex_groups[n].add([i],w,'REPLACE')
  ob.data.vertices.foreach_set('co',item['original_co'].ravel());ob.data.update()
 bpy.context.view_layer.update()
