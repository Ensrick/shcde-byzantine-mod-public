"""Read actual body-relative belt frames from the standing and mounting scenes."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--standing', type=Path, required=True)
p.add_argument('--mount', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
rows = []
for path, frame in ((a.standing, 241), (a.mount, 1), (a.mount, 144)):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in bpy.context.scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    rig = bpy.data.objects['Templar']
    hip = rig.matrix_world @ rig.pose.bones['mixamorig:Hips'].matrix
    inverse = hip.inverted()
    body = bpy.data.objects['Body'] if frame == 241 else bpy.data.objects['R21 | transfer body and dependent drape']
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    points = [inverse @ ev.matrix_world @ v.co for v in mesh.vertices]
    groups = {}
    for name in ('mixamorig:Hips', 'mixamorig:Spine', 'mixamorig:LeftUpLeg', 'mixamorig:RightUpLeg'):
        vg = body.vertex_groups.get(name)
        ids = [v.index for v in body.data.vertices if vg and any(g.group == vg.index and g.weight > .65 for g in v.groups)]
        array = np.array([list(points[i]) for i in ids])
        groups[name] = dict(count=len(ids), bounds=[array.min(0).tolist(), array.max(0).tolist()],
                            median=np.median(array, axis=0).tolist()) if ids else dict(count=0)
    ev.to_mesh_clear()
    joints = {n: list(inverse @ (rig.matrix_world @ rig.pose.bones['mixamorig:' + n].matrix).translation)
              for n in ('LeftUpLeg', 'RightUpLeg', 'Spine', 'Head', 'LeftFoot', 'RightFoot')}
    sheath = bpy.data.objects['Scabbard' if frame == 241 else 'R21 | sheathed longsword carrier']
    fittings = {o.name: dict(parent=o.parent.name if o.parent else None, bone=o.parent_bone,
                            hidden=o.hide_render, relative=[list(r) for r in inverse @ o.matrix_world])
                for o in bpy.context.scene.objects if 'Scabbard' in o.name or 'sheath' in o.name}
    rows.append(dict(file=path.name, frame=frame, body=body.name, body_matrix=[list(r) for r in body.matrix_world],
                     body_vertices=len(body.data.vertices), groups=groups, joints=joints,
                     sheath_hip=[list(r) for r in inverse @ sheath.matrix_world],
                     bone_rest=[list(r) for r in rig.data.bones['mixamorig:Hips'].matrix_local],
                     rig_matrix=[list(r) for r in rig.matrix_world], fittings=fittings))
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(rows, indent=2))
print(json.dumps(rows), flush=True)
