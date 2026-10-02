"""Read-only measurement of the R3 tilt's static horizontal anchor displacement."""
from pathlib import Path
import sys,json,math,hashlib
HERE=Path(__file__).resolve().parent;HOP=HERE.parent
sys.path.insert(0,str(HOP/'actions/ladder_candidate/round2'))
import common as c
from common import bpy,Vector,Matrix,b1
source=HOP/'buckle_metal_candidate/hoplite_buckle_metal.blend'
before=hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source));ctx=b1.Ctx()
ctx.turntable.rotation_euler.z=0;b1.apply_pose(ctx,c.poses()[1]);bpy.context.view_layer.update()
pelvis=ctx.rig.matrix_world @ ctx.rig.pose.bones['pelvis'].head
anchor=Vector((0,-.2,0));tilt=Matrix.Translation(anchor)@Matrix.Rotation(math.radians(30),4,'X')@Matrix.Translation(-anchor)
tilted=tilt@pelvis;offset=tilted-pelvis
rows=[]
for facing in range(8):
    rotation=Matrix.Rotation(b1.facing_turn(facing),4,'Z')
    delta=rotation.to_3x3()@offset
    rows.append({'facing':facing,'angle_deg':math.degrees(b1.facing_turn(facing)),
        'tilt_static_screen_x_px':delta.x*57.37*.9,
        'correction_screen_x_px':-delta.x*57.37*.9})
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
out=HERE/'out';out.mkdir(exist_ok=True)
doc={'source':str(source),'source_sha256':before,'landmark':'phase-1 pelvis head',
     'pelvis_before_m':list(pelvis),'pelvis_after_m':list(tilted),'static_delta_m':list(offset),'facings':rows,
     'scope':'remove horizontal static displacement only; preserve all vertical pivots, cycle displacement, pixels and poses'}
(out/'anchor_measurements.json').write_text(json.dumps(doc,indent=2)+'\n')
print(json.dumps(doc,indent=2))
