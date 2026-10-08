"""Restore cloth-mask inputs and bind native samples to exact key times."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
source_root, out = map(Path, args[:2])
out.mkdir(parents=True, exist_ok=False)
b = json.loads((source_root / 'bake.json').read_text())
source = source_root / 'foot_shield_frozen.blend'
assert hashlib.sha256(source.read_bytes()).hexdigest() == b['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
body = bpy.data.objects['Foot R1 | body']
mat = body.data.materials[0]
attribute = mat.node_tree.nodes['Attribute'].attribute_name
assert attribute == 'R14 gloves are not cloth'
assert attribute not in body.data.attributes
guard = body.data.color_attributes.new(name=attribute, type='FLOAT_COLOR', domain='CORNER')
hand_groups = {g.index for g in body.vertex_groups if 'Hand' in g.name}
hands = {v.index for v in body.data.vertices
         if sum(g.weight for g in v.groups if g.group in hand_groups) > .5}
assert hands
for loop in body.data.loops:
    value = 0 if loop.vertex_index in hands else 1
    guard.data[loop.index].color = (value, value, value, 1)
body.data.update()
timing = []
for name in b['displays']:
    obj = bpy.data.objects[name]
    keys = obj.data.shape_keys
    keys.driver_remove('eval_time')
    # Blender's generated absolute-key times accumulate float error. Use the
    # actual stored times, as in the existing forward-death native display.
    for frame, key in enumerate(keys.key_blocks):
        keys.eval_time = key.frame
        keys.keyframe_insert('eval_time', frame=frame)
    for layer in keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = 'LINEAR'
    timing.append(dict(object=name, keys=len(keys.key_blocks), exact_integer_anchors=True))
bpy.context.preferences.filepaths.save_version = 0
bpy.context.scene.frame_set(b['frames'][0])
candidate = out / 'foot_shield_frozen.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
for name in ('build.json', 'native_cloth.npz'):
    shutil.copy2(source_root / name, out / name)
b['previous_display_sha256'] = b['candidate_sha256']
b['candidate_sha256'] = hashlib.sha256(candidate.read_bytes()).hexdigest()
b['interpolation'] = 'Raw native absolute keys at actual stored times; linear, no temporal filtering'
(out / 'bake.json').write_text(json.dumps(b, indent=2))
report = dict(source_sha256=b['previous_display_sha256'], candidate_sha256=b['candidate_sha256'],
              restored_attribute=attribute, excluded_hand_vertices=len(hands),
              geometry_actions_raw_cloth_unchanged=True, timings=timing,
              scope='Material mask routing and exact native display timing only')
(out / 'display_fix.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
