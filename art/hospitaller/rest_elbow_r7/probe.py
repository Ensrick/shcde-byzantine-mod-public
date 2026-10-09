"""Read-only native arm axes and effective constraint inventory."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    rig = bpy.data.objects['Templar']
    bpy.context.scene.frame_set(270)
    rows = {}
    for name in ('RightShoulder', 'RightArm', 'RightForeArm', 'RightHand',
                 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand'):
        bone = rig.pose.bones['mixamorig:' + name]
        values = {}
        for prop in bone.bl_rna.properties:
            if prop.identifier.startswith(('ik_', 'lock_ik', 'use_ik', 'lock_rotation')):
                value = getattr(bone, prop.identifier)
                values[prop.identifier] = list(value) if hasattr(value, '__len__') and not isinstance(value, str) else value
        constraints = []
        for constraint in bone.constraints:
            row = {}
            for prop in constraint.bl_rna.properties:
                if prop.type in ('BOOLEAN', 'INT', 'FLOAT', 'ENUM', 'STRING') and not prop.is_readonly:
                    value = getattr(constraint, prop.identifier)
                    row[prop.identifier] = list(value) if getattr(prop, 'is_array', False) else value
            row['type'] = constraint.type
            constraints.append(row)
        rows[name] = dict(quaternion=list(bone.rotation_quaternion),
            local_euler_xyz_degrees=[math.degrees(v) for v in bone.rotation_quaternion.to_euler('XYZ')],
            pose_matrix=[list(v) for v in bone.matrix], rest_matrix=[list(v) for v in bone.bone.matrix_local],
            head=list(rig.matrix_world @ bone.head), tail=list(rig.matrix_world @ bone.tail),
            rotation_mode=bone.rotation_mode, constraints=constraints, ik_properties=values)
    actions = sorted(a.name for a in bpy.data.actions)
    props = {o.name: dict(matrix=[list(r) for r in o.matrix_world], parent=o.parent.name if o.parent else None,
                         modifiers=[dict(type=m.type,name=m.name) for m in o.modifiers],
                         action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
             for o in bpy.data.objects if o.name.startswith('Foot R6 |')}
    result = dict(source_sha256=hashlib.file_digest(args.source.open('rb'), 'sha256').hexdigest(),props=props,
        current_action=rig.animation_data.action.name, rig_constraints=[c.type for c in rig.constraints],
        pose_constraint_count=sum(len(b.constraints) for b in rig.pose.bones), bones=rows, actions=actions)
    (args.out / 'probe.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
