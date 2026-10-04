import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import rear_continuous_r78 as e
import shield_top_r74 as shield
OUT=HERE.parents[1]/'review/shoot_forearm_r79'
s=e.source.setup();rows=json.loads((e.c.OUT/'fit_probe.json').read_text());frames=[]
p0=e.base.br.Pose(s['stage'].sc.rig).fk({});cal=s['left_cal'].copy();cal['radial_lower']=p0.m['lowerarm_l'].to_3x3().inverted()@e.c.fit.physical_hand(p0).col[0]
for j in range(32):
 f,_=e.source.old.apply(s,j,rows);f=e.source.correct(s,f);frames.append(e.cache_source(s,f))
curve=e.PoseCurve(frames);out=[]
for i in (0,12,20,24,28,32,36,40,44,48,52,56,62,68,76,84,92,100,107):
 f=curve.frame(s,i/e.FPS);new,r=e.apply(s,f,180);shield.apply(s,new,13,.010,-4,.004,.002)
 audit=e.c.measure(s,new['pose'],cal);out.append(dict(phase=i+1,time=i/e.FPS,**audit,actual_shield_normal=list(s['shield'].matrix_world.to_3x3().col[2].normalized())))
 print('## FOREARM',i+1,json.dumps(audit),flush=True)
(OUT/'baseline_twist.json').write_text(json.dumps(out,indent=2))
