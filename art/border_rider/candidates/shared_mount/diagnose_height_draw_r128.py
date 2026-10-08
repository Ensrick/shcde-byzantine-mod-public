"""Bounded native joint-speed diagnostics, no motion edits or guard relaxation."""
import sys,json,math
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import height_draw_r128 as a
name=sys.argv[sys.argv.index('--')+1]
path=a.OUT/'_work'/('Low_Chronological_Seed_Failed.blend' if name=='low' else 'High_Phase_Seed_Failed.blend')
bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects[a.base.br.RIG]
rows=[];previous=None
for i in range(121):
    f=1+i/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f))
    m=a.build.matrices(rig,['upperarm_r','lowerarm_r','hand_r'])
    if previous:
        for n in m:
            d=math.degrees(previous[n].to_quaternion().rotation_difference(m[n].to_quaternion()).angle)
            rows.append(dict(frame=f,bone=n,degrees_per_second=min(d,360-d)*48))
    previous=m
result=dict(candidate=path.relative_to(a.base.REPO).as_posix(),sha256=a.base.sha(path),maximum=sorted(rows,key=lambda x:x['degrees_per_second'],reverse=True)[:8])
(a.OUT/f'{name}_failed_speed_diagnostic.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n')
print('## R128 diagnosed',name,json.dumps(result),flush=True)
