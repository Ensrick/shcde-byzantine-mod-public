"""Fresh saved R32 radially fitted source-arm elbow patch audit. Never saves a .blend.

Root freezes PLAN.json and PLAN_AUTHORITY.json before dispatch. This recipe
first freezes extra modifier controls from the exact R31 source, then opens the
independently pinned saved candidate. Exact source subsets independently define
source authority. Every native array is persisted for independent join review.
"""
import bpy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN = REPO/'art/lord/varangian_base/elbow_fit_r32/audit_preservation'
SOURCE = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend')
SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
BASELINE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
BASELINE_RECEIPT_SHA = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'
sys.path[:0] = [str(OWN), str(REPO/'art/lord/varangian_base/donor_arms_r30'),
               str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
               str(REPO/'art/lord/varangian_base/arm_reset_r26'),
               str(REPO/'art/lord/varangian_base/carry_skirt_r28'), str(REPO/'art/tools')]
from stable_signature import signature
from protected_skirt import snapshot
from guard import source_guard
from clavicle_guard import check_clavicles
import gear_kit as gk
import elbow_guard as eg
import modifier_metadata_v2 as mm
import fitted_addition_guard as ag
import radial_profile as rp

SUPPLEMENT = REPO/'art/lord/varangian_base/waist_connection_r31/audit_preservation/scoped_guard.py'
spec = importlib.util.spec_from_file_location('r31_frozen_supplemental_capture', SUPPLEMENT)
supplement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supplement)


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')


def visibility(o):
    return {'hidden': o.hide_get(), 'hide_viewport': o.hide_viewport, 'hide_render': o.hide_render}


def rig_rest_metadata():
    return {o.name: {'data_name': o.data.name, 'bones': {
        b.name: {'head_local': list(b.head_local), 'tail_local': list(b.tail_local),
                 'length': b.length, 'use_connect': b.use_connect,
                 'bbone_segments': b.bbone_segments, 'parent': b.parent.name if b.parent else None}
        for b in o.data.bones}} for o in bpy.data.objects if o.type == 'ARMATURE'}


def object_snapshots(names, current_signature):
    objects = {}
    for index, name in enumerate(names):
        obj = bpy.data.objects[name]
        eg.require(obj.type == 'MESH' and len(obj.data.vertices) > 0, (name, 'Missing mesh'))
        mesh = obj.data
        mesh.calc_loop_triangles()
        source_ids = {a.name: [int(d.value) for d in a.data] for a in mesh.attributes
                      if a.data_type == 'INT' and (
                          (a.domain == 'POINT' and (a.name.startswith('R30_original_source_vertex')
                           or a.name == 'R32_original_arm_source_vertex'))
                          or (a.domain == 'FACE' and a.name == 'R32_original_arm_source_face'))}
        objects[name] = {'index': index, 'mesh_name': mesh.name, 'state': snapshot(obj),
                         'triangles': [list(t.vertices) for t in mesh.loop_triangles],
                         'edges': [list(e.vertices) for e in mesh.edges],
                         'face_material_indices': [p.material_index for p in mesh.polygons],
                         'matrix_world': [list(r) for r in obj.matrix_world],
                         'visibility': visibility(obj), 'source_id_attributes': source_ids,
                         'source_id_convention': (ag.SOURCE_ID_CONVENTION if name.startswith('Lord_R32_Elbow_Underlay_') else 'Stored R30_original_source_vertex value minus one is donor/original source vertex ID'),
                         'modifiers': current_signature['bindings'][name]['modifiers']}
    return objects


def check_modifiers(candidate, source, plan):
    return ag.check_modifiers(candidate, source, plan)


