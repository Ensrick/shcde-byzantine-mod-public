"""Bounded native torso/tool workspace diagnostic; no shared edits or scene saves."""
import bpy
import hashlib
import json
import math
import sys
import time
from pathlib import Path
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent.parent
R34 = H.parent / 'dig_reset_r34'
sys.path[:0] = [str(R34 / 'reference'), str(H.parent / 'dig_arm_push_r26')]
import guard_upper_body as g
import inspect_initial as inspection
import validate_cycle as c
from arm_solver import ArmSolver, wrist_decomp

OUT = H / 'out/body_workspace_alternative.json'
if OUT.exists():
    raise ValueError('Fresh diagnostic report only')
K = json.loads(g.KEY.read_text(encoding='utf-8'))
rig = bpy.data.objects[g.RIG_NAME]
guard = g.NativeGuard(rig, K)
solver = ArmSolver(rig, K, bounds={'l': {'supination': (-65, 65),
    'extension': (-25, 25), 'deviation_radial': (-12, 12)}})
case = json.loads((R34 / 'case.json').read_text(encoding='utf-8'))
baseline = inspection.source_forearm_clearance(case)

def crossed(a, b):
    return {tuple(a['faces'][i]) for i, j in a['tree'].overlap(b['tree'])
            if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],
                                    [b['verts'][k] for k in b['faces'][j]]) == 'crossing'}

skin_source = crossed(c.evaluated_triangles(['Male_Peasant_Arms'], rig, 'l', distal=True),
                      c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig))
seed = R34 / 'out/initial_pose_v4.blend'
pins = {p: g._sha(p) for p in (g.SOURCE, g.KEY, Path(g.__file__),
    Path(inspection.__file__), g.HELPERS / 'arm_solver.py', seed, H / 'case.json')}
bpy.ops.wm.open_mainfile(filepath=str(seed))
rig = bpy.data.objects[g.RIG_NAME]
pb, W = rig.pose.bones, rig.matrix_world.copy()
solver.rig, solver.pb, solver.W = rig, pb, W
BASE = {n: p.matrix_basis.copy() for n, p in pb.items()}
WORLD = {n: W @ p.matrix for n, p in pb.items()}
tool_o = bpy.data.objects['B3_Shovel']
tool0 = tool_o.matrix_world.copy()
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
mount = (W @ pb['spine_02'].matrix).inverted() @ shield.matrix_world
contacts = {'l': Matrix.Rotation(math.radians(-45), 4, 'Z') @ tool0.inverted() @ WORLD['hand_l'],
            'r': tool0.inverted() @ WORLD['hand_r']}
F = Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up'])
left, back = F.col[0].to_3d().normalized(), F.col[1].to_3d().normalized()
front = Vector((-.342020, -.939693, 0)).normalized()
guide = Vector((.07192056, -.09701019, .81857175))
rows, winners = [], []
t0 = time.monotonic()

def vv(v):
    return [float(x) for x in v]

def mm(m):
    return [vv(r) for r in m]

