"""Reverse approved body/equipment; bake cape forward from the mounted endpoint."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mount_cloth_r33'))
import freeze_trial
import mantle_seam
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--approved-samples', type=Path, required=True)
p.add_argument('--detail-samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--guide-weight', type=float, default=0)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
if not 0 <= a.guide_weight <= .45:
    p.error('--guide-weight must be within0..0.45')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.source) == 'a156275612588e9cbfc9fae68f7bca513c897df565ec240e9acce44cc89b2fcf'
assert sha(a.approved_samples) == '52b91e6c714edada5ddd4db05bd54c877e2cc5f0aa57b3b69d3b1c90f0b4881b'
assert sha(a.detail_samples) == 'a5af85f9ad37b9b9035d374f9455191544aee3bbaf783bbb1c7f4db46c0b8e1b'
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene = bpy.context.scene
assert scene.render.fps == 24 and scene.frame_end == 144
for obj in scene.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
    obj.hide_viewport = False
    obj.hide_set(False)
rigs = [o for o in scene.objects if o.type == 'ARMATURE']
bone_names = [(rig.name, bone.name) for rig in rigs for bone in rig.pose.bones]
root_names = [o.name for o in scene.objects]
phases = np.arange(1, 144.001, .5)
source_bones, source_roots = [], []
for phase in phases:
    scene.frame_set(int(phase), subframe=float(phase % 1))
    source_bones.append([np.array(bpy.data.objects[r].pose.bones[b].matrix_basis) for r, b in bone_names])
    source_roots.append([np.array(bpy.data.objects[n].matrix_world) for n in root_names])
print('R34_SOURCE_CAPTURED', len(phases), 'phases', flush=True)

# Copy actions rather than mutating the approved channels retained in this file.
owners = [*bpy.data.objects, *bpy.data.shape_keys]
copies, slots = {}, {}
for owner in owners:
    ad = owner.animation_data
    if ad is None:
        continue
    assert not ad.nla_tracks and not ad.drivers, 'Unsupported independent time path'
    action = ad.action
    if action is None:
        continue
    if action.name not in copies:
        derived = action.copy()
        derived.name = 'R34 reverse | ' + action.name
        for layer in derived.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        assert not fc.modifiers
                        for key in fc.keyframe_points:
                            assert key.interpolation == 'LINEAR'
                            key.co.x = 145 - key.co.x
                        fc.update()
        action.use_fake_user = True
        copies[action.name] = derived
    slot = ad.action_slot.identifier if ad.action_slot else None
    ad.action = copies[action.name]
    if slot:
        ad.action_slot = next(s for s in ad.action.slots if s.identifier == slot)
pose_error = root_error = 0.
for index, phase in enumerate(phases):
    scene.frame_set(int(phase), subframe=float(phase % 1))
    actual_bones = np.array([np.array(bpy.data.objects[r].pose.bones[b].matrix_basis) for r, b in bone_names])
    actual_roots = np.array([np.array(bpy.data.objects[n].matrix_world) for n in root_names])
    pose_error = max(pose_error, float(np.abs(actual_bones - source_bones[-1 - index]).max()))
    root_error = max(root_error, float(np.abs(actual_roots - source_roots[-1 - index]).max()))
assert pose_error < 1e-5 and root_error < 1e-5, 'Actual reverse motion drift'
np.savez_compressed(a.out / 'source_motion.npz', phases=phases,
                    bones=np.array(source_bones), roots=np.array(source_roots))
print('R34_REVERSE_PASS', pose_error, root_error, flush=True)
scene.frame_set(1)
source = bpy.data.objects['R33 isolated mantle_bound']
old_cloth = next(m for m in source.modifiers if m.type == 'CLOTH')
control = source.copy()
control.data = source.data.copy()
control.name = 'R34 native dismount cape'
scene.collection.objects.link(control)
rest = np.array([v.co[:] for v in source.data.shape_keys.key_blocks['Basis'].data])
approved = np.load(a.approved_samples)
initial = approved['raw'][-1].astype(np.float64)
assert initial.shape == rest.shape == (1353, 3)
control.animation_data_clear()
control.shape_key_clear()
for mod in list(control.modifiers):
    control.modifiers.remove(mod)
control.data.vertices.foreach_set('co', rest.astype(np.float32).ravel())
control.shape_key_add(name='Basis')
control.data.shape_keys.use_relative = False
native_receipt = Path(__file__).resolve().parents[1] / 'mount_cloth_r33/evidence/native.json'
binding_record = json.loads(native_receipt.read_text())['entry_fit']
binding = (np.array(binding_record['binding_segments']), np.array(binding_record['binding_weights']))
rig = bpy.data.objects['Templar']
inverse = np.linalg.inv(np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix))
row, col = np.arange(1353) // 41, np.arange(1353) % 41
for phase in phases:
    scene.frame_set(int(phase), subframe=float(phase % 1))
    matrix = np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix) @ inverse
    values = np.c_[initial, np.ones(len(initial))] @ matrix.T
    values = values[:, :3]
    if a.guide_weight:
        source_phase = 144 - phase
        lower = int(np.floor(source_phase))
        t = source_phase - lower
        values = approved['raw'][lower] * (1 - t) + approved['raw'][min(lower + 1, 143)] * t
        values = values.astype(np.float64)
    target = mantle_seam.hem(scene, binding)
    values += (target - values[:41])[col] * np.maximum(1 - row / 3, 0)[:, None]
    if phase == 1:
        # Preserve the exact visible mounted endpoint, including micron pin error.
        values = initial.copy()
    key = control.shape_key_add(name=f'R34 anchor {phase:.1f}')
    key.interpolation = 'KEY_LINEAR'
    key.data.foreach_set('co', values.astype(np.float32).ravel())
    control.data.shape_keys.eval_time = key.frame
    control.data.shape_keys.keyframe_insert('eval_time', frame=float(phase))
for layer in control.data.shape_keys.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for key in fc.keyframe_points:
                    key.interpolation = 'LINEAR'
control.data.shape_keys.animation_data.action.name = 'R34 native cape anchors'
cloth = control.modifiers.new('R34 forward-time native cloth', 'CLOTH')
cloth.show_viewport = cloth.show_render = False
for src, dst in ((old_cloth.settings, cloth.settings),
                 (old_cloth.collision_settings, cloth.collision_settings),
                 (old_cloth.settings.effector_weights, cloth.settings.effector_weights)):
    for prop in src.bl_rna.properties:
        if prop.is_readonly or prop.type in ('POINTER', 'COLLECTION') or prop.identifier == 'rna_type':
            continue
        setattr(dst, prop.identifier, getattr(src, prop.identifier))
cloth.settings.rest_shape_key = control.data.shape_keys.key_blocks['Basis']
cloth.settings.effector_weights.collection = old_cloth.settings.effector_weights.collection
if a.guide_weight:
    control.vertex_groups[cloth.settings.vertex_group_mass].add(list(range(82, 1353)), a.guide_weight, 'REPLACE')
collection = bpy.data.collections.new('R34 actual reversed equipped contacts')
scene.collection.children.link(collection)
for original in bpy.data.collections['R33 isolated contacts mantle_bound'].objects:
    proxy = original.copy()
    collection.objects.link(proxy)
    proxy.hide_render = True
    proxy.hide_viewport = False
    proxy.hide_set(False)
    for mod in proxy.modifiers:
        if mod.type == 'COLLISION':
            mod.show_viewport = True
cloth.collision_settings.collection = collection
assert len(collection.objects) == 35 and cloth.collision_settings.use_collision and cloth.collision_settings.use_self_collision
cache = cloth.point_cache
cache.frame_start, cache.frame_end = 1, 144
cache.use_disk_cache = False
cache.name = 'r34_dismount_forward_time'
bpy.context.view_layer.objects.active = control
scene.frame_set(1)
cloth.show_viewport = True
started = time.monotonic()
def progress(s, *unused):
    if s.frame_current % 24 == 0:
        print('R34_NATIVE_PROGRESS', s.frame_current, flush=True)
bpy.app.handlers.frame_change_post.append(progress)
with bpy.context.temp_override(object=control, active_object=control, point_cache=cache):
    bpy.ops.ptcache.bake(bake=True)
bpy.app.handlers.frame_change_post.remove(progress)
assert cache.is_baked
raw = []
for frame in range(1, 145):
    scene.frame_set(frame)
    ev = control.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    raw.append(np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices]))
    ev.to_mesh_clear()
raw = np.array(raw)
control.data.calc_loop_triangles()
faces = [tuple(t.vertices) for t in control.data.loop_triangles]
edges = np.array([e.vertices[:] for e in control.data.edges])
lengths = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
metrics = []
for frame, points in enumerate(raw, 1):
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=True)
    pairs = [(i, j) for i, j in tree.overlap(tree) if i < j and not set(faces[i]).intersection(faces[j])]
    ratio = np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1) / np.maximum(lengths, 1e-8)
    metrics.append(dict(frame=frame, maximum_edge_ratio=float(ratio.max()), bvh_self_pairs=len(pairs),
                        z_min=float(points[:, 2].min()), z_max=float(points[:, 2].max())))
np.savez_compressed(a.out / 'dismount_r34_native.npz', raw=raw.astype(np.float32))
scene['r34_motion'] = json.dumps(dict(action='dismount', approved_mount_sha256=sha(a.source),
    body_equipment='Exact reversed current R33', cloth='Fresh forward-time native bake', fps=24, frames=[1, 144]))
frozen = freeze_trial.build(scene, bpy.data.objects['R32 native standing back cape'], raw,
                            a.detail_samples, a.out, 'dismount_r34')
display = np.load(a.out / 'dismount_r34_display.npz')['display']
start_error = float(np.linalg.norm(display[0] - approved['display'][-1], axis=1).max())
report = dict(state='PROPOSED', source_sha256=sha(a.source),
    candidate_sha256=sha(a.out / frozen['scene']), approved_samples_sha256=sha(a.approved_samples),
    detail_samples_sha256=sha(a.detail_samples), candidate=frozen['scene'], garment=frozen['garment'],
    bone_names=bone_names, root_names=root_names, reversed_actions={name: copy.name for name, copy in copies.items()},
    half_frame_pose_samples=len(phases), maximum_reverse_pose_error=pose_error, maximum_reverse_root_error=root_error,
    object_collision=True, self_collision=True, actual_contacts=len(collection.objects),
    fixed_material_binding=True, first_display_join_error_m=start_error,
    free_region_goal_weight=a.guide_weight,
    guide='Approved raw cloth phases reversed as pre-bake soft spring targets' if a.guide_weight else 'Only original seam support',
    seconds_bake_analysis_and_freeze=time.monotonic() - started, native_metrics=metrics,
    post_bake_projection=False, enabled_final_physics=[],
    limitations=['Self-audit, no continuous-clearance or author verdict',
                 'Rest/cloth parameters inherited, not physically calibrated',
                 'Native simulation starts at rest velocity from approved mounted geometry'])
(a.out / 'build.json').write_text(json.dumps(report, indent=2) + '\n')
assert start_error < 1e-5, 'Approved mounted cloth join drift'
print('R34_BUILT', report['candidate_sha256'], 'join', start_error,
      'edge', max(r['maximum_edge_ratio'] for r in metrics),
      'self', max(r['bvh_self_pairs'] for r in metrics), flush=True)
