"""Bounded static chest-pitch/left-pole fallback, no scene saves or cap edits."""
import bpy, hashlib, json, math, sys, time
from pathlib import Path
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent.parent
REPO = H.parents[3]
sys.path.insert(0, str(H / 'reference'))
sys.path.insert(0, str(H.parent / 'dig_arm_push_r26'))
from arm_solver import ArmSolver
from guard_upper_body import NativeGuard
import inspect_initial as ins
import validate_cycle as checks

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p): return {'path': p.relative_to(REPO).as_posix(), 'sha256': sha(p)}
def vv(p): return [float(v) for v in p]
def mm(M): return [vv(row) for row in M]
def total(row): return sum(row[n] for n in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'))

SOURCE = H.parent / 'dig_r20/out/key/p14.blend'
KEY = REPO / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
SCENE = H / 'out/initial_pose_v4.blend'
PARAMS = H / 'out/initial_pose_v4.json'
CASE = H / 'case.json'
OUT = H / 'out/left_elbow_chest_pitch_probe.json'
pins = {SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
        SCENE: '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e',
        PARAMS: '3817ffed664cfd420cffb6c91d0bfeaf8b5047e66a465141248ec4766f688d65',
        CASE: '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61',
        H / 'reference/guard_upper_body.py': '2b20cd282bf7a82f8a4ee6b061f11cc349599fa50c9cd89e77518f14e1abeb59'}
if Path(bpy.data.filepath).resolve() != SOURCE.resolve() or OUT.exists():
    raise ValueError('Untouched p14 initialization and fresh output required')
for p, digest in pins.items():
    if sha(p) != digest: raise ValueError('Frozen input changed: ' + p.name)
key = json.loads(KEY.read_bytes()); case = json.loads(CASE.read_bytes())
source_rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
guard = NativeGuard(source_rig, key)
solver = ArmSolver(source_rig, key, bounds={'l': {'supination': (-65, 95)}})
source_forearms = ins.source_forearm_clearance(case)
def skin_faces(side):
    arm = checks.evaluated_triangles(['Male_Peasant_Arms'], bpy.data.objects['Shared_Humanoid_CC0_Rig'], side, distal=True)
    coat = checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'], bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    return {tuple(arm['faces'][ia]) for ia, ib in arm['tree'].overlap(coat['tree'])
            if checks.triangle_pair_kind([arm['verts'][i] for i in arm['faces'][ia]], [coat['verts'][i] for i in coat['faces'][ib]]) == 'crossing'}
source_left_skin = skin_faces('l')
source_feet = {s: (source_rig.matrix_world @ source_rig.pose.bones['foot_' + s].matrix).copy() for s in 'lr'}
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; pb = rig.pose.bones; W = rig.matrix_world.copy()
solver.rig = rig; solver.pb = pb; solver.W = W
BASE = {n: b.matrix_basis.copy() for n, b in pb.items()}
WORLD = {n: W @ b.matrix for n, b in pb.items()}
hands = {s: WORLD['hand_' + s].copy() for s in 'lr'}
tool = bpy.data.objects['B3_Shovel']; T = tool.matrix_world.copy()
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']; shield_world = shield.matrix_world.copy()
baseline_E = {s: WORLD['lowerarm_' + s].translation.copy() for s in 'lr'}
axis = T.to_3x3().col[2]
palm = {s: (hands[s].to_3x3() @ solver.axes[s][2]).normalized().z for s in 'lr'}
if palm['l'] <= 0 or palm['r'] >= 0: raise ValueError('Fixed v4 hand roles refused')

def reset(yaw):
    for n, B in BASE.items(): pb[n].matrix_basis = B
    bpy.context.view_layer.update()
    M = WORLD['spine_03'].copy(); M = Matrix.Rotation(math.radians(yaw), 4, 'X') @ M; M.translation = WORLD['spine_03'].translation
    pb['spine_03'].matrix = W.inverted() @ M
    tool.matrix_world = T; shield.matrix_world = shield_world
    solver.previous_applied_twist = {}; bpy.context.view_layer.update()

def elbow(side, offset):
    S = (W @ pb['upperarm_' + side].matrix).translation
    C, r, u = solver._circle(side, S, hands[side].translation)
    v = baseline_E[side] - C; v -= u * v.dot(u); v.normalize(); w = u.cross(v)
    return C + r * (v * math.cos(math.radians(offset)) + w * math.sin(math.radians(offset)))

def equipped():
    rows = {}
    for side in 'lr':
        a = checks.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + side.upper()], rig, side, distal=True)
        for tag, name in [('cuirass', 'Byzantine_Quilted_Cuirass'), ('shield', 'Byzantine_Left_Forearm_Shield')]:
            rows[side + '_' + tag] = checks.overlap_report(a, checks.evaluated_triangles([name], rig))['narrow_phase']
    new = skin_faces('l') - source_left_skin
    return rows, new

