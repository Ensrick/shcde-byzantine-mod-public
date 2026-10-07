"""R123 bounded deeper wind-up audition over protected R46 full action."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import medium_stab_r120 as r
OUT=r.base.ART/'border_rider/review/deep_windup_r123'
r.TURN_OUT_DEG=-28.;r.LEAN_BACK_DEG=-6.;r.use_direction()
old,source,rig,body,arm=r.receipt();original=rig.animation_data.action
bpy.context.scene.frame_set(7)
spine={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
seed=r.controls_vector(rig,source['setup']);rig.animation_data.action=None
rows=[]
for yaw in (-35,-45,-55,-65):
 y,z=.08,1.58
 from mathutils import Quaternion
 import math, straight_jab_r47 as solver
 solver.DIRECTION=Quaternion(Vector((0,0,1)),math.radians(yaw))@Vector((0,-1,0))
 for n,m in spine.items():rig.pose.bones[n].matrix_basis=m.copy()
 r.body_overlay(rig,body,7)
 parent=r.build.matrices(rig,[arm.parent])[arm.parent];right,forward=body.frame()
 x,rep=arm.solve(Vector((-.42,y,z)),parent,seed,seed[3],right,forward);arm.apply(x)
 waist=(rig.matrix_world@rig.pose.bones['spine_01'].matrix).translation
 rep['waist']=list(waist);rep['hand_behind_waist_m']=rep['grip'][1]-waist.y
 rows.append({'yaw':yaw,'target':[-.42,y,z],'controls':x.tolist(),'metrics':rep})
 print('## R123 probe',json.dumps(rows[-1]),flush=True)
OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
(OUT/'_work/key_probe.json').write_text(json.dumps(rows,indent=2))
