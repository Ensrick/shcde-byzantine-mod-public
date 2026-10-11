"""One exact R31 baseline capture for R32. No .blend save or pose edits.

Root dispatches this recipe once. Original hidden-arm evaluation uses an
explicitly authorized temporary visibility diagnostic and restores all flags.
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
SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
sys.path[:0] = [str(REPO/'art/lord/varangian_base/donor_arms_r30'),
               str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
               str(REPO/'art/lord/varangian_base/arm_reset_r26'),
               str(REPO/'art/lord/varangian_base/carry_skirt_r28'),
               str(REPO/'art/tools')]
from stable_signature import signature
from protected_skirt import snapshot
from guard import source_guard
from clavicle_guard import check_clavicles
import gear_kit as gk

SUPPLEMENT = REPO/'art/lord/varangian_base/waist_connection_r31/audit_preservation/scoped_guard.py'
spec = importlib.util.spec_from_file_location('r31_frozen_supplemental_capture', SUPPLEMENT)
supplement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supplement)

WAIST = ['Lord_R14_Belt', 'Lord_R14_Waist_Cushion', 'Lord_R14_Lamellar_Torso',
         'Lord_R12_Articulated_Lamellar_Skirt']
ORIGINAL_ARM = 'Lord_R26_Original_Quaternius_Arms'
HANDS = 'Lord_R30_Original_Closed_Hands'
DONOR = ['Lord_R30_Scale_' + role + '_' + side
         for side in ['l', 'r'] for role in ['shoulder', 'upper', 'lower']]
SUPPORT = ['Lord_R30_Proximal_Shoulder_Underlay_' + side for side in ['l', 'r']]
BRACERS = ['Lord_R26_Rigid_Bracer_' + side for side in ['l', 'r']]
NAMES = WAIST + [ORIGINAL_ARM] + DONOR + SUPPORT + [HANDS] + BRACERS
CHAIN_BONES = [['upperarm_' + side, 'lowerarm_' + side, 'hand_' + side]
               for side in ['l', 'r']]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')


def visibility(o):
    return {'hidden': o.hide_get(), 'hide_viewport': o.hide_viewport,
            'hide_render': o.hide_render}


def rig_rest_metadata():
    return {o.name: {'data_name': o.data.name, 'bones': {
        b.name: {'head_local': list(b.head_local), 'tail_local': list(b.tail_local),
                 'length': b.length, 'use_connect': b.use_connect,
                 'bbone_segments': b.bbone_segments,
                 'parent': b.parent.name if b.parent else None}
        for b in o.data.bones}}
        for o in bpy.data.objects if o.type == 'ARMATURE'}


source = Path(bpy.data.filepath)
assert sha(source) == SOURCE_SHA, 'Wrong selected R31 native'
out = Path(sys.argv[sys.argv.index('--') + 1])
assert out.is_absolute()
out.mkdir(parents=True, exist_ok=False)
assert len(NAMES) == len(set(NAMES)) == 16, 'Capture coverage must be sixteen unique surfaces'
assert all(name in bpy.data.objects for name in NAMES), 'Missing required source surface'
scene = bpy.context.scene
scene.frame_set(240)
bpy.context.view_layer.update()
before_signature = signature()
before_extra = supplement.supplemental_metadata()
before_rest = rig_rest_metadata()
write(out/'signature.json', before_signature)
write(out/'supplemental.json', before_extra)
write(out/'rig_rest.json', before_rest)
rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
arm = bpy.data.objects[ORIGINAL_ARM]
mace = bpy.data.objects['Lord_Mace']
reset_path = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
clavicle_path = Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json')
reset = json.loads(reset_path.read_text())
clavicle_profile = json.loads(clavicle_path.read_text())['clavicle_profile']
source_guard(rig, arm, reset)
check_clavicles(rig, clavicle_profile)

objects = {}
for index, name in enumerate(NAMES):
    obj = bpy.data.objects[name]
    assert obj.type == 'MESH' and len(obj.data.vertices) > 0
    mesh = obj.data
    mesh.calc_loop_triangles()
    source_ids = {a.name: [int(d.value) for d in a.data]
                  for a in mesh.attributes
                  if a.domain == 'POINT' and a.data_type == 'INT'
                  and a.name.startswith('R30_original_source_vertex')}
    for attr, values in source_ids.items():
        assert len(values) == len(mesh.vertices) and all(v > 0 for v in values), (name, attr)
    objects[name] = {'index': index, 'mesh_name': mesh.name, 'state': snapshot(obj),
                     'triangles': [list(t.vertices) for t in mesh.loop_triangles],
                     'edges': [list(e.vertices) for e in mesh.edges],
                     'face_material_indices': [p.material_index for p in mesh.polygons],
                     'matrix_world': [list(r) for r in obj.matrix_world],
                     'visibility': visibility(obj), 'source_id_attributes': source_ids,
                     'source_id_convention': 'Stored R30_original_source_vertex value minus one is donor/original source vertex ID',
                     'modifiers': before_signature['bindings'][name]['modifiers']}
    assert objects[name]['triangles'], (name, 'Empty triangulation coverage')
for name in DONOR + SUPPORT + [HANDS]:
    assert 'R30_original_source_vertex' in objects[name]['source_id_attributes'], (name, 'Missing persistent source IDs')

frames = np.array([240 + i * .5 for i in range(241)])
world = {name: [] for name in NAMES}
palms, weapons, heads, tails, chain_pose, chain_world, skin, rig_world = [], [], [], [], [], [], [], []
rest = np.array([[np.array(rig.data.bones[n].matrix_local) for n in names] for names in CHAIN_BONES])
rest_heads = [[list(rig.data.bones[n].head_local) for n in names] for names in CHAIN_BONES]
rest_tails = [[list(rig.data.bones[n].tail_local) for n in names] for names in CHAIN_BONES]
arm_visibility = visibility(arm)
diagnostic_visibility = {'hidden': False, 'hide_viewport': False, 'hide_render': False}
raw_arm_homogeneous = np.column_stack([np.array(objects[ORIGINAL_ARM]['state']['co']),
                                      np.ones(len(arm.data.vertices))])
rest_deformation_max = 0.
last_guard = None
try:
    # This is diagnostic evaluation, not an allowed saved visibility change.
    arm.hide_viewport = False
    arm.hide_render = False
    arm.hide_set(False)
    bpy.context.view_layer.update()
    for index, frame in enumerate(frames):
        scene.frame_set(int(frame), subframe=float(frame % 1))
        bpy.context.view_layer.update()
        last_guard = source_guard(rig, arm, reset)
        check_clavicles(rig, clavicle_profile)
        for name in NAMES:
            points, triangles = gk.world_mesh(bpy.data.objects[name])
            assert points.shape == (len(objects[name]['state']['co']), 3), (name, frame, 'Native topology changed')
            assert np.isfinite(points).all()
            assert len(triangles) == len(objects[name]['triangles']), (name, frame, 'Native surface disappeared')
            world[name].append(np.array(points, copy=True))
        transform = np.array(arm.matrix_world)
        rigid_raw = (raw_arm_homogeneous @ transform.T)[:, :3]
        rest_deformation_max = max(rest_deformation_max, float(np.linalg.norm(world[ORIGINAL_ARM][-1] - rigid_raw, axis=1).max()))
        palms.append([np.array(rig.matrix_world @ rig.pose.bones['hand_' + side].matrix) for side in ['l', 'r']])
        weapons.append(np.array(mace.matrix_world))
        heads.append([[np.array(rig.matrix_world @ rig.pose.bones[n].head) for n in names] for names in CHAIN_BONES])
        tails.append([[np.array(rig.matrix_world @ rig.pose.bones[n].tail) for n in names] for names in CHAIN_BONES])
        chain_pose.append([[np.array(rig.pose.bones[n].matrix) for n in names] for names in CHAIN_BONES])
        chain_world.append([[np.array(rig.matrix_world @ rig.pose.bones[n].matrix) for n in names] for names in CHAIN_BONES])
        skin.append([[np.array(rig.matrix_world @ rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() @ rig.matrix_world.inverted())
                      for n in names] for names in CHAIN_BONES])
        rig_world.append(np.array(rig.matrix_world))
        if index % 60 == 0:
            print('## R32 single immutable baseline', index, '/240', flush=True)
finally:
    arm.hide_viewport = arm_visibility['hide_viewport']
    arm.hide_render = arm_visibility['hide_render']
    arm.hide_set(arm_visibility['hidden'])
    scene.frame_set(240)
    bpy.context.view_layer.update()

assert visibility(arm) == arm_visibility, 'Hidden original-arm source flags not restored'
assert signature() == before_signature, 'Capture changed full source signature'
assert supplement.supplemental_metadata() == before_extra, 'Capture changed protected supplemental data'
assert rig_rest_metadata() == before_rest, 'Capture changed exact rest bone lengths/ends'
assert {name: snapshot(bpy.data.objects[name]) for name in NAMES} == {name: row['state'] for name, row in objects.items()}, 'Capture changed raw surface state'
assert sha(source) == SOURCE_SHA, 'Selected native source bytes changed'
world = {name: np.asarray(points) for name, points in world.items()}
assert world and all(points.shape[0] == 241 for points in world.values())
arm_motion = np.linalg.norm(world[ORIGINAL_ARM] - world[ORIGINAL_ARM][0], axis=2)
arm_peak = np.unravel_index(np.argmax(arm_motion), arm_motion.shape)
arm_motion_max = float(arm_motion[arm_peak])
assert arm_motion_max > 1e-6 and rest_deformation_max > 1e-6, 'Hidden arm evaluation did not demonstrate animated/skinned geometry'
arrays = {'frames': frames, 'palms': np.asarray(palms), 'mace': np.asarray(weapons),
          'chain_landmarks': np.asarray(heads), 'chain_bone_heads': np.asarray(heads),
          'chain_bone_tails': np.asarray(tails), 'chain_pose_matrices': np.asarray(chain_pose),
          'chain_world_matrices': np.asarray(chain_world), 'skin_matrices': np.asarray(skin),
          'bone_rest_matrices': rest, 'rig_world_matrices': np.asarray(rig_world)}
for name, points in world.items():
    arrays['world_' + str(objects[name]['index'])] = points
np.savez_compressed(out/'motion.npz', **arrays)
baseline = {'status': 'EXACT R31 READ-ONLY R32 BASELINE; NOT ELBOW FIT ACCEPTANCE',
            'source': str(source), 'source_sha256': SOURCE_SHA,
            'objects': objects, 'object_order': NAMES, 'waist_objects': WAIST,
            'arm_rig': rig.name, 'chain_bone_names': CHAIN_BONES,
            'chain_landmark_roles': ['shoulder=upperarm pose head', 'elbow=lowerarm pose head', 'wrist=hand pose head; separate from palm matrix'],
            'rest_heads_local': rest_heads, 'rest_tails_local': rest_tails,
            'native_phases': 241, 'frame_start': 240, 'frame_end': 360, 'frame_step': .5,
            'source_guard_checks': 241, 'clavicle_guard_checks': 241,
            'source_guard_last_sample': last_guard,
            'hidden_original_arm_diagnostic': {'original_visibility': arm_visibility,
                'temporary_visibility': diagnostic_visibility, 'exactly_restored': True,
                'max_world_motion_m': arm_motion_max, 'worst_frame': float(frames[arm_peak[0]]),
                'worst_vertex': int(arm_peak[1]), 'max_deviation_from_rigid_raw_rest_m': rest_deformation_max,
                'limits': 'Diagnostic enabled-evaluation geometry; source original remains hidden. Protected hidden authority is raw signature/source guard; visible hand/palm/waist checks carry saved production preservation.'},
            'array_schema': {name: list(value.shape) for name, value in arrays.items()},
            'limits': 'Single selected R31 source; no elbow skin/geometry/motion correction or save. Visible source objects retained production flags; only original hidden arm was enabled temporarily. No natural elbow coverage, collision, all-action or author acceptance claim.'}
write(out/'baseline.json', baseline)
dependencies = [SUPPLEMENT,
               REPO/'art/lord/varangian_base/donor_arms_r30/stable_signature.py',
               REPO/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
               REPO/'art/lord/varangian_base/skirt_restore_r29/protected_skirt.py',
               REPO/'art/lord/varangian_base/arm_reset_r26/guard.py',
               REPO/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
               REPO/'art/tools/gear_kit.py', reset_path, clavicle_path]
write(out/'receipt.json', {'source': str(source), 'source_sha256': SOURCE_SHA,
                         'blender_version': bpy.app.version_string,
                         'blender_build_hash': bpy.app.build_hash.decode('ascii'),
                         'files': {name: sha(out/name) for name in ['signature.json', 'supplemental.json', 'rig_rest.json', 'baseline.json', 'motion.npz']},
                         'dependencies': {str(path): sha(path) for path in dependencies},
                         'native_saves': 0, 'full_source_signature_before_after_exact': True,
                         'full_supplement_before_after_exact': True,
                         'all_sixteen_raw_snapshots_before_after_exact': True})
print('## R32 baseline complete', str(out), 'surfaces', len(NAMES), 'phases', len(frames), flush=True)