# Three positional arguments after --: fresh external output, root plan, authority.
args = sys.argv[sys.argv.index('--') + 1:]
eg.require(len(args) == 3, 'Expected absolute OUTPUT PLAN.json PLAN_AUTHORITY.json paths')
out, plan_path, authority_path = map(Path, args)
eg.require(all(p.is_absolute() for p in [out, plan_path, authority_path]), 'Audit paths must be absolute')
authority_sha = eg.file_sha(authority_path)
authority = json.loads(authority_path.read_text())
required_authority = {'mode', 'source_sha256', 'baseline_receipt_sha256', 'plan_file_sha256',
                      'plan_digest_sha256', 'candidate_path', 'candidate_sha256',
                      'capture_recipe_sha256', 'dependencies'}
eg.require(set(authority) == required_authority, 'Missing/unknown authority field')
eg.require(authority['mode'] == 'TWO_SOURCE_ARM_ELBOW_PATCHES_RADIAL_0_72_ONLY', 'Wrong selected scope')
eg.require(authority['source_sha256'] == SOURCE_SHA
           and authority['baseline_receipt_sha256'] == BASELINE_RECEIPT_SHA, 'Wrong source/baseline')
eg.require(eg.file_sha(SOURCE) == SOURCE_SHA, 'Immutable R31 source bytes differ')
eg.require(eg.file_sha(plan_path) == authority['plan_file_sha256'], 'Root PLAN.json bytes changed')
# Root may execute this file via a checked wrapper's exec(compile(...)).
# __file__ then belongs to that wrapper, so pin the actual owned recipe path.
recipe_path = OWN/'capture_fitted_addition_v2.py'
eg.require(eg.file_sha(recipe_path) == authority['capture_recipe_sha256'], 'Audit recipe changed after freeze')
baseline = eg.load_baseline(BASELINE, BASELINE_RECEIPT_SHA)
profile = json.loads((OWN/'RADIAL_PROFILE.json').read_text())
rp.validate_profile(profile, baseline)
plan = ag.check_plan(json.loads(plan_path.read_text()), authority['plan_digest_sha256'], baseline, profile)
eg.require(bool(plan['objects']), 'No selected elbow fitting plan')
candidate_path = Path(authority['candidate_path'])
eg.require(candidate_path.is_absolute() and candidate_path != SOURCE, 'Candidate must be separate from source')
eg.require(eg.file_sha(candidate_path) == authority['candidate_sha256'], 'Saved candidate SHA changed')
deps = dict(baseline['receipt']['dependencies'])
for file in ['elbow_guard.py', 'addition_guard.py', 'fitted_addition_guard.py', 'modifier_metadata_v2.py', 'radial_profile.py', 'RADIAL_PROFILE.json']:
    path = str(OWN/file)
    eg.require(path in authority['dependencies'], ('Missing frozen candidate dependency', path))
    deps[path] = authority['dependencies'][path]
eg.require(set(authority['dependencies']) == set(deps), 'Dependency authority must pin baseline helpers plus candidate guard/metadata')
for path, expected in deps.items():
    eg.require(authority['dependencies'][path] == expected and eg.file_sha(path) == expected,
               ('Read-only audit dependency changed', path))
out.mkdir(parents=True, exist_ok=False)
write(out/'plan.json', plan)
write(out/'plan_authority.json', authority)

# Freeze the supplementary source authority externally before candidate comparison.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(240)
bpy.context.view_layer.update()
eg.require(eg.exact(signature(), baseline['signature']), 'Fresh R31 full signature differs from frozen baseline')
eg.check_supplemental(supplement.supplemental_metadata(), rig_rest_metadata(), baseline)
source_modifiers = mm.capture()
write(out/'modifier_source.json', source_modifiers)
source_modifier_sha = eg.file_sha(out/'modifier_source.json')
write(out/'modifier_source_receipt.json', {'source': str(SOURCE), 'source_sha256': SOURCE_SHA,
      'baseline_receipt_sha256': BASELINE_RECEIPT_SHA, 'modifier_source_sha256': source_modifier_sha,
      'capture_helper_sha256': eg.file_sha(OWN/'modifier_metadata_v2.py'), 'native_saves': 0,
      'freeze_order': 'WRITTEN AND HASHED BEFORE SAVED CANDIDATE OPEN/COMPARISON'})
