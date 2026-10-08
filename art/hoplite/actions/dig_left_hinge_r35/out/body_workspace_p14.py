"""Bounded p14 torso plus rigid-roll alternative, calibrated before mutations."""
import bpy
import hashlib
import itertools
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

OUT = H / 'out/body_workspace_p14.json'
SCENE = H / 'out/body_workspace_p14_candidate.blend'
PARAMS = H / 'out/body_workspace_p14_candidate.json'
if any(p.exists() for p in (OUT, SCENE, PARAMS)):
    raise ValueError('Fresh diagnostic outputs only')
K = json.loads(g.KEY.read_text(encoding='utf-8'))
rig = bpy.data.objects[g.RIG_NAME]
guard = g.NativeGuard(rig, K)
case = json.loads((R34 / 'case.json').read_text(encoding='utf-8'))
baseline = inspection.source_forearm_clearance(case)

def crossed(a, b):
    return {tuple(a['faces'][i]) for i, j in a['tree'].overlap(b['tree'])
            if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],
                                    [b['verts'][k] for k in b['faces'][j]]) == 'crossing'}

skin_source = crossed(c.evaluated_triangles(['Male_Peasant_Arms'], rig, 'l', distal=True),
                      c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig))
# Native body/leg helper is imported only AFTER untouched-p14 guard calibration.
import build_cycle as d
solver = ArmSolver(rig, K, bounds={s: {'supination': (-65, 65),
    'extension': (-25, 25), 'deviation_radial': (-12, 12)} for s in 'lr'})
d.solver = solver
v4 = R34 / 'out/initial_pose_v4.json'
v4data = json.loads(v4.read_text(encoding='utf-8'))
T4 = Matrix(v4data['shovel_world'])
head_names = [n for n in rig.pose.bones.keys() if 'head' in n.lower() or 'neck' in n.lower()]
head_local = {n: Matrix(v4data['basis'][n]) for n in head_names}
pins = {p: g._sha(p) for p in (g.SOURCE, g.KEY, Path(g.__file__), Path(inspection.__file__),
    Path(d.__file__), g.HELPERS / 'arm_solver.py', v4, H / 'case.json')}
rows, winners = [], []
t0 = time.monotonic()

def vv(v):
    return [float(x) for x in v]

def mm(m):
    return [vv(r) for r in m]

def candidates(side, Mh):
    S = solver._shoulder(side)
    C, radius, axis = solver._circle(side, S, Mh.translation)
    neutral = Mh.translation - (Mh.to_3x3() @ solver.axes[side][0]).normalized() * solver.lengths[side][1]
    v = neutral - C
    v -= axis * v.dot(axis)
    if v.length < 1e-8:
        return []
    v.normalize()
    w = axis.cross(v).normalized()
    down = Vector((0, 0, -1))
    down -= axis * down.dot(axis)
    down.normalize()
    options = []
    for phi in (0, -5, 5, -10, 10, -20, 20):
        E = C + radius * (v * math.cos(math.radians(phi)) + w * math.sin(math.radians(phi)))
        wrist = wrist_decomp(side, S, E, Mh.translation, Mh.to_3x3(), solver.axes[side])
        ellipse = (wrist['extension'] / 25) ** 2 + (wrist['deviation_radial'] / 12) ** 2
        down_dot = (E - C).normalized().dot(down)
        flex = 180 - math.degrees((S - E).angle(Mh.translation - E))
        if abs(wrist['supination']) <= 65 and ellipse <= 1 and 3 <= flex <= 150 and (side != 'l' or down_dot > 0):
            options.append((ellipse + abs(wrist['supination']) / 650, E,
                {'phi_neutral_deg': phi, 'E_world_m': vv(E), 'wrist': wrist,
                 'ellipse': ellipse, 'projected_down_pole_dot': down_dot, 'elbow_flex_deg': flex}))
    return sorted(options, key=lambda r: r[0])[:3]

placements = [('protected_p14', 0, 0), ('p14_crouch_10cm', .10, 0),
              ('p14_forward_10cm_drop5cm', .05, -.10)]
