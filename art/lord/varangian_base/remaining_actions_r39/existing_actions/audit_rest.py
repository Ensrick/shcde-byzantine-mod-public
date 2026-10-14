"""Read-only saved rest audit; one actual mesh evaluation/BVH per phase.

Static preservation, original source-body equivalence and sealed native guards
are hard checks. Observed decorative armor overlaps are compared with the
approved entry and are not silently reclassified as either failures or success.
No scene save, pose edit, original model edit, cloth, render or game operation.
"""
import bpy
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0] = [str(REPO / 'art/tools'),
               str(REPO / 'art/lord/varangian_base/skirt_restore_r29'),
               str(REPO / 'art/lord/varangian_base/arm_reset_r26'),
               str(REPO / 'art/lord/varangian_base/carry_skirt_r28')]
import gear_kit as gk
from model_signature import signature, digest
from guard import source_guard
from clavicle_guard import check_clavicles

SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
CANDIDATE = Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/existing_actions/rest_actor_v1/Lord_R39_Current_Rest_Actor.blend')
CANDIDATE_SHA = '73cb57ca39b0d62c82bbba17bb31a60e3fe90a2986e533f97f2bcfad14bfa3f6'
META = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v1/rest.json')
RESET = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
BASE = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/calm_walk/native_probe_v2/BASELINE.json')
ACTION = 'Lord_R39_Current_Arms_Approved_Rest_Body_60Hz'
ARMS = ['Lord_R26_Rigid_Bracer_l', 'Lord_R26_Rigid_Bracer_r',
        'Lord_R30_Original_Closed_Hands', 'Lord_R30_Scale_upper_l',
        'Lord_R30_Scale_upper_r', 'Lord_R30_Scale_lower_l', 'Lord_R30_Scale_lower_r']
TORSO = ['Lord_R14_Lamellar_Torso', 'Lord_R14_Waist_Cushion', 'Lord_R14_Belt',
         'Lord_R17_Neck_and_Upper_Chest_Guard']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def mat(value):
    return [list(row) for row in value]


def rna_scalars(owner):
    values = {}
    for prop in owner.bl_rna.properties:
        key = prop.identifier
        if key in ('rna_type', 'is_valid', 'error_location', 'error_rotation', 'active', 'enabled'):
            continue
        # Read-only evaluation telemetry (e.g. modifier execution_time) is not
        # protected author input and changes whenever the depsgraph is evaluated.
        # Keep the immutable modifier/constraint type as structural identity.
        if getattr(prop, 'is_readonly', False) and key != 'type':
            continue
        value = getattr(owner, key)
        if prop.type in ('BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'):
            values[key] = list(value) if getattr(prop, 'is_array', False) else value
        elif prop.type == 'POINTER':
            values[key] = value.name if value is not None and hasattr(value, 'name') else None
    return values


def constraint_seal(rig):
    return {p.name: [rna_scalars(c) for c in p.constraints] for p in rig.pose.bones}


def drivers(owner):
    data = owner.animation_data
    if not data:
        return []
    return [dict(path=f.data_path, index=f.array_index, type=f.driver.type,
                 expression=f.driver.expression, use_self=f.driver.use_self,
                 variables=[dict(name=v.name, type=v.type,
                                 targets=[rna_scalars(t) for t in v.targets])
                            for v in f.driver.variables]) for f in data.drivers]


def state():
    value = signature()
    value['rig_rest'] = {o.name: digest([
        (b.name, b.parent.name if b.parent else None, mat(b.matrix_local),
         b.inherit_scale, b.use_inherit_rotation, b.use_deform)
        for b in o.data.bones]) for o in bpy.data.objects if o.type == 'ARMATURE'}
    value['rig_constraints'] = {o.name: constraint_seal(o)
                               for o in bpy.data.objects if o.type == 'ARMATURE'}
    value['rig_locks'] = {o.name: [(p.name, p.rotation_mode, list(p.lock_location),
                                   list(p.lock_rotation), list(p.lock_scale),
                                   p.lock_rotation_w, p.lock_rotations_4d)
                                  for p in o.pose.bones]
                          for o in bpy.data.objects if o.type == 'ARMATURE'}
    value['object_channels'] = {o.name: dict(
        parent=o.parent.name if o.parent else None, parent_type=o.parent_type,
        parent_bone=o.parent_bone, parent_inverse=mat(o.matrix_parent_inverse),
        basis=mat(o.matrix_basis), hide_render=o.hide_render,
        hide_viewport=o.hide_viewport, hidden=o.hide_get(),
        modifiers=[rna_scalars(m) for m in o.modifiers],
        constraints=[rna_scalars(c) for c in o.constraints],
        material_slots=[(s.link, s.material.name if s.material else None)
                        for s in o.material_slots])
        for o in bpy.data.objects if o.type in ('MESH', 'ARMATURE')}
    value['driver_channels'] = {o.name: drivers(o) for o in bpy.data.objects}
    # Blender's save-as can remap relative paths without changing the resolved
    # resource. Packed bytes are identity; external paths are canonicalized from
    # the currently opened native scene and their real bytes are checked.
    value['image_bindings'] = {}
    for image in bpy.data.images:
        path = Path(bpy.path.abspath(image.filepath)).resolve() if image.filepath else None
        packed = hashlib.sha256(image.packed_file.data).hexdigest() if image.packed_file else None
        value['image_bindings'][image.name] = dict(
            resolved_external_filepath=str(path) if path and not packed else None,
            external_sha256=sha(path) if path and path.is_file() and not packed else None,
            external_missing=bool(path and not path.is_file() and not packed),
            source=image.source, size=list(image.size),
            colorspace=image.colorspace_settings.name, packed_sha256=packed)
    return value


