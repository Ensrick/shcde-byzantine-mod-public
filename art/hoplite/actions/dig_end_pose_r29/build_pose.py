"""Build one static end-of-shove pose on the approved p14 scene.

No interpolation, keys, action, recovery or sprite export is authored here.
Use Blender headlessly with p14.blend, then -- --params PARAMS --out SCENE.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SOURCE = REPO / 'art/hoplite/actions/dig_r20/out/key/p14.blend'
SOURCE_SHA = '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--params', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve() or sha(SOURCE) != SOURCE_SHA:
        raise RuntimeError('Load the exact approved p14 source; never the rejected animation')
    destination = args.out.resolve()
    if not destination.is_relative_to((HERE / 'out').resolve()):
        raise RuntimeError('Save only an isolated R29 candidate under its out folder')
    cfg = json.loads(args.params.read_text())
    p = cfg['params']
    source_axis=bpy.data.objects['B3_Shovel'].matrix_world.to_3x3().normalized().col[2]
    source_pitch=math.degrees(math.asin(abs(source_axis.z)))
    if not 30 <= p['pitch'] <= source_pitch+.001 or not -.15 <= p['tip'][2] <= -.075:
        raise ValueError('Endpoint must keep the working slant and enter the ground at least7.5cm')
    if not 0 <= p['slide_l'] <= .42:
        raise ValueError('Refuse contact travel beyond this static workspace')
    if (not 0 <= p['lean'] <= 12 or not 0 <= p['drop'] <= .14
            or abs(p['shift'])>.075 or abs(p['forward'])>.05):
        raise ValueError('Body accommodation exceeds this static study')
    # The existing native body/FK and original bounded elbow fitter are reused;
    # its trajectory and pose(t) are deliberately never called.
    sys.path.insert(0, str(HERE.parent / 'dig_arm_push_r26'))
    import build_cycle as native
    from contact_path import contact_matrix
    from arm_solver import wrist_decomp
    for obj in (native.rig, native.shovel, native.soil, native.shield):
        obj.animation_data_clear()
    bpy.context.scene.frame_start = bpy.context.scene.frame_end = 1
    bpy.context.scene.frame_set(1)
    native.solver.selection_interior_margin_deg = .05
    knees = native.body(p, legs=True)
    T = native.tool_from_tip(p)
    native.shovel.matrix_world = T
    native.solver.clearance = native.clearance_factory()
    native.solver.minimum_clearance = {'torso': .02, 'shield': .05}
    native.solver.preferred_clearance = {'torso': .035, 'shield': .075}
    native.solver.guide_weight = 1000
    arms = {}
    for side in 'lr':
        target = T @ contact_matrix(native.G[side], side, p['slide_l'])
        guide = Vector(cfg['elbow_guides_world'][side])
        # This is a frozen, already fitted destination. Apply its exact elbow
        # instead of selecting a nearby circle point again. apply() independently
        # rejects reach, segment-length and original wrist/elbow limit violations.
        native.solver.apply(side, target, guide)
        actual = native.W @ native.pb['hand_' + side].matrix
        S = native.W @ native.pb['upperarm_' + side].head
        E = native.W @ native.pb['lowerarm_' + side].head
        H = actual.translation
        shaft = (T.to_3x3() @ Vector((0, 0, 1))).normalized()
        receipt = wrist_decomp(side, S, E, H, actual.to_3x3(), native.solver.axes[side], shaft)
        receipt.update(shoulder=list(S), elbow=list(E), wrist=list(H),
                       elbow_flexion=180-math.degrees((S-E).angle(H-E)))
        receipt['position_error_m'] = (actual.translation - target.translation).length
        receipt['rotation_error_deg'] = math.degrees(actual.to_quaternion().rotation_difference(target.to_quaternion()).angle)
        arms[side] = receipt
    S, E, H = [Vector(arms['r'][n]) for n in ('shoulder', 'elbow', 'wrist')]
    flex = arms['r']['elbow_flexion']
    u = (H-S).normalized()
    pole = E-S-u*(E-S).dot(u)
    down = Vector((0, 0, -1)); down -= u*down.dot(u)
    alignment = pole.normalized().dot(down.normalized()) if down.length > 1e-6 and pole.length > 1e-6 else -1
    if not 8-.001 <= flex <= 25+.001 or alignment < 0:
        raise ValueError('Refuse a deeply bent or upward-bending right elbow')
    gaze = native.look_at({'tip': Vector(p['tip'])}, T)
    native.soil.hide_render = True
    native.soil.matrix_world = Matrix(native.K['soil'])
    bpy.context.view_layer.update()
    fingers = [n for n in native.BASE if any(n.startswith(f) for f in ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))]
    drift = max(abs(native.pb[n].matrix_basis[r][c] - native.BASE[n][r][c]) for n in fingers for r in range(4) for c in range(4))
    if drift > 1e-6:
        raise RuntimeError('Source fingers changed')
    bpy.context.preferences.filepaths.save_version = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), compress=True)
    report = {
        'schema': 'hoplite_static_end_pose_r29/1', 'scope': 'One static destination only; no interpolation, keys, recovery or motion approval.',
        'source': str(SOURCE.relative_to(REPO)), 'source_sha256': SOURCE_SHA,
        'params': str(args.params.resolve().relative_to(REPO)), 'params_sha256': sha(args.params),
        'candidate': str(destination.relative_to(REPO)), 'candidate_sha256': sha(destination),
        'build_script_sha256': sha(__file__), 'native_helper_sha256': sha(native.__file__),
        'arm_solver_sha256': sha(HERE.parent / 'dig_arm_push_r26/arm_solver.py'),
        'arms': arms, 'knees_deg': knees, 'gaze_error_deg': gaze,
        'finger_basis_max_element_error': drift, 'author_approved': False, 'installed': False,
        'saved_frame_range': [1, 1],
    }
    receipt = destination.with_suffix('.json')
    receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    if sha(SOURCE) != SOURCE_SHA:
        raise RuntimeError('Protected source changed')
    print('R29_STATIC_BUILD_DONE', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
