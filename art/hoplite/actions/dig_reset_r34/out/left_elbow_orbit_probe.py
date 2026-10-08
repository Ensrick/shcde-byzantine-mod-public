"""Bounded separate LH whole-fist octagonal-turn comparison; exact v4 body/tool/RH and shaft station; no scene save or cap edits."""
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
OUT = H / 'out/left_elbow_orbit_probe.json'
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

BASE_HANDS = {s: M.copy() for s, M in hands.items()}

def reset():
    for n, B in BASE.items(): pb[n].matrix_basis = B
    bpy.context.view_layer.update(); tool.matrix_world = T; shield.matrix_world = shield_world
    solver.previous_applied_twist = {}; bpy.context.view_layer.update()

def elbow_for_hand(M, offset):
    S = (W @ pb['upperarm_l'].matrix).translation
    C, radius, u = solver._circle('l', S, M.translation)
    v = baseline_E['l'] - C; v -= u * v.dot(u); v.normalize(); w = u.cross(v)
    return C + radius * (v * math.cos(math.radians(offset)) + w * math.sin(math.radians(offset)))

def equipped():
    rows = {}
    for side in 'lr':
        a = checks.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + side.upper()], rig, side, distal=True)
        for tag, name in [('cuirass', 'Byzantine_Quilted_Cuirass'), ('shield', 'Byzantine_Left_Forearm_Shield')]:
            rows[side + '_' + tag] = checks.overlap_report(a, checks.evaluated_triangles([name], rig))['narrow_phase']
    return rows, skin_faces('l') - source_left_skin

clock = time.monotonic(); counts = {}; native = geometry = 0; safe = []; failed = []
def count(k): counts[k] = counts.get(k, 0) + 1
# Interleave small shaft translations. Within each circle, lowest real-world
# elbow first; nothing is scored as safe until original/native geometry checks.
for turn in (45, -45):
    distance = 0.0
    if time.monotonic() - clock >= 43: break
    reset(); target = T @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ T.inverted() @ BASE_HANDS['l']
    new_palm_z = (target.to_3x3() @ solver.axes['l'][2]).normalized().z
    if new_palm_z <= 0: count('underhand_role_refusal'); continue
    trials = []
    for pole in range(-30, 31, 2):
        try: E = elbow_for_hand(target, pole)
        except ValueError: count('analytic_reach_refusal'); continue
        trials.append((E.z, pole, E))
    for _, pole, E in sorted(trials):
        if time.monotonic() - clock >= 43: break
        lowering = baseline_E['l'].z - E.z
        if lowering < .01: count('under_one_cm_world_lowering'); continue
        reset()
        try: solver.apply('l', target, E)
        except ValueError: count('native_task_refusal'); continue
        native += 1; audit = guard.audit(rig)
        if not audit['passed']: count('frozen_guard_refusal'); continue
        geometry += 1; nesting = ins.candidate_forearm_clearance(case, source_forearms)
        mesh, new_skin = equipped()
        passed = nesting['passed'] and not new_skin and not any(total(q) for n, q in mesh.items() if n != 'l_cuirass')
        row = {'comparison_only': True, 'LH_whole_closed_grip_orbit_deg': turn, 'actual_LH_palm_z': new_palm_z, 'shift_LH_toward_blade_m': distance,
               'new_slide_l_m': .18 - distance, 'left_circle_pole_delta_deg': pole,
               'left_elbow_world_m': vv(E), 'left_elbow_world_delta_m': vv(E - baseline_E['l']),
               'left_elbow_lowering_m': lowering, 'new_left_skin_face_count': len(new_skin),
               'new_left_skin_faces': [list(v) for v in sorted(new_skin)],
               'forearm_new_inside': {s: {'centreline': len(q['new_inside_centerline_sample_ids']), 'skin': len(q['new_inside_forearm_skin_vertex_ids'])}
                                       for s, q in nesting['source_identity_comparisons'].items()},
               'four_actual_combined_mesh_pairs': mesh, 'full_guard': audit,
               'LH_full_hand_world': mm(target), 'RH_full_hand_world': mm(BASE_HANDS['r']),
               'full_hand_errors': {s: checks.matrix_error(W @ pb['hand_' + s].matrix, target if s == 'l' else BASE_HANDS['r']) for s in 'lr'},
               'source_full_feet_errors': {s: checks.matrix_error(W @ pb['foot_' + s].matrix, source_feet[s]) for s in 'lr'},
               'scope_geometry_passed': passed, 'fixed_palm_normal_z': palm}
        if passed:
            row['all_bone_basis'] = {n: mm(b.matrix_basis) for n, b in pb.items()}
            row['shovel_world'] = mm(T); row['shield_world'] = mm(shield_world)
            safe.append(row); safe.sort(key=lambda q: (q['shift_LH_toward_blade_m'], -q['left_elbow_lowering_m'])); safe = safe[:3]
            count('geometry_safe_lowered_comparison')
        else:
            count('actual_geometry_refusal'); failed.append(row)
            failed.sort(key=lambda q: (q['new_left_skin_face_count'] + sum(v['centreline'] + v['skin'] for v in q['forearm_new_inside'].values()), sum(total(v) for n, v in q['four_actual_combined_mesh_pairs'].items() if n != 'l_cuirass'))); failed = failed[:6]
        print('LEFT_ELBOW_AXIAL_CASE', json.dumps({k: row[k] for k in ('shift_LH_toward_blade_m', 'left_circle_pole_delta_deg', 'left_elbow_lowering_m', 'new_left_skin_face_count', 'forearm_new_inside', 'scope_geometry_passed')}), flush=True)
