"""Transfer the approved standing scabbard frame to the mounting hip socket."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
from mathutils import Matrix, Vector

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--inspection',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--hip-offset',type=float,nargs=3,default=(0,0,0),
    help='Seated clearance translation in native hip-bone units; orientation unchanged')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
inspection=json.loads(a.inspection.read_text())
assert sha(a.source)==inspection[1]['sha256']
relative=Matrix(inspection[0]['samples'][0]['hip_relative'])
standing_relative=relative.copy()
relative.translation+=Vector(a.hip_offset)
bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene=bpy.context.scene
rig=bpy.data.objects['Templar']
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
assert sheath.parent==rig and sheath.parent_bone=='mixamorig:Hips'
assert len(sheath.data.vertices)==inspection[0]['vertices']
assert max(v.co.z for v in sheath.data.vertices)==inspection[0]['mouth_local'][2]
scene.frame_set(144)
bpy.context.view_layer.update()
hip=rig.matrix_world@rig.pose.bones['mixamorig:Hips'].matrix
before=hip.inverted()@sheath.matrix_world
# Bone parenting includes a rest-tail offset; assign world space, not matrix_basis.
target=hip@relative
for _ in range(2):
    sheath.matrix_world=target
    bpy.context.view_layer.update()
after=hip.inverted()@sheath.matrix_world
error=max(abs(after[i][j]-relative[i][j]) for i in range(4) for j in range(4))
assert error<2e-6,error
mouth=Vector(inspection[0]['mouth_local'])
report=dict(state='PROPOSED',source_sha256=sha(a.source),
    standing_reference_sha256=inspection[0]['sha256'],
    carrier='R21 | sheathed longsword carrier',bone='mixamorig:Hips',
    before_hip_relative=[list(r) for r in before],after_hip_relative=[list(r) for r in after],
    target_hip_relative=[list(r) for r in relative],matrix_error=error,
    standing_hip_relative=[list(r) for r in standing_relative],seated_clearance_hip_offset=a.hip_offset,
    seated_mouth_before=list(hip@before@mouth),seated_mouth_after=list(hip@after@mouth),
    scope='Only carrier matrix_basis; same local geometry, children, actions and simulation state')
a.out.mkdir(parents=True,exist_ok=False)
scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'crusader_mount_belt_r25.blend'))
report['candidate_sha256']=sha(a.out/'crusader_mount_belt_r25.blend')
(a.out/'build.json').write_text(json.dumps(report,indent=2))
print('BUILD',json.dumps(report),flush=True)
