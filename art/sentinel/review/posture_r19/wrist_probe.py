"""Independently measure full wrist rotation, including physical MCP-axis twist."""
import importlib.util,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r19_validation',HERE/'validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);c=v.c
sen=c.setup();rows=[]
for f in c.frames(sen):
    p=f['pose'];r={}
    for side in 'lr':
        natural=p.m['lowerarm_'+side]@p.rel['hand_'+side]@sen.grip[side]['straight'].to_matrix().to_4x4()
        q=natural.to_quaternion().inverted()@p.m['hand_'+side].to_quaternion()
        if q.w<0:q=-q
        axis=natural.to_3x3().inverted()@p.axis('lowerarm_'+side,1)
        twist=2*math.atan2(Vector((q.x,q.y,q.z)).dot(axis),q.w)
        r[side]={'full_rotation_deg':math.degrees(q.angle),'physical_twist_deg':math.degrees(twist)}
    rows.append({'phase':f'{f["block"]}_{f["phase"]}','wrist':r})
c.json_write('wrist_rotation.json',{'frames_sha256':c.shot.sha(HERE/'frames.json'),'samples':rows});print('## wrists',rows,flush=True)
