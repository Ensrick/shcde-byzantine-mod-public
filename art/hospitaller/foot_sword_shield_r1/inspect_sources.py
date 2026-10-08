"""Read private fitting sources without modifying any scene."""
import hashlib
import json
import sys
from pathlib import Path

import bpy


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


args = sys.argv[sys.argv.index('--') + 1:]
out = Path(args[0])
out.mkdir(parents=True, exist_ok=True)
sources = dict(zip(('grip', 'standing', 'cosmetics'), map(Path, args[1:4])))
expected = {
    'grip': '33a90ffdae59c865b3dfb8d6999162fa5a8af2b285bde30756c778b8def84b93',
    'standing': '0225670a38d15b4764506618b2eeccde210908f0ec43acee6f32ca2d5e6ec0c0',
    'cosmetics': 'e7a82193ef3f1b672d7eb912bbe6211fdd5f874dfb33cee06212c5700e830f9e',
}
for label, path in sources.items():
    assert sha(path) == expected[label]
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    scene.frame_set(241 if label == 'standing' else 1)
    bpy.context.view_layer.update()
    rig = bpy.data.objects['Templar']
    objects = {}
    for obj in scene.objects:
        if obj.type not in ('MESH', 'EMPTY', 'ARMATURE'):
            continue
        objects[obj.name] = {
            'type': obj.type, 'visible': not obj.hide_render,
            'parent': obj.parent.name if obj.parent else None,
            'parent_bone': obj.parent_bone,
            'world': [list(r) for r in obj.matrix_world],
            'modifiers': [(m.name, m.type, m.show_viewport, m.show_render) for m in obj.modifiers],
            'materials': [m.name if m else None for m in obj.data.materials] if obj.type == 'MESH' else [],
            'vertices': len(obj.data.vertices) if obj.type == 'MESH' else 0,
            'shape_keys': [(k.name, k.value) for k in obj.data.shape_keys.key_blocks] if obj.type == 'MESH' and obj.data.shape_keys else [],
        }
    bones = {p.name: {'q': list(p.rotation_quaternion), 'loc': list(p.location),
                     'scale': list(p.scale), 'world': [list(r) for r in rig.matrix_world @ p.matrix],
                     'head': list(rig.matrix_world @ p.head), 'tail': list(rig.matrix_world @ p.tail),
                     'rest': [list(r) for r in p.bone.matrix_local]}
             for p in rig.pose.bones}
    data = dict(source_sha256=expected[label], rig_world=[list(r) for r in rig.matrix_world],
                bones=bones, objects=objects, properties={k: scene[k] for k in scene.keys()
                                                       if k in ('r12_bank', 'r18_bank')})
    (out / (label + '.json')).write_text(json.dumps(data, indent=2))
    print(label, 'visible', [n for n, o in objects.items() if o['visible']], flush=True)
