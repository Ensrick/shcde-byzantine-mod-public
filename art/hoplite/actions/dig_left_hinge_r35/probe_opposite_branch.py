"""Bounded diagnostic of the explicitly requested opposite elbow branch.

Physical guard/source calibration remain unchanged. Nothing is saved.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
R34 = H.parent / 'dig_reset_r34'
sys.path[:0] = [str(R34 / 'reference'), str(H.parent / 'dig_arm_push_r26')]
import guard_upper_body as g
from arm_solver import ArmSolver, wrist_decomp

SEED = R34 / 'out/initial_pose_v4.blend'
EXPECTED = '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    assert sha(SEED) == EXPECTED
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
    base = {name: pb[name].matrix_basis.copy() for name in names}
    hand = (W @ pb['hand_l'].matrix).copy()
    S = (W @ pb['upperarm_l'].matrix).translation
    E0 = (W @ pb['lowerarm_l'].matrix).translation
    C, radius, axis = solver._circle('l', S, hand.translation)
    v = (E0 - C).normalized()
    w = axis.cross(v).normalized()
    rows = []
    for angle in [0, 90, -90, 135, -135, 180]:
        for name in names:
            pb[name].matrix_basis = base[name]
        bpy.context.view_layer.update()
        solver.previous_applied_twist.clear()
        E = C + radius * (v * math.cos(math.radians(angle)) + w * math.sin(math.radians(angle)))
        row = {'swivel_deg': angle, 'elbow': list(E),
               'pole_dot_rejected': (E - C).normalized().dot(v),
               'opposite_hemisphere': (E - C).normalized().dot(v) < -0.2,
               'wrist': wrist_decomp('l', S, E, hand.translation, hand.to_3x3(), solver.axes['l'])}
        try:
            solver.apply('l', hand, E)
            audit = guard.audit(rig)
            row.update(native_guard_passed=audit['passed'], failures=audit['failures'],
                       measured_left=audit['arms']['l'])
        except ValueError as exc:
            row.update(native_guard_passed=False, refusal=str(exc))
        rows.append(row)
    out = H / 'out'
    out.mkdir(exist_ok=True)
    target = out / 'opposite_branch_probe.json'
    assert not target.exists()
    target.write_text(json.dumps({'source_sha256': EXPECTED, 'scene_saved': False,
                                 'shoulder': list(S), 'wrist': list(hand.translation),
                                 'baseline_elbow': list(E0), 'circle_center': list(C),
                                 'rows': rows}, indent=2) + '\n', encoding='utf-8')
    print('OPPOSITE_BRANCH', json.dumps([{k: r[k] for k in
                                          ['swivel_deg', 'elbow', 'opposite_hemisphere', 'native_guard_passed']}
                                         | {'refusal': r.get('refusal')} for r in rows]), flush=True)
    assert sha(SEED) == EXPECTED


if __name__ == '__main__':
    main()
