import sys,json,math
from pathlib import Path
import bpy
from mathutils import Quaternion,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_forearm_r79 as e
import shield_top_r74 as shield
s=e.source.setup();rows=json.loads((e.c.OUT/'fit_probe.json').read_text());frames=[]
for j in range(32):
 f,_=e.source.old.apply(s,j,rows);frames.append(e.cache_source(s,e.source.correct(s,f)))
curve=e.PoseCurve(frames);out=[]
for i in (44,62,66,68):
 f=curve.frame(s,i/e.FPS);new,r=e.apply(s,f,180)
 for target_twist in (0,10,20,30):
  p=new['pose'].clone();ha=p.m['hand_l'].copy();lo=p.m['lowerarm_l'].copy();axis=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
  review=new['forearm_review'];weight=review['influence'];desired=review['before']['physical_wrist']['twist_deg']*(1-weight)+target_twist*weight
  delta=review['after']['physical_wrist']['twist_deg']-desired
  p.set('lowerarm_l',Matrix.Translation(lo.translation)@Quaternion(axis,math.radians(delta)).to_matrix().to_4x4()@lo.to_3x3().to_4x4());p.set('hand_l',ha)
  trial={**new,'pose':p};e.c.fit.apply_frame(s,trial);s['flex'].apply(trial);fit=shield.apply(s,trial,13,.010,-4,.004,.002)
  row=dict(phase=i+1,target_twist_deg=target_twist,contacts=fit['contacts']);out.append(row);print('## STRING',row,flush=True)
(HERE.parents[1]/'review/shoot_forearm_r79/string_orientation_trials.json').write_text(json.dumps(out,indent=2))
