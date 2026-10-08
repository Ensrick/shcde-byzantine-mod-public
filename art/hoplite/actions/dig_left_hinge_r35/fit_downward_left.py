"""Bounded left-only fit on the downward elbow hemisphere.

Uses the frozen R34 physical guard unchanged. The old R20 tucked-arm task's
positive-only wrist-extension preference is replaced by that existing guard's
symmetric physical interval for this new opposite-bend stance. No physical cap
is widened. Whole fists use only proven source wood-octant contacts.
"""
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
R34 = H.parent / 'dig_reset_r34'
sys.path[:0] = [str(R34 / 'reference'), str(H.parent / 'dig_arm_push_r26')]
import guard_upper_body as g
from arm_solver import ArmSolver, wrist_decomp

SEED = R34 / 'out/initial_pose_v4.blend'
SHA = '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'


def main():
    assert hashlib.sha256(SEED.read_bytes()).hexdigest() == SHA
    bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
    key = json.loads(g.KEY.read_bytes())
    rig = bpy.data.objects[g.RIG_NAME]
    guard = g.NativeGuard(rig, key)
    solver = ArmSolver(rig, key, bounds={'l': {'supination': (-65, 65), 'extension': (-25, 25), 'deviation_radial': (-12, 12)}})
    bpy.ops.wm.open_mainfile(filepath=str(SEED))
    rig = bpy.data.objects[g.RIG_NAME]
    solver.rig, solver.pb, solver.W = rig, rig.pose.bones, rig.matrix_world.copy()
    pb, W = solver.pb, solver.W
    names = ['clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l']
    bases = {n: pb[n].matrix_basis.copy() for n in names}
    world = {n: W @ pb[n].matrix for n in pb.keys()}
    tool = bpy.data.objects['B3_Shovel'].matrix_world.copy()
    hand0 = world['hand_l'].copy()
    rel = tool.inverted() @ hand0
    body = Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up'])
    up, back = body.col[2].to_3d(), body.col[1].to_3d()
    down = Vector((0, 0, -1))
    valid, counts, closest = [], {}, []

    def count(reason):
        counts[reason] = counts.get(reason, 0) + 1

    for turn, pro, dep, axial in itertools.product([0, -45, -90, -135], [-8, -4, 0, 4, 8], [-4, 0, 4], [-.18, -.15, -.12, -.09, -.06, -.03, 0]):
        if math.hypot(pro, dep) > 8:
            continue
        for n in names:
            pb[n].matrix_basis = bases[n]
        pb['clavicle_l'].matrix_basis = Matrix(key['basis']['clavicle_l'])
        bpy.context.view_layer.update()
        pivot = (W @ pb['clavicle_l'].matrix).translation.copy()
        solver._rotate_world('clavicle_l', Matrix.Rotation(math.radians(dep), 3, back), pivot)
        solver._rotate_world('clavicle_l', Matrix.Rotation(math.radians(-pro), 3, up), pivot)
        clav = pb['clavicle_l'].matrix_basis.copy()
        S = (W @ pb['upperarm_l'].matrix).translation.copy()
        contact = Matrix.Rotation(math.radians(turn), 4, 'Z') @ rel
        contact.translation.z += axial
        hand = tool @ contact
        palm = (hand.to_3x3() @ solver.axes['l'][2]).normalized().z
        if palm < .1:
            count('underhand_role')
            continue
        try:
            C, radius, axis = solver._circle('l', S, hand.translation)
        except ValueError:
            count('reach')
            continue
        v = (down - axis * down.dot(axis)).normalized()
        w = axis.cross(v).normalized()
        for phi in [-60, -45, -30, -15, 0, 15, 30, 45, 60]:
            pb['clavicle_l'].matrix_basis = clav
            for n in names[1:]:
                pb[n].matrix_basis = bases[n]
            bpy.context.view_layer.update()
            solver.previous_applied_twist.clear()
            E = C + radius * (v * math.cos(math.radians(phi)) + w * math.sin(math.radians(phi)))
            measure = wrist_decomp('l', S, E, hand.translation, hand.to_3x3(), solver.axes['l'])
            score = (measure['extension']/25)**2 + (measure['deviation_radial']/12)**2 + max(0, abs(measure['supination'])-65)**2/100
            closest.append({'score': score, 'turn': turn, 'pro': pro, 'dep': dep, 'axial': axial, 'phi': phi, 'wrist': measure, 'E': list(E)})
            closest.sort(key=lambda row: row['score'])
            closest = closest[:5]
            if abs(measure['supination']) > 65 or (measure['extension']/25)**2 + (measure['deviation_radial']/12)**2 > 1:
                count('physical_wrist_analytic')
                continue
            try:
                solver.apply('l', hand, E)
                audit = guard.audit(rig)
                if not audit['passed']:
                    for failure in audit['failures']:
                        count(failure['check'])
                    continue
                error = max(max(abs((W @ pb[n].matrix)[i][j] - M[i][j]) for i in range(4) for j in range(4))
                            for n, M in world.items() if n not in names and not any(n.startswith(p) for p in
                            ['thumb_', 'index_', 'middle_', 'ring_', 'pinky_']))
                if error > 2e-5:
                    raise RuntimeError('Non-left-arm world pose changed')
                valid.append({'grip_orbit_deg': turn, 'axial_toward_blade_m': axial, 'source_clav_protraction_deg': pro,
                              'source_clav_depression_deg': dep, 'down_pole_offset_deg': phi,
                              'pole_down_dot': (E-C).normalized().dot(v), 'elbow_world': list(E),
                              'palm_up': palm, 'guard': audit, 'protected_world_error': error,
                              'basis': {n: [list(r) for r in pb[n].matrix_basis] for n in names},
                              'hand_world': [list(r) for r in W @ pb['hand_l'].matrix]})
            except ValueError as ex:
                count(str(ex).split(':')[0])
    out = H / 'out'
    out.mkdir(exist_ok=True)
    target = out / 'downward_left_fit_upper_axial.json'
    assert not target.exists()
    target.write_text(json.dumps({'source_sha256': SHA, 'scene_saved': False,
                                 'physical_guard_unchanged': True, 'counts': counts, 'closest': closest, 'valid': valid}, indent=2) + '\n', encoding='utf-8')
    print('DOWNWARD_LEFT', json.dumps({'counts': counts, 'valid': len(valid), 'closest': closest[:1], 'examples': [
        {k:r[k] for k in ['grip_orbit_deg','source_clav_protraction_deg','source_clav_depression_deg','down_pole_offset_deg','elbow_world']} for r in valid[:8]]}), flush=True)


if __name__ == '__main__':
    main()
