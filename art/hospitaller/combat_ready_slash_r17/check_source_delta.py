"""Actual donor rotation regression at the old identity-slerp branch cut."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from build_r17 import donor_samples, delta, arm_frame,arm_angles,motion_progress,motion_frame,sample

bpy.context.scene.render.fps=30
rows=donor_samples(bpy.context.scene)['Sword_Attack']
reference=rows[0]['upperarm_r']
old_previous=new_previous=None
reference_arm=arm_frame(rows[0])
previous_flexion=None
samples=[]
progress=motion_progress(rows)
for i in range(121):
    source_frame=motion_frame(progress,i/120)
    row=sample(rows,source_frame)
    current=row['upperarm_r']
    old=delta(reference,current,.65)
    flexion,abduction=arm_angles(reference_arm,row,previous_flexion)
    previous_flexion=flexion
    new=Quaternion(Vector((1,0,0)),flexion*.65)@Quaternion(Vector((0,0,1)),abduction*.65)
    if old_previous is not None:
        a=math.degrees(old.rotation_difference(old_previous).angle)
        b=math.degrees(new.rotation_difference(new_previous).angle)
        samples.append(dict(source_frame=source_frame,target_half_frame=i/2,old_degrees=min(a,360-a),corrected_degrees=min(b,360-b)))
    old_previous,new_previous=old,new
maximum_old=max(r['old_degrees'] for r in samples)
maximum_new=max(r['corrected_degrees'] for r in samples)
dump(ROOT/'source_direction_regression.json',dict(source_sha256=DONOR_SHA,action='Sword_Attack',
    bone='upperarm_r',amplitude=.65,old_maximum_half_frame=maximum_old,
    corrected_maximum_half_frame=maximum_new,samples=samples))
assert maximum_old>60 and maximum_new<15, (maximum_old,maximum_new)
print('ACTUAL SOURCE AXIAL/ANATOMICAL RED/GREEN',maximum_old,maximum_new,flush=True)
