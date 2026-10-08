"""Disposable bounded native bakes; promotion needs separate complete review."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import entry_fit
import body_envelope
import back_fit
import shoulder_fit
import freeze_trial
import mantle_seam
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, default=12)
p.add_argument('--freeze-diagnostic', action='store_true')
p.add_argument('--modes', nargs='+', choices=[
    'baseline', 'no_object', 'no_object_no_wind', 'no_wind', 'static_contacts',
    'normal_response', 'scaled_mass', 'physical_scale', 'body_only',
    'body_single_sided', 'weapon_only', 'mantle_only', 'single_sided',
    'closed_body', 'closed_body_fit', 'prefit', 'prefit_clamped', 'back_fit',
    'radial_fit', 'shoulder_fit', 'shoulder_rest', 'shoulder_valid_rest',
    'valid_rest', 'mantle_sewn', 'mantle_sewn_strip', 'mantle_bound'],
    default=['baseline', 'no_object', 'no_object_no_wind', 'no_wind', 'static_contacts', 'normal_response'])
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
if not 1 <= a.frames <= 144:
    p.error('--frames must be within the protected 1..144 action')
a.out.mkdir(parents=True, exist_ok=False)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == '542c3d6013c2379154b9580740211d9eb171da2a924e4a3f66f3f611ec4010db'
assert sha(a.samples) == 'a5af85f9ad37b9b9035d374f9455191544aee3bbaf783bbb1c7f4db46c0b8e1b'
reference = dict(np.load(a.samples))['back cape::raw']


def copy_settings(src, dst):
    for prop in src.bl_rna.properties:
        if prop.is_readonly or prop.type in ('POINTER', 'COLLECTION') or prop.identifier == 'rna_type':
            continue
        setattr(dst, prop.identifier, getattr(src, prop.identifier))


rows = []
for mode in a.modes:
    bpy.ops.wm.open_mainfile(filepath=str(a.scene))
    s = bpy.context.scene
    for obj in s.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    s.frame_set(1)
    source = bpy.data.objects['R32 native standing back cape']
    old = next(m for m in source.modifiers if m.type == 'CLOTH')
    obj = source.copy()
    obj.data = source.data.copy()
    obj.name = 'R33 isolated ' + mode
    s.collection.objects.link(obj)
    obj.hide_render = True
    obj.hide_viewport = False
    obj.hide_set(False)
    for mod in list(obj.modifiers):
        obj.modifiers.remove(mod)
    cloth = obj.modifiers.new('R33 isolated native cloth', 'CLOTH')
    cloth.show_viewport = cloth.show_render = False
    copy_settings(old.settings, cloth.settings)
    copy_settings(old.collision_settings, cloth.collision_settings)
    copy_settings(old.settings.effector_weights, cloth.settings.effector_weights)
    cloth.settings.rest_shape_key = obj.data.shape_keys.key_blocks['Basis']
    cloth.settings.effector_weights.collection = old.settings.effector_weights.collection
    if mode == 'scaled_mass':
        cloth.settings.mass = .002
    if mode == 'physical_scale':
        cloth.settings.mass = .002
        cloth.settings.bending_stiffness = .003333333
        cloth.settings.bending_damping = .003333333
        cloth.settings.effector_weights.wind = .0004
    collection = bpy.data.collections.new('R33 isolated contacts ' + mode)
    s.collection.children.link(collection)
    for original in bpy.data.collections['R32 current equipped surfaces'].objects:
        if mode.startswith('closed_body') and 'transfer body and dependent drape' in original.name:
            continue
        selected = {
            'body_only': 'transfer body and dependent drape' in original.name,
            'body_single_sided': 'transfer body and dependent drape' in original.name,
            'weapon_only': 'sheathed' in original.name,
            'mantle_only': 'unchanged mantle contact' in original.name,
        }
        if mode in selected and not selected[mode]:
            continue
        proxy = original.copy()
        collection.objects.link(proxy)
        proxy.hide_render = True
        proxy.hide_viewport = False
        proxy.hide_set(False)
        if mode == 'static_contacts':
            ev = original.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = bpy.data.meshes.new_from_object(ev)
            proxy.data = mesh
            proxy.animation_data_clear()
            proxy.shape_key_clear()
            for mod in list(proxy.modifiers):
                proxy.modifiers.remove(mod)
            proxy.modifiers.new('R33 static actual surface', 'COLLISION')
        for mod in proxy.modifiers:
            if mod.type == 'COLLISION':
                mod.show_viewport = True
        if mode == 'normal_response':
            proxy.collision.use_normal = True
        if mode in ('body_single_sided', 'single_sided') and any(term in original.name for term in (
                'transfer body and dependent drape', 'Kenchoo_Body', 'sheathed', 'helmet', 'saddle', 'Naminoff_Gear')):
            proxy.collision.use_culling = True
            proxy.collision.use_normal = True
    cloth.collision_settings.collection = collection
    hulls = body_envelope.build(s, collection) if mode.startswith('closed_body') else None
    cloth.collision_settings.use_collision = mode not in ('no_object', 'no_object_no_wind')
    if mode in ('no_object_no_wind', 'no_wind'):
        cloth.settings.effector_weights.wind = 0
    fitting = None
    if mode in ('mantle_sewn', 'mantle_sewn_strip', 'mantle_bound'):
        fitting = mantle_seam.prepare(s, obj, collection, fixed_binding=mode != 'mantle_sewn')
        if mode == 'mantle_sewn_strip':
            obj.vertex_groups[cloth.settings.vertex_group_mass].add(list(range(41, 82)), 1, 'REPLACE')
            obj.vertex_groups[cloth.collision_settings.vertex_group_object_collisions].add(list(range(41, 82)), 1, 'REPLACE')
            fitting['sewn_strip_points'] = 82
            fitting['fully_free_points'] = 1271
            obj.data.update()
    if mode.startswith('prefit') or mode in ('closed_body_fit', 'back_fit', 'radial_fit', 'shoulder_fit', 'shoulder_rest', 'shoulder_valid_rest', 'physical_scale'):
        obj.data.calc_loop_triangles()
        triangles = np.array([t.vertices[:] for t in obj.data.loop_triangles])
        initial = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks[1].data])
        fitting_function = {'back_fit': back_fit.fit, 'radial_fit': back_fit.radial_fit,
                            'shoulder_fit': shoulder_fit.fit, 'shoulder_rest': shoulder_fit.fit,
                            'shoulder_valid_rest': shoulder_fit.fit, 'physical_scale': shoulder_fit.fit}.get(mode, entry_fit.fit)
        fitted, fitting = fitting_function(initial, triangles, list(collection.objects))
        if fitted is None:
            (a.out / (mode + '_stopped.json')).write_text(json.dumps(fitting, indent=2) + '\n')
            raise RuntimeError('Stop invalid initial fit')
        delta = fitted - initial
        if mode == 'shoulder_fit':
            rest = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks['Basis'].data])
            obj.data.shape_keys.key_blocks['Basis'].data.foreach_set('co', shoulder_fit.pattern(rest).astype(np.float32).ravel())
        if mode in ('shoulder_rest', 'shoulder_valid_rest', 'physical_scale'):
            rest = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks['Basis'].data])
            obj.data.shape_keys.key_blocks['Basis'].data.foreach_set('co', (rest + delta).astype(np.float32).ravel())
        rig = bpy.data.objects['Templar']
        s.frame_set(1)
        inverse = np.linalg.inv(np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix))
        for index, key in enumerate(list(obj.data.shape_keys.key_blocks)[1:]):
            frame = 1 + index * .5
            s.frame_set(int(frame), subframe=frame % 1)
            matrix = np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix) @ inverse
            values = np.array([v.co[:] for v in key.data]) + delta @ matrix[:3, :3].T
            key.data.foreach_set('co', values.astype(np.float32).ravel())
        s.frame_set(1)
        if mode == 'prefit_clamped':
            cloth.collision_settings.impulse_clamp = .5
            cloth.collision_settings.self_impulse_clamp = .5
    if mode in ('valid_rest', 'shoulder_valid_rest'):
        rest = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks['Basis'].data])
        key = obj.shape_key_add(name='R33 explicit fabric rest')
        key.data.foreach_set('co', rest.astype(np.float32).ravel())
        cloth.settings.rest_shape_key = key
        assert obj.data.shape_keys.key_blocks.find(key.name) > 0
    cache = cloth.point_cache
    cache.frame_start, cache.frame_end = 1, a.frames
    cache.use_disk_cache = False
    cache.name = 'r33_diagnostic_' + mode
    bpy.context.view_layer.objects.active = obj
    s.frame_set(1)
    cloth.show_viewport = True
    start = time.monotonic()
    def progress(scene, *unused):
        if scene.frame_current % 24 == 0:
            print('R33_NATIVE_PROGRESS', mode, scene.frame_current, flush=True)
    bpy.app.handlers.frame_change_post.append(progress)
    with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cache):
        bpy.ops.ptcache.bake(bake=True)
    bpy.app.handlers.frame_change_post.remove(progress)
    assert cache.is_baked
    raw = []
    for frame in range(1, a.frames + 1):
        s.frame_set(frame)
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        raw.append(np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices]))
        ev.to_mesh_clear()
    raw = np.array(raw)
    obj.data.calc_loop_triangles()
    faces = np.array([t.vertices[:] for t in obj.data.loop_triangles])
    edges = np.array([e.vertices[:] for e in obj.data.edges])
    rest = np.array([v.co[:] for v in obj.data.shape_keys.key_blocks['Basis'].data])
    lengths = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    phases = []
    for frame, co in enumerate(raw, 1):
        tree = BVHTree.FromPolygons(co.tolist(), faces.tolist(), all_triangles=True)
        pairs = [(i, j) for i, j in tree.overlap(tree) if i < j and not set(faces[i]).intersection(faces[j])]
        ratio = np.linalg.norm(co[edges[:, 0]] - co[edges[:, 1]], axis=1) / np.maximum(lengths, 1e-8)
        phases.append(dict(frame=frame, edge_ratio_max=float(ratio.max()), self_pairs=len(pairs),
                           z_min=float(co[:, 2].min()), z_max=float(co[:, 2].max())))
    row = dict(mode=mode, seconds=time.monotonic() - start, phases=phases,
               baseline_replay_error_m=float(np.linalg.norm(raw - reference[:a.frames], axis=2).max()),
               object_collision=cloth.collision_settings.use_collision,
               self_collision=cloth.collision_settings.use_self_collision,
               wind_response=cloth.settings.effector_weights.wind,
               entry_fit=fitting,
               collider_count=len(collection.objects),
               closed_body=hulls,
               diagnostic_only=True)
    rows.append(row)
    np.savez_compressed(a.out / (mode + '.npz'), raw=raw.astype(np.float32))
    if a.freeze_diagnostic:
        row['frozen_diagnostic'] = freeze_trial.build(s, source, raw, a.samples, a.out, mode)
    (a.out / 'experiments.json').write_text(json.dumps(dict(source_sha256=sha(a.scene), rows=rows,
        limitations=['Disabled contacts/wind are isolation experiments, never completed candidates',
                     'Bake coverage is exactly --frames; display contacts and author review are separate gates']), indent=2) + '\n')
    print('R33_EXPERIMENT', json.dumps(row), flush=True)
