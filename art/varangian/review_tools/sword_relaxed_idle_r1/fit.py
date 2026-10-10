"""Static planted stance within existing leg guards; quiet human-source upper body."""
import json,math,sys,copy,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_relaxed_idle_r1';REV=R/'art/varangian/review'
cal=json.loads((REV/'onehand_walk_r2/calibration.json').read_text(encoding='utf-8'));S=cal['scenes']['sword'];data={'native':cal['native'],'original_rest':S['original_rest']};helper=REV/'danish_arm_anatomy_r2/fit_pose.py';code=helper.read_text(encoding='utf-8').split("r= Limb('arm_r')")[0];code=code.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())",'');exec(compile(code,str(helper),'exec'))
inv=json.loads((O/'inventory.json').read_text(encoding='utf-8'));donor=json.loads((REV/'danish_relaxed_idle_r1/donor_samples.json').read_text(encoding='utf-8'));assert hashlib.sha256(Path(donor['source']).read_bytes()).hexdigest()==donor['source_sha256']
boots=json.loads((REV/'onehand_walk_r2/boot_calibration.json').read_text(encoding='utf-8'))['states'];body=copy.deepcopy(S['pose']);arm_names=[n for n in inv['pose'] if n.endswith(('_r','_l')) and n.startswith(('clavicle','upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))]
for n in arm_names:body[n]=copy.deepcopy(inv['pose'][n])
def qr(q):
 w,x,y,z=np.array(q)/np.linalg.norm(q);return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def rq(m):
 k=np.array([[m[0,0]-m[1,1]-m[2,2],m[1,0]+m[0,1],m[2,0]+m[0,2],m[2,1]-m[1,2]],[m[1,0]+m[0,1],m[1,1]-m[0,0]-m[2,2],m[2,1]+m[1,2],m[0,2]-m[2,0]],[m[2,0]+m[0,2],m[2,1]+m[1,2],m[2,2]-m[0,0]-m[1,1],m[1,0]-m[0,1]],[m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],m[0,0]+m[1,1]+m[2,2]]])/3;v=np.linalg.eigh(k)[1][:,-1];q=v[[3,0,1,2]];return q if q[0]>=0 else -q
def fraction(m,w):
 v=logrot(m);angle=np.linalg.norm(v)
 if angle<1e-10:return np.eye(3)
 a=v/angle;t=angle*w;K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*(K@K)
solutions={};targets={};measure={};rng=np.random.default_rng(101010)
for side in ['r','l']:
 model=Limb('leg_'+side);sign=1 if side=='l' else -1;ang=math.radians(sign*7);zrot=euler((0,0,ang));orientation=zrot@np.array(boots['bind'][side]['foot_world'])[:3,:3];points=np.array(boots['approved_rest_ball_at_bind'][side]['sole_local']['all']);height=-float((points@orientation.T)[:,2].min())-.0005;goal=np.eye(4);goal[:3,:3]=orientation;goal[:3,3]=[sign*.16,.10,height-S['rig_world'][2][3]];targets[side]=goal.tolist();hip=np.array(S['pose']['thigh_'+side]['matrix'])[:3,3];forward=np.array([math.sin(ang),-math.cos(ang),0]);plane=np.cross(goal[:3,3]-hip,forward);plane/=np.linalg.norm(plane)
 def residual(v):
  actual=model.fk(v);end=actual['foot_'+side];knee=actual['calf_'+side][:3,3]
  return np.r_[50000*(end[:3,3]-goal[:3,3]),8000*logrot(goal[:3,:3].T@end[:3,:3]),2000*((knee-hip)@plane),.05*v]
 best=None
 for attempt in range(8):
  start=np.zeros(model.size) if not attempt else best[0]+rng.normal(0,.2,model.size);v,cost=fit(residual,start,model.lo,model.hi,180)
  if best is None or cost<best[1]:best=(v,cost)
 v,cost=best;actual=model.fk(v);err=np.linalg.norm(actual['foot_'+side][:3,3]-goal[:3,3]);rot=np.degrees(np.linalg.norm(logrot(goal[:3,:3].T@actual['foot_'+side][:3,:3])));plane_error=abs((actual['calf_'+side][:3,3]-hip)@plane);measure[side]={'ankle_error_m':float(err),'orientation_error_degrees':float(rot),'knee_plane_error_m':float(plane_error),'cost':cost};print('IDLE_LEG_FIT',side,measure[side],flush=True);assert err<.0005 and rot<.1 and plane_error<.002
 solutions['leg_'+side]=model.values(v)
# Human source spine/head deltas; fixed pelvis and planted legs, original arm/finger local poses.
rows=[];start=donor['rows'][0]['pose']
for sample in donor['rows']:
 t=sample['frame']*90/75;pose=copy.deepcopy(body)
 for n in ['spine_01','spine_02','spine_03','neck_01','Head']:
  delta=qr(start[n]['q']).T@qr(sample['pose'][n]['q']);pose[n]['q']=rq(qr(body[n]['q'])@fraction(delta,.35 if n in ['neck_01','Head'] else .65)).tolist()
 rows.append({'frame':t,'body':pose,'controls':solutions})
rows[-1]=copy.deepcopy(rows[0]);rows[-1]['frame']=90
out={'rows':rows,'native':cal['native'],'targets':targets,'leg_fit':measure,'human_source':donor['source'],'human_source_sha256':donor['source_sha256'],'donor_samples_sha256':hashlib.sha256((REV/'danish_relaxed_idle_r1/donor_samples.json').read_bytes()).hexdigest(),'human_action':'Idle_Loop','source_pose':inv['source'],'source_pose_frame':15,'protected_arm_names':arm_names,'method':'Quiet UAL1 Idle_Loop spine/head deltas extended75to90frames, constant approved walk-frame15 arms/wrists/digits, planted original relaxed stance within unchanged leg guards; pelvis fixed.'}
(O/'fitted.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('IDLE_FIT_COMPLETE',len(rows),flush=True)
