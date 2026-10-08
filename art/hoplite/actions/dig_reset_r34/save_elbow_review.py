"""Save/replay one reviewed elbow-only basis under source-initialized protections."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
R = H.parents[3]
sys.path.insert(0, str(H / 'reference'))
import guard_upper_body as g


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rec(p):
    return {'path': p.relative_to(R).as_posix(), 'sha256': sha(p)}


def error(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


ap = argparse.ArgumentParser()
ap.add_argument('--basis-input', required=True, help='JSON with complete basis dictionary')
ap.add_argument('--version', type=int, default=6)
ap.add_argument('--verify-only', action='store_true')
ap.add_argument('--allow-small-chest-turn', action='store_true')
ap.add_argument('--lh-slide-toward-blade', type=float, default=0.0,
                help='Separate comparison proposal only: intact LH fist shift in metres along the existing shaft')
ap.add_argument('--out', required=True)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
input_file = (R / args.basis_input).resolve()
output = (R / args.out).resolve()
assert input_file.is_relative_to(H) and output.is_relative_to(H / 'out')
assert not output.exists()
seed = H / 'out/initial_pose_v4.blend'
assert sha(seed) == '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'
assert sha(g.SOURCE) == '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
key = json.loads(g.KEY.read_bytes())
guard = g.NativeGuard(bpy.data.objects[g.RIG_NAME], key)
bpy.ops.wm.open_mainfile(filepath=str(seed))
rig = bpy.data.objects[g.RIG_NAME]
W = rig.matrix_world.copy()
before = {n: (W @ b.matrix).copy() for n, b in rig.pose.bones.items()}
before_basis = {n: b.matrix_basis.copy() for n, b in rig.pose.bones.items()}
props = {n: bpy.data.objects[n].matrix_world.copy() for n in ('B3_Shovel', 'Byzantine_Left_Forearm_Shield')}
data = json.loads(input_file.read_bytes())
basis = data['basis']
assert set(basis) == set(rig.pose.bones.keys())
for n, m in basis.items():
    rig.pose.bones[n].matrix_basis = Matrix(m)
bpy.context.view_layer.update()
audit = guard.check(rig)
allowed = {'clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l'}
allowed_basis = set(allowed)
chest_angle = 0.0
if args.allow_small_chest_turn:
    allowed.update({'spine_03', 'neck_01', 'Head', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r'})
    allowed_basis.update({'spine_03', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r'})
    chest = W @ rig.pose.bones['spine_03'].matrix
    q = before['spine_03'].to_quaternion().rotation_difference(chest.to_quaternion()).normalized()
    chest_angle = math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))
    assert chest_angle <= 6.001
    assert (chest.translation - before['spine_03'].translation).length <= 2e-5
errors = {n: error(W @ rig.pose.bones[n].matrix, m) for n, m in before.items() if n not in allowed}
assert 0 <= args.lh_slide_toward_blade <= .06
targets = {s: before['hand_' + s].copy() for s in 'lr'}
targets['l'].translation += props['B3_Shovel'].to_3x3().col[2].normalized() * args.lh_slide_toward_blade
if args.lh_slide_toward_blade:
    # All source finger bases stay exact. Their world targets move with the
    # closed hand along the shaft in this separately declared comparison.
    errors = {n: v for n, v in errors.items() if not n.startswith(('index_', 'middle_', 'pinky_', 'ring_', 'thumb_')) or n.endswith('_r')}
hand_errors = {s: error(W @ rig.pose.bones['hand_' + s].matrix, targets[s]) for s in 'lr'}
hand_error = max(hand_errors.values())
basis_errors = {n: error(rig.pose.bones[n].matrix_basis, m) for n, m in before_basis.items() if n not in allowed_basis}
prop_errors = {n: error(bpy.data.objects[n].matrix_world, m) for n, m in props.items()}
assert max(errors.values()) <= 2e-5 and max(basis_errors.values()) <= 2e-5 and hand_error <= 2e-5 and max(prop_errors.values()) <= 2e-5
receipt = {'schema': 'hoplite_r34_initial_left_elbow_review/1',
           'scope': 'ONE initial pose; lower-body/waist stance, both full grips, tool, feet and shield preserved. Left arm correction with a separately declared chest turn of at most six degrees if required.',
           'author_request': "The left elbow is unnaturally bent up too high, but so far that looks better",
           'source': rec(g.SOURCE), 'previous_initial': rec(seed), 'case': rec(H / 'case.json'),
           'supplemental_case': rec(H / 'left_elbow_case.json'),
           'basis_input': rec(input_file), 'save_replay_script': rec(Path(__file__)),
           'params': json.loads((H / 'out/initial_pose_v4.json').read_bytes())['params'],
           'basis': basis, 'shovel_world': [list(row) for row in props['B3_Shovel']],
           'shield_world': [list(row) for row in props['Byzantine_Left_Forearm_Shield']],
           'guard': audit, 'preserved_other_world_bone_count': len(errors),
           'other_world_maximum_matrix_error': max(errors.values()), 'left_hand_world_matrix_error': hand_error,
           'both_hand_world_matrix_errors': hand_errors, 'chest_turn_from_v4_deg': chest_angle,
           'other_basis_maximum_matrix_error': max(basis_errors.values()),
           'prop_world_matrix_errors': prop_errors, 'author_approved': False, 'installed': False}
if args.lh_slide_toward_blade:
    receipt['scope'] = 'Separate ONE-initial-pose comparison proposal: intact underhand LH grip moved slightly toward blade. Exact v4 body/tool/RH/feet/shield; source fingers and grip orientation preserved. Preference/author verdict pending.'
    receipt['params']['slide_l'] -= args.lh_slide_toward_blade
    receipt['lh_axial_shift_toward_blade_m'] = args.lh_slide_toward_blade
    receipt['full_hand_targets'] = {s: [list(row) for row in targets[s]] for s in 'lr'}
if not args.verify_only:
    native = H / f'out/initial_pose_v{args.version}.blend'
    params = H / f'out/initial_pose_v{args.version}.json'
    assert not native.exists() and not params.exists()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(native), compress=True)
    receipt['scene'] = rec(native)
    params.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8', newline='\n')
receipt['scene_saved'] = not args.verify_only
output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8', newline='\n')
print('INITIAL_ELBOW_SAVE', json.dumps({'report': rec(output), 'scene': receipt.get('scene'),
    'passed': True, 'other_world_error': max(errors.values()), 'hand_world_error': hand_error}), flush=True)
