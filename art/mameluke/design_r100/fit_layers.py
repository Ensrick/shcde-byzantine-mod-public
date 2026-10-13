"""Fit two actual cuff layers, each trial from original coordinates."""
import json,numpy as np,bpy
import cuff_layers as c
from fit_cuff import skin_world_matrix
START=-.070
ENDS=[-.012,-.018,-.024,-.030,-.036]

def apply():
 review=json.loads((c.H/'selection_review.json').read_text(encoding='utf-8'));assert review['two_layer_region_identified']
 parts={};w,d=c.axis()
 for name in c.ARMOR:
  ob=bpy.data.objects[name];raw=np.array([v.co[:] for v in ob.data.vertices],np.float32)
  ids,world,t=c.raw_selection(ob);matrices={int(i):skin_world_matrix(ob,ob.data.vertices[int(i)]) for i in ids}
  error=max(np.max(np.abs((matrices[int(i)]@np.append(raw[int(i)],1))[:3]-p)) for i,p in zip(ids,world))
  assert error<2e-6,('Actual skin inverse must reproduce each visible masked cuff',name,error)
  parts[name]={'raw':raw,'ids':ids,'world':world,'t':t,'matrices':matrices,'tip':float(t.max()),'reconstruction':float(error)}
 trials=[];chosen=None
 for end in ENDS:
  for name,p in parts.items():
   ob=bpy.data.objects[name]
   for i in p['ids']:ob.data.vertices[int(i)].co=p['raw'][i]
   for i,point,t in zip(p['ids'],p['world'],p['t']):
    i=int(i)
    if t<=START:continue
    new_t=START+(t-START)*(end-START)/(p['tip']-START)
    desired=point+d*(new_t-t)
    ob.data.vertices[i].co=(np.linalg.inv(p['matrices'][i])@np.append(desired,1))[:3]
   ob.data.update()
  bpy.context.view_layer.update();rows=[]
  for f in np.arange(1,145.1,4):c.a.frame(float(f));rows.append(c.contact())
  c.a.frame(1)
  trial={'end_m':end,'ramp_start_m':START,'checks':rows,'zero_crossings':all(r['crossing_pairs']==0 for r in rows)};trials.append(trial)
  (c.H/'two_layer_trials.json').write_text(json.dumps({'source_sha256':c.S['scene_sha256'],'trials':trials,'all_trials_reset_original_raw_coordinates':True},indent=2),encoding='utf-8')
  if trial['zero_crossings']:chosen=trial;break
 assert chosen,'No bounded cuff fit clears both actual armor layers; retain evidence and stop'
 delta={};final={}
 for name,p in parts.items():
  ob=bpy.data.objects[name];raw=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.where(np.any(raw!=p['raw'],axis=1))[0]
  assert len(changed)>0 and set(changed)<=set(p['ids'])
  fixed=sorted(set(range(len(raw)))-set(changed));assert np.array_equal(raw[fixed],p['raw'][fixed])
  delta[name]={'selected_vertices':len(p['ids']),'changed_vertex_ids':changed.tolist(),'source_positions':p['raw'][changed].tolist(),'final_positions':raw[changed].tolist(),'coordinate_delta':(raw[changed]-p['raw'][changed]).tolist(),'original_mesh_sha256':c.a.g.digest(p['raw'].tolist()),'unchanged_vertices':len(fixed),'original_distal_tip_m':p['tip'],'linear_skin_reconstruction_error_m':p['reconstruction']}
  final[name]=raw
 report={'source_sha256':c.S['scene_sha256'],'ramp_start_m':START,'endpoint_m':chosen['end_m'],'parts':delta,'operation':'Longitudinal shortening of only the distal right scale-suit cuff and additional gauntlet cuff; radial profile, topology, UVs and skin weights retained.'}
 (c.H/'two_layer_mesh_delta.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 return report,final
