"""Replay one frozen R34 static pose; no save, search or d.body reconstruction.

Run Blender on untouched p14. Calibrate its immutable guard first, then load
the pinned v3 asset checkpoint and apply the recorded native two-link-waist
bone bases and world prop matrices. This preserves the protected source model.
"""
import argparse, bpy, hashlib, json, sys
from pathlib import Path
from mathutils import Matrix

H = Path(__file__).resolve().parent.parent
REPO = H.parents[3]
sys.path.insert(0, str(H / 'reference'))
import guard_upper_body as g

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def receipt(p):
    return {'path': p.relative_to(REPO).as_posix(), 'sha256': sha(p)}

def error(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))

if Path(bpy.data.filepath).resolve() != g.SOURCE.resolve():
    raise ValueError('Calibrate only on untouched p14')
key = json.loads(g.KEY.read_bytes())
guard = g.NativeGuard(bpy.data.objects[g.RIG_NAME], key)
v3 = H / 'out/initial_pose_v3.blend'
native = H / 'out/waist_compensated_reach_near10.blend'
data = H / 'out/waist_compensated_reach_near10.json'
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--out', required=True, help='Fresh ignored R34 JSON receipt; existing evidence is never overwritten')
args = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = Path(args.out)
if not out.is_absolute():
    out = REPO / out
out = out.resolve()
if not out.is_relative_to((H / 'out').resolve()) or out.suffix != '.json':
    raise ValueError('Fresh R34/out JSON receipt only')
if out.exists():
    raise ValueError('Fresh replay evidence only')
pins = {
    g.SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
    g.KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
    v3: '76c1315c225340ffb54aeb19f0bab51df9e4e3703539e928b577f3a54b91d44f',
    native: '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e',
    H / 'case.json': '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61',
    Path(g.__file__): '2b20cd282bf7a82f8a4ee6b061f11cc349599fa50c9cd89e77518f14e1abeb59',
    data: '1fbc556661c72c0e7f3bf99d84ed3f929580f03ff35ca2d9e64d09e6392d1697',
}
for p, digest in pins.items():
    if sha(p) != digest:
        raise ValueError('Pinned source/replay input changed: ' + p.name)
row = json.loads(data.read_bytes())['native_geometry_checks']
bpy.ops.wm.open_mainfile(filepath=str(v3))
rig = bpy.data.objects[g.RIG_NAME]
if set(row['basis']) != set(rig.pose.bones.keys()):
    raise ValueError('Complete native bone basis required')
for name, value in row['basis'].items():
    rig.pose.bones[name].matrix_basis = Matrix(value)
bpy.context.view_layer.update()
for name, field in [('B3_Shovel', 'shovel_world'), ('Byzantine_Left_Forearm_Shield', 'shield_world')]:
    bpy.data.objects[name].matrix_world = Matrix(row[field])
bpy.context.view_layer.update()
audit = guard.check(rig)
world = rig.matrix_world.copy()
replayed = {n: (world @ b.matrix).copy() for n, b in rig.pose.bones.items()}
props = {n: bpy.data.objects[n].matrix_world.copy() for n in ('B3_Shovel', 'Byzantine_Left_Forearm_Shield')}
bpy.ops.wm.open_mainfile(filepath=str(native))
rig = bpy.data.objects[g.RIG_NAME]
bone_errors = {n: error(replayed[n], rig.matrix_world @ rig.pose.bones[n].matrix) for n in replayed}
prop_errors = {n: error(M, bpy.data.objects[n].matrix_world) for n, M in props.items()}
passed = audit['passed'] and max(bone_errors.values()) <= 2e-5 and max(prop_errors.values()) <= 2e-5
for p, digest in pins.items():
    if sha(p) != digest:
        raise ValueError('Replay input changed during execution')
result = {'schema': 'hoplite_r34_v4_all_basis_replay_check/1', 'passed': passed,
          'scope': 'Untouched p14 guard calibration; pinned v3 asset baseline; exact recorded all-bone basis/world prop replay. One static pose only. No d.body-only reconstruction, saved native edit, animation or author approval.',
          'script': receipt(Path(__file__)), 'inputs': [receipt(p) for p in pins],
          'replayed_bone_count': len(replayed), 'maximum_bone_world_matrix_element_error': max(bone_errors.values()),
          'prop_world_matrix_element_errors': prop_errors, 'frozen_native_guard': audit, 'scene_saved': False}
out.write_text(json.dumps(result, indent=2) + '\n')
print('R34_V4_BASIS_REPLAY', json.dumps({'passed': passed, 'report': receipt(out),
                                        'maximum_world_bone_error': max(bone_errors.values())}), flush=True)
if not passed:
    raise ValueError('Frozen v4 replay refused')
