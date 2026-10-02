"""Human-authored full-body gesture sampling in a disposable Blender session."""
import bpy, sys, json, inspect, textwrap, math, hashlib
from pathlib import Path
from mathutils import Vector, Quaternion
HERE=Path(__file__).resolve().parent; ART=HERE.parent.parent; OUT=HERE/'r1'
OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions')]
import b1_common as b1, anim_cookbook as ac
ctx=b1.Ctx(); rig=ctx.rig
ac.play(rig,bpy.data.actions['FS_Alert_Idle_R1']); ctx.scene.frame_set(1)
base=b1.capture(rig)
a,first,last=ctx.retarget('UAL2','Yes')
raw=b1.sample(ctx,a,range(first,last+1)); ref=raw[0]
heights=[]
for p in raw:
 b1.apply_pose(ctx,p)
 heights.append(float((rig.matrix_world@rig.pose.bones['hand_l'].head).z))
weights={'core':.65,'spine':.85,'neck':.65,'legs':.4,'arm_l':0.,'arm_r':0.}
poses=[]; n=81
phase_map=[(1,0),(11,0),(29,13),(41,25),(51,37),(61,45),(81,75)]
def donor_time(frame):
 for left,right in zip(phase_map[:-1],phase_map[1:]):
  if left[0]<=frame<=right[0]:
   u=(frame-left[0])/(right[0]-left[0]);u=u*u*(3-2*u)
   return (left[1]+(right[1]-left[1])*u)*(last-first)/75
 raise ValueError(frame)
for i in range(n):
 u=i/(n-1); d=b1.interp(raw,donor_time(i+1))
 p=b1.layer(d,ref,{k:q for k,(q,l) in base.items()},weights,{k:l for k,(q,l) in base.items()})
 # Fade the complete donor delta at both ends so the cheer starts/ends exactly
 # on the current ready posture rather than snapping between unrelated stances.
 edge=min(1.,u/.13,(1.-u)/.18); edge=max(0.,edge); edge=edge*edge*(3-2*edge)
 for k in p:
  q,l=p[k];bq,bl=base[k];p[k]=(bq.slerp(q,edge),bl.lerp(l,edge))
 # A restrained weight-settle precedes the lift, then rises into the salute.
 # This is a semantic pelvis target, not raw rotations of isolated leg joints.
 dz=-.018*math.exp(-((u-.16)/.09)**2)+.008*math.exp(-((u-.48)/.2)**2)
 dz*=edge
 p['pelvis']=(p['pelvis'][0],p['pelvis'][1]+b1.pelvis_shift(ctx,p,dz))
 poses.append(p)
b1.apply_pose(ctx,poses[0]); anchors={s:tuple(rig.matrix_world@rig.pose.bones['foot_'+s].head) for s in 'lr'}; poles={}
for s in 'lr':
 th,ca,fo=(rig.pose.bones[k] for k in b1.LEGS[s]);line=(fo.head-th.head).normalized();v=ca.head-th.head;v-=line*v.dot(line);assert v.length>.001;poles[s]=v.normalized()
source=textwrap.dedent(inspect.getsource(b1.solve_limb)).replace('bend = (mid - root) - u * (mid - root).dot(u)','bend = Vector(bend_hint) - u * Vector(bend_hint).dot(u)')
ns=dict(b1.__dict__);exec(source,ns);stable=ns['solve_limb'];b1.solve_leg=lambda ctx,s,target,rotation,bend_hint=None:stable(ctx,b1.LEGS[s],target,rotation,poles[s])
poses,feet=b1.lock_feet(ctx,poses,cyclic=False,pins=anchors,plant_height=1.,plant_speed=1.,ease=3)
for p in poses:
 b1.apply_pose(ctx,p);clearance=min(b1.sole_min(ctx,s) for s in 'lr')-b1.GROUND_Z
 if clearance<.002:p['pelvis']=(p['pelvis'][0],p['pelvis'][1]+b1.pelvis_shift(ctx,p,.002-clearance))
poses[-1]={k:(q.copy(),l.copy()) for k,(q,l) in poses[0].items()}
out={'library':'UAL2','clip':'Yes','source_range':[first,last],'license':'CC0','seconds':2.8,'weights':weights,'source_phase_map':phase_map,'feet':feet,'reference_hand_l_world_z':heights,'poses':[{k:[list(q),list(l)] for k,(q,l) in p.items()} for p in poses]}
(OUT/'body.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('DONOR',first,last,'HEIGHTS',min(heights),max(heights),'PEAK',heights.index(max(heights))+first,flush=True)
