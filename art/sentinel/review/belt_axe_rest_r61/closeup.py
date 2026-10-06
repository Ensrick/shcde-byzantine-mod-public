"""Before / after close-ups at the belt, relaxed idle R39: R60's hang (12 cm below R58) and R61's
(4 cm below R58, 2 cm in). Same camera for both, aimed at R58's axe head.

  blender -b -t 2 --python-exit-code 1 --python closeup.py
"""
import importlib.util, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r61m', HERE / 'r61.py')
r61 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r61)
r60, r59 = r61.r60, r61.r59
belt, r58, a, root = r60.belt, r60.r58, r60.a, r60.root
import bpy
from mathutils import Vector, Matrix
OUT = r61.OUT
sen = belt.setup()
sen.tt.rotation_euler.z = 0
holder, fit = r58.holder_for(sen)
p = belt.play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
sen.rig.animation_data.action = None
w58, _ = holder.world()
inward = r60.inward_dir(sen, w58)
target_local = belt.tt_local(sen, w58) @ Vector((0, 0, 0.30))
placements = {'r60': r59.lowered(w58, 0.12), 'r61': Matrix.Translation(inward * r61.SHIFT) @ r59.lowered(w58, r61.DROP)}
ob = belt.belt_object(sen)
f = a.frame(sen, p, 'walk', 0)
f['phase'] = 1
sc = bpy.context.scene
for key, w in placements.items():
    m = belt.tt_local(sen, w)
    for name, angle in (('front', 0), ('quarter', 45)):
        root.old.show(sen, f)
        ob.matrix_basis = m
        sen.tt.rotation_euler.z = math.radians(angle)
        bpy.context.view_layer.update()
        tgt = sen.tt.matrix_world @ target_local
        sc.render.resolution_x, sc.render.resolution_y = 500, 500
        cam = bpy.data.objects['Sentinel_Body_Review_Camera']
        sc.camera = cam
        cam.data.ortho_scale = 0.7
        cam.location = tgt + Vector((0, -6, 1.2))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        sc.render.filepath = str(OUT / f'close_{key}_{name}.png')
        bpy.ops.render.render(write_still=True)
        print('R61 CLOSE', key, name, flush=True)
