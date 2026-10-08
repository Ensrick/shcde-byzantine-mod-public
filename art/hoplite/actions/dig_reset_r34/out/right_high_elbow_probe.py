"""Fixed-body/right-hand native elbow-circle diagnostic only; no scene save."""
import bpy, json, math, sys, time
from pathlib import Path
from mathutils import Matrix, Vector
H = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H / 'reference'))
import guard_upper_body as g
from arm_solver import ArmSolver
import validate_cycle as c
import inspect_initial as inspection
K = json.loads(g.KEY.read_text(encoding='utf-8'))
casepath = H / 'case.json'
case = json.loads(casepath.read_text(encoding='utf-8'))
rig = bpy.data.objects[g.RIG_NAME]
guard = g.NativeGuard(rig, K)
solver = ArmSolver(rig, K, bounds={'l': {'supination': (-65, 95)}})
sourceContain = inspection.source_forearm_clearance(case)
scene = H / 'out/initial_pose_v4.blend'
params = H / 'out/initial_pose_v4.json'
cameraReceipt = H / 'out/waist_compensated_review_cpu/render_manifest.json'
pins = {p: g._sha(p) for p in (g.SOURCE, g.KEY, Path(g.__file__),
    g.HELPERS / 'arm_solver.py', Path(inspection.__file__),
    g.HELPERS / 'validate_cycle.py', scene, params, casepath, cameraReceipt)}
if pins[scene] != '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e':
    raise ValueError('Exact v4 is required')
bpy.ops.wm.open_mainfile(filepath=str(scene))
rig = bpy.data.objects[g.RIG_NAME]
pb = rig.pose.bones
W = rig.matrix_world.copy()
solver.rig, solver.pb, solver.W = rig, pb, W
BASE = {n: p.matrix_basis.copy() for n, p in pb.items()}
WORLD = {n: W @ p.matrix for n, p in pb.items()}
Mh = WORLD['hand_r'].copy()
T = bpy.data.objects['B3_Shovel'].matrix_world.copy()
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
shieldM = shield.matrix_world.copy()
S = WORLD['upperarm_r'].translation.copy()
E0 = WORLD['lowerarm_r'].translation.copy()
F = Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up'])
invF = F.inverted()
h0 = (invF @ (E0-S)).z
C, radius, u = solver._circle('r', S, Mh.translation)
v = E0-C
v -= u*v.dot(u)
v.normalize()
w = u.cross(v)
cameraRaw = json.loads(cameraReceipt.read_text(encoding='utf-8'))
cameraUp = Matrix(cameraRaw['cameras']['front34']['matrix_world']).to_3x3().col[1].normalized()
pixelScale = cameraRaw['size_px'] / cameraRaw['cameras']['front34']['ortho_scale']
def vv(v): return [float(x) for x in v]
def mm(M): return [vv(r) for r in M]
def reset():
    for n, M in BASE.items(): pb[n].matrix_basis = M
    bpy.context.view_layer.update()
