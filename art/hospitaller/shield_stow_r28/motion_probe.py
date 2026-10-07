"""Locate actual native rotation jumps without substituting prop-origin contacts."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('--scenes',type=Path,nargs='+',required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
results=[]
for path in a.scenes:
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=bpy.context.scene
    rig=bpy.data.objects['Templar']
    for o in scene.objects:
        if o.type=='MESH':
            o.hide_viewport=True
            o.hide_set(True)
    last=None
    rows=[]
    for f in np.arange(83,111.001,.5):
        scene.frame_set(int(f),subframe=f%1)
        bpy.context.view_layer.update()
        q={part:rig.pose.bones['mixamorig:Left'+part].rotation_quaternion.normalized() for part in ('Arm','ForeArm','Hand')}
        if last:
            for name,quat in q.items():
                angle=math.degrees(2*math.acos(min(1,abs(quat.dot(last[name])))))
                rows.append(dict(frame=float(f),part=name,half_frame_step_degrees=angle))
        last={name:quat.copy() for name,quat in q.items()}
    rows.sort(key=lambda row:row['half_frame_step_degrees'],reverse=True)
    results.append(dict(scene_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),largest_steps=rows[:15]))
a.out.write_text(json.dumps(dict(samples_per_scene=57,results=results),indent=2))
print(json.dumps(results),flush=True)
