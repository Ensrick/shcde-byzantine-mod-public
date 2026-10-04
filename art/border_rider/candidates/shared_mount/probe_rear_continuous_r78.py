import sys,json,math
from pathlib import Path
from mathutils import Quaternion
import bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import rear_continuous_r78 as e
s=e.source.setup();rows=json.loads((e.c.OUT/'fit_probe.json').read_text());frames=[]
for j in range(32):
 f,_=e.source.old.apply(s,j,rows);frames.append(e.cache_source(s,e.source.correct(s,f)))
curve=e.PoseCurve(frames);out=[]
probe=json.loads((HERE.parents[1]/'review/rear_smooth_r78/pose_probe.json').read_text())
for bad in [r for r in probe if r['failures']]:
 f=curve.frame(s,bad['time_s']);new,r=e.apply(s,f,180);p=new['pose']
 for side in 'lr':
  if not r['elbow_contacts'][side]['elbow_torso_pairs']:continue
  target=p.m['hand_'+side].copy();axis=(target.translation-p.head('upperarm_'+side)).normalized();pole=p.head('lowerarm_'+side)-p.head('upperarm_'+side)
  for angle in (-20,-16,-12,-8,-4,0,4,8,12,16,20):
   guide=Quaternion(axis,math.radians(angle))@pole
   q=e.source.old.fit_target(s,p,target,guide) if side=='r' else e.c.fit.fit_arm(p,target,guide,s['left_cal'])
   if side=='l':e.c.roll_outward(s,q)
   e.c.fit.apply_frame(s,{**new,'pose':q});bpy.context.view_layer.update();contacts=e.source.contacts(s,q)[side]
   physical=e.source.old.physical(q) if side=='r' else e.c.fit.physical_hand(q).col[1]
   wrist=math.degrees(physical.angle((q.head('hand_'+side)-q.head('lowerarm_'+side)).normalized()))
   row=dict(phase=bad['phase'],time_s=bad['time_s'],source_phase=f['p'],side=side,angle=angle,contacts=contacts,wrist=wrist)
   out.append(row);print('## POLE',bad['phase'],side,angle,contacts['elbow_torso_pairs'],round(wrist,2),flush=True)
(HERE.parents[1]/'review/rear_smooth_r78/pole_trials.json').write_text(json.dumps(out,indent=2))
