"""Run one source-pinned R43 correction stage inside the maintained native Job."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial


def run_recipe(common, stage, path):
    recipe, source = common.stage_source(stage)
    if stage == 'solve':
        source = trial.solve_source(source)
    argv = sys.argv
    try:
        sys.argv = [*argv[:-1], str(path)]
        namespace = dict(__name__='__main__', __file__=str(recipe),
                         HELMET=trial.HELMET, HELMET_MARGIN=trial.HELMET_MARGIN,
                         SELF_DISTANCE=trial.SELF_DISTANCE)
        exec(compile(source, str(recipe), 'exec'), namespace)
    finally:
        sys.argv = argv


def start_proof(path, freeze_path, stage):
    path.mkdir(exist_ok=False)
    trial.write_new(path / 'STARTED.json', dict(stage=stage, freeze_sha256=trial.sha(freeze_path),
                                               source='Exact guarded native worker and frozen trial plan'))


def solve(plan, plan_path):
    import bpy
    common, contract = trial.contract()
    import completed_output
    from verify_model import verify

    case = trial.CASE.resolve()
    parent = Path(plan['parent_freeze_path']).resolve()
    preparation = case / 'prepared'
    contract.require(parent == case / 'FREEZE.json' and trial.sha(parent) == plan['parent_freeze_sha256'],
                     'Wrong trial preparation freeze')
    proposed = trial.read(parent)
    contract.validate_freeze(proposed)
    verify(contract, 'prepare')
    start_proof(case / 'dispatch_prepare', parent, 'prepare')
    run_recipe(common, 'prepare', parent)
    completed_prepare = completed_output.prepare(proposed, parent, plan['parent_freeze_sha256'])

    solve_dispatch = case / 'dispatch_solve'
    freeze_path = solve_dispatch / 'SOLVE_FREEZE.json'
    solve_dispatch.mkdir(exist_ok=False)
    freeze = dict(proposed, parent_freeze=str(parent), parent_freeze_sha256=trial.sha(parent),
                  prepared_sha256={str(preparation / name): trial.sha(preparation / name) for name in trial.PREPARED_FILES})
    contract.validate_prepared(freeze)
    trial.write_new(freeze_path, freeze)
    freeze_sha = trial.sha(freeze_path)
    trial.write_new(solve_dispatch / 'STARTED.json', dict(stage='solve', freeze_sha256=freeze_sha,
                    plan_sha256=trial.sha(plan_path), source='Exact guarded native worker and verified original preparation'))
    bpy.ops.wm.open_mainfile(filepath=plan['scene_path'])
    verify(contract, 'solve')
    run_recipe(common, 'solve', freeze_path)
    completed_solve = completed_output.solve(freeze, freeze_path, freeze_sha)
    build = trial.read(trial.NATIVE / 'RESULTS.json')
    physics = trial.read(trial.NATIVE / 'PHYSICS_READBACK.json')
    contract.require(abs(physics['actual_self_distance_min'] - trial.SELF_DISTANCE) < 1e-8
                     and physics['helmet_face_normal'] is True,
                     'Actual self spacing or helmet face-normal setting differs from the trial')
    margins = physics['outer_margin_per_collider']
    contract.require(set(margins) == set(freeze['colliders']) and all(
        abs(value - (trial.HELMET_MARGIN if name == trial.HELMET else .003)) < 1e-8
        for name, value in margins.items()), 'Actual precise collision margin changes differ')
    trial.write_new(case / 'TRIAL_SOLVE.json', dict(prepared=completed_prepare, completed=completed_solve,
                    candidate_sha256=build['candidate_sha256'], body_sha256=trial.BODY_SHA,
                    plan_sha256=trial.sha(plan_path), freeze_sha256=freeze_sha,
                    physics_sha256=trial.sha(trial.NATIVE / 'PHYSICS_READBACK.json')))


def audit(plan):
    common, contract = trial.contract()
    common.preload_core_dispatch()
    import completed_output
    from run_saved_audit import validate_audit_freeze
    from verify_model import verify

    path = Path(plan['audit_freeze_path']).resolve()
    case = trial.CASE.resolve()
    contract.require(path == case / 'saved_audit_dispatch/FREEZE.json' and trial.sha(path) == plan['audit_freeze_sha256'],
                     'Wrong frozen trial audit')
    freeze = trial.read(path)
    validate_audit_freeze(freeze)
    verify(contract, 'saved_audit')
    trial.write_new(path.parent / 'STARTED.json', dict(stage='saved_audit', freeze_sha256=trial.sha(path),
                                                     source='Exact guarded native worker and frozen trial observer'))
    run_recipe(common, 'saved_audit', path)
    report = completed_output.saved_audit(freeze, plan['audit_freeze_sha256'])
    trial.write_new(case / 'TRIAL_AUDIT_PASS.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--expected-plan-sha256', required=True)
    options = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    trial.require(trial.sha(options.plan) == options.expected_plan_sha256, 'Frozen trial plan changed')
    plan = trial.read(options.plan)
    stage = plan['stage']
    trial.require(stage in ('solve', 'audit', 'render') and options.plan.resolve() ==
                  trial.PRIVATE / 'plans' / (stage + '.json'), 'Exact owned stage plan required')
    trial.require(trial.sha(plan['scene_path']) == plan['scene_sha256'], 'Frozen scene bytes changed')
    scene = Path(plan['scene_path']).resolve()
    trial.require((stage == 'solve' and plan['scene_sha256'] == trial.BODY_SHA) or
                  (stage in ('audit', 'render') and scene == trial.CANDIDATE.resolve()), 'Wrong stage scene')
    for path, expected in plan['input_files'].items():
        trial.require(trial.sha(path) == expected, 'Frozen stage input changed: ' + path)
    guard_source = trial.R43 / 'preview_setup_20261208/cpu_cloth_dispatch.py'
    trial.require(trial.sha(guard_source) == '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6',
                  'Maintained native Job guard changed')
    import runpy
    runpy.run_path(str(guard_source))['require_capped_job']()

    import bpy
    trial.require(Path(bpy.data.filepath).resolve() == scene, 'Actual opened scene differs from the stage plan')
    if stage == 'solve':
        solve(plan, options.plan)
    elif stage == 'audit':
        audit(plan)
    else:
        from preview import render
        render(plan, options.plan)
    trial.require(trial.sha(options.plan) == options.expected_plan_sha256 and
                  trial.sha(scene) == plan['scene_sha256'], 'Stage modified the frozen plan or source scene')


if __name__ == '__main__':
    main()
