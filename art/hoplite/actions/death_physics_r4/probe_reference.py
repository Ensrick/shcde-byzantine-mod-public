import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
import b1_common as b1,b2_common as b2,b3_common,b2_death as d2,b3_death as d3
b1.WORK=HERE/'out/reference';b1.WORK.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(HERE.parents[1]/'buckle_metal_candidate/hoplite_buckle_metal.blend'))
ctx=b1.Ctx();ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0;ctx.detach()
saved=ctx.finger_pose.copy();refs=b1.references(ctx);carry,_=d2.carry_arm(ctx,refs)
refs=dict(refs,arms={**refs['arms'],**carry});donor,last,info=d3.body_forward(ctx,refs)
ctx.finger_pose=saved;rows=[]
for f in [0,8,12,16,18,21]:
 b1.apply_pose(ctx,b1.interp(donor,f));pb=ctx.rig.pose.bones;mw=ctx.rig.matrix_world
 row=dict(frame=f,pelvis=list(mw@pb['pelvis'].head),knees={s:list(mw@pb['calf_'+s].head) for s in 'lr'},feet={s:list(mw@pb['foot_'+s].head) for s in 'lr'},knee_bend={s:math.degrees((pb['thigh_'+s].tail-pb['thigh_'+s].head).angle(pb['calf_'+s].tail-pb['calf_'+s].head)) for s in 'lr'})
 rows.append(row)
(HERE/'out/reference_probe.json').write_text(json.dumps(dict(poses=rows,source_info=info),indent=2))
(HERE/'reference_pose.json').write_text(json.dumps(dict(poses=b1.pose_rows(donor[:22]),source_info=info)))
print('KNEEL_REFERENCE',json.dumps(rows),flush=True)
