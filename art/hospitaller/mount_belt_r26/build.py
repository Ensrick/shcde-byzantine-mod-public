"""Keep the mounting belt's lateral anchor and restore the standing fitting axes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--inspection', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.source) == '7e42ff70cf592640a825cbbe2222517f2a139585bf466fc8f14bf5e95965d635'
reference = json.loads(a.inspection.read_text())
assert reference[0]['sha256'] == '0225670a38d15b4764506618b2eeccde210908f0ec43acee6f32ca2d5e6ec0c0'
standing = Matrix(reference[0]['samples'][0]['hip_relative'])
mouth = Vector(reference[0]['mouth_local'])
bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
sheath = bpy.data.objects['R21 | sheathed longsword carrier']
scene.frame_set(144)
bpy.context.view_layer.update()
hip = rig.matrix_world @ rig.pose.bones['mixamorig:Hips'].matrix
before = hip.inverted() @ sheath.matrix_world
target = standing.copy()
original_mouth = before @ mouth
standing_mouth = standing @ mouth
# Retain the rider's existing lateral belt fitting, not R25's forward offset.
target.translation.x += original_mouth.x - standing_mouth.x
for _ in range(2):
    sheath.matrix_world = hip @ target
    bpy.context.view_layer.update()
error = max(abs((hip.inverted() @ sheath.matrix_world)[i][j] - target[i][j])
            for i in range(4) for j in range(4))
assert error < 2e-6
report = dict(state='PROPOSED', source_sha256=sha(a.source),
              standing_sha256=reference[0]['sha256'],
              standing_hip_relative=[list(r) for r in standing],
              target_hip_relative=[list(r) for r in target],
              old_mouth_hip=list(original_mouth), new_mouth_hip=list(target @ mouth),
              lateral_anchor_preserved=True, forward_clearance_offset=0,
              matrix_error=error, scope='Carrier attachment only; unchanged geometry and motion')
a.out.mkdir(parents=True, exist_ok=False)
scene.frame_set(1)
bpy.context.view_layer.update()
candidate = a.out / 'crusader_mount_belt_r26.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
report['candidate_sha256'] = sha(candidate)
(a.out / 'build.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
