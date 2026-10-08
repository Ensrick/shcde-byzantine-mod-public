"""Test downward elbow branch with intact octagonal source-fist contacts.

These are the already documented R34 discrete shaft-orbit contacts. Original
fingers, shaft station, tool and all non-left-arm controls remain unchanged.
Only positive-up underhand orientations and unchanged physical guards are tested.
No scene is saved by a failed probe.
"""
import hashlib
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
    solver = ArmSolver(rig, key, bounds={'l': {'supination': (-65, 95)}})
    bpy.ops.wm.open_mainfile(filepath=str(SEED))
    rig = bpy.data.objects[g.RIG_NAME]
    solver.rig, solver.pb, solver.W = rig, rig.pose.bones, rig.matrix_world.copy()
    pb, W = solver.pb, solver.W
    names = ['upperarm_l', 'lowerarm_l', 'hand_l']
    bases = {n: pb[n].matrix_basis.copy() for n in names}
    Mh0 = (W @ pb['hand_l'].matrix).copy()
    tool = bpy.data.objects['B3_Shovel'].matrix_world.copy()
    rel = tool.inverted() @ Mh0
    S = (W @ pb['upperarm_l'].matrix).translation.copy()
    E0 = (W @ pb['lowerarm_l'].matrix).translation.copy()
    rows, valid = [], []
    for turn in [-90, -45, 0, 45, 90, 135, -135, 180]:
        Mh = tool @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ rel
        normal = (Mh.to_3x3() @ solver.axes['l'][2]).normalized()
        if normal.z < 0.1:
            rows.append({'grip_orbit_deg': turn, 'palm_up': normal.z, 'refusal': 'Overhand-facing contact rejected before fitting'})
            continue
        try:
            C, radius, axis = solver._circle('l', S, Mh.translation)
        except ValueError as ex:
            rows.append({'grip_orbit_deg': turn, 'palm_up': normal.z, 'refusal': str(ex)})
            continue
        v = E0 - C
        v = (v - axis * v.dot(axis)).normalized()
        w = axis.cross(v).normalized()
        for angle in [105, 120, 135, 150, 165, 180, 195, 210, 225, 240, 255]:
            for n in names:
                pb[n].matrix_basis = bases[n]
            bpy.context.view_layer.update()
            solver.previous_applied_twist.clear()
            E = C + radius * (v * math.cos(math.radians(angle)) + w * math.sin(math.radians(angle)))
            row = {'grip_orbit_deg': turn, 'swivel_deg': angle, 'palm_up': normal.z,
                   'elbow_world': list(E), 'pole_dot_rejected': (E-C).normalized().dot(v),
                   'wrist': wrist_decomp('l', S, E, Mh.translation, Mh.to_3x3(), solver.axes['l'])}
            try:
                solver.apply('l', Mh, E)
                audit = guard.audit(rig)
                row.update(guard_passed=audit['passed'], failures=audit['failures'], measured_left=audit['arms']['l'])
                if audit['passed']:
                    row['basis'] = {n: [list(r) for r in pb[n].matrix_basis] for n in names}
                    valid.append(row)
            except ValueError as ex:
                row.update(guard_passed=False, refusal=str(ex))
            rows.append(row)
    out = H / 'out'
    out.mkdir(exist_ok=True)
    path = out / 'underhand_opposite_probe_projected.json'
    assert not path.exists()
    path.write_text(json.dumps({'source_sha256': SHA, 'scene_saved': False,
                               'contact': 'Whole original source fist orbital symmetry; station/fingers/radial geometry unchanged.',
                               'rows': rows, 'valid': valid}, indent=2) + '\n', encoding='utf-8')
    print('UNDERHAND_OPPOSITE', json.dumps({'trials': len(rows), 'valid': [
        {k:r[k] for k in ['grip_orbit_deg','swivel_deg','palm_up','elbow_world']} for r in valid]}), flush=True)


if __name__ == '__main__':
    main()