clock = time.monotonic()
rows, winners = [], []
guardpasses = meshtrials = 0
for delta in [sign*i for i in range(2, 41, 2) for sign in (-1, 1)]:
    if time.monotonic()-clock > 43: break
    reset()
    E = C + radius*(v*math.cos(math.radians(delta))+w*math.sin(math.radians(delta)))
    row = {'circle_offset_from_v4_deg': delta, 'E_world': vv(E),
        'world_elbow_down_m': E0.z-E.z,
        'torso_elbow_up_m': (invF@(E-S)).z,
        'torso_lowering_from_v4_m': h0-(invF@(E-S)).z,
        'front34_projected_elbow_down_pixels': -(E-E0).dot(cameraUp)*pixelScale}
    solver.previous_applied_twist = {}
    try:
        solver.apply('r', Mh, E)
    except ValueError as ex:
        row.update(rejected='native_source_task_apply', failure=str(ex))
        rows.append(row)
        continue
    audit = guard.audit(rig)
    a = audit['arms']['r']
    row.update(full_NativeGuard_pass=audit['passed'], guard_failures=audit['failures'],
        RH_wrist=a['wrist'], RH_ellipse=a['wrist_ellipse'],
        RH_humerus_roll=a['humerus_neutral_transported_roll_deg'])
    if not audit['passed']:
        rows.append(row)
        continue
    guardpasses += 1
    if row['world_elbow_down_m'] <= 0:
        rows.append(row)
        continue
    meshtrials += 1
    currentContain = inspection.candidate_forearm_clearance(case, sourceContain)
    arms = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_R'], rig, 'r', distal=True)
    coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
    backshield = c.evaluated_triangles([shield.name], rig)
    if not all(x['faces'] for x in (arms, coat, backshield)):
        raise ValueError('Empty actual mesh selection refuses diagnostic')
    coatPairs = c.overlap_report(arms, coat)['narrow_phase']
    shieldPairs = c.overlap_report(arms, backshield)['narrow_phase']
    frozenMax = max(c.matrix_error(W@pb[n].matrix, WORLD[n])[2]
        for n in pb.keys() if n not in ('upperarm_r', 'lowerarm_r', 'hand_r'))
    row.update(RH_combined_cuirass=coatPairs, RH_combined_shield=shieldPairs,
        forearm_containment_pass=currentContain['passed'],
        new_RH_inside_skin_ids=currentContain['source_identity_comparisons']['r']['new_inside_forearm_skin_vertex_ids'],
        new_RH_inside_center_ids=currentContain['source_identity_comparisons']['r']['new_inside_centerline_sample_ids'],
        full_hand_errors={s: c.matrix_error(W@pb['hand_'+s].matrix, WORLD['hand_'+s]) for s in 'lr'},
        frozen_other_bone_world_max_element_error=frozenMax,
        tool_matrix_error=c.matrix_error(bpy.data.objects['B3_Shovel'].matrix_world, T),
        shield_matrix_error=c.matrix_error(shield.matrix_world, shieldM))
    row['actual_geometry_pass'] = currentContain['passed'] and not any(
        pairs[n] for pairs in (coatPairs, shieldPairs)
        for n in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'))
    if row['actual_geometry_pass']:
        row['full_basis'] = {n: mm(p.matrix_basis) for n, p in pb.items()}
        row['full_world_hands'] = {s: mm(W@pb['hand_'+s].matrix) for s in 'lr'}
        winners.append(row)
        print('RH_SAFE_LOCAL', json.dumps({k: v for k, v in row.items()
            if k not in ('full_basis', 'full_world_hands')}), flush=True)
    rows.append(row)
for p, digest in pins.items():
    if g._sha(p) != digest: raise ValueError('Pinned input changed '+p.name)
winners.sort(key=lambda q: (-q['front34_projected_elbow_down_pixels'], -q['world_elbow_down_m']))
winners = winners[:3]
out = H / 'out/right_high_elbow_probe.json'
if out.exists(): raise ValueError('Fresh report only')
out.write_text(json.dumps({'scope': 'DIAGNOSTIC_NOT_ACCEPTANCE. ONE INITIAL POSE, fixed full hands/tool/body/LH/feet/shield. Only original-length RH elbow circle. Immutable p14-initialized original solver and frozen stricter guard. No scene save or authority edits; requires author elbow clarification and pixels.',
    'inputs': [g._receipt(p) for p in pins], 'script': g._receipt(Path(__file__)),
    'attempts': len(rows), 'guardpasses': guardpasses, 'actualmesh_trials': meshtrials,
    'elapsed_s': time.monotonic()-clock, 'v4_shoulder_world': vv(S),
    'v4_elbow_world': vv(E0), 'v4_torso_elbow_up_m': h0,
    'winners': winners, 'rows': rows, 'scene_saved': False}, indent=2)+'\n', encoding='utf-8', newline='\n')
print('RH_PROBE_DONE', json.dumps({'report': g._receipt(out), 'attempts': len(rows),
    'guardpasses': guardpasses, 'meshtrials': meshtrials, 'winners': len(winners)}), flush=True)
