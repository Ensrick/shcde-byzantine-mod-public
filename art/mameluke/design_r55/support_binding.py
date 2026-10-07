"""A separate skin-binding probe. Preserve reference shape; no armor fitting.

Correct only the upper haunch's coupling to leg controls. Rigid coverage starts
above the trunk's widest line; the lower transition is retained as a smooth
skin blend. This is a diagnostic hypothesis, not an approved horse alteration.
"""
import bpy,numpy as np
from mathutils import Matrix

def install(rig,ob):
 dg=bpy.context.evaluated_depsgraph_get();e=ob.evaluated_get(dg);me=e.to_mesh()
 q=np.array([tuple(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
 assert len(q)==len(ob.data.vertices)
 raw=np.array([tuple(v.co) for v in ob.data.vertices]);gn=[g.name for g in ob.vertex_groups];old=np.zeros((len(q),len(gn)))
 for v in ob.data.vertices:
  for g in v.groups:old[v.index,g.group]=g.weight
 def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
 a=smooth((q[:,2]-.94)/.16)*smooth((q[:,1]-.04)/.08)*smooth((.84-q[:,1])/.12)
 # Only the body's actual deform groups participate; no rig or gait edits.
 ids=[i for i,n in enumerate(gn) if n in rig.data.bones and rig.data.bones[n].use_deform]
 assert 'Back' in gn
 new=old.copy();new[:,ids]*=(1-a[:,None]);new[:,gn.index('Back')]+=a*old[:,ids].sum(1)
 mw,wr=ob.matrix_world,rig.matrix_world
 mats={i:np.array(wr@rig.pose.bones[gn[i]].matrix@rig.data.bones[gn[i]].matrix_local.inverted()@wr.inverted()@mw) for i in ids}
 changed=np.where(a>1e-8)[0];co=raw.copy()
 for j in changed:
  skin=sum(new[j,i]*mats[i] for i in ids)
  co[j]=(np.linalg.inv(skin)@np.r_[q[j],1])[:3]
 for j in changed:
  for i in ids:ob.vertex_groups[i].add([int(j)],float(new[j,i]),'REPLACE')
 ob.data.vertices.foreach_set('co',co.ravel());ob.data.update();bpy.context.view_layer.update()
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();rest=np.array([tuple(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
 error=float(np.linalg.norm(rest-q,axis=1).max())
 assert error<3e-6,error
 return {'affected_vertices':int(len(changed)),'reference_shape_max_change_mm':error*1000,
         'full_attachment_vertices':int((a>.999999).sum()),'transition':'z .94-1.10; y .04-.12 and .72-.84; above widest trunk line tied to Back',
         'gait_and_skeleton_unchanged':True},a