done = False
for placement, drop, forward in placements:
    p = {n: 0.0 for n in ('lean', 'shift', 'turn', 'shoulder_l', 'shoulder_r', 'shoulder_drop_l', 'shoulder_drop_r')}
    p.update(drop=drop, forward=forward)
    try:
        knees = d.body(p, legs=True)
    except ValueError as ex:
        rows.append({'placement': placement, 'refusal': 'original_native_plant', 'message': str(ex)})
        continue
    for n, M in head_local.items():
        d.pb[n].matrix_basis = M
    bpy.context.view_layer.update()
    BODY = {n: b.matrix_basis.copy() for n, b in d.pb.items()}
    for roll, orbit_l, orbit_r in itertools.product((0, -15, 15), (-45, 0), (0, 45)):
        if time.monotonic() - t0 > 38:
            done = True
            break
        for n, M in BODY.items():
            d.pb[n].matrix_basis = M
        bpy.context.view_layer.update()
        tool = T4 @ Matrix.Rotation(math.radians(roll - 32.5), 4, 'Z')
        tool.translation = T4.translation
        d.shovel.matrix_world = tool
        contacts = {}
        for side, orbit in (('l', orbit_l), ('r', orbit_r)):
            G = Matrix.Rotation(math.radians(orbit), 4, 'Z') @ solver.grip_rel[side]
            if side == 'l':
                G.translation.z -= .18
            contacts[side] = G
        hands = {s: tool @ contacts[s] for s in 'lr'}
        palms = {s: (hands[s].to_3x3() @ solver.axes[s][2]).normalized().z for s in 'lr'}
        row = {'placement': placement, 'native_body_params': p, 'knees_deg': knees,
               'rigid_tool_roll_deg': roll, 'LH_source_orbit_deg': orbit_l, 'RH_source_orbit_deg': orbit_r,
               'LH_source_slide_m': .18, 'world_palm_z': palms}
        if palms['l'] < .1 or palms['r'] > -.1:
            row['refusal'] = 'source_wrap_roles'
            rows.append(row)
            continue
        try:
            options = {s: candidates(s, hands[s]) for s in 'lr'}
        except ValueError as ex:
            row.update(refusal='native_reach', message=str(ex))
            rows.append(row)
            continue
        if not all(options.values()):
            row.update(refusal='no_frozen_wrist_down_circle', candidate_counts={s: len(options[s]) for s in 'lr'})
            rows.append(row)
            continue
        trials = []
        for L, R in itertools.product(options['l'], options['r']):
            if time.monotonic() - t0 > 38:
                done = True
                break
            for n, M in BODY.items():
                d.pb[n].matrix_basis = M
            bpy.context.view_layer.update()
            solver.previous_applied_twist.clear()
            detail = {'left': L[2], 'right': R[2]}
            try:
                solver.apply('l', hands['l'], L[1])
                solver.apply('r', hands['r'], R[1])
            except ValueError as ex:
                detail.update(refusal='native_apply', message=str(ex))
                trials.append(detail)
                continue
            audit = guard.audit(rig)
            detail['guard_passed'] = audit['passed']
            detail['guard_failures'] = audit['failures']
            if not audit['passed']:
                trials.append(detail)
                continue
            containment = inspection.candidate_forearm_clearance(case, baseline)
            detail['new_enclosed_forearm_counts'] = {s: {
                'centres': len(containment['source_identity_comparisons'][s]['new_inside_centerline_sample_ids']),
                'skin': len(containment['source_identity_comparisons'][s]['new_inside_forearm_skin_vertex_ids'])} for s in 'lr'}
            if not containment['passed']:
                detail['refusal'] = 'forearm_enclosure'
                trials.append(detail)
                continue
            coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
            skin = c.evaluated_triangles(['Male_Peasant_Arms'], rig, 'l', distal=True)
            new_skin = crossed(skin, coat) - skin_source
            detail['new_LH_skin_faces'] = [list(f) for f in sorted(new_skin)]
            shield_mesh = c.evaluated_triangles([d.shield.name], rig)
            counts = {}
            for side in 'lr':
                arm = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + side.upper()], rig, side, distal=True)
                counts[side + '_cuirass'] = c.overlap_report(arm, coat)['narrow_phase']
                counts[side + '_shield'] = c.overlap_report(arm, shield_mesh)['narrow_phase']
            detail['actual_equipment_pairs'] = counts
            passed = not new_skin and not any(counts[k][n] for k in ('l_shield', 'r_shield', 'r_cuirass')
                for n in ('crossing', 'coplanar_overlap', 'touching', 'degenerate'))
            detail['actual_geometry_pass'] = passed
            trials.append(detail)
            if passed:
                winner = {**row, **detail, 'guard': audit, 'forearm_clearance': containment,
                    'basis': {n: mm(b.matrix_basis) for n, b in d.pb.items()},
                    'shovel_world': mm(tool), 'shield_world': mm(d.shield.matrix_world),
                    'head_local_basis_error': max(c.matrix_error(d.pb[n].matrix_basis, M)[2] for n, M in head_local.items()),
                    'feet_world_errors': {s: c.matrix_error(d.W @ d.pb['foot_' + s].matrix, d.foot_M[s]) for s in 'lr'},
                    'complete_contact_errors': {s: c.matrix_error(d.W @ d.pb['hand_' + s].matrix, hands[s]) for s in 'lr'}}
                # A concrete provisional native is saved only after both frozen
                # guards, source containment and original distal mesh rules pass.
                for obj in (rig, d.shovel, d.shield, d.soil):
                    obj.animation_data_clear()
                bpy.context.scene.frame_start = bpy.context.scene.frame_end = 1
                bpy.context.scene.frame_set(1)
                bpy.context.preferences.filepaths.save_version = 0
                bpy.ops.wm.save_as_mainfile(filepath=str(SCENE), compress=True)
                winner.update(scene=g._receipt(SCENE), independently_reopened=False,
                              author_approved=False, installed=False)
                PARAMS.write_text(json.dumps(winner, indent=2) + '\n', encoding='utf-8', newline='\n')
                winners.append(winner)
                done = True
                break
        row['native_trials'] = trials
        rows.append(row)
        if done:
            break
    if done:
        break
for file, digest in pins.items():
    if g._sha(file) != digest:
        raise ValueError('Pinned input changed: ' + file.name)
OUT.write_text(json.dumps({'scope': 'BOUNDED_P14_BODY_RIGID_TOOLROLL_DIAGNOSTIC; no authority or author approval.',
    'inputs': [g._receipt(p) for p in pins], 'script': g._receipt(Path(__file__)),
    'elapsed_fit_s': time.monotonic() - t0, 'physical_native_guard_unchanged': True,
    'rows': rows, 'winners': winners, 'candidate_scene_saved': bool(winners)}, indent=2) + '\n', encoding='utf-8', newline='\n')
print('P14_BODY_WORKSPACE_DONE', json.dumps({'report': g._receipt(OUT), 'elapsed_fit_s': time.monotonic() - t0,
    'contexts': len(rows), 'winners': len(winners), 'saved': str(SCENE.relative_to(H)) if winners else None}), flush=True)
