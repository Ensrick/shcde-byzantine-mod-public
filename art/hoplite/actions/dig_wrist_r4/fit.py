"""Small coordinated shaft/arm fit; preserve core, left knee, shield and native phases."""
from pathlib import Path
import json,sys,math
HERE=Path(__file__).resolve().parent;src=HERE.parent/'dig_grip_r3/fit.py'
exec(compile(src.read_text().split('rolls=np.arange')[0].replace("'dig_back_fix_r2/dig.json'","'dig_grip_r3/dig.json'").replace("'SharedHuman_Dig_R2_Phases'","'SharedHuman_Dig_R3_Phases'"),str(src),'exec'))
rolls=np.arange(-180,180,5);swivels=np.arange(-180,180,5);r=np.radians(rolls);rz=np.zeros((len(r),3,3));rz[:,0,0]=rz[:,1,1]=np.cos(r);rz[:,1,0]=np.sin(r);rz[:,0,1]=-np.sin(r);rz[:,2,2]=1
inv=ctx.rig.matrix_world.inverted();inv_r=b2._np(inv.to_3x3());inv_t=np.array(inv.translation)
def arm(frame,side,tree,board,torso,old):
 rest=b2.arm_rest(ctx.rig,side);p_rot,p_t=b2._socket_np(side);rots=b2._np(frame.to_3x3())@rz;hand_rot=inv_r@rots@p_rot.T
 point=np.array(frame@Vector((0,0,GRIPS[side])));wrist=(point-(rots@p_rot.T@p_t))@inv_r.T+inv_t;shoulder=np.array(ctx.rig.pose.bones['upperarm_'+side].head)
 pole=np.array((inv.to_3x3()@Vector((.8 if side=='l' else -.8,-.4,-1))).normalized());c=b2.arm_candidates(rest,shoulder,wrist,hand_rot,pole,b2.torso_frame(ctx),swivels,100,mats=True)
 bound=70 if side=='r' else 95
 valid=(c['wrist_deg']<=(25 if side=='r' else 30))&(c['short']<.0001)&(np.abs(c['twist'])<=bound)&(c['bend']<155)
 elbow=shoulder+c['r_up'][...,1]*rest['a'];diff=np.sum((hand_rot-old['rot'])**2,axis=(1,2))
 cost=2*c['wrist_deg']+.03*np.abs(c['swivel'])+5000*c['pen']+1200*np.sum((elbow-old['elbow'])**2,axis=-1)+30*diff[:,None]
 if side=='r':cost+=.012*c['twist']**2
 cost[~valid]=np.inf;found=[]
 for idx in np.argsort(cost,axis=None)[:400]:
  i,j=np.unravel_index(idx,cost.shape)
  if not math.isfinite(cost[i,j]):break
  e=elbow[i,j];w=wrist[i];g=gaps(e,w,tree)
  if min(g)<.002 or e[2]>shoulder[2]+.025 or w[2]>shoulder[2]+.025:continue
  if min(gaps(e,w,board)+gaps(shoulder,e,board))<.006:continue
  val={'cost':float(cost[i,j]),'r_up':c['r_up'][i,j],'r_lo':c['r_lo'][i,j],'hand_rot':hand_rot[i],'wrist':w,'elbow':e,'wrist_deg':float(c['wrist_deg'][i,j]),'twist':float(c['twist'][i,j]),'roll':float(rolls[i]),'swivel':float(swivels[j]),'gaps':g}
  b2.apply_arm(ctx,side,val)
  if any(actual_tree(bpy.data.objects[n],side).overlap(torso) for n in ('Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper())):continue
  found.append(val)
  if len(found)>=3:break
 return found
sets=[]
for phase,pose in poses.items():
 for n,values in full.get('left_digit_pose_wxyz_per_phase',{}).items():ctx.finger_pose[n]=Quaternion(values[phase-1])
 b1.apply_pose(ctx,pose);extra(phase);source=extra.shovel.matrix_world.copy();pivot=source@Vector((0,0,.28));tree=hull(bpy.data.objects['Byzantine_Quilted_Cuirass']);board=hull(ctx.props[b2.SHIELD]);torso=actual_tree(bpy.data.objects['Byzantine_Quilted_Cuirass'])
 old={s:{'elbow':np.array(ctx.rig.pose.bones['lowerarm_'+s].head),'rot':b2._np(ctx.rig.pose.bones['hand_'+s].matrix.to_3x3())} for s in 'lr'};states=[]
 for shift in ((0,0),(0.03,0),(0.06,0),(0.03,0.03),(0.06,0.03)):
  for radius in (15,30):
   for rx in np.arange(-radius,radius+.01,7.5):
    for ry in np.arange(-radius,radius+.01,7.5):
     if math.hypot(rx,ry)>radius+.001 or (radius>15 and math.hypot(rx,ry)<=radius-15):continue
     delta=Matrix.Translation((0,-shift[0],-shift[1]))@Matrix.Translation(pivot)@Matrix.Rotation(math.radians(rx),4,'X')@Matrix.Rotation(math.radians(ry),4,'Y')@Matrix.Translation(-pivot);frame=delta@source
     right=arm(frame,'r',tree,board,torso,old['r'])
     if not right:continue
     left=arm(frame,'l',tree,board,torso,old['l'])
     if not left:continue
     for a in right:
      for b in left:states.append({'cost':a['cost']+b['cost']+.3*(rx*rx+ry*ry)+5000*(shift[0]**2+shift[1]**2),'arms':{'r':a,'l':b},'delta':delta,'frame':frame,'tilt':[float(rx),float(ry)],'shift':list(shift)})
   if states:break
  if states:break
 assert states,f'No solution phase{phase}'
 states.sort(key=lambda x:x['cost']);sets.append(states[:24]);print('COORDINATED',phase,len(states),'best',states[0]['tilt'],'twist',round(states[0]['arms']['r']['twist'],1),flush=True)
def trans(a,b):
 def angle(x,y):return abs((x-y+180)%360-180)
 return .8*np.linalg.norm(np.array(a['tilt'])-np.array(b['tilt']))**2+sum(2000*np.linalg.norm(a['arms'][s]['elbow']-b['arms'][s]['elbow'])**2+.035*angle(a['arms'][s]['roll'],b['arms'][s]['roll'])**2+.015*angle(a['arms'][s]['twist'],b['arms'][s]['twist'])**2 for s in 'lr')
transitions=[np.array([[trans(a,b) for b in sets[k]] for a in sets[k-1]]) for k in range(1,len(sets))]
closing=np.array([[trans(a,b) for b in sets[0]] for a in sets[-1]])
best=None
for start in range(len(sets[0])):
 values=np.full(len(sets[0]),np.inf);values[start]=sets[0][start]['cost'];backs=[]
 for k in range(1,len(sets)):
  cc=values[:,None]+transitions[k-1];idx=cc.argmin(axis=0);values=cc[idx,np.arange(len(idx))]+[v['cost'] for v in sets[k]];backs.append(idx)
 total=values+closing[:,start];end=int(total.argmin())
 if best is None or total[end]<best[0]:
  path=[end]
  for idx in reversed(backs):path.append(int(idx[path[-1]]))
  best=(float(total[end]),path[::-1])
chosen=[sets[k][j] for k,j in enumerate(best[1])];data=json.loads((HERE.parent/'dig_grip_r3/dig.json').read_text());action=data['actions'].pop('SharedHuman_Dig_R3_Phases');data['actions']['SharedHuman_Dig_R4_Phases']=action;rows=[]
for phase,pose in poses.items():
 state=chosen[phase-1];b1.apply_pose(ctx,pose);extra(phase)
 for side in 'lr':b2.apply_arm(ctx,side,state['arms'][side])
 corrected=b1.capture(ctx.rig);row={'phase':phase,'shaft_tilt_xy_deg':state['tilt'],'shaft_forward_down_m':state['shift'],'arms':{}}
 for side in 'lr':
  a=state['arms'][side];palm=ctx.rig.matrix_world@ctx.rig.pose.bones['hand_'+side].matrix@b2.palm_socket(side);target=state['frame']@Vector((0,0,GRIPS[side]));miss=(palm.translation-target).length*1000;assert miss<.02
  row['arms'][side]={'grip_m':GRIPS[side],'miss_mm':miss,'wrist_deg':a['wrist_deg'],'twist_deg':a['twist'],'roll_deg':a['roll'],'swivel_deg':a['swivel'],'proxy_gaps_mm':[v*1000 for v in a['gaps']]}
  for n in ('upperarm','lowerarm','hand'):
   name=n+'_'+side;action['rotation_quaternion'][name][phase-1]=list(corrected[name][0]);action['location'].setdefault(name,[[0,0,0] for _ in poses])[phase-1]=list(corrected[name][1])
 rows.append(row)
for name,matrices in data['meta']['objects_armature_space_4x4_row_major'].items():
 if name.startswith('B3_'):
  for i,values in enumerate(matrices):
   m=Matrix([values[j:j+4] for j in range(0,16,4)]);m=inv@chosen[i]['delta']@ctx.rig.matrix_world@m;matrices[i]=[v for row in m for v in row]
data['meta']['candidate']='R4 bounded right forearm/wrist with coordinated shaft fitting; pending author; not installed';data['meta']['source']={'path':'art/hoplite/actions/dig_grip_r3/dig.json','sha256':meta['sha256']};data['meta']['right_wrist_fit']={'policy':'Right forearm axial twist70deg/full wrist25deg bounds; shaft pivots about upper left palm station; native core/shield/fingers/timing retained','rows':rows}
(HERE/'dig.json').write_text(json.dumps(data,indent=1)+'\n');report={'source':meta,'grips':GRIPS,'rows':rows,'surface':'conservative closed hull of actual posed cuirass;5 forearm capsule probes per arm per phase','scope':'both complete arm chains and modest shaft tilt; core/legs/shield/fingers/timing retained','status':'candidate pending equipped render and mesh-contact check','limits':['Capsule proxy clearance is not actual mesh contact certification.','15native held poses; no continuous collision claim.']};(HERE/'build_checks.json').write_text(json.dumps(report,indent=2)+'\n');extra.restore();print('FITTED_R4',flush=True)
