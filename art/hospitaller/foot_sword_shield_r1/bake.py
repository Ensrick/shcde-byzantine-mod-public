"""Fresh forward native garment simulation, frozen into deterministic playback."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
root = Path(args[0])
r = json.loads((root / 'build.json').read_text())
source = root / 'foot_shield_prepared.blend'
assert hashlib.sha256(source.read_bytes()).hexdigest() == r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
start, end = r['frames']
scene.frame_start, scene.frame_end = 1, end
contacts = bpy.data.collections['Foot R1 | isolated garment contacts']
colliders = [bpy.data.objects[n] for n in
             [*([r['body']] if not r.get('prebake_fit') else []), r['short_sheath'], 'Helmet',
              *[g['object'] for g in r['gear'] if 'return' not in g['object']]]]
for obj in contacts.objects:
    for mod in obj.modifiers:
        if mod.type == 'COLLISION':
            mod.show_viewport = mod.show_render = True
for obj in colliders:
    if obj.name not in contacts.objects:
        contacts.objects.link(obj)
    collision = next((m for m in obj.modifiers if m.type == 'COLLISION'), None)
    if collision is None:
        collision = obj.modifiers.new('Foot R1 | actual equipped surface', 'COLLISION')
    collision.show_viewport = collision.show_render = True
    obj.collision.thickness_outer = .012
    obj.collision.cloth_friction = .8
effectors = bpy.data.collections.new('Foot R1 | headwind only')
scene.collection.children.link(effectors)
bpy.ops.object.effector_add(type='WIND', location=(0, -6, 2))
wind = bpy.context.object
wind.name = 'Foot R1 | smooth headwind'
for collection in list(wind.users_collection):
    collection.objects.unlink(wind)
effectors.objects.link(wind)
wind.rotation_euler = Vector((0, 1, .06)).normalized().to_track_quat('Z', 'Y').to_euler()
wind.field.strength = 50
wind.field.noise = 0
wind.field.flow = 1
wind.hide_render = True


def frozen_display(obj, states):
    mesh = obj.data.copy()
    obj_copy = bpy.data.objects.new(obj.name + ' | frozen native display', mesh)
    scene.collection.objects.link(obj_copy)
    obj_copy.parent, obj_copy.parent_type, obj_copy.parent_bone = obj.parent, obj.parent_type, obj.parent_bone
    obj_copy.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
    obj_copy.matrix_basis = obj.matrix_basis.copy()
    for i, coords in enumerate([np.array([tuple(v.co) for v in mesh.vertices]), *states]):
        key = obj_copy.shape_key_add(name='Basis' if i == 0 else f'Native cloth {i:04d}')
        obj_copy.data.shape_keys.use_relative = False
        key.data.foreach_set('co', coords.astype(np.float32).ravel())
        key.interpolation = 'KEY_LINEAR'
    obj_copy.data.shape_keys.driver_add('eval_time').driver.expression = f'min(max(frame,1),{end})*10'
    for modifier in obj.modifiers:
        if modifier.type not in ('SMOOTH', 'SUBSURF', 'SOLIDIFY'):
            continue
        new = obj_copy.modifiers.new(modifier.name, modifier.type)
        for field in ('factor', 'iterations', 'vertex_group', 'levels', 'render_levels',
                      'thickness', 'offset', 'use_even_offset', 'subdivision_type'):
            if hasattr(modifier, field):
                setattr(new, field, getattr(modifier, field))
    obj.hide_render = True
    obj.hide_set(True)
    return obj_copy


candidate = root / 'foot_shield_native.blend'
arrays, metrics, displays = {}, {}, []
bpy.context.preferences.filepaths.save_version = 0
for name in r['garments']:
    obj = bpy.data.objects[name]
    obj.hide_set(False)
    cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
    cloth.collision_settings.collection = contacts
    cloth.settings.effector_weights.collection = effectors
    cloth.settings.effector_weights.wind = 1
    cloth.settings.effector_weights.turbulence = 0
    cloth.show_viewport = cloth.show_render = True
    cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, end
    cloth.point_cache.use_disk_cache = True
    cloth.point_cache.name = 'foot_shield_r1_' + ('mantle' if 'mantle' in name else 'cloak')
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
    bpy.context.view_layer.objects.active = obj
    print('BAKE_START', name, 'frames', end, flush=True)
    with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
        bpy.ops.ptcache.bake(bake=True)
    assert cloth.point_cache.is_baked
    after = [m for m in obj.modifiers if m.type in ('SMOOTH', 'SUBSURF', 'SOLIDIFY')]
    for mod in after:
        mod.show_viewport = False
    states = []
    for frame in range(1, end + 1):
        scene.frame_set(frame)
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        coords = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float32)
        ev.to_mesh_clear()
        assert coords.shape == (len(obj.data.vertices), 3) and np.isfinite(coords).all()
        assert np.abs(coords).max() < 10, 'Exploded native garment'
        states.append(coords)
    for mod in after:
        mod.show_viewport = True
    arrays[name] = np.array(states)
    metrics[name] = dict(vertices=len(states[0]), native_frames=len(states),
                         maximum_local_step=float(np.linalg.norm(np.diff(arrays[name], axis=0), axis=2).max()),
                         loop_endpoint_local_delta=float(np.linalg.norm(states[start - 1] - states[end - 1], axis=1).max()),
                         live_collision=True, native_solver=True, postfilter=False)
    display = frozen_display(obj, states)
    displays.append(display.name)
    cloth.show_viewport = cloth.show_render = False
    if 'mantle' in name:
        contacts.objects.link(display)
        display.modifiers.new('Foot R1 | cape against freshly baked mantle', 'COLLISION')
        display.collision.thickness_outer = .012
        display.collision.cloth_friction = .8
    print('BAKE_COMPLETE', name, json.dumps(metrics[name]), flush=True)
np.savez_compressed(root / 'native_cloth.npz', **arrays)
for obj in scene.objects:
    for modifier in obj.modifiers:
        if modifier.type in ('CLOTH', 'COLLISION'):
            modifier.show_viewport = modifier.show_render = False
scene.frame_start, scene.frame_end = start, end
scene.frame_set(start)
frozen = root / 'foot_shield_frozen.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(frozen), compress=True)
report = dict(state='PROPOSED native garment ready loop; full geometry/visual review pending',
              prepared_sha256=r['candidate_sha256'], candidate_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),
              frames=r['frames'], fps=30, displays=displays, metrics=metrics,
    wind=dict(direction=[0, 1, .06], strength=50, noise=0, isolated=True),
              final_live_physics_modifiers=0, interpolation='Native absolute shape keys, linear; no projection, blending or smoothing of time samples')
(root / 'bake.json').write_text(json.dumps(report, indent=2))
print('FROZEN_NATIVE_READY', frozen, report['candidate_sha256'], flush=True)