clock = time.monotonic(); counts = {}; rows = []; safe = []; native = geometry = 0
def count(k): counts[k] = counts.get(k, 0) + 1
def expired(): return time.monotonic() - clock >= 45 or native >= 500
for left_offset in (24, 20, 16, 12, 8, 22, 18, 14, 10):
    for chest_yaw in (-2, 2, -4, 4, -6, 6):
        if expired(): break
        reset(chest_yaw)
        try: L = elbow('l', left_offset); solver.apply('l', hands['l'], L)
        except ValueError as e: count('left_native_refusal'); continue
        native += 1
        left_audit = guard.audit(rig)
        failures = [q for q in left_audit['failures'] if q.get('side') in (None, 'l') or q.get('side', '').endswith('_l')]
        if failures: count('left_guard_refusal'); continue
        if L.z >= baseline_E['l'].z: count('not_lower_left_elbow'); continue
        for right_offset in (0, -2, 2, -4, 4, -6, 6):
            if expired(): break
            reset(chest_yaw)
            try:
                L = elbow('l', left_offset); R = elbow('r', right_offset)
                solver.apply('l', hands['l'], L); solver.apply('r', hands['r'], R)
            except ValueError as e: count('both_native_refusal'); continue
            native += 1; audit = guard.audit(rig)
            if not audit['passed']: count('both_guard_refusal'); continue
            geometry += 1; nesting = ins.candidate_forearm_clearance(case, source_forearms)
            mesh, new_skin = equipped()
            hand_errors = {s: checks.matrix_error(W @ pb['hand_' + s].matrix, hands[s]) for s in 'lr'}
            feet_errors = {s: checks.matrix_error(W @ pb['foot_' + s].matrix, source_feet[s]) for s in 'lr'}
            passed = nesting['passed'] and not new_skin and not any(total(q) for n, q in mesh.items() if n != 'l_cuirass')
            row = {'chest_world_X_pitch_delta_about_spine03_head_deg': chest_yaw, 'left_pole_delta_deg': left_offset,
                   'right_pole_delta_deg': right_offset, 'left_elbow_world_m': vv(L), 'right_elbow_world_m': vv(R),
                   'left_elbow_lowering_m': baseline_E['l'].z - L.z,
                   'left_elbow_world_delta_m': vv(L - baseline_E['l']), 'guard_passed': True,
                   'new_left_skin_face_count': len(new_skin), 'new_left_skin_faces': [list(v) for v in sorted(new_skin)],
                   'forearm_new_inside': {s: {'centreline': len(q['new_inside_centerline_sample_ids']), 'skin': len(q['new_inside_forearm_skin_vertex_ids'])}
                                           for s, q in nesting['source_identity_comparisons'].items()},
                   'four_actual_combined_mesh_pairs': mesh, 'full_fixed_hand_errors': hand_errors, 'source_full_feet_errors': feet_errors,
                   'full_guard': audit, 'scope_geometry_passed': passed}
            if passed:
                row['all_bone_basis'] = {n: mm(b.matrix_basis) for n, b in pb.items()}
                row['shovel_world'] = mm(T); row['shield_world'] = mm(shield_world)
                safe.append(row); safe.sort(key=lambda q: -q['left_elbow_lowering_m']); safe = safe[:2]; count('safe_lowered_pose')
            else: count('actual_geometry_refusal')
            rows.append(row)
            print('LEFT_ELBOW_CHEST_CASE', json.dumps({k: row[k] for k in ('chest_world_X_pitch_delta_about_spine03_head_deg', 'left_pole_delta_deg', 'right_pole_delta_deg', 'left_elbow_lowering_m', 'new_left_skin_face_count', 'forearm_new_inside', 'scope_geometry_passed')}), flush=True)
    if expired(): break
for p, digest in pins.items():
    if sha(p) != digest: raise ValueError('Input changed during disposable probe')
closest = sorted((r for r in rows if not r['scope_geometry_passed']), key=lambda r: (r['new_left_skin_face_count'] + sum(q['centreline'] + q['skin'] for q in r['forearm_new_inside'].values()), sum(total(q) for n, q in r['four_actual_combined_mesh_pairs'].items() if n != 'l_cuirass'), -r['left_elbow_lowering_m']))[:6]
result = {'schema': 'hoplite_r34_left_elbow_chest_probe/1', 'scope': 'ONE initial-pose disposable diagnostic. Only spine03 world-X pitch and native elbow poles refitted; exact v4 hands/tool, waist/pelvis/legs/feet/spine02 shield maintained. No native scene saved, approval, cap or common-file edit.',
          'source': rec(SOURCE), 'inputs': [rec(p) for p in pins], 'script': rec(Path(__file__)), 'source_initialized_task_bounds': solver.bounds,
          'source_forearm_reference': source_forearms, 'elapsed_s': time.monotonic() - clock, 'native_trials': native, 'actual_geometry_trials': geometry,
          'counts': counts, 'fixed_world_palm_normal_z': palm, 'best_two_geometry_safe_full_bases': safe,
          'closest_geometry_refusals': closest, 'guarded_geometry_trial_count': len(rows),
          'limitations': ['Scope checks do not certify blade, shaft proximity, head gaze or final named-file reopening; a successful native basis needs those full gates and pixel review.', 'No added LH skin/forearm nesting or other3equipment pairs allowed. LH cloth interfaces report only; not universal zero.']}
OUT.write_text(json.dumps(result, indent=2) + '\n')
print('LEFT_ELBOW_CHEST_DONE', json.dumps({'report': rec(OUT), 'elapsed_s': result['elapsed_s'], 'native_trials': native, 'geometry_trials': geometry, 'counts': counts, 'safe_count': len(safe), 'best_lowering_m': safe[0]['left_elbow_lowering_m'] if safe else None}), flush=True)
