"""Read-back checks of saved, interpolated palms, elbow branches and plume reuse."""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'plume_motion_r3')]
from motion_common import Motion,ac,b1,cc,ec
final='--final' in sys.argv
r=json.loads((HERE/('final_receipt.json' if final else 'motion_receipt.json')).read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256'];m=Motion();new=[n for n in r['pairs'] if '_low' in n or '_high' in n];rows={};failures=[]
arms={n for chain in b1.ARMS.values() for n in chain};plume=bpy.data.objects['IB_Helmet10_plume'];armobj=bpy.data.objects['Male_Peasant_Arms']
for label in new:
 pair=r['pairs'][label];ac.play(plume.data.shape_keys,bpy.data.actions[pair['plume']]);errors=[];caps=[];steps=[];separation=[];contact={};previous=None
 for frame in np.arange(1,pair['range'][1]+.01,.5):
  a=m.sample(pair['body'],pair['prop'],float(frame));errors.append(max(v['grip_error_mm'] for v in a['grip_diagnostics'].values()));caps.append(max(v['wrist_knuckle_axis_deg'] for v in a['grip_diagnostics'].values()))
  if previous:
   steps.append(max(min(math.degrees(previous[n][0].rotation_difference(a['pose'][n][0]).angle),360-math.degrees(previous[n][0].rotation_difference(a['pose'][n][0]).angle)) for n in arms))
  previous=a['pose']
  if frame%4 in (0,1) or frame==pair['range'][1]:
   c=ec.contacts(cc,m.prop)
   for key,value in c.items():contact[key]=max(contact.get(key,0),value)
   p=ac.world_mesh(plume)[0];v=ac.world_mesh(armobj)[0];dist=np.maximum(0,np.maximum(p.min(0)-v.max(0),v.min(0)-p.max(0)));separation.append(float(np.linalg.norm(dist))*1000)
 row={'samples':len(errors),'max_grip_error_mm':max(errors),'max_wrist_deg':max(caps),'max_half_frame_joint_step_deg':max(steps,default=0),'plume_arm_AABB_separation_min_mm':min(separation),'contacts':contact}
 rows[label]=row
 if max(errors)>.5 or max(caps)>20.1 or max(steps,default=0)>10 or any(contact.values()) or min(separation)<25:failures.append(label)
 print('AIM READBACK',label,row,flush=True)
endpoints={}
for variant in ('low','high'):
 hold=r['pairs']['aim_'+variant];h=m.sample(hold['body'],hold['prop'],1)
 for label in ('rest_to_aim_'+variant,'aim_'+variant+'_to_rest','ready_to_aim_'+variant,'aim_'+variant+'_to_ready'):
  p=r['pairs'][label];t=p['range'][1] if label.endswith(variant) else 1;a=m.sample(p['body'],p['prop'],t)
  delta=max(min(math.degrees(h['pose'][n][0].rotation_difference(a['pose'][n][0]).angle),360-math.degrees(h['pose'][n][0].rotation_difference(a['pose'][n][0]).angle)) for n in arms)
  endpoints[label]=delta
  if delta>.6:failures.append(label+' endpoint')
(HERE/('final_motion_checks.json' if final else 'motion_checks.json')).write_text(json.dumps({'source_sha256':r['candidate_sha256'],'aims':rows,'aim_endpoint_max_joint_difference_deg':endpoints,'failures':failures,'complete':not failures},indent=2))
assert not failures,failures
