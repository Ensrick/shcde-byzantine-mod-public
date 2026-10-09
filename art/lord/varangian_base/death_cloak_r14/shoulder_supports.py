"""Body-surface targets and actual generated-target clearance before solving."""
import bpy,json,numpy as np
from mathutils import Vector
def shoulder_point(index,body_vertices):
 binding=SHOULDER_DATA['bindings'][str(index)];v=body_vertices[binding['triangle']]
 a,b,c=v;e=b-a;e=e/np.linalg.norm(e);n=np.cross(b-a,c-a);n=n/np.linalg.norm(n)
 basis=np.array([e,np.cross(n,e),n]).T
 return Vector((np.array(binding['weights'])[:,None]*v).sum(0)+basis@np.array(binding['offset']))

def check_actual_shoulder_goals():
 minimum=1e9;minimum_z=1e9;error=0;bad=[]
 assert len(pins)==120 and set(SHOULDER_PINS)<=set(pins)
 for step in range(649):
  f=120+step/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
  q,_=gk.world_mesh(cloth);trees=[gk.world_bvh(o) for o in protected]+[gk.world_bvh(helmet_guard)]
  for index in pins:
   point=Vector(q[index]);minimum_z=min(minimum_z,float(point.z))
   distances=[float(hit[3]) for tree in trees if (hit:=tree.find_nearest(point))[0] is not None]
   assert distances,'Empty anatomical/body check'
   distance=min(distances);minimum=min(minimum,distance)
   if distance<.005 or point.z<.005:bad.append(dict(frame=f,index=index,distance=distance,z=float(point.z)))
  if step%2==0:
   for index in SHOULDER_PINS:error=max(error,float(np.linalg.norm(q[index]-np.array(shoulder_point(index,references[SHOULDER_DATA['body']][int(f)-lo])))))
  if step%100==0:print('## Actual shoulder goals',step,649,'bad',len(bad),flush=True)
 receipt=dict(samples=649,pins=120,shoulder_indices=SHOULDER_PINS,weights_all_one=all(abs(w-1)<1e-7 for w in actual_pins.values()),minimum_distance_m=minimum,minimum_z_m=minimum_z,maximum_integer_shoulder_binding_error_m=error,unsafe=bad,pass_targets=not bad and error<1e-5,
  scope='Actual generated120 target vertices including linear half-frame keys, versus unchanged body/equipment/guard and z0-floor at649 samples,5mm margins. Four body-surface bindings preserve source points. Not native cloth acceptance.')
 (out/'shoulder_target_audit.json').write_text(json.dumps(receipt,indent=2))
 assert receipt['pass_targets'] and receipt['weights_all_one'],bad[:3]
 print('## Actual shoulder goals PASS',minimum,minimum_z,error,flush=True)
