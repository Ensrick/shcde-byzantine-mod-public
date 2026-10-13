"""One frozen-mesh, longitudinal distal cuff fit; untouched original hand/pose."""
import json,numpy as np,bpy
from mathutils import Matrix,Vector
import cuff as c

START=-.070
ENDS=[-.012,-.018,-.024,-.030,-.036]

def skin_world_matrix(ob,vertex):
 mod=next(m for m in ob.modifiers if m.type=='ARMATURE')
 assert not mod.use_deform_preserve_volume and not mod.vertex_group
 r=mod.object;names={g.index:g.name for g in ob.vertex_groups}
 matrices=[];weights=[]
 for w in vertex.groups:
  n=names[w.group]
  if n not in r.data.bones or not r.data.bones[n].use_deform or w.weight<=0:continue
  matrices.append(np.array(r.matrix_world@r.pose.bones[n].matrix@r.data.bones[n].matrix_local.inverted()@r.matrix_world.inverted()@ob.matrix_world));weights.append(w.weight)
 assert weights
 return np.average(matrices,axis=0,weights=weights)

def apply():
 assert json.loads((c.H/'selection_review.json').read_text(encoding='utf-8'))['region_identified']
 ob=bpy.data.objects[c.a.TORSO]
 original=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 ids,world,t=c.raw_selection();assert len(ids)==190
 matrices={int(i):skin_world_matrix(ob,ob.data.vertices[int(i)]) for i in ids}
 reconstruction=max(np.max(np.abs((m@np.append(original[i],1))[:3]-world[i])) for i,m in matrices.items())
 assert reconstruction<2e-6,('Actual LBS prediction must reproduce native evaluated skin',reconstruction)
 wrist,direction=c.axis();tip=float(t[ids].max());assert .027<tip<.029
 trials=[];chosen=None
 for end in ENDS:
  for i in ids:ob.data.vertices[int(i)].co=original[i]
  moved=[]
  for i in ids:
   i=int(i)
   if t[i]<=START:continue
   new_t=START+(t[i]-START)*(end-START)/(tip-START)
   desired=world[i]+direction*(new_t-t[i])
   raw=(np.linalg.inv(matrices[i])@np.append(desired,1))[:3]
   ob.data.vertices[i].co=raw;moved.append(i)
  ob.data.update();bpy.context.view_layer.update()
  rows=[]
  for frame in np.arange(1,145.1,4):
   c.a.frame(float(frame));rows.append(c.contact())
  c.a.frame(1)
  trial={'endpoint_m':end,'ramp_start_m':START,'moved_vertices':len(moved),'checks':rows,'zero_crossings':all(r['crossing_pairs']==0 for r in rows)}
  trials.append(trial)
  (c.H/'fitting_trials.json').write_text(json.dumps({'original_source_sha256':c.S['scene_sha256'],'linear_skin_reconstruction_error_m':float(reconstruction),'trials':trials,'all_trials_start_from_original_raw_vertices':True},indent=2),encoding='utf-8')
  if trial['zero_crossings']:
   chosen=trial;break
 assert chosen,'No bounded cuff fit clears the actual hand; preserve trials and stop'
 final=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 changed=np.where(np.any(final!=original,axis=1))[0]
 assert set(changed)<=set(ids)
 fixed=sorted(set(range(len(original)))-set(changed))
 assert np.array_equal(final[fixed],original[fixed])
 result={'source_mesh_geometry_sha256':c.a.g.digest(original.tolist()),'body_object':ob.name,'ramp_start_m':START,'chosen_endpoint_m':chosen['endpoint_m'],'source_distal_tip_m':tip,'linear_skin_reconstruction_error_m':float(reconstruction),'changed_vertex_ids':changed.tolist(),'original_positions':original[changed].tolist(),'final_positions':final[changed].tolist(),'coordinate_delta':(final[changed]-original[changed]).tolist(),'unchanged_vertices':len(fixed),'operation':'Move only distal right scale cuff toward elbow along the actual forearm axis, smoothly compressing its last70mm; radial profile and all hand/joint/equipment data unchanged.'}
 (c.H/'mesh_delta.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 return result,original,final
