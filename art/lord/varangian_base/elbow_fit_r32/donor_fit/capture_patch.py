"""Read-only actual selected new-patch surface motion; no existing scene edits."""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np
REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=False)
NATIVE_SHA = 'f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6'
PLAN = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v3/patch_plan.json')
native = Path(bpy.data.filepath); assert hashlib.sha256(native.read_bytes()).hexdigest() == NATIVE_SHA
sys.path[:0] = [str(REPO/'art/tools'), str(REPO/'art/lord/varangian_base/arm_reset_r26'),
               str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import gear_kit as gk
from guard import source_guard
from clavicle_guard import check_clavicles
rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
source_arm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
reset = json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
profile = json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
plan = json.loads(PLAN.read_text()); scene = bpy.context.scene
frames = np.arange(240., 360.5, .5)
world = {n: [] for n in plan['patches']}; heads = []; tails = []; mesh_info = {}; triangles = {}
for name, prescribed in plan['patches'].items():
    obj = bpy.data.objects[name]; obj.data.calc_loop_triangles()
    tri = np.array([t.vertices[:] for t in obj.data.loop_triangles]); triangles[name] = tri
    assert [v.co[:] for v in obj.data.vertices] == [tuple(q) for q in prescribed['expected_co']]
    mesh_info[name] = {'triangles': tri.tolist(), 'raw': prescribed['expected_co'],
                       'source_vertex_ids': prescribed['source_vertex_ids'], 'source_face_ids': prescribed['source_face_ids'],
                       'material': [m.name for m in obj.data.materials], 'minimum_area_m2': float('inf')}
for index, frame in enumerate(frames):
    scene.frame_set(int(frame), subframe=float(frame % 1)); bpy.context.view_layer.update()
    source_guard(rig, source_arm, reset); check_clavicles(rig, profile)
    heads.append([[list(rig.matrix_world @ rig.pose.bones[n+'_'+side].head) for n in ['upperarm','lowerarm','hand']]
                  for side in ['l','r']])
    tails.append([[list(rig.matrix_world @ rig.pose.bones[n+'_'+side].tail) for n in ['upperarm','lowerarm','hand']]
                  for side in ['l','r']])
    for name in world:
        q, tri = gk.world_mesh(bpy.data.objects[name]); assert np.isfinite(q).all()
        assert np.array_equal(tri, triangles[name])
        area = np.linalg.norm(np.cross(q[tri[:,1]]-q[tri[:,0]],q[tri[:,2]]-q[tri[:,0]]),axis=1)*.5
        assert np.isfinite(area).all()
        mesh_info[name]['minimum_area_m2'] = min(mesh_info[name]['minimum_area_m2'], float(area.min()))
        world[name].append(np.array(q,copy=True))
    if index % 60 == 0: print('## selected patch actual native', index, '/240', flush=True)
scene.frame_set(240); bpy.context.view_layer.update()
arrays = {'frames': frames, 'chain_bone_heads': np.array(heads), 'chain_bone_tails': np.array(tails)}
arrays.update({name: np.array(q) for name,q in world.items()})
np.savez_compressed(OUT/'native_patch_world.npz', **arrays)
report = {'status': 'ACTUAL SELECTED PATCH MOTION; FULL PARENT PRESERVATION AUDIT SEPARATE',
          'native': str(native), 'native_sha256': NATIVE_SHA, 'plan': str(PLAN),
          'plan_sha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(), 'source_sha256': plan['source_sha256'],
          'frames': len(frames), 'step': .5, 'meshes': mesh_info,
          'source_arm_guard_checks': len(frames), 'clavicle_guard_checks': len(frames),
          'capture_sha256': hashlib.sha256((OUT/'native_patch_world.npz').read_bytes()).hexdigest(),
          'limits': 'Only new-patch actual coordinates captured, original same-chain landmarks guarded. Newpatch co is prescribed0.72 radialfit; no claim of point equality to original unmodified body. Full18-surface fresh guard and contact/native multiangle reviews remain required. No native model save.'}
(OUT/'capture.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert hashlib.sha256(native.read_bytes()).hexdigest() == NATIVE_SHA
print('## actual new-patch capture complete',flush=True)
