"""Dump a posed key blend (ik_key.py output) for stroke.py: local bone transforms, shovel and soil world
matrices, hand world matrices relative to the shovel. Usage: blender -b KEY.blend --python dump_key.py -- OUT.json"""
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
sh = bpy.data.objects['B3_Shovel']; so = bpy.data.objects['B3_Soil_Lump']
bpy.context.view_layer.update()
M = lambda m: [list(r) for r in m]
d = {'basis': {b.name: M(b.matrix_basis) for b in rig.pose.bones}, 'shovel': M(sh.matrix_world), 'soil': M(so.matrix_world),
     'soil_on': not so.hide_render,
     'hand_rel': {s: M(sh.matrix_world.inverted() @ rig.matrix_world @ rig.pose.bones['hand_' + s].matrix) for s in 'lr'},
     'tip': list(sh.matrix_world @ Vector((0, 0, 1.3)))}
open(out, 'w').write(json.dumps(d))
print('DUMPED', out)