# These rotations act through existing native spine01/descendants. No bone
# translation, scale, rest-length or parent change is introduced.
for pitch, bank in ((0, 0), (-10, 10), (10, -10), (-20, 20), (20, -20),
                    (-10, -10), (10, 10)):
    for translation in (0, .04, .08):
        if time.monotonic() - t0 > 28:
            break
        for name, M in BASE.items():
            pb[name].matrix_basis = M
        bpy.context.view_layer.update()
        pivot = (W @ pb['spine_01'].matrix).translation.copy()
        solver._rotate_world('spine_01', Matrix.Rotation(math.radians(pitch), 3, left), pivot)
        solver._rotate_world('spine_01', Matrix.Rotation(math.radians(bank), 3, back), pivot)
        tool = tool0.copy()
        tool.translation += front * translation
        tool_o.matrix_world = tool
        shield.matrix_world = W @ pb['spine_02'].matrix @ mount
        bpy.context.view_layer.update()
        solver.previous_applied_twist.clear()
        row = {'spine01_pitch_about_initial_torso_left_deg': pitch,
               'spine01_bank_about_initial_torso_back_deg': bank,
               'rigid_tool_original_front_translation_m': translation}
        hands = {s: tool @ contacts[s] for s in 'lr'}
        try:
            Er, right = solver.solve('r', hands['r'], WORLD['lowerarm_r'].translation + front * translation)
            solver.apply('r', hands['r'], Er)
            S = (W @ pb['upperarm_l'].matrix).translation.copy()
            C, radius, axis = solver._circle('l', S, hands['l'].translation)
        except ValueError as ex:
            row.update(refusal='right_or_reach', message=str(ex))
            rows.append(row)
            continue
        # A neutral forearm projected onto the actual native elbow circle gives
        # a local down-branch witness without broad whole-circle fitting.
        desired = hands['l'].translation - (hands['l'].to_3x3() @ solver.axes['l'][0]).normalized() * solver.lengths['l'][1]
        v = desired - C
        v -= axis * v.dot(axis)
        if v.length < 1e-8:
            row['refusal'] = 'singular_down_reference'
            rows.append(row)
            continue
        v.normalize()
        w = axis.cross(v).normalized()
        local = []
        for phi in (0, -5, 5, -10, 10):
            if time.monotonic() - t0 > 28:
                break
            E = C + radius * (v * math.cos(math.radians(phi)) + w * math.sin(math.radians(phi)))
            wrist = wrist_decomp('l', S, E, hands['l'].translation, hands['l'].to_3x3(), solver.axes['l'])
            detail = {'neutral_down_circle_offset_deg': phi, 'E_world_m': vv(E), 'wrist': wrist}
            ellipse = (wrist['extension'] / 25) ** 2 + (wrist['deviation_radial'] / 12) ** 2
            detail['wrist_ellipse'] = ellipse
            if abs(wrist['supination']) > 65 or ellipse > 1 or E.z > hands['l'].translation.z + .20:
                detail['refusal'] = 'physical_wrist_or_high_elbow'
                local.append(detail)
                continue
            for name in ('upperarm_l', 'lowerarm_l', 'hand_l'):
                pb[name].matrix_basis = BASE[name]
            bpy.context.view_layer.update()
            solver.previous_applied_twist.pop('l', None)
            try:
                solver.apply('l', hands['l'], E)
            except ValueError as ex:
                detail.update(refusal='native_apply', message=str(ex))
                local.append(detail)
                continue
            audit = guard.audit(rig)
            detail['guard_passed'] = audit['passed']
            detail['guard_failures'] = audit['failures']
            if not audit['passed']:
                local.append(detail)
                continue
            containment = inspection.candidate_forearm_clearance(case, baseline)
            comparisons = containment['source_identity_comparisons']
            detail['new_enclosed_forearm_counts'] = {
                s: {'centres': len(comparisons[s]['new_inside_centerline_sample_ids']),
                    'skin': len(comparisons[s]['new_inside_forearm_skin_vertex_ids'])} for s in 'lr'}
            detail['forearm_passed'] = containment['passed']
            if not containment['passed']:
                local.append(detail)
                continue
            coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
            skin = c.evaluated_triangles(['Male_Peasant_Arms'], rig, 'l', distal=True)
            new_skin = crossed(skin, coat) - skin_source
            detail['new_LH_skin_faces'] = [list(f) for f in sorted(new_skin)]
            counts = {}
            shield_mesh = c.evaluated_triangles([shield.name], rig)
            for s in 'lr':
                arm = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + s.upper()], rig, s, distal=True)
                counts[s + '_shield'] = c.overlap_report(arm, shield_mesh)['narrow_phase']
                counts[s + '_cuirass'] = c.overlap_report(arm, coat)['narrow_phase']
            detail['actual_equipment_pairs'] = counts
            permitted = not new_skin and not any(counts[k][n] for k in ('l_shield', 'r_shield', 'r_cuirass')
                                                 for n in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'))
            detail['actual_geometry_pass'] = permitted
            detail['head_local_basis_error'] = max(c.matrix_error(pb[n].matrix_basis, BASE[n])[2]
                                                   for n in pb.keys() if n.startswith(('neck', 'head')))
            detail['feet_world_error'] = max(c.matrix_error(W @ pb['foot_' + s].matrix, WORLD['foot_' + s])[2] for s in 'lr')
            detail['hand_target_error'] = {s: c.matrix_error(W @ pb['hand_' + s].matrix, hands[s]) for s in 'lr'}
            if permitted:
                detail['full_basis'] = {n: mm(p.matrix_basis) for n, p in pb.items()}
                detail['tool_world'] = mm(tool)
                detail['shield_world'] = mm(shield.matrix_world)
                detail['guard'] = audit
                winners.append({**row, **detail})
            local.append(detail)
        row['left_down_branch_trials'] = local
        rows.append(row)
    if time.monotonic() - t0 > 28 or winners:
        break
for p, digest in pins.items():
    if g._sha(p) != digest:
        raise ValueError('Pinned source changed: ' + p.name)
OUT.write_text(json.dumps({'scope': 'BOUNDED_BODY_WORKSPACE_DIAGNOSTIC; no authority, scene save, pixel or acceptance claim.',
    'source': g._receipt(seed), 'inputs': [g._receipt(p) for p in pins],
    'script': g._receipt(Path(__file__)), 'elapsed_fit_s': time.monotonic() - t0,
    'physical_guard_unchanged': True, 'head_local_and_source_feet_protected': True,
    'declared_contacts': 'LH intact underhand source fist -45 degrees from v4 at unchanged18cm source slide; RH v4 complete tool-relative matrix unchanged.',
    'rows': rows, 'winners': winners, 'scene_saved': False}, indent=2) + '\n', encoding='utf-8', newline='\n')
print('BODY_WORKSPACE_ALTERNATIVE', json.dumps({'report': g._receipt(OUT), 'fit_seconds': time.monotonic() - t0,
    'contexts': len(rows), 'winners': len(winners), 'summary': [{k: v for k, v in r.items() if k != 'left_down_branch_trials'} for r in rows]}), flush=True)
