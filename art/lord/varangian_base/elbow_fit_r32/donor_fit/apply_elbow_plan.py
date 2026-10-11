"""Apply the frozen source-ID coordinate plan; hold every complementary field."""
import bpy
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend')
SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
PLAN = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/plan_v2/plan.json')
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=False)
assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SHA
plan = json.loads(PLAN.read_text())
assert plan['source_sha256'] == SHA
sys.path[:0] = [str(REPO / 'art/tools'), str(REPO / 'art/lord/varangian_base/arm_reset_r26'),
               str(REPO / 'art/lord/varangian_base/carry_skirt_r28'),
               str(REPO / 'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
import model_signature as signatures
from guard import source_guard
from clavicle_guard import check_clavicles
rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
original_arm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
reset = json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
profile = json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
scene = bpy.context.scene
source_guard(rig, original_arm, reset); check_clavicles(rig, profile)
native_before = {}
for name, prescribed in plan['objects'].items():
    obj = bpy.data.objects[name]; mesh = obj.data
    assert len([m for m in obj.modifiers if m.type == 'ARMATURE']) == 1
    assert next(m for m in obj.modifiers if m.type == 'ARMATURE').use_deform_preserve_volume is False
    ids = np.asarray(prescribed['vertex_ids'])
    original_ids = np.array([v.value-1 for v in mesh.attributes['R30_original_source_vertex'].data])
    assert original_ids[ids].tolist() == prescribed['persistent_source_vertex_ids']
    raw = np.array([v.co[:] for v in mesh.vertices]); weights = signatures.weights_hash(obj)
    assert raw[ids].tolist() == prescribed['before_co']
    native_before[name] = raw
    for index, co in zip(ids, prescribed['expected_co']): mesh.vertices[int(index)].co = co
    mesh.update()
    result = np.array([v.co[:] for v in mesh.vertices])
    keep = np.ones(len(raw), dtype=bool); keep[ids] = False
    assert np.array_equal(result[keep], raw[keep])
    assert result[ids].tolist() == prescribed['expected_co']
    assert signatures.weights_hash(obj) == weights

frames = np.arange(240., 360.5, .5)
arrays = {'frames': frames}; heads = []; tails = []
points = {name: [] for name in plan['objects']}
for index, frame in enumerate(frames):
    scene.frame_set(int(frame), subframe=float(frame % 1))
    bpy.context.view_layer.update()
    source_guard(rig, original_arm, reset); check_clavicles(rig, profile)
    heads.append([[list(rig.matrix_world @ rig.pose.bones[n+'_'+side].head) for n in ['upperarm', 'lowerarm', 'hand']]
                  for side in ['l', 'r']])
    tails.append([[list(rig.matrix_world @ rig.pose.bones[n+'_'+side].tail) for n in ['upperarm', 'lowerarm', 'hand']]
                  for side in ['l', 'r']])
    for name in points:
        q, tri = gk.world_mesh(bpy.data.objects[name])
        assert np.isfinite(q).all()
        points[name].append(np.array(q, copy=True))
    if index % 60 == 0: print('## R32 local fit native capture', index, '/240', flush=True)
for name, values in points.items(): arrays[name] = np.array(values)
arrays['chain_bone_heads'] = np.array(heads); arrays['chain_bone_tails'] = np.array(tails)
np.savez_compressed(OUT / 'native_lower_world.npz', **arrays)
scene.frame_set(240); bpy.context.view_layer.update()
source_guard(rig, original_arm, reset); check_clavicles(rig, profile)
candidate = OUT / 'Lord_R32_Elbow_Profile_Fit.blend'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True, check_existing=False)
report = {'status': 'ISOLATED LOCAL ELBOW PROFILE FIT; FRESH GUARD AND VISUAL REVIEW REQUIRED',
          'source': str(SOURCE), 'source_sha256': SHA, 'plan': str(PLAN),
          'plan_sha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(),
          'candidate': str(candidate), 'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
          'coordinate_complement_exact': True, 'weights_exact': True,
          'source_arm_guard': source_guard(rig, original_arm, reset),
          'clavicle_guard': check_clavicles(rig, profile),
          'native_frames': len(frames), 'native_capture': str(OUT / 'native_lower_world.npz'),
          'native_capture_sha256': hashlib.sha256((OUT / 'native_lower_world.npz').read_bytes()).hexdigest(),
          'limits': 'No new mesh, blanket inflation, glove resizing, finger/wrist/rig/action changes. Actual source pieces are open arcs. Local cover profile is a hypothesis and must close the visible seam without garment/body contacts. Only lower-sleeve co fields selected in frozen plan are modified; original linear skin retained.'}
(OUT / 'fit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SHA
print('## R32 fit saved', report['candidate_sha256'], flush=True)