class SurfaceCache:
    """Retain one evaluated surface and one tree per object at the current pose."""
    def __init__(self):
        self.surfaces = {}
        self.trees = {}

    def surface(self, name):
        if name not in self.surfaces:
            ob = bpy.data.objects[name]
            assert not ob.hide_render and not ob.hide_viewport and not ob.hide_get(), name
            self.surfaces[name] = gk.world_mesh(ob)
        return self.surfaces[name]

    def tree(self, name):
        if name not in self.trees:
            vertices, triangles = self.surface(name)
            assert len(vertices) and len(triangles), ('Empty actual surface', name)
            self.trees[name] = BVHTree.FromPolygons(vertices.tolist(), triangles.tolist(), all_triangles=True)
        return self.trees[name]

    def overlaps(self, helmets):
        arm_trees = {name: self.tree(name) for name in ARMS}
        torso_trees = {name: self.tree(name) for name in TORSO}
        mace = self.tree('Lord_Mace')
        return dict(
            arm_torso={name: {target: len(tree.overlap(torso))
                              for target, torso in torso_trees.items()}
                       for name, tree in arm_trees.items()},
            mace_helmet={name: len(mace.overlap(self.tree(name))) for name in helmets},
            mace_neck=len(mace.overlap(torso_trees['Lord_R17_Neck_and_Upper_Chest_Guard'])))


def equipped_names():
    return sorted(o.name for o in bpy.data.objects if o.type == 'MESH'
                  and not o.hide_render and not o.hide_viewport and not o.hide_get()
                  and o.name != 'Ground')


