"""Bake a short shielded thrust on its approved, unchanged action clock."""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in (
    'combat_ready_slash_r17', 'run_cloth_r26')]
from common_r17 import fit, frame, prior, sha
from geometry import bounds_disjoint
from feedback import self_pairs

SOURCE_SHA = '8cdaa32ca45b73bde9d4396b5f4c804690b83897118c0c78cf6bdb504db3de54'
START, END, WARMUP = 121, 193, 36
ROLES = ('mantle', 'cloak')
GARMENT_UV_REFERENCES = {'mantle': 'R23 | frozen native mantle', 'cloak': 'R21 | frozen native cloak'}


def dump(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def physics_off(scene):
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False


def show(obj, enabled):
    obj.hide_viewport = obj.hide_render = not enabled
    obj.hide_set(not enabled)


def coordinates(obj):
    values = np.empty(len(obj.data.vertices)*3, np.float32)
    obj.data.vertices.foreach_get('co', values)
    return values.reshape(-1, 3)


def restore_uv(mesh, reference):
    """Transfer named UVs by vertex across the cloth triangulation."""
    assert len(mesh.vertices) == len(reference.vertices)
    current = np.asarray([list(v.uv) for v in mesh.uv_layers.active.data])
    vertex_indices = np.array([loop.vertex_index for loop in mesh.loops])
    restored = {}
    for source_uv in reference.uv_layers:
        by_vertex = {}
        for loop, point in zip(reference.loops, source_uv.data, strict=True):
            first = by_vertex.setdefault(loop.vertex_index, tuple(point.uv))
            assert np.max(np.abs(np.asarray(first) - point.uv)) < 2e-6
        assert len(by_vertex) == len(mesh.vertices)
        uv = np.asarray([by_vertex[index] for index in vertex_indices], dtype=np.float32)
        if source_uv.name == 'Tabard cloth UV':
            assert np.max(np.abs(uv - current)) < 2e-6, 'Garment vertex correspondence differs'
            layer = mesh.uv_layers.active
            layer.name = source_uv.name
        else:
            layer = mesh.uv_layers.new(name=source_uv.name, do_init=False)
        layer.data.foreach_set('uv', uv.ravel())
        restored[layer.name] = [uv.min(axis=0).tolist(), uv.max(axis=0).tolist()]
    required = {node.uv_map for mat in mesh.materials for node in mat.node_tree.nodes
                if node.type == 'UVMAP' and node.uv_map}
    assert required <= restored.keys(), required
    return restored


def freeze(obj, samples, first, step=1):
    for mod in list(obj.modifiers):
        if mod.type == 'CLOTH':
            obj.modifiers.remove(mod)
    obj.shape_key_add(name='Basis')
    keys = obj.data.shape_keys
    keys.use_relative = False
    for index, sample in enumerate(samples):
        key = obj.shape_key_add(name=f'Baked {index:03d}')
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', sample.ravel())
        keys.eval_time = key.frame
        keys.keyframe_insert(data_path='eval_time', frame=first + step*index)
    action = keys.animation_data.action
    action.name = obj.name + ' playback'
    for curve in prior.ac.channelbag(action, keys.animation_data.action_slot).fcurves:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'


def collision(obj, outer):
    mod = next((m for m in obj.modifiers if m.type == 'COLLISION'), None)
    if mod is None:
        mod = obj.modifiers.new('R39 cloth contact', 'COLLISION')
    mod.show_viewport = True
    obj.collision.thickness_outer = outer
    obj.collision.thickness_inner = .003
    obj.collision.cloth_friction = .2
    obj.collision.use_culling = False
    obj.collision.use_normal = False


def garment(scene, rig, role, pattern, register, material, contacts, effects, trial):
    mesh = bpy.data.meshes.new('R39 ' + role)
    points = [register @ Vector(p) for p in pattern['vertices']]
    if role == 'cloak':
        # Dress the free panel behind the arms, leaving the sewn collar fixed.
        width = {'A': .33, 'B': .70, 'C': .51}[trial]
        for i, point in enumerate(points):
            height = min(1., max(0., (i // 41 - 1) / 9))
            point.y += width * height
            if trial == 'B':
                point.x *= 1-.28*height
            if trial == 'C' and i // 41 > 1:
                edge = min(1., max(0., (-point.x-.32)/.64))
                point.y += .38*edge*height
                point.x += .18*edge*height
    if role == 'mantle' and trial == 'B':
        for point in points:
            # Free the sword-side upper arm by raising the outer shoulder hem.
            lateral = min(1., max(0., (-point.x-.43)/.55))
            lower = min(1., max(0., (3.94-point.z)/.70))
            point.z += .36*lateral*lower + .055 * min(1., max(0., (point.z-3.4)/.65))
    mesh.from_pydata(points, [], pattern['faces'])
    mesh.update()
    uv = mesh.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.asarray(pattern['uv'], dtype=np.float32).ravel())
    mesh.materials.append(material)
    restore_uv(mesh, bpy.data.objects[GARMENT_UV_REFERENCES[role]].data)
    mesh.polygons.foreach_set('use_smooth', [True]*len(mesh.polygons))
    obj = bpy.data.objects.new('R39 | ' + role, mesh)
    scene.collection.objects.link(obj)
    attachment = obj.constraints.new('CHILD_OF')
    attachment.target = rig
    attachment.subtarget = 'mixamorig:Spine2'
    attachment.inverse_matrix = fit.world(rig, rig.pose.bones[attachment.subtarget]).inverted()
    pin = obj.vertex_groups.new(name='Collar and clasp')
    hard = []
    for index, weight in pattern['pin'].items():
        pin.add([int(index)], weight, 'REPLACE')
        if weight >= .999:
            hard.append(int(index))
    if role == 'cloak' and trial == 'C':
        # Softly guide the upper, sword-side edge behind the arm. The lower
        # cloth stays free and the actual collar keeps its original hard pins.
        for index, point in enumerate(points):
            row = index//41
            if 2 <= row <= 15 and point.x < -.37:
                across = min(1., (-point.x-.37)/.50)
                along = min(1., row/4, (16-row)/6)
                weight = max(pattern['pin'].get(str(index), 0.), .62*across*along)
                pin.add([index], weight, 'REPLACE')
    exclude = obj.vertex_groups.new(name='Hard-sewn edge')
    exclude.add(hard, 1., 'REPLACE')
    cloth = obj.modifiers.new('R39 native cloth', 'CLOTH')
    for prop, value in pattern['settings'].items():
        setattr(cloth.settings, prop, value)
    cloth.settings.quality = 18 if trial == 'B' else 12
    cloth.settings.vertex_group_mass = pin.name
    cloth.settings.effector_weights.collection = effects
    cloth.settings.effector_weights.turbulence = 0
    cloth.settings.air_damping = max(3, cloth.settings.air_damping)
    settings = cloth.collision_settings
    settings.collection = contacts
    settings.use_collision = settings.use_self_collision = True
    settings.collision_quality = 12 if trial == 'B' else 6
    settings.vertex_group_object_collisions = exclude.name
    settings.distance_min = max(.016 if trial == 'B' else .008, pattern['native_distance'])
    settings.self_distance_min = max(.004, pattern['self_distance'])
    cache = cloth.point_cache
    cache.frame_start, cache.frame_end, cache.frame_step = START-WARMUP, END, 1
    cache.use_disk_cache = False
    return obj, cloth, len(hard)


def audit(scene, source_objects, garments, first, last, step):
    rows = []
    for phase in np.arange(first, last + .01, step):
        frame(float(phase))
        targets = {o.name: fit.evaluated(o) for o in source_objects}
        surfaces = {role: fit.evaluated(obj) for role, obj in garments.items()}
        row = dict(phase=float(phase), layers=len(fit.crossings(*surfaces['mantle'], *surfaces['cloak'])))
        for role, surface in surfaces.items():
            row[role] = dict(self_pairs=len(self_pairs(*surface)), contacts={
                name: len(fit.crossings(*surface, *target)) for name, target in targets.items()
                if not bounds_disjoint(surface[0], target[0])})
        rows.append(row)
    return rows


def main(shape=None, headwind=6):
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--seed', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--trial', choices=('A', 'B', 'C'), default='A')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(a.source) == SOURCE_SHA
    seed = json.loads(a.seed.read_text(encoding='utf-8'))
    a.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['Templar']
    action = rig.animation_data.action
    assert scene.frame_start == START and scene.frame_end == END and scene.render.fps == 30
    physics_off(scene)
    source_objects = []
    materials = {role: bpy.data.objects[name].data.materials[0] for role,name in (
        ('mantle', 'R23 | frozen native mantle'), ('cloak', 'R21 | frozen native cloak'))}
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        if any(word in obj.name.lower() for word in ('cape', 'mantle', 'cloak')):
            show(obj, False)
        elif not obj.hide_render:
            show(obj, True)
            source_objects.append(obj)
    assert len(source_objects) == 17
    mounts = [rig, *source_objects]
    source_phases = np.arange(START, END+.01, .5)

    def pose():
        return np.array([np.array(o.matrix_world) for o in mounts] +
                        [np.array(rig.matrix_world @ b.matrix) for b in rig.pose.bones])

    before = []
    for phase in source_phases:
        frame(float(phase))
        before.append(pose())
    frame(START)
    reference = fit.world(rig, rig.pose.bones['mixamorig:Spine2'])
    register = reference @ Matrix(seed['chest']).inverted()
    scene.frame_start = START-WARMUP
    frame(scene.frame_start)
    assert np.max(np.abs(pose()-before[0])) < 2e-6, 'Source action has motion during intended settling hold'
    contacts = bpy.data.collections.new('R39 actual body and equipment')
    effects = bpy.data.collections.new('R39 headwind only')
    for collection in (contacts, effects):
        scene.collection.children.link(collection)
    for obj in source_objects:
        contacts.objects.link(obj)
        collision(obj, .012 if obj.name in ('Helmet', 'Foot R1 | body') else .006)
    if a.trial == 'B':
        for obj in scene.objects:
            if obj.type != 'MESH' or not obj.name.startswith('Foot R1 | closed skin '):
                continue
            if not any(name in obj.parent_bone for name in ('Arm', 'Hand', 'Spine', 'Shoulder')):
                continue
            contacts.objects.link(obj)
            obj.hide_viewport = False
            obj.hide_set(False)
            collision(obj, .009)
            obj.collision.use_normal = obj.collision.use_culling = True
    bpy.ops.object.effector_add(type='WIND', location=(0,-6,2))
    wind = bpy.context.object
    for collection in list(wind.users_collection):
        collection.objects.unlink(wind)
    effects.objects.link(wind)
    wind.name = 'R39 steady headwind'
    wind.field.strength, wind.field.noise, wind.field.flow = headwind, 0, 1
    wind.rotation_euler = Vector((0,1,.02)).to_track_quat('Z','Y').to_euler()
    wind.hide_render = True
    displays, output, records = {}, {}, []
    native = {}
    for role in ROLES:
        frame(scene.frame_start)
        pattern = seed['garments'][role]
        obj, cloth, hard = garment(scene, rig, role, pattern, register, materials[role], contacts, effects, a.trial)
        frame(scene.frame_start)
        stamp = time.monotonic()
        print('NATIVE BAKE START', role, len(obj.data.vertices), flush=True)
        with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):
            bpy.ops.ptcache.bake(bake=True)
        assert cloth.point_cache.is_baked
        samples = []
        for i in range(scene.frame_start, END+1):
            frame(i)
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            samples.append(coordinates(evaluated))
        samples = np.array(samples, dtype=np.float32)
        assert np.isfinite(samples).all() and np.abs(samples).max()<12
        if shape:
            native[role] = samples[WARMUP:].copy()
            samples[WARMUP:] = shape(role, obj, native[role])
        freeze(obj, samples, scene.frame_start)
        output[role] = samples[WARMUP:]
        displays[role] = obj
        records.append(dict(role=role, display=obj.name, hard_pins=hard, vertices=len(obj.data.vertices),
                            seconds=time.monotonic()-stamp))
        print('NATIVE BAKE CAPTURED', records[-1], flush=True)
        if role == 'mantle':
            contacts.objects.link(obj)
            collision(obj, .01)
    physics_off(scene)
    scene.frame_start = START
    np.savez_compressed(a.out/'native_cloth.npz', **output)
    if shape:
        np.savez_compressed(a.out/'simulation_cloth.npz', **native)
    maximum_error = 0.
    for phase, original in zip(source_phases, before):
        frame(float(phase))
        maximum_error = max(maximum_error, float(np.max(np.abs(pose()-original))))
    assert maximum_error < 2e-6 and rig.animation_data.action == action
    rows = audit(scene, source_objects, displays, START, END, .5)
    dump(a.out/'contacts.json', rows)
    for record in records:
        role = record['role']
        obj = displays[role]
        for index, sample in enumerate(output[role]):
            frame(START + index)
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            assert np.max(np.abs(coordinates(evaluated)-sample)) < 2e-6
        for settings in seed['garments'][role]['solidify']:
            mod = obj.modifiers.new('Cloth thickness', 'SOLIDIFY')
            mod.thickness, mod.offset = settings['thickness'], settings['offset']
    frame(START)
    bpy.context.preferences.filepaths.save_version = 0
    # Keep the output under the workspace; preserve the immutable D: input.
    save = a.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(save), compress=True)
    dump(a.out/'bake.json', dict(candidate_sha256=sha(save), source_sha256=SOURCE_SHA,
        seed_sha256=sha(a.seed), action=action.name, trial=a.trial, start=START, end=END, fps=30,
        garments=records, wind_strength=headwind, wind_noise=0, live_physics=False,
        source_pose_max_error=maximum_error, checked_source_phases=len(source_phases),
        checked_unthickened_phases=len(rows), raw_samples_sha256=sha(a.out/'native_cloth.npz'),
        work='Native mantle bake, then native cloak against the frozen mantle; 36 settling frames.',
        **(dict(simulation_sha256=sha(a.out/'simulation_cloth.npz'),
                cloth_shaping='Applied to native samples before final frozen playback') if shape else {})))
    print('FROZEN THRUST READY', str(save), flush=True)


if __name__ == '__main__':
    main()