source_modifier_receipt_sha = eg.file_sha(out/'modifier_source_receipt.json')
eg.require(eg.file_sha(SOURCE) == SOURCE_SHA, 'Source-first capture changed native bytes')

bpy.ops.wm.open_mainfile(filepath=str(candidate_path))
scene = bpy.context.scene
scene.frame_set(240)
bpy.context.view_layer.update()
names = baseline['capture']['object_order'] + sorted(plan['objects'])
eg.require(len(names) == len(set(names)) == 18 and all(n in bpy.data.objects for n in names),
           'Incomplete saved native surface coverage')
before_signature = signature()
before_extra = supplement.supplemental_metadata()
before_rest = rig_rest_metadata()
before_modifiers = mm.capture()
objects = object_snapshots(names, before_signature)
static_report = {'signature': ag.check_signature(before_signature, plan, baseline, profile),
                 'raw_surfaces': ag.check_objects(objects, plan, baseline, profile),
                 'metadata': ag.check_supplemental(before_extra, before_rest, plan, baseline),
                 'modifier_controls': check_modifiers(before_modifiers, source_modifiers, plan)}
write(out/'signature.json', before_signature)
write(out/'supplemental.json', before_extra)
write(out/'rig_rest.json', before_rest)
write(out/'modifier_candidate.json', before_modifiers)

# Negative native mask mutation checks the otherwise omitted Armature binding path.
mask_obj = bpy.data.objects['Lord_R30_Scale_lower_l']
armature_mods = [m for m in mask_obj.modifiers if m.type == 'ARMATURE']
eg.require(len(armature_mods) == 1, 'Expected exactly one lower-shell Armature modifier')
mask_mod = armature_mods[0]
original_mask = mask_mod.vertex_group
mask_mod.vertex_group = 'lowerarm_l' if original_mask != 'lowerarm_l' else 'upperarm_l'
negative_mask = None
try:
    try:
        check_modifiers(mm.capture(), source_modifiers, plan)
    except eg.PreservationViolation as error:
        negative_mask = {'status': 'REJECTED', 'field': 'Armature.vertex_group',
                         'object': mask_obj.name, 'detail': str(error)}
    eg.require(negative_mask is not None, 'Changed lower Armature mask unexpectedly passed')
finally:
    mask_mod.vertex_group = original_mask
eg.require(eg.exact(mm.capture(), before_modifiers), 'Negative modifier probe not exactly restored')

rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
arm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
mace = bpy.data.objects['Lord_Mace']
chain_bones = baseline['capture']['chain_bone_names']
reset_path = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
clavicle_path = Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json')
reset = json.loads(reset_path.read_text())
clavicle_profile = json.loads(clavicle_path.read_text())['clavicle_profile']
frames = np.array([240 + i*.5 for i in range(241)])
world = {name: [] for name in names}
palms, weapons, heads, tails, chain_pose, chain_world, skin, rig_world = [], [], [], [], [], [], [], []
rest = np.array([[np.array(rig.data.bones[n].matrix_local) for n in side] for side in chain_bones])
arm_visibility = visibility(arm)
raw_arm_homogeneous = np.column_stack([np.array(objects[arm.name]['state']['co']), np.ones(len(arm.data.vertices))])
rest_deformation_max = 0.
last_guard = None
try:
    arm.hide_viewport = False
    arm.hide_render = False
    arm.hide_set(False)
    bpy.context.view_layer.update()
    for index, frame in enumerate(frames):
        scene.frame_set(int(frame), subframe=float(frame % 1))
        bpy.context.view_layer.update()
        last_guard = source_guard(rig, arm, reset)
        check_clavicles(rig, clavicle_profile)
        for name in names:
            points, triangles = gk.world_mesh(bpy.data.objects[name])
            eg.require(points.shape == (len(objects[name]['state']['co']), 3) and np.isfinite(points).all(),
                       (name, float(frame), 'Invalid native geometry coverage'))
            eg.require(len(triangles) == len(objects[name]['triangles']), (name, float(frame), 'Native surface disappeared'))
            world[name].append(np.array(points, copy=True))
        rigid_raw = (raw_arm_homogeneous @ np.array(arm.matrix_world).T)[:, :3]
        rest_deformation_max = max(rest_deformation_max, float(np.linalg.norm(world[arm.name][-1]-rigid_raw, axis=1).max()))
        palms.append([np.array(rig.matrix_world @ rig.pose.bones['hand_' + side].matrix) for side in ['l', 'r']])
        weapons.append(np.array(mace.matrix_world))
        heads.append([[np.array(rig.matrix_world @ rig.pose.bones[n].head) for n in side] for side in chain_bones])
        tails.append([[np.array(rig.matrix_world @ rig.pose.bones[n].tail) for n in side] for side in chain_bones])
        chain_pose.append([[np.array(rig.pose.bones[n].matrix) for n in side] for side in chain_bones])
        chain_world.append([[np.array(rig.matrix_world @ rig.pose.bones[n].matrix) for n in side] for side in chain_bones])
        skin.append([[np.array(rig.matrix_world @ rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() @ rig.matrix_world.inverted())
                      for n in side] for side in chain_bones])
        rig_world.append(np.array(rig.matrix_world))
        if index % 60 == 0:
            print('## R32 frozen saved candidate', index, '/240', flush=True)