for p, digest in pins.items():
    if sha(p) != digest: raise ValueError('Frozen input changed during comparison')
result = {'schema': 'hoplite_r34_left_elbow_axial_comparison_probe/1',
          'scope': 'Separate ONE initial-pose comparison proposal only; not current or author-approved. Exact v4 body/tool/RH/feet/shield retained. Only the whole source-closed LH fist turned by one declared octagonal symmetry step with unchanged axial station/radius/channel/finger poses and positive underhand palm direction, then native LH circle refit. No scene save/case/cap/common-file edits.',
          'source': rec(SOURCE), 'inputs': [rec(p) for p in pins], 'script': rec(Path(__file__)),
          'source_initialized_task_bounds': solver.bounds, 'elapsed_s': time.monotonic() - clock,
          'native_trials': native, 'actual_geometry_trials': geometry, 'counts': counts,
          'best_geometry_safe_comparisons': safe, 'closest_geometry_refusals': failed,
          'limitations': ['A comparison needs complete final blade/shaft/head/contact/source checks and native pixel review before acceptance.', 'Future grip slide motion is not certified. The unchanged hand rotation/fingers/radius/channel preserve underhand role. LH cloth is separately reported; not universal zero.']}
if safe:
    best = H / 'out/left_elbow_orbit_best_comparison.json'
    if best.exists(): raise ValueError('Fresh standalone comparison only')
    best.write_text(json.dumps({'schema': 'hoplite_r34_left_elbow_axial_standalone_comparison/1', 'status': 'SEPARATE_COMPARISON_PROPOSAL_NOT_CURRENT_NOT_AUTHOR_APPROVED', 'source_probe': rec(Path(__file__)), 'source_v4': rec(SCENE), 'case': rec(CASE), 'proposal': safe[0]}, indent=2) + '\n')
    result['standalone_best'] = rec(best)
OUT.write_text(json.dumps(result, indent=2) + '\n')
print('LEFT_ELBOW_AXIAL_DONE', json.dumps({'report': rec(OUT), 'elapsed_s': result['elapsed_s'], 'native_trials': native, 'geometry_trials': geometry, 'counts': counts, 'safe_count': len(safe), 'best': result.get('standalone_best')}), flush=True)
