"""Reuse approved preparation, then bake, audit or render the fast cape trial."""
from pathlib import Path

import fast_trial
import native_worker
import reuse_preparation
import trial


def solve(plan, plan_path):
    common, contract = trial.contract()
    import completed_output
    from verify_model import verify

    parent_path = Path(plan['parent_freeze_path']).resolve()
    case = trial.CASE.resolve()
    trial.require(parent_path == case / 'FREEZE.json' and trial.sha(parent_path) == plan['parent_freeze_sha256'],
                  'Wrong frozen fast preparation parent')
    parent = trial.read(parent_path)
    verify(contract, 'solve')
    prepared, record = reuse_preparation.materialize(contract, parent, parent_path)

    dispatch = case / 'dispatch_solve'
    dispatch.mkdir(exist_ok=False)
    freeze_path = dispatch / 'SOLVE_FREEZE.json'
    freeze = dict(parent, parent_freeze=str(parent_path), parent_freeze_sha256=trial.sha(parent_path),
                  prepared_sha256=prepared)
    contract.validate_prepared(freeze)
    trial.write_new(freeze_path, freeze)
    freeze_sha = trial.sha(freeze_path)
    trial.write_new(dispatch / 'STARTED.json', dict(stage='solve', freeze_sha256=freeze_sha,
                    plan_sha256=trial.sha(plan_path), source='Guarded fast cape trial with exact measured preparation reuse'))

    recipe, source = common.stage_source('solve')
    import sys
    argv = sys.argv
    try:
        sys.argv = [*argv[:-1], str(freeze_path)]
        namespace = dict(__name__='__main__', __file__=str(recipe), HELMET=trial.HELMET,
                         HELMET_MARGIN=trial.HELMET_MARGIN, SELF_DISTANCE=trial.SELF_DISTANCE,
                         BINDING_KEY_POINTS=fast_trial.binding_key_points,
                         HEM_WEIGHTS=fast_trial.hem_weights())
        exec(compile(trial.solve_source(source), str(recipe), 'exec'), namespace)
    finally:
        sys.argv = argv
    result = completed_output.solve(freeze, freeze_path, freeze_sha)
    setup = trial.read(trial.NATIVE / 'SETUP.json')
    settings = trial.read(trial.NATIVE / 'PHYSICS_READBACK.json')
    margins = settings['outer_margin_per_collider']
    trial.require(setup['sparse_binding_keys'] == 1298 and setup['local_hem_bending']['weighted_vertices'] == 59
                  and abs(setup['local_hem_bending']['max'] - .036) < 1e-8,
                  'Actual sparse binding and local hem settings differ')
    trial.require(abs(settings['actual_self_distance_min'] - trial.SELF_DISTANCE) < 1e-8
                  and settings['helmet_face_normal'] is True
                  and set(margins) == set(freeze['colliders'])
                  and all(abs(value - (trial.HELMET_MARGIN if name == trial.HELMET else .003)) < 1e-8
                          for name, value in margins.items()), 'Actual collision response differs')
    build = trial.read(trial.NATIVE / 'RESULTS.json')
    trial.write_new(case / 'TRIAL_SOLVE.json', dict(prepared=record, completed=result,
                    candidate_sha256=build['candidate_sha256'], body_sha256=trial.BODY_SHA,
                    plan_sha256=trial.sha(plan_path), freeze_sha256=freeze_sha,
                    physics_sha256=trial.sha(trial.NATIVE / 'PHYSICS_READBACK.json')))


def main():
    fast_trial.configure()
    native_worker.solve = solve
    # The shared dispatcher resolves this module only for rendering; solve
    # and audit stay independent of optional preview tooling.
    import sys
    from json import loads
    path = Path(sys.argv[sys.argv.index('--plan') + 1])
    if loads(path.read_text(encoding='utf-8-sig'))['stage'] == 'render':
        import fast_preview
        sys.modules['preview'] = fast_preview
    native_worker.main()


if __name__ == '__main__':
    main()
