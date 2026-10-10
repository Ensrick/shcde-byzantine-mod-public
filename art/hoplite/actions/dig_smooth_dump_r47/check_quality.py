"""Measure actual native cadence/smoothness and retained accepted phase poses."""
import bpy,json,math,statistics,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];S=H.parent/'dig_body_stroke_r46'
def read(p):
 bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;pb=rig.pose.bones;names=[n+'_'+s for s in 'lr' for n in ('upperarm','lowerarm','hand')];q={n:[] for n in names};keys={};dt=1/scene.render.fps
 for f in range(1,scene.frame_end+1):
  scene.frame_set(f)
  for n in names:q[n].append((W@pb[n].matrix).to_quaternion())
  if f in ([1,49,97,145,193,241,289] if scene.frame_end==289 else [1,65,129,193,257,321,385]):keys[f]={'body':{n:[list(r) for r in (W@pb[n].matrix)] for n in ('pelvis','spine_01','thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r')},'tool':[list(r) for r in bpy.data.objects['B3_Shovel'].matrix_world]}
 out={}
 for n,qs in q.items():
  v=[]
  for a,b in zip(qs,qs[1:]):
   d=(b@a.inverted()).normalized()
   if d.w<0:d.negate()
   axis,angle=d.to_axis_angle();v.append(axis*(angle/dt))
  acceleration=[(b-a).length/dt for a,b in zip(v,v[1:])];out[n]={'max_speed_deg_s':max(x.length for x in v)*180/math.pi,'rms_acceleration_deg_s2':math.sqrt(sum(x*x for x in acceleration)/len(acceleration))*180/math.pi,'p95_acceleration_deg_s2':sorted(acceleration)[int(.95*(len(acceleration)-1))]*180/math.pi}
 return {'duration_s':(scene.frame_end-1)/scene.render.fps,'motion':out,'keys':keys}
a=read(S/'out/hoplite_tgrip_motion.blend');b=read(H/'out/hoplite_tgrip_motion.blend');smooth_a=sum(x['rms_acceleration_deg_s2'] for x in a['motion'].values())/6;smooth_b=sum(x['rms_acceleration_deg_s2'] for x in b['motion'].values())/6
errors=[]
for old,new in zip([1,49,97,145,193,241,289],[1,65,129,193,257,321,385]):
 for n,M in a['keys'][old]['body'].items():errors.append(max(abs(M[i][j]-b['keys'][new]['body'][n][i][j]) for i in range(4) for j in range(4)))
 errors.append(max(abs(a['keys'][old]['tool'][i][j]-b['keys'][new]['tool'][i][j]) for i in range(4) for j in range(4)))
checks={'faster_cycle':b['duration_s']==3.2,'lower_mean_arm_angular_acceleration':smooth_b<smooth_a,'approved_body_tool_phase_poses_preserved':max(errors)<2e-5,'original_temporal_rotation_bound':max(x['max_speed_deg_s'] for x in b['motion'].values())<240.1}
r={'passed':all(checks.values()),'checks':checks,'r46':a,'r47':b,'mean_arm_rms_acceleration_deg_s2':{'r46':smooth_a,'r47':smooth_b},'phase_pose_max_error':max(errors),'scope':'Actual saved native arm angular velocities/accelerations, exact body/tool phase poses and duration. Mechanical smoothness measurements supplement full native pixel review; not artistic acceptance.'};(H/'out/quality_checks.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('QUALITY',r['passed'],json.dumps(checks),smooth_a,smooth_b,max(errors),flush=True)
