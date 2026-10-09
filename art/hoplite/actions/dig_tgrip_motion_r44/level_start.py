"""Level actual T crossbar, refit native right arm, keep original left grasp."""
import json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
solver,rig,fingers=init();pb=rig.pose.bones;W=rig.matrix_world.copy();tool=bpy.data.objects['B3_Shovel']
T0=tool.matrix_world.copy();hands0={s:W@pb['hand_'+s].matrix for s in 'lr'};elbows0={s:(W@pb['lowerarm_'+s].matrix).translation for s in 'lr'}
obs=json.loads((A/'dig_dgrip_reset_r43/closed_hand_observations.json').read_bytes())
cavity={s:Vector([sum(obs[s]['finger_joints'][f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)]) for s in 'lr'}
# Iterate actual tool geometry through lower cavity while right hand turns to
# the horizontal crossbar. Arm guides stay near the author's previous stance.
lh=hands0['l'].copy();lhc=lh@cavity['l'];d=T0.to_3x3().col[2].normalized();cross0=T0.to_3x3().col[0].normalized()
rightWr=hands0['r'].translation.copy();S=solver._shoulder('r');O,r,axis=solver._circle('r',S,rightWr)
v=elbows0['r']-O;v=(v-axis*v.dot(axis)).normalized();w=axis.cross(v).normalized();axes_inv=Matrix(solver.axes['r']).transposed().inverted();trials=[];best=None
for angle in range(-75,76,3):
 E=O+r*(v*math.cos(math.radians(angle))+w*math.sin(math.radians(angle)))
 a=(rightWr-E).normalized()
 for finger_tilt in range(-20,21,2):
  di=d.copy()
  for _ in range(10):
   x=Vector((di.y,-di.x,0)).normalized()
   if x.dot(cross0)<0:x=-x
   f=(a-x*a.dot(x)).normalized();f=Matrix.Rotation(math.radians(finger_tilt),3,x)@f
   n=x.cross(f).normalized();R=Matrix((f,x,n)).transposed()@axes_inv;rh=R.to_4x4();rh.translation=rightWr
   CR=rh@cavity['r'];top=CR+x*.065;di=(lhc-top).normalized()
  if n.z>-.08:continue
  y=di.cross(x).normalized();x=y.cross(di).normalized();T=Matrix((x,y,di)).transposed().to_4x4();T.translation=top
  pred=solver._predict('r',S,E,rh);reasons,metrics=solver._physical('r',S,E,rh,pred)
  if E.z>S.z-.02:reasons.append('raised_elbow')
  trials.append({'orbit':angle,'tilt':finger_tilt,'reasons':reasons})
  if reasons:continue
  # Prefer minimal change in shoulder/elbow and wrist direction; actual cavity
  # station stays fixed and the original LH orientation is exactly preserved.
  score=(E-elbows0['r']).length*25+math.radians(metrics['signed_wrist_swing_deg']) if 'signed_wrist_swing_deg' in metrics else (E-elbows0['r']).length*25+(1-metrics['positive_wrist_dot'])*8
  if best is None or score<best[0]:best=(score,T.copy(),rh.copy(),E.copy(),metrics,angle,finger_tilt)
if best is None:
 (H/'out/level_start_refused.json').write_text(json.dumps(trials,indent=2)+'\n',encoding='utf-8');raise ValueError('Horizontal-bar native right fit refused')
_,T,rh,E,metrics,angle,tilt=best
solver.apply('r',rh,E);tool.matrix_world=T;bpy.context.view_layer.update()
audit=solver.guard.audit(rig);assert audit['passed'],audit['failures']
G={s:T.inverted()@(W@pb['hand_'+s].matrix) for s in 'lr'}
source_bar=abs(T0.to_3x3().col[0].z);new_bar=abs(T.to_3x3().col[0].z)
assert new_bar<1e-6 and source_bar>.01
row={'schema':'hoplite_r44_horizontal_crossbar/1','source_bar_tilt_deg':math.degrees(math.asin(source_bar)),'corrected_bar_tilt_deg':math.degrees(math.asin(new_bar)),'tool':mat(T),'G':{s:mat(G[s]) for s in 'lr'},'elbows':{s:list((W@pb['lowerarm_'+s].matrix).translation) for s in 'lr'},'basis':{b.name:mat(b.matrix_basis) for b in pb},'right_fit':metrics,'right_orbit':angle,'right_finger_tilt':tilt,'native_guard':audit,'actual_grasp_surface_verified':False,'source_left_grip_world_unchanged':True,'blade_bottom_z':min((T@v.co).z for v in tool.data.vertices),'author_approved':False}
dest=H/'out/level_start.blend';bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.ops.wm.save_as_mainfile(filepath=str(dest));row['scene_sha256']=sha(dest)
(H/'out/level_start.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8');print('LEVEL_SAVED',json.dumps({k:v for k,v in row.items() if k in ('source_bar_tilt_deg','corrected_bar_tilt_deg','right_fit','right_orbit','blade_bottom_z')}),flush=True)