finally:
    arm.hide_viewport = arm_visibility['hide_viewport']
    arm.hide_render = arm_visibility['hide_render']
    arm.hide_set(arm_visibility['hidden'])
    scene.frame_set(240)
    bpy.context.view_layer.update()

eg.require(visibility(arm) == arm_visibility, 'Hidden-arm flags not restored')
eg.require(eg.exact(signature(), before_signature), 'Audit changed candidate full signature')
eg.require(eg.exact(supplement.supplemental_metadata(), before_extra), 'Audit changed candidate supplemental data')
eg.require(eg.exact(rig_rest_metadata(), before_rest), 'Audit changed candidate rest skeleton')
eg.require(eg.exact(mm.capture(), before_modifiers), 'Audit changed candidate modifier controls')
eg.require(eg.exact(object_snapshots(names, before_signature), objects), 'Audit changed raw candidate surfaces')
eg.require(eg.file_sha(SOURCE) == SOURCE_SHA and eg.file_sha(candidate_path) == authority['candidate_sha256'],
           'Read-only audit changed a source/candidate native file')
world = {name: np.asarray(points) for name, points in world.items()}
arm_motion = np.linalg.norm(world[arm.name]-world[arm.name][0], axis=2)
arm_peak = np.unravel_index(np.argmax(arm_motion), arm_motion.shape)
arm_motion_max = float(arm_motion[arm_peak])
eg.require(arm_motion_max > 1e-6 and rest_deformation_max > 1e-6, 'Hidden-arm diagnostic returned static/rest geometry')
arrays = {'frames': frames, 'palms': np.asarray(palms), 'mace': np.asarray(weapons),
          'chain_landmarks': np.asarray(heads), 'chain_bone_heads': np.asarray(heads),
          'chain_bone_tails': np.asarray(tails), 'chain_pose_matrices': np.asarray(chain_pose),
          'chain_world_matrices': np.asarray(chain_world), 'skin_matrices': np.asarray(skin),
          'bone_rest_matrices': rest, 'rig_world_matrices': np.asarray(rig_world)}
for name, points in world.items():
    arrays['world_' + str(objects[name]['index'])] = points
