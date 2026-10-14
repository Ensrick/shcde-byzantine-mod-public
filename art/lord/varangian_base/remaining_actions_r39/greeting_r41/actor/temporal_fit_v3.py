"""Source-led bounded whole-path numerical proposal; never imports Blender.

The callable accepts the writer's freshly calibrated current FK and generated
targets.  The CLI diagnoses the old G47 capture only: it is not a current-actor
or contact certificate.  Original source files are read, never rewritten.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

OWN = Path(__file__).resolve().parent
LEGACY = OWN.parents[1] / 'greeting'
sys.path.insert(0, str(LEGACY))
from greeting_batch_v1 import GreetingBatch, euler_many


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rotation_steps(model, controls):
    """Actual local rotation geodesic, not scalar Euler-component distance."""
    worst = {'degrees': 0., 'frame': None, 'bone': None}
    for name in dict(model.params):
        e = np.tile(np.asarray(model.rig.pose.bones[name].rotation_euler), (len(controls), 1))
        for i, (bone, axis) in enumerate(model.params):
            if bone == name:
                e[:, axis] = controls[:, i]
        r = euler_many(e)[:, :3, :3]
        rel = np.swapaxes(r[:-1], 1, 2) @ r[1:]
        angles = np.degrees(np.arccos(np.clip((np.trace(rel, axis1=1, axis2=2)-1)/2, -1., 1.)))
        i = int(angles.argmax())
        if float(angles[i]) > worst['degrees']:
            worst = dict(degrees=float(angles[i]), frame=i+1, bone=name)
    return worst


def fit_trajectory(model, palm, targets, axes, elbows, seed, *, max_seconds=150., max_nfev=400):
    """Fit all six original controls jointly, with unchanged original bounds.

    Returns a numerical proposal and explicit acceptance flags.  Callers must
    require quality_pass before using it, and still run current native guards,
    source fidelity, actual equipment contacts and saved all-half-phase checks.
    """
    began = time.monotonic()
    assert 0 < max_seconds <= 180 and 1 <= max_nfev <= 500
    targets, axes, elbows, seed = [np.asarray(v, dtype=float) for v in (targets, axes, elbows, seed)]
    assert targets.shape == axes.shape == elbows.shape == (283, 3)
    assert seed.shape == (283, 6) and len(model.params) == 6
    assert all(np.isfinite(v).all() for v in (targets, axes, elbows, seed, palm))
    assert np.max(abs(np.linalg.norm(axes, axis=1)-1)) < 1e-6
    assert np.array_equal(seed[0], model.initial) and np.array_equal(seed[-1], model.initial)
    assert np.all(seed >= model.lo) and np.all(seed <= model.hi)
    batch = GreetingBatch(model, palm)
    # Numeric helper is checked against this caller's scalar model, not assumed.
    frames = batch.fk_many(seed)
    calibration = max(float(np.max(abs(frames[n][i]-model.fk(seed[i])[n])))
                      for i in range(283) for n in ('upperarm_l', 'lowerarm_l', 'hand_l'))
    assert calibration < 1e-12, ('Scalar/batched current FK differs', calibration)
    ncoef = 31
    knots = np.r_[np.zeros(4), np.arange(1, ncoef-3)/(ncoef-3), np.ones(4)]
    basis = BSpline.design_matrix(np.linspace(0, 1, 283), knots, 3).toarray()
    assert basis.min() >= 0 and np.max(abs(basis.sum(1)-1)) < 1e-12
    free = np.arange(2, ncoef-2)
    fixed = np.tile(model.initial, (ncoef, 1))
    start = np.linalg.lstsq(basis[:, free], seed-basis@fixed, rcond=None)[0]+model.initial
    start = np.clip(start, model.lo+1e-7, model.hi-1e-7)
    sparsity = lil_matrix((283*9+282*6+(ncoef-2)*6, len(free)*6), dtype=np.int8)
    for i in range(283):
        for j, ci in enumerate(free):
            if basis[i, ci] > 1e-12:
                sparsity[i*9:(i+1)*9, j*6:(j+1)*6] = 1
    offset = 283*9
    for i in range(282):
        for j, ci in enumerate(free):
            if basis[i, ci]+basis[i+1, ci] > 1e-12:
                sparsity[offset+i*6:offset+(i+1)*6, j*6:(j+1)*6] = 1
    offset += 282*6
    for i in range(ncoef-2):
        for j, ci in enumerate(free):
            if i <= ci <= i+2:
                sparsity[offset+i*6:offset+(i+1)*6, j*6:(j+1)*6] = 1
    calls = 0

    def residual(x):
        nonlocal calls
        if time.monotonic()-began > max_seconds:
            raise TimeoutError('Bounded whole-path numerical fit time exceeded')
        coeff = fixed.copy()
        coeff[free] = x.reshape(len(free), 6)
        controls = basis@coeff
        calls += 1
        return np.r_[batch.rows(controls, targets, axes, elbows).ravel(),
                     (20*np.diff(controls, axis=0)).ravel(),
                     (3*np.diff(coeff, n=2, axis=0)).ravel()]

    fit = least_squares(residual, start.ravel(),
                        bounds=(np.tile(model.lo+1e-7, len(free)), np.tile(model.hi-1e-7, len(free))),
                        jac_sparsity=sparsity.tocsr(), tr_options={'maxiter': 60},
                        max_nfev=max_nfev, ftol=1e-6, xtol=1e-7, gtol=1e-6)
    coeff = fixed.copy()
    coeff[free] = fit.x.reshape(len(free), 6)
    controls = basis@coeff
    cups = batch.fk_many(controls)['hand_l']@palm
    errors = np.linalg.norm(cups[:, :3, 3]-targets, axis=1)*1000
    actual_axes = cups[:, :3, 2]/np.linalg.norm(cups[:, :3, 2], axis=1)[:, None]
    axis_errors = np.degrees(np.arccos(np.clip(np.sum(actual_axes*axes, axis=1), -1., 1.)))
    exact_ends = np.array_equal(controls[0], model.initial) and np.array_equal(controls[-1], model.initial)
    bounded = bool(np.all(controls >= model.lo) and np.all(controls <= model.hi))
    dense_step = rotation_steps(model, controls)
    half = np.empty((565, 6)); half[::2] = controls; half[1::2] = .5*(controls[:-1]+controls[1:])
    half_step = rotation_steps(model, half)
    quality = bool(exact_ends and bounded and float(errors.max()) < 5. and dense_step['degrees'] < 3.)
    return dict(status='NUMERICAL PROPOSAL ONLY' if quality else 'NUMERICAL QUALITY REFUSED',
                quality_pass=quality, control_names=model.params,
                bounds_low=model.lo.tolist(), bounds_high=model.hi.tolist(),
                knots=knots.tolist(), coefficient_controls=coeff.tolist(), controls=controls.tolist(),
                maximum_palm_error_mm=float(errors.max()), palm_error_mm=errors.tolist(),
                maximum_forearm_axis_error_degrees=float(axis_errors.max()),
                dense_rotation_step=dense_step, component_linear_half_rotation_step=half_step,
                original_dense_rotation_step=rotation_steps(model, seed),
                original_limits_unchanged=bounded, entry_return_exact=exact_ends,
                scalar_batch_matrix_error=calibration, function_calls=calls,
                solver_success=bool(fit.success), solver_message=fit.message, seconds=time.monotonic()-began,
                limits='Only source-led6control numerical proposal. No native geometry/contact/anatomy/fist/wrist/saved-action/currentactor/media/cloth/native-order/game/author pass. Source/body channels remain separately preserved by caller.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    from prove_greeting_batch_v3 import load_model
    model, palm = load_model()  # Explicit original33d authority, never currentdd831 proof.
    checkpoints = [args.capture/'fit_checkpoints'/f'phase_{i:03}.json' for i in range(283)]
    records = [json.loads(p.read_text()) for p in checkpoints]
    paths = [Path(__file__), LEGACY/'fit_native.py', LEGACY/'greeting_batch_v1.py',
             LEGACY/'prove_greeting_batch_v3.py', Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),
             Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json'),
             args.capture/'TEMPORAL_FAILURES.json', args.capture/'ORIGINAL_SOURCE_PRE_FIT.json',
             args.capture/'ORIGINAL_STATIC_SIGNATURE.json',
             Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend'),
             Path('D:/CodexArtWork/Lord_Inspection_Cape_R40/arm_gold/build_r2/Lord_R40_Inspection_Arm_Gold.blend'),
             *checkpoints]
    targets, axes, elbows, seed = [], [], [], []
    native_error = 0.
    for i, row in enumerate(records):
        assert row['frame'] == i
        x = row['source_target']; value = np.asarray(x['left_controls'])
        assert [tuple(p) for p in x['left_control_names']] == model.params
        assert np.array_equal(x['left_control_lo'], model.lo) and np.array_equal(x['left_control_hi'], model.hi)
        actual = row['actual_joints']['Lord_R26_Original_Quaternius_Arm_Rig']['pose']
        fk = model.fk(value)
        native_error = max(native_error, max(float(np.max(abs(fk[n]-np.asarray(actual[n])))) for n in ('upperarm_l', 'lowerarm_l', 'hand_l')))
        assert sha(row['geometry']) == row['geometry_sha256']
        paths.append(Path(row['geometry']))
        targets.append(x['left_palm_goal']); axes.append(x['left_forearm_axis_goal']); elbows.append(x['left_elbow_goal']); seed.append(value)
    # Sourceinitial calibration is the existing FreeLeftArm native prerequisite.
    # All283 reconstructed poses are measured separately: later native float32
    # poses differ by up to7.03um in G47.  This is reported uncertainty, not a
    # new native guard, visible defect, or permission to bypass actual565 gates.
    assert model.calibration_error < 3e-6 and np.isfinite(native_error)
    pinned = {str(p): sha(p) for p in paths}
    args.out.mkdir(parents=True, exist_ok=False)
    freeze = dict(scope='G47 original33d numerical proposal only; no565CAPTURE prerequisite/currentnative approval', files_sha256=pinned,
                  source_actor_sha256='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',
                  current_actor_authority_sha256='dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06',
                  native_sample_calibration_count=283, maximum_actual_native_matrix_error=native_error,
                  original_sourceinitial_calibration_error=model.calibration_error,
                  allphase_reconstruction_scope='Measured numerical uncertainty only; sourceinitial native gate and fresh565 hard checks remain unchanged.')
    (args.out/'FREEZE.json').write_text(json.dumps(freeze, indent=2)+'\n')
    try:
        plan = fit_trajectory(model, palm, targets, axes, elbows, seed)
        plan['freeze_sha256'] = sha(args.out/'FREEZE.json')
        plan['native_g47_calibration_error'] = native_error
        plan['old_temporal_flags'] = json.loads((args.capture/'TEMPORAL_FAILURES.json').read_text())
        assert all(sha(p) == h for p, h in pinned.items()), 'Numerical inputs changed during fit'
        (args.out/'NUMERIC_PLAN.json').write_text(json.dumps(plan, indent=2)+'\n')
        print(json.dumps({k: plan[k] for k in ['status', 'quality_pass', 'maximum_palm_error_mm', 'maximum_forearm_axis_error_degrees', 'original_dense_rotation_step', 'dense_rotation_step', 'entry_return_exact', 'seconds']}), flush=True)
    except Exception as exc:
        (args.out/'FAILURE.json').write_text(json.dumps({'status': 'REFUSED NUMERICAL PROPOSAL', 'failure': repr(exc), 'freeze_sha256': sha(args.out/'FREEZE.json')}, indent=2)+'\n')
        raise


if __name__ == '__main__':
    main()
