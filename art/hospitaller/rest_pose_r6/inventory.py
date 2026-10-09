"""Read-only native rig, cloth and held-geometry inventory for the relaxed rest pose."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    bones = {b.name: dict(head=list(rig.matrix_world @ b.head), tail=list(rig.matrix_world @ b.tail),
                          q=list(b.rotation_quaternion), rotation_mode=b.rotation_mode,
                          world=[list(r) for r in rig.matrix_world @ b.matrix],
                          constraints=[dict(type=c.type, mute=c.mute) for c in b.constraints])
             for b in rig.pose.bones if any(word in b.name for word in ['Hips', 'Spine', 'Head', 'Neck', 'Shoulder', 'Arm', 'Hand', 'Foot'])
             and ('Hand' not in b.name or b.name.endswith('Hand'))}
    objects = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or not (not obj.hide_render or obj.name in ['Foot R1 | cloak', 'Foot R1 | mantle']):
            continue
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        points = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        evaluated.to_mesh_clear()
        objects[obj.name] = dict(vertices=len(obj.data.vertices), parent=obj.parent.name if obj.parent else None,
             world=[list(r) for r in obj.matrix_world], visible=not obj.hide_render,
             bounds=[[min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]],
             shape_keys=list(obj.data.shape_keys.key_blocks.keys()) if obj.data.shape_keys else [],
             vertex_groups=[g.name for g in obj.vertex_groups],
             modifiers=[dict(name=m.name, type=m.type, active=m.show_viewport,
                 armature=m.object.name if m.type == 'ARMATURE' and m.object else None,
                 pins=m.settings.vertex_group_mass if m.type == 'CLOTH' else None,
                 pin_stiffness=m.settings.pin_stiffness if m.type == 'CLOTH' else None)
                 for m in obj.modifiers])
    result = dict(source_sha256=hashlib.file_digest(args.source.open('rb'), 'sha256').hexdigest(),
                  frame=270, rig_action=rig.animation_data.action.name, bones=bones, objects=objects)
    (args.out / 'inventory.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(source_sha256=result['source_sha256'], bones=bones,
        objects={n: {k: v for k,v in o.items() if k not in ['shape_keys', 'vertex_groups', 'world']} for n,o in objects.items()})), flush=True)


if __name__ == '__main__':
    main()
