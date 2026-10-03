"""Fresh-file preservation and subframe grip checks; no constructor callbacks."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac,cc,ec,b1
import preserve,plume_common as pc
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();r=json.loads((HERE/'final_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256'];before=json.loads((HERE/'protected_source.json').read_text());checks=preserve.check(before)
m=Motion();plume=bpy.data.objects[pc.PLUME];keyid=plume.data.shape_keys;assert keyid is not None;assert not any(mod.type=='CLOTH' for o in bpy.data.objects for mod in o.modifiers)
assert not any(o.name.startswith('FS_Plume_Native_Physics') for o in bpy.data.objects);report={}
for label,pair in r['pairs'].items():
 if label not in ('walk',) and '_to_' not in label:continue
 ac.play(m.rig,bpy.data.actions[pair['body']]);ac.play(m.prop,bpy.data.actions[pair['prop']]);ac.play(keyid,bpy.data.actions[pair['plume']]);end=pair['range'][1];rows=[];previous=None;max_arm_step=0.
 for t in np.arange(1,end+.001,.5):
  m.scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update();grips=cc.measurements(m.rig,m.prop);contacts=ec.contacts(cc,m.prop)
  assert not any(contacts.values()),('subframe weapon contact',label,t,contacts)
  mats={n:m.rig.pose.bones[n].matrix.to_quaternion() for n in [f'{b}_{s}' for s in 'lr' for b in ('upperarm','lowerarm','hand')]}
  if previous is not None:
   delta=max(math.degrees(2*math.acos(max(0.,min(1.,abs(previous[n].normalized().dot(q.normalized())))))) for n,q in mats.items());max_arm_step=max(max_arm_step,delta)
  previous=mats
  rows.append({'frame':float(t),'grips':grips,'contacts':contacts,'soles':{s:b1.sole_min(m.ctx,s) for s in 'lr'}})
 report[label]={'samples':len(rows),'max_grip_error_mm':max(v['grip_error_mm'] for row in rows for v in row['grips'].values()),'max_half_frame_arm_rotation_deg':max_arm_step,'weapon_intersections':0,'min_sole_z':min(min(row['soles'].values()) for row in rows),'rows':rows}
 print('FRESH CHECK',label,report[label]['samples'],report[label]['max_grip_error_mm'],max_arm_step,flush=True)
 (HERE/'fresh_checks.json').write_text(json.dumps({'preserved':checks,'clips':report,'coverage':'All new joins and current-grip walking sampled every half frame. Device/body and underlying non-hand forearm triangles checked. Other garment self-contact and arbitrary runtime interruptions are not certified.','author_review':'Pending','complete':False},indent=2))
# The saved shape action must reproduce the measured bank without helper updates.
cloth=json.loads((HERE/'cloth_receipt.json').read_text());shape_checks={}
for label,pair in r['pairs'].items():
 ac.play(m.rig,bpy.data.actions[pair['body']]);ac.play(m.prop,bpy.data.actions[pair['prop']]);ac.play(keyid,bpy.data.actions[pair['plume']]);arr=np.load(cloth['clips'][label]['file'])['display'];errors=[]
 for u in (0.,.5,1.):
  t=1.+u*(pair['range'][1]-1);m.scene.frame_set(math.floor(t),subframe=t%1);expected=arr[round(u*(len(arr)-1))] if len(arr)%2==1 or u!=.5 else (arr[len(arr)//2-1]+arr[len(arr)//2])*.5
  if pair['range'][1]==1:expected=arr[0]
  ev=pc.evaluated(plume);err=float(np.linalg.norm((ev-expected)*70,axis=1).max()*1000);errors.append(err);assert err<.01,('saved plume bank',label,t,err)
 shape_checks[label]=max(errors)
final=json.loads((HERE/'fresh_checks.json').read_text());violations={label:{'grip_mm':v['max_grip_error_mm'],'arm_step_deg':v['max_half_frame_arm_rotation_deg']} for label,v in report.items() if v['max_grip_error_mm']>=1. or v['max_half_frame_arm_rotation_deg']>=12.};final.update(complete=not violations,violations=violations,plume_saved_file_error_mm=shape_checks,source_sha256_verified=sha(r['source'])==r['source_sha256']);assert final['source_sha256_verified'];(HERE/'fresh_checks.json').write_text(json.dumps(final,indent=2));assert not violations,('new action checks need refinement',violations);print('FRESH POLISHED MASTER VERIFIED',flush=True)
