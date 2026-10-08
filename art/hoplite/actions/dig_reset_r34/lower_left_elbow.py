"""ONE static v4 correction: fixed hand/tool, source-length left elbow swivel.

Guard and solver calibrate on untouched p14 before loading the review checkpoint.
Only upperarm_l/lowerarm_l/hand_l bases may change; full hand world is preserved.
"""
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
sys.path[:0] = [str(H / 'reference'), str(H.parent / 'dig_arm_push_r26')]
import guard_upper_body as g
from arm_solver import ArmSolver


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rec(p):
    return {'path': p.relative_to(R).as_posix(), 'sha256': sha(p)}


def mm(m):
    return [list(row) for row in m]


def err(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


ap = argparse.ArgumentParser()
ap.add_argument('--swivel', type=float, help='Exact reviewed swivel; omit for a bounded read-only probe')
ap.add_argument('--out', required=True)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
out = (R / args.out).resolve()
assert out.is_relative_to(H / 'out') and not out.exists()
seed = H / 'out/initial_pose_v4.blend'
pins = {g.SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
        g.KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
        seed: '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e',
        H / 'case.json': '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61',
        Path(g.__file__): '2b20cd282bf7a82f8a4ee6b061f11cc349599fa50c9cd89e77518f14e1abeb59'}
for p, digest in pins.items():
    assert sha(p) == digest, p
bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
key = json.loads(g.KEY.read_bytes())
rig = bpy.data.objects[g.RIG_NAME]
guard = g.NativeGuard(rig, key)
solver = ArmSolver(rig, key, bounds={'l': {'supination': (-65, 95)}})
bpy.ops.wm.open_mainfile(filepath=str(seed))
rig = bpy.data.objects[g.RIG_NAME]
solver.rig = rig
solver.pb = rig.pose.bones
solver.W = rig.matrix_world.copy()
pb, W = solver.pb, solver.W
bases = {n: b.matrix_basis.copy() for n, b in pb.items()}
world = {n: (W @ b.matrix).copy() for n, b in pb.items()}
props = {n: bpy.data.objects[n].matrix_world.copy() for n in ('B3_Shovel', 'Byzantine_Left_Forearm_Shield')}
hand = world['hand_l'].copy()
S, E0 = world['upperarm_l'].translation.copy(), world['lowerarm_l'].translation.copy()
C, radius, axis = solver._circle('l', S, hand.translation)
v = (E0 - C).normalized()
w = axis.cross(v).normalized()
changed = {'upperarm_l', 'lowerarm_l', 'hand_l'}
rows = []
angles = [args.swivel] if args.swivel is not None else [float(n) for n in range(-60, 61, 2)]
for phi in angles:
    for n in changed:
        pb[n].matrix_basis = bases[n]
    solver.previous_applied_twist.clear()
    bpy.context.view_layer.update()
    E = C + radius * (v * math.cos(math.radians(phi)) + w * math.sin(math.radians(phi)))
    row = {'swivel_deg': phi, 'elbow_world': list(E), 'elbow_lowered_m': E0.z - E.z}
    try:
        solver.apply('l', hand, E)
        audit = guard.audit(rig)
        unchanged = {n: err(W @ pb[n].matrix, m) for n, m in world.items() if n not in changed}
        row.update(guard_passed=audit['passed'], guard_failures=audit['failures'],
                   hand_world_error=err(W @ pb['hand_l'].matrix, hand),
                   other_world_error=max(unchanged.values()),
                   prop_world_error=max(err(bpy.data.objects[n].matrix_world, m) for n, m in props.items()),
                   left_guard=audit.get('sides', {}).get('l', {}))
        if args.swivel is not None:
            assert row['elbow_lowered_m'] > .005
            assert audit['passed'] and row['hand_world_error'] <= 2e-5 and row['other_world_error'] <= 2e-5 and row['prop_world_error'] <= 2e-5
            native = H / 'out/initial_pose_v5.blend'
            assert not native.exists()
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(native), compress=True)
            old = json.loads((H / 'out/initial_pose_v4.json').read_bytes())
            old.update(schema='hoplite_r34_v5_initial_elbow_correction/1',
                       scene=rec(native), previous_initial=rec(seed),
                       scope='ONE static initial pose. Only left elbow swivel; full hands, tool, body, feet and shield remain v4.',
                       correction_script=rec(Path(__file__)),
                       correction=row, basis={n: mm(b.matrix_basis) for n, b in pb.items()},
                       author_approved=False, installed=False)
            (H / 'out/initial_pose_v5.json').write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8', newline='\n')
    except (ValueError, AssertionError) as ex:
        if args.swivel is not None:
            raise
        row.update(guard_passed=False, refusal=str(ex))
    rows.append(row)
result = {'scope': 'ONE static left elbow pole correction; no new motion or grip fit.',
          'source': rec(g.SOURCE), 'seed': rec(seed), 'script': rec(Path(__file__)),
          'baseline_elbow_world': list(E0), 'shoulder_world': list(S), 'wrist_world': list(hand.translation),
          'circle': {'center': list(C), 'radius_m': radius, 'axis': list(axis)}, 'rows': rows,
          'scene_saved': args.swivel is not None}
out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
print('ELBOW_PROBE', json.dumps({'report': rec(out), 'passing_lowered': [
    {k: q[k] for k in ('swivel_deg', 'elbow_lowered_m', 'elbow_world')} for q in rows if q['guard_passed'] and q['elbow_lowered_m'] > .005]}), flush=True)
for p, digest in pins.items():
    assert sha(p) == digest, p
