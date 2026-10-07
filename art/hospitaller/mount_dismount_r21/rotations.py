"""Fresh-scene half-frame turn diagnostics; not anatomical certification."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shield_pennant_r18'))
import bpy
import common
import fit
import math

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
rig=bpy.data.objects['Templar']
props=[o for o in scene.objects if o.name.startswith('R21 transfer')]
prior={}
prior_integer={}
steps=[]
integer_steps=[]
for i in range(287):
    frame=1+i*.5
    scene.frame_set(int(frame),subframe=frame%1)
    current={b.name:fit.world(rig,b).to_quaternion() for b in rig.pose.bones}
    current.update({p.name:p.matrix_world.to_quaternion() for p in props})
    for name,q in current.items():
        if name in prior:
            angle=math.degrees(q.rotation_difference(prior[name]).angle)
            angle=min(angle,360-angle)
            steps.append(dict(frame=frame,name=name,degrees=angle))
    prior=current
    if frame%1==0:
        for name,q in current.items():
            if name in prior_integer:
                angle=math.degrees(q.rotation_difference(prior_integer[name]).angle)
                integer_steps.append(dict(frame=frame,name=name,degrees=min(angle,360-angle)))
        prior_integer=current
result=dict(candidate_sha256=common.sha(source),half_frame_samples=287,
    maximum_half_frame_turn_deg=max(s['degrees'] for s in steps),
    maximum_full_frame_turn_deg=max(s['degrees'] for s in integer_steps),
    largest_steps=sorted(steps,key=lambda s:s['degrees'],reverse=True)[:20],
    limitations='World-space angular steps only; does not certify joint limits, cloth or mesh strain')
out.write_text(json.dumps(result,indent=2))
print(json.dumps(result))