np.savez_compressed(out/'motion.npz', **arrays)
# Persist arrays and raw evidence even if a preservation check subsequently fails.
candidate = {'status': 'CAPTURED; PRESERVATION VERDICT IN audit.json',
             'source': str(SOURCE), 'source_sha256': SOURCE_SHA,
             'candidate': str(candidate_path), 'candidate_sha256': authority['candidate_sha256'],
             'baseline_receipt_sha256': BASELINE_RECEIPT_SHA, 'plan_digest_sha256': authority['plan_digest_sha256'],
             'objects': objects, 'object_order': names, 'waist_objects': baseline['capture']['waist_objects'],
             'arm_rig': rig.name, 'chain_bone_names': chain_bones,
             'rest_heads_local': [[list(rig.data.bones[n].head_local) for n in side] for side in chain_bones],
             'rest_tails_local': [[list(rig.data.bones[n].tail_local) for n in side] for side in chain_bones],
             'native_phases': 241, 'frame_start': 240, 'frame_end': 360, 'frame_step': .5,
             'source_guard_checks': 241, 'clavicle_guard_checks': 241,
             'source_guard_last_sample': last_guard,
             'hidden_original_arm_diagnostic': {'original_visibility': arm_visibility,
                 'exactly_restored': True, 'max_world_motion_m': arm_motion_max,
                 'worst_frame': float(frames[arm_peak[0]]), 'worst_vertex': int(arm_peak[1]),
                 'max_deviation_from_rigid_raw_rest_m': rest_deformation_max,
                 'limits': 'Enabled hidden original-arm arrays are diagnostic; raw authority/source guards protect production hidden source.'},
             'array_schema': {name: list(value.shape) for name, value in arrays.items()},
             'limits': 'Preservation only. Separate actual seam/contact/appearance review and author verdict remain required.'}
write(out/'candidate.json', candidate)
addition_arrays = {name: arrays['world_' + str(objects[name]['index'])] for name in plan['objects']}
motion_report = ag.check_motion(arrays, plan, baseline, addition_arrays)
eg.require(eg.file_sha(out/'modifier_source.json') == source_modifier_sha
           and eg.file_sha(out/'modifier_source_receipt.json') == source_modifier_receipt_sha,
           'Supplementary source authority changed after freeze')
eg.require(eg.file_sha(plan_path) == authority['plan_file_sha256']
           and eg.file_sha(authority_path) == authority_sha, 'Selected root plan/authority changed during audit')
for path, expected in deps.items():
    eg.require(eg.file_sha(path) == expected, ('Audit dependency changed during run', path))
write(out/'audit.json', {'status': 'PASS', 'scope': 'EXACT R31 PRESERVATION WITH TWO SOURCE-DERIVED RADIAL 0.72 ELBOW PATCHES',
      'static': static_report, 'motion': motion_report, 'negative_modifier_mask_probe': negative_mask,
      'source_guard_checks': 241, 'clavicle_guard_checks': 241, 'native_saves': 0,
      'hidden_arm_visibility_exactly_restored': True,
      'limits': 'No seam coverage, collision freedom, naturalness, whole-asset approval, or game acceptance claim.'})
files = ['plan.json', 'plan_authority.json', 'signature.json', 'supplemental.json', 'rig_rest.json',
         'modifier_source.json', 'modifier_source_receipt.json', 'modifier_candidate.json',
         'candidate.json', 'motion.npz', 'audit.json']
write(out/'receipt.json', {'source': str(SOURCE), 'source_sha256': SOURCE_SHA,
      'candidate': str(candidate_path), 'candidate_sha256': authority['candidate_sha256'],
      'baseline_receipt_sha256': BASELINE_RECEIPT_SHA, 'plan_file_sha256': authority['plan_file_sha256'],
      'plan_digest_sha256': authority['plan_digest_sha256'], 'root_authority_sha256': authority_sha,
      'recipe_sha256': eg.file_sha(recipe_path), 'dependencies': deps,
      'modifier_source_receipt_sha256': source_modifier_receipt_sha,
      'files': {name: eg.file_sha(out/name) for name in files}, 'native_saves': 0,
      'blender_version': bpy.app.version_string, 'blender_build_hash': bpy.app.build_hash.decode('ascii')})
print('## R32 saved candidate preservation PASS', str(out), 'surfaces', len(names), 'phases', len(frames), flush=True)