out = Path(sys.argv[sys.argv.index('--') + 1])
out.mkdir(parents=True, exist_ok=False)
assert sha(SOURCE) == SOURCE_SHA and sha(CANDIDATE) == CANDIDATE_SHA
meta = json.loads(META.read_text(encoding='utf-8-sig'))
assert sha(meta['samples_file']) == meta['samples_sha256']
reset = json.loads(RESET.read_text(encoding='utf-8-sig'))
cal = json.loads(BASE.read_text(encoding='utf-8-sig'))
butt = np.r_[cal['actual_mace_local_butt'], 1.]
head = np.r_[cal['actual_mace_local_head'], 1.]

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(240)
bpy.context.view_layer.update()
original = state()
names = equipped_names()
helmets = [name for name in names if name.startswith('Lord_Helmet_')]
assert len(helmets) == 8 and len(names) == 40, ('Unexpected equipped source inventory', len(helmets), len(names))
original_digits = {o.name: {p.name: np.asarray(p.matrix_basis).copy()
                           for p in o.pose.bones
                           if any(word in p.name for word in ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
                   for o in bpy.data.objects
                   if o.name in ('Shared_Humanoid_CC0_Rig', 'Lord_R26_Original_Quaternius_Arm_Rig')}
original_arm = {p.name: np.asarray(p.matrix_basis).copy()
                for p in bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'].pose.bones}
source_arms = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
source_mace = bpy.data.objects['Lord_Mace']
source_grip = {side: np.asarray(source_mace.matrix_world.inverted() @ source_arms.matrix_world
                                @ source_arms.pose.bones['hand_' + side].matrix).copy()
               for side in ('l', 'r')}
source_cache = SurfaceCache()
entry_contacts = source_cache.overlaps(helmets)
source_boot, boot_tris = source_cache.surface('Varangian_Armour_BG')
sole_ids = np.flatnonzero(source_boot[:, 2] < source_boot[:, 2].min() + .012)
assert len(sole_ids) > 25
sole_entry = source_boot[sole_ids].copy()
del source_cache
write(out / 'SOURCE_ENTRY.json', dict(source_sha256=SOURCE_SHA,
      contact_counts=entry_contacts, sole_vertices=len(sole_ids), equipped=names,
      coverage='Approved current entry actual surfaces; decorative overlaps remain explicitly recorded'))

bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
scene = bpy.context.scene
scene.frame_set(240)
bpy.context.view_layer.update()
current = state()
categories = ('meshes', 'materials', 'rig_rest', 'rig_constraints', 'rig_locks',
              'object_channels', 'driver_channels', 'image_bindings')
for category in categories:
    assert current[category] == original[category], ('Changed protected category', category)
assert {name: current['actions'].get(name) for name in original['actions']} == original['actions']
assert set(current['actions']) - set(original['actions']) == {ACTION}
assert equipped_names() == names
write(out / 'ASSETS.json', dict(status='PASS independently reopened protected recorded assets',
      categories=list(categories) + ['original_actions'],
      original_action_count=len(original['actions']), new_action=ACTION,
      source_sha256=SOURCE_SHA, candidate_sha256=CANDIDATE_SHA,
      category_digests={category: digest(original[category]) for category in categories},
      limits='Exact recorded fields and writable scalar/ID-reference RNA plus structural type; evaluated read-only telemetry excluded. Does not claim every possible Blender RNA collection or universal deformation protection'))
print('## REST_SAVED_STATIC_PASS', flush=True)

body = bpy.data.objects['Shared_Humanoid_CC0_Rig']
arms = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
raw = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
mace = bpy.data.objects['Lord_Mace']
profile = json.loads(arms['R28_CLAVICLE_PROFILE'])
samples = np.load(meta['samples_file'])
rows = []
endpoint_points = {}
previous = {}
max_step = 0.
with (out / 'PHASES.jsonl').open('x', encoding='utf-8') as stream:
    for index, frame in enumerate(range(240, 421)):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        guard = source_guard(arms, raw, reset)
        check_clavicles(arms, profile)
        body_error = max(float(np.abs(np.asarray(body.pose.bones[name].matrix) - samples['pose'][index, j]).max())
                         for j, name in enumerate(meta['bones']))
        arm_error = max(float(np.abs(np.asarray(p.matrix_basis) - original_arm[p.name]).max())
                        for p in arms.pose.bones)
        assert body_error < 2e-6 and arm_error < 1e-7, ('Saved source-body/current-arm mismatch', frame, body_error, arm_error)
        for rig_name, bones in original_digits.items():
            for name, basis in bones.items():
                assert np.abs(np.asarray(bpy.data.objects[rig_name].pose.bones[name].matrix_basis) - basis).max() < 2e-6, ('Fist changed', frame, rig_name, name)
        grips = {side: float(np.abs(np.asarray(mace.matrix_world.inverted() @ arms.matrix_world
                                              @ arms.pose.bones['hand_' + side].matrix) - source_grip[side]).max())
                 for side in ('l', 'r')}
        assert max(grips.values()) < 2e-5, ('Saved actual native grasp changed', frame, grips)
        for p in body.pose.bones:
            q = p.matrix_basis.to_quaternion()
            if p.name in previous:
                change = math.degrees(q.rotation_difference(previous[p.name]).angle)
                max_step = max(max_step, min(change, 360 - change))
            previous[p.name] = q.copy()
        cache = SurfaceCache()
        contacts = cache.overlaps(helmets)
        assert max(contacts['mace_helmet'].values()) == 0, ('Saved mace crosses actual helmet', frame)
        boot, triangles = cache.surface('Varangian_Armour_BG')
        assert boot.shape == source_boot.shape and np.array_equal(triangles, boot_tris)
        sole_delta = boot[sole_ids] - sole_entry
        ends = np.array([(np.asarray(mace.matrix_world) @ point)[:3] for point in (butt, head)])
        axis = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
        cup_rows = {}
        for side in ('l', 'r'):
            cup = arms.matrix_world @ arms.pose.bones['hand_' + side].matrix
            # This audit preserves actual original full hand frames, not a
            # re-invented straight cup-center convention.
            point = np.asarray(cup)[:3, 3]
            projection = float((point - ends[0]) @ axis)
            cup_rows[side] = dict(hand_origin_along_PCA_shaft_m=projection,
                                 hand_origin_radial_to_PCA_m=float(np.linalg.norm(point - ends[0] - projection * axis)))
        row = dict(frame=frame, body_source_pose_error=body_error, current_arm_basis_error=arm_error,
                   native_grasp_matrix_error=grips, original_wrist_delta_deg=guard['wrist_delta_from_original_bind_deg'],
                   contacts=contacts,
                   arm_torso_counts_minus_approved_entry={name: {target: contacts['arm_torso'][name][target] - entry_contacts['arm_torso'][name][target]
                                                                 for target in TORSO} for name in ARMS},
                   actual_sole_baseline_displacement_max_m=float(np.linalg.norm(sole_delta, axis=1).max()),
                   actual_sole_floor_z_min_m=float(boot[sole_ids, 2].min()),
                   mace_PCA_head_world=ends[1].tolist(), mace_PCA_butt_world=ends[0].tolist(),
                   raw_hand_origins_PCA_diagnostics=cup_rows)
        if frame in (240, 420):
            endpoint_points[frame] = {name: tuple(np.asarray(value).copy() for value in cache.surface(name))
                                      for name in names}
        rows.append(row)
        stream.write(json.dumps(row) + '\n')
        stream.flush()
        del cache
        if (frame - 240) % 30 == 0:
            write(out / 'CHECKPOINT.json', dict(status='IN_PROGRESS', completed_samples=len(rows), last_frame=frame))
            print('## REST_SAVED_PHASE', frame, flush=True)
assert len(rows) == 181
loop_max = max(float(np.abs(endpoint_points[240][name][0] - endpoint_points[420][name][0]).max())
               for name in names if len(endpoint_points[240][name][0]))
assert all(np.array_equal(endpoint_points[240][name][1], endpoint_points[420][name][1]) for name in names)
write(out / 'MOTION_COMPLETE.json', dict(status='COMPLETE181 native saved samples; post-action holds pending',
      phases_sha256=sha(out / 'PHASES.jsonl'), actual_visible_mesh_loop_max_component_m=loop_max,
      observed_joint_step_deg=max_step, candidate_sha256=CANDIDATE_SHA))
holds = []
for frame in (421, 450, 540):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    source_guard(arms, raw, reset)
    check_clavicles(arms, profile)
    cache = SurfaceCache()
    errors = {name: float(np.abs(cache.surface(name)[0] - endpoint_points[420][name][0]).max())
              for name in names if len(endpoint_points[420][name][0])}
    assert max(errors.values()) < 2e-6, ('Rest final actor is not held after inclusive end', frame, errors)
    holds.append(dict(frame=frame, complete_visible_mesh_max_component_m=max(errors.values())))
    write(out / 'POST_HOLDS.json', dict(status='IN_PROGRESS', expected=[421, 450, 540], actual=holds))
    del cache
    print('## REST_SAVED_HOLD', frame, flush=True)
assert sha(SOURCE) == SOURCE_SHA and sha(CANDIDATE) == CANDIDATE_SHA
write(out / 'RESULT.json', dict(
    status='COMPLETE saved native rest protection/body/grasp checks and actual contact observations; pixels/cloth/author acceptance pending',
    source=str(SOURCE), source_sha256=SOURCE_SHA, candidate=str(CANDIDATE), candidate_sha256=CANDIDATE_SHA,
    native_range=[240, 420], fps=60, sample_count=len(rows),
    assets_sha256=sha(out / 'ASSETS.json'), phases_sha256=sha(out / 'PHASES.jsonl'),
    maximum_source_body_pose_error=max(r['body_source_pose_error'] for r in rows),
    maximum_current_arm_basis_error=max(r['current_arm_basis_error'] for r in rows),
    maximum_grasp_matrix_error=max(max(r['native_grasp_matrix_error'].values()) for r in rows),
    actual_visible_mesh_loop_max_component_m=loop_max,
    maximum_native_body_joint_step_deg=max_step, post_action_holds=holds,
    original_entry_contacts=entry_contacts,
    limitations='One actual native evaluation and BVH per used object per60Hz phase. Seven arm/hand meshes against four torso/waist/neck meshes, eight actual helmet surfaces, actual mace, and actual boot soles observed. Decorative count deltas require visual assessment; counts are not penetration depth, coplanar/containment/continuous/all-part collision or physical haft grip proof. All preserved source categories are recorded, not every Blender field. No cloth, native atlas timing, pixels or author approval.'))
print('## COMPLETE_REST_SAVED_AUDIT', out / 'RESULT.json', flush=True)
